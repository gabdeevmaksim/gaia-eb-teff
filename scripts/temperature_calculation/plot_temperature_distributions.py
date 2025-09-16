#!/usr/bin/env python3
"""
Temperature Distribution Analysis

This script compares the temperature distributions between:
1. Original Gaia T_eff values from merged_table
2. Calculated COLTE temperatures for the same objects

Creates histograms and statistical comparisons of the temperature distributions.
"""

import polars as pl
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from scipy import stats
from pathlib import Path
import time

def load_data_for_distribution() -> pl.DataFrame:
    """Load and merge data for temperature distribution analysis."""
    print("Loading data for temperature distribution analysis...")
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
    print(f"Data loading completed in {load_time:.2f} seconds\n")

    return comparison_df

def calculate_distribution_stats(temps, name):
    """Calculate distribution statistics."""
    temps_clean = temps[np.isfinite(temps)]

    stats_dict = {
        'name': name,
        'count': len(temps_clean),
        'mean': np.mean(temps_clean),
        'median': np.median(temps_clean),
        'std': np.std(temps_clean),
        'min': np.min(temps_clean),
        'max': np.max(temps_clean),
        'q25': np.percentile(temps_clean, 25),
        'q75': np.percentile(temps_clean, 75),
        'iqr': np.percentile(temps_clean, 75) - np.percentile(temps_clean, 25)
    }

    return stats_dict, temps_clean

def create_distribution_plots(comparison_df: pl.DataFrame, output_dir: str = "data/processed"):
    """Create temperature distribution comparison plots."""
    print("Creating temperature distribution plots...")

    # Convert to numpy arrays and filter outliers (2500-50000 K)
    teff_gaia = comparison_df['teff_gaia'].to_numpy()
    t_sandf = comparison_df['T_bprp_mean_ebv_sandf'].to_numpy()
    t_sfd = comparison_df['T_bprp_mean_ebv_sfd'].to_numpy()

    # Filter for reasonable temperature range
    min_temp, max_temp = 2500, 50000

    # Filter Gaia temperatures
    valid_gaia = (teff_gaia >= min_temp) & (teff_gaia <= max_temp) & np.isfinite(teff_gaia)
    teff_gaia_clean = teff_gaia[valid_gaia]

    # Filter calculated temperatures for the same objects
    valid_sandf = (t_sandf >= min_temp) & (t_sandf <= max_temp) & np.isfinite(t_sandf) & valid_gaia
    t_sandf_clean = t_sandf[valid_sandf]
    teff_gaia_sandf = teff_gaia[valid_sandf]

    valid_sfd = (t_sfd >= min_temp) & (t_sfd <= max_temp) & np.isfinite(t_sfd) & valid_gaia
    t_sfd_clean = t_sfd[valid_sfd]
    teff_gaia_sfd = teff_gaia[valid_sfd]

    print(f"After filtering ({min_temp}-{max_temp} K):")
    print(f"  Gaia T_eff: {len(teff_gaia_clean):,} objects")
    print(f"  Calculated (SandF): {len(t_sandf_clean):,} objects")
    print(f"  Calculated (SFD): {len(t_sfd_clean):,} objects")

    # Calculate statistics
    stats_gaia, _ = calculate_distribution_stats(teff_gaia_clean, "Gaia T_eff")
    stats_sandf, _ = calculate_distribution_stats(t_sandf_clean, "Calculated (SandF)")
    stats_sfd, _ = calculate_distribution_stats(t_sfd_clean, "Calculated (SFD)")

    # Also calculate stats for Gaia temperatures of the same objects used in comparisons
    stats_gaia_sandf, _ = calculate_distribution_stats(teff_gaia_sandf, "Gaia T_eff (SandF subset)")
    stats_gaia_sfd, _ = calculate_distribution_stats(teff_gaia_sfd, "Gaia T_eff (SFD subset)")

    print(f"\nDistribution Statistics:")
    for stats_dict in [stats_gaia, stats_gaia_sandf, stats_sandf, stats_gaia_sfd, stats_sfd]:
        print(f"{stats_dict['name']}:")
        print(f"  Count: {stats_dict['count']:,}")
        print(f"  Mean: {stats_dict['mean']:.0f} K")
        print(f"  Median: {stats_dict['median']:.0f} K")
        print(f"  Std: {stats_dict['std']:.0f} K")
        print(f"  Range: {stats_dict['min']:.0f} - {stats_dict['max']:.0f} K")
        print()

    # Create plots
    fig = plt.figure(figsize=(20, 12))
    gs = gridspec.GridSpec(3, 3, figure=fig, hspace=0.4, wspace=0.3)

    # Color scheme
    color_gaia = '#1f77b4'  # Blue
    color_sandf = '#ff7f0e'  # Orange
    color_sfd = '#2ca02c'    # Green

    # Determine common binning
    all_temps = np.concatenate([teff_gaia_clean, t_sandf_clean, t_sfd_clean])
    temp_min = np.percentile(all_temps, 1)
    temp_max = np.percentile(all_temps, 99)
    bins = np.linspace(temp_min, temp_max, 80)

    # === Overall Distribution Comparison ===
    ax1 = fig.add_subplot(gs[0, :])

    # Plot histograms
    ax1.hist(teff_gaia_clean, bins=bins, alpha=0.6, color=color_gaia,
             label=f'Gaia T_eff (N={len(teff_gaia_clean):,})', density=True, edgecolor='black', linewidth=0.5)
    ax1.hist(t_sandf_clean, bins=bins, alpha=0.6, color=color_sandf,
             label=f'Calculated SandF (N={len(t_sandf_clean):,})', density=True, edgecolor='black', linewidth=0.5)
    ax1.hist(t_sfd_clean, bins=bins, alpha=0.6, color=color_sfd,
             label=f'Calculated SFD (N={len(t_sfd_clean):,})', density=True, edgecolor='black', linewidth=0.5)

    # Add vertical lines for means
    ax1.axvline(stats_gaia['mean'], color=color_gaia, linestyle='--', linewidth=2, alpha=0.8)
    ax1.axvline(stats_sandf['mean'], color=color_sandf, linestyle='--', linewidth=2, alpha=0.8)
    ax1.axvline(stats_sfd['mean'], color=color_sfd, linestyle='--', linewidth=2, alpha=0.8)

    ax1.set_xlabel('Temperature (K)')
    ax1.set_ylabel('Density')
    ax1.set_title('Temperature Distribution Comparison: Gaia vs Calculated')
    ax1.legend()
    ax1.grid(True, alpha=0.3)

    # === SandF Detailed Comparison ===
    ax2 = fig.add_subplot(gs[1, 0])
    ax2.hist(teff_gaia_sandf, bins=bins, alpha=0.7, color=color_gaia,
             label=f'Gaia T_eff\n(μ={stats_gaia_sandf["mean"]:.0f}K)', density=True)
    ax2.axvline(stats_gaia_sandf['mean'], color=color_gaia, linestyle='--', linewidth=2)
    ax2.set_xlabel('Temperature (K)')
    ax2.set_ylabel('Density')
    ax2.set_title('Gaia T_eff Distribution\n(SandF comparison subset)')
    ax2.legend()
    ax2.grid(True, alpha=0.3)

    ax3 = fig.add_subplot(gs[1, 1])
    ax3.hist(t_sandf_clean, bins=bins, alpha=0.7, color=color_sandf,
             label=f'Calculated SandF\n(μ={stats_sandf["mean"]:.0f}K)', density=True)
    ax3.axvline(stats_sandf['mean'], color=color_sandf, linestyle='--', linewidth=2)
    ax3.set_xlabel('Temperature (K)')
    ax3.set_ylabel('Density')
    ax3.set_title('Calculated T_eff Distribution\n(SandF E(B-V))')
    ax3.legend()
    ax3.grid(True, alpha=0.3)

    # Box plot comparison SandF
    ax4 = fig.add_subplot(gs[1, 2])
    box_data_sandf = [teff_gaia_sandf, t_sandf_clean]
    bp1 = ax4.boxplot(box_data_sandf, labels=['Gaia', 'Calc SandF'], patch_artist=True)
    bp1['boxes'][0].set_facecolor(color_gaia)
    bp1['boxes'][1].set_facecolor(color_sandf)
    ax4.set_ylabel('Temperature (K)')
    ax4.set_title('Box Plot Comparison\n(SandF E(B-V))')
    ax4.grid(True, alpha=0.3)

    # === SFD Detailed Comparison ===
    ax5 = fig.add_subplot(gs[2, 0])
    ax5.hist(teff_gaia_sfd, bins=bins, alpha=0.7, color=color_gaia,
             label=f'Gaia T_eff\n(μ={stats_gaia_sfd["mean"]:.0f}K)', density=True)
    ax5.axvline(stats_gaia_sfd['mean'], color=color_gaia, linestyle='--', linewidth=2)
    ax5.set_xlabel('Temperature (K)')
    ax5.set_ylabel('Density')
    ax5.set_title('Gaia T_eff Distribution\n(SFD comparison subset)')
    ax5.legend()
    ax5.grid(True, alpha=0.3)

    ax6 = fig.add_subplot(gs[2, 1])
    ax6.hist(t_sfd_clean, bins=bins, alpha=0.7, color=color_sfd,
             label=f'Calculated SFD\n(μ={stats_sfd["mean"]:.0f}K)', density=True)
    ax6.axvline(stats_sfd['mean'], color=color_sfd, linestyle='--', linewidth=2)
    ax6.set_xlabel('Temperature (K)')
    ax6.set_ylabel('Density')
    ax6.set_title('Calculated T_eff Distribution\n(SFD E(B-V))')
    ax6.legend()
    ax6.grid(True, alpha=0.3)

    # Box plot comparison SFD
    ax7 = fig.add_subplot(gs[2, 2])
    box_data_sfd = [teff_gaia_sfd, t_sfd_clean]
    bp2 = ax7.boxplot(box_data_sfd, labels=['Gaia', 'Calc SFD'], patch_artist=True)
    bp2['boxes'][0].set_facecolor(color_gaia)
    bp2['boxes'][1].set_facecolor(color_sfd)
    ax7.set_ylabel('Temperature (K)')
    ax7.set_title('Box Plot Comparison\n(SFD E(B-V))')
    ax7.grid(True, alpha=0.3)

    # Save plots
    output_path = Path(output_dir) / "temperature_distributions_comparison.png"
    plt.savefig(output_path, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"\nPlot saved to: {output_path}")

    output_path_pdf = Path(output_dir) / "temperature_distributions_comparison.pdf"
    plt.savefig(output_path_pdf, bbox_inches='tight', facecolor='white')
    print(f"PDF saved to: {output_path_pdf}")

    plt.show()

    # Statistical tests
    print("\n" + "="*60)
    print("STATISTICAL TESTS")
    print("="*60)

    # Kolmogorov-Smirnov tests
    ks_stat_sandf, ks_p_sandf = stats.ks_2samp(teff_gaia_sandf, t_sandf_clean)
    ks_stat_sfd, ks_p_sfd = stats.ks_2samp(teff_gaia_sfd, t_sfd_clean)

    print("Kolmogorov-Smirnov Test (tests if distributions are the same):")
    print(f"  Gaia vs SandF: KS-statistic = {ks_stat_sandf:.4f}, p-value = {ks_p_sandf:.2e}")
    print(f"  Gaia vs SFD:   KS-statistic = {ks_stat_sfd:.4f}, p-value = {ks_p_sfd:.2e}")

    # Mann-Whitney U tests
    mw_stat_sandf, mw_p_sandf = stats.mannwhitneyu(teff_gaia_sandf, t_sandf_clean, alternative='two-sided')
    mw_stat_sfd, mw_p_sfd = stats.mannwhitneyu(teff_gaia_sfd, t_sfd_clean, alternative='two-sided')

    print("\nMann-Whitney U Test (tests if medians are the same):")
    print(f"  Gaia vs SandF: U-statistic = {mw_stat_sandf:.0f}, p-value = {mw_p_sandf:.2e}")
    print(f"  Gaia vs SFD:   U-statistic = {mw_stat_sfd:.0f}, p-value = {mw_p_sfd:.2e}")

    return {
        'gaia': stats_gaia,
        'gaia_sandf': stats_gaia_sandf,
        'gaia_sfd': stats_gaia_sfd,
        'sandf': stats_sandf,
        'sfd': stats_sfd,
        'ks_sandf': (ks_stat_sandf, ks_p_sandf),
        'ks_sfd': (ks_stat_sfd, ks_p_sfd),
        'mw_sandf': (mw_stat_sandf, mw_p_sandf),
        'mw_sfd': (mw_stat_sfd, mw_p_sfd)
    }

def create_summary_report(results: dict, output_dir: str = "data/processed"):
    """Create a summary report of the temperature distribution analysis."""
    report_path = Path(output_dir) / "temperature_distributions_report.txt"

    with open(report_path, 'w') as f:
        f.write("TEMPERATURE DISTRIBUTIONS ANALYSIS REPORT\n")
        f.write("="*60 + "\n\n")
        f.write(f"Analysis Date: {time.strftime('%Y-%m-%d %H:%M:%S')}\n\n")

        f.write("DISTRIBUTION STATISTICS\n")
        f.write("-"*30 + "\n")

        for key, stats_dict in results.items():
            if isinstance(stats_dict, dict) and 'name' in stats_dict:
                f.write(f"\n{stats_dict['name']}:\n")
                f.write(f"  Count: {stats_dict['count']:,}\n")
                f.write(f"  Mean: {stats_dict['mean']:.1f} K\n")
                f.write(f"  Median: {stats_dict['median']:.1f} K\n")
                f.write(f"  Std Dev: {stats_dict['std']:.1f} K\n")
                f.write(f"  Range: {stats_dict['min']:.0f} - {stats_dict['max']:.0f} K\n")
                f.write(f"  IQR: {stats_dict['iqr']:.1f} K\n")

        f.write(f"\nSTATISTICAL TESTS\n")
        f.write("-"*20 + "\n")

        f.write(f"Kolmogorov-Smirnov Test (distribution similarity):\n")
        f.write(f"  Gaia vs SandF: KS = {results['ks_sandf'][0]:.4f}, p = {results['ks_sandf'][1]:.2e}\n")
        f.write(f"  Gaia vs SFD:   KS = {results['ks_sfd'][0]:.4f}, p = {results['ks_sfd'][1]:.2e}\n")

        f.write(f"\nMann-Whitney U Test (median comparison):\n")
        f.write(f"  Gaia vs SandF: U = {results['mw_sandf'][0]:.0f}, p = {results['mw_sandf'][1]:.2e}\n")
        f.write(f"  Gaia vs SFD:   U = {results['mw_sfd'][0]:.0f}, p = {results['mw_sfd'][1]:.2e}\n")

        f.write(f"\nINTERPRETATION\n")
        f.write("-"*15 + "\n")

        # Mean differences
        mean_diff_sandf = results['sandf']['mean'] - results['gaia_sandf']['mean']
        mean_diff_sfd = results['sfd']['mean'] - results['gaia_sfd']['mean']

        f.write(f"Mean temperature differences:\n")
        f.write(f"  SandF vs Gaia: {mean_diff_sandf:+.0f} K\n")
        f.write(f"  SFD vs Gaia:   {mean_diff_sfd:+.0f} K\n")

        # Statistical significance
        alpha = 0.05
        if results['ks_sandf'][1] < alpha:
            f.write(f"\n• Gaia and SandF distributions are significantly different (p < {alpha})\n")
        else:
            f.write(f"\n• Gaia and SandF distributions are not significantly different (p ≥ {alpha})\n")

        if results['ks_sfd'][1] < alpha:
            f.write(f"• Gaia and SFD distributions are significantly different (p < {alpha})\n")
        else:
            f.write(f"• Gaia and SFD distributions are not significantly different (p ≥ {alpha})\n")

    print(f"Summary report saved to: {report_path}")

def main():
    """Main function to run the temperature distribution analysis."""
    print("Temperature Distribution Analysis: Gaia vs Calculated")
    print("="*60)
    print()

    # Load data
    comparison_df = load_data_for_distribution()

    if len(comparison_df) == 0:
        print("No objects found with both Gaia and calculated temperatures!")
        return

    # Create distribution plots and analysis
    results = create_distribution_plots(comparison_df)

    # Create summary report
    create_summary_report(results)

    print("\n" + "="*60)
    print("DISTRIBUTION ANALYSIS COMPLETED")
    print("="*60)
    print("Files created:")
    print("  - temperature_distributions_comparison.png")
    print("  - temperature_distributions_comparison.pdf")
    print("  - temperature_distributions_report.txt")

if __name__ == "__main__":
    main()