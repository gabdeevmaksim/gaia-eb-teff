#!/usr/bin/env python3
"""
Debug a single object to understand why colte is failing.
"""

import pandas as pd
import numpy as np
from colte import colte
import os

def test_single_object():
    """Test a single object with detailed debugging."""
    
    # Load the data
    merged_df = pd.read_csv('data/processed/merged_table.csv')
    row = merged_df.iloc[1]  # Second object that's failing
    
    print("=== OBJECT DETAILS ===")
    print(f"Source ID: {row['source_id']}")
    print(f"logg_gaia: {row['logg_gaia']}")
    print(f"mh_gaia: {row['mh_gaia']}")
    print(f"g: {row['g']}")
    print(f"bp: {row['bp']}")
    print(f"rp: {row['rp']}")
    print(f"ebv_sandf: {row['ebv_sandf']}")
    
    # Prepare arrays
    sid_arr = np.array([row['source_id']], dtype=int)
    logg_arr = np.array([row['logg_gaia']], dtype=float)
    feh_arr = np.array([row['mh_gaia']], dtype=float)
    gg_arr = np.array([row['g']], dtype=float)
    bp_arr = np.array([row['bp']], dtype=float)
    rp_arr = np.array([row['rp']], dtype=float)
    j2_arr = np.array([0.0], dtype=float)
    h2_arr = np.array([0.0], dtype=float)
    k2_arr = np.array([0.0], dtype=float)
    ebv_arr = np.array([row['ebv_sandf']], dtype=float)
    
    print(f"\n=== ARRAY VALUES ===")
    print(f"sid: {sid_arr}")
    print(f"logg: {logg_arr}")
    print(f"feh: {feh_arr}")
    print(f"gg: {gg_arr}")
    print(f"bp: {bp_arr}")
    print(f"rp: {rp_arr}")
    print(f"ebv: {ebv_arr}")
    
    # Check quality cuts manually
    print(f"\n=== QUALITY CUTS ===")
    print(f"bp >= 5: {bp_arr[0] >= 5}")
    print(f"rp >= 5: {rp_arr[0] >= 5}")
    print(f"logg 0-5: {0 <= logg_arr[0] <= 5}")
    print(f"feh -8 to 0.6: {-8 <= feh_arr[0] <= 0.6}")
    print(f"ebv >= 0: {ebv_arr[0] >= 0}")
    print(f"All finite: {np.isfinite(bp_arr[0]) and np.isfinite(rp_arr[0]) and np.isfinite(logg_arr[0]) and np.isfinite(feh_arr[0]) and np.isfinite(ebv_arr[0])}")
    
    # Call colte
    temp_file = f"debug_single_{row['source_id']}.csv"
    print(f"\n=== CALLING COLTE ===")
    
    try:
        result = colte(
            sid=sid_arr,
            logg=logg_arr,
            feh=feh_arr,
            gg=gg_arr,
            bp=bp_arr,
            rp=rp_arr,
            j2=j2_arr,
            h2=h2_arr,
            k2=k2_arr,
            ebv=ebv_arr,
            DR3=True,
            MC=False,
            outfile=temp_file,
            pmod=np.zeros(len(sid_arr)),
            bprp_ex=None
        )
        
        print(f"Colte returned: {result}")
        
        if os.path.exists(temp_file):
            with open(temp_file, 'r') as f:
                content = f.read()
                print(f"\n=== COLTE OUTPUT ===")
                print(content)
            os.remove(temp_file)
        else:
            print("No output file created")
            
    except Exception as e:
        print(f"Error calling colte: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_single_object()

