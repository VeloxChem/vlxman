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
basis = vlx.MolecularBasis.read(molecule, "def2-svpd")

scf_drv = vlx.ScfRestrictedDriver()
scf_drv.print_level = 2
scf_drv.filename = 'meth-c6'
scf_drv.xcfun = "b3lyp"
scf_results = scf_drv.compute(molecule, basis)

c6_drv = vlx.C6Driver()
c6_drv.print_level = 2
c6_drv.filename = 'meth-c6'
c6_results = c6_drv.compute(molecule, basis, scf_results)
