"""DRAFT: Short solvation FEP demonstration in the mixed solvent.

Based on docs/solvation.ipynb; not yet executed or numerically validated.
Run with VeloxChem master in one process after reviewing the settings.
Outputs: output_files/classical/solvation-fep/ (relative to this manual checkout).
Capture the console log as described in docs/input_files.md.
Requires OpenMM and pymbar. Short sampling is for demonstration only.
The charged solute and mixed solvent are retained from the notebook.

"""

import os
from pathlib import Path
import json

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

    water = vlx.Molecule.read_smiles("O")
    propylene_glycol = vlx.Molecule.read_smiles("CC(CO)O")
    solvator.custom_solvate(
        solute,
        solvents=[water, propylene_glycol],
        proportion=(50, 50),  # Requested ratio of molecule counts, not mass fractions.
        box_size=(25, 25, 25),  # Angstrom
    )

    # The notebook's FEP cell uses the preceding water/propylene-glycol mixture.
    # Retain its short demonstration settings; review sampling and the charged
    # solute treatment before interpreting the result as a solvation free energy.
    solvator.perform_equilibration()
    fep = vlx.SolvationFepDriver()
    fep.num_em_steps = 500
    fep.num_equil_steps = 500
    fep.num_steps = 500
    fep.save_energies_txt = True
    fep.output_folder = Path("fep_windows")
    result = fep.compute_solvation_free_energy(ff_gen, solvator)

    # Preserve the stage uncertainties as well as the final value, all in kJ/mol.
    with open("solvation_free_energy.json", "w") as handle:
        json.dump({"units": "kJ/mol", "results": result}, handle, indent=2)
        handle.write("\n")
    print(f"Solvation free energy: {result['free_energy']:.3f} kJ/mol")


if __name__ == "__main__":
    main()
