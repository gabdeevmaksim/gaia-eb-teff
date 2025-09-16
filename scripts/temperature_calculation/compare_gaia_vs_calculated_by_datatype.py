#!/usr/bin/env python3
"""
Temperature Comparison: Gaia vs Calculated (by Data Type)

This script compares original Gaia temperatures with calculated COLTE temperatures,
separating objects by whether they used original Gaia parameters (logg+feh) or defaults.
Creates separate plots and linear fits for each group.
"""

import polars as pl
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from scipy import stats
from scipy.optimize import curve_fit
from pathlib import Path
import time

def load_data_for_comparison() -> pl.DataFrame:
    """Load and merge data for temperature comparison."""
    print("Loading data for temperature comparison...")
    start_time = time.time()

    # Load merged table (original data with Gaia temperatures)
    merged_df = pl.read_csv('data/processed/merged_table.csv')
    print(f"Loaded merged table: {len(merged_df):,} rows")

    # Load temperature results
    temp_df = pl.read_csv('data/processed/temperature_results_t_bprp.csv')
    print(f"Loaded temperature results: {len(temp_df):,} rows")

    # Join the dataframes
    joined_df = merged_df.join(temp_df, on='source_id', how='inner')
    print(f"Joined data: {len(joined_df):,} rows")

    # Filter for objects with original Gaia temperatures AND calculated temperatures
    comparison_df = joined_df.filter(
        pl.col('teff_gaia').is_not_null() &
        pl.col('T_bprp_mean_ebv_sandf').is_not_null() &
        pl.col('T_bprp_mean_ebv_sfd').is_not_null()
    )

    load_time = time.time() - start_time
    print(f"Objects with both Gaia and calculated temperatures: {len(comparison_df):,}")

    # Count by data type
    original_count = comparison_df.filter(pl.col('data_type') == 'original').height
    default_count = comparison_df.filter(pl.col('data_type') == 'default').height

    print(f"  - Using original logg+feh: {original_count:,}")
    print(f"  - Using default logg+feh: {default_count:,}")
    print(f"Data loading completed in {load_time:.2f} seconds\n")

    return comparison_df

def linear_fit(x, a, b):
    """Linear function for fitting: y = a*x + b"""
    return a * x + b

def calculate_statistics(x, y, fit_params):
    """Calculate correlation and fit statistics."""
    # Correlation coefficient
    r, p_value = stats.pearsonr(x, y)

    # R-squared
    y_pred = linear_fit(x, *fit_params)
    ss_res = np.sum((y - y_pred) ** 2)
    ss_tot = np.sum((y - np.mean(y)) ** 2)
    r_squared = 1 - (ss_res / ss_tot)

    # RMS residual
    residuals = y - y_pred
    rms = np.sqrt(np.mean(residuals**2))

    # Standard deviation of residuals
    std_residuals = np.std(residuals)

    return {
        'correlation': r,
        'p_value': p_value,
        'r_squared': r_squared,
        'rms': rms,
        'std_residuals': std_residuals,
        'slope': fit_params[0],
        'intercept': fit_params[1],
        'residuals': residuals,
        'y_pred': y_pred
    }

def create_simple_comparison_plot_original_only(original_df: pl.DataFrame, output_dir: str = "data/processed"):
    """Create comparison plot for original data only (when no default data has Gaia temperatures)."""
    print("Creating simplified comparison plot for original parameters only...")

    # Convert to numpy arrays
    teff_gaia_orig = original_df['teff_gaia'].to_numpy()
    t_sandf_orig = original_df['T_bprp_mean_ebv_sandf'].to_numpy()
    t_sfd_orig = original_df['T_bprp_mean_ebv_sfd'].to_numpy()

    # Filter outliers
    def filter_outliers(t_gaia, t_calc, min_temp=2500, max_temp=50000):
        """Filter out extreme outliers"""
        valid = (t_gaia >= min_temp) & (t_gaia <= max_temp) & \
                (t_calc >= min_temp) & (t_calc <= max_temp) & \
                np.isfinite(t_gaia) & np.isfinite(t_calc)
        return valid

    valid_sandf = filter_outliers(teff_gaia_orig, t_sandf_orig)
    valid_sfd = filter_outliers(teff_gaia_orig, t_sfd_orig)

    teff_sandf_clean = teff_gaia_orig[valid_sandf]
    t_sandf_clean = t_sandf_orig[valid_sandf]
    teff_sfd_clean = teff_gaia_orig[valid_sfd]
    t_sfd_clean = t_sfd_orig[valid_sfd]

    print(f"After filtering outliers:")
    print(f"  SandF: {len(teff_sandf_clean):,} objects")
    print(f"  SFD: {len(teff_sfd_clean):,} objects")

    # Fit linear models
    print("\nCalculating linear fits...")
    popt_sandf, _ = curve_fit(linear_fit, teff_sandf_clean, t_sandf_clean)
    popt_sfd, _ = curve_fit(linear_fit, teff_sfd_clean, t_sfd_clean)

    # Calculate statistics
    stats_sandf = calculate_statistics(teff_sandf_clean, t_sandf_clean, popt_sandf)
    stats_sfd = calculate_statistics(teff_sfd_clean, t_sfd_clean, popt_sfd)

    print(f"SandF: T_calc = {stats_sandf['slope']:.3f} * T_gaia + {stats_sandf['intercept']:.1f}")
    print(f"  R² = {stats_sandf['r_squared']:.4f}, RMS = {stats_sandf['rms']:.1f} K")
    print(f"SFD: T_calc = {stats_sfd['slope']:.3f} * T_gaia + {stats_sfd['intercept']:.1f}")
    print(f"  R² = {stats_sfd['r_squared']:.4f}, RMS = {stats_sfd['rms']:.1f} K")

    # Create plot
    fig, axes = plt.subplots(2, 2, figsize=(16, 12))
    fig.suptitle('Gaia vs Calculated T_eff (Original Parameters Only)', fontsize=16)

    color_orig = '#2E86AB'  # Blue

    # Temperature range
    all_temps = np.concatenate([teff_sandf_clean, t_sandf_clean])
    temp_min = np.percentile(all_temps, 1)
    temp_max = np.percentile(all_temps, 99)
    temp_range = np.linspace(temp_min, temp_max, 100)

    # SandF correlation plot
    axes[0,0].scatter(teff_sandf_clean, t_sandf_clean, alpha=0.3, s=1, color=color_orig, rasterized=True)
    fit_line = linear_fit(temp_range, *popt_sandf)
    axes[0,0].plot(temp_range, fit_line, 'r-', linewidth=2,
                   label=f'Fit: y = {stats_sandf["slope"]:.3f}x + {stats_sandf["intercept"]:.0f}')
    axes[0,0].plot([temp_min, temp_max], [temp_min, temp_max], 'k--', alpha=0.5, linewidth=1, label='1:1 line')
    axes[0,0].set_xlabel('Gaia T_eff (K)')
    axes[0,0].set_ylabel('Calculated T_eff (SandF) (K)')
    axes[0,0].set_title(f'SandF: R² = {stats_sandf["r_squared"]:.4f}, N = {len(teff_sandf_clean):,}')
    axes[0,0].legend()
    axes[0,0].grid(True, alpha=0.3)
    axes[0,0].set_xlim(temp_min, temp_max)
    axes[0,0].set_ylim(temp_min, temp_max)

    # SandF residuals
    axes[0,1].scatter(teff_sandf_clean, stats_sandf['residuals'], alpha=0.3, s=1, color=color_orig, rasterized=True)
    axes[0,1].axhline(y=0, color='k', linestyle='-', alpha=0.5)
    axes[0,1].axhline(y=stats_sandf['std_residuals'], color='r', linestyle='--', alpha=0.7,
                      label=f'±1σ = ±{stats_sandf["std_residuals"]:.0f} K')
    axes[0,1].axhline(y=-stats_sandf['std_residuals'], color='r', linestyle='--', alpha=0.7)
    axes[0,1].set_xlabel('Gaia T_eff (K)')
    axes[0,1].set_ylabel('Residuals (K)')
    axes[0,1].set_title(f'SandF Residuals (Std = {stats_sandf["std_residuals"]:.0f} K)')
    axes[0,1].legend()
    axes[0,1].grid(True, alpha=0.3)

    # SFD correlation plot
    axes[1,0].scatter(teff_sfd_clean, t_sfd_clean, alpha=0.3, s=1, color=color_orig, rasterized=True)
    fit_line_sfd = linear_fit(temp_range, *popt_sfd)
    axes[1,0].plot(temp_range, fit_line_sfd, 'r-', linewidth=2,
                   label=f'Fit: y = {stats_sfd["slope"]:.3f}x + {stats_sfd["intercept"]:.0f}')
    axes[1,0].plot([temp_min, temp_max], [temp_min, temp_max], 'k--', alpha=0.5, linewidth=1, label='1:1 line')
    axes[1,0].set_xlabel('Gaia T_eff (K)')
    axes[1,0].set_ylabel('Calculated T_eff (SFD) (K)')
    axes[1,0].set_title(f'SFD: R² = {stats_sfd["r_squared"]:.4f}, N = {len(teff_sfd_clean):,}')
    axes[1,0].legend()
    axes[1,0].grid(True, alpha=0.3)
    axes[1,0].set_xlim(temp_min, temp_max)
    axes[1,0].set_ylim(temp_min, temp_max)

    # SFD residuals
    axes[1,1].scatter(teff_sfd_clean, stats_sfd['residuals'], alpha=0.3, s=1, color=color_orig, rasterized=True)
    axes[1,1].axhline(y=0, color='k', linestyle='-', alpha=0.5)
    axes[1,1].axhline(y=stats_sfd['std_residuals'], color='r', linestyle='--', alpha=0.7,
                      label=f'±1σ = ±{stats_sfd["std_residuals"]:.0f} K')
    axes[1,1].axhline(y=-stats_sfd['std_residuals'], color='r', linestyle='--', alpha=0.7)
    axes[1,1].set_xlabel('Gaia T_eff (K)')
    axes[1,1].set_ylabel('Residuals (K)')
    axes[1,1].set_title(f'SFD Residuals (Std = {stats_sfd["std_residuals"]:.0f} K)')
    axes[1,1].legend()
    axes[1,1].grid(True, alpha=0.3)

    plt.tight_layout()

    # Save plots
    output_path = Path(output_dir) / "temperature_comparison_gaia_vs_calculated_original_only.png"
    plt.savefig(output_path, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"\nPlot saved to: {output_path}")

    output_path_pdf = Path(output_dir) / "temperature_comparison_gaia_vs_calculated_original_only.pdf"
    plt.savefig(output_path_pdf, bbox_inches='tight', facecolor='white')
    print(f"PDF saved to: {output_path_pdf}")

    plt.show()

    return {
        'sandf': stats_sandf,
        'sfd': stats_sfd,
        'n_objects': len(teff_sandf_clean)
    }

def create_comparison_plot(comparison_df: pl.DataFrame, output_dir: str = "data/processed"):
    """Create comparison plots separated by data type (original vs default parameters)."""
    print("Creating temperature comparison plots by data type...")

    # Split data by data type
    original_df = comparison_df.filter(pl.col('data_type') == 'original')
    default_df = comparison_df.filter(pl.col('data_type') == 'default')

    print(f"Objects using original parameters: {len(original_df):,}")
    print(f"Objects using default parameters: {len(default_df):,}")

    # Convert to numpy arrays
    # Original data
    teff_gaia_orig = original_df['teff_gaia'].to_numpy()
    t_sandf_orig = original_df['T_bprp_mean_ebv_sandf'].to_numpy()
    t_sfd_orig = original_df['T_bprp_mean_ebv_sfd'].to_numpy()

    print(f"\nTemperature ranges:")
    print(f"  Original Gaia T_eff: {np.min(teff_gaia_orig):.0f} - {np.max(teff_gaia_orig):.0f} K")
    print(f"  Calculated (Original, SandF): {np.min(t_sandf_orig):.0f} - {np.max(t_sandf_orig):.0f} K")

    if len(default_df) == 0:
        print("  No objects with default parameters have Gaia temperatures!")
        print("  This is expected - objects with Gaia T_eff likely also have Gaia logg+[Fe/H]")
        # Create a simple comparison plot for original data only
        return create_simple_comparison_plot_original_only(original_df, output_dir)

    # Default data (only if we have any)
    teff_gaia_def = default_df['teff_gaia'].to_numpy()
    t_sandf_def = default_df['T_bprp_mean_ebv_sandf'].to_numpy()
    t_sfd_def = default_df['T_bprp_mean_ebv_sfd'].to_numpy()
    print(f"  Calculated (Default, SandF): {np.min(t_sandf_def):.0f} - {np.max(t_sandf_def):.0f} K")

    # Remove outliers (keep temperatures within reasonable range)
    def filter_outliers(t_gaia, t_calc, min_temp=2500, max_temp=50000):
        """Filter out extreme outliers"""
        valid = (t_gaia >= min_temp) & (t_gaia <= max_temp) & \
                (t_calc >= min_temp) & (t_calc <= max_temp) & \
                np.isfinite(t_gaia) & np.isfinite(t_calc)
        return valid

    # Filter original data
    valid_orig_sandf = filter_outliers(teff_gaia_orig, t_sandf_orig)
    valid_orig_sfd = filter_outliers(teff_gaia_orig, t_sfd_orig)

    teff_orig_sandf_clean = teff_gaia_orig[valid_orig_sandf]
    t_sandf_orig_clean = t_sandf_orig[valid_orig_sandf]
    teff_orig_sfd_clean = teff_gaia_orig[valid_orig_sfd]
    t_sfd_orig_clean = t_sfd_orig[valid_orig_sfd]

    # Filter default data
    valid_def_sandf = filter_outliers(teff_gaia_def, t_sandf_def)
    valid_def_sfd = filter_outliers(teff_gaia_def, t_sfd_def)

    teff_def_sandf_clean = teff_gaia_def[valid_def_sandf]
    t_sandf_def_clean = t_sandf_def[valid_def_sandf]
    teff_def_sfd_clean = teff_gaia_def[valid_def_sfd]
    t_sfd_def_clean = t_sfd_def[valid_def_sfd]

    print(f"\nAfter filtering outliers:")
    print(f"  Original objects (SandF): {len(teff_orig_sandf_clean):,}")
    print(f"  Default objects (SandF): {len(teff_def_sandf_clean):,}")

    # Fit linear models
    print("\nCalculating linear fits...")

    popt_orig_sandf, _ = curve_fit(linear_fit, teff_orig_sandf_clean, t_sandf_orig_clean)
    popt_orig_sfd, _ = curve_fit(linear_fit, teff_orig_sfd_clean, t_sfd_orig_clean)
    popt_def_sandf, _ = curve_fit(linear_fit, teff_def_sandf_clean, t_sandf_def_clean)
    popt_def_sfd, _ = curve_fit(linear_fit, teff_def_sfd_clean, t_sfd_def_clean)

    # Calculate statistics
    stats_orig_sandf = calculate_statistics(teff_orig_sandf_clean, t_sandf_orig_clean, popt_orig_sandf)
    stats_orig_sfd = calculate_statistics(teff_orig_sfd_clean, t_sfd_orig_clean, popt_orig_sfd)
    stats_def_sandf = calculate_statistics(teff_def_sandf_clean, t_sandf_def_clean, popt_def_sandf)
    stats_def_sfd = calculate_statistics(teff_def_sfd_clean, t_sfd_def_clean, popt_def_sfd)

    print(f"ORIGINAL parameters - SandF: T_calc = {stats_orig_sandf['slope']:.3f} * T_gaia + {stats_orig_sandf['intercept']:.1f}")
    print(f"  R² = {stats_orig_sandf['r_squared']:.4f}, RMS = {stats_orig_sandf['rms']:.1f} K")
    print(f"DEFAULT parameters - SandF: T_calc = {stats_def_sandf['slope']:.3f} * T_gaia + {stats_def_sandf['intercept']:.1f}")
    print(f"  R² = {stats_def_sandf['r_squared']:.4f}, RMS = {stats_def_sandf['rms']:.1f} K")

    # Create the plots
    fig = plt.figure(figsize=(20, 12))
    gs = gridspec.GridSpec(2, 4, figure=fig, hspace=0.3, wspace=0.3)

    # Color scheme
    color_orig = '#2E86AB'  # Blue for original
    color_def = '#F24236'   # Red for default

    # Temperature range for plots
    all_temps = np.concatenate([teff_orig_sandf_clean, t_sandf_orig_clean,
                               teff_def_sandf_clean, t_sandf_def_clean])
    temp_min = np.percentile(all_temps, 1)  # Use 1st percentile instead of min
    temp_max = np.percentile(all_temps, 99)  # Use 99th percentile instead of max

    # === SandF Plots ===
    # Main correlation plot
    ax1 = fig.add_subplot(gs[0, :2])

    # Plot original data
    ax1.scatter(teff_orig_sandf_clean, t_sandf_orig_clean, alpha=0.4, s=2,
                color=color_orig, label=f'Original logg+feh (N={len(teff_orig_sandf_clean):,})', rasterized=True)

    # Plot default data
    ax1.scatter(teff_def_sandf_clean, t_sandf_def_clean, alpha=0.4, s=2,
                color=color_def, label=f'Default logg+feh (N={len(teff_def_sandf_clean):,})', rasterized=True)

    # Plot fit lines
    temp_range = np.linspace(temp_min, temp_max, 100)
    fit_line_orig = linear_fit(temp_range, *popt_orig_sandf)
    fit_line_def = linear_fit(temp_range, *popt_def_sandf)

    ax1.plot(temp_range, fit_line_orig, color=color_orig, linewidth=2, linestyle='--',
             label=f'Original fit: y = {stats_orig_sandf["slope"]:.3f}x + {stats_orig_sandf["intercept"]:.0f}')
    ax1.plot(temp_range, fit_line_def, color=color_def, linewidth=2, linestyle='--',
             label=f'Default fit: y = {stats_def_sandf["slope"]:.3f}x + {stats_def_sandf["intercept"]:.0f}')

    # Plot 1:1 line
    ax1.plot([temp_min, temp_max], [temp_min, temp_max], 'k--', alpha=0.5, linewidth=1, label='1:1 line')

    ax1.set_xlabel('Original Gaia T_eff (K)')
    ax1.set_ylabel('Calculated T_eff (SandF) (K)')
    ax1.set_title(f'SandF E(B-V): Gaia vs Calculated T_eff by Parameter Type\n'\
                  f'Original R²={stats_orig_sandf["r_squared"]:.3f}, Default R²={stats_def_sandf["r_squared"]:.3f}')
    ax1.legend()
    ax1.grid(True, alpha=0.3)
    ax1.set_xlim(temp_min, temp_max)
    ax1.set_ylim(temp_min, temp_max)

    # Original residuals
    ax2 = fig.add_subplot(gs[0, 2])
    ax2.scatter(teff_orig_sandf_clean, stats_orig_sandf['residuals'], alpha=0.4, s=1,
                color=color_orig, rasterized=True)
    ax2.axhline(y=0, color='k', linestyle='-', alpha=0.5)
    ax2.axhline(y=stats_orig_sandf['std_residuals'], color=color_orig, linestyle='--', alpha=0.7)
    ax2.axhline(y=-stats_orig_sandf['std_residuals'], color=color_orig, linestyle='--', alpha=0.7)
    ax2.set_xlabel('Gaia T_eff (K)')
    ax2.set_ylabel('Residuals (K)')
    ax2.set_title(f'Original Parameters\nStd = {stats_orig_sandf["std_residuals"]:.1f} K')
    ax2.grid(True, alpha=0.3)

    # Default residuals
    ax3 = fig.add_subplot(gs[0, 3])
    ax3.scatter(teff_def_sandf_clean, stats_def_sandf['residuals'], alpha=0.4, s=1,
                color=color_def, rasterized=True)
    ax3.axhline(y=0, color='k', linestyle='-', alpha=0.5)
    ax3.axhline(y=stats_def_sandf['std_residuals'], color=color_def, linestyle='--', alpha=0.7)
    ax3.axhline(y=-stats_def_sandf['std_residuals'], color=color_def, linestyle='--', alpha=0.7)
    ax3.set_xlabel('Gaia T_eff (K)')
    ax3.set_ylabel('Residuals (K)')
    ax3.set_title(f'Default Parameters\nStd = {stats_def_sandf["std_residuals"]:.1f} K')
    ax3.grid(True, alpha=0.3)

    # === SFD Plots ===
    # Main correlation plot
    ax4 = fig.add_subplot(gs[1, :2])

    # Plot data
    ax4.scatter(teff_orig_sfd_clean, t_sfd_orig_clean, alpha=0.4, s=2,
                color=color_orig, label=f'Original logg+feh (N={len(teff_orig_sfd_clean):,})', rasterized=True)
    ax4.scatter(teff_def_sfd_clean, t_sfd_def_clean, alpha=0.4, s=2,
                color=color_def, label=f'Default logg+feh (N={len(teff_def_sfd_clean):,})', rasterized=True)

    # Plot fit lines
    fit_line_orig_sfd = linear_fit(temp_range, *popt_orig_sfd)
    fit_line_def_sfd = linear_fit(temp_range, *popt_def_sfd)

    ax4.plot(temp_range, fit_line_orig_sfd, color=color_orig, linewidth=2, linestyle='--',
             label=f'Original fit: y = {stats_orig_sfd["slope"]:.3f}x + {stats_orig_sfd["intercept"]:.0f}')
    ax4.plot(temp_range, fit_line_def_sfd, color=color_def, linewidth=2, linestyle='--',
             label=f'Default fit: y = {stats_def_sfd["slope"]:.3f}x + {stats_def_sfd["intercept"]:.0f}')

    # Plot 1:1 line
    ax4.plot([temp_min, temp_max], [temp_min, temp_max], 'k--', alpha=0.5, linewidth=1, label='1:1 line')

    ax4.set_xlabel('Original Gaia T_eff (K)')
    ax4.set_ylabel('Calculated T_eff (SFD) (K)')
    ax4.set_title(f'SFD E(B-V): Gaia vs Calculated T_eff by Parameter Type\n'\
                  f'Original R²={stats_orig_sfd["r_squared"]:.3f}, Default R²={stats_def_sfd["r_squared"]:.3f}')
    ax4.legend()
    ax4.grid(True, alpha=0.3)
    ax4.set_xlim(temp_min, temp_max)
    ax4.set_ylim(temp_min, temp_max)

    # Original residuals (SFD)
    ax5 = fig.add_subplot(gs[1, 2])
    ax5.scatter(teff_orig_sfd_clean, stats_orig_sfd['residuals'], alpha=0.4, s=1,
                color=color_orig, rasterized=True)
    ax5.axhline(y=0, color='k', linestyle='-', alpha=0.5)
    ax5.axhline(y=stats_orig_sfd['std_residuals'], color=color_orig, linestyle='--', alpha=0.7)
    ax5.axhline(y=-stats_orig_sfd['std_residuals'], color=color_orig, linestyle='--', alpha=0.7)
    ax5.set_xlabel('Gaia T_eff (K)')
    ax5.set_ylabel('Residuals (K)')
    ax5.set_title(f'Original Parameters (SFD)\nStd = {stats_orig_sfd["std_residuals"]:.1f} K')
    ax5.grid(True, alpha=0.3)

    # Default residuals (SFD)
    ax6 = fig.add_subplot(gs[1, 3])
    ax6.scatter(teff_def_sfd_clean, stats_def_sfd['residuals'], alpha=0.4, s=1,
                color=color_def, rasterized=True)
    ax6.axhline(y=0, color='k', linestyle='-', alpha=0.5)
    ax6.axhline(y=stats_def_sfd['std_residuals'], color=color_def, linestyle='--', alpha=0.7)
    ax6.axhline(y=-stats_def_sfd['std_residuals'], color=color_def, linestyle='--', alpha=0.7)
    ax6.set_xlabel('Gaia T_eff (K)')
    ax6.set_ylabel('Residuals (K)')
    ax6.set_title(f'Default Parameters (SFD)\nStd = {stats_def_sfd["std_residuals"]:.1f} K')
    ax6.grid(True, alpha=0.3)

    # Save the plot
    output_path = Path(output_dir) / "temperature_comparison_by_datatype.png"
    plt.savefig(output_path, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"\nPlot saved to: {output_path}")

    # Also save as PDF
    output_path_pdf = Path(output_dir) / "temperature_comparison_by_datatype.pdf"
    plt.savefig(output_path_pdf, bbox_inches='tight', facecolor='white')
    print(f"PDF saved to: {output_path_pdf}")

    plt.show()

    return {
        'orig_sandf': stats_orig_sandf,
        'orig_sfd': stats_orig_sfd,
        'def_sandf': stats_def_sandf,
        'def_sfd': stats_def_sfd,
        'n_orig': len(teff_orig_sandf_clean),
        'n_def': len(teff_def_sandf_clean)
    }

def create_summary_report(stats: dict, output_dir: str = "data/processed"):
    """Create a summary report of the temperature comparison by data type."""
    report_path = Path(output_dir) / "temperature_comparison_by_datatype_report.txt"

    with open(report_path, 'w') as f:
        f.write("TEMPERATURE COMPARISON BY DATA TYPE REPORT\n")
        f.write("="*60 + "\n\n")
        f.write(f"Analysis Date: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"Objects with original parameters: {stats['n_orig']:,}\n")
        f.write(f"Objects with default parameters: {stats['n_def']:,}\n\n")

        f.write("COMPARISON: Gaia T_eff vs Calculated COLTE T_eff\n")
        f.write("-"*50 + "\n\n")

        f.write("ORIGINAL PARAMETERS (logg_gaia, mh_gaia):\n")
        f.write("  SandF E(B-V) Results:\n")
        f.write(f"    Linear fit: T_calc = {stats['orig_sandf']['slope']:.4f} * T_gaia + {stats['orig_sandf']['intercept']:.2f}\n")
        f.write(f"    R-squared: {stats['orig_sandf']['r_squared']:.4f}\n")
        f.write(f"    RMS residual: {stats['orig_sandf']['rms']:.2f} K\n")
        f.write(f"    Correlation: {stats['orig_sandf']['correlation']:.4f}\n\n")

        f.write("  SFD E(B-V) Results:\n")
        f.write(f"    Linear fit: T_calc = {stats['orig_sfd']['slope']:.4f} * T_gaia + {stats['orig_sfd']['intercept']:.2f}\n")
        f.write(f"    R-squared: {stats['orig_sfd']['r_squared']:.4f}\n")
        f.write(f"    RMS residual: {stats['orig_sfd']['rms']:.2f} K\n")
        f.write(f"    Correlation: {stats['orig_sfd']['correlation']:.4f}\n\n")

        f.write("DEFAULT PARAMETERS (logg=4.0, feh=0.0):\n")
        f.write("  SandF E(B-V) Results:\n")
        f.write(f"    Linear fit: T_calc = {stats['def_sandf']['slope']:.4f} * T_gaia + {stats['def_sandf']['intercept']:.2f}\n")
        f.write(f"    R-squared: {stats['def_sandf']['r_squared']:.4f}\n")
        f.write(f"    RMS residual: {stats['def_sandf']['rms']:.2f} K\n")
        f.write(f"    Correlation: {stats['def_sandf']['correlation']:.4f}\n\n")

        f.write("  SFD E(B-V) Results:\n")
        f.write(f"    Linear fit: T_calc = {stats['def_sfd']['slope']:.4f} * T_gaia + {stats['def_sfd']['intercept']:.2f}\n")
        f.write(f"    R-squared: {stats['def_sfd']['r_squared']:.4f}\n")
        f.write(f"    RMS residual: {stats['def_sfd']['rms']:.2f} K\n")
        f.write(f"    Correlation: {stats['def_sfd']['correlation']:.4f}\n\n")

        f.write("SUMMARY:\n")
        f.write("-"*10 + "\n")

        best_orig = 'SandF' if stats['orig_sandf']['r_squared'] > stats['orig_sfd']['r_squared'] else 'SFD'
        best_def = 'SandF' if stats['def_sandf']['r_squared'] > stats['def_sfd']['r_squared'] else 'SFD'

        f.write(f"• Best correlation for original parameters: {best_orig} (R² = {stats[f'orig_{best_orig.lower()}']['r_squared']:.4f})\n")
        f.write(f"• Best correlation for default parameters: {best_def} (R² = {stats[f'def_{best_def.lower()}']['r_squared']:.4f})\n")

        if stats['orig_sandf']['r_squared'] > stats['def_sandf']['r_squared']:
            f.write("• Original parameters show better correlation than defaults\n")
        else:
            f.write("• Default parameters show better correlation than originals\n")

    print(f"Summary report saved to: {report_path}")

def main():
    """Main function to run the temperature comparison analysis by data type."""
    print("Temperature Comparison Analysis: Gaia vs Calculated (by Data Type)")
    print("="*70)
    print()

    # Load data
    comparison_df = load_data_for_comparison()

    if len(comparison_df) == 0:
        print("No objects found with both Gaia and calculated temperatures!")
        return

    # Create comparison plots
    stats = create_comparison_plot(comparison_df)

    # Create summary report
    create_summary_report(stats)

    # Print summary to console
    print("\n" + "="*70)
    print("SUMMARY STATISTICS")
    print("="*70)
    print(f"Objects with original parameters: {stats['n_orig']:,}")
    print(f"Objects with default parameters: {stats['n_def']:,}")
    print()
    print("ORIGINAL PARAMETERS:")
    print(f"  SandF - R² = {stats['orig_sandf']['r_squared']:.4f}, Slope = {stats['orig_sandf']['slope']:.4f}")
    print(f"  SFD   - R² = {stats['orig_sfd']['r_squared']:.4f}, Slope = {stats['orig_sfd']['slope']:.4f}")
    print()
    print("DEFAULT PARAMETERS:")
    print(f"  SandF - R² = {stats['def_sandf']['r_squared']:.4f}, Slope = {stats['def_sandf']['slope']:.4f}")
    print(f"  SFD   - R² = {stats['def_sfd']['r_squared']:.4f}, Slope = {stats['def_sfd']['slope']:.4f}")

if __name__ == "__main__":
    main()