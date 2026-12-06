"""DRAFT: Ethanol molecular dynamics in TIP3P water.

Based on docs/md.ipynb; not yet executed or numerically validated.
Run with VeloxChem master in one process after reviewing the settings.
Outputs: output_files/classical/md-ethanol/ (relative to this manual checkout).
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

    # SMILES specifies the same ethanol molecule without a PubChem name lookup.
    molecule = vlx.Molecule.read_smiles("CCO")
    ff_gen = vlx.MMForceFieldGenerator()
    ff_gen.create_topology(molecule)

    dynamics = vlx.OpenMMDynamics()
    dynamics.create_system_from_molecule(
        molecule, ff_gen, filename="ethanol", solvent="tip3p", residue_name="ETH"
    )
    dynamics.run_md(
        ensemble="NVT",
        temperature=300,  # K
        timestep=2.0,  # fs: 10000 steps = 20 ps
        nsteps=10000,
        snapshots=200,
        traj_file="ethanol_md.pdb",
        state_file="ethanol_state.xml",
        output_file="ethanol_md",
    )


if __name__ == "__main__":
    main()
