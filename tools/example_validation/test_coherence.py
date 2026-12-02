import shutil
import tempfile
import unittest
from pathlib import Path

import coherence
import run


class CoherenceTests(unittest.TestCase):
    def test_all_documented_pairs_are_coherent(self):
        for case in run.load_manifest():
            if not case.inp_file:
                continue
            errors = coherence.audit_pair(run.INPUT_DIR / case.python_file, run.INPUT_DIR / case.inp_file)
            self.assertEqual(errors, [], case.case_id)

    def test_excited_state_dipole_is_python_only_and_uses_state_one(self):
        case = next(case for case in run.load_manifest() if case.case_id == "pna-ES-dipole")
        self.assertEqual(case.relation, "python-only")
        self.assertEqual(case.inp_file, "")
        profile = coherence.python_profile(run.INPUT_DIR / case.python_file)
        self.assertEqual(profile["state"], 1)

    def test_method_geometry_and_frequency_changes_fail_preflight(self):
        cases = run.load_manifest()
        case = next(case for case in cases if case.case_id == "tq-cpp")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for filename in [case.python_file, case.inp_file]:
                shutil.copy2(run.INPUT_DIR / filename, root / filename)
            coherence.validate_cases([case], root)
            inp = root / case.inp_file
            text = inp.read_text()
            inp.write_text(text.replace("cam-b3lyp", "hf"))
            with self.assertRaisesRegex(ValueError, "xcfun"):
                coherence.validate_cases([case], root)
            inp.write_text(text.replace("0.2475", "0.25"))
            with self.assertRaisesRegex(ValueError, "frequencies"):
                coherence.validate_cases([case], root)
            inp.write_text(text.replace("multiplicity: 1", "multiplicity: 2"))
            with self.assertRaisesRegex(ValueError, "multiplicity"):
                coherence.validate_cases([case], root)

    def test_xps_and_rixs_corrections_pass_on_temporary_inputs(self):
        cases = [case for case in run.load_manifest() if case.case_id in {"esca-xps", "esca-rixs"}]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for case in cases:
                for filename in [case.python_file, case.inp_file]:
                    shutil.copy2(run.INPUT_DIR / filename, root / filename)
            self.assertIn("ri_coulomb: yes", (root / "esca-xps.inp").read_text())
            self.assertIn("photon_energy: 10.142812920480777", (root / "esca-rixs.inp").read_text())
            coherence.validate_cases(cases, root)
