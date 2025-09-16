"""
Main Processing Module

This module provides the main function to process E(B-V) reddening values
for large astronomical datasets using the hexagonal grid approach.
"""

import numpy as np
from astropy.table import Table
from astropy.coordinates import SkyCoord
from typing import Dict, Optional, Tuple
import time
import os

from .coordinate_analysis import analyze_coordinate_coverage, estimate_grid_points_needed
from .hexagonal_grid import create_adaptive_hexagonal_grid, optimize_grid_coverage
from .dust_query import query_dust_for_grid_points, save_dust_results, load_dust_results
from .spatial_clustering import assign_objects_to_grid, create_ebv_table, validate_assignments


def process_ebv_reddening(ecsv_path: str,
                         output_dir: str = "data/processed",
                         grid_radius_deg: float = 2.0,
                         max_workers: int = 5,
                         save_intermediate: bool = True,
                         load_existing: bool = True) -> Dict[str, any]:
    """
    Process E(B-V) reddening values for all objects in the ECSV file.
    
    Parameters
    ----------
    ecsv_path : str
        Path to the ECSV file
    output_dir : str
        Directory to save results
    grid_radius_deg : float
        Radius of each grid cell in degrees
    max_workers : int
        Maximum number of concurrent workers for DUST queries
    save_intermediate : bool
        Whether to save intermediate results
    load_existing : bool
        Whether to load existing intermediate results if available
        
    Returns
    -------
    Dict[str, any]
        Processing results including E(B-V) values for all objects
    """
    print("=" * 60)
    print("E(B-V) Reddening Processing Pipeline")
    print("=" * 60)
    
    # Create output directory
    os.makedirs(output_dir, exist_ok=True)
    
    # Step 1: Load and analyze data
    print("\n1. Loading and analyzing data...")
    start_time = time.time()
    
    table = Table.read(ecsv_path)
    print(f"Loaded {len(table):,} objects from {ecsv_path}")
    
    # Analyze coordinate coverage
    coverage_analysis = analyze_coordinate_coverage(table)
    print(f"Coordinate coverage analysis:")
    print(f"  - RA range: {coverage_analysis['ra_range'][0]:.2f}° to {coverage_analysis['ra_range'][1]:.2f}°")
    print(f"  - DEC range: {coverage_analysis['dec_range'][0]:.2f}° to {coverage_analysis['dec_range'][1]:.2f}°")
    print(f"  - Max separation: {coverage_analysis['max_separation_deg']:.2f}°")
    print(f"  - Coverage fraction: {coverage_analysis['coverage_fraction']:.4f}")
    
    # Estimate grid points needed
    n_grid_estimated = estimate_grid_points_needed(coverage_analysis, grid_radius_deg)
    print(f"  - Estimated grid points needed: {n_grid_estimated:,}")
    
    step1_time = time.time() - start_time
    print(f"Step 1 completed in {step1_time:.1f} seconds")
    
    # Step 2: Create hexagonal grid
    print("\n2. Creating hexagonal grid...")
    start_time = time.time()
    
    table_coords = coverage_analysis['coordinates']
    grid_coords = create_adaptive_hexagonal_grid(table_coords, grid_radius_deg)
    print(f"Created {len(grid_coords):,} grid points")
    
    # Optimize grid coverage
    grid_coords = optimize_grid_coverage(grid_coords, table_coords, grid_radius_deg)
    print(f"Optimized to {len(grid_coords):,} active grid points")
    
    step2_time = time.time() - start_time
    print(f"Step 2 completed in {step2_time:.1f} seconds")
    
    # Step 3: Query DUST service
    print("\n3. Querying DUST service...")
    start_time = time.time()
    
    dust_results_file = os.path.join(output_dir, "dust_results.json")
    
    if load_existing and os.path.exists(dust_results_file):
        print(f"Loading existing DUST results from {dust_results_file}")
        dust_results = load_dust_results(dust_results_file)
        print(f"Loaded E(B-V) data for {len(dust_results):,} grid points")
    else:
        print("Querying DUST service for grid points...")
        dust_results = query_dust_for_grid_points(
            grid_coords, 
            regsize=2, 
            max_workers=max_workers
        )
        
        if save_intermediate:
            save_dust_results(dust_results, grid_coords, dust_results_file)
            print(f"Saved DUST results to {dust_results_file}")
    
    step3_time = time.time() - start_time
    print(f"Step 3 completed in {step3_time:.1f} seconds")
    
    # Step 4: Assign objects to grid points
    print("\n4. Assigning objects to grid points...")
    start_time = time.time()
    
    assignment_results = assign_objects_to_grid(
        table_coords, 
        grid_coords, 
        dust_results, 
        max_distance_deg=grid_radius_deg
    )
    
    step4_time = time.time() - start_time
    print(f"Step 4 completed in {step4_time:.1f} seconds")
    
    # Step 5: Create output table
    print("\n5. Creating output table...")
    start_time = time.time()
    
    ebv_df = create_ebv_table(table, assignment_results)
    
    # Save results
    output_file = os.path.join(output_dir, "ebv_results.csv")
    ebv_df.to_csv(output_file, index=False)
    print(f"Saved E(B-V) results to {output_file}")
    
    step5_time = time.time() - start_time
    print(f"Step 5 completed in {step5_time:.1f} seconds")
    
    # Step 6: Validation
    print("\n6. Validating results...")
    start_time = time.time()
    
    validation_results = validate_assignments(assignment_results, grid_radius_deg)
    
    print(f"Validation results:")
    print(f"  - Spatial coverage: {validation_results['coverage_fraction']:.4f}")
    print(f"  - Data coverage: {validation_results['data_coverage_fraction']:.4f}")
    print(f"  - Objects with E(B-V) data: {validation_results['objects_with_ebv_data']:,}")
    print(f"  - Objects without E(B-V) data: {validation_results['objects_without_ebv_data']:,}")
    print(f"  - Max distance found: {validation_results['max_distance_found']:.3f}°")
    print(f"  - Mean distance: {validation_results['mean_distance']:.3f}°")
    
    step6_time = time.time() - start_time
    print(f"Step 6 completed in {step6_time:.1f} seconds")
    
    # Summary
    total_time = step1_time + step2_time + step3_time + step4_time + step5_time + step6_time
    print(f"\n" + "=" * 60)
    print("PROCESSING COMPLETE")
    print("=" * 60)
    print(f"Total processing time: {total_time:.1f} seconds ({total_time/60:.1f} minutes)")
    print(f"Objects processed: {len(table):,}")
    print(f"Grid points used: {len(grid_coords):,}")
    print(f"DUST queries made: {len(dust_results):,}")
    print(f"Output file: {output_file}")
    
    # Compile results
    results = {
        'table': table,
        'coverage_analysis': coverage_analysis,
        'grid_coords': grid_coords,
        'dust_results': dust_results,
        'assignment_results': assignment_results,
        'ebv_dataframe': ebv_df,
        'validation_results': validation_results,
        'processing_times': {
            'step1_analysis': step1_time,
            'step2_grid': step2_time,
            'step3_dust': step3_time,
            'step4_assignment': step4_time,
            'step5_output': step5_time,
            'step6_validation': step6_time,
            'total': total_time
        }
    }
    
    return results


def process_ebv_reddening_batch(ecsv_path: str,
                               batch_size: int = 10000,
                               output_dir: str = "data/processed",
                               **kwargs) -> Dict[str, any]:
    """
    Process E(B-V) reddening values in batches for very large datasets.
    
    Parameters
    ----------
    ecsv_path : str
        Path to the ECSV file
    batch_size : int
        Number of objects to process per batch
    output_dir : str
        Directory to save results
    **kwargs
        Additional arguments passed to process_ebv_reddening
        
    Returns
    -------
    Dict[str, any]
        Processing results
    """
    print(f"Processing in batches of {batch_size:,} objects...")
    
    # Load full table
    table = Table.read(ecsv_path)
    n_objects = len(table)
    n_batches = int(np.ceil(n_objects / batch_size))
    
    print(f"Total objects: {n_objects:,}")
    print(f"Number of batches: {n_batches}")
    
    # Process each batch
    all_results = []
    
    for i in range(n_batches):
        start_idx = i * batch_size
        end_idx = min((i + 1) * batch_size, n_objects)
        
        print(f"\nProcessing batch {i+1}/{n_batches} (objects {start_idx:,} to {end_idx:,})")
        
        # Create batch table
        batch_table = table[start_idx:end_idx]
        
        # Save batch to temporary file
        batch_file = os.path.join(output_dir, f"batch_{i+1:03d}.ecsv")
        batch_table.write(batch_file, overwrite=True)
        
        # Process batch
        batch_results = process_ebv_reddening(
            batch_file, 
            output_dir=os.path.join(output_dir, f"batch_{i+1:03d}"),
            **kwargs
        )
        
        all_results.append(batch_results)
        
        # Clean up temporary file
        os.remove(batch_file)
    
    print(f"\nCompleted processing {n_batches} batches")
    
    return all_results
