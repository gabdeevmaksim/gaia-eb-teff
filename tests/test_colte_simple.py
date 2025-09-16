#!/usr/bin/env python3
"""
Simple test of colte function with a small batch.
"""

import pandas as pd
import numpy as np
from colte import colte

def test_colte_simple():
    """Test colte with a simple case."""
    print("Testing colte with simple data...")
    
    # Create simple test data
    n_objects = 5
    
    # All arrays must have the same length
    sid = np.array([12345, 12346, 12347, 12348, 12349], dtype=int)
    logg = np.array([4.0, 4.0, 4.0, 4.0, 4.0], dtype=float)
    feh = np.array([0.0, 0.0, 0.0, 0.0, 0.0], dtype=float)
    gg = np.array([15.0, 16.0, 17.0, 18.0, 19.0], dtype=float)
    bp = np.array([15.5, 16.5, 17.5, 18.5, 19.5], dtype=float)
    rp = np.array([14.5, 15.5, 16.5, 17.5, 18.5], dtype=float)
    j2 = np.array([13.8, 14.8, 15.8, 16.8, 17.8], dtype=float)
    h2 = np.array([13.5, 14.5, 15.5, 16.5, 17.5], dtype=float)
    k2 = np.array([13.4, 14.4, 15.4, 16.4, 17.4], dtype=float)
    ebv = np.array([0.1, 0.1, 0.1, 0.1, 0.1], dtype=float)
    
    print(f"Array lengths:")
    print(f"  sid: {len(sid)}")
    print(f"  logg: {len(logg)}")
    print(f"  feh: {len(feh)}")
    print(f"  gg: {len(gg)}")
    print(f"  bp: {len(bp)}")
    print(f"  rp: {len(rp)}")
    print(f"  j2: {len(j2)}")
    print(f"  h2: {len(h2)}")
    print(f"  k2: {len(k2)}")
    print(f"  ebv: {len(ebv)}")
    print(f"  pmod: {len(np.zeros(len(sid)))}")
    
    # Check for NaN values
    print(f"NaN values:")
    print(f"  sid: {np.isnan(sid).sum()}")
    print(f"  logg: {np.isnan(logg).sum()}")
    print(f"  feh: {np.isnan(feh).sum()}")
    print(f"  gg: {np.isnan(gg).sum()}")
    print(f"  bp: {np.isnan(bp).sum()}")
    print(f"  rp: {np.isnan(rp).sum()}")
    print(f"  j2: {np.isnan(j2).sum()}")
    print(f"  h2: {np.isnan(h2).sum()}")
    print(f"  k2: {np.isnan(k2).sum()}")
    print(f"  ebv: {np.isnan(ebv).sum()}")
    
    try:
        result = colte(
            sid=sid,
            logg=logg,
            feh=feh,
            gg=gg,
            bp=bp,
            rp=rp,
            j2=j2,
            h2=h2,
            k2=k2,
            ebv=ebv,
            DR3=True,
            MC=False,
            outfile=False,
            pmod=np.zeros(len(sid)),  # Provide explicit pmod array
            bprp_ex=None,
            elogg=None,
            efeh=None,
            egg=None,
            ebp=None,
            erp=None,
            ej2=None,
            eh2=None,
            ek2=None,
            eebv=None
        )
        
        print(f"Success! Result type: {type(result)}")
        if hasattr(result, '__len__'):
            print(f"Result length: {len(result)}")
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_colte_simple()
