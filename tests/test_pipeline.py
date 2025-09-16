#!/usr/bin/env python3
"""
Test script for the E(B-V) processing pipeline.
"""

import sys
import os
sys.path.append('src')

from src.ebv_processing.main import process_ebv_reddening
from src.ebv_processing.coordinate_analysis import analyze_coordinate_coverage
from src.ebv_processing.hexagonal_grid import create_adaptive_hexagonal_grid

def test_small_dataset():
    """Test with a small subset of the data."""
    print("Testing E(B-V) processing pipeline with small dataset...")
    
    # First, create a small test dataset
    from astropy.table import Table
    import numpy as np
    
    print("Creating small test dataset...")
    table = Table.read('data/colours_of_eb_stars-result.ecsv')
    small_table = table[:100]  # Take first 100 objects
    small_table.write('data/test_small.ecsv', overwrite=True)
    
    # Process small dataset
    results = process_ebv_reddening(
        'data/test_small.ecsv',
        output_dir='data/processed_test',
        max_workers=2,
        save_intermediate=True,
        load_existing=False
    )
    
    print("\nTest completed successfully!")
    print(f"Processed {len(results['table'])} objects")
    print(f"Used {len(results['grid_coords'])} grid points")
    print(f"Retrieved E(B-V) data for {len(results['dust_results'])} grid points")
    
    # Print some statistics
    validation = results['validation_results']
    print(f"\nValidation results:")
    print(f"  - Spatial coverage: {validation['coverage_fraction']:.4f}")
    print(f"  - Data coverage: {validation['data_coverage_fraction']:.4f}")
    print(f"  - Objects with E(B-V) data: {validation['objects_with_ebv_data']}")
    
    return results

if __name__ == "__main__":
    test_small_dataset()
