#!/usr/bin/env python3
"""
Temperature Reliability Analysis

This script analyzes the reliability of COLTE temperature calculations based on the
8000K upper limit for polynomial interpolation validity. Results above 8000K are
flagged as unreliable extrapolations.
"""

import polars as pl
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from pathlib import Path
import time

def load_and_analyze_reliability():
    """Load temperature results and analyze reliability based on 8000K limit."""
    print("Loading temperature results for reliability analysis...")
    start_time = time.time()

    # Load merged table and temperature results
    merged_df = pl.read_csv('data/processed/merged_table.csv')
    temp_df = pl.read_csv('data/processed/temperature_results_t_bprp.csv')

    # Join the dataframes
    joined_df = merged_df.join(temp_df, on='source_id', how='inner')

    print(f"Loaded {len(joined_df):,} objects")

    # Define reliability threshold
    RELIABILITY_THRESHOLD = 8000  # K

    # Analyze each E(B-V) variant
    ebv_variants = ['T_bprp_ebv_sandf', 'T_bprp_ebv_sfd', 'T_bprp_mean_ebv_sandf', 'T_bprp_mean_ebv_sfd']

    reliability_stats = {}

    for variant in ebv_variants:
        print(f"\nAnalyzing {variant}:")

        # Get temperatures for this variant
        temps = joined_df[variant].to_numpy()
        valid_temps = temps[np.isfinite(temps)]

        # Count reliable vs unreliable
        reliable = np.sum(valid_temps <= RELIABILITY_THRESHOLD)
        unreliable = np.sum(valid_temps > RELIABILITY_THRESHOLD)
        total_calculated = len(valid_temps)
        total_objects = len(joined_df)

        # Calculate statistics
        reliable_fraction = reliable / total_calculated if total_calculated > 0 else 0
        unreliable_fraction = unreliable / total_calculated if total_calculated > 0 else 0

        # Temperature ranges
        temp_min = np.min(valid_temps) if len(valid_temps) > 0 else 0
        temp_max = np.max(valid_temps) if len(valid_temps) > 0 else 0
        temp_median = np.median(valid_temps) if len(valid_temps) > 0 else 0

        # Count extreme outliers
        very_high = np.sum(valid_temps > 20000)
        extremely_high = np.sum(valid_temps > 50000)

        reliability_stats[variant] = {
            'total_objects': total_objects,
            'total_calculated': total_calculated,
            'reliable_count': reliable,
            'unreliable_count': unreliable,
            'reliable_fraction': reliable_fraction,
            'unreliable_fraction': unreliable_fraction,
            'temp_min': temp_min,
            'temp_max': temp_max,
            'temp_median': temp_median,
            'very_high_count': very_high,
            'extremely_high_count': extremely_high
        }

        print(f"  Total calculated: {total_calculated:,}")
        print(f"  Reliable (≤8000K): {reliable:,} ({reliable_fraction:.1%})")
        print(f"  Unreliable (>8000K): {unreliable:,} ({unreliable_fraction:.1%})")
        print(f"  Very high (>20000K): {very_high:,}")
        print(f"  Extremely high (>50000K): {extremely_high:,}")
        print(f"  Temperature range: {temp_min:.0f} - {temp_max:.0f} K")

    load_time = time.time() - start_time
    print(f"\nAnalysis completed in {load_time:.2f} seconds")

    return joined_df, reliability_stats

def create_reliability_plots(joined_df: pl.DataFrame, reliability_stats: dict, output_dir: str = "data/processed"):
    """Create plots showing temperature reliability analysis."""
    print("\nCreating reliability analysis plots...")

    # Define reliability threshold and variants
    RELIABILITY_THRESHOLD = 8000
    ebv_variants = ['T_bprp_ebv_sandf', 'T_bprp_ebv_sfd', 'T_bprp_mean_ebv_sandf', 'T_bprp_mean_ebv_sfd']
    variant_labels = ['SandF', 'SFD', 'Mean SandF', 'Mean SFD']
    colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728']

    # Create figure with subplots
    fig = plt.figure(figsize=(20, 14))
    gs = gridspec.GridSpec(3, 4, figure=fig, hspace=0.4, wspace=0.3)

    # Plot 1: Reliability overview bar chart
    ax1 = fig.add_subplot(gs[0, :2])

    reliable_counts = [reliability_stats[var]['reliable_count'] for var in ebv_variants]
    unreliable_counts = [reliability_stats[var]['unreliable_count'] for var in ebv_variants]

    x = np.arange(len(variant_labels))
    width = 0.35

    bars1 = ax1.bar(x - width/2, reliable_counts, width, label='Reliable (≤8000K)',
                   color='green', alpha=0.7)
    bars2 = ax1.bar(x + width/2, unreliable_counts, width, label='Unreliable (>8000K)',
                   color='red', alpha=0.7)

    ax1.set_xlabel('E(B-V) Variant')
    ax1.set_ylabel('Number of Objects')
    ax1.set_title('Temperature Reliability by E(B-V) Variant\n(COLTE Valid ≤8000K)')
    ax1.set_xticks(x)
    ax1.set_xticklabels(variant_labels)
    ax1.legend()
    ax1.grid(True, alpha=0.3)

    # Add percentage labels on bars
    for i, (bar1, bar2) in enumerate(zip(bars1, bars2)):
        total = reliable_counts[i] + unreliable_counts[i]
        if total > 0:
            rel_pct = reliable_counts[i] / total * 100
            unrel_pct = unreliable_counts[i] / total * 100
            ax1.text(bar1.get_x() + bar1.get_width()/2, bar1.get_height() + total*0.01,
                    f'{rel_pct:.1f}%', ha='center', va='bottom', fontsize=9)
            ax1.text(bar2.get_x() + bar2.get_width()/2, bar2.get_height() + total*0.01,
                    f'{unrel_pct:.1f}%', ha='center', va='bottom', fontsize=9)

    # Plot 2: Temperature distribution histograms (0-15000K range)
    for i, (variant, label, color) in enumerate(zip(ebv_variants, variant_labels, colors)):
        ax = fig.add_subplot(gs[1, i])

        temps = joined_df[variant].to_numpy()
        valid_temps = temps[np.isfinite(temps)]

        # Filter to reasonable range for visualization
        plot_temps = valid_temps[(valid_temps >= 2500) & (valid_temps <= 15000)]

        ax.hist(plot_temps, bins=50, alpha=0.7, color=color, edgecolor='black', linewidth=0.5)
        ax.axvline(RELIABILITY_THRESHOLD, color='red', linestyle='--', linewidth=2,
                  label='8000K Limit')

        ax.set_xlabel('Temperature (K)')
        ax.set_ylabel('Count')
        ax.set_title(f'{label}\n(2500-15000K Range)')
        ax.legend()
        ax.grid(True, alpha=0.3)

        # Add statistics text
        stats = reliability_stats[variant]
        ax.text(0.05, 0.95, f"Reliable: {stats['reliable_fraction']:.1%}\n"
                             f"Unreliable: {stats['unreliable_fraction']:.1%}",
                transform=ax.transAxes, verticalalignment='top',
                bbox=dict(boxstyle='round', facecolor='white', alpha=0.8),
                fontsize=9)

    # Plot 3: Extreme outlier analysis (log scale)
    ax3 = fig.add_subplot(gs[2, :2])

    for i, (variant, label, color) in enumerate(zip(ebv_variants, variant_labels, colors)):
        temps = joined_df[variant].to_numpy()
        valid_temps = temps[np.isfinite(temps)]

        # Create histogram for full range
        bins = np.logspace(np.log10(2500), np.log10(np.max(valid_temps)), 50)
        counts, _ = np.histogram(valid_temps, bins=bins)
        bin_centers = (bins[:-1] + bins[1:]) / 2

        ax3.plot(bin_centers, counts, label=label, color=color, linewidth=2)

    ax3.axvline(RELIABILITY_THRESHOLD, color='red', linestyle='--', linewidth=2,
               label='8000K Limit')
    ax3.axvline(20000, color='orange', linestyle=':', linewidth=2, label='20000K')
    ax3.axvline(50000, color='purple', linestyle=':', linewidth=2, label='50000K')

    ax3.set_xscale('log')
    ax3.set_yscale('log')
    ax3.set_xlabel('Temperature (K, log scale)')
    ax3.set_ylabel('Count (log scale)')
    ax3.set_title('Full Temperature Range Distribution\n(Showing Extreme Outliers)')
    ax3.legend()
    ax3.grid(True, alpha=0.3)

    # Plot 4: Summary table
    ax4 = fig.add_subplot(gs[2, 2:])
    ax4.axis('off')

    # Create summary table
    table_data = []
    headers = ['E(B-V) Variant', 'Total', 'Reliable', 'Unreliable', 'Max Temp (K)']

    for variant, label in zip(ebv_variants, variant_labels):
        stats = reliability_stats[variant]
        table_data.append([
            label,
            f"{stats['total_calculated']:,}",
            f"{stats['reliable_count']:,} ({stats['reliable_fraction']:.1%})",
            f"{stats['unreliable_count']:,} ({stats['unreliable_fraction']:.1%})",
            f"{stats['temp_max']:,.0f}"
        ])

    table = ax4.table(cellText=table_data, colLabels=headers, loc='center', cellLoc='center')
    table.auto_set_font_size(False)
    table.set_fontsize(10)
    table.scale(1, 2)

    # Style the table
    for (i, j), cell in table.get_celld().items():
        if i == 0:  # Header
            cell.set_facecolor('#4CAF50')
            cell.set_text_props(weight='bold', color='white')
        else:
            if j == 3:  # Unreliable column
                cell.set_facecolor('#ffebee')
            else:
                cell.set_facecolor('#f5f5f5')

    ax4.set_title('Temperature Reliability Summary', fontsize=14, fontweight='bold', pad=20)

    plt.suptitle('COLTE Temperature Reliability Analysis\n(Polynomial Valid ≤8000K)',
                fontsize=16, fontweight='bold')

    # Save plots
    output_path = Path(output_dir) / "temperature_reliability_analysis.png"
    plt.savefig(output_path, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"Plot saved to: {output_path}")

    output_path_pdf = Path(output_dir) / "temperature_reliability_analysis.pdf"
    plt.savefig(output_path_pdf, bbox_inches='tight', facecolor='white')
    print(f"PDF saved to: {output_path_pdf}")

    plt.show()

def create_reliability_report(reliability_stats: dict, output_dir: str = "data/processed"):
    """Create a detailed reliability report."""
    report_path = Path(output_dir) / "temperature_reliability_report.txt"

    with open(report_path, 'w') as f:
        f.write("COLTE TEMPERATURE RELIABILITY ANALYSIS REPORT\n")
        f.write("="*70 + "\n\n")
        f.write(f"Analysis Date: {time.strftime('%Y-%m-%d %H:%M:%S')}\n\n")

        f.write("IMPORTANT: COLTE polynomial coefficients are only valid for T_eff ≤ 8000K\n")
        f.write("Results above 8000K represent unreliable extrapolations beyond calibration range.\n\n")

        f.write("RELIABILITY ANALYSIS BY E(B-V) VARIANT\n")
        f.write("-"*50 + "\n\n")

        ebv_labels = {
            'T_bprp_ebv_sandf': 'SandF E(B-V)',
            'T_bprp_ebv_sfd': 'SFD E(B-V)',
            'T_bprp_mean_ebv_sandf': 'Mean SandF E(B-V)',
            'T_bprp_mean_ebv_sfd': 'Mean SFD E(B-V)'
        }

        for variant, stats in reliability_stats.items():
            f.write(f"{ebv_labels[variant]}:\n")
            f.write(f"  Total objects with temperatures: {stats['total_calculated']:,}\n")
            f.write(f"  Reliable (≤8000K): {stats['reliable_count']:,} ({stats['reliable_fraction']:.2%})\n")
            f.write(f"  Unreliable (>8000K): {stats['unreliable_count']:,} ({stats['unreliable_fraction']:.2%})\n")
            f.write(f"  Very high (>20000K): {stats['very_high_count']:,}\n")
            f.write(f"  Extremely high (>50000K): {stats['extremely_high_count']:,}\n")
            f.write(f"  Temperature range: {stats['temp_min']:.0f} - {stats['temp_max']:.0f} K\n")
            f.write(f"  Median temperature: {stats['temp_median']:.0f} K\n\n")

        f.write("SUMMARY AND RECOMMENDATIONS\n")
        f.write("-"*30 + "\n")

        # Calculate overall statistics
        total_reliable = sum(stats['reliable_count'] for stats in reliability_stats.values())
        total_unreliable = sum(stats['unreliable_count'] for stats in reliability_stats.values())
        total_calculated = total_reliable + total_unreliable

        if total_calculated > 0:
            overall_reliable_pct = total_reliable / total_calculated * 100
            f.write(f"Overall reliability: {overall_reliable_pct:.1f}% of calculated temperatures are ≤8000K\n\n")

        f.write("RECOMMENDATIONS:\n")
        f.write("1. Flag all temperatures >8000K as 'unreliable extrapolations'\n")
        f.write("2. Use only temperatures ≤8000K for scientific analysis\n")
        f.write("3. Consider alternative temperature estimation methods for hot stars\n")
        f.write("4. Report reliability statistics alongside temperature results\n")
        f.write("5. Investigate sources of extreme outliers (>50000K) for data quality issues\n\n")

        f.write("TECHNICAL NOTE:\n")
        f.write("The COLTE algorithm uses polynomial fits calibrated on stellar libraries.\n")
        f.write("Extrapolation beyond 8000K produces increasingly unreliable results due to:\n")
        f.write("- Polynomial divergence at extreme color indices\n")
        f.write("- Lack of calibration data for very hot stars\n")
        f.write("- Non-linear stellar physics effects not captured in polynomial fits\n")

    print(f"Reliability report saved to: {report_path}")

def main():
    """Main function to run the temperature reliability analysis."""
    print("Temperature Reliability Analysis")
    print("="*50)
    print("Analyzing COLTE temperature calculations with 8000K reliability threshold")
    print()

    # Load data and analyze reliability
    joined_df, reliability_stats = load_and_analyze_reliability()

    # Create reliability plots
    create_reliability_plots(joined_df, reliability_stats)

    # Create detailed report
    create_reliability_report(reliability_stats)

    print("\n" + "="*50)
    print("RELIABILITY ANALYSIS COMPLETED")
    print("="*50)
    print("Files created:")
    print("  - temperature_reliability_analysis.png")
    print("  - temperature_reliability_analysis.pdf")
    print("  - temperature_reliability_report.txt")
    print()
    print("⚠️  IMPORTANT: Only temperatures ≤8000K should be considered reliable!")

if __name__ == "__main__":
    main()