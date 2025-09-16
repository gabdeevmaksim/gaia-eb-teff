#!/usr/bin/env python3
"""
Analyze why objects are failing colte quality cuts.
"""

import pandas as pd
import numpy as np

def analyze_quality_cuts():
    """Analyze the data to see which quality cuts are failing."""
    
    print("Loading merged table...")
    merged_df = pd.read_csv('data/processed/merged_table.csv')
    print(f"Loaded {len(merged_df):,} objects")
    
    # Take a sample of 1000 objects for analysis
    sample_df = merged_df.head(1000).copy()
    print(f"\nAnalyzing sample of {len(sample_df)} objects...")
    
    # Check each quality cut
    print("\n=== QUALITY CUT ANALYSIS ===")
    
    # 1. BP and RP magnitudes >= 5
    bp_valid = sample_df['bp'] >= 5
    rp_valid = sample_df['rp'] >= 5
    bp_rp_valid = bp_valid & rp_valid
    print(f"1. BP >= 5: {bp_valid.sum()}/{len(sample_df)} ({bp_valid.mean()*100:.1f}%)")
    print(f"   RP >= 5: {rp_valid.sum()}/{len(sample_df)} ({rp_valid.mean()*100:.1f}%)")
    print(f"   Both BP and RP >= 5: {bp_rp_valid.sum()}/{len(sample_df)} ({bp_rp_valid.mean()*100:.1f}%)")
    
    # 2. E(B-V) >= 0
    ebv_valid = sample_df['ebv_sandf'] >= 0
    print(f"2. E(B-V) >= 0: {ebv_valid.sum()}/{len(sample_df)} ({ebv_valid.mean()*100:.1f}%)")
    
    # 3. logg between 0 and 5
    logg_valid = (sample_df['logg_gaia'] >= 0) & (sample_df['logg_gaia'] <= 5)
    logg_valid_default = (sample_df['logg_default_4'] >= 0) & (sample_df['logg_default_4'] <= 5)
    print(f"3. logg_gaia between 0-5: {logg_valid.sum()}/{len(sample_df)} ({logg_valid.mean()*100:.1f}%)")
    print(f"   logg_default_4 between 0-5: {logg_valid_default.sum()}/{len(sample_df)} ({logg_valid_default.mean()*100:.1f}%)")
    
    # 4. feh between -8 and 0.6
    feh_valid = (sample_df['mh_gaia'] >= -8) & (sample_df['mh_gaia'] <= 0.6)
    feh_valid_default = (sample_df['feh_default'] >= -8) & (sample_df['feh_default'] <= 0.6)
    print(f"4. mh_gaia between -8 and 0.6: {feh_valid.sum()}/{len(sample_df)} ({feh_valid.mean()*100:.1f}%)")
    print(f"   feh_default between -8 and 0.6: {feh_valid_default.sum()}/{len(sample_df)} ({feh_valid_default.mean()*100:.1f}%)")
    
    # 5. All cuts combined
    all_cuts_valid = bp_rp_valid & ebv_valid & logg_valid & feh_valid
    all_cuts_valid_default = bp_rp_valid & ebv_valid & logg_valid_default & feh_valid_default
    print(f"5. All cuts (original data): {all_cuts_valid.sum()}/{len(sample_df)} ({all_cuts_valid.mean()*100:.1f}%)")
    print(f"   All cuts (default data): {all_cuts_valid_default.sum()}/{len(sample_df)} ({all_cuts_valid_default.mean()*100:.1f}%)")
    
    # Show some statistics
    print(f"\n=== DATA STATISTICS ===")
    print(f"BP magnitude range: {sample_df['bp'].min():.2f} to {sample_df['bp'].max():.2f}")
    print(f"RP magnitude range: {sample_df['rp'].min():.2f} to {sample_df['rp'].max():.2f}")
    print(f"E(B-V) range: {sample_df['ebv_sandf'].min():.4f} to {sample_df['ebv_sandf'].max():.4f}")
    print(f"logg_gaia range: {sample_df['logg_gaia'].min():.2f} to {sample_df['logg_gaia'].max():.2f}")
    print(f"mh_gaia range: {sample_df['mh_gaia'].min():.2f} to {sample_df['mh_gaia'].max():.2f}")
    
    # Show objects that pass all cuts
    passing_objects = sample_df[all_cuts_valid_default]
    print(f"\n=== OBJECTS PASSING ALL CUTS (with default values) ===")
    print(f"Count: {len(passing_objects)}")
    if len(passing_objects) > 0:
        print("Sample objects:")
        for idx, row in passing_objects.head(5).iterrows():
            print(f"  {row['source_id']}: bp={row['bp']:.2f}, rp={row['rp']:.2f}, ebv={row['ebv_sandf']:.4f}")

if __name__ == "__main__":
    analyze_quality_cuts()

