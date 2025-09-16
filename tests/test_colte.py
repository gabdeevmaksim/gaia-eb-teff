#!/usr/bin/env python3
"""
Test script for colte function to understand its input/output format.
"""

import sys
import numpy as np
from colte import colte

def test_colte_function():
    """Test the colte function with sample data."""
    print("Testing colte function...")
    
    # Sample data - colte expects arrays with proper data types
    source_id = np.array([12345], dtype=int)
    logg = np.array([4.0], dtype=float)
    feh = np.array([0.0], dtype=float)
    gg = np.array([15.0], dtype=float)
    bp = np.array([15.5], dtype=float)
    rp = np.array([14.5], dtype=float)
    j2 = np.array([13.8], dtype=float)
    h2 = np.array([13.5], dtype=float)
    k2 = np.array([13.4], dtype=float)
    ebv = np.array([0.1], dtype=float)
    
    print(f"Input parameters:")
    print(f"  source_id: {source_id}")
    print(f"  logg: {logg}")
    print(f"  feh: {feh}")
    print(f"  gg: {gg}")
    print(f"  bp: {bp}")
    print(f"  rp: {rp}")
    print(f"  j2: {j2}")
    print(f"  h2: {h2}")
    print(f"  k2: {k2}")
    print(f"  ebv: {ebv}")
    
    try:
        # Test with DR3
        print(f"\nTesting with DR3...")
        result_dr3 = colte(
            sid=source_id,
            logg=logg,
            feh=feh,
            gg=gg,
            bp=bp,
            rp=rp,
            j2=j2,
            h2=h2,
            k2=k2,
            ebv=ebv,
            DR2=False,
            DR3=True,
            MC=False,
            outfile=False,
            pmod=None,
            bprp_ex=None
        )
        
        print(f"DR3 result: {result_dr3}")
        print(f"Result type: {type(result_dr3)}")
        
        if hasattr(result_dr3, '__len__'):
            print(f"Result length: {len(result_dr3)}")
        
    except Exception as e:
        print(f"Error with DR3: {e}")
    
    try:
        # Test with DR2
        print(f"\nTesting with DR2...")
        result_dr2 = colte(
            sid=source_id,
            logg=logg,
            feh=feh,
            gg=gg,
            bp=bp,
            rp=rp,
            j2=j2,
            h2=h2,
            k2=k2,
            ebv=ebv,
            DR2=True,
            DR3=False,
            MC=False,
            outfile=False,
            pmod=None,
            bprp_ex=None
        )
        
        print(f"DR2 result: {result_dr2}")
        print(f"Result type: {type(result_dr2)}")
        
        if hasattr(result_dr2, '__len__'):
            print(f"Result length: {len(result_dr2)}")
        
    except Exception as e:
        print(f"Error with DR2: {e}")

if __name__ == "__main__":
    test_colte_function()
