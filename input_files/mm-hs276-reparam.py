"""DRAFT: Three successive HS-276 torsion fits.

Based on docs/mm.ipynb; not yet executed or numerically validated.
Run with VeloxChem master in one process after reviewing the settings.
Outputs: output_files/classical/mm-hs276-reparam/ (relative to this manual checkout).
Capture the console log as described in docs/input_files.md.
Uses the bundled QM scan; it does not calculate a new torsion scan.

"""

import os
from pathlib import Path
import csv

INPUT_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = INPUT_DIR.parent / "output_files" / "classical" / Path(__file__).stem




def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    os.chdir(OUTPUT_DIR)
    os.environ.setdefault("OMP_NUM_THREADS", "4")
    import veloxchem as vlx

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    molecule = vlx.Molecule.read_xyz_file(
        str(INPUT_DIR / "hs276_optim_b3lyp_dev2-svp.xyz")
    )
    ff_gen = vlx.MMForceFieldGenerator()
    ff_gen.create_topology(molecule)
    scan_file = str(INPUT_DIR / "16-21-22-27.xyz")

    # The bond and dihedral use one-based atom indices, as in the notebook.
    # Each fit updates the same force field; the added terms accumulate.
    for fit in (1, 2, 3):
        if fit == 2:
            ff_gen.add_dihedral(
                (16, 21, 22, 27), barrier=0.0, phase=180.0, periodicity=1
            )
        elif fit == 3:
            ff_gen.add_dihedral(
                (16, 21, 22, 27), barrier=0.0, phase=0.0, periodicity=4
            )
        result = ff_gen.reparameterize_dihedrals(
            rotatable_bond=(21, 22),
            scan_file=scan_file,
            visualize=False,
            verbose=False,
            initial_validation=(fit == 1),
        )
        angles = result["dihedral_angles"]
        qm = result["qm_scan_kJpermol"]
        mm = result["mm_scan_kJpermol"]
        with open(f"torsion_fit_{fit}.csv", "w", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(["dihedral_deg", "qm_kJ_mol", "mm_kJ_mol"])
            writer.writerows(zip(angles, qm, mm))
        fig, ax = plt.subplots()
        ax.plot(angles, qm, "o-", label="QM")
        ax.plot(angles, mm, "s--", label="MM")
        ax.set(xlabel="Dihedral (degrees)", ylabel="Relative energy (kJ/mol)",
               title=f"HS-276 torsion fit {fit}")
        ax.legend()
        fig.tight_layout()
        fig.savefig(f"torsion_fit_{fit}.png", dpi=150)
        plt.close(fig)

    ff_gen.write_gromacs_files("HS-276_final", "MOL")
    ff_gen.write_openmm_files("HS-276_final", "MOL")


if __name__ == "__main__":
    main()
