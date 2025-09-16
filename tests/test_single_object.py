#!/usr/bin/env python3
"""
Test colte with single objects from the original table.
"""

import pandas as pd
import numpy as np
from astropy.table import Table
from colte import colte

def test_single_objects():
    """Test colte with one object with original data and one with default data."""
    
    # Load the merged table
    print("Loading merged table...")
    merged_df = pd.read_csv('data/processed/merged_table.csv')
    print(f"Loaded {len(merged_df):,} objects")
    
    # Find an object with original logg and feh data
    has_orig_data = merged_df['has_logg'] & merged_df['has_mh']
    orig_objects = merged_df[has_orig_data]
    
    print(f"\nObjects with original data: {len(orig_objects):,}")
    
    if len(orig_objects) > 0:
        # Test with first object that has original data
        obj_orig = orig_objects.iloc[0]
        print(f"\n=== Testing object with ORIGINAL data ===")
        print(f"Source ID: {obj_orig['source_id']}")
        print(f"logg_gaia: {obj_orig['logg_gaia']}")
        print(f"mh_gaia: {obj_orig['mh_gaia']}")
        print(f"g: {obj_orig['g']}")
        print(f"bp: {obj_orig['bp']}")
        print(f"rp: {obj_orig['rp']}")
        
        # Test with all 4 E(B-V) values
        ebv_variants = ['ebv_sandf', 'ebv_sfd', 'mean_ebv_sandf', 'mean_ebv_sfd']
        
        for ebv_var in ebv_variants:
            ebv_value = obj_orig[ebv_var]
            print(f"\n--- Testing with {ebv_var} = {ebv_value:.4f} ---")
            
            try:
                # Prepare data for colte
                sid = np.array([obj_orig['source_id']], dtype=int)
                logg = np.array([obj_orig['logg_gaia']], dtype=float)
                feh = np.array([obj_orig['mh_gaia']], dtype=float)
                gg = np.array([obj_orig['g']], dtype=float)
                bp = np.array([obj_orig['bp']], dtype=float)
                rp = np.array([obj_orig['rp']], dtype=float)
                j2 = np.array([0.0], dtype=float)  # Placeholder
                h2 = np.array([0.0], dtype=float)  # Placeholder
                k2 = np.array([0.0], dtype=float)  # Placeholder
                ebv = np.array([ebv_value], dtype=float)
                
                # Call colte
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
                    outfile=f'test_orig_{ebv_var}.csv',
                    pmod=np.zeros(len(sid)),
                    bprp_ex=None
                )
                
                print(f"  Success! Check test_orig_{ebv_var}.csv for results")
                
            except Exception as e:
                print(f"  Error: {e}")
    
    # Find an object without original logg and feh data
    no_orig_data = ~has_orig_data
    default_objects = merged_df[no_orig_data]
    
    print(f"\nObjects without original data: {len(default_objects):,}")
    
    if len(default_objects) > 0:
        # Test with first object that doesn't have original data
        obj_default = default_objects.iloc[0]
        print(f"\n=== Testing object with DEFAULT data ===")
        print(f"Source ID: {obj_default['source_id']}")
        print(f"logg_gaia: {obj_default['logg_gaia']} (will use 4.0)")
        print(f"mh_gaia: {obj_default['mh_gaia']} (will use 0.0)")
        print(f"g: {obj_default['g']}")
        print(f"bp: {obj_default['bp']}")
        print(f"rp: {obj_default['rp']}")
        
        # Test with all 4 E(B-V) values using default parameters
        for ebv_var in ebv_variants:
            ebv_value = obj_default[ebv_var]
            print(f"\n--- Testing with {ebv_var} = {ebv_value:.4f} (default logg=4.0, feh=0.0) ---")
            
            try:
                # Prepare data for colte with default values
                sid = np.array([obj_default['source_id']], dtype=int)
                logg = np.array([4.0], dtype=float)  # Default value
                feh = np.array([0.0], dtype=float)   # Default value
                gg = np.array([obj_default['g']], dtype=float)
                bp = np.array([obj_default['bp']], dtype=float)
                rp = np.array([obj_default['rp']], dtype=float)
                j2 = np.array([0.0], dtype=float)  # Placeholder
                h2 = np.array([0.0], dtype=float)  # Placeholder
                k2 = np.array([0.0], dtype=float)  # Placeholder
                ebv = np.array([ebv_value], dtype=float)
                
                # Call colte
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
                    outfile=f'test_default_{ebv_var}.csv',
                    pmod=np.zeros(len(sid)),
                    bprp_ex=None
                )
                
                print(f"  Success! Check test_default_{ebv_var}.csv for results")
                
            except Exception as e:
                print(f"  Error: {e}")

if __name__ == "__main__":
    test_single_objects()

