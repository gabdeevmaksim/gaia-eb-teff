#!/usr/bin/env python3
"""
Test the temperature calculation with a small batch.
"""

import pandas as pd
import numpy as np
from colte_new import colte_new
import os
import time

def calculate_t_bprp_single(sid, logg, feh, gg, bp, rp, ebv):
    """Calculate T_bprp for a single object."""
    try:
        # Create temporary file
        temp_file = f"temp_colte_{sid}_{int(time.time())}.csv"
        
        # Call colte_new with only Gaia data
        result = colte_new(
            sid=sid,
            logg=logg,
            feh=feh,
            gg=gg,
            bp=bp,
            rp=rp,
            j2=None,  # No infrared data
            h2=None,
            k2=None,
            ebv=ebv,
            DR3=True,
            outfile=temp_file
        )
        
        # Read the result file
        if os.path.exists(temp_file):
            with open(temp_file, 'r') as f:
                lines = f.readlines()
                if len(lines) > 1:
                    data_line = lines[1].strip()
                    parts = data_line.split(',')
                    if len(parts) >= 5:
                        t_bprp = parts[4]  # T_bprp is the 5th column
                        try:
                            t_bprp_val = float(t_bprp)
                            os.remove(temp_file)
                            return t_bprp_val
                        except ValueError:
                            os.remove(temp_file)
                            return None
            os.remove(temp_file)
        
        return None
        
    except Exception as e:
        print(f"Error calculating T_bprp for {sid}: {e}")
        return None

def test_small_batch():
    """Test with a small batch of objects."""
    print("Loading merged table...")
    merged_df = pd.read_csv('data/processed/merged_table.csv')
    print(f"Loaded {len(merged_df):,} objects")
    
    # Take first 5 objects for testing
    test_df = merged_df.head(5).copy()
    print(f"\nTesting with {len(test_df)} objects:")
    
    ebv_variants = ['ebv_sandf', 'ebv_sfd', 'mean_ebv_sandf', 'mean_ebv_sfd']
    
    for idx, row in test_df.iterrows():
        source_id = row['source_id']
        print(f"\n--- Object {idx + 1}: {source_id} ---")
        
        # Determine logg and feh values
        if pd.notna(row['logg_gaia']) and pd.notna(row['mh_gaia']):
            logg = row['logg_gaia']
            feh = row['mh_gaia']
            data_type = 'original'
        else:
            logg = 4.0
            feh = 0.0
            data_type = 'default'
        
        print(f"  logg: {logg}, feh: {feh} ({data_type})")
        print(f"  g: {row['g']}, bp: {row['bp']}, rp: {row['rp']}")
        
        # Calculate temperatures for each E(B-V) variant
        temperatures = {}
        for ebv_var in ebv_variants:
            ebv_value = row[ebv_var]
            print(f"  {ebv_var}: {ebv_value:.4f}")
            
            if pd.isna(ebv_value) or ebv_value < 0:
                temperatures[ebv_var] = None
                print(f"    -> T_bprp: None (invalid E(B-V))")
                continue
            
            t_bprp = calculate_t_bprp_single(
                source_id, logg, feh, row['g'], row['bp'], row['rp'], ebv_value
            )
            temperatures[ebv_var] = t_bprp
            print(f"    -> T_bprp: {t_bprp}")
        
        print(f"  Final temperatures: {temperatures}")

if __name__ == "__main__":
    test_small_batch()
