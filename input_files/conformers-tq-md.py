"""DRAFT: MD conformer search for the TQ polymer.

Based on docs/conf_search.ipynb; not yet executed or numerically validated.
Run with VeloxChem master in one process after reviewing the settings.
Outputs: output_files/classical/conformers-tq-md/ (relative to this manual checkout).
Capture the console log as described in docs/input_files.md.
Uses the notebook's supplied charges and gas-phase sampling settings.

"""

import os
from pathlib import Path
import csv

INPUT_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = INPUT_DIR.parent / "output_files" / "classical" / Path(__file__).stem

# Charges copied from docs/conf_search.ipynb, in the bundled XYZ atom order.
PARTIAL_CHARGES = [
    -0.232669, -0.048234, -0.007686, 0.100183, 0.386987, -0.249451, 0.194951, 0.114678,
    0.062361, 0.005422, -0.10766, -0.198262, 0.0162, -0.090324, -0.235291, 0.062137,
    0.419456, -0.531796, 0.139008, 0.164115, -0.086069, -0.044513, 0.199556, -0.170296,
    -0.180157, -0.113322, 0.158106, -0.081966, -0.128774, -0.239557, -0.136771, 0.301582,
    -0.20302, 0.138342, 0.136587, -0.316948, -0.031826, 0.137154, 0.118999, 0.161926,
    0.130632, 0.173826, -0.332761, -0.00577, 0.079527, 0.079527, 0.065962, 0.065962,
    -0.242085, -0.087463, 0.012935, 0.061502, 0.266088, -0.001114, 0.103725, 0.180948,
    0.015843, -0.123259, -0.242504, 0.056159, -0.118009, -0.247948, 0.196117, 0.20539,
    -0.298929, 0.084877, 0.079527, 0.158266, -0.146844, -0.040754, 0.25102, -0.20321,
    -0.160584, -0.153068, 0.159255, -0.052933, -0.119071, -0.248423, -0.079409, 0.16147,
    -0.134947, 0.149941, 0.17098, -0.324275, -0.04223, 0.077237, 0.144781, 0.111871,
    0.146494, 0.118468, -0.259568, -0.020448, 0.079707, 0.079707, 0.065165, 0.065165,
    0.065962, 0.065165, 0.079707, 0.091273, -0.25772, -0.061333, 0.00629, 0.053719,
    0.241539, 0.008275, 0.177544, 0.136687, 0.102227, 0.036805, -0.167956, -0.170007,
    0.026697, -0.121728, -0.219001, 0.17947, 0.218907, -0.269483, 0.130723, 0.169499,
    -0.141246, -0.045503, 0.231592, -0.203064, -0.149092, -0.160352, 0.156878, -0.087277,
    -0.1173, -0.253518, -0.105665, 0.201677, -0.129198, 0.15438, 0.144414, -0.31156,
    -0.050335, 0.169505, 0.117806, 0.078577, 0.104835, 0.177924, -0.277724, -0.030888,
    0.083872, 0.083872, 0.071197, 0.071197, -0.205491, -0.105325, 0.004215, 0.071387,
    0.205212, 0.002548, 0.10056, 0.158667, 0.021198, -0.109115, -0.258546, 0.071271,
    -0.137911, -0.231297, 0.150851, 0.232605, -0.255901, 0.06941, 0.083872, 0.165216,
    -0.118096, -0.03506, 0.232363, -0.199482, -0.160185, -0.163606, 0.159908, -0.075661,
    -0.11906, -0.255872, -0.099171, 0.211171, -0.146255, 0.167897, 0.176623, -0.312825,
    -0.059878, 0.072443, 0.144852, 0.119482, 0.152389, 0.115928, -0.288919, -0.023122,
    0.084877, 0.084877, 0.069835, 0.069835, 0.071197, 0.069835, -0.277164, -0.038921,
    0.002052, 0.076138, 0.220403, 0.008773, 0.186555, 0.122042, 0.064124, 0.006807,
    -0.102455, -0.211713, 0.025525, -0.100865, -0.225711, 0.134458, 0.220855, -0.239842,
    0.146481, 0.157469, -0.084636, -0.038788, 0.191114, -0.167495, -0.173886, -0.139361,
    0.158124, -0.115619, -0.110832, -0.246506, -0.111697, 0.200255, -0.102728, 0.147022,
    0.137019, -0.311401, -0.028076, 0.157916, 0.121854, 0.070941, 0.097209, 0.174835,
    -0.277731, -0.058498, 0.07847, 0.07847, 0.07965, 0.07965, -0.239752, -0.093417,
    0.013395, 0.065722, 0.252234, 0.002507, 0.097142, 0.176412, 0.012295, -0.109919,
    -0.253222, 0.062514, -0.121338, -0.239217, 0.17999, 0.225267, -0.293594, 0.084407,
    0.07847, 0.163374, -0.156555, -0.027891, 0.267086, -0.220163, -0.153943, -0.138332,
    0.156524, -0.068274, -0.107757, -0.24865, -0.083734, 0.150618, -0.128876, 0.155916,
    0.171802, -0.332583, -0.03332, 0.071492, 0.147678, 0.114573, 0.140265, 0.115307,
    -0.249021, -0.028279, 0.077074, 0.077074, 0.068191, 0.068191, 0.07965, 0.068191,
    0.077074, 0.085617, -0.262181, -0.058425, 0.004567, 0.054389, 0.245865, 0.006966,
    0.178357, 0.134007, 0.098, 0.031254, -0.152193, -0.172248, 0.024457, -0.114391,
    -0.218354, 0.183237, 0.211562, -0.27399, 0.125284, 0.158656, -0.144065, -0.03354,
    0.216218, -0.188581, -0.155284, -0.157807, 0.156199, -0.078857, -0.117411, -0.25461,
    -0.097991, 0.198924, -0.133192, 0.153092, 0.142005, -0.30665, -0.071477, 0.168597,
    0.113979, 0.07506, 0.107961, 0.177382, -0.28183, -0.022927, 0.09265, 0.09265,
    0.06941, 0.06941, -0.234824, -0.088279, -0.01061, 0.098104, 0.235745, -0.003237,
    0.091918, 0.181039, -0.033203, -0.007199, -0.314039, -0.121585, -0.064129, -0.269034,
    0.181444, 0.222313, -0.282548, 0.20003, 0.09265, 0.175556, -0.1248, -0.033037,
    0.242958, -0.205747, -0.157096, -0.151879, 0.158719, -0.061573, -0.112321, -0.250936,
    -0.103306, 0.19476, -0.137261, 0.151524, 0.175522, -0.320888, -0.048925, 0.069816,
    0.146477, 0.12145, 0.141797, 0.115735, -0.282016, -0.026049, 0.084407, 0.084407,
    0.070941, 0.070941,
]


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

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    molecule = vlx.Molecule.read_xyz_file(str(INPUT_DIR / "tq-polymer.xyz"))
    if len(PARTIAL_CHARGES) != molecule.number_of_atoms():
        raise ValueError("The supplied TQ charges must match the XYZ atom order.")
    ff_gen = vlx.MMForceFieldGenerator()
    ff_gen.partial_charges = PARTIAL_CHARGES
    ff_gen.create_topology(molecule)

    dynamics = vlx.OpenMMDynamics()
    dynamics.create_system_from_molecule(
        molecule, ff_gen, filename="tq-polymer", residue_name="MOL", solvent="gas"
    )
    result = dynamics.conformational_sampling(
        ensemble="NVT",
        temperature=1000,  # K
        timestep=2.0,  # fs
        nsteps=100000,
        snapshots=500,
        unique_conformers=True,
        qm_driver=None,
        basis=None,
        constraints=None,
    )
    save_conformers(result, "tq-polymer")
    energies = [float(energy) for energy in result["energies"]]
    fig, ax = plt.subplots()
    ax.hist([energy - min(energies) for energy in energies], bins=50,
            color="darkcyan")
    ax.set(xlabel="Relative conformer energy (kJ/mol)", ylabel="Count")
    fig.tight_layout()
    fig.savefig("tq-polymer_energies.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    main()
