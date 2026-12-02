import veloxchem as vlx

br_ion_xyz = """1
bromide
Br  0.000000  0.000000  0.000000
"""
chloromethane_xyz = """5
chloromethane
C   0.000000  0.000000  0.000000
Cl  0.000000  0.000000  1.780000
H   1.027000  0.000000 -0.363000
H  -0.513500  0.889400 -0.363000
H  -0.513500 -0.889400 -0.363000
"""
cl_ion_xyz = """1
chloride
Cl  0.000000  0.000000  0.000000
"""
bromomethane_xyz = """5
bromomethane
C   0.000000  0.000000  0.000000
Br  0.000000  0.000000  1.940000
H   1.027000  0.000000 -0.363000
H  -0.513500  0.889400 -0.363000
H  -0.513500 -0.889400 -0.363000
"""

rea1 = vlx.Molecule.read_xyz_string(br_ion_xyz)
rea2 = vlx.Molecule.read_xyz_string(chloromethane_xyz)
rea1.set_charge(-1)

pro1 = vlx.Molecule.read_xyz_string(cl_ion_xyz)
pro2 = vlx.Molecule.read_xyz_string(bromomethane_xyz)
pro1.set_charge(-1)

tsguesser = vlx.TransitionStateGuesser()
results = tsguesser.find_transition_state([rea1, rea2], [pro1, pro2])
