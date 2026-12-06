"""DRAFT: GAFF/RESP force field for HS-276.

Based on docs/mm.ipynb; not yet executed or numerically validated.
Run with VeloxChem master in one process after reviewing the settings.
Outputs: output_files/classical/mm-hs276/ (relative to this manual checkout).
Capture the console log as described in docs/input_files.md.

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

    molecule = vlx.Molecule.read_xyz_file(
        str(INPUT_DIR / "hs276_optim_b3lyp_dev2-svp.xyz")
    )
    ff_gen = vlx.MMForceFieldGenerator()
    ff_gen.create_topology(molecule)
    print("Rotatable bonds (one-based atom indices):", ff_gen.rotatable_bonds)

    ff_gen.write_gromacs_files("HS-276_initial", "MOL")
    ff_gen.write_openmm_files("HS-276_initial", "MOL")


if __name__ == "__main__":
    main()
