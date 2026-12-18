#!/usr/bin/env python3
"""Run the curated Python/.inp examples against conda and master builds."""

from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.metadata
from html.parser import HTMLParser
import errno
import json
import os
import platform
import re
import shlex
import shutil
import socket
import subprocess
import sys
import time
import uuid
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from coherence import validate_cases
from ri import VARIANTS as RI_VARIANTS, apply_ri, applicable as ri_applicable


ROOT = Path(__file__).resolve().parents[2]
_TRACKING_SOURCE = ROOT.parent / "research" / "kcsc_research" / "calculation_tracking.py"
if _TRACKING_SOURCE.is_file():
    sys.path.insert(0, str(_TRACKING_SOURCE.parents[1]))
    from kcsc_research import calculation_tracking
elif "KCSC_IMPACT_DIR" in os.environ:
    raise RuntimeError("KCSC impact recording was requested, but the workspace tracking module is missing")
else:
    calculation_tracking = None


def _track_calculation(function):
    if calculation_tracking is not None:
        return calculation_tracking.calculation("example-validation", "run_root")(function)
    return function


INPUT_DIR = ROOT / "input_files"
MANIFEST_PATH = Path(__file__).with_name("manifest.csv")
INPUTS_DOC_PATH = ROOT / "docs" / "input_files.md"
RESULTS_DIR = ROOT / ".example-validation-results"
CSV_FIELDS = [
    "case_id",
    "description",
    "build",
    "build_id",
    "input_form",
    "input_file",
    "input_sha256",
    "support_files_sha256",
    "attempt",
    "started_at",
    "finished_at",
    "wall_seconds",
    "return_code",
    "status",
    "h5_files",
    "out_files",
    "missing_artifacts",
    "work_h5_removed",
    "artifact_directory",
    "terminal_log",
    "command",
    "execution_id",
    "input_snapshot_directory",
    "dependency_versions",
    "ri_variant",
    "run_input_sha256",
]
CHECKPOINT_MARKER = re.compile(r"_(?:scf|orbrsp|rsp|cvs|cpp)(?:_|$)", re.IGNORECASE)


@dataclass(frozen=True)
class Case:
    case_id: str
    description: str
    python_file: str
    inp_file: str
    relation: str
    notes: str
    support_files: tuple[str, ...]
    python_output_stem: str


@dataclass(frozen=True)
class Build:
    name: str
    build_id: str
    python_prefix: tuple[str, ...]
    vlx_prefix: tuple[str, ...]
    ri_variant: str = ""


class InputExampleTableParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.rows: list[list[dict[str, Any]]] = []
        self.current_row: list[dict[str, Any]] | None = None
        self.current_cell: dict[str, Any] | None = None
        self.current_href = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if tag == "tr":
            self.current_row = []
        elif tag == "td" and self.current_row is not None:
            self.current_cell = {"text": "", "links": []}
            self.current_row.append(self.current_cell)
        elif tag == "a" and self.current_cell is not None:
            self.current_href = attributes.get("href") or ""

    def handle_endtag(self, tag: str) -> None:
        if tag == "td":
            self.current_cell = None
        elif tag == "tr" and self.current_row is not None:
            self.rows.append(self.current_row)
            self.current_row = None
        elif tag == "a":
            self.current_href = ""

    def handle_data(self, data: str) -> None:
        if self.current_cell is None:
            return
        self.current_cell["text"] += data
        if self.current_href.startswith("../input_files/"):
            self.current_cell["links"].append(self.current_href)


def documented_examples() -> list[tuple[str, str, str, str]]:
    parser = InputExampleTableParser()
    parser.feed(INPUTS_DOC_PATH.read_text(encoding="utf-8"))
    examples = []
    for row in parser.rows:
        if len(row) < 3:
            continue
        description = " ".join(row[0]["text"].split())
        input_files = [
            Path(link).name
            for cell in row[1:3]
            for link in cell["links"]
            if Path(link).suffix in {".py", ".inp"}
        ]
        python_file = next((name for name in input_files if name.endswith(".py")), "")
        inp_file = next((name for name in input_files if name.endswith(".inp")), "")
        if not python_file and not inp_file:
            continue
        if len([name for name in input_files if name.endswith(".py")]) > 1:
            raise ValueError(f"{description}: multiple Python examples in documentation row")
        if len([name for name in input_files if name.endswith(".inp")]) > 1:
            raise ValueError(f"{description}: multiple .inp examples in documentation row")
        case_id = Path(python_file or inp_file).stem
        examples.append((case_id, description, python_file, inp_file))
    return examples


def load_manifest() -> list[Case]:
    cases = []
    with MANIFEST_PATH.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            case = Case(
                case_id=row["case_id"].strip(),
                description=row["description"].strip(),
                python_file=row["python_file"].strip(),
                inp_file=row["inp_file"].strip(),
                relation=row["relation"].strip(),
                notes=row["notes"].strip(),
                support_files=tuple(
                    item.strip() for item in row["support_files"].split("|") if item.strip()
                ),
                python_output_stem=row["python_output_stem"].strip(),
            )
            if not case.python_file and not case.inp_file:
                raise ValueError(f"{case.case_id}: manifest row has no input")
            for input_file in (case.python_file, case.inp_file, *case.support_files):
                if input_file and Path(input_file).name != input_file:
                    raise ValueError(f"{case.case_id}: input paths must be simple file names")
                if input_file and not (INPUT_DIR / input_file).is_file():
                    raise FileNotFoundError(f"{case.case_id}: missing input file {INPUT_DIR / input_file}")
            cases.append(case)
    if len({case.case_id for case in cases}) != len(cases):
        raise ValueError("Manifest contains duplicate case IDs")
    manifest_examples = [
        (case.case_id, case.description, case.python_file, case.inp_file) for case in cases
    ]
    docs_examples = documented_examples()
    if manifest_examples != docs_examples:
        raise ValueError(
            "The test manifest is out of sync with docs/input_files.md. "
            "Update tools/example_validation/manifest.csv to match the documented example rows "
            "in the same order."
        )
    return cases


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def git_value(*args: str) -> str:
    try:
        completed = subprocess.run(
            ["git", "-C", str(ROOT), *args],
            check=True,
            capture_output=True,
            text=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return "unavailable"
    return completed.stdout.strip()


def selected_inputs(case: Case, input_form: str) -> list[tuple[str, str, str]]:
    selected = []
    if input_form in ("all", "python") and case.python_file:
        output_stem = case.python_output_stem or case.case_id
        selected.append(("python", case.python_file, output_stem))
    if input_form in ("all", "inp") and case.inp_file:
        selected.append(("inp", case.inp_file, case.case_id))
    return selected


def make_builds(args: argparse.Namespace) -> list[Build]:
    builds = []
    for name in args.build:
        if name == "conda":
            build_id = args.conda_build_id
            python_prefix = args.conda_python
            vlx_prefix = args.conda_vlx
        else:
            build_id = args.master_build_id
            python_prefix = args.master_python
            vlx_prefix = args.master_vlx
        if not build_id:
            raise ValueError(f"--{name}-build-id is required with --execute")
        if not python_prefix or not vlx_prefix:
            raise ValueError(f"Both --{name}-python and --{name}-vlx are required with --execute")
        parsed_python = tuple(shlex.split(python_prefix))
        parsed_vlx = tuple(shlex.split(vlx_prefix))
        if not parsed_python or not parsed_vlx:
            raise ValueError(f"Both --{name}-python and --{name}-vlx must contain a command")
        builds.append(
            Build(
                name=name,
                build_id=build_id,
                python_prefix=parsed_python,
                vlx_prefix=parsed_vlx,
            )
        )
    return expand_ri(builds, args.ri)


def ri_build_name(name: str, variant: str) -> str:
    return f"{name}-{variant}"


def expand_ri(builds: list[Build], variants: list[str] | None) -> list[Build]:
    """One build entry per RI variant, so each variant is a separate, comparable column of the batch."""
    if not variants:
        return builds
    return [replace(build, name=ri_build_name(build.name, variant), ri_variant=variant)
            for build in builds for variant in variants]


def ri_cases(cases: list[Case]) -> tuple[list[Case], list[str]]:
    """Keep the cases whose selected inputs can all carry an explicit RI setting; say why others are dropped."""
    kept, dropped = [], []
    for case in cases:
        python_text = (INPUT_DIR / case.python_file).read_text(encoding="utf-8") if case.python_file else None
        if ri_applicable(python_text):
            kept.append(case)
        else:
            dropped.append(case.case_id)
    return kept, dropped


def check_ri_inputs(cases: list[Case], input_form: str, variants: list[str], input_dir: Path) -> None:
    """Fail before any calculation if an RI setting cannot be added to a selected input."""
    for case in cases:
        for form, filename, _ in selected_inputs(case, input_form):
            text = (input_dir / filename).read_text(encoding="utf-8")
            for variant in variants:
                try:
                    apply_ri(text, form, variant)
                except ValueError as error:
                    raise SystemExit(f"{filename}: {error}") from error


RI_PROBE = (
    "import importlib.util as u, pathlib; s = u.find_spec('veloxchem'); "
    "print('RI-UNIFIED' if s and 'self.ri = ' in pathlib.Path(s.submodule_search_locations[0], 'scfdriver.py').read_text() else 'RI-OLD')"
)


def build_has_unified_ri(build: Build) -> bool:
    """Read the installed VeloxChem source for the unified ``ri`` keyword; nothing is imported or run."""
    try:
        completed = subprocess.run([*build.python_prefix, "-c", RI_PROBE], capture_output=True, text=True, timeout=180)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return completed.returncode == 0 and completed.stdout.strip().endswith("RI-UNIFIED")


def plan_extension(
    batch: Path,
    builds: list[Build],
    selected: list[tuple[Case, str]],
    results_dir: Path,
    register_build: bool = False,
) -> None:
    if len(builds) != 1:
        raise SystemExit("A same-batch extension requires exactly one explicitly selected build")
    batch = batch.expanduser().resolve()
    try:
        batch.relative_to(results_dir.expanduser().resolve())
    except ValueError as error:
        raise SystemExit("--extend-results must remain inside the configured results directory") from error
    metadata_path = batch / "run_metadata.json"
    runs_path = batch / "runs.csv"
    if not batch.is_dir() or batch.is_symlink() or runs_path.is_symlink() or not metadata_path.is_file() or not runs_path.is_file():
        raise SystemExit("--extend-results must point to an existing non-symlink batch")
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    build = builds[0]
    recorded = metadata.get("builds", {}).get(build.name)
    if not recorded and not register_build:
        raise SystemExit(f"Build {build.name} is not registered; add --register-build to the plan")
    if recorded and recorded.get("build_id") != build.build_id:
        raise SystemExit(f"Build identity for {build.name} does not match the existing batch")
    if not recorded:
        print(f"Will register new build: {build.name} ({build.build_id})")
    rows = read_rows(runs_path)
    print(f"EXTENSION PLAN ONLY — existing rows/artifacts unchanged. {len(selected)} reruns planned in {batch}")
    for case, form in selected:
        attempt = next_attempt(batch, case, build.name, form, rows)
        filename = next(filename for selected_form, filename, _ in selected_inputs(case, "all") if selected_form == form)
        input_hash = sha256_file(INPUT_DIR / filename)
        print(f"{case.case_id} | {build.name} ({build.build_id}) | {form} | attempt {attempt} | input SHA-256 {input_hash}")


def expected_command(build: Build, input_form: str, input_file: str) -> list[str]:
    prefix = build.python_prefix if input_form == "python" else build.vlx_prefix
    return [*prefix, input_file]


def plan(
    cases: list[Case],
    builds: list[str],
    input_form: str,
    repeats: int,
) -> list[tuple[Case, str, str, str, str, int]]:
    entries = []
    for case in cases:
        for build in builds:
            for form, input_file, output_stem in selected_inputs(case, input_form):
                for attempt in range(1, repeats + 1):
                    entries.append((case, build, form, input_file, output_stem, attempt))
    return entries


def write_rows(path: Path, rows: list[dict[str, Any]]) -> None:
    temporary = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        with temporary.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS)
            writer.writeheader()
            writer.writerows(rows)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def read_rows(path: Path) -> list[dict[str, Any]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def next_attempt(
    run_root: Path,
    case: Case,
    build_name: str,
    form: str,
    rows: list[dict[str, Any]],
) -> int:
    prior = [int(row.get("attempt") or 0) for row in rows
             if row.get("case_id") == case.case_id and row.get("build") == build_name
             and row.get("input_form") == form]
    attempt = max(prior, default=0) + 1
    while (run_root / case.case_id / build_name / form / f"attempt-{attempt:02d}").exists():
        attempt += 1
    return attempt


def remove_stale_extension_lock(lock_path: Path) -> bool:
    try:
        with lock_path.open(encoding="utf-8") as lock_file:
            lock_stat = os.fstat(lock_file.fileno())
            contents = lock_file.read().strip()
        if lock_path.is_symlink():
            return False
        match = re.fullmatch(r"pid=(\d+)", contents)
        if match is None:
            return False
        pid = int(match.group(1))
        try:
            os.kill(pid, 0)
        except OSError as error:
            if error.errno != errno.ESRCH:
                return False
        else:
            return False
        current_stat = lock_path.stat()
        if (current_stat.st_dev, current_stat.st_ino) != (lock_stat.st_dev, lock_stat.st_ino):
            return False
        lock_path.unlink()
        print(f"Removed stale extension lock for exited PID {pid}: {lock_path}", flush=True)
        return True
    except FileNotFoundError:
        return False


def write_json_atomic(path: Path, value: dict[str, Any]) -> None:
    temporary = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        temporary.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def is_checkpoint(path: Path) -> bool:
    return CHECKPOINT_MARKER.search(path.stem) is not None


def archive_outputs(work_dir: Path, artifact_dir: Path, output_stem: str) -> tuple[list[str], list[str], list[str]]:
    h5_paths = sorted(path for path in work_dir.rglob("*.h5") if path.is_file() and not path.is_symlink())
    out_paths = sorted(path for path in work_dir.rglob("*.out") if path.is_file() and not path.is_symlink())

    expected_h5 = [path for path in h5_paths if path.stem == output_stem]
    non_checkpoint_h5 = [path for path in h5_paths if not is_checkpoint(path)]
    primary_h5 = expected_h5 or non_checkpoint_h5

    copied_h5 = []
    copied_out = []
    for source in primary_h5:
        target = artifact_dir / source.name
        shutil.copy2(source, target)
        copied_h5.append(target.name)
    for source in out_paths:
        target = artifact_dir / source.name
        shutil.copy2(source, target)
        copied_out.append(target.name)

    removed_checkpoints = []
    for path in h5_paths:
        if not path.exists():
            continue
        if path in primary_h5:
            path.unlink()
            removed_checkpoints.append(path.name)
        else:
            path.unlink()
            removed_checkpoints.append(path.name)
    return copied_h5, copied_out, removed_checkpoints


@_track_calculation
def run_one(
    system_index: int,
    system_total: int,
    run_root: Path,
    case: Case,
    build: Build,
    input_form: str,
    input_file: str,
    output_stem: str,
    attempt: int,
    input_hash: str,
    support_hashes: str,
    input_dir: Path | None = None,
) -> dict[str, Any]:
    run_dir = run_root / case.case_id / build.name / input_form / f"attempt-{attempt:02d}"
    work_dir = run_dir / "work"
    artifact_dir = run_dir / "artifacts"
    work_dir.mkdir(parents=True, exist_ok=False)
    artifact_dir.mkdir(parents=True, exist_ok=False)

    source_dir = input_dir if input_dir is not None else INPUT_DIR
    shutil.copy2(source_dir / input_file, work_dir / input_file)
    if build.ri_variant:
        # The frozen snapshot stays untouched; only the copy that runs carries the explicit RI setting.
        original = (work_dir / input_file).read_text(encoding="utf-8")
        (work_dir / input_file).write_text(apply_ri(original, input_form, build.ri_variant), encoding="utf-8")
    for support_file in case.support_files:
        shutil.copy2(source_dir / support_file, work_dir / support_file)

    command = expected_command(build, input_form, input_file)
    terminal_log = artifact_dir / "terminal.log"
    started_at = datetime.now(timezone.utc).isoformat()
    form_label = "Python" if input_form == "python" else ".inp"
    print(
        f"[{system_index}/{system_total}] {case.case_id} | {build.name} | "
        f"{form_label}: RUNNING (attempt {attempt})",
        flush=True,
    )
    start = time.perf_counter()
    return_code = -1
    interrupted = False
    process: subprocess.Popen[str] | None = None
    with terminal_log.open("w", encoding="utf-8", errors="replace") as log:
        try:
            process = subprocess.Popen(
                command,
                cwd=work_dir,
                env=calculation_tracking.environment() if calculation_tracking else os.environ.copy(),
                stdout=log,
                stderr=subprocess.STDOUT,
            )
            return_code = process.wait()
        except KeyboardInterrupt:
            interrupted = True
            message = "\nInterrupted by user; stopping the active calculation.\n"
            print(message, end="", flush=True)
            log.write(message)
            if process is not None and process.poll() is None:
                process.terminate()
                try:
                    return_code = process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    return_code = process.wait()
        except OSError as exc:
            message = f"Could not start command: {exc}\n"
            print(message, end="", flush=True)
            log.write(message)

    wall_seconds = time.perf_counter() - start
    finished_at = datetime.now(timezone.utc).isoformat()
    h5_files, out_files, removed_checkpoints = archive_outputs(work_dir, artifact_dir, output_stem)
    # Many examples print to stdout only; terminal.log then holds the calculation output.
    missing = []
    if not h5_files:
        missing.append("result_h5")
    if return_code != 0:
        status = "failed"
    elif missing:
        status = "completed_missing_artifact"
    else:
        status = "completed"
    if interrupted:
        status = "interrupted"

    row: dict[str, Any] = {
        "case_id": case.case_id,
        "description": case.description,
        "build": build.name,
        "build_id": build.build_id,
        "input_form": input_form,
        "input_file": input_file,
        "input_sha256": input_hash,
        "support_files_sha256": support_hashes,
        "attempt": attempt,
        "started_at": started_at,
        "finished_at": finished_at,
        "wall_seconds": f"{wall_seconds:.6f}",
        "return_code": return_code,
        "status": status,
        "h5_files": "|".join(h5_files),
        "out_files": "|".join(out_files),
        "missing_artifacts": "|".join(missing),
        "work_h5_removed": "|".join(removed_checkpoints),
        "artifact_directory": str(artifact_dir.relative_to(run_root)),
        "terminal_log": str((artifact_dir / "terminal.log").relative_to(run_root)),
        "command": json.dumps(command),
        "ri_variant": build.ri_variant,
        "run_input_sha256": sha256_file(work_dir / input_file),
    }
    print(
        f"[{system_index}/{system_total}] {case.case_id} | {build.name} | "
        f"{form_label}: {status.upper()} ({wall_seconds:.2f}s)",
        flush=True,
    )
    return row


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the curated VeloxChem example-validation suite. Default mode only prints a plan."
    )
    parser.add_argument("--execute", action="store_true", help="Actually launch calculations; omitted means plan-only.")
    parser.add_argument("--check-inputs", action="store_true", help="Statically check selected Python/inp pairs and exit without calculations.")
    parser.add_argument("--case", action="append", help="Run only this case ID; may be supplied more than once.")
    parser.add_argument("--build", choices=("conda", "master"), action="append", help="Build to run; repeat for both.")
    parser.add_argument("--input-form", choices=("all", "python", "inp"), default="all")
    parser.add_argument("--repeat", type=int, default=1, help="Number of sequential repetitions per selected input.")
    parser.add_argument("--results-dir", type=Path, default=RESULTS_DIR)
    parser.add_argument("--extend-results", type=Path, help="Append explicitly selected reruns to an existing batch without replacing prior rows or artifacts.")
    parser.add_argument("--rerun", action="append", metavar="CASE:FORM", help="With --extend-results, run exactly this case/form once; repeat as needed.")
    parser.add_argument("--allow-command-change", action="store_true", help="Allow and record changed command prefixes for an extension, e.g. fewer MPI ranks.")
    parser.add_argument("--register-build", action="store_true", help="Explicitly add a new build identity and command prefixes to existing batch metadata.")
    parser.add_argument("--confirm-batch-finished", action="store_true", help="Confirm the existing batch has no active calculation before appending reruns.")
    parser.add_argument("--recover-stale-lock", action="store_true", help="Remove an extension lock only if its recorded local process no longer exists.")
    parser.add_argument("--conda-build-id")
    parser.add_argument("--master-build-id", help="Record the exact master build or source commit identifier.")
    parser.add_argument("--conda-python", help="Command prefix, e.g. 'conda run -n vlxsrc python'.")
    parser.add_argument("--conda-vlx", help="Command prefix, e.g. 'conda run -n vlxsrc vlx'.")
    parser.add_argument("--master-python", help="Command prefix for Python using the master build.")
    parser.add_argument("--master-vlx", help="Command prefix for the master vlx executable.")
    parser.add_argument("--ri", action="append", choices=sorted(RI_VARIANTS),
                        help="Run each selected build once per RI variant (repeat for both). The setting is added "
                             "explicitly to the copy that runs; the examples themselves carry no RI setting.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.extend_results and not args.rerun:
        raise SystemExit("--extend-results requires at least one --rerun CASE:FORM")
    if args.rerun and not args.extend_results:
        raise SystemExit("--rerun can only be used with --extend-results")
    if args.allow_command_change and not args.extend_results:
        raise SystemExit("--allow-command-change requires --extend-results")
    if args.register_build and not args.extend_results:
        raise SystemExit("--register-build requires --extend-results")
    if args.confirm_batch_finished and not args.extend_results:
        raise SystemExit("--confirm-batch-finished requires --extend-results")
    if args.recover_stale_lock and not args.extend_results:
        raise SystemExit("--recover-stale-lock requires --extend-results")
    if args.ri and args.extend_results:
        raise SystemExit("--ri cannot be combined with --extend-results")
    if args.execute and args.extend_results and not args.confirm_batch_finished:
        raise SystemExit("Appending calculations requires --confirm-batch-finished")
    if args.repeat < 1:
        raise SystemExit("--repeat must be at least 1")
    manifest_cases = load_manifest()
    cases = manifest_cases
    if args.case:
        requested = set(args.case)
        known = {case.case_id for case in cases}
        unknown = requested - known
        if unknown:
            raise SystemExit(f"Unknown case ID(s): {', '.join(sorted(unknown))}")
        cases = [case for case in cases if case.case_id in requested]
    requested_reruns: list[tuple[Case, str]] = []
    if args.extend_results:
        case_map = {case.case_id: case for case in manifest_cases}
        seen: set[tuple[str, str]] = set()
        for item in args.rerun:
            try:
                case_id, form = item.rsplit(":", 1)
            except ValueError as error:
                raise SystemExit(f"Invalid --rerun {item!r}; expected CASE:FORM") from error
            if case_id not in case_map or form not in {"python", "inp"}:
                raise SystemExit(f"Invalid --rerun {item!r}; use a manifest case and python/inp form")
            case = case_map[case_id]
            if not any(selected_form == form for selected_form, _, _ in selected_inputs(case, "all")):
                raise SystemExit(f"{case_id} has no {form} input")
            if (case_id, form) in seen:
                raise SystemExit(f"Duplicate --rerun {item!r}")
            seen.add((case_id, form))
            requested_reruns.append((case, form))
        cases = list({case.case_id: case for case, _ in requested_reruns}.values())
    try:
        validate_cases(cases, INPUT_DIR)
    except ValueError as error:
        raise SystemExit(str(error)) from error
    if args.check_inputs:
        print(f"Coherence preflight passed for {len(cases)} selected systems. No calculations launched.")
        return 0
    build_names = args.build or ["conda", "master"]
    if args.ri:
        cases, skipped = ri_cases(cases)
        if skipped:
            print("RI not applicable (the Python example creates no SCF driver, so both forms are skipped): "
                  + ", ".join(skipped))
        check_ri_inputs(cases, args.input_form, args.ri, INPUT_DIR)
        build_names = [ri_build_name(name, variant) for name in build_names for variant in args.ri]
    entries = plan(cases, build_names, args.input_form, args.repeat)
    if not entries:
        raise SystemExit("No runs selected")

    if not args.execute:
        if args.extend_results:
            builds = make_builds(args)
            plan_extension(args.extend_results, builds, requested_reruns, args.results_dir, args.register_build)
            return 0
        print(
            f"PLAN ONLY — no calculations launched. {len(cases)} systems selected; "
            f"{len(entries)} input runs planned."
        )
        for system_index, case in enumerate(cases, start=1):
            per_build = []
            for build_name in build_names:
                forms = [
                    "Python" if form == "python" else ".inp"
                    for form, _, _ in selected_inputs(case, args.input_form)
                ]
                if forms:
                    per_build.append(f"{build_name}: {' + '.join(forms)}")
            print(f"[{system_index}/{len(cases)}] {case.case_id} | {'; '.join(per_build)}")
        print("Use --execute with explicit build commands and build IDs to launch calculations.")
        return 0

    builds = make_builds(args)
    if args.ri:
        for prefix in {build.python_prefix for build in builds}:
            probe = next(build for build in builds if build.python_prefix == prefix)
            if not build_has_unified_ri(probe):
                raise SystemExit(f"{' '.join(prefix)}: this VeloxChem has no unified 'ri' keyword; "
                                 "RI variants need a recent master/conda build")
    if args.extend_results:
        if len(builds) != 1:
            raise SystemExit("A same-batch extension requires exactly one explicitly selected build")
        run_root = args.extend_results.expanduser().resolve()
        if not run_root.is_dir() or not (run_root / "runs.csv").is_file() or not (run_root / "run_metadata.json").is_file():
            raise SystemExit("--extend-results must point to an existing batch containing runs.csv and run_metadata.json")
        try:
            run_root.relative_to(args.results_dir.expanduser().resolve())
        except ValueError as error:
            raise SystemExit("--extend-results must remain inside the configured results directory") from error
        if run_root.is_symlink() or (run_root / "runs.csv").is_symlink():
            raise SystemExit("--extend-results does not accept symlinked batch/CSV paths")
        lock_path = run_root / ".extension.lock"
        try:
            lock = lock_path.open("x", encoding="utf-8")
        except FileExistsError as error:
            if not args.recover_stale_lock or not remove_stale_extension_lock(lock_path):
                raise SystemExit(f"Batch already has an extension lock: {lock_path}") from error
            try:
                lock = lock_path.open("x", encoding="utf-8")
            except FileExistsError as retry_error:
                raise SystemExit(f"Batch already has an extension lock: {lock_path}") from retry_error
        lock.write(f"pid={os.getpid()}\n")
        lock.close()
        try:
            existing_rows = read_rows(run_root / "runs.csv")
            active_rows = [row for row in existing_rows
                           if row.get("status", "").lower() in {"running", "started", "in_progress"}]
            if active_rows:
                raise SystemExit("Cannot extend a batch with recorded active calculations")
            metadata = json.loads((run_root / "run_metadata.json").read_text(encoding="utf-8"))
            build_map = {build.name: build for build in builds}
            new_builds: dict[str, dict[str, Any]] = {}
            for build in builds:
                recorded = metadata.get("builds", {}).get(build.name)
                if not recorded:
                    if not args.register_build:
                        raise SystemExit(f"Build {build.name} is not registered; explicitly pass --register-build")
                    if any(row.get("build") == build.name for row in existing_rows):
                        raise SystemExit(f"Existing rows use unregistered build name {build.name}; refusing implicit registration")
                    new_builds[build.name] = {
                        "build_id": build.build_id,
                        "python_command_prefix": list(build.python_prefix),
                        "vlx_command_prefix": list(build.vlx_prefix),
                    }
                    continue
                if recorded.get("build_id") != build.build_id:
                    raise SystemExit(f"Build identity for {build.name} does not match the existing batch")
                command_changed = (
                    recorded.get("python_command_prefix") != list(build.python_prefix)
                    or recorded.get("vlx_command_prefix") != list(build.vlx_prefix)
                )
                if command_changed and not args.allow_command_change:
                    raise SystemExit(f"Command prefixes for {build.name} do not match the existing batch")
            selected = []
            for case, form in requested_reruns:
                input_file = next(filename for selected_form, filename, _ in selected_inputs(case, "all") if selected_form == form)
                output_stem = case.python_output_stem or case.case_id if form == "python" else case.case_id
                attempt = next_attempt(run_root, case, builds[0].name, form, existing_rows)
                selected.append((case, builds[0].name, form, input_file, output_stem, attempt))
            extension_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:8]
            extension_root = run_root / "extensions" / extension_id
            snapshot_dir = extension_root / "inputs"
            snapshot_dir.mkdir(parents=True, exist_ok=False)
            snapshot_files = {filename for case, *_ in selected
                              for filename in (case.python_file, case.inp_file, *case.support_files) if filename}
            for filename in sorted(snapshot_files):
                shutil.copy2(INPUT_DIR / filename, snapshot_dir / filename)
            selected_cases = list({case.case_id: case for case, *_ in selected}.values())
            try:
                validate_cases(selected_cases, snapshot_dir)
            except ValueError as error:
                raise SystemExit(str(error)) from error
            for name, registration in new_builds.items():
                metadata.setdefault("builds", {})[name] = registration
            if new_builds:
                write_json_atomic(run_root / "run_metadata.json", metadata)
            support_hashes_by_case = {
                case.case_id: "|".join(f"{asset}:{sha256_file(snapshot_dir / asset)}" for asset in case.support_files)
                for case in selected_cases
            }
            dependency_versions = {}
            for package in ("networkx", "veloxchem", "numpy", "h5py"):
                try:
                    dependency_versions[package] = importlib.metadata.version(package)
                except importlib.metadata.PackageNotFoundError:
                    dependency_versions[package] = "not-installed"
            extension_metadata = {
                "execution_id": extension_id,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "repository_commit": git_value("rev-parse", "HEAD"),
                "python": sys.version,
                "hostname": socket.gethostname(),
                "platform": platform.platform(),
                "thread_environment": {
                    key: os.environ.get(key) for key in
                    ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VELOXCHEM_NUM_THREADS")
                },
                "dependency_versions": dependency_versions,
                "input_snapshot_directory": str(snapshot_dir.relative_to(run_root)),
                "builds": {build.name: {
                    "build_id": build.build_id,
                    "original_python_command_prefix": metadata["builds"][build.name]["python_command_prefix"],
                    "original_vlx_command_prefix": metadata["builds"][build.name]["vlx_command_prefix"],
                    "python_command_prefix": list(build.python_prefix),
                    "vlx_command_prefix": list(build.vlx_prefix),
                } for build in builds},
                "reruns": [{"case_id": case.case_id, "input_form": form, "attempt": attempt}
                           for case, _, form, _, _, attempt in selected],
            }
            extension_root.mkdir(parents=True, exist_ok=True)
            (extension_root / "run_metadata.json").write_text(json.dumps(extension_metadata, indent=2) + "\n", encoding="utf-8")
            system_indices = {case.case_id: index for index, case in enumerate(selected_cases, start=1)}
            rows = existing_rows
            for case, build_name, form, input_file, output_stem, attempt in selected:
                row = run_one(
                    system_index=system_indices[case.case_id], system_total=len(selected_cases),
                    run_root=run_root, case=case, build=build_map[build_name],
                    input_form=form, input_file=input_file, output_stem=output_stem,
                    attempt=attempt, input_hash=sha256_file(snapshot_dir / input_file),
                    support_hashes=support_hashes_by_case[case.case_id], input_dir=snapshot_dir,
                )
                row["execution_id"] = extension_id
                row["input_snapshot_directory"] = str(snapshot_dir.relative_to(run_root))
                row["dependency_versions"] = json.dumps(dependency_versions, sort_keys=True)
                rows.append(row)
                write_rows(run_root / "runs.csv", rows)
                if row["status"] == "interrupted":
                    break
            failed = sum(row["status"] == "failed" for row in rows if row.get("execution_id") == extension_id)
            incomplete = sum(row["status"] == "completed_missing_artifact" for row in rows if row.get("execution_id") == extension_id)
            print(f"EXTENSION {sum(row.get('execution_id') == extension_id for row in rows)} runs | {failed} failed | {incomplete} missing artifacts | results: {run_root}", flush=True)
            return 1 if failed or incomplete else 0
        finally:
            lock_path.unlink(missing_ok=True)
    selected = plan(cases, [build.name for build in builds], args.input_form, args.repeat)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_root = args.results_dir.expanduser().resolve() / timestamp
    run_root.mkdir(parents=True, exist_ok=False)
    print(f"RESULTS DIRECTORY {run_root}", flush=True)
    snapshot_dir = run_root / "inputs"
    snapshot_dir.mkdir()
    snapshot_files = {
        filename for case in cases
        for filename in (case.python_file, case.inp_file, *case.support_files)
        if filename
    }
    for filename in sorted(snapshot_files):
        shutil.copy2(INPUT_DIR / filename, snapshot_dir / filename)
    try:
        validate_cases(cases, snapshot_dir)
    except ValueError as error:
        raise SystemExit(str(error)) from error
    support_hashes_by_case = {
        case.case_id: "|".join(
            f"{asset}:{sha256_file(snapshot_dir / asset)}" for asset in case.support_files
        )
        for case in cases
    }
    metadata = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "repository": str(ROOT),
        "repository_branch": git_value("branch", "--show-current"),
        "repository_commit": git_value("rev-parse", "HEAD"),
        "input_files_doc_sha256": sha256_file(INPUTS_DOC_PATH),
        "manifest_sha256": sha256_file(MANIFEST_PATH),
        "coherence_checker_sha256": sha256_file(Path(__file__).with_name("coherence.py")),
        "input_snapshot_directory": str(snapshot_dir.relative_to(run_root)),
        "runner_sha256": sha256_file(Path(__file__).resolve()),
        "hostname": socket.gethostname(),
        "platform": platform.platform(),
        "python": sys.version,
        "logical_cpu_count": os.cpu_count(),
        "thread_environment": {
            key: os.environ.get(key)
            for key in (
                "OMP_NUM_THREADS",
                "MKL_NUM_THREADS",
                "OPENBLAS_NUM_THREADS",
                "VELOXCHEM_NUM_THREADS",
            )
        },
        "builds": {
            build.name: {
                "build_id": build.build_id,
                "python_command_prefix": build.python_prefix,
                "vlx_command_prefix": build.vlx_prefix,
            }
            for build in builds
        },
        "repeat": args.repeat,
        "input_form": args.input_form,
        "ri_variants": args.ri or [],
    }
    (run_root / "run_metadata.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")

    rows: list[dict[str, Any]] = []
    runs_csv = run_root / "runs.csv"
    write_rows(runs_csv, rows)
    build_map = {build.name: build for build in builds}
    system_indices = {case.case_id: index for index, case in enumerate(cases, start=1)}
    for case, build_name, form, input_file, output_stem, attempt in selected:
        row = run_one(
            system_index=system_indices[case.case_id],
            system_total=len(cases),
            run_root=run_root,
            case=case,
            build=build_map[build_name],
            input_form=form,
            input_file=input_file,
            output_stem=output_stem,
            attempt=attempt,
            input_hash=sha256_file(snapshot_dir / input_file),
            support_hashes=support_hashes_by_case[case.case_id],
            input_dir=snapshot_dir,
        )
        rows.append(row)
        write_rows(runs_csv, rows)
        if row["status"] == "interrupted":
            break

    failed = sum(row["status"] == "failed" for row in rows)
    incomplete = sum(row["status"] == "completed_missing_artifact" for row in rows)
    print(
        f"SUITE {len(rows)} runs | {failed} failed | {incomplete} missing artifacts | "
        f"results: {run_root}",
        flush=True,
    )
    if any(row["status"] == "interrupted" for row in rows):
        return 130
    return 1 if failed or incomplete else 0


if __name__ == "__main__":
    raise SystemExit(main())
