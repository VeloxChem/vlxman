import veloxchem as vlx
from pathlib import Path

xyz_path = Path(__file__).with_name("all_conformers.xyz")
xyz_lines = xyz_path.read_text().splitlines()
conformer_molecules = []
line_index = 0
while line_index < len(xyz_lines):
    atom_count = int(xyz_lines[line_index].strip())
    frame_end = line_index + atom_count + 2
    if frame_end > len(xyz_lines):
        raise ValueError(f"Incomplete XYZ frame in {xyz_path}")
    frame = "\n".join(xyz_lines[line_index:frame_end])
    conformer_molecules.append(vlx.Molecule.read_xyz_string(frame))
    line_index = frame_end

# Now we will compute the Boltzmann-weighted RESP charges:

resp_drv = vlx.RespChargesDriver()
resp_drv.filename = 'pro-resp-bw'
resp_charges = resp_drv.compute(conformer_molecules)

print("Boltzmann-weighted RESP charges =" , resp_charges)
