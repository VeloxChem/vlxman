import veloxchem as vlx

# Br- + CH3Cl -> CH3Br + Cl-, both states as one anionic complex
reactant = vlx.Molecule.read_xyz_string("""6
Br- + CH3Cl
H   -1.318767964840   -1.036456376314    0.000000000000
Cl  -3.471224606037   -0.000927123547    0.000000000000
Br   1.837949752808   -0.000999908370    0.000000000000
C   -1.667220145464    0.003839805140    0.000000000000
H   -1.322868466377    0.525271743536   -0.901561453938
H   -1.322868466377    0.525271743536    0.901561453938
""")
reactant.set_charge(-1)

product = vlx.Molecule.read_xyz_string("""6
CH3Br + Cl-
C   -0.242364722529   -0.010738623265    0.000000000000
H   -0.572718354527    0.506245796786    0.892956614502
H   -0.564685037653   -1.044245225084    0.000000000000
H   -0.572718315257    0.506245804963   -0.892956685653
Br   1.718853852820    0.002156508040    0.000000000000
Cl  -3.742341789788    0.001940529833    0.000000000000
""")
product.set_charge(-1)

evb = vlx.EvbDriver()

# matched reactant and product force fields (GAFF, RESP charges)
evb.build_ff_from_molecules(reactant, product)

# the first configuration is the reference for the fit of alpha and H12
evb.build_systems(["vacuum", "water"])

# FEP sampling from lambda = 0 to 1 in every configuration
evb.run_FEP()

# reference barrier and reaction free energy (kJ/mol) in vacuum
results = evb.compute_energy_profiles(barrier=42.0,
                                      free_energy=13.5,
                                      results_filename="sn2-evb")
