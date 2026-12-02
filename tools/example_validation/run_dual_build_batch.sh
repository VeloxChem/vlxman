#!/usr/bin/env bash
# Fresh full validation batch: every manifest case, Python and .inp, for the
# self-compiled master build (vlxsrc) and then the conda build (vlxenv).
# A failed step is reported but does not stop the remaining steps.
set -uo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
CONDA="/home/linares/miniconda3/bin/conda"
ENVS="/home/linares/miniconda3/envs"
RUNNER="$ROOT/tools/example_validation/run.py"
MANIFEST="$ROOT/tools/example_validation/manifest.csv"
RESULTS_DIR="$ROOT/.example-validation-results"
MASTER_SOURCE="/home/linares/app/VeloxChem"
MASTER_ID="d429033"
RANKS=32
# LoProp .inp fails under MPI, so it always runs on one rank.
SINGLE_RANK_RUN="h2o-loprop:inp"

[[ -x "$CONDA" ]] || { printf 'Conda executable not found: %s\n' "$CONDA" >&2; exit 1; }
source_id="$(git -C "$MASTER_SOURCE" rev-parse --short=7 HEAD)"
if [[ "$source_id" != "$MASTER_ID" ]]; then
    printf 'Master source is at %s, expected %s. Update MASTER_ID after recompiling.\n' "$source_id" "$MASTER_ID" >&2
    exit 1
fi

MIN_FREE_GB=5
mkdir -p "$RESULTS_DIR"
free_gb=$(( $(df -Pk "$RESULTS_DIR" | awk 'NR==2 {print $4}') / 1024 / 1024 ))
if (( free_gb < MIN_FREE_GB )); then
    printf 'Only %d GB free on the results disk; need at least %d GB.\n' "$free_gb" "$MIN_FREE_GB" >&2
    exit 1
fi

export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1

runner() {
    local environment="$1"
    shift
    "$CONDA" run --no-capture-output -n "$environment" python "$RUNNER" "$@"
}

declare -a SUMMARY=()
step() {
    local label="$1"
    shift
    local start=$SECONDS
    printf '\n=== %s | started %s ===\n' "$label" "$(date '+%F %T')"
    "$@"
    local status=$?
    SUMMARY+=("$(printf '%-48s exit %3d  %6d min' "$label" "$status" $(( (SECONDS - start) / 60 )))")
    return 0
}

cd "$ROOT"

for environment in vlxsrc vlxenv; do
    runner "$environment" --check-inputs || { printf 'Input preflight failed in %s\n' "$environment" >&2; exit 1; }
done

mapfile -t ALL_CASES < <(python3 - "$MANIFEST" <<'PY'
import csv, sys
for row in csv.DictReader(open(sys.argv[1], newline="")):
    print(row["case_id"])
PY
)
mapfile -t ALL_RUNS < <(python3 - "$MANIFEST" <<'PY'
import csv, sys
for row in csv.DictReader(open(sys.argv[1], newline="")):
    for form, column in (("python", "python_file"), ("inp", "inp_file")):
        if row[column]:
            print(f"{row['case_id']}:{form}")
PY
)
LOPROP_CASE="${SINGLE_RANK_RUN%%:*}"
CASE_ARGS=()
for case_id in "${ALL_CASES[@]}"; do
    [[ "$case_id" != "$LOPROP_CASE" ]] && CASE_ARGS+=(--case "$case_id")
done
RERUN_ARGS=()
for run in "${ALL_RUNS[@]}"; do
    [[ "$run" != "$SINGLE_RANK_RUN" ]] && RERUN_ARGS+=(--rerun "$run")
done

master_cmd=(--build master --master-build-id "$MASTER_ID"
    --master-python "mpirun -np $RANKS $ENVS/vlxsrc/bin/python"
    --master-vlx "mpirun -np $RANKS $ENVS/vlxsrc/bin/vlx")
master_one_rank=(--build master --master-build-id "$MASTER_ID"
    --master-python "mpirun -np $RANKS $ENVS/vlxsrc/bin/python"
    --master-vlx "mpirun -np 1 $ENVS/vlxsrc/bin/vlx")
conda_cmd=(--build conda --conda-build-id conda
    --conda-python "mpirun -np $RANKS $ENVS/vlxenv/bin/python"
    --conda-vlx "mpirun -np $RANKS $ENVS/vlxenv/bin/vlx")
conda_one_rank=(--build conda --conda-build-id conda
    --conda-python "mpirun -np $RANKS $ENVS/vlxenv/bin/python"
    --conda-vlx "mpirun -np 1 $ENVS/vlxenv/bin/vlx")
extend() { runner "$1" --recover-stale-lock --execute --confirm-batch-finished \
    --extend-results "$BATCH_DIR" --results-dir "$RESULTS_DIR" "${@:2}"; }

mkdir -p "$RESULTS_DIR"
before="$(ls -1 "$RESULTS_DIR")"
step "Master: all cases except $LOPROP_CASE" \
    runner vlxsrc --execute --results-dir "$RESULTS_DIR" --input-form all "${CASE_ARGS[@]}" "${master_cmd[@]}"
BATCH_NAME="$(comm -13 <(printf '%s\n' "$before") <(ls -1 "$RESULTS_DIR") | grep -E '^[0-9]{8}T[0-9]{6}Z$' | tail -n 1)"
if [[ -z "$BATCH_NAME" ]]; then
    printf 'No new batch directory was created; stopping.\n' >&2
    exit 1
fi
BATCH_DIR="$RESULTS_DIR/$BATCH_NAME"
printf 'Fresh batch: %s\n' "$BATCH_DIR"

step "Master: $LOPROP_CASE:python" extend vlxsrc "${master_cmd[@]}" --rerun "$LOPROP_CASE:python"
step "Master: $SINGLE_RANK_RUN (1 rank)" extend vlxsrc "${master_one_rank[@]}" --allow-command-change --rerun "$SINGLE_RANK_RUN"
step "Conda: all runs except $SINGLE_RANK_RUN" extend vlxenv "${conda_cmd[@]}" --register-build "${RERUN_ARGS[@]}"
step "Conda: $SINGLE_RANK_RUN (1 rank)" extend vlxenv "${conda_one_rank[@]}" --allow-command-change --rerun "$SINGLE_RANK_RUN"
step "Extract metrics" "$ENVS/vlxsrc/bin/python" "$ROOT/tools/example_validation/extract_metrics.py" "$BATCH_DIR"

printf '\n=== Summary (%s) ===\n' "$BATCH_DIR"
printf '%s\n' "${SUMMARY[@]}"
