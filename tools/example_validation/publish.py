"""Explicit, hash-checked publication of one canonical conda example pair."""

from __future__ import annotations

import argparse
import csv
import json
import os
import shutil
import tempfile
from pathlib import Path

import run
from coherence import validate_cases
from hdf5_metrics import extract_hdf5_metrics


FIELDS = [
    "destination", "sha256", "batch", "case_id", "build", "build_id",
    "input_form", "attempt", "source", "input_sha256", "support_files_sha256",
    "approver", "approved_at", "notes", "viamd_reviewer", "viamd_reviewed_at",
]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def inside(root: Path, relative: str) -> Path:
    path = Path(relative)
    if path.is_absolute() or ".." in path.parts or not path.parts:
        raise ValueError(f"Unsafe relative path: {relative}")
    resolved = (root / path).resolve()
    if not resolved.is_relative_to(root.resolve()):
        raise ValueError(f"Path escapes expected directory: {relative}")
    return resolved


def validate_plan(plan: dict, root: Path) -> tuple[list[tuple[Path, Path]], list[dict]]:
    if not isinstance(plan, dict):
        raise ValueError("Publication plan must be a JSON object.")
    output = root / "output_files"
    if not output.is_dir() or output.is_symlink():
        raise ValueError("The canonical output_files directory must exist and must not be a symbolic link.")
    if plan.get("version") != 1 or plan.get("approved") is not True or plan.get("build") != "conda":
        raise ValueError("Version 1, explicit approval and a conda-labelled build are required.")
    for field in ("batch", "case_id", "build_id", "input_form", "attempt", "approver", "approved_at", "notes"):
        if not isinstance(plan.get(field), str) or not plan[field].strip():
            raise ValueError(f"Missing publication field: {field}")
    if Path(plan["batch"]).name != plan["batch"]:
        raise ValueError("Batch must be a single directory name.")
    batch = inside(root / ".example-validation-results", plan["batch"])
    metadata = json.loads((batch / "run_metadata.json").read_text())
    if metadata.get("builds", {}).get("conda", {}).get("build_id") != plan["build_id"]:
        raise ValueError("Build identity differs from batch metadata.")
    identity = ("case_id", "build", "build_id", "input_form", "attempt")
    matches = [row for row in read_csv(batch / "runs.csv")
               if all(row.get(key) == plan[key] for key in identity)]
    if len(matches) != 1:
        raise ValueError("Run identity is missing or ambiguous.")
    row = matches[0]
    snapshot_relative = row.get("input_snapshot_directory") or metadata.get("input_snapshot_directory", "")
    snapshot = inside(batch, snapshot_relative)
    if not snapshot_relative or not snapshot.is_dir():
        raise ValueError("Frozen input snapshot required; legacy batches cannot be published.")
    if row["status"] != "completed" or row["return_code"] != "0" or not row["finished_at"]:
        raise ValueError("Only successful, completed runs with both artifacts may be published.")
    case = next((case for case in run.load_manifest() if case.case_id == plan["case_id"]), None)
    if case is None:
        raise ValueError("Case is not in the current documented manifest.")
    input_name = case.python_file if plan["input_form"] == "python" else case.inp_file
    if plan["input_form"] not in {"python", "inp"} or row["input_file"] != input_name:
        raise ValueError("Recorded input does not match the current manifest.")
    validate_cases([case], root / "input_files")
    validate_cases([case], snapshot)
    for filename in filter(None, (case.python_file, case.inp_file, *case.support_files)):
        if run.sha256_file(inside(snapshot, filename)) != run.sha256_file(inside(root / "input_files", filename)):
            raise ValueError(f"Frozen input differs from current manual input: {filename}")
    if run.sha256_file(inside(snapshot, input_name)) != row["input_sha256"]:
        raise ValueError("Recorded input hash does not match frozen input.")
    supports = "|".join(f"{asset}:{run.sha256_file(inside(snapshot, asset))}" for asset in case.support_files)
    if supports != row["support_files_sha256"]:
        raise ValueError("Recorded support hashes do not match frozen input.")
    h5 = row["h5_files"].split("|")
    out = row["out_files"].split("|")
    if len(h5) != 1 or not h5[0] or len(out) != 1 or not out[0]:
        raise ValueError("Multi-artifact publication needs an explicit mapping; refusing to guess.")
    expected = {f"{case.case_id}.h5": f"{row['artifact_directory']}/{h5[0]}",
                f"{case.case_id}.out": f"{row['artifact_directory']}/{out[0]}"}
    files = plan.get("files")
    if not isinstance(files, list) or len(files) != 2 or not all(isinstance(file, dict) for file in files):
        raise ValueError("Plan must contain two file records.")
    if {file.get("destination") for file in files} != set(expected):
        raise ValueError("Plan must contain exactly the canonical HDF5/output destinations.")
    reviews = read_csv(batch / "reviews.csv")
    metrics = read_csv(batch / "metrics.csv")
    pairs = []
    provenance = []
    review = None
    for file in sorted(files, key=lambda item: item["destination"]):
        destination_name = file["destination"]
        if file.get("source") != expected[destination_name]:
            raise ValueError("Source mapping differs from recorded artifacts.")
        source = inside(batch, file["source"])
        destination = inside(root / "output_files", destination_name)
        if destination.is_symlink() or (root / "output_files" / destination_name).is_symlink():
            raise ValueError("Canonical destinations must not be symbolic links.")
        digest = run.sha256_file(source)
        if digest != file.get("sha256"):
            raise ValueError(f"Source hash changed: {source}")
        previous = run.sha256_file(destination) if destination.exists() else None
        if "previous_sha256" not in file or previous != file["previous_sha256"]:
            raise ValueError(f"Destination changed since preview: {destination_name}")
        if destination_name.endswith(".h5"):
            if run.is_checkpoint(source):
                raise ValueError("Checkpoint cannot be published.")
            extracted = extract_hdf5_metrics(source)
            if any(item["metric_name"] == "extraction_status" for item in extracted):
                raise ValueError("HDF5 is missing required datasets.")
            matching_reviews = [item for item in reviews if all(item.get(key) == plan[key] for key in identity)
                                and item.get("batch") == plan["batch"] and item.get("h5_path") == file["source"]]
            if len(matching_reviews) != 1:
                raise ValueError("A unique saved VIAMD review is required.")
            review = matching_reviews[0]
            if review["h5_sha256"] != digest or review["review_status"] != "passed" or not review["reviewer"] or not review["reviewed_at"]:
                raise ValueError("VIAMD review is absent, stale or not passed.")
            if any(review.get(key) != "true" for key in ("opens_correctly", "geometry_correct", "expected_data_accessible")):
                raise ValueError("All VIAMD checks must pass.")
            selected_metrics = [item for item in metrics if all(item.get(key) == plan[key] for key in identity)
                                and item.get("source_kind") == "hdf5"]
            if not any(item["metric_name"] == "total_energy" for item in selected_metrics) or any(
                item["metric_name"] == "extraction_status" or item["source_sha256"] != digest for item in selected_metrics
            ):
                raise ValueError("Fresh, error-free HDF5 metrics are required.")
            energies = [item for item in selected_metrics if item["metric_name"] == "total_energy"]
            saved_energy = next(item["value"] for item in extracted if item["metric_name"] == "total_energy")
            if len(energies) != 1 or energies[0].get("source_dataset") != "scf/scf_energy" or energies[0].get("value") != saved_energy:
                raise ValueError("CSV saved SCF energy differs from the actual HDF5 dataset.")
        pairs.append((source, destination))
        provenance.append({**{key: plan[key] for key in identity},
                           **{key: plan[key] for key in ("batch", "approver", "approved_at", "notes")},
                           "destination": destination_name, "source": file["source"], "sha256": digest,
                           "input_sha256": row["input_sha256"], "support_files_sha256": supports})
    for record in provenance:
        record.update(viamd_reviewer=review["reviewer"], viamd_reviewed_at=review["reviewed_at"])
    return pairs, provenance


def publish(plan: dict, root: Path, apply: bool = False) -> list[dict]:
    pairs, records = validate_plan(plan, root)
    if not apply:
        return records
    output = root / "output_files"
    lock = output / ".publication.lock"
    with lock.open("x") as handle:
        handle.write(str(os.getpid()))
    try:
        pairs, records = validate_plan(plan, root)
        ledger = output / "publication.csv"
        if ledger.is_symlink():
            raise ValueError("Publication ledger must not be a symbolic link.")
        old = read_csv(ledger) if ledger.exists() else []
        if old and (any(set(record) != set(FIELDS) for record in old)
                    or len({record["destination"] for record in old}) != len(old)):
            raise ValueError("Invalid or duplicate existing publication ledger.")
        destinations = {record["destination"] for record in records}
        merged = [record for record in old if record["destination"] not in destinations] + records
        with tempfile.TemporaryDirectory(prefix=".publish-", dir=output) as directory:
            staging = Path(directory)
            staged = []
            for source, destination in pairs:
                candidate = staging / destination.name
                shutil.copy2(source, candidate)
                if run.sha256_file(candidate) != next(record["sha256"] for record in records if record["destination"] == destination.name):
                    raise ValueError("Staged copy hash verification failed.")
                staged.append((candidate, destination))
            candidate_ledger = staging / "publication.csv"
            with candidate_ledger.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=FIELDS)
                writer.writeheader()
                writer.writerows(sorted(merged, key=lambda record: record["destination"]))
            staged.append((candidate_ledger, ledger))
            validate_plan(plan, root)
            backups = []
            for _, destination in staged:
                backup = staging / f"{destination.name}.backup"
                if destination.exists():
                    shutil.copy2(destination, backup)
                backups.append((destination, backup if backup.exists() else None))
            replaced = []
            try:
                for candidate, destination in staged:
                    os.replace(candidate, destination)
                    replaced.append(destination)
                for record in records:
                    if run.sha256_file(output / record["destination"]) != record["sha256"]:
                        raise ValueError("Published hash verification failed.")
            except Exception:
                for destination, backup in reversed(backups):
                    if destination in replaced:
                        if backup is None:
                            destination.unlink()
                        else:
                            os.replace(backup, destination)
                raise
    finally:
        lock.unlink()
    return records


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("--apply", action="store_true", help="Explicitly replace canonical outputs after validation")
    args = parser.parse_args()
    try:
        records = publish(json.loads(args.plan.read_text()), run.ROOT, args.apply)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"Publication blocked: {error}\n")
    for record in records:
        print(f"{'Published' if args.apply else 'Dry-run'}: {record['destination']} [{record['build_id']}] {record['sha256']}")


if __name__ == "__main__":
    main()
