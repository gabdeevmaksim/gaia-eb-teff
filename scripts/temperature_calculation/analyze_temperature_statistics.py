#!/usr/bin/env python3
"""
Temperature Calculation Statistics Analysis

This script analyzes the temperature calculation statistics comparing original data
with calculated temperatures, including analysis of default vs original parameters.
"""

import polars as pl
import numpy as np
from pathlib import Path
import time
from typing import Dict, Tuple

def load_data() -> Tuple[pl.DataFrame, pl.DataFrame]:
    """Load the merged table and temperature results with Polars for fast processing."""
    print("Loading data with Polars...")
    start_time = time.time()

    # Load merged table (original data)
    merged_df = pl.read_csv('data/processed/merged_table.csv')
    print(f"Loaded merged table: {len(merged_df):,} rows")

    # Load temperature results
    temp_df = pl.read_csv('data/processed/temperature_results_t_bprp.csv')
    print(f"Loaded temperature results: {len(temp_df):,} rows")

    load_time = time.time() - start_time
    print(f"Data loading completed in {load_time:.2f} seconds\n")

    return merged_df, temp_df

def analyze_original_vs_default_parameters(merged_df: pl.DataFrame) -> Dict:
    """Analyze usage of original vs default parameters."""
    print("=== ORIGINAL vs DEFAULT PARAMETERS ANALYSIS ===")

    # Count objects with original vs default parameters
    original_params = merged_df.filter(
        (pl.col('has_logg') == True) & (pl.col('has_mh') == True)
    )

    default_logg_only = merged_df.filter(
        (pl.col('has_logg') == False) & (pl.col('has_mh') == True)
    )

    default_mh_only = merged_df.filter(
        (pl.col('has_logg') == True) & (pl.col('has_mh') == False)
    )

    default_both = merged_df.filter(
        (pl.col('has_logg') == False) & (pl.col('has_mh') == False)
    )

    stats = {
        'total_objects': len(merged_df),
        'original_params': len(original_params),
        'default_logg_only': len(default_logg_only),
        'default_mh_only': len(default_mh_only),
        'default_both': len(default_both),
        'any_defaults': len(default_logg_only) + len(default_mh_only) + len(default_both)
    }

    # Check original temperatures
    original_with_teff = merged_df.filter(
        pl.col('teff_gaia').is_not_null()
    )

    original_params_with_teff = original_params.filter(
        pl.col('teff_gaia').is_not_null()
    )

    default_with_teff = merged_df.filter(
        ((pl.col('has_logg') == False) | (pl.col('has_mh') == False)) &
        pl.col('teff_gaia').is_not_null()
    )

    stats.update({
        'total_with_original_teff': len(original_with_teff),
        'original_params_with_teff': len(original_params_with_teff),
        'default_params_with_teff': len(default_with_teff)
    })

    print(f"Total objects: {stats['total_objects']:,}")
    print(f"Objects with original logg AND feh: {stats['original_params']:,} ({stats['original_params']/stats['total_objects']*100:.1f}%)")
    print(f"Objects with default logg only: {stats['default_logg_only']:,}")
    print(f"Objects with default feh only: {stats['default_mh_only']:,}")
    print(f"Objects with default logg AND feh: {stats['default_both']:,}")
    print(f"Total objects using ANY defaults: {stats['any_defaults']:,} ({stats['any_defaults']/stats['total_objects']*100:.1f}%)")
    print()
    print(f"Objects with original Gaia Teff: {stats['total_with_original_teff']:,} ({stats['total_with_original_teff']/stats['total_objects']*100:.1f}%)")
    print(f"  - With original logg+feh: {stats['original_params_with_teff']:,} ({stats['original_params_with_teff']/stats['original_params']*100:.1f}% of orig params)")
    print(f"  - With default parameters: {stats['default_params_with_teff']:,}")
    print()

    return stats

def analyze_colte_restrictions(merged_df: pl.DataFrame) -> Dict:
    """Analyze how many objects fail each COLTE restriction."""
    print("=== COLTE ALGORITHM RESTRICTIONS ANALYSIS ===")

    total = len(merged_df)

    # Define COLTE restrictions based on colte_new.py
    restrictions = {}

    # Basic photometry requirements
    restrictions['finite_bp'] = merged_df.filter(pl.col('bp').is_finite()).height
    restrictions['finite_rp'] = merged_df.filter(pl.col('rp').is_finite()).height
    restrictions['bp_ge_5'] = merged_df.filter(pl.col('bp') >= 5).height
    restrictions['rp_ge_5'] = merged_df.filter(pl.col('rp') >= 5).height

    # E(B-V) requirements
    restrictions['finite_ebv_sandf'] = merged_df.filter(pl.col('ebv_sandf').is_finite()).height
    restrictions['ebv_sandf_ge_0'] = merged_df.filter(pl.col('ebv_sandf') >= 0).height

    # Surface gravity requirements (using the logg values that would be used in calculation)
    # For objects with original data, use logg_gaia; for others, use defaults
    logg_to_use = pl.when(pl.col('has_logg')).then(pl.col('logg_gaia')).otherwise(4.0)
    merged_with_logg = merged_df.with_columns(logg_to_use.alias('logg_used'))

    restrictions['finite_logg'] = merged_with_logg.filter(pl.col('logg_used').is_finite()).height
    restrictions['logg_ge_0'] = merged_with_logg.filter(pl.col('logg_used') >= 0).height
    restrictions['logg_le_5'] = merged_with_logg.filter(pl.col('logg_used') <= 5).height

    # Metallicity requirements
    feh_to_use = pl.when(pl.col('has_mh')).then(pl.col('mh_gaia')).otherwise(0.0)
    merged_with_feh = merged_df.with_columns(feh_to_use.alias('feh_used'))

    restrictions['finite_feh'] = merged_with_feh.filter(pl.col('feh_used').is_finite()).height
    restrictions['feh_ge_minus8'] = merged_with_feh.filter(pl.col('feh_used') >= -8).height
    restrictions['feh_le_0p6'] = merged_with_feh.filter(pl.col('feh_used') <= 0.6).height

    # Combined restrictions (all COLTE requirements)
    merged_combined = merged_df.with_columns([
        logg_to_use.alias('logg_used'),
        feh_to_use.alias('feh_used')
    ])

    colte_passed = merged_combined.filter(
        pl.col('bp').is_finite() &
        pl.col('rp').is_finite() &
        (pl.col('bp') >= 5) &
        (pl.col('rp') >= 5) &
        pl.col('ebv_sandf').is_finite() &
        (pl.col('ebv_sandf') >= 0) &
        pl.col('logg_used').is_finite() &
        (pl.col('logg_used') >= 0) &
        (pl.col('logg_used') <= 5) &
        pl.col('feh_used').is_finite() &
        (pl.col('feh_used') >= -8) &
        (pl.col('feh_used') <= 0.6)
    )

    restrictions['all_colte_requirements'] = colte_passed.height

    print(f"Total objects: {total:,}\n")
    print("Objects passing each restriction:")
    print(f"  Finite BP magnitude: {restrictions['finite_bp']:,} ({restrictions['finite_bp']/total*100:.1f}%)")
    print(f"  Finite RP magnitude: {restrictions['finite_rp']:,} ({restrictions['finite_rp']/total*100:.1f}%)")
    print(f"  BP >= 5 mag: {restrictions['bp_ge_5']:,} ({restrictions['bp_ge_5']/total*100:.1f}%)")
    print(f"  RP >= 5 mag: {restrictions['rp_ge_5']:,} ({restrictions['rp_ge_5']/total*100:.1f}%)")
    print(f"  Finite E(B-V): {restrictions['finite_ebv_sandf']:,} ({restrictions['finite_ebv_sandf']/total*100:.1f}%)")
    print(f"  E(B-V) >= 0: {restrictions['ebv_sandf_ge_0']:,} ({restrictions['ebv_sandf_ge_0']/total*100:.1f}%)")
    print(f"  Finite logg: {restrictions['finite_logg']:,} ({restrictions['finite_logg']/total*100:.1f}%)")
    print(f"  0 <= logg <= 5: {restrictions['logg_ge_0']:,} passed >= 0, {restrictions['logg_le_5']:,} passed <= 5")
    print(f"  Finite [Fe/H]: {restrictions['finite_feh']:,} ({restrictions['finite_feh']/total*100:.1f}%)")
    print(f"  -8 <= [Fe/H] <= 0.6: {restrictions['feh_ge_minus8']:,} passed >= -8, {restrictions['feh_le_0p6']:,} passed <= 0.6")
    print()
    print(f"ALL COLTE REQUIREMENTS: {restrictions['all_colte_requirements']:,} ({restrictions['all_colte_requirements']/total*100:.1f}%)")
    print(f"Failed COLTE requirements: {total - restrictions['all_colte_requirements']:,} ({(total - restrictions['all_colte_requirements'])/total*100:.1f}%)")
    print()

    return restrictions

def analyze_temperature_results(merged_df: pl.DataFrame, temp_df: pl.DataFrame) -> Dict:
    """Analyze temperature calculation results."""
    print("=== TEMPERATURE CALCULATION RESULTS ANALYSIS ===")

    # Join the dataframes
    joined_df = merged_df.join(temp_df, on='source_id', how='left')

    # Count objects with calculated temperatures
    has_temp_ebv_sandf = joined_df.filter(pl.col('T_bprp_ebv_sandf').is_not_null())
    has_temp_ebv_sfd = joined_df.filter(pl.col('T_bprp_ebv_sfd').is_not_null())
    has_temp_mean_sandf = joined_df.filter(pl.col('T_bprp_mean_ebv_sandf').is_not_null())
    has_temp_mean_sfd = joined_df.filter(pl.col('T_bprp_mean_ebv_sfd').is_not_null())

    # Objects with ANY calculated temperature
    has_any_temp = joined_df.filter(
        pl.col('T_bprp_ebv_sandf').is_not_null() |
        pl.col('T_bprp_ebv_sfd').is_not_null() |
        pl.col('T_bprp_mean_ebv_sandf').is_not_null() |
        pl.col('T_bprp_mean_ebv_sfd').is_not_null()
    )

    # Objects with ALL calculated temperatures
    has_all_temps = joined_df.filter(
        pl.col('T_bprp_ebv_sandf').is_not_null() &
        pl.col('T_bprp_ebv_sfd').is_not_null() &
        pl.col('T_bprp_mean_ebv_sandf').is_not_null() &
        pl.col('T_bprp_mean_ebv_sfd').is_not_null()
    )

    # Objects with no calculated temperatures
    no_temps = joined_df.filter(
        pl.col('T_bprp_ebv_sandf').is_null() &
        pl.col('T_bprp_ebv_sfd').is_null() &
        pl.col('T_bprp_mean_ebv_sandf').is_null() &
        pl.col('T_bprp_mean_ebv_sfd').is_null()
    )

    total_original = len(merged_df)
    total_calculated = len(temp_df)

    stats = {
        'total_original': total_original,
        'total_calculated': total_calculated,
        'has_temp_ebv_sandf': len(has_temp_ebv_sandf),
        'has_temp_ebv_sfd': len(has_temp_ebv_sfd),
        'has_temp_mean_sandf': len(has_temp_mean_sandf),
        'has_temp_mean_sfd': len(has_temp_mean_sfd),
        'has_any_temp': len(has_any_temp),
        'has_all_temps': len(has_all_temps),
        'no_temps': len(no_temps)
    }

    print(f"Original objects: {total_original:,}")
    print(f"Objects with calculated temperatures: {total_calculated:,}")
    print(f"Coverage: {total_calculated/total_original*100:.1f}%")
    print()
    print("Temperature calculation success by E(B-V) variant:")
    print(f"  T_bprp_ebv_sandf: {stats['has_temp_ebv_sandf']:,} ({stats['has_temp_ebv_sandf']/total_original*100:.1f}%)")
    print(f"  T_bprp_ebv_sfd: {stats['has_temp_ebv_sfd']:,} ({stats['has_temp_ebv_sfd']/total_original*100:.1f}%)")
    print(f"  T_bprp_mean_ebv_sandf: {stats['has_temp_mean_sandf']:,} ({stats['has_temp_mean_sandf']/total_original*100:.1f}%)")
    print(f"  T_bprp_mean_ebv_sfd: {stats['has_temp_mean_sfd']:,} ({stats['has_temp_mean_sfd']/total_original*100:.1f}%)")
    print()
    print(f"Objects with ANY calculated temperature: {stats['has_any_temp']:,} ({stats['has_any_temp']/total_original*100:.1f}%)")
    print(f"Objects with ALL 4 temperatures: {stats['has_all_temps']:,} ({stats['has_all_temps']/total_original*100:.1f}%)")
    print(f"Objects with NO temperatures: {stats['no_temps']:,} ({stats['no_temps']/total_original*100:.1f}%)")
    print()

    return stats, joined_df

def analyze_default_vs_original_success(joined_df: pl.DataFrame) -> Dict:
    """Analyze temperature calculation success for default vs original parameters."""
    print("=== SUCCESS RATES: DEFAULT vs ORIGINAL PARAMETERS ===")

    # Objects with original parameters
    original_params = joined_df.filter(
        (pl.col('has_logg') == True) & (pl.col('has_mh') == True)
    )

    # Objects with any default parameters
    default_params = joined_df.filter(
        (pl.col('has_logg') == False) | (pl.col('has_mh') == False)
    )

    # Success rates for each group
    original_with_temps = original_params.filter(
        pl.col('T_bprp_ebv_sandf').is_not_null()
    )

    default_with_temps = default_params.filter(
        pl.col('T_bprp_ebv_sandf').is_not_null()
    )

    # Original vs calculated temperatures comparison
    original_had_teff = original_params.filter(pl.col('teff_gaia').is_not_null())
    original_had_teff_got_calc = original_had_teff.filter(pl.col('T_bprp_ebv_sandf').is_not_null())

    original_no_teff = original_params.filter(pl.col('teff_gaia').is_null())
    original_no_teff_got_calc = original_no_teff.filter(pl.col('T_bprp_ebv_sandf').is_not_null())

    stats = {
        'original_total': len(original_params),
        'default_total': len(default_params),
        'original_success': len(original_with_temps),
        'default_success': len(default_with_temps),
        'original_had_teff': len(original_had_teff),
        'original_had_teff_got_calc': len(original_had_teff_got_calc),
        'original_no_teff': len(original_no_teff),
        'original_no_teff_got_calc': len(original_no_teff_got_calc)
    }

    print(f"Objects with ORIGINAL logg+feh: {stats['original_total']:,}")
    print(f"  Successfully calculated T_eff: {stats['original_success']:,} ({stats['original_success']/stats['original_total']*100:.1f}%)")
    print()
    print(f"Objects with DEFAULT parameters: {stats['default_total']:,}")
    print(f"  Successfully calculated T_eff: {stats['default_success']:,} ({stats['default_success']/stats['default_total']*100:.1f}%)")
    print()
    print("For objects with ORIGINAL parameters:")
    print(f"  Had original Gaia T_eff: {stats['original_had_teff']:,}")
    print(f"    Also got calculated T_eff: {stats['original_had_teff_got_calc']:,} ({stats['original_had_teff_got_calc']/stats['original_had_teff']*100:.1f}%)")
    print(f"  No original Gaia T_eff: {stats['original_no_teff']:,}")
    print(f"    Got calculated T_eff: {stats['original_no_teff_got_calc']:,} ({stats['original_no_teff_got_calc']/stats['original_no_teff']*100:.1f}%)")
    print()

    return stats

def main():
    """Main analysis function."""
    print("Temperature Calculation Statistics Analysis")
    print("=" * 50)
    print()

    # Load data
    merged_df, temp_df = load_data()

    # Run analyses
    param_stats = analyze_original_vs_default_parameters(merged_df)
    restriction_stats = analyze_colte_restrictions(merged_df)
    temp_stats, joined_df = analyze_temperature_results(merged_df, temp_df)
    success_stats = analyze_default_vs_original_success(joined_df)

    # Summary
    print("=== SUMMARY ===")
    total = param_stats['total_objects']
    calculated = temp_stats['total_calculated']
    with_any_defaults = param_stats['any_defaults']
    default_success = success_stats['default_success']
    original_success = success_stats['original_success']

    print(f"Total objects: {total:,}")
    print(f"Objects using default parameters: {with_any_defaults:,} ({with_any_defaults/total*100:.1f}%)")
    print(f"Temperature calculation coverage: {calculated/total*100:.1f}%")
    print(f"Success rate with original parameters: {original_success/success_stats['original_total']*100:.1f}%")
    print(f"Success rate with default parameters: {default_success/with_any_defaults*100:.1f}%")
    print(f"Objects passing all COLTE requirements: {restriction_stats['all_colte_requirements']/total*100:.1f}%")

if __name__ == "__main__":
    main()