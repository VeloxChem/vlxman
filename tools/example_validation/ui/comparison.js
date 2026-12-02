"use strict";

const METRIC_FAMILIES = ["energy", "system", "settings", "orbital", "excitation", "response",
  "spectroscopy", "vibration", "geometry", "property", "convergence", "other"];

// Default [absolute, relative] tolerance per family; editable in the console.
const DEFAULT_FAMILY_TOLERANCES = {
  system: [1e-6, 0], settings: [0, 1e-10], energy: [1e-6, 0], orbital: [1e-5, 0],
  excitation: [1e-5, 1e-4], response: [1e-4, 1e-4], spectroscopy: [1e-4, 1e-3],
  vibration: [1e-2, 1e-4], geometry: [1e-5, 0], property: [1e-4, 1e-4],
  convergence: [0, 0], other: [1e-6, 1e-6],
};

// Metrics extracted before the metric_family column existed.
const LEGACY_FAMILY_RULES = [
  [/^(total|electronic|nuclear_repulsion|reduced_basis_scf)_energy$/, "energy"],
  [/^(excitation_energy|oscillator_strength|rotatory_strength)$/, "excitation"],
  [/^(ground_state_dipole_|esp_charge|resp_charge)/, "property"],
  [/^(basis_set|method|scf_type|molecular_charge|spin_multiplicity|number_of_atoms|nuclear_charge|stored_atom_coordinate_)/, "system"],
  [/^(optimization|last_optimization_path_|final_geometry_)/, "geometry"],
  [/^(vibrational_frequency|ir_intensity)$/, "vibration"],
  [/^electric_field_/, "settings"],
  [/^(c6_coefficient|static_polarizability)$/, "response"],
];

function metricFamily(metric) {
  if (metric?.metric_family) return metric.metric_family;
  const name = String(metric?.metric_name || "").replace(/^log_/, "");
  for (const [pattern, family] of LEGACY_FAMILY_RULES) if (pattern.test(name)) return family;
  return "other";
}

function isPhaseArbitrary(metric) {
  return String(metric?.phase_arbitrary || "").toLowerCase() === "true";
}

function metricIdentity(metric) {
  return JSON.stringify([metric.metric_name, metric.state || "",
    metric.units || "", metric.occurrence || "1"]);
}

// tolerance: either (absolute, relative) numbers or a function(metric) -> [absolute, relative].
function compareMetricSets(left, right, tolerance, relativeTolerance) {
  const toleranceFor = typeof tolerance === "function"
    ? tolerance : () => [tolerance, relativeTolerance];
  const groups = (metrics) => {
    const result = new Map();
    for (const metric of metrics) {
      if (metric.metric_name === "extraction_status" || metric.metric_name === "extraction_warning") continue;
      const key = metricIdentity(metric);
      if (!result.has(key)) result.set(key, []);
      result.get(key).push(metric);
    }
    return result;
  };
  const a = groups(left);
  const b = groups(right);
  const number = (metric) => {
    if (!metric || !String(metric.value ?? "").trim()) return null;
    const value = Number(metric.value);
    return Number.isFinite(value) ? value : null;
  };
  return [...new Set([...a.keys(), ...b.keys()])].map((key) => {
    const leftRows = a.get(key) || [];
    const rightRows = b.get(key) || [];
    const sample = leftRows[0] || rightRows[0];
    const family = metricFamily(sample);
    const signFree = isPhaseArbitrary(sample);
    const [absoluteTolerance, relTolerance] = toleranceFor(sample);
    let leftValue = number(leftRows[0]);
    let rightValue = number(rightRows[0]);
    let status = "within tolerance";
    let delta = null;
    let relative = null;
    if (leftRows.length > 1 || rightRows.length > 1) status = "ambiguous";
    else if (!leftRows.length || !rightRows.length) status = "missing";
    else if (sample.units === "label") {
      if (String(leftRows[0].value).trim().toLowerCase() !== String(rightRows[0].value).trim().toLowerCase()) status = "difference";
    }
    else if (leftValue === null || rightValue === null) status = "non-numeric";
    else {
      const l = signFree ? Math.abs(leftValue) : leftValue;
      const r = signFree ? Math.abs(rightValue) : rightValue;
      delta = r - l;
      const scale = Math.max(Math.abs(l), Math.abs(r));
      relative = scale === 0 ? 0 : Math.abs(delta) / scale;
      if (Math.abs(delta) > absoluteTolerance + relTolerance * scale) status = "difference";
    }
    return { sample, left: leftRows[0], right: rightRows[0], family, signFree,
      absoluteTolerance, relativeTolerance: relTolerance,
      leftValue, rightValue, delta, relative, status };
  });
}

if (typeof module !== "undefined") {
  module.exports = { compareMetricSets, metricIdentity, metricFamily, isPhaseArbitrary,
    METRIC_FAMILIES, DEFAULT_FAMILY_TOLERANCES };
}
