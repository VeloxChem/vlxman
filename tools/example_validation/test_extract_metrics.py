import csv
import tempfile
import unittest
from pathlib import Path

import extract_metrics
import h5py
from hdf5_metrics import extract_hdf5_metrics


class OutputMetricTests(unittest.TestCase):
    def test_extracts_supported_scalar_and_excitation_metrics(self):
        output = """
* Info * ...done. SCF energy in reduced basis set: -10.125000 a.u. Time: 0.1 sec.
               Total Energy : -10.500000 a.u.
               Electronic Energy : -12.000000 a.u.
               Nuclear Repulsion Energy : 1.500000 a.u.
               Ground State Dipole Moment
                                    X   : 1.000000 a.u. 2.541746 Debye
                                    Y   : 0.000000 a.u. 0.000000 Debye
                                    Z   : -1.000000 a.u. -2.541746 Debye
                                  Total : 1.414214 a.u. 3.592794 Debye
               Excited State S1: 0.10000000 a.u. 2.72114 eV Osc.Str. 0.1250
               Static polarizability alpha(0) : 5.250000 a.u.
"""

        metrics = extract_metrics.extract_output_metrics(output)
        values = {(item["metric_name"], item["state"], item["units"]): item["value"] for item in metrics}

        self.assertEqual(values[("total_energy", "", "a.u.")], "-10.500000")
        self.assertEqual(values[("reduced_basis_scf_energy", "", "a.u.")], "-10.125000")
        self.assertEqual(values[("ground_state_dipole_x", "", "Debye")], "2.541746")
        self.assertEqual(values[("excitation_energy", "S1", "eV")], "2.72114")
        self.assertEqual(values[("oscillator_strength", "S1", "dimensionless")], "0.1250")
        self.assertEqual(values[("static_polarizability", "", "a.u.")], "5.250000")

    def test_labels_repeated_metrics_by_occurrence(self):
        metrics = extract_metrics.extract_output_metrics(
            "Total Energy : -1.0 a.u.\nTotal Energy : -2.0 a.u.\n"
        )

        self.assertEqual([item["occurrence"] for item in metrics], ["1", "2"])

    def test_occurrence_counts_are_separate_for_each_unit(self):
        metrics = extract_metrics.extract_output_metrics(
            "Excited State S1: 0.10000000 a.u. 2.72114 eV Osc.Str. 0.1250\n"
        )
        self.assertTrue(all(item["occurrence"] == "1" for item in metrics))


class BatchExtractionTests(unittest.TestCase):
    def test_extracts_terminal_log_when_no_output_file_was_archived(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            batch = Path(temporary_directory)
            artifacts = batch / "case" / "artifacts"
            artifacts.mkdir(parents=True)
            log = artifacts / "terminal.log"
            log.write_text("Total Energy : -5.0 a.u.\n")
            with (batch / "runs.csv").open("w", newline="", encoding="utf-8") as stream:
                writer = csv.DictWriter(stream, fieldnames=[
                    "case_id", "build", "input_form", "artifact_directory", "out_files",
                    "terminal_log", "status",
                ])
                writer.writeheader()
                writer.writerow({
                    "case_id": "case", "build": "master", "input_form": "python",
                    "artifact_directory": "case/artifacts", "out_files": "",
                    "terminal_log": "case/artifacts/terminal.log",
                    "status": "completed_missing_artifact",
                })
            records = extract_metrics.extract_batch(batch)
            text = [record for record in records if record["metric_name"] == "log_total_energy"]
            self.assertEqual(len(text), 1)
            self.assertEqual(text[0]["value"], "-5.0")
            self.assertEqual(text[0]["metric_status"], "extracted_from_terminal_log")
            self.assertEqual(text[0]["source_file"], "case/artifacts/terminal.log")
            self.assertEqual(text[0]["run_status"], "completed_missing_artifact")
            self.assertTrue(any(record["metric_status"] == "missing_hdf5" for record in records))

    def test_terminal_log_is_parsed_alongside_side_output_files(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            batch = Path(temporary_directory)
            artifacts = batch / "case" / "artifacts"
            artifacts.mkdir(parents=True)
            (artifacts / "terminal.log").write_text("Total Energy : -5.0 a.u.\n")
            (artifacts / "conf_1.out").write_text("Total Energy : -6.0 a.u.\n")
            (artifacts / "conf_2.out").write_text("Total Energy : -7.0 a.u.\n")
            (artifacts / "case-vib-results.out").write_text("Vibrational Analysis\n")
            with (batch / "runs.csv").open("w", newline="", encoding="utf-8") as stream:
                writer = csv.DictWriter(stream, fieldnames=[
                    "case_id", "build", "input_form", "artifact_directory", "out_files",
                    "terminal_log", "status",
                ])
                writer.writeheader()
                writer.writerow({
                    "case_id": "case", "build": "master", "input_form": "inp",
                    "artifact_directory": "case/artifacts",
                    "out_files": "conf_1.out|conf_2.out|case-vib-results.out",
                    "terminal_log": "case/artifacts/terminal.log", "status": "completed",
                })
            records = extract_metrics.extract_batch(batch)
            energies = {record["state"]: record["value"] for record in records
                        if record["metric_name"] == "log_total_energy"}
            self.assertEqual(energies, {"": "-5.0", "conf_1": "-6.0", "conf_2": "-7.0"})
            self.assertFalse(any(record["metric_status"] == "no_metrics_found" for record in records))

    def test_extracts_archived_output_and_records_missing_output(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            batch = Path(temporary_directory) / "batch"
            artifact_directory = batch / "case-a" / "master" / "python" / "attempt-01" / "artifacts"
            artifact_directory.mkdir(parents=True)
            (artifact_directory / "case-a.out").write_text("Total Energy : -5.0 a.u.\n")
            with (batch / "runs.csv").open("w", newline="", encoding="utf-8") as runs_file:
                writer = csv.DictWriter(
                    runs_file,
                    fieldnames=[
                        "case_id",
                        "description",
                        "build",
                        "build_id",
                        "input_form",
                        "input_file",
                        "attempt",
                        "status",
                        "artifact_directory",
                        "out_files",
                    ],
                )
                writer.writeheader()
                writer.writerow(
                    {
                        "case_id": "case-a",
                        "description": "test",
                        "build": "master",
                        "build_id": "test",
                        "input_form": "python",
                        "input_file": "case-a.py",
                        "attempt": "1",
                        "status": "completed",
                        "artifact_directory": str(artifact_directory.relative_to(batch)),
                        "out_files": "case-a.out",
                    }
                )
                writer.writerow(
                    {
                        "case_id": "case-b",
                        "description": "test",
                        "build": "master",
                        "build_id": "test",
                        "input_form": "inp",
                        "input_file": "case-b.inp",
                        "attempt": "1",
                        "status": "completed_missing_artifact",
                        "artifact_directory": "case-b/master/inp/attempt-01/artifacts",
                        "out_files": "",
                    }
                )

            records = extract_metrics.extract_batch(batch)
            records = [record for record in records if record["source_kind"] == "text"]

            self.assertEqual(records[0]["metric_name"], "log_total_energy")
            self.assertEqual(records[0]["value"], "-5.0")
            self.assertEqual(records[0]["metric_status"], "extracted")
            self.assertEqual(records[1]["metric_name"], "extraction_status")
            self.assertEqual(records[1]["value"], "no_output_file")
            self.assertEqual(records[1]["metric_status"], "missing_output")

    def test_rejects_output_paths_outside_the_batch(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            batch = Path(temporary_directory) / "batch"
            batch.mkdir()

            with self.assertRaises(ValueError):
                extract_metrics._safe_artifact_path(batch, "../outside", "case.out")


class Hdf5MetricTests(unittest.TestCase):
    def test_refuses_checkpoint_files_and_protects_runs_csv(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            artifacts = root / "artifacts"
            artifacts.mkdir()
            (artifacts / "case_scf.h5").write_bytes(b"not read")
            with (root / "runs.csv").open("w", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=[
                    "case_id", "build", "input_form", "artifact_directory", "out_files", "h5_files",
                ])
                writer.writeheader()
                writer.writerow({
                    "case_id": "case", "build": "master", "input_form": "python",
                    "artifact_directory": "artifacts", "out_files": "", "h5_files": "case_scf.h5",
                })
            rows = extract_metrics.extract_batch(root)
            self.assertTrue(any(row["metric_status"] == "checkpoint_refused" for row in rows))
            before = (root / "runs.csv").read_bytes()
            with self.assertRaisesRegex(ValueError, "other than runs.csv"):
                extract_metrics.main([str(root), "--output", str(root / "runs.csv")])
            self.assertEqual((root / "runs.csv").read_bytes(), before)

    def test_saved_scf_energy_metadata_states_and_optimization_are_distinct(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "result.h5"
            with h5py.File(path, "w") as handle:
                handle["scf/scf_energy"] = -5.12345678901234
                handle["nuclear_repulsion"] = [1.0]
                handle["basis_set"] = [b"DEF2-SVP"]
                handle["dft_func_label"] = [b"B3LYP"]
                handle["scf/dipole_moment"] = [0.0, 3.0, 4.0]
                handle["rsp/eigenvalues"] = [0.1, 0.2]
                handle["rsp/oscillator_strengths"] = [0.01, 0.02]
                handle["opt/opt_energies"] = [-5.0, -4.9]
                handle["opt/opt_coordinates_au"] = [[[0.0, 0.0, 0.0]], [[0.0, 0.0, 2.0]]]
                handle["opt/final_geometry"] = b"1\n\nH 0.0 0.0 1.0\n"
                handle["atom_coordinates"] = [[0.0, 0.0, 1.0]]
            rows = extract_hdf5_metrics(path)
            values = {(row["metric_name"], row["state"]): row for row in rows}
            self.assertEqual(float(values[("total_energy", "")]["value"]), -5.12345678901234)
            self.assertEqual(values[("total_energy", "")]["source_dataset"], "scf/scf_energy")
            self.assertEqual(values[("method", "")]["value"], "B3LYP")
            self.assertEqual(float(values[("ground_state_dipole_total", "")]["value"]), 5.0)
            self.assertEqual(float(values[("excitation_energy", "S2")]["value"]), 0.2)
            self.assertEqual(float(values[("last_optimization_path_energy", "")]["value"]), -4.9)
            self.assertEqual(float(values[("last_optimization_path_coordinate_z", "atom1")]["value"]), 2.0)
            self.assertEqual(values[("final_geometry_coordinate_z", "atom1")]["units"], "angstrom")
            self.assertTrue(all(row["source_kind"] == "hdf5" for row in rows))

    def test_rejects_wrong_shapes_and_reports_missing_scf_dataset(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "result.h5"
            with h5py.File(path, "w") as handle:
                handle["scf/scf_energy"] = [1.0, 2.0]
            with self.assertRaisesRegex(ValueError, "expected one scalar"):
                extract_hdf5_metrics(path)
            with h5py.File(path, "w") as handle:
                handle["basis_set"] = [b"DEF2-SVP"]
            rows = extract_hdf5_metrics(path)
            self.assertTrue(any(row.get("metric_status") == "missing_hdf5_dataset" for row in rows))

    def test_batch_keeps_hdf5_result_and_initial_log_energy_separate(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            artifacts = root / "artifacts"
            artifacts.mkdir()
            with h5py.File(artifacts / "result.h5", "w") as handle:
                handle["scf/scf_energy"] = -6.0
            (artifacts / "terminal.log").write_text("Total Energy : -5.0 a.u.\n")
            with (root / "runs.csv").open("w", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=[
                    "case_id", "build", "input_form", "artifact_directory",
                    "out_files", "h5_files", "terminal_log",
                ])
                writer.writeheader()
                writer.writerow({
                    "case_id": "case", "build": "master", "input_form": "python",
                    "artifact_directory": "artifacts", "out_files": "",
                    "h5_files": "result.h5", "terminal_log": "artifacts/terminal.log",
                })
            rows = extract_metrics.extract_batch(root)
            values = {row["metric_name"]: row for row in rows}
            self.assertEqual(values["total_energy"]["value"], "-6")
            self.assertEqual(values["log_total_energy"]["value"], "-5.0")
            self.assertEqual(len(values["total_energy"]["source_sha256"]), 64)


class ExtendedMetricTests(unittest.TestCase):
    def _h5(self, directory, build):
        path = Path(directory) / "results.h5"
        with h5py.File(path, "w") as handle:
            for name, value in {
                "scf/scf_energy": [-1.5], "basis_set": [b"STO-3G"], "dft_func_label": [b"HF"],
                "molecular_charge": [0], "spin_multiplicity": [1], "number_of_atoms": [1],
                "atom_coordinates": [[0.0, 0.0, 0.0]], "nuclear_charges": [1],
            }.items():
                handle.create_dataset(name, data=value)
            build(handle)
        return path

    def test_decodes_response_dicts_phase_flags_orbitals_and_settings(self):
        def build(handle):
            functions = handle.create_group("rsp/response_functions")
            functions.attrs.update(value_type="dict", dict_storage="entries", length=1)
            entry = functions.create_group("0")
            entry.attrs["value_type"] = "dict_entry"
            key = entry.create_group("__key__")
            key.attrs.update(value_type="tuple", length=3)
            key.create_dataset("0", data=b"x")
            key.create_dataset("1", data=b"y")
            key.create_dataset("2", data=0.05)
            entry.create_dataset("__value__", data=1.5 - 0.25j)
            handle.create_dataset("rsp/electric_transition_dipoles", data=[[0.1, -0.2, 0.3]])
            handle.create_dataset("scf/E_alpha", data=[-2.0, -1.0, 0.5, 1.0])
            handle.create_dataset("scf/occ_alpha", data=[1.0, 1.0, 0.0, 0.0])
            handle.create_dataset("scf/scf_history_energy", data=[-1.0, -1.4, -1.5])
            handle.create_dataset("scf/xcfun", data=b"B3LYP")
            handle.create_dataset("scf/potfile", data=b"/some/dir/env.pot")
            handle.create_dataset("scf/restart", data=True)

        with tempfile.TemporaryDirectory() as directory:
            rows = extract_hdf5_metrics(self._h5(directory, build))
        by_key = {(row["metric_name"], row["state"]): row for row in rows}
        self.assertEqual(by_key[("response_function_real", "x,y,0.050000")]["value"], "1.5")
        self.assertEqual(by_key[("response_function_imag", "x,y,0.050000")]["value"], "-0.25")
        self.assertEqual(by_key[("response_function_real", "x,y,0.050000")]["metric_family"], "response")
        dipole = by_key[("electric_transition_dipole_y", "S1")]
        self.assertEqual((dipole["phase_arbitrary"], dipole["metric_family"]), ("true", "excitation"))
        self.assertEqual(by_key[("orbital_energy_alpha", "HOMO")]["value"], "-1")
        self.assertEqual(by_key[("orbital_energy_alpha", "LUMO+1")]["value"], "1")
        self.assertEqual(by_key[("scf_iterations", "")]["value"], "3")
        self.assertEqual(by_key[("setting_scf_xcfun", "")]["value"], "B3LYP")
        self.assertEqual(by_key[("setting_scf_potfile", "")]["value"], "env.pot")
        self.assertNotIn(("setting_scf_restart", ""), by_key)
        self.assertEqual(by_key[("total_energy", "")]["metric_family"], "energy")
        self.assertFalse(any(row["metric_name"] == "extraction_status" for row in rows))

    def test_unexpected_optional_layout_warns_without_failing(self):
        def build(handle):
            handle.create_dataset("rsp/electric_transition_dipoles", data=[1.0, 2.0])

        with tempfile.TemporaryDirectory() as directory:
            rows = extract_hdf5_metrics(self._h5(directory, build))
        warnings = [row for row in rows if row["metric_name"] == "extraction_warning"]
        self.assertEqual(len(warnings), 1)
        self.assertFalse(any(row["metric_name"] == "extraction_status" for row in rows))

    def test_extracts_log_only_properties(self):
        text = "\n".join([
            "   SMD Solvation Energy        :   -0.0078353395 a.u",
            "   Polarizable Embedding (PE) Energy Contributions",
            "   Electrostatic Contribution  :   -0.0066577451 a.u.",
            "   Induced Contribution        :   -0.0386889685 a.u.",
            "   Quadratic response function: << z;x,x >>  (0.0656,0.0656)",
            "   QRF     -0.07610621   0.89411270j",
            "   *** SCF converged in 10 iterations. Time: 0.5 sec.",
            "   Local Properties (LoProp)",
            "   Molecular Polarizabilities",
            "   alpha_xx  :  7.7645",
            "   Atomic Partial Charges (a.u.)",
            "   O  :  -0.6791",
            "   H  :   0.3396",
            "   Atomic Polarizabilities (a.u.)",
            "        xx  xy  xz  yy  yz  zz",
            "   O  :  4.0255 -0.0000 -0.0000 3.1646 -0.0000 3.9143",
            "!=====!",
            "   <1|mu|1>  :  -2.234105  0.000008  -0.001973",
        ])
        rows = extract_metrics.extract_output_metrics(text)
        by_key = {(row["metric_name"], row["state"]): row for row in rows}
        self.assertEqual(by_key[("smd_solvation_energy", "")]["metric_family"], "energy")
        self.assertEqual(by_key[("pe_induced_energy", "")]["value"], "-0.0386889685")
        self.assertEqual(
            by_key[("quadratic_response_function_imag", "<<z;x,x>>@(0.0656,0.0656)")]["value"],
            "0.89411270",
        )
        self.assertEqual(by_key[("scf_iterations", "")]["metric_family"], "convergence")
        self.assertEqual(by_key[("loprop_molecular_polarizability_xx", "")]["value"], "7.7645")
        self.assertEqual(by_key[("loprop_charge", "atom2")]["value"], "0.3396")
        self.assertEqual(by_key[("loprop_atomic_polarizability_zz", "atom1")]["value"], "3.9143")
        self.assertEqual(by_key[("excited_state_dipole_x", "S1")]["metric_family"], "property")
