"use strict";

function batchInventory() {
  const batches = new Map();
  for (const run of state.runs) {
    if (!batches.has(run.batchPath)) batches.set(run.batchPath, {batch: run.batch, batchPath: run.batchPath, runs: []});
    batches.get(run.batchPath).runs.push(run);
  }
  return [...batches.values()].map(({batch, batchPath, runs}) => {
    const expected = new Set();
    for (const run of runs) {
      for (const filename of [run.h5_files, run.out_files].flatMap((value) => (value || "").split("|").filter(Boolean))) {
        expected.add(normalizePath(`${batchPath}/${run.artifact_directory}/${filename}`));
      }
      if (run.terminal_log) expected.add(normalizePath(`${batchPath}/${run.terminal_log}`));
    }
    const present = [...expected].filter((path) => state.files.has(path)).length;
    const files = [...state.files.keys()].filter((path) => path.startsWith(`${batchPath}/`));
    const work = files.filter((path) => path.slice(batchPath.length + 1).split("/").includes("work"));
    const csvs = ["runs.csv", "metrics.csv", "reviews.csv", "run_metadata.json"]
      .map((name) => `${name}: ${state.files.has(`${batchPath}/${name}`) ? "present" : "missing"}`).join("; ");
    const covered = new Set(state.metrics.filter((metric) => metric.batchPath === batchPath
      && metric.source_kind === "hdf5" && metric.metric_name === "total_energy").map(runIdentity));
    const errors = state.metrics.filter((metric) => metric.batchPath === batchPath
      && metric.metric_name === "extraction_status").length;
    const noH5 = runs.filter((run) => !run.h5_files).length;
    const noOut = runs.filter((run) => !run.out_files).length;
    return {batch, recorded_attempts: runs.length, csvs, expected_files: expected.size,
      present_files: present, missing_files: expected.size - present, runs_without_h5: noH5,
      runs_without_out: noOut, hdf5_metric_runs: covered.size, extraction_status_rows: errors,
      work_files: work.length,
      cleanup: "Preserve archived artifacts/CSVs. Work files are candidates only after independently confirming the batch has stopped; CSVs cannot prove completion."};
  });
}

function renderBatchInventory() {
  const body = document.querySelector("#batch-inventory-body");
  body.replaceChildren();
  const inventory = batchInventory();
  const select = document.querySelector("#batch-files-select");
  const previous = select.value;
  select.replaceChildren();
  for (const batchPath of new Set(state.runs.map((run) => run.batchPath))) {
    select.add(new Option(batchPath.split("/").at(-1), batchPath));
  }
  if ([...select.options].some((option) => option.value === previous)) select.value = previous;
  for (const item of inventory) {
    const row = document.createElement("tr");
    row.innerHTML = `<td>${escapeHtml(item.batch)}</td><td>${item.recorded_attempts}<br>${item.hdf5_metric_runs} with HDF5 energy metrics</td>`
      + `<td>${escapeHtml(item.csvs)}<br>${item.extraction_status_rows} extraction status rows</td>`
      + `<td>${item.present_files}/${item.expected_files} loaded; ${item.missing_files} missing<br>${item.runs_without_h5} attempts without HDF5; ${item.runs_without_out} without .out</td>`
      + `<td>${item.work_files}</td><td>${escapeHtml(item.cleanup)}</td>`;
    body.append(row);
  }
  document.querySelector("#batch-inventory-report").textContent = `${inventory.length} batches inventoried. Only recorded attempts are counted; an active/unrecorded calculation may still exist. Publication and backups are not inferred from CSV presence.`;
  renderBatchFiles();
}

function renderBatchFiles() {
  const batchPath = document.querySelector("#batch-files-select").value;
  const filter = document.querySelector("#batch-files-filter").value;
  const body = document.querySelector("#batch-files-body");
  body.replaceChildren();
  if (!batchPath) return;
  const paths = new Map(["runs.csv", "metrics.csv", "reviews.csv", "run_metadata.json"]
    .map((name) => [`${batchPath}/${name}`, "CSV / metadata"]));
  for (const run of state.runs.filter((run) => run.batchPath === batchPath)) {
    for (const [field, role] of [["h5_files", "HDF5 result"], ["out_files", "Calculation output"]]) {
      for (const name of (run[field] || "").split("|").filter(Boolean)) {
        paths.set(normalizePath(`${batchPath}/${run.artifact_directory}/${name}`), role);
      }
    }
    if (run.terminal_log) paths.set(`${batchPath}/${run.terminal_log}`, "Terminal log");
  }
  for (const path of state.files.keys()) {
    if (path.startsWith(`${batchPath}/`) && path.slice(batchPath.length + 1).split("/").includes("work")) {
      paths.set(path, "Work file — preserve while active");
    }
  }
  for (const [path, role] of paths) {
    const file = state.files.get(path);
    if (filter === "missing" && file) continue;
    if (filter === "work" && !role.startsWith("Work file")) continue;
    const row = document.createElement("tr");
    row.innerHTML = `<td class="mono">${escapeHtml(path.slice(batchPath.length + 1))}</td><td>${escapeHtml(role)}</td><td>${file ? "Present in selected folder" : "Missing / not selected"}</td><td>${file ? file.size : "—"}</td>`;
    body.append(row);
  }
  if (!body.children.length) {
    const row = document.createElement("tr");
    row.innerHTML = '<td colspan="4">No files in this selection.</td>';
    body.append(row);
  }
}

for (const id of ["batch-files-select", "batch-files-filter"]) {
  document.querySelector(`#${id}`).addEventListener("change", renderBatchFiles);
}

document.querySelector("#batch-inventory-export").addEventListener("click", () => {
  const inventory = batchInventory();
  if (!inventory.length) {
    window.alert("Load result batches before exporting inventory.");
    return;
  }
  const fields = Object.keys(inventory[0]);
  downloadText("batch-inventory.csv", [fields.map(csvCell).join(","),
    ...inventory.map((item) => fields.map((field) => csvCell(item[field])).join(","))].join("\r\n"), "text/csv");
});
