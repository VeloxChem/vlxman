#!/usr/bin/env python3
"""Extract selected scientific metrics from archived VeloxChem output files."""

from __future__ import annotations

import argparse
import csv
import hashlib
import re
import sys
import tempfile
from collections import Counter
from pathlib import Path

from hdf5_metrics import extract_hdf5_metrics
from run import is_checkpoint


CSV_FIELDS = [
    "batch",
    "case_id",
    "description",
    "build",
    "build_id",
    "input_form",
    "input_file",
    "attempt",
    "run_status",
    "metric_name",
    "state",
    "occurrence",
    "value",
    "units",
    "source_file",
    "metric_status",
    "source_kind",
    "source_dataset",
    "source_sha256",
    "result_scope",
    "parser_version",
    "metric_family",
    "phase_arbitrary",
]
PARSER_VERSION = "3-families"
NUMBER = r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][-+]?\d+)?"
ENERGY_PATTERN = re.compile(
    rf"^\s*(Total|Electronic|Nuclear Repulsion) Energy\s*:\s*({NUMBER})\s*a\.u\.",
    re.IGNORECASE,
)
REDUCED_SCF_PATTERN = re.compile(
    rf"SCF energy in reduced basis set:\s*({NUMBER})\s*a\.u\.",
    re.IGNORECASE,
)
OPTIMIZATION_ENERGY_PATTERN = re.compile(
    rf"\* Info \* Energy\s*:\s*({NUMBER})\s*a\.u\.",
    re.IGNORECASE,
)
ABSORPTION_PATTERN = re.compile(
    rf"Excited State\s+S(\d+):\s*({NUMBER})\s*a\.u\.\s*"
    rf"({NUMBER})\s*eV\s+Osc\.Str\.\s*({NUMBER})",
    re.IGNORECASE,
)
DIPOLE_COMPONENT_PATTERN = re.compile(
    rf"^\s*(X|Y|Z|Total)\s*:\s*({NUMBER})\s*a\.u\.\s*"
    rf"({NUMBER})\s*Debye",
    re.IGNORECASE,
)
POLARIZABILITY_PATTERN = re.compile(
    rf"Static polarizability alpha\(0\)\s*:\s*({NUMBER})\s*a\.u\.",
    re.IGNORECASE,
)

SOLVATION_PATTERN = re.compile(
    rf"^\s*(SMD Solvation|Electrostatic Solvation|GOSTSHYP Pressure) Energy\s*:\s*({NUMBER})\s*a\.u",
    re.IGNORECASE,
)
PE_CONTRIBUTION_PATTERN = re.compile(
    rf"^\s*(Electrostatic|Induced) Contribution\s*:\s*({NUMBER})\s*a\.u",
    re.IGNORECASE,
)
RESPONSE_HEADER_PATTERN = re.compile(
    r"(Quadratic|Cubic) response function:\s*<<\s*([^>]*?)\s*>>\s*\(([^)]*)\)",
    re.IGNORECASE,
)
RESPONSE_VALUE_PATTERN = re.compile(rf"^\s*(QRF|CRF)\s+({NUMBER})\s+({NUMBER})j")
ITERATIONS_PATTERN = re.compile(
    r"\*\*\*\s*(SCF|Linear response|Complex response|Coupled-Perturbed Kohn-Sham)"
    r" converged in (\d+) iterations",
    re.IGNORECASE,
)
LOPROP_MOLECULAR_PATTERN = re.compile(rf"^\s*alpha_(xx|yy|zz)\s*:\s*({NUMBER})\s*$")
LOPROP_ATOM_PATTERN = re.compile(rf"^\s*([A-Z][a-z]?)\s*:\s*((?:{NUMBER}\s*)+)$")
EXCITED_DIPOLE_PATTERN = re.compile(
    rf"<(\d+)\|mu\|\1>\s*:\s*({NUMBER})\s+({NUMBER})\s+({NUMBER})"
)
TEXT_FAMILIES = {
    "total_energy": "energy", "electronic_energy": "energy",
    "nuclear_repulsion_energy": "energy", "reduced_basis_scf_energy": "energy",
    "optimization_energy": "geometry", "excitation_energy": "excitation",
    "oscillator_strength": "excitation", "static_polarizability": "response",
    "smd_solvation_energy": "energy", "electrostatic_solvation_energy": "energy",
    "gostshyp_pressure_energy": "energy", "pe_electrostatic_energy": "energy",
    "pe_induced_energy": "energy",
}


def text_family(name: str) -> str:
    if name in TEXT_FAMILIES:
        return TEXT_FAMILIES[name]
    if name.startswith("ground_state_dipole_") or name.startswith("excited_state_dipole_"):
        return "property"
    if name.startswith("loprop_"):
        return "property"
    if name.startswith(("quadratic_response_", "cubic_response_")):
        return "response"
    if name.endswith("_iterations"):
        return "convergence"
    return ""


def _metric(
    name: str,
    value: str,
    units: str,
    state: str = "",
) -> dict[str, str]:
    return {
        "metric_name": name,
        "state": state,
        "value": value,
        "units": units,
        "metric_family": text_family(name),
    }


def extract_output_metrics(text: str) -> list[dict[str, str]]:
    metrics: list[dict[str, str]] = []
    dipole_window = 0
    section = ""
    response_label = ""
    atom_counts: Counter[str] = Counter()

    for line in text.splitlines():
        if "Ground State Dipole Moment" in line:
            dipole_window = 12
            continue

        stripped = line.strip()
        if stripped.startswith("Polarizable Embedding (PE) Energy Contributions"):
            section = "pe"
        elif stripped.startswith("Molecular Polarizabilities"):
            section = "loprop_molecular"
        elif stripped.startswith("Atomic Partial Charges"):
            section, atom_counts = "loprop_charges", Counter()
        elif stripped.startswith("Atomic Polarizabilities"):
            section, atom_counts = "loprop_polarizabilities", Counter()
        elif stripped.startswith(("!", "***")) or (stripped and set(stripped) == {"="}):
            section = ""

        solvation_match = SOLVATION_PATTERN.search(line)
        if solvation_match:
            label = solvation_match.group(1).lower().replace(" ", "_")
            metrics.append(_metric(f"{label}_energy", solvation_match.group(2), "a.u."))

        if section == "pe":
            pe_match = PE_CONTRIBUTION_PATTERN.search(line)
            if pe_match:
                metrics.append(_metric(
                    f"pe_{pe_match.group(1).lower()}_energy", pe_match.group(2), "a.u."))

        header_match = RESPONSE_HEADER_PATTERN.search(line)
        if header_match:
            operators = re.sub(r"\s+", "", header_match.group(2))
            frequencies = ",".join(part.strip() for part in header_match.group(3).split(","))
            response_label = f"<<{operators}>>@({frequencies})"
        value_match = RESPONSE_VALUE_PATTERN.search(line)
        if value_match:
            order = "quadratic" if value_match.group(1) == "QRF" else "cubic"
            for part, value in (("real", value_match.group(2)), ("imag", value_match.group(3))):
                metrics.append(_metric(
                    f"{order}_response_function_{part}", value, "a.u.", response_label))

        iterations_match = ITERATIONS_PATTERN.search(line)
        if iterations_match:
            solver = iterations_match.group(1).lower().replace("-", "_").replace(" ", "_")
            metrics.append(_metric(f"{solver}_iterations", iterations_match.group(2),
                                   "dimensionless"))

        if section == "loprop_molecular":
            loprop_match = LOPROP_MOLECULAR_PATTERN.search(line)
            if loprop_match:
                metrics.append(_metric(f"loprop_molecular_polarizability_{loprop_match.group(1)}",
                                       loprop_match.group(2), "a.u."))
        elif section in ("loprop_charges", "loprop_polarizabilities"):
            atom_match = LOPROP_ATOM_PATTERN.search(line)
            if atom_match:
                values = atom_match.group(2).split()
                atom_counts["atom"] += 1
                state = f"atom{atom_counts['atom']}"
                if section == "loprop_charges" and len(values) == 1:
                    metrics.append(_metric("loprop_charge", values[0], "e", state))
                elif section == "loprop_polarizabilities" and len(values) == 6:
                    for component, value in zip(("xx", "xy", "xz", "yy", "yz", "zz"), values):
                        metrics.append(_metric(
                            f"loprop_atomic_polarizability_{component}", value, "a.u.", state))

        excited_match = EXCITED_DIPOLE_PATTERN.search(line)
        if excited_match:
            for component, value in zip("xyz", excited_match.groups()[1:]):
                metrics.append(_metric(f"excited_state_dipole_{component}", value, "a.u.",
                                       f"S{excited_match.group(1)}"))

        energy_match = ENERGY_PATTERN.search(line)
        if energy_match:
            energy_name = energy_match.group(1).lower().replace(" ", "_")
            metrics.append(_metric(f"{energy_name}_energy", energy_match.group(2), "a.u."))

        reduced_scf_match = REDUCED_SCF_PATTERN.search(line)
        if reduced_scf_match:
            metrics.append(
                _metric("reduced_basis_scf_energy", reduced_scf_match.group(1), "a.u.")
            )

        optimization_match = OPTIMIZATION_ENERGY_PATTERN.search(line)
        if optimization_match:
            metrics.append(
                _metric("optimization_energy", optimization_match.group(1), "a.u.")
            )

        absorption_match = ABSORPTION_PATTERN.search(line)
        if absorption_match:
            state = f"S{absorption_match.group(1)}"
            metrics.extend(
                (
                    _metric(
                        "excitation_energy",
                        absorption_match.group(2),
                        "a.u.",
                        state,
                    ),
                    _metric(
                        "excitation_energy",
                        absorption_match.group(3),
                        "eV",
                        state,
                    ),
                    _metric(
                        "oscillator_strength",
                        absorption_match.group(4),
                        "dimensionless",
                        state,
                    ),
                )
            )

        if dipole_window:
            dipole_match = DIPOLE_COMPONENT_PATTERN.search(line)
            if dipole_match:
                component = dipole_match.group(1).lower()
                metrics.extend(
                    (
                        _metric(f"ground_state_dipole_{component}", dipole_match.group(2), "a.u."),
                        _metric(
                            f"ground_state_dipole_{component}",
                            dipole_match.group(3),
                            "Debye",
                        ),
                    )
                )
            dipole_window -= 1

        polarizability_match = POLARIZABILITY_PATTERN.search(line)
        if polarizability_match:
            metrics.append(
                _metric(
                    "static_polarizability",
                    polarizability_match.group(1),
                    "a.u.",
                )
            )

    counts: Counter[tuple[str, str, str]] = Counter()
    for metric in metrics:
        key = (metric["metric_name"], metric["state"], metric["units"])
        counts[key] += 1
        metric["occurrence"] = str(counts[key])
    return metrics


def _record(
    run: dict[str, str],
    batch: str,
    source_file: str,
    metric: dict[str, str],
    metric_status: str,
) -> dict[str, str]:
    record = {
        field: run.get(field, "")
        for field in (
            "case_id",
            "description",
            "build",
            "build_id",
            "input_form",
            "input_file",
            "attempt",
        )
    }
    return {
        "batch": batch,
        **record,
        "run_status": run.get("status", ""),
        "metric_name": metric.get("metric_name", ""),
        "state": metric.get("state", ""),
        "occurrence": metric.get("occurrence", ""),
        "value": metric.get("value", ""),
        "units": metric.get("units", ""),
        "source_file": source_file,
        "metric_status": metric_status,
        "source_kind": metric.get("source_kind", "text"),
        "source_dataset": metric.get("source_dataset", ""),
        "source_sha256": metric.get("source_sha256", ""),
        "result_scope": metric.get("result_scope", "saved_result" if metric.get("source_kind") == "hdf5" else "printed_sequence"),
        "parser_version": PARSER_VERSION,
        "metric_family": metric.get("metric_family", ""),
        "phase_arbitrary": metric.get("phase_arbitrary", ""),
    }


def _safe_artifact_path(batch_root: Path, artifact_directory: str, filename: str) -> Path:
    root = batch_root.resolve()
    artifact_dir = (root / artifact_directory).resolve()
    output_path = (artifact_dir / filename).resolve()
    if not artifact_dir.is_relative_to(root) or not output_path.is_relative_to(artifact_dir):
        raise ValueError(f"Output path escapes the results batch: {filename!r}")
    return output_path


def extract_batch(batch_root: Path) -> list[dict[str, str]]:
    batch_root = batch_root.expanduser().resolve()
    runs_path = batch_root / "runs.csv"
    if not runs_path.is_file():
        raise FileNotFoundError(f"Could not find runs.csv in {batch_root}")

    records: list[dict[str, str]] = []
    with runs_path.open(newline="", encoding="utf-8-sig") as runs_file:
        reader = csv.DictReader(runs_file)
        required_fields = {"case_id", "build", "input_form", "artifact_directory", "out_files"}
        missing_fields = required_fields - set(reader.fieldnames or [])
        if missing_fields:
            raise ValueError(f"runs.csv is missing required columns: {', '.join(sorted(missing_fields))}")

        for run in reader:
            artifact_directory = run.get("artifact_directory", "")
            h5_files = [name for name in run.get("h5_files", "").split("|") if name]
            if not h5_files:
                records.append(_record(run, batch_root.name, "", {
                    "metric_name": "extraction_status", "value": "No archived result HDF5",
                    "source_kind": "hdf5",
                }, "missing_hdf5"))
            for filename in h5_files:
                path = _safe_artifact_path(batch_root, artifact_directory, filename)
                source = path.relative_to(batch_root).as_posix()
                if is_checkpoint(path):
                    records.append(_record(run, batch_root.name, source, {
                        "metric_name": "extraction_status", "value": "Checkpoint file refused",
                        "source_kind": "hdf5",
                    }, "checkpoint_refused"))
                    continue
                try:
                    metrics = extract_hdf5_metrics(path)
                    hasher = hashlib.sha256()
                    with path.open("rb") as stream:
                        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                            hasher.update(chunk)
                    digest = hasher.hexdigest()
                except (OSError, ValueError, KeyError, UnicodeError) as error:
                    records.append(_record(run, batch_root.name, source, {
                        "metric_name": "extraction_status", "value": str(error),
                        "source_kind": "hdf5",
                    }, "hdf5_error"))
                    continue
                for metric in metrics:
                    metric["source_sha256"] = digest
                    records.append(_record(run, batch_root.name, source, metric,
                                           metric.get("metric_status", "extracted_from_hdf5")))
            # The terminal log holds the full program output; archived .out files are
            # side outputs (e.g. vibrational summaries, conformers) parsed in addition.
            sources: list[tuple[Path, str]] = []
            terminal_log = run.get("terminal_log", "")
            if terminal_log:
                sources.append((_safe_artifact_path(batch_root, "", terminal_log), ""))
            for output_file in [name for name in run.get("out_files", "").split("|") if name]:
                sources.append((_safe_artifact_path(batch_root, artifact_directory, output_file),
                                Path(output_file).stem))
            if not sources:
                metric = {"metric_name": "extraction_status", "value": "no_output_file"}
                records.append(_record(run, batch_root.name, "", metric, "missing_output"))
                continue

            for output_path, side_label in sources:
                relative_source = output_path.relative_to(batch_root).as_posix()
                if not output_path.is_file():
                    metric = {
                        "metric_name": "extraction_status",
                        "value": "output_file_missing",
                    }
                    records.append(
                        _record(run, batch_root.name, relative_source, metric, "missing_output")
                    )
                    continue

                metrics = extract_output_metrics(
                    output_path.read_text(encoding="utf-8", errors="replace")
                )
                if not metrics:
                    if side_label:
                        continue
                    metric = {
                        "metric_name": "extraction_status",
                        "value": "no_supported_metrics_found",
                    }
                    records.append(
                        _record(run, batch_root.name, relative_source, metric, "no_metrics_found")
                    )
                    continue

                for extracted in metrics:
                    extracted["metric_name"] = "log_" + extracted["metric_name"]
                    if side_label:
                        extracted["state"] = "/".join(
                            part for part in (side_label, extracted["state"]) if part)
                    records.append(
                        _record(
                            run,
                            batch_root.name,
                            relative_source,
                            extracted,
                            "extracted" if side_label else "extracted_from_terminal_log",
                        )
                    )
    return records


def write_metrics(output_path: Path, records: list[dict[str, str]]) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            "w",
            newline="",
            encoding="utf-8",
            dir=output_path.parent,
            prefix=f".{output_path.name}.",
            suffix=".tmp",
            delete=False,
        ) as output_file:
            temporary_path = Path(output_file.name)
            writer = csv.DictWriter(output_file, fieldnames=CSV_FIELDS)
            writer.writeheader()
            writer.writerows(records)
        temporary_path.replace(output_path)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Extract selected scientific metrics from an existing validation results batch."
    )
    parser.add_argument(
        "batch_directory",
        type=Path,
        help="Results directory containing runs.csv and archived .out files",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Destination CSV (default: metrics.csv in the batch directory)",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    output_path = args.output or args.batch_directory / "metrics.csv"
    if output_path.suffix.lower() != ".csv" or output_path.name == "runs.csv":
        raise ValueError("Metrics output must be a CSV other than runs.csv; archived outputs cannot be overwritten.")
    records = extract_batch(args.batch_directory)
    write_metrics(output_path, records)

    extracted_count = sum(
        record["metric_status"] in ("extracted", "extracted_from_terminal_log", "extracted_from_hdf5")
        for record in records
    )
    status_count = len(records) - extracted_count
    print(
        f"Wrote {len(records)} metric rows ({extracted_count} extracted, "
        f"{status_count} extraction status rows) to {output_path}",
        flush=True,
    )
    if status_count:
        print(
            "Some outputs were missing or contained no supported metrics; "
            "see metric_status and metric_name in the CSV.",
            file=sys.stderr,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
