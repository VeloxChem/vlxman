# Example validation runner

This runner compares the curated Python and `.inp` examples with the conda and
master VeloxChem builds. It runs one calculation at a time and shows only
case-level progress in the terminal: system, build, input form (Python or
`.inp`), status, and elapsed time. Calculation stdout/stderr is captured in
the run's `terminal.log`, not echoed to the terminal.

The default invocation is plan-only and never starts a calculation:

```bash
python tools/example_validation/run.py
```

Select cases, input forms, builds, and repetitions without executing:

```bash
python tools/example_validation/run.py \
  --case biphenyl-scf \
  --case pna-ES-dipole \
  --input-form all \
  --repeat 1
```

When the Beast is available and the run is explicitly approved, provide the
actual command prefixes and identifiers for both builds:

```bash
python tools/example_validation/run.py --execute \
  --conda-build-id "vlxsrc conda build <version-or-commit>" \
  --master-build-id "<master source commit>" \
  --conda-python "conda run -n vlxsrc python" \
  --conda-vlx "conda run -n vlxsrc vlx" \
  --master-python "<python command for master build>" \
  --master-vlx "<vlx command for master build>"
```

Command-prefix arguments are split with shell-like quoting but are executed
without a shell. Replace the master placeholders with the actual Beast commands;
the runner deliberately does not guess which installation they refer to.
`--build conda` or `--build master` can limit an approved run to one build.
`--repeat N` repeats each selected case sequentially; the default is one pass.

The manifest mirrors the example rows in `docs/input_files.md`, preserving
their order and description. The runner checks this correspondence before
planning or execution; update the manifest when the documentation table changes.
The documented list contains 40 cases: 35 Python/`.inp` pairs and 5 Python-only
examples. It contains no `.inp`-only examples. Files in `input_files/` that are
not listed in the documentation table are not part of this test manifest. The
excited-state dipole is Python-only: Python state 1 is the intended observable,
and the text input is excluded because it does not represent the same
measurement. Paired cases run both formats; Python-only cases run only Python.

Each invocation gets a fresh timestamped results directory (ignored by Git).
`runs.csv` is updated after every run and records the build ID, input hashes,
wall time, exit status, discovered result HDF5 and `.out` files, and paths to
artifacts. `run_metadata.json` records host, platform, thread environment,
commands, branch/commit, and manifest hash. Each run stores its final result
HDF5 file(s), calculation `.out` file(s), and live terminal log under its own
artifact directory. A `.out` file is optional: examples that print only to the
terminal have their calculation output in `terminal.log`. If the result HDF5 is
absent, the row is marked `completed_missing_artifact`; the runner never
fabricates an output.

Before the next run, all HDF5 files remaining in the isolated work directory
are removed after the primary result HDF5 files have been copied to artifacts.
The cleanup does not touch the archived result HDF5 or any other directory.
Each attempt has a new work directory, so no checkpoint can be reused.

The runner records execution and artifacts; it does not determine scientific
equivalence. The post-run extractor reads saved HDF5 contents, and the local
console compares those metrics with explicit source, scope and tolerance
controls. Numerical agreement does not replace manual scientific/VIAMD review.
Several original Python examples completed but recorded no HDF5 because their
drivers lacked output filenames. Explicit matching filenames were added for
hs276-pe, eth-res, h2o-loprop, xas-cvs, esca-nexafs and esca-rixs so reruns
write the SCF/result data into the isolated attempt directory. The old
`h2o-loprop.inp` attempt also reported too many MPI processes; its retry is
planned separately with one MPI rank.

## Coherence preflight and frozen inputs

Before planning or executing, the runner statically checks both input forms
for every selected pair. `--check-inputs` checks and exits without calculations.
It does not execute/import the example scripts or require VeloxChem:

```bash
python tools/example_validation/run.py --check-inputs
```

The checker handles the curated examples' literal XYZ geometries, atom order,
charge, multiplicity, basis, HF/DFT method, driver/task and explicit settings
(including fields, solvation, constraints, dispersion, RI, state counts,
frequency grids, and vibrational flags). It resolves the known driver defaults
used here; unsupported relevant expressions fail rather than being guessed.
Python `np.arange` is half-open while VeloxChem `.inp` ranges include their
endpoint; equal-looking ranges are not necessarily equal calculation grids.
Shared conformer/embedding files are copied and hashed with the inputs.
The state-1 excited-state dipole is Python-only and is not included in paired
input coherence comparisons.

New executed batches snapshot selected inputs and support files under `inputs/`
before the first calculation. Both forms use that frozen copy, and CSV hashes
describe the files actually run. This does not alter a batch already running
under an older runner.

To append a precise rerun to a completed batch, use `--extend-results` together
with explicit `--rerun CASE:FORM` entries. The extension requires the exact
recorded build ID and command prefixes, creates a new frozen input snapshot,
records dependency versions, assigns the next attempt number and atomically
appends rows to the existing `runs.csv`. Existing rows and artifacts are never
replaced. A lock prevents concurrent extensions; the batch must be finished
before extending it.

Example (plan the intended reruns first; `--execute` is required to launch):

```bash
python tools/example_validation/run.py --execute \
  --confirm-batch-finished \
  --extend-results .example-validation-results/20261031T104249Z \
  --build master --master-build-id d429033 \
  --master-python "mpirun -np 32 python" \
  --master-vlx "mpirun -np 32 vlx" \
  --rerun trityl-uscf:inp --rerun pna-field:inp
```

### Corrections identified in the 20261031T104249Z batch

Original archived results must not be relabeled as corrected calculations:

| Case | Correction to the `.inp` source |
| --- | --- |
| trityl-uscf | PBE0 → B3LYP, matching Python |
| pna-field | B3LYP → HF, matching Python |
| tq-cpp | End the frequency grid at 0.2475, not 0.25 |
| alanine-cpp, methoxirane-ord | End the grid at 0.3475, not 0.35 |
| pna-tpa | Five states, not ten |
| pna-tpacs | Match Python's 0.05–0.1075 grid in steps of 0.0025 |
| acro-raman, acro-rr | Disable the additional default IR task |
| pna-ES-dipole | Exclude the non-equivalent `.inp` form; retain Python state 1 only |
| esca-xps | RI setting removed from both forms; RI is chosen per run (`--ri`) |
| esca-rixs | One photon energy, 10.142812920480777 a.u., matching 276 eV in Python |

The original archived source snapshot (when available) remains the authority for
what actually ran. Current source files are corrected; original attempts are
never relabeled. ESP sampling is already equal via Python's multiline
`update_settings`.

Master is complete in this batch: the original runs plus the 17 corrected
reruns (11 `.inp` forms, excluding the dropped `pna-ES-dipole.inp`, and six
Python forms that lacked HDF5), the one-rank `h2o-loprop.inp` retry and both
`eth-smd` forms. The Python-only `pna-ES-dipole.py` state-1 result is retained;
no input-form replacement is planned.

The `conda` build has no original runs, so the batch script runs the full
manifest suite on it: every listed case/form (74 attempts) plus the one-rank
`h2o-loprop.inp`, matching the 75 latest master attempts.

To run the prepared two-build comparison sequentially on the Beast, use:

```bash
bash tools/example_validation/run_dual_build_batch.sh
```

The script uses `vlxsrc` to run the self-compiled `master` build and `vlxenv`
for the separate `conda` installation. It appends each extension to the
existing batch and stops on the first failed/incomplete extension. If it
stops, inspect `runs.csv` and the attempt logs before deciding what to rerun;
rerunning the whole script adds new attempts for every listed input. An
interrupted attempt directory is preserved, and the runner skips occupied
attempt numbers rather than overwriting them. On restart, the script can remove
a leftover extension lock only when its recorded process ID is no longer
running.

The original `eth-smd` attempts failed with
`TypeError: simple_cycles() got an unexpected keyword argument 'length_bound'`
because `vlxsrc` had NetworkX 2.8.8. NetworkX was upgraded to 3.6.1 with pip
(`pip install --no-deps networkx==3.6.1`, matching `vlxenv`; VeloxChem needs
>= 3.1, < 3.7), and both SMD forms were rerun successfully as attempt 2.

## Choosing RI per run

The curated examples carry no RI setting (the manual shows them without one). To compare RI choices, run
with `--ri` (repeat for both):

```bash
python tools/example_validation/run.py --build conda --ri no-ri --ri ri-jk --case biphenyl-scf
```

Each selected build then runs once per variant, as the separate builds `conda-no-ri` and `conda-ri-jk`, so
the comparison console pairs them like any two builds. The setting is added only to the copy that runs
(`ri: no`/`ri: yes` in `@method settings`, `driver.ri = False/True` after every SCF driver); the frozen
input snapshot is untouched, and `runs.csv` records `ri_variant` and the SHA-256 of the input as run
(`run_input_sha256`). `ri = yes` lets the build choose: RI-JK for HF and hybrid functionals, RI-J for pure
functionals. The saved HDF5 records what was used (`setting_scf_ri*`, including `ri_fallback`).

An example that already sets RI itself is refused, and cases whose Python example creates no SCF driver
(h2o-esp, h2o-resp, pro-resp-bw) are skipped. `--ri` needs a build with the unified `ri` keyword (the
runner checks the installed `scfdriver.py` as text before running), and cannot be combined with
`--extend-results`.

## Extracting metrics from an existing batch

```bash
python tools/example_validation/extract_metrics.py \
  .example-validation-results/<batch-directory>
```

This writes or replaces the batch's `metrics.csv` without launching calculations
or changing `runs.csv`, archived outputs, or HDF5 files. Use `--output <path>` to
write elsewhere. It processes the runs recorded in `runs.csv`; during a batch,
this is a snapshot of finished attempts, not the currently running calculation.
Run the command again once the batch finishes.

The extractor requires `h5py` (install from `requirements-metrics.txt` if absent)
and reads only result HDF5 files explicitly recorded in `runs.csv`. It never
searches work directories for checkpoints, and refuses checkpoint-named files
even if they appear in `runs.csv`. HDF5 is the primary source:

- `total_energy` is precisely `scf/scf_energy` in the saved artifact.
- Basis, method, SCF type, charge, multiplicity, atom identities and stored
  coordinates are included, so matching energies cannot hide method differences.
- Nuclear repulsion, SCF dipole components/norm, available excitation energies
  and strengths, vibrational frequencies/IR intensities, ESP/RESP charges, and
  C6 are extracted from known datasets.
- Optimization-path energies, the last path energy/coordinates, and final XYZ
  geometry are distinct from saved SCF energy. In excited-state optimization,
  the saved SCF energy is not the optimized excited-state energy.
- Since parser version `3-families`, also: response functions (`rsp/response_functions`,
  `rsp/gamma`, real/imaginary parts keyed by operators and frequencies); CPP,
  TPA, XAS and RIXS spectra; transition dipoles/moments and leading NTO weights;
  excited-state dipoles; Raman activities, reduced masses, force constants,
  normal modes and Gibbs free energy; scan/IRC energies; HOMO-2..LUMO+2 orbital
  energies; SCF iteration count; embedding energy; and a sweep of scalar/label
  input settings in `scf/`, `rsp/`, `vib/` and `opt/` (`setting_<group>_<name>`,
  potential files by basename; restart flags and file names excluded).

Each row carries a `metric_family` (system, settings, energy, orbital,
excitation, response, spectroscopy, vibration, geometry, property, convergence)
and a `phase_arbitrary` flag. Phase-arbitrary values (transition dipoles/moments,
normal modes) have an arbitrary sign per state/mode and are compared by magnitude.
Optional datasets with an unexpected layout produce an `extraction_warning` row
instead of failing the file; only missing required datasets produce
`extraction_status` rows, so publication checks are unchanged.

Rows include HDF5 dataset path, source SHA-256, source kind, result scope and
parser version. Unknown/missing required datasets, malformed shapes, unreadable
files and non-finite values are explicit extraction errors. Optional properties
not stored in HDF5 are not invented or inferred from unrelated datasets.

The supplemental text parser always reads the saved `terminal.log` (values
labelled `extracted_from_terminal_log`; the original run status remains
recorded). Archived side `.out` files (for example `*-vib-results.out` or
per-conformer outputs) are parsed too, with the file stem used as the `state`
so their values never collide with terminal-log values; side files without
recognized values are skipped. A missing log or no recognized values at all
produce explicit status rows.

`vlx` sets `print_level = 2` on its drivers when it runs an `.inp` file, while
Python drivers default to 1. The Python examples therefore set
`print_level = 2` on every driver that supports it, so both forms print the same
blocks (for example the ground-state dipole). `print_level` only changes printed
output and is ignored by the input coherence check. `opt_drv.keep_files` is not
mirrored: it only controls where geomeTRIC intermediate files are written.
All text metric names now start with `log_`; they cannot replace saved HDF5
results or be silently paired with them.

Supported metrics are printed total, electronic, nuclear-repulsion, and reduced
basis SCF energies; optimization energies; one-photon excitation energies and
oscillator strengths; ground-state dipoles; static polarizability; SMD/CPCM
solvation, PE contribution and GOSTSHYP pressure energies; quadratic/cubic
response functions (log only); LoProp molecular/atomic polarizabilities and
charges (log only, 4 printed decimals); excited-state dipoles; and SCF/response
solver iteration counts. Reduced
basis energies are labeled separately from total energies. Repeated values are
retained with occurrence numbers per metric, state, and unit: a printed total
energy is not automatically the final optimized energy. Rows preserve input
form, build ID, attempt, state, units, and source file. Extraction does not
establish scientific equivalence or mark failed calculations as successful.

## Reviewing results in the browser

Open `tools/example_validation/ui/index.html` in a Chromium-based browser and
select the `.example-validation-results` folder. The dashboard reads batch
CSVs and terminal logs locally; it does not upload files or start calculations.
You can select the results folder again after a run to refresh the dashboard.

The timing comparison table reports median timings across repeated attempts,
comparing builds within a batch and the same build across batches. Timing
outliers are identified within each batch, system, build, and input form; these
flags are for investigation and do not indicate scientific equivalence. The
dashboard can display a `metrics.csv` generated by the post-run extractor.
The runner does not yet extract scientific metrics during calculations.

### Compact comparison workspace

The console has four tabs: Compare, Runs & logs, VIAMD review, and Prepare run.
Tables scroll inside bounded panels; selecting a system opens a metric detail
dialog rather than a long report below the dashboard.
Runs & logs has a view selector for the run list, timing overview or raw metrics,
so those tables are not stacked in a long page.

In Compare, choose Reference A and Compare B. Each selector identifies a batch,
build, and input form:

- Within a batch: select the same batch/build, Python in A and `.inp` in B.
- Across batches: select the same input form in two different batches.
- Across builds: select two builds, keeping the batch/input form as appropriate.

The default source is HDF5 saved results with the Energies scope. The scope
selector lists every metric family, plus All metric families; choose System /
geometry / method to inspect metadata and coordinates. Older `metrics.csv` files
without a family column are mapped from their metric names.
Choose Printed log sequences explicitly for supplemental text values; older
text-only metrics CSVs cannot validate HDF5 results. HDF5 method/system metadata
mismatches block a within-tolerance result even in the energy-only scope.

The default pair is Python versus `.inp` when both are present. By default the
latest attempt of each system is paired, so corrected reruns replace superseded
attempts; choose "Same attempt number" to pair attempts literally. Load the
current `manifest.csv` (Prepare run) so forms the manifest no longer lists,
such as the dropped `pna-ES-dipole.inp`, are excluded from pairing and
single-form systems are labelled Python-only / .inp-only. Missing partners for
paired systems remain visible. Search by system
or show only numerical differences / cases needing attention. Select a row to
see both printed values, absolute and relative differences, state, occurrence,
units and source paths. The dialog can also show either side's saved terminal
log. Runs & logs filters also apply to its raw scientific metrics table.
Single-input examples naturally have no Python/`.inp` partner; that is not
treated as numerical validation or assumed to be a calculation failure.

Numerical screening is automatic and scoped to the selected metric family. All nonempty metric pairs in that scope must match within the
displayed tolerances, with no missing/ambiguous/non-numeric values, extraction
error rows or unsuccessful run statuses. This does not validate unprinted
properties, VIAMD compatibility or artifact completeness. For example, matching
energies can be within tolerance in the Energies scope even if only `.inp` prints a
dipole; the printed-log Property scope will flag those unpaired dipoles (Python
scripts do not print the ground-state dipole block; HDF5 stores it for both).

Tolerances are set per family in "Tolerances per metric family" (Reset defaults
restores them). Defaults (absolute, relative): system 1e-6/0, settings 0/1e-10,
energy 1e-6/0, orbital 1e-5/0, excitation 1e-5/1e-4, response 1e-4/1e-4,
spectroscopy 1e-4/1e-3, vibration 1e-2/1e-4, geometry 1e-5/0, property
1e-4/1e-4, convergence 0/0, other 1e-6/1e-6. The rule is
`abs(B - A) <= absolute + relative * max(abs(A), abs(B))`, applied to magnitudes
for phase-arbitrary rows (shown as "sign-free" in the detail dialog).
These are adjustable screening thresholds, not certified per-property
scientific tolerances. Changing them recomputes screening. Duplicate metric
identities across source files are ambiguous, not silently matched. Occurrences
remain separate so optimization/conformer sequences are not mistaken for one
final energy.

Export comparison saves the complete selected pair (including systems hidden
by the display filter), values, scoped comparison status, metric family,
sign-free flag, the per-row thresholds,
source paths, input hashes and build IDs. It never changes manual VIAMD reviews.
Metric coverage warnings flag attempts absent from a potentially older
`metrics.csv`; refresh extraction and reselect the folder to include later runs.

## Manual VIAMD reviews

The dashboard lists every archived HDF5 separately. Open the listed file
manually in VIAMD, choose Review, and record whether it opens, the geometry is
correct, and the expected data is accessible. Passed requires all three checks.
Issues, not applicable, and not reviewed are also supported, with optional
reviewer and notes. Reviewing Python does not mark the `.inp` partner reviewed.
Numerical equivalence is not assumed. Manual-output synchronization requires
the separate, explicitly approved publication workflow below.

Review identity includes batch, build, input form, attempt, artifact path and
SHA-256. The browser hashes an HDF5 on Verify & review, rather than reading every
large artifact at initial folder load; imported approvals remain unverified
until that check. Approvals become stale if the
bytes change and unverified if the file cannot be loaded/hashed. No HDF5 is
modified. Only actual manual review should be recorded as passed.

Reviews live in the browser tab until exported. Export each changed batch,
then save `<batch>-reviews.csv` as `reviews.csv` inside that batch. Reloading
the folder imports these files; a separate Import reviews CSV button also
allows loading downloads. The interface warns about unexported changes before
reload/navigation. Export requests a download, not automatic disk saving.
No outputs are synchronized or deleted on approval.

## Preparing commands in the dashboard

Load the current `tools/example_validation/manifest.csv` and `input_files`
folder in the preparation form. Select systems, one build, input forms,
repetitions, exact build ID, executable command prefixes, and OpenMP threads.
The dashboard generates a plan-only command and a separate execution command.
Neither is executed by the browser. Commands must be run from the repository
root in the intended environment. MKL and OpenBLAS threads are set to one to
avoid nested threading; this is not an MPI launcher or hardware capacity check.

Load previous results to check for repeated work. Matching system, build name
and ID, input form, input hash, and support-file hashes trigger a warning,
including unsuccessful prior attempts. The execution command is withheld until
reruns are explicitly confirmed. Resource or executable changes do not suppress
the warning: it is a conservative similar-calculation check, not an exact
runtime-configuration comparison. Only loaded history is checked; no history
means the check is incomplete. The command-line runner itself has no duplicate
guard, and repetitions within a new command remain intentional.

The lightweight comparison checks can be run without VeloxChem:

```bash
node tools/example_validation/ui/test_comparison.cjs
```

## Publishing one canonical manual dataset

Runs & logs shows the latest attempt of each batch/system/build/form by
default; choose "All attempts (history)" to see superseded attempts, which are
labelled "superseded by #N" in grey. With the manifest loaded (Prepare run),
forms it no longer lists, such as `pna-ES-dipole.inp`, are also treated as
history. The Failures / warnings card counts latest attempts only.

Every table can be sorted by clicking a column header (or Enter/Space on a
focused header); click again to reverse. Numbers such as times sort
numerically, empty cells stay last, and the sort persists when filters
re-render the table.

Tabs follow the workflow: Prepare run → Runs & logs → Compare → VIAMD review →
Publish → Batch management. Prepare run is the initial view and works before
result batches are loaded.

Publish previews one canonical `<case_id>.h5` and `<case_id>.out` pair in the
existing `output_files/` folder. Select a **conda-labelled** candidate with its
exact build ID; a conda environment does not make a master-labelled run eligible.
Future `conda-release-1.0` candidates can be identified by their explicit build
ID without introducing a second output tree. Select the existing `output_files`
folder, record scientific approval/notes, and verify the preview. Changes are
shown as New, Replace or Unchanged. Export downloads `publication-plan.json`;
it does not publish anything.

Save passed VIAMD records as `reviews.csv` in the source batch. Then run:

```bash
python tools/example_validation/publish.py publication-plan.json
# Only after reviewing the dry-run:
python tools/example_validation/publish.py publication-plan.json --apply
```

The helper rechecks the unique completed run, build metadata, current and frozen
paired/support inputs, selected-case coherence, saved VIAMD hash/checks,
error-free HDF5 metrics, actual HDF5 schema, source hashes and destination hashes.
It blocks legacy batches without frozen inputs, incomplete artifacts, stale
approvals and multi-file mappings rather than guessing which artifact to use.
The current master batch is not eligible. Scientific approval remains a human
decision; numerical agreement alone is not an approval.

Apply stages and verifies copies, takes an exclusive publication lock, replaces
the pair and updates `output_files/publication.csv` with build/source/input
hashes and approvals. On a caught replacement/verification failure it rolls back
the files changed by that operation. This is not a crash-proof multi-file
transaction; after a process or machine crash, inspect the outputs, ledger and
lock before retrying. The ledger contains one row per canonical destination,
not multiple build datasets. Old evidence remains in ignored result archives.
No calculations, commits, input edits or artifact cleanup are performed.

## Batch management

The batch inventory shows recorded attempts, CSV/metadata presence, expected
artifact/log presence, attempts lacking HDF5 or `.out`, HDF5 energy metric
coverage, extraction status rows and loaded work files. Export inventory CSV
for an audit. The browser sees only selected files; reselect the complete results
root to refresh. Inspect a batch's missing files, all expected files or work
candidates in the bounded file table, including paths, roles and byte sizes.
It cannot establish that an unrecorded active calculation has
finished, or verify a backup merely because a CSV exists.

Cleanup is **preview only**. Work/checkpoint files are possible cleanup candidates
only after independently confirming the batch has stopped. Archived artifacts
and CSVs remain preserved: metrics are a partial extraction, not a replacement
for full HDF5 content, logs, VIAMD review or publication evidence. No delete action
is implemented, and unrelated/manual legacy outputs are not removed.
