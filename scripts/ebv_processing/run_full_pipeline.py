#!/usr/bin/env python3
"""
Full E(B-V) Processing Pipeline Script

This script processes all 2.18M objects in the ECSV file using the hexagonal grid approach.
Expected processing time: 2-3 hours (vs 37 days for individual queries).
"""

import sys
import os
import time
import logging
from datetime import datetime

# Add src to path
sys.path.append('../../src')

from src.ebv_processing import process_ebv_reddening

def setup_logging():
    """Set up logging for the processing pipeline."""
    log_dir = "../../logs"
    os.makedirs(log_dir, exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = os.path.join(log_dir, f"ebv_processing_{timestamp}.log")
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler(sys.stdout)
        ]
    )
    
    return log_file

def main():
    """Main processing function."""
    print("=" * 80)
    print("E(B-V) REDDENING PROCESSING PIPELINE")
    print("=" * 80)
    print(f"Start time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("Processing all 2.18M objects using hexagonal grid approach")
    print("Expected processing time: 2-3 hours")
    print("=" * 80)
    
    # Setup logging
    log_file = setup_logging()
    logging.info("Starting E(B-V) processing pipeline")
    
    # Check if input file exists
    input_file = 'data/colours_of_eb_stars-result.ecsv'
    if not os.path.exists(input_file):
        logging.error(f"Input file not found: {input_file}")
        return 1
    
    # Create output directory
    output_dir = 'data/processed_full'
    os.makedirs(output_dir, exist_ok=True)
    
    try:
        # Record start time
        start_time = time.time()
        
        # Process all objects
        logging.info("Starting full processing pipeline...")
        results = process_ebv_reddening(
            input_file,
            output_dir=output_dir,
            grid_radius_deg=2.0,
            max_workers=5,
            save_intermediate=True,
            load_existing=False
        )
        
        # Calculate total time
        total_time = time.time() - start_time
        hours = total_time / 3600
        
        # Log completion
        logging.info("=" * 80)
        logging.info("PROCESSING COMPLETED SUCCESSFULLY!")
        logging.info("=" * 80)
        logging.info(f"Total processing time: {total_time:.1f} seconds ({hours:.2f} hours)")
        logging.info(f"Objects processed: {len(results['table']):,}")
        logging.info(f"Grid points used: {len(results['grid_coords']):,}")
        logging.info(f"DUST queries made: {len(results['dust_results']):,}")
        logging.info(f"Output file: {os.path.join(output_dir, 'ebv_results.csv')}")
        
        # Print validation results
        validation = results['validation_results']
        logging.info(f"Validation results:")
        logging.info(f"  - Spatial coverage: {validation['coverage_fraction']:.4f}")
        logging.info(f"  - Data coverage: {validation['data_coverage_fraction']:.4f}")
        logging.info(f"  - Objects with E(B-V) data: {validation['objects_with_ebv_data']:,}")
        logging.info(f"  - Objects without E(B-V) data: {validation['objects_without_ebv_data']:,}")
        logging.info(f"  - Max distance found: {validation['max_distance_found']:.3f}°")
        logging.info(f"  - Mean distance: {validation['mean_distance']:.3f}°")
        
        # Print performance summary
        times = results['processing_times']
        logging.info(f"Performance breakdown:")
        logging.info(f"  - Coordinate analysis: {times['step1_analysis']:.1f}s")
        logging.info(f"  - Grid generation: {times['step2_grid']:.1f}s")
        logging.info(f"  - DUST queries: {times['step3_dust']:.1f}s")
        logging.info(f"  - Object assignment: {times['step4_assignment']:.1f}s")
        logging.info(f"  - Output creation: {times['step5_output']:.1f}s")
        logging.info(f"  - Validation: {times['step6_validation']:.1f}s")
        
        print(f"\n🎉 SUCCESS! Processing completed in {hours:.2f} hours")
        print(f"📊 Results saved to: {os.path.join(output_dir, 'ebv_results.csv')}")
        print(f"📝 Log file: {log_file}")
        
        return 0
        
    except KeyboardInterrupt:
        logging.warning("Processing interrupted by user")
        print("\n⚠️  Processing interrupted by user")
        return 1
        
    except Exception as e:
        logging.error(f"Error during processing: {str(e)}")
        print(f"\n❌ Error during processing: {str(e)}")
        return 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)

