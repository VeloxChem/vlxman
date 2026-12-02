"use strict";

let publicationPlan = null;
let publicationGeneration = 0;

function clearPublication() {
  publicationGeneration += 1;
  publicationPlan = null;
  document.querySelector("#publish-export").disabled = true;
  document.querySelector("#publish-body").replaceChildren();
  document.querySelector("#publish-command").hidden = true;
}

function populatePublicationRuns() {
  clearPublication();
  const select = document.querySelector("#publish-run");
  select.replaceChildren(new Option("Choose a conda run", ""));
  state.runs.forEach((run, index) => {
    if (run.build === "conda") select.add(new Option(
      `${run.case_id} · ${run.batch} · ${run.build_id} · ${run.input_form} #${run.attempt}`, String(index),
    ));
  });
  document.querySelector("#publish-report").textContent = select.options.length > 1
    ? "Select a candidate and the current output_files folder. Verify before exporting."
    : "No conda-labelled runs loaded. A conda environment alone does not establish build identity; master runs cannot be published.";
}

async function publicationHash(file) {
  if (!file) throw new Error("Required source file is not loaded.");
  const digest = await crypto.subtle.digest("SHA-256", await file.arrayBuffer());
  return Array.from(new Uint8Array(digest), (byte) => byte.toString(16).padStart(2, "0")).join("");
}

document.querySelector("#publish-form").addEventListener("input", clearPublication);
document.querySelector("#publish-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  clearPublication();
  const generation = publicationGeneration;
  const report = document.querySelector("#publish-report");
  report.textContent = "Verifying source, review and destination hashes…";
  try {
    const form = event.target;
    if (!document.querySelector("#publish-run").value) throw new Error("Choose a candidate run.");
    const run = state.runs[Number(document.querySelector("#publish-run").value)];
    if (!run || run.build !== "conda" || run.status !== "completed" || !run.build_id || !run.finished_at) {
      throw new Error("A completed conda run with exact build ID and both artifacts is required.");
    }
    if (!form.elements.approved.checked || !form.elements.approver.value.trim() || !form.elements.notes.value.trim()) {
      throw new Error("Explicit scientific approval, approver and notes are required.");
    }
    const h5 = run.h5_files.split("|").filter(Boolean);
    const out = run.out_files.split("|").filter(Boolean);
    if (h5.length !== 1 || out.length !== 1) throw new Error("Exactly one HDF5 and one output are required; ambiguous mappings are blocked.");
    if (!run.input_snapshot_directory) {
      const metadataFile = state.files.get(`${run.batchPath}/run_metadata.json`);
      if (!metadataFile || !JSON.parse(await metadataFile.text()).input_snapshot_directory) {
        throw new Error("This legacy attempt has no frozen-input provenance; only snapshot-backed attempts are publishable.");
      }
    }
    const existing = new Map();
    const outputFiles = [...document.querySelector("#publish-outputs").files];
    if (!outputFiles.length) throw new Error("Select the current output_files folder.");
    for (const file of outputFiles) {
      const path = (file.webkitRelativePath || "").split("/");
      if (path[0] !== "output_files") throw new Error("Select output_files itself, not its parent.");
      if (path.length === 2) existing.set(file.name, file);
    }
    const files = [];
    for (const [filename, suffix] of [[h5[0], ".h5"], [out[0], ".out"]]) {
      const source = normalizePath(`${run.artifact_directory}/${filename}`);
      const sha256 = await publicationHash(state.files.get(`${run.batchPath}/${source}`));
      if (suffix === ".h5") {
        const artifact = state.artifacts.find((item) => runIdentity(item) === runIdentity(run) && item.h5_path === source);
        const review = artifact && state.reviews.get(reviewKey(artifact));
        if (!review || review.h5_sha256 !== sha256 || review.review_status !== "passed"
          || !review.reviewer || !review.reviewed_at
          || ["opens_correctly", "geometry_correct", "expected_data_accessible"].some((key) => review[key] !== "true")) {
          throw new Error("A current, passed VIAMD review with reviewer/date and all checks is required.");
        }
        const metrics = state.metrics.filter((item) => runIdentity(item) === runIdentity(run) && item.source_kind === "hdf5");
        if (!metrics.some((item) => item.metric_name === "total_energy" && item.source_sha256 === sha256)
          || metrics.some((item) => item.metric_name === "extraction_status" || item.source_sha256 !== sha256)) {
          throw new Error("Fresh HDF5 metrics without extraction errors are required.");
        }
      }
      const destination = `${run.case_id}${suffix}`;
      const previous_sha256 = existing.has(destination) ? await publicationHash(existing.get(destination)) : null;
      files.push({source, destination, sha256, previous_sha256});
    }
    if (generation !== publicationGeneration) return;
    publicationPlan = {version: 1, batch: run.batch, case_id: run.case_id,
      build: run.build, build_id: run.build_id, input_form: run.input_form, attempt: run.attempt,
      approved: true, approver: form.elements.approver.value.trim(),
      notes: form.elements.notes.value.trim(), approved_at: new Date().toISOString(), files};
    const body = document.querySelector("#publish-body");
    for (const file of files) {
      const row = document.createElement("tr");
      row.innerHTML = `<td>${escapeHtml(file.destination)}</td><td>${file.previous_sha256 === file.sha256
        ? "Unchanged" : file.previous_sha256 ? "Replace" : "New"}</td><td>${escapeHtml(file.source)}<br><span class="mono">${file.sha256}</span></td>`;
      body.append(row);
    }
    report.textContent = "Preview verified. The local helper performs authoritative checks again; no files have been published.";
    document.querySelector("#publish-export").disabled = false;
    const command = document.querySelector("#publish-command");
    command.textContent = "Save as publication-plan.json, then from the repository root:\n"
      + "python tools/example_validation/publish.py publication-plan.json\n"
      + "# Inspect the dry-run, then explicitly apply:\n"
      + "python tools/example_validation/publish.py publication-plan.json --apply";
    command.hidden = false;
  } catch (error) {
    if (generation === publicationGeneration) report.textContent = `Publication blocked: ${error.message || error}`;
  }
});

document.querySelector("#publish-export").addEventListener("click", () => {
  if (publicationPlan) downloadText("publication-plan.json", JSON.stringify(publicationPlan, null, 2), "application/json");
});
