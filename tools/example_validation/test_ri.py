import tempfile
import unittest
from pathlib import Path

import coherence
import ri
import run


class RiRewriteTests(unittest.TestCase):
    def test_python_gets_an_explicit_setting_after_every_scf_driver(self):
        text = "import veloxchem as vlx\n\nscf = vlx.ScfRestrictedDriver()\nscf.xcfun = 'hf'\nif True:\n    u = vlx.ScfUnrestrictedDriver()\n"
        out = ri.apply_ri(text, "python", "no-ri")
        self.assertIn("scf = vlx.ScfRestrictedDriver()\nscf.ri = False\nscf.xcfun", out)
        self.assertIn("    u = vlx.ScfUnrestrictedDriver()\n    u.ri = False\n", out)
        self.assertIn("scf.ri = True\n", ri.apply_ri(text, "python", "ri-jk"))

    def test_inp_setting_goes_into_the_method_block_or_creates_one(self):
        text = "@jobs\ntask: scf\n@end\n\n@method settings\nxcfun: pbe\n@end\n"
        self.assertIn("xcfun: pbe\nri: no\n@end", ri.apply_ri(text, "inp", "no-ri"))
        self.assertIn("ri: yes\n@end", ri.apply_ri(text, "inp", "ri-jk"))
        created = ri.apply_ri("@jobs\ntask: scf\n@end\n", "inp", "no-ri")
        self.assertTrue(created.startswith("@method settings\nri: no\n@end\n"))

    def test_inputs_that_carry_their_own_ri_or_have_no_scf_driver_are_refused(self):
        for text, form in (("d = vlx.ScfRestrictedDriver()\nd.ri_coulomb = True\n", "python"),
                           ("@method settings\nri_coulomb: yes\n@end\n", "inp"),
                           ("@method settings\nRI Coulomb: yes\n@end\n", "inp")):
            with self.assertRaisesRegex(ValueError, "already sets RI"):
                ri.apply_ri(text, form, "no-ri")
        with self.assertRaisesRegex(ValueError, "No SCF driver"):
            ri.apply_ri("drv = vlx.EspChargesDriver()\n", "python", "no-ri")
        with self.assertRaises(ValueError):
            ri.apply_ri("x", "python", "maybe")

    def test_curated_examples_carry_no_ri_and_every_applicable_pair_can_be_rewritten(self):
        for case in run.load_manifest():
            python = (run.INPUT_DIR / case.python_file).read_text() if case.python_file else None
            self.assertFalse(ri.PYTHON_RI.search(python or ""), case.case_id)
            if case.inp_file:
                self.assertFalse(ri.INP_RI.search((run.INPUT_DIR / case.inp_file).read_text()), case.case_id)
            if not ri.applicable(python):
                continue
            for form, filename, _ in run.selected_inputs(case, "all"):
                text = (run.INPUT_DIR / filename).read_text()
                for variant in ri.VARIANTS:
                    ri.apply_ri(text, form, variant)

    def test_rewritten_pairs_stay_coherent(self):
        cases = [case for case in run.load_manifest() if case.case_id in {"biphenyl-scf", "esca-xps", "acro-ir"}]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for case in cases:
                for form, filename, _ in run.selected_inputs(case, "all"):
                    (root / filename).write_text(ri.apply_ri((run.INPUT_DIR / filename).read_text(), form, "no-ri"))
            coherence.validate_cases(cases, root)


class RiRunnerTests(unittest.TestCase):
    def test_variants_become_separate_builds_and_unapplicable_cases_are_dropped(self):
        builds = run.expand_ri([run.Build("conda", "b1", ("py",), ("vlx",))], ["no-ri", "ri-jk"])
        self.assertEqual([(build.name, build.ri_variant) for build in builds], [("conda-no-ri", "no-ri"), ("conda-ri-jk", "ri-jk")])
        cases = [case for case in run.load_manifest() if case.case_id in {"h2o-esp", "biphenyl-scf"}]
        kept, skipped = run.ri_cases(cases)
        self.assertEqual(([case.case_id for case in kept], skipped), (["biphenyl-scf"], ["h2o-esp"]))

    def test_run_executes_the_rewritten_copy_and_records_it_without_touching_the_snapshot(self):
        case = next(case for case in run.load_manifest() if case.case_id == "biphenyl-scf")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            snapshot = root / "inputs"
            snapshot.mkdir()
            original = (run.INPUT_DIR / case.inp_file).read_text()
            (snapshot / case.inp_file).write_text(original)
            fake = root / "vlx"
            fake.write_text("#!/bin/sh\ncp \"$1\" ran-input.txt\nprintf x > out.h5\n")
            fake.chmod(0o755)
            build = run.Build("conda-no-ri", "b1", ("python3",), (str(fake),), "no-ri")
            row = run.run_one(1, 1, root / "batch", case, build, "inp", case.inp_file, case.case_id, 1,
                              run.sha256_file(snapshot / case.inp_file), "", snapshot)
            work = root / "batch" / case.case_id / "conda-no-ri" / "inp" / "attempt-01" / "work"
            self.assertIn("ri: no", (work / "ran-input.txt").read_text())
            self.assertEqual((snapshot / case.inp_file).read_text(), original)
            self.assertEqual(row["ri_variant"], "no-ri")
            self.assertEqual(row["run_input_sha256"], run.sha256_file(work / case.inp_file))
            self.assertNotEqual(row["run_input_sha256"], row["input_sha256"])

    def test_build_probe_reads_source_text_and_old_builds_are_refused(self):
        with tempfile.TemporaryDirectory() as directory:
            fake = Path(directory) / "py"
            fake.write_text("#!/bin/sh\necho RI-OLD\n")
            fake.chmod(0o755)
            self.assertFalse(run.build_has_unified_ri(run.Build("conda", "b", (str(fake),), ("vlx",))))
            fake.write_text("#!/bin/sh\necho RI-UNIFIED\n")
            self.assertTrue(run.build_has_unified_ri(run.Build("conda", "b", (str(fake),), ("vlx",))))


if __name__ == "__main__":
    unittest.main()
