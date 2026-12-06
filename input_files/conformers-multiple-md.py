"""DRAFT: MD conformer search for glucose and two waters.

Based on docs/conf_search.ipynb; not yet executed or numerically validated.
Run with VeloxChem master in one process after reviewing the settings.
Outputs: output_files/classical/conformers-multiple-md/ (relative to this manual checkout).
Capture the console log as described in docs/input_files.md.

"""

import os
from pathlib import Path
import csv

INPUT_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = INPUT_DIR.parent / "output_files" / "classical" / Path(__file__).stem

def save_conformers(result, prefix):
    """Save the returned conformers and their MM energies without a viewer."""
    energies = [float(energy) for energy in result["energies"]]
    if not energies:
        raise RuntimeError("No conformers were returned.")
    geometries = result["geometries"]
    Path(f"{prefix}_conformers.xyz").write_text(
        "".join(geometry.rstrip() + "\n" for geometry in geometries)
    )
    with open(f"{prefix}_energies.csv", "w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["conformer", "energy_kJ_mol", "relative_energy_kJ_mol"])
        writer.writerows(
            (i, energy, energy - min(energies))
            for i, energy in enumerate(energies, start=1)
        )
    lowest = min(range(len(energies)), key=energies.__getitem__)
    result["molecules"][lowest].write_xyz_file(f"{prefix}_lowest.xyz")


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    os.chdir(OUTPUT_DIR)
    os.environ.setdefault("OMP_NUM_THREADS", "4")
    import veloxchem as vlx

    glucose = vlx.Molecule.read_smiles(
        "C([C@@H]1[C@H]([C@@H]([C@H](C(O1)O)O)O)O)O"
    )
    waters = [vlx.Molecule.read_smiles("O") for _ in range(2)]
    dynamics = vlx.OpenMMDynamics()
    result = dynamics.conformational_sampling_multiple(
        [glucose, *waters],
        temperature=800,  # K
        nsteps=100000,
        snapshots=40,
        lowest_conformations=3,
    )
    save_conformers(result, "glucose_water")


if __name__ == "__main__":
    main()
