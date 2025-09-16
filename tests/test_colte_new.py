#!/usr/bin/env python3
"""
Test the new colte_new function.
"""

import pandas as pd
import numpy as np
from colte_new import colte_new

def test_colte_new():
    """Test the new colte function with our test objects."""
    
    print("Loading merged table...")
    merged_df = pd.read_csv('data/processed/merged_table.csv')
    
    # Test a few specific cases
    test_cases = [
        {"idx": 0, "desc": "First object (default values)"},
        {"idx": 1, "desc": "Second object (original values)"},
        {"idx": 2, "desc": "Third object (original values)"},
    ]
    
    for case in test_cases:
        idx = case["idx"]
        desc = case["desc"]
        row = merged_df.iloc[idx]
        
        print(f"\n=== {desc} ===")
        print(f"Source ID: {row['source_id']}")
        print(f"logg_gaia: {row['logg_gaia']}")
        print(f"mh_gaia: {row['mh_gaia']}")
        print(f"g: {row['g']}")
        print(f"bp: {row['bp']}")
        print(f"rp: {row['rp']}")
        print(f"ebv_sandf: {row['ebv_sandf']}")
        
        # Determine parameters
        if pd.notna(row['logg_gaia']) and pd.notna(row['mh_gaia']):
            logg = row['logg_gaia']
            feh = row['mh_gaia']
            data_type = 'original'
        else:
            logg = 4.0
            feh = 0.0
            data_type = 'default'
        
        print(f"Using: logg={logg}, feh={feh} ({data_type})")
        
        # Test colte_new with only Gaia data
        try:
            result = colte_new(
                sid=row['source_id'],
                logg=logg,
                feh=feh,
                gg=row['g'],
                bp=row['bp'],
                rp=row['rp'],
                j2=None,  # No infrared data
                h2=None,
                k2=None,
                ebv=row['ebv_sandf'],
                DR3=True,
                outfile=f'test_new_{row["source_id"]}.csv'
            )
            
            print(f"Colte_new returned: {result}")
            
            if result:
                print("SUCCESS! Temperature calculated")
                # Read the result file
                with open(f'test_new_{row["source_id"]}.csv', 'r') as f:
                    content = f.read()
                    print("Output:")
                    print(content)
            else:
                print("FAILED: No temperature calculated")
                
        except Exception as e:
            print(f"Error calling colte_new: {e}")
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    test_colte_new()

