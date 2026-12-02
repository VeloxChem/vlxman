import copy
import csv
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import h5py
import publish
import run


def write_csv(path, rows):
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


class PublicationTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.batch = self.root / ".example-validation-results" / "fixture"
        self.artifacts = self.batch / "artifacts"
        self.artifacts.mkdir(parents=True)
        (self.batch / "inputs").mkdir()
        (self.root / "input_files").mkdir()
        (self.root / "output_files").mkdir()
        for name in ("biphenyl-scf.py", "biphenyl-scf.inp"):
            shutil.copy2(run.INPUT_DIR / name, self.root / "input_files" / name)
            shutil.copy2(run.INPUT_DIR / name, self.batch / "inputs" / name)
        with h5py.File(self.artifacts / "result.h5", "w") as handle:
            handle["scf/scf_energy"] = -1.0
            handle["basis_set"] = [b"DEF2-SVP"]
            handle["dft_func_label"] = [b"B3LYP"]
            handle["molecular_charge"] = [0]
            handle["spin_multiplicity"] = [1]
            handle["number_of_atoms"] = [1]
            handle["atom_coordinates"] = [[0.0, 0.0, 0.0]]
            handle["nuclear_charges"] = [1]
        (self.artifacts / "result.out").write_text("saved output\n")
        self.identity = {"case_id": "biphenyl-scf", "build": "conda",
                         "build_id": "conda-release-1.0-rc-test", "input_form": "inp", "attempt": "1"}
        self.row = {**self.identity, "input_file": "biphenyl-scf.inp",
                    "input_sha256": run.sha256_file(self.batch / "inputs/biphenyl-scf.inp"),
                    "support_files_sha256": "", "status": "completed", "return_code": "0",
                    "finished_at": "2026-10-31T16:00:00Z", "artifact_directory": "artifacts",
                    "h5_files": "result.h5", "out_files": "result.out"}
        write_csv(self.batch / "runs.csv", [self.row])
        (self.batch / "run_metadata.json").write_text(json.dumps({
            "input_snapshot_directory": "inputs",
            "builds": {"conda": {"build_id": self.identity["build_id"]}}}))
        digest = run.sha256_file(self.artifacts / "result.h5")
        self.review = {**self.identity, "batch": "fixture", "h5_path": "artifacts/result.h5",
                       "h5_sha256": digest, "review_status": "passed", "reviewer": "Tester",
                       "reviewed_at": "2026-10-31T16:00:00Z", "opens_correctly": "true",
                       "geometry_correct": "true", "expected_data_accessible": "true", "notes": "Fixture"}
        write_csv(self.batch / "reviews.csv", [self.review])
        write_csv(self.batch / "metrics.csv", [{**self.identity, "source_kind": "hdf5",
                  "metric_name": "total_energy", "source_sha256": digest,
                  "value": "-1", "source_dataset": "scf/scf_energy"}])
        self.plan = {**self.identity, "version": 1, "batch": "fixture", "approved": True,
                     "approver": "Tester", "approved_at": "2026-10-31T16:00:00Z",
                     "notes": "Synthetic fixture only", "files": [
                         {"source": f"artifacts/result{suffix}", "destination": f"biphenyl-scf{suffix}",
                          "sha256": run.sha256_file(self.artifacts / f"result{suffix}"),
                          "previous_sha256": None} for suffix in (".h5", ".out")]}

    def test_dry_run_then_apply_one_canonical_pair(self):
        publish.publish(self.plan, self.root)
        self.assertEqual(list((self.root / "output_files").iterdir()), [])
        publish.publish(self.plan, self.root, apply=True)
        output = self.root / "output_files"
        self.assertEqual(len(publish.read_csv(output / "publication.csv")), 2)
        self.assertEqual((output / "biphenyl-scf.out").read_text(), "saved output\n")
        for file in self.plan["files"]:
            file["previous_sha256"] = file["sha256"]
        publish.publish(self.plan, self.root, apply=True)
        self.assertEqual(len(publish.read_csv(output / "publication.csv")), 2)
        self.assertTrue((self.artifacts / "result.h5").exists())

    def test_blocks_master_stale_hashes_and_unapproved_results(self):
        for field, value in (("build", "master"), ("approved", False)):
            plan = copy.deepcopy(self.plan)
            plan[field] = value
            with self.assertRaises(ValueError):
                publish.publish(plan, self.root, True)
        self.plan["files"][0]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "Source hash changed"):
            publish.publish(self.plan, self.root, True)
        self.assertEqual(list((self.root / "output_files").iterdir()), [])

    def test_blocks_destination_change_and_stale_review(self):
        (self.root / "output_files/biphenyl-scf.out").write_text("unexpected")
        with self.assertRaisesRegex(ValueError, "Destination changed"):
            publish.publish(self.plan, self.root, True)
        (self.root / "output_files/biphenyl-scf.out").unlink()
        self.review["h5_sha256"] = "0" * 64
        write_csv(self.batch / "reviews.csv", [self.review])
        with self.assertRaisesRegex(ValueError, "stale"):
            publish.publish(self.plan, self.root, True)

    def test_blocks_input_changes_legacy_batches_and_path_escape(self):
        (self.root / "input_files/biphenyl-scf.py").write_text(
            (self.root / "input_files/biphenyl-scf.py").read_text() + "\n")
        with self.assertRaisesRegex(ValueError, "Frozen input differs"):
            publish.publish(self.plan, self.root)
        (self.batch / "run_metadata.json").write_text(json.dumps({"builds": {
            "conda": {"build_id": self.identity["build_id"]}}}))
        with self.assertRaises(ValueError):
            publish.publish(self.plan, self.root)
        with self.assertRaises(ValueError):
            publish.inside(self.root, "../outside")

    def test_rolls_back_partial_apply_and_preserves_unrelated_files(self):
        output = self.root / "output_files"
        (output / "unrelated.out").write_text("keep")
        original_replace = publish.os.replace
        calls = 0

        def fail_second(source, destination):
            nonlocal calls
            calls += 1
            if calls == 2:
                raise OSError("synthetic replacement failure")
            return original_replace(source, destination)

        with patch.object(publish.os, "replace", side_effect=fail_second):
            with self.assertRaisesRegex(OSError, "synthetic"):
                publish.publish(self.plan, self.root, True)
        self.assertEqual([file.name for file in output.iterdir()], ["unrelated.out"])
        self.assertEqual((output / "unrelated.out").read_text(), "keep")

    def test_blocks_wrong_metric_value_and_metadata_build(self):
        metrics = publish.read_csv(self.batch / "metrics.csv")
        metrics[0]["value"] = "-2"
        write_csv(self.batch / "metrics.csv", metrics)
        with self.assertRaisesRegex(ValueError, "CSV saved SCF energy"):
            publish.publish(self.plan, self.root, True)
        metadata = json.loads((self.batch / "run_metadata.json").read_text())
        metadata["builds"]["conda"]["build_id"] = "different"
        (self.batch / "run_metadata.json").write_text(json.dumps(metadata))
        with self.assertRaisesRegex(ValueError, "Build identity"):
            publish.publish(self.plan, self.root, True)
