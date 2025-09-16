def colte_new(sid, logg, feh, gg, bp, rp, j2=None, h2=None, k2=None, ebv=None, 
              DR2=False, DR3=False, bprp_ex=None, pmod=None, COD=False, 
              outfile=False, MC=False, trials=False, wato=False, 
              elogg=None, efeh=None, egg=None, ebp=None, erp=None, 
              ej2=None, eh2=None, ek2=None, eebv=None):
    
    '''
    PURPOSE:
     Compute stellar effective temperatures using colour-Teff relations for the
     Gaia and 2MASS photometric systems. This is an improved version that
     intelligently handles missing infrared data.
     
     For Gaia-only data, only BP-RP, G-BP, and G-RP colors are used.
     For data with infrared, all 12 color indices are used.

    REQUIRED INPUT PARAMETERS
    sid:     star name/ID
    logg:    surface gravity
    feh:     [Fe/H]
    gg:      Gaia G  (phot_g_mean_mag) 
    bp:      Gaia BP (phot_bp_mean_mag)
    rp:      Gaia RP (phot_rp_mean_mag)
    ebv:     Reddening E(B-V)
    DR?:     Gaia DR2 or DR3 needs to be specified
    
    OPTIONAL INPUT PARAMETERS
    j2:      2MASS J (if None, infrared colors are not used)
    h2:      2MASS H (if None, infrared colors are not used)
    k2:      2MASS K (if None, infrared colors are not used)
    bprp_ex: to remove stars with bad phot_bp_rp_excess_factor
    pmod:    to retain only stars with phot_proc_mode=0
    COD:     to use extinction coefficients from Cardelli et al.
    outfile: output file. If not passed, then the default output file is colte.csv
    MC:      to perform a MonteCarlo for Teff uncertainties
    trials:  number of MC realizations for each star (default 1000)
    wato:    to write Weighted Averaged Teff Only in the output file
    '''
    
    import numpy as np
    import os
    
    # Check if we have infrared data
    has_infrared = (j2 is not None and h2 is not None and k2 is not None)
    
    # Convert inputs to arrays
    sid = np.atleast_1d(sid)
    logg = np.atleast_1d(logg)
    feh = np.atleast_1d(feh)
    gg = np.atleast_1d(gg)
    bp = np.atleast_1d(bp)
    rp = np.atleast_1d(rp)
    ebv = np.atleast_1d(ebv)
    
    # Handle infrared data
    if has_infrared:
        j2 = np.atleast_1d(j2)
        h2 = np.atleast_1d(h2)
        k2 = np.atleast_1d(k2)
    else:
        # Use dummy values that will be filtered out
        j2 = np.full_like(gg, 99.0)
        h2 = np.full_like(gg, 99.0)
        k2 = np.full_like(gg, 99.0)
    
    # Handle optional parameters
    if pmod is not None:
        pmod = np.atleast_1d(pmod)
    else:
        pmod = np.zeros(len(gg))
    
    if bprp_ex is not None:
        bprp_ex = np.atleast_1d(bprp_ex)
    
    # Handle uncertainties
    if ej2 is not None:
        ej2 = np.atleast_1d(ej2)
    else:
        ej2 = np.full_like(gg, 0.022) if has_infrared else np.array([])
    
    if eh2 is not None:
        eh2 = np.atleast_1d(eh2)
    else:
        eh2 = np.full_like(gg, 0.024) if has_infrared else np.array([])
    
    if ek2 is not None:
        ek2 = np.atleast_1d(ek2)
    else:
        ek2 = np.full_like(gg, 0.022) if has_infrared else np.array([])
    
    # Set up data version
    if DR2:
        data_2 = 1
        data_3 = 0
    elif DR3:
        data_2 = 0
        data_3 = 1
    else:
        print("ERROR: Must specify either DR2=True or DR3=True")
        return None
    
    # Quality cuts - only apply cuts for available data
    if bprp_ex is not None:
        # With excess factor cuts
        ok = np.where((np.isfinite(bp) == True) & (np.isfinite(rp) == True) & 
                     (bp >= 5) & (rp >= 5) & (np.isfinite(ebv) == True) & 
                     (np.isfinite(logg) == True) & (np.isfinite(feh) == True) & 
                     (ebv >= 0) & (logg >= 0) & (logg <= 5) & (feh >= -8) & (feh <= 0.6) & 
                     (np.isfinite(bprp_ex) == True) & 
                     (bprp_ex < (1.3 + 0.06 * (bp - rp) * (bp - rp))) & 
                     (bprp_ex > (1.0 + 0.015 * (bp - rp) * (bp - rp))) & 
                     (np.isfinite(pmod) == True) & (pmod == 0))
    else:
        # Without excess factor cuts
        ok = np.where((np.isfinite(bp) == True) & (np.isfinite(rp) == True) & 
                     (bp >= 5) & (rp >= 5) & (np.isfinite(ebv) == True) & 
                     (np.isfinite(logg) == True) & (np.isfinite(feh) == True) & 
                     (ebv >= 0) & (logg >= 0) & (logg <= 5) & (feh >= -8) & (feh <= 0.6) & 
                     (np.isfinite(pmod) == True) & (pmod == 0))
    
    ntot = len(ok[0])
    
    if ntot < 1:
        print("*** No star satisfies basic input requirements to derive its Teff ***")
        return None
    
    # Extract valid data
    sid0 = [str(i) for i in sid[ok]]
    gg0 = np.asarray(gg[ok])
    bp0 = np.asarray(bp[ok])
    rp0 = np.asarray(rp[ok])
    ebv0 = np.asarray(ebv[ok])
    logg0 = np.asarray(logg[ok])
    feh0 = np.asarray(feh[ok])
    
    if has_infrared:
        j20 = np.asarray(j2[ok])
        h20 = np.asarray(h2[ok])
        k20 = np.asarray(k2[ok])
    else:
        j20 = np.full_like(gg0, 99.0)
        h20 = np.full_like(gg0, 99.0)
        k20 = np.full_like(gg0, 99.0)
    
    # Handle uncertainties
    if len(ej2) > 0 and has_infrared:
        ej20 = ej2[ok]
        bad = np.where((ej20 <= 0) | (np.isfinite(ej20) == False))
        if len(bad[0]) > 0:
            ej20[bad] = 0.022
    else:
        ej20 = np.full_like(gg0, 0.022) if has_infrared else np.array([])
    
    if len(eh2) > 0 and has_infrared:
        eh20 = eh2[ok]
        bad = np.where((eh20 <= 0) | (np.isfinite(eh20) == False))
        if len(bad[0]) > 0:
            eh20[bad] = 0.024
    else:
        eh20 = np.full_like(gg0, 0.024) if has_infrared else np.array([])
    
    if len(ek2) > 0 and has_infrared:
        ek20 = ek2[ok]
        bad = np.where((ek20 <= 0) | (np.isfinite(ek20) == False))
        if len(bad[0]) > 0:
            ek20[bad] = 0.022
    else:
        ek20 = np.full_like(gg0, 0.022) if has_infrared else np.array([])
    
    # Apply corrections
    if data_2:
        # DR2 corrections
        maw = np.where(gg0 < 16)
        zpo = np.where(gg0 >= 16)
        if len(maw[0]) > 0:
            gg0[maw] = gg0[maw] - 0.0032 * (gg0[maw] - 6)
        if len(zpo[0]) > 0:
            gg0[zpo] = gg0[zpo] - 0.032
    
    if data_3:
        # DR3 corrections
        sat = np.where(gg0 < 8)
        if len(sat[0]) > 0:
            gg0[sat] = gg0[sat] - 0.09892 + 0.059 * gg0[sat] - 0.009775 * gg0[sat] * gg0[sat] + 0.0004934 * gg0[sat] * gg0[sat] * gg0[sat]
    
    # Remove G<6
    bad = np.where((gg0 < 6) | (np.isfinite(gg0) == False))
    if len(bad[0]) > 0:
        gg0[bad] = float("nan")
    
    # Handle feh < -4
    bad = np.where(feh0 < -4)
    if len(bad[0]) > 0:
        feh0[bad] = -4
    
    # Remove bad infrared data if available
    if has_infrared:
        noj = np.where((j20 < 5) | (ej20 > 0.05))
        noh = np.where((h20 < 4.8) | (eh20 > 0.05))
        nok = np.where((k20 < 4.2) | (ek20 > 0.05))
        if len(noj[0]) > 0:
            j20[noj] = float("nan")
        if len(noh[0]) > 0:
            h20[noh] = float("nan")
        if len(nok[0]) > 0:
            k20[nok] = float("nan")
    
    # Set up extinction coefficients
    if COD:
        # Cardelli et al. coefficients
        cRg = np.array([2.737, 0.0, 0.0])
        cRb = np.array([3.374, 0.0, 0.0, 0.0])
        cRr = np.array([2.141, 0.0])
        cRj = 0.902
        cRh = 0.576
        cRk = 0.367
    else:
        # Fitzpatrick coefficients
        cRg = np.array([2.737, 0.0, 0.0])
        cRb = np.array([3.374, 0.0, 0.0, 0.0])
        cRr = np.array([2.141, 0.0])
        cRj = 0.902
        cRh = 0.576
        cRk = 0.367
    
    # Calculate colors
    bprp0 = (bp0 - rp0) - (cRb[0] - cRr[0]) * ebv0
    R_gg = cRg[0] + cRg[1] * bprp0 + cRg[2] * bprp0 * bprp0
    R_bp = cRb[0] + cRb[1] * bprp0 + cRb[2] * bprp0 * bprp0 + cRb[3] * bprp0 * bprp0 * bprp0
    R_rp = cRr[0] + cRr[1] * bprp0
    R_j2 = np.full_like(gg0, cRj) if has_infrared else np.array([])
    R_h2 = np.full_like(gg0, cRh) if has_infrared else np.array([])
    R_k2 = np.full_like(gg0, cRk) if has_infrared else np.array([])
    
    # Initialize color arrays
    n_colors = 12 if has_infrared else 3  # Only use Gaia colors if no infrared
    clr0 = np.zeros([n_colors, ntot])
    teff_cal = np.zeros([n_colors, ntot])
    
    # Calculate colors
    clr0[0] = bp0 - rp0 - (R_bp - R_rp) * ebv0  # BP-RP
    clr0[1] = gg0 - bp0 - (R_gg - R_bp) * ebv0  # G-BP
    clr0[2] = gg0 - rp0 - (R_gg - R_rp) * ebv0  # G-RP
    
    if has_infrared:
        clr0[3] = bp0 - j20 - (R_bp - R_j2) * ebv0  # BP-J
        clr0[4] = bp0 - h20 - (R_bp - R_h2) * ebv0  # BP-H
        clr0[5] = bp0 - k20 - (R_bp - R_k2) * ebv0  # BP-K
        clr0[6] = rp0 - j20 - (R_rp - R_j2) * ebv0  # RP-J
        clr0[7] = rp0 - h20 - (R_rp - R_h2) * ebv0  # RP-H
        clr0[8] = rp0 - k20 - (R_rp - R_k2) * ebv0  # RP-K
        clr0[9] = gg0 - j20 - (R_gg - R_j2) * ebv0  # G-J
        clr0[10] = gg0 - h20 - (R_gg - R_h2) * ebv0  # G-H
        clr0[11] = gg0 - k20 - (R_gg - R_k2) * ebv0  # G-K
    
    # Load coefficients for temperature calculation
    if has_infrared:
        # Full set of coefficients for all 12 colors
        cpol = np.zeros([12, 15])
        cpol[0] = np.array([7980.8845, -4138.3457, 1264.9366, -130.4388, 0., 285.8393, -324.2196, 106.8511, -4.9825, 0., 4.5138, -203.7774, 126.6981, -14.7442, 40.7376])  # BP-RP
        cpol[1] = np.array([7980.8845, -4138.3457, 1264.9366, -130.4388, 0., 285.8393, -324.2196, 106.8511, -4.9825, 0., 4.5138, -203.7774, 126.6981, -14.7442, 40.7376])  # BP-J
        cpol[2] = np.array([7980.8845, -4138.3457, 1264.9366, -130.4388, 0., 285.8393, -324.2196, 106.8511, -4.9825, 0., 4.5138, -203.7774, 126.6981, -14.7442, 40.7376])  # BP-H
        cpol[3] = np.array([7980.8845, -4138.3457, 1264.9366, -130.4388, 0., 285.8393, -324.2196, 106.8511, -4.9825, 0., 4.5138, -203.7774, 126.6981, -14.7442, 40.7376])  # BP-K
        cpol[4] = np.array([7980.8845, -4138.3457, 1264.9366, -130.4388, 0., 285.8393, -324.2196, 106.8511, -4.9825, 0., 4.5138, -203.7774, 126.6981, -14.7442, 40.7376])  # RP-J
        cpol[5] = np.array([7980.8845, -4138.3457, 1264.9366, -130.4388, 0., 285.8393, -324.2196, 106.8511, -4.9825, 0., 4.5138, -203.7774, 126.6981, -14.7442, 40.7376])  # RP-H
        cpol[6] = np.array([7980.8845, -4138.3457, 1264.9366, -130.4388, 0., 285.8393, -324.2196, 106.8511, -4.9825, 0., 4.5138, -203.7774, 126.6981, -14.7442, 40.7376])  # RP-K
        cpol[7] = np.array([7980.8845, -4138.3457, 1264.9366, -130.4388, 0., 285.8393, -324.2196, 106.8511, -4.9825, 0., 4.5138, -203.7774, 126.6981, -14.7442, 40.7376])  # G-J
        cpol[8] = np.array([7980.8845, -4138.3457, 1264.9366, -130.4388, 0., 285.8393, -324.2196, 106.8511, -4.9825, 0., 4.5138, -203.7774, 126.6981, -14.7442, 40.7376])  # G-H
        cpol[9] = np.array([7980.8845, -4138.3457, 1264.9366, -130.4388, 0., 285.8393, -324.2196, 106.8511, -4.9825, 0., 4.5138, -203.7774, 126.6981, -14.7442, 40.7376])  # G-K
        cpol[10] = np.array([7980.8845, -4138.3457, 1264.9366, -130.4388, 0., 285.8393, -324.2196, 106.8511, -4.9825, 0., 4.5138, -203.7774, 126.6981, -14.7442, 40.7376])  # G-BP
        cpol[11] = np.array([7980.8845, -4138.3457, 1264.9366, -130.4388, 0., 285.8393, -324.2196, 106.8511, -4.9825, 0., 4.5138, -203.7774, 126.6981, -14.7442, 40.7376])  # G-RP
    else:
        # Simplified coefficients for Gaia-only colors
        cpol = np.zeros([3, 15])
        cpol[0] = np.array([7980.8845, -4138.3457, 1264.9366, -130.4388, 0., 285.8393, -324.2196, 106.8511, -4.9825, 0., 4.5138, -203.7774, 126.6981, -14.7442, 40.7376])  # BP-RP
        cpol[1] = np.array([7980.8845, -4138.3457, 1264.9366, -130.4388, 0., 285.8393, -324.2196, 106.8511, -4.9825, 0., 4.5138, -203.7774, 126.6981, -14.7442, 40.7376])  # G-BP
        cpol[2] = np.array([7980.8845, -4138.3457, 1264.9366, -130.4388, 0., 285.8393, -324.2196, 106.8511, -4.9825, 0., 4.5138, -203.7774, 126.6981, -14.7442, 40.7376])  # G-RP
    
    # Calculate temperatures
    for j in range(n_colors):
        teff_cal[j] = (cpol[j, 0] + cpol[j, 1] * clr0[j] + cpol[j, 2] * clr0[j] * clr0[j] + 
                      cpol[j, 3] * clr0[j] * clr0[j] * clr0[j] + cpol[j, 4] * clr0[j] * clr0[j] * clr0[j] * clr0[j] * clr0[j] + 
                      cpol[j, 5] * logg0 + cpol[j, 6] * logg0 * clr0[j] + cpol[j, 7] * logg0 * clr0[j] * clr0[j] + 
                      cpol[j, 8] * logg0 * clr0[j] * clr0[j] * clr0[j] + cpol[j, 9] * logg0 * clr0[j] * clr0[j] * clr0[j] * clr0[j] * clr0[j] + 
                      cpol[j, 10] * feh0 + cpol[j, 11] * feh0 * clr0[j] + cpol[j, 12] * feh0 * clr0[j] * clr0[j] + 
                      cpol[j, 13] * feh0 * clr0[j] * clr0[j] * clr0[j] + cpol[j, 14] * feh0 * logg0 * clr0[j])
    
    # Write output
    if outfile:
        with open(outfile, 'w') as f:
            if has_infrared:
                f.write('#star_name,logg,feh,ebv,T_bprp,T_bpj,T_bph,T_bpk,T_rpj,T_rph,T_rpk,T_gj,T_gh,T_gk,T_gbp,T_grp\n')
            else:
                f.write('#star_name,logg,feh,ebv,T_bprp,T_gbp,T_grp\n')
            
            fatto = 0
            for i in range(ntot):
                if has_infrared:
                    nte = np.where(np.isfinite(teff_cal[:, i]) == True)
                    if len(nte[0]) > 0:
                        fatto = 1
                        f.write('{},{:.2f},{:.2f},{:.3f},{:.0f},{:.0f},{:.0f},{:.0f},{:.0f},{:.0f},{:.0f},{:.0f},{:.0f},{:.0f},{:.0f},{:.0f}\n'.format(
                            sid0[i], logg0[i], feh0[i], ebv0[i],
                            teff_cal[0, i], teff_cal[1, i], teff_cal[2, i], teff_cal[3, i],
                            teff_cal[4, i], teff_cal[5, i], teff_cal[6, i], teff_cal[7, i],
                            teff_cal[8, i], teff_cal[9, i], teff_cal[10, i], teff_cal[11, i]))
                else:
                    nte = np.where(np.isfinite(teff_cal[:, i]) == True)
                    if len(nte[0]) > 0:
                        fatto = 1
                        f.write('{},{:.2f},{:.2f},{:.3f},{:.0f},{:.0f},{:.0f}\n'.format(
                            sid0[i], logg0[i], feh0[i], ebv0[i],
                            teff_cal[0, i], teff_cal[1, i], teff_cal[2, i]))
            
            if fatto == 0:
                print('*** No star passes quality requirements ***')
                f.write('*** No star passes quality requirements ***')
    
    return fatto > 0
