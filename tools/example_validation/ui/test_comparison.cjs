const assert = require("node:assert/strict");
const { compareMetricSets } = require("./comparison.js");
const metric = (value, extra = {}) => ({
  metric_name: "total_energy", value, units: "a.u.", ...extra,
});
assert.equal(compareMetricSets([metric("-5")], [metric("-5")], 0, 0)[0].status, "within tolerance");
assert.equal(compareMetricSets([metric("-5")], [metric("-4")], 1e-6, 1e-6)[0].status, "difference");
assert.equal(compareMetricSets([metric("-5")], [], 0, 0)[0].status, "missing");
assert.equal(compareMetricSets([metric("-5")], [metric("-5", {units: "eV"})], 0, 0).length, 2);
assert.equal(compareMetricSets([metric("0")], [metric("0")], 0, 0)[0].relative, 0);
assert.equal(compareMetricSets([metric("")], [metric("0")], 0, 0)[0].status, "non-numeric");
assert.equal(compareMetricSets([metric("1"), metric("2")], [metric("1")], 0, 0)[0].status, "ambiguous");
assert.equal(compareMetricSets([metric("1", {state: "S1"})], [metric("1", {state: "S2"})], 0, 0).length, 2);
assert.equal(compareMetricSets([metric("1", {occurrence: "1"}), metric("2", {occurrence: "2"})],
  [metric("1", {occurrence: "1"}), metric("2.1", {occurrence: "2"})], 0, 0)[1].status, "difference");
assert.equal(compareMetricSets([metric("B3LYP", {units: "label"})],
  [metric("HF", {units: "label"})], 0, 0)[0].status, "difference");
assert.equal(compareMetricSets([metric("B3LYP", {units: "label"})],
  [metric("B3LYP", {units: "label"})], 0, 0)[0].status, "within tolerance");
console.log("11 comparison checks passed");
const extra = require("./comparison.js");
const fam = (m) => extra.DEFAULT_FAMILY_TOLERANCES[extra.metricFamily(m)];
assert.equal(extra.metricFamily({metric_name: "log_total_energy"}), "energy");
assert.equal(extra.metricFamily({metric_name: "foo", metric_family: "vibration"}), "vibration");
assert.equal(extra.metricFamily({metric_name: "unknown"}), "other");
const dip = (value) => metric(value, {metric_name: "electric_transition_dipole_x", metric_family: "excitation", phase_arbitrary: "true"});
let row = compareMetricSets([dip("0.5")], [dip("-0.5")], fam)[0];
assert.equal(row.status, "within tolerance"); assert.equal(row.signFree, true);
assert.equal(compareMetricSets([metric("0.5", {metric_family: "excitation"})], [metric("-0.5", {metric_family: "excitation"})], fam)[0].status, "difference");
row = compareMetricSets([metric("100", {metric_family: "vibration"})], [metric("100.005", {metric_family: "vibration"})], fam)[0];
assert.equal(row.status, "within tolerance"); assert.equal(row.absoluteTolerance, 1e-2);
assert.equal(compareMetricSets([metric("-5", {metric_family: "energy"})], [metric("-5.00001", {metric_family: "energy"})], fam)[0].status, "difference");
assert.equal(compareMetricSets([metric("w", {metric_name: "extraction_warning"})], [], fam).length, 0);
console.log("8 family checks passed");
