import veloxchem as vlx

methane_xyz = """5
methane
H      0.5288      0.1610      0.9359
C      0.0000      0.0000      0.0000
H      0.2051      0.8240     -0.6786
H      0.3345     -0.9314     -0.4496
H     -1.0685     -0.0537      0.1921
"""
molecule = vlx.Molecule.read_xyz_string(methane_xyz)
basis = vlx.MolecularBasis.read(molecule, "aug-cc-pvdz")

scf_drv = vlx.ScfRestrictedDriver()
scf_drv.print_level = 2
scf_drv.xcfun = "b3lyp"
scf_drv.filename = 'meth-nonres'
scf_results = scf_drv.compute(molecule, basis)

lr_drv = vlx.LinearResponseSolver()
lr_drv.print_level = 2
lr_drv.filename = 'meth-nonres'
lr_drv.property = "polarizability"
lr_drv.frequencies = [0.00, 0.05, 0.10, 0.15, 0.20, 0.25]

lr_results = lr_drv.compute(molecule, basis, scf_results)
