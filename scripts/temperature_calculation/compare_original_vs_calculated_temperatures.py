#!/usr/bin/env python3
"""
Temperature Comparison: Original vs Calculated

This script compares original Gaia temperatures with calculated COLTE temperatures
for objects that have both, using mean E(B-V) values for the calculations.
Creates correlation plots with residuals and calculates linear dependencies.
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

    # Load merged table (original data)
    merged_df = pl.read_csv('data/processed/merged_table.csv')
    print(f"Loaded merged table: {len(merged_df):,} rows")

    # Load temperature results
    temp_df = pl.read_csv('data/processed/temperature_results_t_bprp.csv')
    print(f"Loaded temperature results: {len(temp_df):,} rows")

    # Join the dataframes
    joined_df = merged_df.join(temp_df, on='source_id', how='inner')
    print(f"Joined data: {len(joined_df):,} rows")

    # Filter for objects with original Gaia temperatures AND calculated temperatures
    # using mean E(B-V) values
    comparison_df = joined_df.filter(
        pl.col('teff_gaia').is_not_null() &
        pl.col('T_bprp_mean_ebv_sandf').is_not_null() &
        pl.col('T_bprp_mean_ebv_sfd').is_not_null()
    )

    load_time = time.time() - start_time
    print(f"Objects with both original and calculated temperatures: {len(comparison_df):,}")
    print(f"Data loading completed in {load_time:.2f} seconds\\n")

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

def create_comparison_plot(comparison_df: pl.DataFrame, output_dir: str = "data/processed"):
    """Create comparison plots for SandF and SFD temperatures."""
    print("Creating temperature comparison plots...")

    # Convert to numpy arrays for easier plotting
    teff_gaia = comparison_df['teff_gaia'].to_numpy()
    t_sandf = comparison_df['T_bprp_mean_ebv_sandf'].to_numpy()
    t_sfd = comparison_df['T_bprp_mean_ebv_sfd'].to_numpy()

    print(f"Temperature ranges:")
    print(f"  Original Gaia T_eff: {np.min(teff_gaia):.0f} - {np.max(teff_gaia):.0f} K")
    print(f"  Calculated (SandF): {np.min(t_sandf):.0f} - {np.max(t_sandf):.0f} K")
    print(f"  Calculated (SFD): {np.min(t_sfd):.0f} - {np.max(t_sfd):.0f} K")

    # Fit linear relationships
    print("\\nCalculating linear fits...")

    # Remove any invalid values
    valid_sandf = np.isfinite(teff_gaia) & np.isfinite(t_sandf)
    valid_sfd = np.isfinite(teff_gaia) & np.isfinite(t_sfd)

    teff_sandf = teff_gaia[valid_sandf]
    t_sandf_clean = t_sandf[valid_sandf]

    teff_sfd = teff_gaia[valid_sfd]
    t_sfd_clean = t_sfd[valid_sfd]

    # Fit linear models
    popt_sandf, pcov_sandf = curve_fit(linear_fit, teff_sandf, t_sandf_clean)
    popt_sfd, pcov_sfd = curve_fit(linear_fit, teff_sfd, t_sfd_clean)

    # Calculate statistics
    stats_sandf = calculate_statistics(teff_sandf, t_sandf_clean, popt_sandf)
    stats_sfd = calculate_statistics(teff_sfd, t_sfd_clean, popt_sfd)

    print(f"SandF fit: T_calc = {stats_sandf['slope']:.3f} * T_gaia + {stats_sandf['intercept']:.1f}")
    print(f"  R² = {stats_sandf['r_squared']:.4f}, RMS = {stats_sandf['rms']:.1f} K")
    print(f"SFD fit: T_calc = {stats_sfd['slope']:.3f} * T_gaia + {stats_sfd['intercept']:.1f}")
    print(f"  R² = {stats_sfd['r_squared']:.4f}, RMS = {stats_sfd['rms']:.1f} K")

    # Create the plots
    fig = plt.figure(figsize=(16, 12))
    gs = gridspec.GridSpec(2, 4, figure=fig, hspace=0.3, wspace=0.3)

    # Color scheme
    color_sandf = '#2E86AB'  # Blue
    color_sfd = '#A23B72'    # Purple

    # Temperature range for plots
    temp_min = min(np.min(teff_gaia), np.min(t_sandf), np.min(t_sfd)) - 100
    temp_max = max(np.max(teff_gaia), np.max(t_sandf), np.max(t_sfd)) + 100

    # === SandF Plots ===
    # Main correlation plot
    ax1 = fig.add_subplot(gs[0, :2])
    ax1.scatter(teff_sandf, t_sandf_clean, alpha=0.3, s=1, color=color_sandf, rasterized=True)

    # Plot fit line
    temp_range = np.linspace(temp_min, temp_max, 100)
    fit_line_sandf = linear_fit(temp_range, *popt_sandf)
    ax1.plot(temp_range, fit_line_sandf, 'r-', linewidth=2,
             label=f'Fit: y = {stats_sandf["slope"]:.3f}x + {stats_sandf["intercept"]:.0f}')

    # Plot 1:1 line
    ax1.plot([temp_min, temp_max], [temp_min, temp_max], 'k--', alpha=0.5, linewidth=1, label='1:1 line')

    ax1.set_xlabel('Original Gaia T_eff (K)')
    ax1.set_ylabel('Calculated T_eff (SandF) (K)')
    ax1.set_title(f'SandF E(B-V): Original vs Calculated T_eff\\n'
                  f'R² = {stats_sandf["r_squared"]:.4f}, RMS = {stats_sandf["rms"]:.1f} K, N = {len(teff_sandf):,}')
    ax1.legend()
    ax1.grid(True, alpha=0.3)
    ax1.set_xlim(temp_min, temp_max)
    ax1.set_ylim(temp_min, temp_max)

    # Residuals plot
    ax2 = fig.add_subplot(gs[0, 2:])
    ax2.scatter(teff_sandf, stats_sandf['residuals'], alpha=0.3, s=1, color=color_sandf, rasterized=True)
    ax2.axhline(y=0, color='k', linestyle='-', alpha=0.5)
    ax2.axhline(y=stats_sandf['std_residuals'], color='r', linestyle='--', alpha=0.7,
                label=f'±1σ = ±{stats_sandf["std_residuals"]:.1f} K')
    ax2.axhline(y=-stats_sandf['std_residuals'], color='r', linestyle='--', alpha=0.7)
    ax2.set_xlabel('Original Gaia T_eff (K)')
    ax2.set_ylabel('Residuals (Calc - Orig) (K)')
    ax2.set_title(f'SandF Residuals\\nStd = {stats_sandf["std_residuals"]:.1f} K')
    ax2.legend()
    ax2.grid(True, alpha=0.3)

    # === SFD Plots ===
    # Main correlation plot
    ax3 = fig.add_subplot(gs[1, :2])
    ax3.scatter(teff_sfd, t_sfd_clean, alpha=0.3, s=1, color=color_sfd, rasterized=True)

    # Plot fit line
    fit_line_sfd = linear_fit(temp_range, *popt_sfd)
    ax3.plot(temp_range, fit_line_sfd, 'r-', linewidth=2,
             label=f'Fit: y = {stats_sfd["slope"]:.3f}x + {stats_sfd["intercept"]:.0f}')

    # Plot 1:1 line
    ax3.plot([temp_min, temp_max], [temp_min, temp_max], 'k--', alpha=0.5, linewidth=1, label='1:1 line')

    ax3.set_xlabel('Original Gaia T_eff (K)')
    ax3.set_ylabel('Calculated T_eff (SFD) (K)')
    ax3.set_title(f'SFD E(B-V): Original vs Calculated T_eff\\n'
                  f'R² = {stats_sfd["r_squared"]:.4f}, RMS = {stats_sfd["rms"]:.1f} K, N = {len(teff_sfd):,}')
    ax3.legend()
    ax3.grid(True, alpha=0.3)
    ax3.set_xlim(temp_min, temp_max)
    ax3.set_ylim(temp_min, temp_max)

    # Residuals plot
    ax4 = fig.add_subplot(gs[1, 2:])
    ax4.scatter(teff_sfd, stats_sfd['residuals'], alpha=0.3, s=1, color=color_sfd, rasterized=True)
    ax4.axhline(y=0, color='k', linestyle='-', alpha=0.5)
    ax4.axhline(y=stats_sfd['std_residuals'], color='r', linestyle='--', alpha=0.7,
                label=f'±1σ = ±{stats_sfd["std_residuals"]:.1f} K')
    ax4.axhline(y=-stats_sfd['std_residuals'], color='r', linestyle='--', alpha=0.7)
    ax4.set_xlabel('Original Gaia T_eff (K)')
    ax4.set_ylabel('Residuals (Calc - Orig) (K)')
    ax4.set_title(f'SFD Residuals\\nStd = {stats_sfd["std_residuals"]:.1f} K')
    ax4.legend()
    ax4.grid(True, alpha=0.3)

    # Save the plot
    output_path = Path(output_dir) / "temperature_comparison_original_vs_calculated.png"
    plt.savefig(output_path, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"\\nPlot saved to: {output_path}")

    # Also save as PDF
    output_path_pdf = Path(output_dir) / "temperature_comparison_original_vs_calculated.pdf"
    plt.savefig(output_path_pdf, bbox_inches='tight', facecolor='white')
    print(f"PDF saved to: {output_path_pdf}")

    plt.show()

    return stats_sandf, stats_sfd

def create_summary_report(stats_sandf: dict, stats_sfd: dict, n_objects: int, output_dir: str = "data/processed"):
    """Create a summary report of the temperature comparison."""
    report_path = Path(output_dir) / "temperature_comparison_report.txt"

    with open(report_path, 'w') as f:
        f.write("TEMPERATURE COMPARISON REPORT\\n")
        f.write("="*50 + "\\n\\n")
        f.write(f"Analysis Date: {time.strftime('%Y-%m-%d %H:%M:%S')}\\n")
        f.write(f"Number of objects with both original and calculated temperatures: {n_objects:,}\\n\\n")

        f.write("COMPARISON: Original Gaia T_eff vs Calculated COLTE T_eff\\n")
        f.write("-"*50 + "\\n\\n")

        f.write("SandF E(B-V) Results:\\n")
        f.write(f"  Linear fit: T_calc = {stats_sandf['slope']:.4f} * T_orig + {stats_sandf['intercept']:.2f}\\n")
        f.write(f"  Correlation coefficient (r): {stats_sandf['correlation']:.4f}\\n")
        f.write(f"  R-squared: {stats_sandf['r_squared']:.4f}\\n")
        f.write(f"  RMS residual: {stats_sandf['rms']:.2f} K\\n")
        f.write(f"  Standard deviation of residuals: {stats_sandf['std_residuals']:.2f} K\\n")
        f.write(f"  P-value: {stats_sandf['p_value']:.2e}\\n\\n")

        f.write("SFD E(B-V) Results:\\n")
        f.write(f"  Linear fit: T_calc = {stats_sfd['slope']:.4f} * T_orig + {stats_sfd['intercept']:.2f}\\n")
        f.write(f"  Correlation coefficient (r): {stats_sfd['correlation']:.4f}\\n")
        f.write(f"  R-squared: {stats_sfd['r_squared']:.4f}\\n")
        f.write(f"  RMS residual: {stats_sfd['rms']:.2f} K\\n")
        f.write(f"  Standard deviation of residuals: {stats_sfd['std_residuals']:.2f} K\\n")
        f.write(f"  P-value: {stats_sfd['p_value']:.2e}\\n\\n")

        f.write("INTERPRETATION:\\n")
        f.write("-"*15 + "\\n")
        if stats_sandf['r_squared'] > 0.9:
            f.write("• Excellent correlation between original and calculated temperatures\\n")
        elif stats_sandf['r_squared'] > 0.8:
            f.write("• Good correlation between original and calculated temperatures\\n")
        elif stats_sandf['r_squared'] > 0.6:
            f.write("• Moderate correlation between original and calculated temperatures\\n")
        else:
            f.write("• Weak correlation between original and calculated temperatures\\n")

        if abs(stats_sandf['slope'] - 1.0) < 0.1:
            f.write("• Slope close to 1:1, indicating good agreement in temperature scale\\n")
        else:
            f.write(f"• Slope deviates from 1:1 by {abs(stats_sandf['slope'] - 1.0):.2f}, indicating systematic offset\\n")

        f.write(f"• Typical temperature uncertainty: ~{stats_sandf['std_residuals']:.0f} K\\n")

        if stats_sandf['r_squared'] > stats_sfd['r_squared']:
            f.write("• SandF E(B-V) shows better correlation than SFD\\n")
        else:
            f.write("• SFD E(B-V) shows better correlation than SandF\\n")

    print(f"Summary report saved to: {report_path}")

def main():
    """Main function to run the temperature comparison analysis."""
    print("Temperature Comparison Analysis: Original vs Calculated")
    print("="*60)
    print()

    # Load data
    comparison_df = load_data_for_comparison()

    if len(comparison_df) == 0:
        print("No objects found with both original and calculated temperatures!")
        return

    # Create comparison plots
    stats_sandf, stats_sfd = create_comparison_plot(comparison_df)

    # Create summary report
    create_summary_report(stats_sandf, stats_sfd, len(comparison_df))

    # Print summary to console
    print("\\n" + "="*60)
    print("SUMMARY STATISTICS")
    print("="*60)
    print(f"Objects analyzed: {len(comparison_df):,}")
    print()
    print("SandF E(B-V) correlation:")
    print(f"  R² = {stats_sandf['r_squared']:.4f}")
    print(f"  Slope = {stats_sandf['slope']:.4f}")
    print(f"  RMS = {stats_sandf['rms']:.1f} K")
    print()
    print("SFD E(B-V) correlation:")
    print(f"  R² = {stats_sfd['r_squared']:.4f}")
    print(f"  Slope = {stats_sfd['slope']:.4f}")
    print(f"  RMS = {stats_sfd['rms']:.1f} K")

if __name__ == "__main__":
    main()