"""DRAFT: Build an ibuprofen-anion box in SPC/E water.

Based on docs/solvation.ipynb; not yet executed or numerically validated.
Run with VeloxChem master in one process after reviewing the settings.
Outputs: output_files/classical/solvation-ibuprofen/ (relative to this manual checkout).
Capture the console log as described in docs/input_files.md.
This is a box-building example; the solute has charge -1.

"""

import os
from pathlib import Path

INPUT_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = INPUT_DIR.parent / "output_files" / "classical" / Path(__file__).stem




def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    os.chdir(OUTPUT_DIR)
    os.environ.setdefault("OMP_NUM_THREADS", "4")
    import veloxchem as vlx

    solute = vlx.Molecule.read_smiles("CC(C)CC1=CC=C(C=C1)C(C)C(=O)[O-]")
    ff_gen = vlx.MMForceFieldGenerator()
    # Keep the notebook's create_topology call (RESP charges by default).
    ff_gen.create_topology(solute)
    solvator = vlx.SolvationBuilder()

    # As in the notebook: do not equilibrate or add neutralizing ions here.
    solvator.solvate(
        solute, solvent="cspce", padding=1.0, equilibrate=False, neutralize=False
    )

    # Export coordinates and force fields; reuse the solvent parameters for GROMACS.
    solvator.write_openmm_files(solute_ff=ff_gen)
    solvator.write_gromacs_files(solute_ff=ff_gen, solvent_ffs=solvator.solvent_ffs)


if __name__ == "__main__":
    main()
