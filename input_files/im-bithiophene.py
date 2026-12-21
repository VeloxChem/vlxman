"""DRAFT: Bithiophene MSI construction and IM/MM water dynamics.

Based on docs/im.ipynb; not yet executed or numerically validated.
Run with VeloxChem master in one process after reviewing the settings.
Outputs: output_files/classical/im-bithiophene/ (relative to this manual checkout).
Capture the console log as described in docs/input_files.md.
Uses the local master API, including constrain_rotatable_bonds.
A repeat run resumes im_database_0.h5 in this script's output directory.
Database construction requires QM gradients/Hessians and may be expensive.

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

    # Molecule definition
    molecule_xyz = '''16

    C              1.354430000000         0.723890000000         0.062850000000
    C              0.075030000000         1.193180000000        -0.131980000000
    S             -1.063880000000        -0.076840000000        -0.238910000000
    C              0.145050000000        -1.275960000000        -0.023130000000
    C              1.392450000000        -0.699780000000         0.133940000000
    C             -0.161190000000        -2.684380000000         0.016020000000
    C              0.347150000000        -3.612800000000         0.907410000000
    C             -0.139800000000        -4.931010000000         0.664450000000
    C             -0.992970000000        -4.972470000000        -0.413030000000
    S             -1.212210000000        -3.430270000000        -1.117120000000
    H              2.219640000000         1.368740000000         0.151510000000
    H             -0.248470000000         2.221020000000        -0.218570000000
    H              2.299910000000        -1.273800000000         0.280250000000
    H              1.028740000000        -3.357480000000         1.709320000000
    H              0.125220000000        -5.802850000000         1.250990000000
    H             -1.502580000000        -5.833680000000        -0.824080000000
    '''
    molecule = vlx.Molecule.from_xyz_string(molecule_xyz)

    # QM driver
    basis_set_label = "def2-svp"
    qm_driver = vlx.ScfRestrictedDriver()
    qm_driver.ri_jk = True
    qm_driver.xcfun = "pbe"

    # IM and MD settings
    imffgen_drv = vlx.IMForceFieldGenerator(qm_driver, roots_to_follow=[0])
    imffgen_drv.gs_basis_set_label = basis_set_label

    # Interpolation settings, shared with the later IM/MM simulation.
    imffgen_drv.weightfunction_type = "cartesian"
    imffgen_drv.exponent_p = 6
    imffgen_drv.exponent_q = 2
    imffgen_drv.use_mass_weight = True
    imffgen_drv.use_inverse_bond_length = True
    imffgen_drv.use_tc_weights = True
    imffgen_drv.use_minimized_structures = [True, [], []]
    imffgen_drv.constrain_rotatable_bonds = True

    # Allow sampling database
    imffgen_drv.sampling_settings = {
                'enabled': True,
                'e_thrsh_kcal_per_atom': 0.1,
                'g_rmsd_thrsh_kcal_ang_per_atom':2.0,
                'force_orient_cos': 0.0001
            }

    # Gas-phase database construction.
    imffgen_drv.ensemble = "NVT"
    imffgen_drv.temperature = 300.0  # K
    imffgen_drv.timestep = 0.5  # fs
    imffgen_drv.nsteps = 10000
    imffgen_drv.snapshots = 1000
    imffgen_drv.duration = 2000
    imffgen_drv.converged_cycle = 3
    imffgen_drv.desired_point_density = 10
    imffgen_drv.energy_threshold = 0.1  # kcal/mol per atom
    imffgen_drv.gradient_rmsd_thrsh = 3.5
    imffgen_drv.nstruc_to_confirm_database_quality = 10

    # Load a database if present, or start a new one
    database_file = Path("im_database_0.h5")
    imffgen_drv.add_conformal_structures = not database_file.is_file()

    if database_file.is_file():
        imffgen_drv.set_up_the_system(
            molecule, imforcefieldfiles={0: str(database_file)}
        )
    else:
        # A new ground-state database is written to the default filename.
        imffgen_drv.set_up_the_system(molecule)

    database_file = Path(imffgen_drv.imforcefieldfiles[0])

    # Construct and validate the database
    im_results = imffgen_drv.compute(molecule)
    print(f"Database: {database_file}")
    print(f"Ground-state datapoints: {im_results['n_datapoints'][0]}")

    # Solvate the molecule for IM/MM dynamics
    ff_gen = vlx.MMForceFieldGenerator()
    ff_gen.partial_charges = molecule.get_partial_charges(molecule.get_charge())
    ff_gen.create_topology(molecule)

    openmmdyn = vlx.OpenMMIMDynamics()
    openmmdyn.padding = 1.0  # nm
    openmmdyn.cutoff = 1.0  # nm
    openmmdyn.create_system_from_molecule(
        molecule,
        imffgen_drv.states_interpolation_settings,
        ff_gen,
        solvent="spce",
        qm_atoms="all",
    )

    # Run a short simulation in water
    openmmdyn.run_immm(
        roots_to_follow=[0],
        ensemble="NVT",
        temperature=300.0,  # K
        friction=1.0,  # ps^-1
        timestep=0.5,  # fs
        nsteps=1000,
        snapshots=100,
        traj_file="bithiophene_water.pdb",
        state_file="bithiophene_water.xml",
        output_file="bithiophene_water",
    )


if __name__ == "__main__":
    main()
