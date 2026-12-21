"""DRAFT: Systematic conformer search for penicillin G.

Based on docs/conf_search.ipynb; not yet executed or numerically validated.
Run with VeloxChem master in one process after reviewing the settings.
Outputs: output_files/classical/conformers-systematic/ (relative to this manual checkout).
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

    molecule = vlx.Molecule.read_smiles(
        "CC1([C@@H](N2[C@H](S1)[C@@H](C2=O)NC(=O)CC3=CC=CC=C3)C(=O)O)C"
    )
    generator = vlx.ConformerGenerator()
    result = generator.generate(molecule)
    save_conformers(result, "systematic")


if __name__ == "__main__":
    main()
