(sec:input-file-examples)=

# Input/output file examples



<div style="margin: 2em 0;">
<table style="width: 100%; border-collapse: collapse; font-size: 0.74em; table-layout: fixed;">
  <thead>
    <tr style="background-color: #f0f0f0; border-bottom: 2px solid #333;">
      <th style="padding: 12px; text-align: left; border: 1px solid #ddd; width: 28%;">Description</th>
      <th style="padding: 12px; text-align: center; border: 1px solid #ddd; width: 18%;">Python script <br>(input)</th>
      <th style="padding: 12px; text-align: center; border: 1px solid #ddd; width: 18%;">Text format <br>(input)</th>
      <th style="padding: 12px; text-align: center; border: 1px solid #ddd; width: 18%;">Log file<br>(output)</th>
      <th style="padding: 12px; text-align: center; border: 1px solid #ddd; width: 18%;">HDF5 file<br>(output)</th>
    </tr>
  </thead>
  <tbody>
    <tr style="background-color: #f5f5f5;">
      <td colspan="5" style="padding: 10px; font-weight: bold; border: 1px solid #ddd; text-align: center;">
        <a href="#sec:ref-states" style="text-decoration: none; color: inherit;">Reference states</a>
      </td>
    </tr>
    <tr style="background-color: #fff;">
      <td style="padding: 8px; padding-left: 24px; border: 1px solid #ddd;">
        <a href="#sec:rhf">SCF optimization</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/biphenyl-scf.py" download>biphenyl-scf.py</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/biphenyl-scf.inp" download>biphenyl-scf.inp</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/biphenyl-scf.out" download>biphenyl-scf.out</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/biphenyl-scf.h5" download>biphenyl-scf.h5</a>
      </td>
    </tr>
    <tr style="background-color: #fff;">
      <td style="padding: 8px; padding-left: 24px; border: 1px solid #ddd;">
        <a href="#sec:rohf">ROHF optimization</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/tempo-roscf.py" download>tempo-roscf.py</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/tempo-roscf.inp" download>tempo-roscf.inp</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/tempo-roscf.out" download>tempo-roscf.out</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/tempo-roscf.h5" download>tempo-roscf.h5</a>
      </td>
    </tr>
    <tr style="background-color: #fff;">
      <td style="padding: 8px; padding-left: 24px; border: 1px solid #ddd;">
        <a href="#sec:uhf">UHF optimization</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/trityl-uscf.py" download>trityl-uscf.py</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/trityl-uscf.inp" download>trityl-uscf.inp</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/trityl-uscf.out" download>trityl-uscf.out</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/trityl-uscf.h5" download>trityl-uscf.h5</a>
      </td>
    </tr>
    <tr style="background-color: #f5f5f5;">
      <td colspan="5" style="padding: 10px; font-weight: bold; border: 1px solid #ddd; text-align: center;">
        <a href="#sec:hamiltonian" style="text-decoration: none; color: inherit;">Hamiltonian</a>
      </td>
    </tr>
    <tr style="background-color: #fff;">
      <td style="padding: 8px; padding-left: 24px; border: 1px solid #ddd;">
        <a href="#sec:static-electric-fields">Static Electric Field</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/pna-field.py" download>pna-field.py</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/pna-field.inp" download>pna-field.inp</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/pna-field.out" download>pna-field.out</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/pna-field.h5" download>pna-field.h5</a>
      </td>
    </tr>
    <tr style="background-color: #f5f5f5;">
      <td colspan="5" style="padding: 10px; font-weight: bold; border: 1px solid #ddd; text-align: center;">
        <a href="#sec:environment" style="text-decoration: none; color: inherit;">Environment</a>
      </td>
    </tr>
    <tr style="background-color: #fff;">
      <td style="padding: 8px; padding-left: 24px; border: 1px solid #ddd;">
        <a href="#sec:cpcm">CPCM</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/eth-cpcm.py" download>eth-cpcm.py</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/eth-cpcm.inp" download>eth-cpcm.inp</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/eth-cpcm.out" download>eth-cpcm.out</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/eth-cpcm.h5" download>eth-cpcm.h5</a>
      </td>
    </tr>
    <tr style="background-color: #fff;">
      <td style="padding: 8px; padding-left: 24px; border: 1px solid #ddd;">
        <a href="#sec:smd">SMD</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/eth-smd.py" download>eth-smd.py</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/eth-smd.inp" download>eth-smd.inp</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/eth-smd.out" download>eth-smd.out</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/eth-smd.h5" download>eth-smd.h5</a>
      </td>
    </tr>
    <tr style="background-color: #fff;">
      <td style="padding: 8px; padding-left: 24px; border: 1px solid #ddd;">
        <a href="#sec:pe">PE/NPE</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/hs276-pe.py" download>hs276-pe.py</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/hs276-pe.inp" download>hs276-pe.inp</a>
        <a href="../input_files/hs276-pe.pot" download>hs276-pe.pot</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/hs276-pe.out" download>hs276-pe.out</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/hs276-pe.h5" download>hs276-pe.h5</a>
      </td>
    </tr>
    <tr style="background-color: #fff;">
      <td style="padding: 8px; padding-left: 24px; border: 1px solid #ddd;">
        <a href="#sec:gostshyp">GOSTSHYP</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/furan-gostshyp.py" download>furan-gostshyp.py</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/furan-gostshyp.inp" download>furan-gostshyp.inp</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/furan-gostshyp.out" download>furan-gostshyp.out</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/furan-gostshyp.h5" download>furan-gostshyp.h5</a>
      </td>
    </tr>
    <tr style="background-color: #f5f5f5;">
      <td colspan="5" style="padding: 10px; font-weight: bold; border: 1px solid #ddd; text-align: center;">
        <a href="#sec:pes" style="text-decoration: none; color: inherit;">Potential energy surfaces</a>
      </td>
    </tr>
    <tr style="background-color: #fff;">
      <td style="padding: 8px; padding-left: 24px; border: 1px solid #ddd;">
        <a href="#sec:GS-opt">S0 Optimization</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/bithio-S0-opt.py" download>bithio-S0-opt.py</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/bithio-S0-opt.inp" download>bithio-S0-opt.inp</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/bithio-S0-opt.out" download>bithio-S0-opt.out</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/bithio-S0-opt.h5" download>bithio-S0-opt.h5</a>
      </td>
    </tr>
    <tr style="background-color: #fff;">
      <td style="padding: 8px; padding-left: 24px; border: 1px solid #ddd;">
        <a href="#sec:freeze">Set/Freeze coordinate</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/bithio-freeze.py" download>bithio-freeze.py</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/bithio-freeze.inp" download>bithio-freeze.inp</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/bithio-freeze.out" download>bithio-freeze.out</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/bithio-freeze.h5" download>bithio-freeze.h5</a>
      </td>
    </tr>
    <tr style="background-color: #fff;">
      <td style="padding: 8px; padding-left: 24px; border: 1px solid #ddd;">
        <a href="#sec:scan">Scan coordinate</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/bithio-scan.py" download>bithio-scan.py</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/bithio-scan.inp" download>bithio-scan.inp</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/bithio-scan.out" download>bithio-scan.out</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/bithio-scan.h5" download>bithio-scan.h5</a>
      </td>
    </tr>
    <tr style="background-color: #fff;">
      <td style="padding: 8px; padding-left: 24px; border: 1px solid #ddd;">
        <a href="#sec:TS-opt">TS optimization</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/Sn2-ts.py" download>Sn2-ts.py</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/Sn2-ts.inp" download>Sn2-ts.inp</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/Sn2-ts.out" download>Sn2-ts.out</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/Sn2-ts.h5" download>Sn2-ts.h5</a>
      </td>
    </tr>
    <tr style="background-color: #fff;">
      <td style="padding: 8px; padding-left: 24px; border: 1px solid #ddd;">
        <a href="#sec:IRC">IRC</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/Sn2-irc.py" download>Sn2-irc.py</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/Sn2-irc.inp" download>Sn2-irc.inp</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/Sn2-irc.out" download>Sn2-irc.out</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/Sn2-irc.h5" download>Sn2-irc.h5</a>
      </td>
    </tr>
    <tr style="background-color: #fff;">
      <td style="padding: 8px; padding-left: 24px; border: 1px solid #ddd;">
        <a href="#sec:ES-opt">S1 Optimization</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/bithio-S1-opt.py" download>bithio-S1-opt.py</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/bithio-S1-opt.inp" download>bithio-S1-opt.inp</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/bithio-S1-opt.out" download>bithio-S1-opt.out</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/bithio-S1-opt.h5" download>bithio-S1-opt.h5</a>
      </td>
    </tr>    
    <tr style="background-color: #f5f5f5;">
      <td colspan="5" style="padding: 10px; font-weight: bold; border: 1px solid #ddd; text-align: center;">
        <a href="#sec:uv_vis" style="text-decoration: none; color: inherit;">UV/Vis absoprtion/emission</a>
      </td>
    </tr>
    <tr style="background-color: #fff;">
      <td style="padding: 8px; padding-left: 24px; border: 1px solid #ddd;">
        <a href="#sec:TDDFT-uv">TDDFT</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/tq-uv-vis.py" download>tq-uv-vis.py</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/tq-uv-vis.inp" download>tq-uv-vis.inp</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/tq-uv-vis.out" download>tq-uv-vis.out</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/tq-uv-vis.h5" download>tq-uv-vis.h5</a>
      </td>
    </tr>     
    <tr style="background-color: #fff;">
      <td style="padding: 8px; padding-left: 24px; border: 1px solid #ddd;">
        <a href="#sec:cpp-uv">CPP</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/tq-cpp.py" download>tq-cpp.py</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/tq-cpp.inp" download>tq-cpp.inp</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/tq-cpp.out" download>tq-cpp.out</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/tq-cpp.h5" download>tq-cpp.h5</a>
      </td>
    </tr>
        <tr style="background-color: #f5f5f5;">
      <td colspan="5" style="padding: 10px; font-weight: bold; border: 1px solid #ddd; text-align: center;">
        <a href="#sec:fop" style="text-decoration: none; color: inherit;">First-order properties</a>
      </td>
    </tr>
    <tr style="background-color: #fff;">
      <td style="padding: 8px; padding-left: 24px; border: 1px solid #ddd;">
        <a href="#sec:dipole">Electric dipole moment GS</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/pna-GS-dipole.py" download>pna-GS-dipole.py</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/pna-GS-dipole.inp" download>pna-GS-dipole.inp</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/pna-GS-dipole.out" download>pna-GS-dipole.out</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/pna-GS-dipole.h5" download>pna-GS-dipole.h5</a>
      </td>
    </tr>
    <tr style="background-color: #fff;">
      <td style="padding: 8px; padding-left: 24px; border: 1px solid #ddd;">
        <a href="#sec:res-region">Electric dipole moment ES</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/pna-ES-dipole.py" download>pna-ES-dipole.py</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/pna-ES-dipole.inp" download>pna-ES-dipole.inp</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/pna-ES-dipole.out" download>pna-ES-dipole.out</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/pna-ES-dipole.h5" download>pna-ES-dipole.h5</a>
      </td>
    </tr> 
        <tr style="background-color: #f5f5f5;">
      <td colspan="5" style="padding: 10px; font-weight: bold; border: 1px solid #ddd; text-align: center;">
        <a href="#sec:alpha" style="text-decoration: none; color: inherit;">Polarizability</a>
      </td>
    </tr>
    <tr style="background-color: #fff;">
      <td style="padding: 8px; padding-left: 24px; border: 1px solid #ddd;">
        <a href="#sec:nonres-region">Nonresonant region</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/meth-nonres.py" download>meth-nonres.py</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/meth-nonres.inp" download>meth-nonres.inp</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/meth-nonres.out" download>meth-nonres.out</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/meth-nonres.h5" download>meth-nonres.h5</a>
      </td>
    </tr>
    <tr style="background-color: #fff;">
      <td style="padding: 8px; padding-left: 24px; border: 1px solid #ddd;">
        <a href="#sec:res-region">Resonant region</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/eth-res.py" download>eth-res.py</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;"> 
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
       <a href="../output_files/eth-res.out" download>eth-res.out</a>   
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
       <a href="../output_files/eth-res.h5" download>eth-res.h5</a>
       </td>
    </tr> 
    <tr style="background-color: #f5f5f5;">
      <td colspan="5" style="padding: 10px; font-weight: bold; border: 1px solid #ddd; text-align: center;">
        <a href="#sec:ecd" style="text-decoration: none; color: inherit;">Optical activity and dichroism</a>
      </td>
    </tr>
    <tr style="background-color: #fff;">
      <td style="padding: 8px; padding-left: 24px; border: 1px solid #ddd;">
        <a href="#sec:TDDFT-ecd">ECD (TDDFT)</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/alanine-ecd.py" download>alanine-ecd.py</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/alanine-ecd.inp" download>alanine-ecd.inp</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/alanine-ecd.out" download>alanine-ecd.out</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/alanine-ecd.h5" download>alanine-ecd.h5</a>
      </td>
    </tr>     
    <tr style="background-color: #fff;">
      <td style="padding: 8px; padding-left: 24px; border: 1px solid #ddd;">
        <a href="#sec:cpp-ecd">ECD (CPP)</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/alanine-cpp.py" download>alanine-cpp.py</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/alanine-cpp.inp" download>alanine-cpp.inp</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/alanine-cpp.out" download>alanine-cpp.out</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/alanine-cpp.h5" download>alanine-cpp.h5</a>
      </td>
    </tr>
    <tr style="background-color: #fff;">
      <td style="padding: 8px; padding-left: 24px; border: 1px solid #ddd;">
        <a href="#sec:cpp-ord">ORD (CPP)</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/methoxirane-ord.py" download>methoxirane-ord.py</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/methoxirane-ord.inp" download>methoxirane-ord.inp</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/methoxirane-ord.out" download>methoxirane-ord-cpp.out</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/methoxirane-ord.h5" download>methoxirane-ord-cpp.h5</a>
      </td>
    </tr>
    <tr style="background-color: #f5f5f5;">
      <td colspan="5" style="padding: 10px; font-weight: bold; border: 1px solid #ddd; text-align: center;">
        <a href="#sec:vib_spect" style="text-decoration: none; color: inherit;">Vibrational spectroscopies</a>
      </td>
    </tr>
    <tr style="background-color: #fff;">
      <td style="padding: 8px; padding-left: 24px; border: 1px solid #ddd;">
        <a href="#sec:ir">IR</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/acro-ir.py" download>acro-ir.py</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/acro-ir.inp" download>acro-ir.inp</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/acro-ir.out" download>acro-ir.out</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/acro-ir.h5" download>acro-ir.h5</a>
      </td>
    </tr>       
    <tr style="background-color: #fff;">
      <td style="padding: 8px; padding-left: 24px; border: 1px solid #ddd;">
        <a href="#sec:raman">Raman</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/acro-raman.py" download>acro-raman.py</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/acro-raman.inp" download>acro-raman.inp</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/acro-raman.out" download>acro-raman.out</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/acro-raman.h5" download>acro-raman.h5</a>
      </td>
    </tr>   
    <tr style="background-color: #fff;">
      <td style="padding: 8px; padding-left: 24px; border: 1px solid #ddd;">
        <a href="#sec:rrs">Resonance Raman</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/acro-rr.py" download>acro-rr.py</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/acro-rr.inp" download>acro-rr.inp</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/acro-rr.out" download>acro-rr.out</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/acro-rr.h5" download>acro-rr.h5</a>
      </td>
    </tr>
    <tr style="background-color: #f5f5f5;">
      <td colspan="5" style="padding: 10px; font-weight: bold; border: 1px solid #ddd; text-align: center;">
        <a href="#sec:weak_interactions" style="text-decoration: none; color: inherit;">Weak interactions</a>
      </td>
    </tr>
    <tr style="background-color: #fff;">
      <td style="padding: 8px; padding-left: 24px; border: 1px solid #ddd;">
        <a href="#sec:c6">C6</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/meth-c6.py" download>meth-c6.py</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/meth-c6.inp" download>meth-c6.inp</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/meth-c6.out" download>meth-c6.out</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/meth-c6.h5" download>meth-c6.h5</a>
      </td>
    </tr>
    <tr style="background-color: #f5f5f5;">
      <td colspan="5" style="padding: 10px; font-weight: bold; border: 1px solid #ddd; text-align: center;">
        <a href="#sec:loc_prop" style="text-decoration: none; color: inherit;">Localized properties</a>
      </td>
    </tr>
    <tr style="background-color: #fff;">
      <td style="padding: 8px; padding-left: 24px; border: 1px solid #ddd;">
        <a href="#sec:esp">ESP</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/h2o-esp.py" download>h2o-esp.py</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/h2o-esp.inp" download>h2o-esp.inp</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/h2o-esp.out" download>h2o-esp.out</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/h2o-esp.h5" download>h2o-esp.h5</a>
      </td>
    </tr>
    <tr style="background-color: #fff;">
      <td style="padding: 8px; padding-left: 24px; border: 1px solid #ddd;">
        <a href="#sec:resp">RESP</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/h2o-resp.py" download>h2o-resp.py</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/h2o-resp.inp" download>h2o-resp.inp</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/h2o-resp.out" download>h2o-resp.out</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/h2o-resp.h5" download>h2o-resp.h5</a>
      </td>
    </tr>
    <tr style="background-color: #fff;">
      <td style="padding: 8px; padding-left: 24px; border: 1px solid #ddd;">
        <a href="#subsec:bol-weighted-resp">Boltzmann-weighted RESP</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/pro-resp-bw.py" download>pro-resp-bw.py</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/pro-resp-bw.inp" download>pro-resp-bw.inp</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/pro-resp-bw.out" download>pro-resp-bw.out</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/pro-resp-bw.h5" download>pro-resp-bw.h5</a>
      </td>
    </tr>
    <tr style="background-color: #fff;">
      <td style="padding: 8px; padding-left: 24px; border: 1px solid #ddd;">
        <a href="#sec:loprop">LoProp</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/h2o-loprop.py" download>h2o-loprop.py</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/h2o-loprop.inp" download>h2o-loprop.inp</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/h2o-loprop.out" download>h2o-loprop.out</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/h2o-loprop.h5" download>h2o-loprop.h5</a>
      </td>
    </tr>
    <tr style="background-color: #f5f5f5;">
      <td colspan="5" style="padding: 10px; font-weight: bold; border: 1px solid #ddd; text-align: center;">
        <a href="#sec:nlo" style="text-decoration: none; color: inherit;">Multi-photon interactions</a>
      </td>
    </tr>
    <tr style="background-color: #fff;">
      <td style="padding: 8px; padding-left: 24px; border: 1px solid #ddd;">
        <a href="#sec:tpa">Two-photon absorption</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/pna-tpa.py" download>pna-tpa.py</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/pna-tpa.inp" download>pna-tpa.inp</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/pna-tpa.out" download>pna-tpa.out</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
       <a href="../output_files/pna-tpa.h5" download>pna-tpa.h5</a>
      </td>
    </tr>     <tr style="background-color: #fff;">
      <td style="padding: 8px; padding-left: 24px; border: 1px solid #ddd;">
        <a href="#sec:tpacs">TPA cross section</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/pna-tpacs.py" download>pna-tpacs.py</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/pna-tpacs.inp" download>pna-tpacs.inp</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/pna-tpacs.out" download>pna-tpacs.out</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/pna-tpacs.h5" download>pna-tpacs.h5</a>
      </td>
    </tr>   
    <tr style="background-color: #f5f5f5;">
      <td colspan="5" style="padding: 10px; font-weight: bold; border: 1px solid #ddd; text-align: center;">
        <a href="#sec:xray" style="text-decoration: none; color: inherit;">X-ray spectroscopies</a>
      </td>
    </tr>
    <tr style="background-color: #fff;">
      <td style="padding: 8px; padding-left: 24px; border: 1px solid #ddd;">
        <a href="#sec:xps">XPS</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/esca-xps.py" download>esca-xps.py</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/esca-xps.inp" download>esca-xps.inp</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/esca-xps.out" download>esca-xps.out</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
       <a href="../output_files/esca-xps.h5" download>esca-xps.h5</a>
      </td>
    </tr>     <tr style="background-color: #fff;">
      <td style="padding: 8px; padding-left: 24px; border: 1px solid #ddd;">
        <a href="#sec:xas-cvs">XAS (CVS)</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/xas-cvs.py" download>xas-cvs.py</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/xas-cvs.inp" download>xas-cvs.inp</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
       <a href="../output_files/xas-cvs.out" download>xas-cvs.out</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
       <a href="../output_files/xas-cvs.h5" download>xas-cvs.h5</a>
      </td>
    </tr> 
    <tr style="background-color: #fff;">
      <td style="padding: 8px; padding-left: 24px; border: 1px solid #ddd;">
        <a href="#sec:xas-cpp">XAS (CPP)</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/esca-nexafs.py" download>esca-nexafs.py</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/esca-nexafs.inp" download>esca-nexafs.inp</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/esca-nexafs.out" download>esca-nexafs.out</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/esca-nexafs.h5" download>esca-nexafs.h5</a>
      </td>
    </tr>
    <tr style="background-color: #fff;">
      <td style="padding: 8px; padding-left: 24px; border: 1px solid #ddd;">
        <a href="#sec:rixs">RIXS</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/esca-rixs.py" download>esca-rixs.py</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/esca-rixs.inp" download>esca-rixs.inp</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/esca-rixs.out" download>esca-rixs.out</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/esca-rixs.h5" download>esca-rixs.h5</a>
      </td>
    </tr>   
    <tr style="background-color: #f5f5f5;">
      <td colspan="5" style="padding: 10px; font-weight: bold; border: 1px solid #ddd; text-align: center;">
        <a href="#sec:general-response" style="text-decoration: none; color: inherit;">General response functions</a>
      </td>
    </tr>
    <tr style="background-color: #fff;">
      <td style="padding: 8px; padding-left: 24px; border: 1px solid #ddd;">
        <a href="#sec:cpp_lrf">Linear response</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/h2o2-lrf.py" download>h2o2-lrf.py</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/h2o2-lrf.out" download>h2o2-lrf.out</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/h2o2-lrf.h5" download>h2o2-lrf.h5</a>
      </td>
    </tr>  
    <tr style="background-color: #fff;">
      <td style="padding: 8px; padding-left: 24px; border: 1px solid #ddd;">
        <a href="#sec:cpp_qrf">Quadratic response</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/h2o2-qrf.py" download>h2o2-qrf.py</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/h2o2-qrf.out" download>h2o2-qrf.out</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/h2o2-qrf.h5" download>h2o2-qrf.h5</a>
      </td>
    </tr>   
    <tr style="background-color: #fff;">
      <td style="padding: 8px; padding-left: 24px; border: 1px solid #ddd;">
        <a href="#sec:cpp_crf">Cubic response</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../input_files/h2o2-crf.py" download>h2o2-crf.py</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/h2o2-crf.out" download>h2o2-crf.out</a>
      </td>
      <td style="padding: 8px; text-align: center; border: 1px solid #ddd;">
        <a href="../output_files/h2o2-crf.h5" download>h2o2-crf.h5</a>
      </td>
    </tr>    
  </tbody>
</table>
</div>


(sec:classical-input-file-examples)=

## Classical methods (draft inputs)

These Python scripts follow the examples in the Classical methods chapters,
using the current VeloxChem master API. They are **first drafts for review**:
no calculations have been run and no output files have been validated. The
filenames below describe the outputs to collect after validation; they are
not download links yet.

Keep the scripts and their additional input files together in `input_files/`.
Each script writes its calculation files to
`output_files/classical/<script-name>/`, where `<script-name>` omits `.py`.
Console logs belong directly in `output_files/`. For example, **after reviewing
the draft**, run from the manual repository root in an environment containing
VeloxChem master:

```bash
python input_files/mm-hs276.py > output_files/mm-hs276.out 2>&1
```

Run one script in a single process, without an MPI launcher. The scripts use
four OpenMP threads unless `OMP_NUM_THREADS` is already set. OpenMM and RDKit
are needed for the dynamics and molecular input workflows; the torsion-fit
and TQ histogram plots also use Matplotlib, and solvation FEP uses pymbar.
The MOF example needs the MOFBuilder database provided with VeloxChem.

<div style="margin: 2em 0; overflow-x: auto;">
<table style="width: 100%; border-collapse: collapse; font-size: 0.74em; table-layout: fixed;">
  <thead>
    <tr style="background-color: #f0f0f0; border-bottom: 2px solid #333;">
      <th style="padding: 12px; border: 1px solid #ddd; width: 22%;">Description</th>
      <th style="padding: 12px; border: 1px solid #ddd; width: 22%;">Python script<br>(draft input)</th>
      <th style="padding: 12px; border: 1px solid #ddd; width: 18%;">Additional inputs</th>
      <th style="padding: 12px; border: 1px solid #ddd; width: 16%;">Console log<br>(planned)</th>
      <th style="padding: 12px; border: 1px solid #ddd; width: 22%;">Main output files<br>(planned)</th>
    </tr>
  </thead>
  <tbody>
    <tr style="background-color: #f5f5f5;">
      <td colspan="5" style="padding: 10px; font-weight: bold; border: 1px solid #ddd; text-align: center;">
        <a href="#sec:mm" style="text-decoration: none; color: inherit;">Molecular mechanics</a>
      </td>
    </tr>
    <tr style="background-color: #fff;">
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><a href="#sec:mm-ff-gen">HS-276: GAFF/RESP force field</a></td>
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><a href="../input_files/mm-hs276.py" download>mm-hs276.py</a></td>
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><a href="../input_files/hs276_optim_b3lyp_dev2-svp.xyz" download>hs276_optim_b3lyp_dev2-svp.xyz</a></td>
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><code>mm-hs276.out</code></td>
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><code>HS-276_initial.{gro,itp,top,pdb,xml}</code></td>
    </tr>
    <tr style="background-color: #fff;">
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><a href="#sec:mm-ff-reparam">HS-276: three torsion fits</a></td>
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><a href="../input_files/mm-hs276-reparam.py" download>mm-hs276-reparam.py</a></td>
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><a href="../input_files/hs276_optim_b3lyp_dev2-svp.xyz" download>hs276_optim_b3lyp_dev2-svp.xyz</a><br><a href="../input_files/16-21-22-27.xyz" download>16-21-22-27.xyz</a></td>
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><code>mm-hs276-reparam.out</code></td>
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><code>HS-276_final.{gro,itp,top,pdb,xml}</code><br><code>torsion_fit_{1,2,3}.csv</code><br><code>torsion_fit_{1,2,3}.png</code></td>
    </tr>
    <tr style="background-color: #f5f5f5;">
      <td colspan="5" style="padding: 10px; font-weight: bold; border: 1px solid #ddd; text-align: center;">
        <a href="#sec:md" style="text-decoration: none; color: inherit;">Molecular dynamics</a>
      </td>
    </tr>
    <tr style="background-color: #fff;">
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><a href="#sec:MD-run">Ethanol in TIP3P water (20 ps)</a></td>
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><a href="../input_files/md-ethanol.py" download>md-ethanol.py</a></td>
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;">Defined in the script</td>
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><code>md-ethanol.out</code></td>
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><code>ethanol_md.pdb</code><br><code>ethanol_state.xml</code><br><code>ethanol_md.out</code><br><code>last_frame.pdb</code></td>
    </tr>
    <tr style="background-color: #f5f5f5;">
      <td colspan="5" style="padding: 10px; font-weight: bold; border: 1px solid #ddd; text-align: center;">
        <a href="#sec:solvation" style="text-decoration: none; color: inherit;">Solvation</a>
      </td>
    </tr>
    <tr style="background-color: #fff;">
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><a href="#sec:solvation">Ibuprofen anion in SPC/E water</a></td>
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><a href="../input_files/solvation-ibuprofen.py" download>solvation-ibuprofen.py</a></td>
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;">Defined in the script</td>
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><code>solvation-ibuprofen.out</code></td>
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><code>system.{pdb,gro,top}</code><br><code>solute.{pdb,xml,gro,itp,top}</code><br><code>solvent_1.{xml,itp}</code></td>
    </tr>
    <tr style="background-color: #fff;">
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><a href="#sec:solvation">Ibuprofen: water/propylene-glycol mixture</a></td>
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><a href="../input_files/solvation-mixture.py" download>solvation-mixture.py</a></td>
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;">Defined in the script</td>
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><code>solvation-mixture.out</code></td>
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><code>system.{pdb,gro,top}</code><br><code>solute.{pdb,xml,gro,itp,top}</code><br><code>solvent_{1,2}.{xml,itp}</code></td>
    </tr>
    <tr style="background-color: #fff;">
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><a href="#sec:solvation">Mixed-solvent free energy (short FEP demonstration)</a></td>
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><a href="../input_files/solvation-fep.py" download>solvation-fep.py</a></td>
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;">Defined in the script</td>
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><code>solvation-fep.out</code></td>
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><code>solvation_free_energy.json</code><br><code>fep_windows/energy_*.txt</code><br><code>system.{gro,top}</code><br><code>solute.{gro,itp,top}</code><br><code>solvent_{1,2}.itp</code></td>
    </tr>
    <tr style="background-color: #f5f5f5;">
      <td colspan="5" style="padding: 10px; font-weight: bold; border: 1px solid #ddd; text-align: center;">
        <a href="#sec:conf_search" style="text-decoration: none; color: inherit;">Conformational search</a>
      </td>
    </tr>
    <tr style="background-color: #fff;">
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><a href="#sec:sys_search">Systematic search: penicillin G</a></td>
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><a href="../input_files/conformers-systematic.py" download>conformers-systematic.py</a></td>
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;">Defined in the script</td>
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><code>conformers-systematic.out</code></td>
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><code>systematic_conformers.xyz</code><br><code>systematic_energies.csv</code><br><code>systematic_lowest.xyz</code></td>
    </tr>
    <tr style="background-color: #fff;">
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><a href="#sec:md_search">MD search: TQ polymer</a></td>
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><a href="../input_files/conformers-tq-md.py" download>conformers-tq-md.py</a></td>
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><a href="../input_files/tq-polymer.xyz" download>tq-polymer.xyz</a></td>
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><code>conformers-tq-md.out</code></td>
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><code>tq-polymer_conformers.xyz</code><br><code>tq-polymer_energies.csv</code><br><code>tq-polymer_lowest.xyz</code><br><code>tq-polymer_energies.png</code></td>
    </tr>
    <tr style="background-color: #fff;">
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><a href="#sec:nultipl_search">MD search: glucose and two waters</a></td>
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><a href="../input_files/conformers-multiple-md.py" download>conformers-multiple-md.py</a></td>
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;">Defined in the script</td>
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><code>conformers-multiple-md.out</code></td>
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><code>glucose_water_conformers.xyz</code><br><code>glucose_water_energies.csv</code><br><code>glucose_water_lowest.xyz</code></td>
    </tr>
    <tr style="background-color: #f5f5f5;">
      <td colspan="5" style="padding: 10px; font-weight: bold; border: 1px solid #ddd; text-align: center;">
        <a href="#sec:comp_sys_builder" style="text-decoration: none; color: inherit;">Complex system builder</a>
      </td>
    </tr>
    <tr style="background-color: #fff;">
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><a href="#sec:mof_builder">UiO-66: pristine and missing-linker structures</a></td>
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><a href="../input_files/mof-uio66.py" download>mof-uio66.py</a></td>
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><a href="../input_files/linker.xyz" download>linker.xyz</a></td>
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><code>mof-uio66.out</code></td>
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><code>uio66_pristine.{pdb,cif,gro}</code><br><code>uio66_defect.{pdb,cif,gro}</code></td>
    </tr>
    <tr style="background-color: #f5f5f5;">
      <td colspan="5" style="padding: 10px; font-weight: bold; border: 1px solid #ddd; text-align: center;">
        <a href="#sec:im" style="text-decoration: none; color: inherit;">Interpolation mechanics</a>
      </td>
    </tr>
    <tr style="background-color: #fff;">
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><a href="#sec:im-ff-gen">Bithiophene: MSI database and IM/MM water dynamics (0.5 ps)</a></td>
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><a href="../input_files/im-bithiophene.py" download>im-bithiophene.py</a></td>
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;">Defined in the script</td>
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><code>im-bithiophene.out</code></td>
      <td style="padding: 8px; border: 1px solid #ddd; overflow-wrap: anywhere;"><code>im_database_0.h5</code><br><code>bithiophene_water.pdb</code><br><code>bithiophene_water.xml</code><br><code>bithiophene_water.out</code></td>
    </tr>
    <tr style="background-color: #f5f5f5;">
      <td colspan="5" style="padding: 10px; font-weight: bold; border: 1px solid #ddd; text-align: center;">
        <a href="#sec:evb" style="text-decoration: none; color: inherit;">Empirical valence bond</a>
      </td>
    </tr>
    <tr style="background-color: #fff;">
      <td colspan="5" style="padding: 8px; border: 1px solid #ddd;">
        Pending: the EVB chapter currently has no example. A reaction and its
        input data must be defined before a matching script can be drafted.
      </td>
    </tr>
  </tbody>
</table>
</div>

The solvation scripts retain the notebook's ibuprofen anion and its
`create_topology` calls, which use RESP charges by default. The two box-building
examples do not equilibrate; the FEP example equilibrates and then uses the
notebook's short sampling settings in the water/propylene-glycol mixture.
Review sampling and the charged-solute treatment before interpreting the FEP
value quantitatively.

The MOF script uses master's `linker_xyzfile` attribute and exports the new
framework returned by `remove()`. Its GRO files contain structures, not a
complete force-field topology. The IM script builds or resumes a database in
its own output directory and then runs the short simulation in water;
re-running it can update that database and replace its trajectory files.

Generated files other than the listed main outputs should be reviewed before
selecting the final downloadable results for this page.
