"""DRAFT: Build UiO-66 and remove four linkers.

Based on docs/comp_sys_builder.ipynb; not yet executed or numerically validated.
Run with VeloxChem master in one process after reviewing the settings.
Outputs: output_files/classical/mof-uio66/ (relative to this manual checkout).
Capture the console log as described in docs/input_files.md.
Requires the MOFBuilder database distributed with VeloxChem.
Exports structures; GRO coordinates alone are not an MD force-field topology.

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

    builder = vlx.MofBuilder()
    builder.mof_family = "UiO-66"
    builder.node_metal = "Zr"
    # Current master spelling (the notebook still uses linker_xyz_file).
    builder.linker_xyzfile = str(INPUT_DIR / "linker.xyz")
    builder.supercell = (1, 1, 1)
    framework = builder.build()
    framework.write(format=["pdb", "cif", "gro"], filename="uio66_pristine")

    # Keep the notebook's linker indices. In master remove() returns a new
    # framework, so export that returned object to retain the defects.
    framework.update_node_termination = True
    defect_framework = framework.remove(remove_indices=[18, 24, 30, 36])
    defect_framework.write(format=["pdb", "cif", "gro"], filename="uio66_defect")


if __name__ == "__main__":
    main()
