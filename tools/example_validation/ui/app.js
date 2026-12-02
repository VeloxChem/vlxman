"use strict";

const state = {
  files: new Map(),
  runs: [],
  metrics: [],
  reviews: new Map(),
  artifacts: [],
  dirtyBatches: new Set(),
  editingArtifact: null,
};

const elements = {
  folderInput: document.querySelector("#folder-input"),
  welcome: document.querySelector("#welcome"),
  dashboard: document.querySelector("#dashboard"),
  batchList: document.querySelector("#batch-list"),
  runsCount: document.querySelector("#runs-count"),
  batchesCount: document.querySelector("#batches-count"),
  issuesCount: document.querySelector("#issues-count"),
  outliersCount: document.querySelector("#outliers-count"),
  batchFilter: document.querySelector("#batch-filter"),
  buildFilter: document.querySelector("#build-filter"),
  caseFilter: document.querySelector("#case-filter"),
  formFilter: document.querySelector("#form-filter"),
  statusFilter: document.querySelector("#status-filter"),
  attemptFilter: document.querySelector("#attempt-filter"),
  runsBody: document.querySelector("#runs-body"),
  emptyState: document.querySelector("#empty-state"),
  comparisonsBody: document.querySelector("#comparisons-body"),
  comparisonsEmpty: document.querySelector("#comparisons-empty"),
  exportButton: document.querySelector("#export-button"),
  metricsMessage: document.querySelector("#metrics-message"),
  metricsWrap: document.querySelector("#metrics-wrap"),
  metricsBody: document.querySelector("#metrics-body"),
  detailPanel: document.querySelector("#detail-panel"),
  detailTitle: document.querySelector("#detail-title"),
  detailSubtitle: document.querySelector("#detail-subtitle"),
  detailContent: document.querySelector("#detail-content"),
  closeDetail: document.querySelector("#close-detail"),
};

const RUN_FIELDS = [
  "batch", "case_id", "description", "build", "build_id", "input_form", "input_file",
  "input_sha256", "support_files_sha256", "attempt", "started_at", "finished_at",
  "wall_seconds", "return_code", "status", "h5_files", "out_files",
  "missing_artifacts", "artifact_directory", "terminal_log", "command",
  "execution_id", "input_snapshot_directory", "dependency_versions",
];

elements.folderInput.addEventListener("change", async (event) => {
  event.target.disabled = true;
  try {
    await loadFiles(Array.from(event.target.files || []));
  } catch (error) {
    showError(error);
  } finally {
    event.target.value = "";
    event.target.disabled = false;
  }
});

for (const filter of [
  elements.batchFilter,
  elements.buildFilter,
  elements.formFilter,
  elements.statusFilter,
  elements.attemptFilter,
]) {
  filter.addEventListener("change", renderRuns);
}
elements.caseFilter.addEventListener("input", renderRuns);
elements.exportButton.addEventListener("click", exportVisibleCsv);
elements.closeDetail.addEventListener("click", () => {
  elements.detailPanel.hidden = true;
  delete elements.detailPanel.dataset.open;
});

async function loadFiles(files) {
  if ((state.dirtyBatches.size || !document.querySelector("#review-form").hidden)
    && !window.confirm("Unexported VIAMD reviews or form edits will be lost. Reload results anyway?")) return;
  document.querySelector("#prepare-command").hidden = true;
  clearPublication();
  state.files.clear();
  state.runs = [];
  state.metrics = [];
  state.reviews.clear();
  state.artifacts = [];
  state.dirtyBatches.clear();
  populatePublicationRuns();
  renderBatchInventory();
  delete elements.detailPanel.dataset.open;
  document.querySelector("#review-form").hidden = true;
  for (const file of files) {
    const relativePath = file.webkitRelativePath || file.name;
    state.files.set(normalizePath(relativePath), file);
  }

  const runCsvFiles = files.filter((file) => file.name === "runs.csv");
  if (!runCsvFiles.length) {
    throw new Error("No runs.csv found. Select the .example-validation-results folder or a batch folder.");
  }

  for (const file of runCsvFiles) {
    const relativePath = normalizePath(file.webkitRelativePath || file.name);
    const batchPath = relativePath.slice(0, -"/runs.csv".length);
    const batch = batchPath.split("/").filter(Boolean).at(-1) || "batch";
    const rows = parseCsv(await file.text());
    if (rows.some((row) => !row.case_id || !row.build || !row.input_form)) {
      throw new Error(`Invalid or incomplete runs.csv in ${batch}. Reselect the folder after the runner finishes writing.`);
    }
    for (const row of rows) {
      state.runs.push({
        ...row,
        batch,
        batchPath,
        wall_seconds: numeric(row.wall_seconds),
        artifact_directory: normalizePath(row.artifact_directory || ""),
        terminal_log: normalizePath(row.terminal_log || ""),
      });
    }
  }

  const metricsFiles = files.filter((file) => file.name === "metrics.csv");
  for (const file of metricsFiles) {
    const relativePath = normalizePath(file.webkitRelativePath || file.name);
    const batchPath = relativePath.slice(0, -"/metrics.csv".length);
    const batch = batchPath.split("/").filter(Boolean).at(-1) || "batch";
    for (const row of parseCsv(await file.text())) {
      if (!row.case_id || !row.build || !row.input_form || !row.metric_name) {
        throw new Error(`Invalid metrics.csv in ${batch}: missing run identity or metric name.`);
      }
      state.metrics.push({ ...row, batch, batchPath });
    }
  }

  state.runs = findOutliers(state.runs);
  markSuperseded(state.runs);
  for (const file of files.filter((file) => file.name === "reviews.csv")) {
    importReviews(parseCsv(await file.text()));
  }
  for (const run of state.runs) {
    for (const filename of (run.h5_files || "").split("|").filter(Boolean)) {
      const artifact = {
        ...run,
        h5_path: normalizePath(`${run.artifact_directory}/${filename}`),
        current_hash: "",
        hash_status: "File not loaded",
      };
      const file = state.files.get(normalizePath(`${run.batchPath}/${artifact.h5_path}`));
      if (file) artifact.hash_status = "Hash pending";
      state.artifacts.push(artifact);
    }
  }
  fillSelect(document.querySelector("#review-batch"), unique(state.runs.map((run) => run.batch)), "Choose batch");
  elements.welcome.hidden = true;
  elements.dashboard.hidden = false;
  populateFilters();
  renderBatches();
  renderSummary();
  renderRuns();
  renderComparisons();
  renderMetrics();
  renderReviews();
  populatePairSelectors();
  populatePublicationRuns();
  renderBatchInventory();
}

function normalizePath(path) {
  return String(path).replaceAll("\\", "/").replace(/^\/+|\/+$/g, "");
}

function parseCsv(text) {
  const rows = [];
  let row = [];
  let value = "";
  let quoted = false;
  for (let index = 0; index < text.length; index += 1) {
    const char = text[index];
    if (quoted) {
      if (char === '"' && text[index + 1] === '"') {
        value += '"';
        index += 1;
      } else if (char === '"') {
        quoted = false;
      } else {
        value += char;
      }
    } else if (char === '"') {
      quoted = true;
    } else if (char === ",") {
      row.push(value);
      value = "";
    } else if (char === "\n" || char === "\r") {
      if (char === "\r" && text[index + 1] === "\n") index += 1;
      row.push(value);
      if (row.some((cell) => cell !== "")) rows.push(row);
      row = [];
      value = "";
    } else {
      value += char;
    }
  }
  if (value !== "" || row.length) {
    row.push(value);
    if (row.some((cell) => cell !== "")) rows.push(row);
  }
  if (quoted) throw new Error("Incomplete CSV: unterminated quoted field. Refresh after writing finishes.");
  if (!rows.length) return [];
  const headers = rows.shift().map((header) => header.trim());
  if (rows.some((cells) => cells.length !== headers.length)) {
    throw new Error("Invalid CSV: row and header column counts differ.");
  }
  return rows.map((cells) => Object.fromEntries(
    headers.map((header, index) => [header, (cells[index] || "").trim()]),
  ));
}

function numeric(value) {
  if (value === undefined || value === null || String(value).trim() === "") return null;
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : null;
}

function findOutliers(runs) {
  const groups = new Map();
  for (const run of runs) {
    const key = [run.batch, run.case_id, run.build, run.input_form].join("|");
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(run);
  }

  for (const group of groups.values()) {
    const values = group.map((run) => run.wall_seconds).filter(Number.isFinite);
    const median = calculateMedian(values);
    const mad = calculateMedian(values.map((value) => Math.abs(value - median)));
    for (const run of group) {
      run.outlier = false;
      run.timing_median = median;
      if (values.length < 3 || !Number.isFinite(run.wall_seconds) || mad === 0) continue;
      const modifiedZ = 0.6745 * Math.abs(run.wall_seconds - median) / mad;
      run.outlier = modifiedZ > 3.5;
    }
  }
  return runs;
}

function calculateMedian(values) {
  if (!values.length) return null;
  const sorted = [...values].sort((a, b) => a - b);
  const middle = Math.floor(sorted.length / 2);
  return sorted.length % 2 ? sorted[middle] : (sorted[middle - 1] + sorted[middle]) / 2;
}

function populateFilters() {
  fillSelect(elements.batchFilter, unique(state.runs.map((run) => run.batch)), "All batches");
  fillSelect(elements.buildFilter, unique(state.runs.map((run) => run.build)), "All builds");
  fillSelect(elements.statusFilter, unique(state.runs.map((run) => run.status)), "All statuses");
}

function fillSelect(select, values, placeholder) {
  const previous = select.value;
  select.replaceChildren(new Option(placeholder, ""));
  for (const value of values) select.add(new Option(value, value));
  if (values.includes(previous)) select.value = previous;
}

function unique(values) {
  return [...new Set(values.filter(Boolean))].sort();
}

function renderBatches() {
  elements.batchList.replaceChildren();
  for (const batch of unique(state.runs.map((run) => run.batch))) {
    const chip = document.createElement("span");
    chip.className = "batch-chip";
    chip.textContent = batch;
    elements.batchList.append(chip);
  }
}

// A missing .out is not an issue: stdout-only examples keep their output in terminal.log.
function requiredMissing(run) {
  return (run.missing_artifacts || "").split("|").filter((name) => name && name !== "calculation_out");
}

// A run is superseded when a later attempt of the same batch/case/build/form exists; it stays as history.
function markSuperseded(runs) {
  const latest = new Map();
  const key = (run) => JSON.stringify([run.batch, run.case_id, run.build, run.input_form]);
  for (const run of runs) latest.set(key(run), Math.max(latest.get(key(run)) ?? 0, Number(run.attempt) || 0));
  for (const run of runs) {
    const newest = latest.get(key(run));
    run.superseded_by = (Number(run.attempt) || 0) < newest ? newest : null;
  }
}

// Once a manifest is loaded, a form it no longer lists (e.g. the dropped pna-ES-dipole.inp) is history.
function formDropped(run) {
  const row = preparationManifest.find((entry) => entry.case_id === run.case_id);
  return Boolean(row) && !(run.input_form === "python" ? row.python_file : row.inp_file);
}

function isHistory(run) {
  return Boolean(run.superseded_by) || formDropped(run);
}

function runHasIssue(run) {
  return run.return_code !== "0" || !["completed", "completed_missing_artifact"].includes(run.status)
    || requiredMissing(run).length > 0;
}

function renderSummary() {
  const issues = state.runs.filter((run) => !isHistory(run) && runHasIssue(run)).length;
  elements.runsCount.textContent = String(state.runs.length);
  elements.batchesCount.textContent = String(unique(state.runs.map((run) => run.batch)).length);
  elements.issuesCount.textContent = String(issues);
  elements.outliersCount.textContent = String(state.runs.filter((run) => run.outlier).length);
}

function visibleRuns() {
  const search = elements.caseFilter.value.trim().toLowerCase();
  return state.runs.filter((run) =>
    (!elements.batchFilter.value || run.batch === elements.batchFilter.value)
    && (!elements.buildFilter.value || run.build === elements.buildFilter.value)
    && (!search || `${run.case_id} ${run.description}`.toLowerCase().includes(search))
    && (!elements.formFilter.value || run.input_form === elements.formFilter.value)
    && (!elements.statusFilter.value || run.status === elements.statusFilter.value)
    && (elements.attemptFilter.value === "all" || !isHistory(run)),
  );
}

function renderRuns() {
  const rows = visibleRuns().sort((a, b) =>
    a.case_id.localeCompare(b.case_id)
    || a.batch.localeCompare(b.batch)
    || a.build.localeCompare(b.build)
    || a.input_form.localeCompare(b.input_form),
  );
  elements.runsBody.replaceChildren();
  for (const run of rows) {
    const row = document.createElement("tr");
    row.tabIndex = 0;
    row.setAttribute("role", "button");
    const comparison = comparisonLabel(run);
    const statusClass = isHistory(run) ? "" : runHasIssue(run) ? statusTone(run.status) : "ok";
    const historyNote = run.superseded_by ? ` · superseded by #${run.superseded_by}`
      : formDropped(run) ? " · form dropped from manifest" : "";
    const statusNote = `<br><span class="muted">#${escapeHtml(run.attempt)}${historyNote}</span>`;
    row.innerHTML = [
      `<td>${escapeHtml(run.batch)}</td>`,
      `<td><strong>${escapeHtml(run.case_id || "")}</strong><br><span class="muted">${escapeHtml(run.description || "")}</span></td>`,
      `<td>${escapeHtml(run.build || "")}</td>`,
      `<td>${run.input_form === "inp" ? ".inp" : escapeHtml(run.input_form || "")}</td>`,
      `<td><span class="badge ${statusClass}">${escapeHtml(run.status || "unknown")}</span>${statusNote}</td>`,
      `<td class="mono">${formatSeconds(run.wall_seconds)}${run.outlier ? ' <span class="flag" title="Timing outlier within this case/build/input group">OUTLIER</span>' : ""}</td>`,
      `<td>${escapeHtml(comparison)}</td>`,
    ].join("");
    row.addEventListener("click", () => showRunDetails(run));
    row.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        showRunDetails(run);
      }
    });
    elements.runsBody.append(row);
  }
  elements.emptyState.hidden = rows.length > 0;
  renderComparisons();
  renderReviews();
  renderMetrics();
}

function comparisonLabel(run) {
  const same = state.runs.filter((candidate) =>
    candidate.case_id === run.case_id
    && candidate.build === run.build
    && candidate.input_form === run.input_form
    && candidate.batch === run.batch
    && Number.isFinite(candidate.wall_seconds),
  );
  const builds = state.runs.filter((candidate) =>
    candidate.case_id === run.case_id
    && candidate.build !== run.build
    && candidate.input_form === run.input_form
    && candidate.batch === run.batch
    && Number.isFinite(candidate.wall_seconds),
  );
  const batches = state.runs.filter((candidate) =>
    candidate.case_id === run.case_id
    && candidate.build === run.build
    && candidate.input_form === run.input_form
    && candidate.batch !== run.batch
    && Number.isFinite(candidate.wall_seconds),
  );
  if (run.outlier) return "Timing outlier";
  if (same.length > 1) return `within batch · median ${formatSeconds(run.timing_median)}`;
  if (builds.length) return "other build available";
  if (batches.length) return "other batch available";
  return "—";
}

function renderComparisons() {
  const candidates = visibleRuns().filter((run) => Number.isFinite(run.wall_seconds));
  const groups = new Map();
  for (const run of candidates) {
    const key = [run.batch, run.case_id, run.build, run.input_form].join("|");
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(run);
  }
  const summaries = [...groups.values()].map((runs) => ({
    batch: runs[0].batch,
    case_id: runs[0].case_id,
    build: runs[0].build,
    input_form: runs[0].input_form,
    seconds: calculateMedian(runs.map((run) => run.wall_seconds)),
    attempts: runs.length,
    outlier: runs.some((run) => run.outlier),
  }));
  const comparisons = [];
  const seen = new Set();
  for (let index = 0; index < summaries.length; index += 1) {
    for (let otherIndex = index + 1; otherIndex < summaries.length; otherIndex += 1) {
      const first = summaries[index];
      const second = summaries[otherIndex];
      if (first.case_id !== second.case_id || first.input_form !== second.input_form) continue;
      const sameBatch = first.batch === second.batch;
      const sameBuild = first.build === second.build;
      if (sameBatch === sameBuild) continue;
      comparisons.push({
        reference: first,
        other: second,
        kind: sameBatch ? "Builds · same batch" : "Batches · same build",
      });
    }
  }

  elements.comparisonsBody.replaceChildren();
  for (const comparison of comparisons) {
    const { reference, other, kind } = comparison;
    const delta = other.seconds - reference.seconds;
    const percent = reference.seconds === 0 ? null : 100 * delta / reference.seconds;
    const row = document.createElement("tr");
    row.innerHTML = [
      `<td><strong>${escapeHtml(reference.case_id)}</strong></td>`,
      `<td>${reference.input_form === "inp" ? ".inp" : escapeHtml(reference.input_form)}</td>`,
      `<td>${kind}</td>`,
      `<td>${escapeHtml(reference.batch)} · ${escapeHtml(reference.build)}<br>${formatSeconds(reference.seconds)} median (${reference.attempts} run${reference.attempts === 1 ? "" : "s"})</td>`,
      `<td>${escapeHtml(other.batch)} · ${escapeHtml(other.build)}<br>${formatSeconds(other.seconds)} median (${other.attempts} run${other.attempts === 1 ? "" : "s"})</td>`,
      `<td class="mono">${delta >= 0 ? "+" : ""}${delta.toFixed(2)} s${percent === null ? "" : ` (${percent >= 0 ? "+" : ""}${percent.toFixed(1)}%)`}</td>`,
      `<td>${reference.outlier || other.outlier ? '<span class="flag">OUTLIER</span>' : "Timing only"}</td>`,
    ].join("");
    elements.comparisonsBody.append(row);
  }
  elements.comparisonsEmpty.hidden = comparisons.length > 0;
}

function renderMetrics() {
  elements.metricsBody.replaceChildren();
  if (!state.metrics.length) {
    elements.metricsWrap.hidden = true;
    elements.metricsMessage.hidden = false;
    return;
  }
  elements.metricsMessage.hidden = true;
  elements.metricsWrap.hidden = false;
  const runKeys = new Set(visibleRuns().map(runIdentity));
  for (const metric of state.metrics.filter((metric) => runKeys.has(runIdentity(metric)))) {
    const row = document.createElement("tr");
    const value = numeric(metric.value);
    row.innerHTML = [
      `<td>${escapeHtml(metric.batch)}</td>`,
      `<td>${escapeHtml(metric.case_id || "")}</td>`,
      `<td>${escapeHtml(metric.build || "")}</td>`,
      `<td>${escapeHtml(metric.input_form || "")}</td>`,
      `<td>${escapeHtml(metric.metric_name || metric.metric || "")}</td>`,
      `<td>${escapeHtml(metric.state || "")}</td>`,
      `<td class="mono">${value === null ? escapeHtml(metric.value || "unavailable") : value.toPrecision(8)}</td>`,
      `<td>${escapeHtml(metric.units || "")}</td>`,
      `<td class="mono">${escapeHtml(metric.source_file || "")}</td>`,
      `<td>${escapeHtml(metric.metric_status || metric.status || "review")}</td>`,
    ].join("");
    elements.metricsBody.append(row);
  }
}

function showRunDetails(run) {
  elements.detailPanel.dataset.open = "true";
  elements.detailPanel.hidden = false;
  elements.detailTitle.textContent = `${run.case_id} · ${run.build} · ${run.input_form}`;
  elements.detailSubtitle.textContent = `${run.batch} · ${run.input_file || ""}`;
  elements.detailContent.replaceChildren();

  const meta = document.createElement("div");
  meta.className = "detail-meta";
  for (const [label, value] of [
    ["Build ID", run.build_id],
    ["Extension", run.execution_id],
    ["Input snapshot", run.input_snapshot_directory],
    ["Dependency versions", run.dependency_versions],
    ["Wall time", formatSeconds(run.wall_seconds)],
    ["Input SHA-256", run.input_sha256],
    ["Result HDF5", run.h5_files],
    ["Calculation output", run.out_files || (run.terminal_log ? "terminal.log" : "")],
    ["Missing artifacts", requiredMissing(run).join("|")],
  ]) {
    const item = document.createElement("div");
    item.innerHTML = `<small>${escapeHtml(label)}</small><span class="mono">${escapeHtml(value || "—")}</span>`;
    meta.append(item);
  }
  elements.detailContent.append(meta);
  elements.detailPanel.scrollIntoView({ block: "nearest" });

  const logPath = `${run.batchPath}/${run.terminal_log}`.replace(/^\/+/, "");
  const log = state.files.get(normalizePath(logPath));
  if (log) {
    const heading = document.createElement("h3");
    heading.textContent = "Saved terminal log";
    const pre = document.createElement("pre");
    log.text().then((text) => { pre.textContent = text; });
    elements.detailContent.append(heading, pre);
  } else {
    const notice = document.createElement("p");
    notice.className = "muted";
    notice.textContent = "Log not loaded. Select the complete results folder, including batch artifacts, to view logs.";
    elements.detailContent.append(notice);
  }
}

function exportVisibleCsv() {
  const lines = [RUN_FIELDS.map(csvCell).join(",")];
  for (const run of visibleRuns()) {
    lines.push(RUN_FIELDS.map((field) => csvCell(run[field] ?? "")).join(","));
  }
  downloadText("visible-runs.csv", lines.join("\r\n"), "text/csv");
}

function csvCell(value) {
  const text = String(value);
  return `"${text.replaceAll('"', '""')}"`;
}

function downloadText(filename, content, mimeType) {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([content], { type: mimeType }));
  link.download = filename;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}

function statusTone(status) {
  if (status === "completed") return "ok";
  if (status === "failed" || status === "interrupted") return "fail";
  return "warn";
}

function formatSeconds(value) {
  return Number.isFinite(value) ? `${value.toFixed(2)} s` : "—";
}

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (char) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  })[char]);
}

function showError(error) {
  elements.welcome.hidden = false;
  elements.dashboard.hidden = true;
  const message = error instanceof Error ? error.message : String(error);
  elements.welcome.querySelector("h2").textContent = "Could not load results";
  elements.welcome.querySelector("p").textContent = message;
}

const REVIEW_FIELDS = [
  "batch", "case_id", "build", "build_id", "input_form", "attempt", "h5_path",
  "h5_sha256", "review_status", "reviewed_at", "reviewer", "opens_correctly",
  "geometry_correct", "expected_data_accessible", "notes",
];
const REVIEW_STATUSES = ["not_reviewed", "passed", "issues", "not_applicable"];

function reviewKey(record) {
  return JSON.stringify([record.batch, record.case_id, record.build,
    record.input_form, record.attempt, record.h5_path]);
}

function importReviews(rows) {
  const incoming = new Map();
  for (const row of rows) {
    if (!REVIEW_FIELDS.every((field) => Object.hasOwn(row, field))
      || !REVIEW_STATUSES.includes(row.review_status)
      || !/^[a-f0-9]{64}$/.test(row.h5_sha256)) {
      throw new Error("Invalid reviews CSV: required columns, valid status and SHA-256 are required.");
    }
    incoming.set(reviewKey(row), row);
  }
  for (const [key, row] of incoming) state.reviews.set(key, row);
}

function reviewStatus(artifact, review) {
  if (!review) return "Not reviewed";
  if (!artifact.current_hash) return `Unverified (${artifact.hash_status})`;
  if (review.h5_sha256 !== artifact.current_hash) return "Stale: HDF5 changed";
  return review.review_status.replaceAll("_", " ");
}

function renderReviews() {
  const body = document.querySelector("#reviews-body");
  body.replaceChildren();
  const visible = new Set(visibleRuns());
  for (const artifact of state.artifacts) {
    if (![...visible].some((run) => run.batch === artifact.batch
      && run.case_id === artifact.case_id && run.build === artifact.build
      && run.input_form === artifact.input_form && run.attempt === artifact.attempt)) continue;
    const review = state.reviews.get(reviewKey(artifact));
    const row = document.createElement("tr");
    row.innerHTML = [
      `<td>${escapeHtml(artifact.batch)}<br>${escapeHtml(artifact.case_id)}</td>`,
      `<td>${escapeHtml(artifact.build)} / ${escapeHtml(artifact.input_form)} / ${escapeHtml(artifact.attempt)}</td>`,
      `<td class="mono">${escapeHtml(artifact.h5_path)}</td>`,
      `<td>${escapeHtml(reviewStatus(artifact, review))}</td>`,
      `<td>${escapeHtml(review?.reviewer || "")}<br>${escapeHtml(review?.reviewed_at || "")}</td>`,
      `<td>${escapeHtml(review?.notes || "")}</td>`,
      "<td></td>",
    ].join("");
    const button = document.createElement("button");
    button.className = "secondary-button";
    button.textContent = artifact.hash_status === "Hash pending" ? "Verify & review"
      : artifact.current_hash ? "Review" : artifact.hash_status;
    button.disabled = !artifact.current_hash && artifact.hash_status !== "Hash pending";
    button.addEventListener("click", async () => {
      if (!artifact.current_hash) {
        button.disabled = true;
        button.textContent = "Hashing…";
        try {
          const file = state.files.get(normalizePath(`${artifact.batchPath}/${artifact.h5_path}`));
          const digest = await crypto.subtle.digest("SHA-256", await file.arrayBuffer());
          artifact.current_hash = Array.from(new Uint8Array(digest), (byte) =>
            byte.toString(16).padStart(2, "0")).join("");
          artifact.hash_status = "Verified";
        } catch (error) {
          artifact.hash_status = `Hash failed: ${error.message || error}`;
          renderReviews();
          return;
        }
      }
      if (!state.artifacts.includes(artifact)) return;
      renderReviews();
      editReview(artifact);
    });
    row.lastElementChild.append(button);
    body.append(row);
  }
  document.querySelector("#review-save-state").textContent = state.dirtyBatches.size
    ? `Unexported changes: ${[...state.dirtyBatches].join(", ")}`
    : "No unexported changes (keep exported CSVs on disk)";
}

function editReview(artifact) {
  const form = document.querySelector("#review-form");
  if (!form.hidden && !window.confirm("Discard the current review form edits?")) return;
  state.editingArtifact = artifact;
  const review = state.reviews.get(reviewKey(artifact));
  const valid = review && review.h5_sha256 === artifact.current_hash;
  form.reset();
  form.elements.namedItem("review_status").value = valid ? review.review_status : "not_reviewed";
  for (const field of ["reviewer", "notes"]) form.elements.namedItem(field).value = review?.[field] || "";
  for (const field of ["opens_correctly", "geometry_correct", "expected_data_accessible"]) {
    form.elements.namedItem(field).checked = Boolean(valid && review[field] === "true");
  }
  document.querySelector("#review-artifact").textContent = `${artifact.batch} / ${artifact.h5_path} | SHA-256: ${artifact.current_hash}`;
  form.hidden = false;
  form.scrollIntoView({ block: "center" });
}

document.querySelector("#review-form").addEventListener("submit", (event) => {
  event.preventDefault();
  const form = event.target;
  const artifact = state.editingArtifact;
  const review = Object.fromEntries(REVIEW_FIELDS.map((field) => [field, artifact[field] || ""]));
  review.h5_sha256 = artifact.current_hash;
  review.reviewed_at = new Date().toISOString();
  for (const field of ["review_status", "reviewer", "notes"]) {
    review[field] = form.elements.namedItem(field).value;
  }
  for (const field of ["opens_correctly", "geometry_correct", "expected_data_accessible"]) {
    review[field] = String(form.elements.namedItem(field).checked);
  }
  if (review.review_status === "passed" && ["opens_correctly", "geometry_correct",
    "expected_data_accessible"].some((field) => review[field] !== "true")) {
    window.alert("A passed review requires all three checks. Otherwise record issues or not applicable.");
    return;
  }
  state.reviews.set(reviewKey(review), review);
  state.dirtyBatches.add(artifact.batch);
  form.hidden = true;
  renderReviews();
});

document.querySelector("#review-cancel").addEventListener("click", () => {
  document.querySelector("#review-form").hidden = true;
});

document.querySelector("#review-export").addEventListener("click", () => {
  const batch = document.querySelector("#review-batch").value;
  if (!batch) {
    window.alert("Choose the batch to export.");
    return;
  }
  const rows = [...state.reviews.values()].filter((review) => review.batch === batch);
  downloadText(`${batch}-reviews.csv`, [
    REVIEW_FIELDS.map(csvCell).join(","),
    ...rows.map((row) => REVIEW_FIELDS.map((field) => csvCell(row[field] || "")).join(",")),
  ].join("\r\n"), "text/csv");
  state.dirtyBatches.delete(batch);
  renderReviews();
});

document.querySelector("#review-import").addEventListener("change", async (event) => {
  const errorElement = document.querySelector("#review-error");
  try {
    const file = event.target.files[0];
    if (!file) return;
    if (state.dirtyBatches.size && !window.confirm("Imported records may replace unexported reviews. Continue?")) return;
    importReviews(parseCsv(await file.text()));
    errorElement.hidden = true;
    renderReviews();
  } catch (error) {
    errorElement.textContent = `Review import failed: ${error.message || error}`;
    errorElement.hidden = false;
  } finally {
    event.target.value = "";
  }
});

window.addEventListener("beforeunload", (event) => {
  if (state.dirtyBatches.size || !document.querySelector("#review-form").hidden) {
    event.preventDefault();
    event.returnValue = "";
  }
});

let activeTab = "prepare";
let pairResults = [];
let selectedPair = null;

function switchTab(tab) {
  activeTab = tab;
  for (const panel of document.querySelectorAll("[data-panel]")) {
    panel.hidden = !panel.dataset.panel.split(" ").includes(tab)
      || (panel.dataset.runView && panel.dataset.runView !== document.querySelector("#run-view").value)
      || (panel.id === "detail-panel" && !panel.dataset.open);
  }
  for (const button of document.querySelectorAll("[data-tab]")) {
    button.setAttribute("aria-pressed", String(button.dataset.tab === tab));
  }
}
switchTab(activeTab);
document.querySelector("#run-view").addEventListener("change", () => switchTab(activeTab));
for (const button of document.querySelectorAll("[data-tab]")) {
  button.addEventListener("click", () => switchTab(button.dataset.tab));
}

function runIdentity(record) {
  return JSON.stringify([record.batch, record.case_id, record.build,
    record.input_form, record.attempt || "1"]);
}

function selectorIdentity(record) {
  return JSON.stringify([record.batch, record.build, record.input_form]);
}

function populatePairSelectors() {
  const variants = new Map();
  for (const run of state.runs) {
    variants.set(selectorIdentity(run), `${run.batch} · ${run.build} · ${run.input_form}`);
  }
  for (const id of ["pair-a", "pair-b"]) {
    const select = document.querySelector(`#${id}`);
    const previous = select.value;
    select.replaceChildren();
    for (const [value, label] of [...variants].sort(([a], [b]) => b.localeCompare(a))) {
      select.add(new Option(label, value));
    }
    if (variants.has(previous)) select.value = previous;
  }
  const a = document.querySelector("#pair-a");
  const b = document.querySelector("#pair-b");
  if (a.value && a.value === b.value) {
    const [batch, build, form] = JSON.parse(a.value);
    const partner = JSON.stringify([batch, build, form === "python" ? "inp" : "python"]);
    if (variants.has(partner)) {
      a.value = JSON.stringify([batch, build, "python"]);
      b.value = JSON.stringify([batch, build, "inp"]);
    } else if (b.options.length > 1) b.selectedIndex = 1;
  }
  renderPairs();
  switchTab(activeTab);
}

function informationalStatus(status) {
  return status === "Not in scope" || status.endsWith("-only");
}

function buildPairs(a, b, tolerance) {
  const latestOnly = document.querySelector("#pair-attempts").value === "latest";
  const manifestCases = new Map(preparationManifest.map((row) => [row.case_id, row]));
  // A form that the current manifest no longer lists (e.g. a dropped .inp) is history, not a partner.
  const formListed = (run) => {
    const row = manifestCases.get(run.case_id);
    if (!row) return true;
    return Boolean(run.input_form === "python" ? row.python_file : row.inp_file);
  };
  const matching = (selection) => {
    const runs = state.runs.filter((run) => selectorIdentity(run) === selection && formListed(run));
    if (!latestOnly) return runs;
    const latest = new Map();
    for (const run of runs) {
      const previous = latest.get(run.case_id);
      if (!previous || Number(run.attempt || 1) > Number(previous.attempt || 1)) latest.set(run.case_id, run);
    }
    return [...latest.values()];
  };
  const left = matching(a);
  const right = matching(b);
  const caseKey = (run) => JSON.stringify([run.case_id, latestOnly ? "" : run.attempt || "1"]);
  const keys = [...new Set([...left, ...right].map(caseKey))];
  const metricGroups = new Map();
  const scope = document.querySelector("#pair-scope").value;
  const source = document.querySelector("#pair-source").value;
  const sourceMetrics = state.metrics.filter((metric) => (metric.source_kind || "text") === source);
  const extractionErrors = new Set(sourceMetrics.filter((metric) =>
    metric.metric_name === "extraction_status").map(runIdentity));
  for (const metric of sourceMetrics) {
    if (metric.metric_name === "extraction_status" || metric.metric_name === "extraction_warning") {
      // Keep extraction problems visible in every scope.
    } else if (scope !== "all" && metricFamily(metric) !== scope) continue;
    const key = runIdentity(metric);
    if (!metricGroups.has(key)) metricGroups.set(key, []);
    metricGroups.get(key).push(metric);
  }
  return keys.map((key) => {
    const leftRuns = left.filter((run) => caseKey(run) === key);
    const rightRuns = right.filter((run) => caseKey(run) === key);
    const reference = leftRuns[0];
    const other = rightRuns[0];
    const rows = compareMetricSets(
      reference ? metricGroups.get(runIdentity(reference)) || [] : [],
      other ? metricGroups.get(runIdentity(other)) || [] : [], tolerance,
    );
    const differences = rows.filter((row) => row.status === "difference").length;
    const incomplete = rows.filter((row) => !["difference", "within tolerance"].includes(row.status)).length;
    const failed = [reference, other].some((run) => run && runHasIssue(run));
    const [, , selectedFormA] = JSON.parse(a);
    const [, , selectedFormB] = JSON.parse(b);
    const crossForm = selectedFormA !== selectedFormB;
    const sample = reference || other;
    const manifestRow = manifestCases.get(sample.case_id);
    const singleForm = crossForm && (manifestRow
      ? !(manifestRow.python_file && manifestRow.inp_file)
      : !state.runs.some((run) => run.case_id === sample.case_id
        && run.input_form !== sample.input_form && run.batch === sample.batch));
    let status = "Within tolerance";
    if (leftRuns.length > 1 || rightRuns.length > 1) status = "Ambiguous attempts";
    else if ((!reference || !other) && singleForm) status = `${sample.input_form === "python" ? "Python" : ".inp"}-only`;
    else if (!reference || !other) status = "Missing partner";
    else if (failed) status = "Run failed / incomplete";
    else if (!rows.length) status = "Not in scope";
    else if (incomplete || [reference, other].some((run) =>
      extractionErrors.has(runIdentity(run)))) status = "Incomplete metrics";
    else if (differences) status = "Numerical differences";
    const [case_id, sharedAttempt] = JSON.parse(key);
    const attempt = sharedAttempt || `${reference?.attempt || "–"}/${other?.attempt || "–"}`;
    const warnings = [reference, other].flatMap((run, index) => {
      if (!run) return [`${index ? "B" : "A"} missing`];
      const result = [];
      if (runHasIssue(run)) result.push(`${index ? "B" : "A"}: ${run.status}`);
      if (requiredMissing(run).length) result.push(`${index ? "B" : "A"}: ${requiredMissing(run).join("|")}`);
      return result;
    });
    if (reference && other && reference.input_form === other.input_form) {
      if (reference.input_sha256 !== other.input_sha256) warnings.push("Input hashes differ");
      if (reference.support_files_sha256 !== other.support_files_sha256) warnings.push("Support-file hashes differ");
    }
    if (reference && other && reference.build_id !== other.build_id) warnings.push("Different build IDs");
    const metadata = ["method", "basis_set", "molecular_charge", "spin_multiplicity", "number_of_atoms", "scf_type"];
    for (const name of metadata) {
      const values = [reference, other].map((run) => run && state.metrics.find((metric) =>
        runIdentity(metric) === runIdentity(run) && metric.source_kind === "hdf5" && metric.metric_name === name)?.value);
      if (values[0] !== undefined && values[1] !== undefined && values[0] !== values[1]) {
        warnings.push(`HDF5 ${name}: A=${values[0]}, B=${values[1]}`);
        status = "System / method mismatch";
      }
    }
    if (source === "hdf5" && reference && other) {
      const geometries = [reference, other].map((run) => state.metrics.filter((metric) =>
        runIdentity(metric) === runIdentity(run) && metric.source_kind === "hdf5"
        && (metric.metric_name.startsWith("stored_atom_coordinate_") || metric.metric_name === "nuclear_charge")));
      const geometryComparison = compareMetricSets(geometries[0], geometries[1], tolerance);
      if (geometryComparison.some((row) => row.status !== "within tolerance")) {
        warnings.push("Stored HDF5 geometry / atom identities differ; inspect the system scope");
      }
    }
    return { case_id, attempt, reference, other, rows, status, differences, incomplete, warnings };
  });
}

function renderPairs() {
  const a = document.querySelector("#pair-a").value;
  const b = document.querySelector("#pair-b").value;
  const summary = document.querySelector("#pair-summary");
  const body = document.querySelector("#pair-body");
  body.replaceChildren();
  document.querySelector("#pair-coverage").textContent = "";
  pairResults = [];
  const tolerances = readFamilyTolerances();
  if (!tolerances) {
    summary.textContent = "Enter finite, non-negative absolute and relative tolerances for every family.";
    return;
  }
  if (!a || !b || a === b) {
    summary.textContent = "Load results and choose two distinct batch / build / input combinations.";
    return;
  }
  pairResults = buildPairs(a, b, (metric) => tolerances[metricFamily(metric)] || tolerances.other);
  const search = document.querySelector("#pair-search").value.toLowerCase().trim();
  const show = document.querySelector("#pair-show").value;
  const visible = pairResults.filter((pair) => pair.case_id.toLowerCase().includes(search)
    && (show === "all" || (show === "differences" ? pair.differences > 0
      : pair.status !== "Within tolerance" && !informationalStatus(pair.status) || pair.warnings.length)));
  const valid = pairResults.filter((pair) => pair.status === "Within tolerance").length;
  const informational = pairResults.filter((pair) => informationalStatus(pair.status)).length;
  summary.textContent = `${valid} within tolerance · ${pairResults.length - valid - informational} need review · ${informational} single-form or not in scope · ${visible.length}/${pairResults.length} shown. Scope: ${document.querySelector("#pair-scope").selectedOptions[0].textContent}. Not scientific approval; VIAMD and artifacts remain separate.`;
  const source = document.querySelector("#pair-source").value;
  const metricRunKeys = new Set(state.metrics.filter((metric) =>
    (metric.source_kind || "text") === source).map(runIdentity));
  const missingMetrics = state.runs.filter((run) =>
    [a, b].includes(selectorIdentity(run)) && !metricRunKeys.has(runIdentity(run))).length;
  document.querySelector("#pair-coverage").textContent = missingMetrics
    ? `${missingMetrics} selected attempts have no ${source} metrics CSV rows. Regenerate with the HDF5 extractor after the batch finishes, then reselect the folder. Older text-only CSVs cannot validate saved HDF5 results.`
    : "Metrics CSV rows are available for all selected attempts. Matching metrics do not prove unprinted properties are present.";
  for (const pair of visible.sort((a, b) =>
    Number(a.status === "Within tolerance") - Number(b.status === "Within tolerance")
    || b.differences - a.differences || a.case_id.localeCompare(b.case_id))) {
    const row = document.createElement("tr");
    row.tabIndex = 0;
    row.setAttribute("role", "button");
    const delta = pair.reference && pair.other
      && Number.isFinite(pair.reference.wall_seconds) && Number.isFinite(pair.other.wall_seconds)
      ? pair.other.wall_seconds - pair.reference.wall_seconds : null;
    row.innerHTML = [
      `<td><strong>${escapeHtml(pair.case_id)}</strong> <span class="muted">#${escapeHtml(pair.attempt)}</span></td>`,
      `<td><span class="badge ${pair.status === "Within tolerance" ? "ok" : pair.differences ? "fail" : informationalStatus(pair.status) ? "" : "warn"}">${escapeHtml(pair.status)}</span></td>`,
      `<td>${pair.rows.length} · ${pair.differences} Δ · ${pair.incomplete} missing/uncertain</td>`,
      `<td class="mono">${formatSeconds(pair.reference?.wall_seconds)}</td>`,
      `<td class="mono">${formatSeconds(pair.other?.wall_seconds)}</td>`,
      `<td class="mono">${delta === null ? "—" : `${delta >= 0 ? "+" : ""}${delta.toFixed(2)} s`}</td>`,
      `<td class="warning-cell">${escapeHtml(pair.warnings.join("; ") || "—")}</td>`,
    ].join("");
    row.addEventListener("click", () => openPair(pair));
    row.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        openPair(pair);
      }
    });
    body.append(row);
  }
  if (!visible.length) {
    const row = document.createElement("tr");
    row.innerHTML = '<td colspan="7">No systems match this selection. Check filters or load metrics for these batches.</td>';
    body.append(row);
  }
}

function openPair(pair) {
  selectedPair = pair;
  document.querySelector("#pair-title").textContent = `${pair.case_id} · attempt ${pair.attempt} · ${pair.status}`;
  document.querySelector("#pair-context").textContent =
    `A: ${document.querySelector("#pair-a").selectedOptions[0].textContent} → B: ${document.querySelector("#pair-b").selectedOptions[0].textContent}. ${pair.warnings.join("; ")}`;
  document.querySelector("#pair-metric-search").value = "";
  document.querySelector("#pair-metric-issues").checked = false;
  document.querySelector("#pair-log").hidden = true;
  renderPairDetails();
  document.querySelector("#pair-dialog").showModal();
}

function renderPairDetails() {
  if (!selectedPair) return;
  const body = document.querySelector("#pair-detail-body");
  body.replaceChildren();
  const search = document.querySelector("#pair-metric-search").value.toLowerCase();
  const issuesOnly = document.querySelector("#pair-metric-issues").checked;
  const rows = selectedPair.rows.filter((row) =>
    `${row.sample.metric_name} ${row.sample.state || ""} ${row.family}`.toLowerCase().includes(search)
    && (!issuesOnly || row.status !== "within tolerance"));
  for (const metric of rows) {
    const row = document.createElement("tr");
    row.innerHTML = [
      `<td title="${escapeHtml(`A: ${metric.left?.source_file || "missing"}:${metric.left?.source_dataset || ""}; B: ${metric.right?.source_file || "missing"}:${metric.right?.source_dataset || ""}`)}">${escapeHtml(metric.sample.metric_name)} ${escapeHtml(metric.sample.state || "")} <span class="muted">#${escapeHtml(metric.sample.occurrence || "1")}</span></td>`,
      `<td>${escapeHtml(metric.family)}${metric.signFree ? ' <span class="badge" title="Phase-arbitrary: compared by magnitude">sign-free</span>' : ""}</td>`,
      `<td>${escapeHtml(metric.sample.units || "")}</td>`,
      `<td class="mono">${escapeHtml(metric.left?.value ?? "—")}</td>`,
      `<td class="mono">${escapeHtml(metric.right?.value ?? "—")}</td>`,
      `<td class="mono">${metric.delta === null ? "—" : metric.delta.toExponential(4)}</td>`,
      `<td class="mono">${metric.relative === null ? "—" : `${(100 * metric.relative).toPrecision(4)}%`}</td>`,
      `<td><span class="badge ${metric.status === "within tolerance" ? "ok" : "warn"}">${escapeHtml(metric.status)}</span></td>`,
    ].join("");
    body.append(row);
  }
  if (!rows.length) body.innerHTML = '<tr><td colspan="8">No metrics to display. Generate metrics.csv or adjust the metric filter.</td></tr>';
}

for (const id of ["pair-a", "pair-b", "pair-show", "pair-scope", "pair-source", "pair-attempts"]) {
  document.querySelector(`#${id}`).addEventListener("change", renderPairs);
}
const familyLabels = {
  energy: "Energies", system: "System / geometry / method", settings: "Input settings",
  orbital: "Orbital energies", excitation: "Excitations / transition moments",
  response: "Response functions", spectroscopy: "Spectra (CPP, TPA, XAS, RIXS)",
  vibration: "Vibrations / Raman", geometry: "Optimisation / scan / IRC",
  property: "Properties (dipoles, charges, LoProp)", convergence: "Iteration counts",
  other: "Other / unclassified",
};
for (const family of METRIC_FAMILIES) {
  const option = new Option(familyLabels[family] || family, family);
  document.querySelector("#pair-scope").append(option);
}
document.querySelector("#pair-scope").value = "energy";
document.querySelector("#pair-source").value = "hdf5";

function fillFamilyTolerances() {
  const body = document.querySelector("#pair-tolerance-body");
  body.replaceChildren();
  for (const family of METRIC_FAMILIES) {
    const [absolute, relative] = DEFAULT_FAMILY_TOLERANCES[family];
    const row = document.createElement("tr");
    row.innerHTML = `<td>${escapeHtml(familyLabels[family] || family)}</td>`
      + `<td><input type="number" min="0" step="any" data-family="${family}" data-kind="0" value="${absolute}" aria-label="${family} absolute tolerance"></td>`
      + `<td><input type="number" min="0" step="any" data-family="${family}" data-kind="1" value="${relative}" aria-label="${family} relative tolerance"></td>`;
    body.append(row);
  }
}

function readFamilyTolerances() {
  const result = {};
  for (const input of document.querySelectorAll("#pair-tolerance-body input")) {
    const value = numeric(input.value);
    if (value === null || value < 0) return null;
    (result[input.dataset.family] ||= [0, 0])[Number(input.dataset.kind)] = value;
  }
  return result.other ? result : null;
}

fillFamilyTolerances();
document.querySelector("#pair-tolerance-body").addEventListener("input", renderPairs);
document.querySelector("#pair-tolerance-reset").addEventListener("click", () => {
  fillFamilyTolerances();
  renderPairs();
});
for (const id of ["pair-search"]) {
  document.querySelector(`#${id}`).addEventListener("input", renderPairs);
}
for (const id of ["pair-metric-search", "pair-metric-issues"]) {
  document.querySelector(`#${id}`).addEventListener("input", renderPairDetails);
}
document.querySelector("#pair-swap").addEventListener("click", () => {
  const a = document.querySelector("#pair-a");
  const b = document.querySelector("#pair-b");
  [a.value, b.value] = [b.value, a.value];
  renderPairs();
});
document.querySelector("#pair-close").addEventListener("click", () => document.querySelector("#pair-dialog").close());
let logRequest = 0;
for (const [id, side] of [["pair-log-a", "reference"], ["pair-log-b", "other"]]) {
  document.querySelector(`#${id}`).addEventListener("click", async () => {
    const request = ++logRequest;
    const pre = document.querySelector("#pair-log");
    const run = selectedPair?.[side];
    const file = run && state.files.get(normalizePath(`${run.batchPath}/${run.terminal_log}`));
    pre.hidden = false;
    pre.textContent = file ? "Loading saved log…" : "Saved log not loaded for this side. Select the full batch folder to inspect logs.";
    if (file) {
      try {
        const text = await file.text();
        if (request === logRequest) pre.textContent = text;
      } catch (error) {
        if (request === logRequest) pre.textContent = `Could not read log: ${error.message || error}`;
      }
    }
  });
}
document.querySelector("#pair-log-hide").addEventListener("click", () => {
  logRequest += 1;
  document.querySelector("#pair-log").hidden = true;
});
document.querySelector("#pair-export").addEventListener("click", () => {
  if (!pairResults.length) {
    window.alert("Choose a valid comparison with recorded attempts before exporting.");
    return;
  }
  const fields = ["case_id", "attempt", "reference", "other", "validation", "warnings",
    "metric_name", "state", "occurrence", "units", "a_value", "b_value",
    "delta", "metric_status", "metric_family", "sign_free", "absolute_tolerance", "relative_tolerance", "a_source", "b_source", "scope",
    "a_build_id", "b_build_id", "a_input_sha256", "b_input_sha256", "source_kind", "a_dataset", "b_dataset"];
  const rows = pairResults.flatMap((pair) => (pair.rows.length ? pair.rows : [null]).map((metric) => [
    pair.case_id, pair.attempt, document.querySelector("#pair-a").value,
    document.querySelector("#pair-b").value, pair.status, pair.warnings.join("; "),
    metric?.sample.metric_name || "", metric?.sample.state || "",
    metric?.sample.occurrence || "", metric?.sample.units || "",
    metric?.left?.value ?? "", metric?.right?.value ?? "", metric?.delta ?? "",
    metric?.status || "no_metrics", metric?.family || "", metric?.signFree ? "true" : "",
    metric?.absoluteTolerance ?? "", metric?.relativeTolerance ?? "", metric?.left?.source_file || "",
    metric?.right?.source_file || "", document.querySelector("#pair-scope").value,
    pair.reference?.build_id || "", pair.other?.build_id || "",
    pair.reference?.input_sha256 || "", pair.other?.input_sha256 || "",
    document.querySelector("#pair-source").value, metric?.left?.source_dataset || "", metric?.right?.source_dataset || "",
  ].map(csvCell).join(",")));
  downloadText("comparison.csv", [fields.map(csvCell).join(","), ...rows].join("\r\n"), "text/csv");
});

let preparationManifest = [];
document.querySelector("#prepare-manifest").addEventListener("change", async (event) => {
  const report = document.querySelector("#prepare-report");
  const select = document.querySelector("#prepare-cases");
  preparationManifest = [];
  select.replaceChildren();
  try {
    if (!event.target.files[0]) return;
    const rows = parseCsv(await event.target.files[0].text());
    if (!rows.length || rows.some((row) => !row.case_id
      || !Object.hasOwn(row, "python_file") || !Object.hasOwn(row, "inp_file")
      || !Object.hasOwn(row, "support_files"))
      || new Set(rows.map((row) => row.case_id)).size !== rows.length) {
      throw new Error("Manifest is empty or has missing columns / duplicate system IDs.");
    }
    preparationManifest = rows;
    for (const row of rows) select.add(new Option(`${row.case_id} - ${row.description}`, row.case_id));
    report.textContent = `${rows.length} systems loaded. The runner will verify this manifest against docs/input_files.md.`;
    renderSummary();
    renderRuns();
    renderPairs();
  } catch (error) {
    report.textContent = `Manifest load failed: ${error.message || error}`;
  }
});

function shellQuote(value) {
  return `'${String(value).replaceAll("'", "'\\''")}'`;
}

document.querySelector("#prepare-form").addEventListener("input", () => {
  document.querySelector("#prepare-command").hidden = true;
});

document.querySelector("#prepare-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.target;
  const report = document.querySelector("#prepare-report");
  const output = document.querySelector("#prepare-command");
  output.hidden = true;
  try {
    const chosen = new Set(Array.from(document.querySelector("#prepare-cases").selectedOptions,
      (option) => option.value));
    const cases = preparationManifest.filter((row) => chosen.has(row.case_id));
    if (!cases.length) throw new Error("Load the manifest and select systems.");
    const values = new FormData(form);
    const build = values.get("build");
    const buildId = String(values.get("build_id")).trim();
    if (!buildId || !String(values.get("python_prefix")).trim()
      || !String(values.get("vlx_prefix")).trim()) {
      throw new Error("Build ID and command prefixes cannot be blank.");
    }
    const repeat = Number(values.get("repeat"));
    const threads = Number(values.get("threads"));
    if (![repeat, threads].every((value) => Number.isSafeInteger(value) && value > 0)) {
      throw new Error("Repetitions and threads must be positive integers.");
    }
    const inputFiles = new Map(Array.from(document.querySelector("#prepare-inputs").files,
      (file) => [normalizePath(file.webkitRelativePath).split("/").slice(1).join("/"), file]));
    const hashes = new Map();
    const hashFile = async (name) => {
      if (!hashes.has(name)) {
        const file = inputFiles.get(name);
        if (!file) throw new Error(`Input/support file not loaded: ${name}`);
        const digest = await crypto.subtle.digest("SHA-256", await file.arrayBuffer());
        hashes.set(name, Array.from(new Uint8Array(digest),
          (byte) => byte.toString(16).padStart(2, "0")).join(""));
      }
      return hashes.get(name);
    };
    const matches = [];
    let attempts = 0;
    for (const row of cases) {
      const support = [];
      for (const name of (row.support_files || "").split("|").map((item) => item.trim()).filter(Boolean)) {
        support.push(`${name}:${await hashFile(name)}`);
      }
      const formChoice = values.get("input_form");
      for (const [inputForm, filename] of [["python", row.python_file], ["inp", row.inp_file]]) {
        if (!filename || (formChoice !== "all" && formChoice !== inputForm)) continue;
        attempts += repeat;
        const hash = await hashFile(filename);
        for (const previous of state.runs) {
          if (previous.case_id === row.case_id && previous.build === build
            && previous.build_id === buildId && previous.input_form === inputForm
            && previous.input_sha256 === hash && previous.support_files_sha256 === support.join("|")) {
            matches.push(`${row.case_id} / ${inputForm}: ${previous.batch}, ${previous.status}, attempt ${previous.attempt}`);
          }
        }
      }
    }
    if (!attempts) throw new Error("No selected systems have the requested input form.");
    const command = [
      "python tools/example_validation/run.py",
      "--build", shellQuote(build),
      "--input-form", shellQuote(values.get("input_form")),
      "--repeat", String(repeat),
      `--${build}-build-id`, shellQuote(buildId),
      `--${build}-python`, shellQuote(values.get("python_prefix")),
      `--${build}-vlx`, shellQuote(values.get("vlx_prefix")),
      ...cases.flatMap((row) => ["--case", shellQuote(row.case_id)]),
    ].join(" ");
    const environment = `OMP_NUM_THREADS=${threads} MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VELOXCHEM_NUM_THREADS=${threads}`;
    report.textContent = `${attempts} planned attempts. ${state.runs.length
      ? "Duplicate check covers loaded history only; matching inputs/builds may differ in resource settings."
      : "No history loaded: duplicate check is incomplete."}${matches.length
      ? ` Matching prior attempts:\n${matches.join("\n")}` : " No matching prior input/build hashes found."}`;
    const blocked = matches.length && !form.elements.namedItem("allow_rerun").checked;
    output.textContent = `# Plan only (no calculation)\n${environment} ${command}\n\n${blocked
      ? "# Execution command withheld: explicitly confirm reruns or change the selection."
      : `# Execute only after checking the plan and freeing the Beast\n${environment} ${command} --execute`}`;
    output.hidden = false;
  } catch (error) {
    report.textContent = `Preparation failed: ${error.message || error}`;
  }
});
