#!/usr/bin/env python3
"""
Processing Time Estimation Script

This script estimates the processing time for the full dataset.
"""

import sys
sys.path.append('src')

from astropy.table import Table
from src.ebv_processing.coordinate_analysis import analyze_coordinate_coverage, estimate_grid_points_needed

def estimate_processing_time():
    """Estimate processing time for the full dataset."""
    print("E(B-V) Processing Time Estimation")
    print("=" * 50)
    
    # Load the full table
    print("Loading data...")
    table = Table.read('data/colours_of_eb_stars-result.ecsv')
    print(f"Total objects: {len(table):,}")
    
    # Analyze coordinate coverage
    print("Analyzing coordinate coverage...")
    coverage_analysis = analyze_coordinate_coverage(table)
    
    print(f"Coordinate coverage analysis:")
    print(f"  - RA range: {coverage_analysis['ra_range'][0]:.2f}° to {coverage_analysis['ra_range'][1]:.2f}°")
    print(f"  - DEC range: {coverage_analysis['dec_range'][0]:.2f}° to {coverage_analysis['dec_range'][1]:.2f}°")
    print(f"  - Max separation: {coverage_analysis['max_separation_deg']:.2f}°")
    print(f"  - Coverage fraction: {coverage_analysis['coverage_fraction']:.4f}")
    
    # Estimate grid points needed
    n_grid_estimated = estimate_grid_points_needed(coverage_analysis, grid_radius_deg=2.0)
    print(f"  - Estimated grid points needed: {n_grid_estimated:,}")
    
    # Estimate processing time based on our test results
    # Test results: 100 objects, 5 grid points, 5 DUST queries, 6.9 seconds
    # DUST queries are the bottleneck
    
    dust_query_time_per_point = 6.7 / 5  # seconds per DUST query from test
    total_dust_time = n_grid_estimated * dust_query_time_per_point
    
    # Other processing is much faster
    other_processing_time = 0.2  # seconds (from test)
    
    total_time_seconds = total_dust_time + other_processing_time
    total_time_hours = total_time_seconds / 3600
    
    print(f"\nTime estimation:")
    print(f"  - DUST queries: {n_grid_estimated:,} queries × {dust_query_time_per_point:.1f}s = {total_dust_time/60:.1f} minutes")
    print(f"  - Other processing: ~{other_processing_time:.1f} seconds")
    print(f"  - Total estimated time: {total_time_hours:.2f} hours")
    
    # Compare with individual queries
    individual_queries = len(table)
    individual_time_hours = individual_queries * dust_query_time_per_point / 3600
    speedup = individual_time_hours / total_time_hours
    
    print(f"\nComparison with individual queries:")
    print(f"  - Individual queries: {individual_queries:,} queries × {dust_query_time_per_point:.1f}s = {individual_time_hours:.1f} hours")
    print(f"  - Speedup: {speedup:.0f}x faster")
    
    print(f"\nRecommendations:")
    print(f"  - Start processing during off-peak hours")
    print(f"  - Monitor progress with: python monitor_progress.py")
    print(f"  - Results will be saved to: data/processed_full/ebv_results.csv")

if __name__ == "__main__":
    estimate_processing_time()

