import veloxchem as vlx

xyz_string="""
16

S        1.6696208614   -1.4291438997    0.2146170895
S       -1.6699363084    1.4292311116    0.2146371986
C        0.7265454268    0.0241754908   -0.0385457761
C       -0.7265358656   -0.0238800976   -0.0385178159
C        1.5630510954    1.1110204898   -0.2148265490
C       -1.5629391454   -1.1108011264   -0.2147544741
C        2.9462402225    0.7755979589   -0.1558384067
C       -2.9462101764   -0.7756945922   -0.1557947799
C        3.1590576964   -0.5623582855    0.0629011744
C       -3.1592549886    0.5622257660    0.0629136682
H        1.1894399502    2.1195813883   -0.3996136853
H       -1.1891598871   -2.1193026835   -0.3995122904
H        3.7529988114    1.4998398525   -0.2787145945
H       -3.7528276807   -1.5000961604   -0.2786610943
H        4.1075304311   -1.0911115334    0.1457734739
H       -4.1078162110    1.0908237452    0.1457698350
"""

molecule = vlx.Molecule.from_xyz_string(xyz_string)
basis = vlx.MolecularBasis.read(molecule,"def2-svp")

# Ground state electronic structure
scf_drv = vlx.ScfRestrictedDriver()
scf_drv.print_level = 2
scf_drv.xcfun = "b3lyp"
scf_drv.filename = "bithio-S1-opt"
scf_results = scf_drv.compute(molecule, basis)

# TDDFT linear response
rsp_drv = vlx.LinearResponseEigenSolver()
rsp_drv.print_level = 2
rsp_drv.nstates = 2
rsp_results = rsp_drv.compute(molecule, basis, scf_results)

# TDDFT gradient settings and optimization
grad_drv = vlx.TddftGradientDriver(scf_drv)
grad_drv.print_level = 2
grad_drv.state_deriv_index = 1

opt_drv = vlx.OptimizationDriver(grad_drv)
opt_drv.filename = "bithio-S1-opt"
opt_results = opt_drv.compute(molecule, basis, scf_drv, rsp_drv, rsp_results)
