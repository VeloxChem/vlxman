import contextlib
import csv
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import run


class ManifestTests(unittest.TestCase):
    def test_manifest_matches_documented_examples_and_pairing(self):
        cases = run.load_manifest()

        self.assertEqual(len(cases), 40)
        self.assertEqual(sum(bool(case.python_file and case.inp_file) for case in cases), 35)
        self.assertEqual(sum(bool(case.python_file and not case.inp_file) for case in cases), 5)
        self.assertEqual(sum(bool(case.inp_file and not case.python_file) for case in cases), 0)
        self.assertEqual(
            [
                (case.case_id, case.description, case.python_file, case.inp_file)
                for case in cases
            ],
            run.documented_examples(),
        )

    def test_plan_keeps_python_only_cases_unpaired(self):
        cases = run.load_manifest()
        selected = [case for case in cases if case.case_id == "eth-res"]

        entries = run.plan(selected, ["conda", "master"], "all", 1)

        self.assertEqual(len(entries), 2)
        self.assertTrue(all(entry[2] == "python" for entry in entries))


class OutputCleanupTests(unittest.TestCase):
    def test_stale_extension_lock_recovery_only_removes_dead_process_lock(self):
        with tempfile.TemporaryDirectory() as directory:
            lock_path = Path(directory) / ".extension.lock"
            lock_path.write_text("pid=123\n")
            with patch.object(run.os, "kill", side_effect=OSError(run.errno.ESRCH, "no such process")):
                self.assertTrue(run.remove_stale_extension_lock(lock_path))
            self.assertFalse(lock_path.exists())

            lock_path.write_text(f"pid={run.os.getpid()}\n")
            with patch.object(run.os, "kill", return_value=None):
                self.assertFalse(run.remove_stale_extension_lock(lock_path))
            self.assertTrue(lock_path.exists())

    def test_extension_explicitly_registers_additional_conda_build(self):
        case = next(case for case in run.load_manifest() if case.case_id == "biphenyl-scf")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            input_dir = root / "input_files"
            input_dir.mkdir()
            for filename in (case.python_file, case.inp_file):
                shutil.copy2(run.INPUT_DIR / filename, input_dir / filename)
            batch = root / "results" / "existing"
            batch.mkdir(parents=True)
            old = {field: "" for field in run.CSV_FIELDS}
            old.update(case_id=case.case_id, build="master", build_id="master-id",
                       input_form="inp", input_file=case.inp_file, attempt="1",
                       status="completed", input_sha256="original")
            run.write_rows(batch / "runs.csv", [old])
            metadata = {"builds": {"master": {
                "build_id": "master-id", "python_command_prefix": ["mpirun", "-np", "32", "python"],
                "vlx_command_prefix": ["mpirun", "-np", "32", "vlx"],
            }}}
            (batch / "run_metadata.json").write_text(json.dumps(metadata))
            def fake_run(**kwargs):
                result = {field: "" for field in run.CSV_FIELDS}
                result.update(case_id=kwargs["case"].case_id, build=kwargs["build"].name,
                              build_id=kwargs["build"].build_id, input_form=kwargs["input_form"],
                              input_file=kwargs["input_file"], attempt=kwargs["attempt"],
                              status="completed", input_sha256=kwargs["input_hash"])
                return result
            argv = [
                "run.py", "--execute", "--confirm-batch-finished", "--extend-results", str(batch),
                "--register-build", "--results-dir", str(root / "results"),
                "--case", case.case_id, "--rerun", f"{case.case_id}:inp", "--build", "conda",
                "--conda-build-id", "vlxenv-1.0rc4-py313ha173e75_280",
                "--conda-python", "mpirun -np 32 /env/vlxenv/bin/python",
                "--conda-vlx", "mpirun -np 32 /env/vlxenv/bin/vlx",
            ]
            with patch.object(run, "INPUT_DIR", input_dir), patch.object(run, "load_manifest", return_value=[case]), \
                    patch.object(run, "run_one", side_effect=fake_run), \
                    patch.object(sys, "argv", argv), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(run.main(), 0)
            updated = json.loads((batch / "run_metadata.json").read_text())
            self.assertEqual(updated["builds"]["master"], metadata["builds"]["master"])
            self.assertEqual(updated["builds"]["conda"]["build_id"],
                             "vlxenv-1.0rc4-py313ha173e75_280")
            with (batch / "runs.csv").open(newline="") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual([(row["build"], row["attempt"]) for row in rows],
                             [("master", "1"), ("conda", "1")])

    def test_extend_results_appends_attempt_with_frozen_inputs_and_dependency_provenance(self):
        case = next(case for case in run.load_manifest() if case.case_id == "biphenyl-scf")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            input_dir = root / "input_files"
            input_dir.mkdir()
            for filename in (case.python_file, case.inp_file):
                shutil.copy2(run.INPUT_DIR / filename, input_dir / filename)
            batch = root / "results" / "existing"
            batch.mkdir(parents=True)
            old = {field: "" for field in run.CSV_FIELDS}
            old.update(case_id=case.case_id, build="master", build_id="test-build",
                       input_form="inp", input_file=case.inp_file, attempt="1",
                       status="completed_missing_artifact", input_sha256="original-hash")
            run.write_rows(batch / "runs.csv", [old])
            (batch / case.case_id / "master" / "inp" / "attempt-02").mkdir(parents=True)
            (batch / "run_metadata.json").write_text(json.dumps({"builds": {"master": {
                "build_id": "test-build",
                "python_command_prefix": [sys.executable],
                "vlx_command_prefix": ["vlx"],
            }}}))
            calls = []

            def fake_run(**kwargs):
                calls.append(kwargs)
                result = {field: "" for field in run.CSV_FIELDS}
                result.update(case_id=kwargs["case"].case_id, build=kwargs["build"].name,
                              build_id=kwargs["build"].build_id, input_form=kwargs["input_form"],
                              input_file=kwargs["input_file"], attempt=kwargs["attempt"],
                              status="completed", input_sha256=kwargs["input_hash"])
                return result

            argv = [
                "run.py", "--execute", "--extend-results", str(batch),
                "--confirm-batch-finished",
                "--results-dir", str(root / "results"), "--case", case.case_id,
                "--rerun", f"{case.case_id}:inp", "--build", "master",
                "--master-build-id", "test-build", "--master-python", sys.executable,
                "--master-vlx", "vlx",
            ]
            with patch.object(run, "INPUT_DIR", input_dir), patch.object(run, "load_manifest", return_value=[case]), \
                    patch.object(run, "run_one", side_effect=fake_run), \
                    patch.object(sys, "argv", argv), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(run.main(), 0)

            with (batch / "runs.csv").open(newline="") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[0]["input_sha256"], "original-hash")
            self.assertEqual(rows[0]["attempt"], "1")
            self.assertEqual(rows[1]["attempt"], "3")
            self.assertTrue(rows[1]["execution_id"])
            snapshot = batch / rows[1]["input_snapshot_directory"]
            self.assertEqual((snapshot / case.inp_file).read_bytes(),
                             (input_dir / case.inp_file).read_bytes())
            self.assertEqual(len(calls), 1)
            self.assertFalse((batch / ".extension.lock").exists())

    def test_execute_uses_an_immutable_input_snapshot_for_both_forms(self):
        case = next(case for case in run.load_manifest() if case.case_id == "biphenyl-scf")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            inputs = root / "source"
            inputs.mkdir()
            for filename in [case.python_file, case.inp_file]:
                (inputs / filename).write_bytes((run.INPUT_DIR / filename).read_bytes())
            original = (inputs / case.python_file).read_bytes()
            calls = []

            def fake_run(**kwargs):
                snapshot = kwargs["input_dir"]
                calls.append(snapshot)
                self.assertEqual((snapshot / case.python_file).read_bytes(), original)
                (inputs / case.python_file).write_text("# changed during batch\n")
                row = {field: "" for field in run.CSV_FIELDS}
                row["status"] = "completed"
                return row

            argv = [
                "run.py", "--execute", "--build", "master",
                "--master-build-id", "test", "--master-python", sys.executable,
                "--master-vlx", "unused", "--results-dir", str(root / "results"),
            ]
            with patch.object(run, "INPUT_DIR", inputs), patch.object(run, "load_manifest", return_value=[case]), \
                    patch.object(run, "run_one", side_effect=fake_run), patch.object(run, "git_value", return_value=""), \
                    patch.object(sys, "argv", argv), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(run.main(), 0)
            self.assertEqual(len(calls), 2)
            self.assertEqual(calls[0], calls[1])

    def test_archives_result_h5_and_out_then_removes_work_h5_files(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            work_dir = root / "work"
            artifact_dir = root / "artifacts"
            work_dir.mkdir()
            artifact_dir.mkdir()
            (work_dir / "case.h5").write_bytes(b"result")
            (work_dir / "case_scf.h5").write_bytes(b"checkpoint")
            (work_dir / "case.out").write_text("calculation output\n")

            h5_files, out_files, removed = run.archive_outputs(
                work_dir,
                artifact_dir,
                "case",
            )

            self.assertEqual(h5_files, ["case.h5"])
            self.assertEqual(out_files, ["case.out"])
            self.assertCountEqual(removed, ["case.h5", "case_scf.h5"])
            self.assertTrue((artifact_dir / "case.h5").is_file())
            self.assertTrue((artifact_dir / "case.out").is_file())
            self.assertEqual(list(work_dir.glob("*.h5")), [])

    def test_run_progress_hides_calculation_output_but_saves_it_to_log(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            input_dir = root / "input"
            input_dir.mkdir()
            (input_dir / "case.py").write_text("# fake calculation\n")
            case = run.Case(
                case_id="case",
                description="test",
                python_file="case.py",
                inp_file="",
                relation="python-only",
                notes="",
                support_files=(),
                python_output_stem="case",
            )
            build = run.Build(
                name="master",
                build_id="test-build",
                python_prefix=(
                    sys.executable,
                    "-c",
                    "from pathlib import Path; print('CALCULATION NOISE'); "
                    "Path('case.h5').write_text('result'); Path('case.out').write_text('output')",
                ),
                vlx_prefix=("unused",),
            )
            terminal = io.StringIO()
            with patch.object(run, "INPUT_DIR", input_dir):
                with contextlib.redirect_stdout(terminal):
                    result = run.run_one(
                        system_index=1,
                        system_total=1,
                        run_root=root / "results",
                        case=case,
                        build=build,
                        input_form="python",
                        input_file="case.py",
                        output_stem="case",
                        attempt=1,
                        input_hash="hash",
                        support_hashes="",
                    )

            visible_output = terminal.getvalue()
            saved_log = (
                root
                / "results"
                / result["terminal_log"]
            ).read_text()
            self.assertIn("case | master | Python: RUNNING", visible_output)
            self.assertIn("case | master | Python: COMPLETED", visible_output)
            self.assertNotIn("CALCULATION NOISE", visible_output)
            self.assertIn("CALCULATION NOISE", saved_log)

    def test_hdf5_without_out_file_is_completed(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            input_dir = root / "input"
            input_dir.mkdir()
            (input_dir / "case.inp").write_text("# fake\n")
            case = run.Case(case_id="case", description="test", python_file="", inp_file="case.inp",
                            relation="inp-only", notes="", support_files=(), python_output_stem="")
            build = run.Build(
                name="master", build_id="test-build", python_prefix=("unused",),
                vlx_prefix=(sys.executable, "-c",
                            "from pathlib import Path; print('stdout only'); Path('case.h5').write_text('r')"),
            )
            with patch.object(run, "INPUT_DIR", input_dir), contextlib.redirect_stdout(io.StringIO()):
                result = run.run_one(system_index=1, system_total=1, run_root=root / "results", case=case,
                                     build=build, input_form="inp", input_file="case.inp", output_stem="case",
                                     attempt=1, input_hash="hash", support_hashes="")
            self.assertEqual(result["status"], "completed")
            self.assertEqual(result["missing_artifacts"], "")
            self.assertEqual(result["out_files"], "")


if __name__ == "__main__":
    unittest.main()
