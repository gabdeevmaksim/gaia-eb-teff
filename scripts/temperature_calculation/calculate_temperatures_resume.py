#!/usr/bin/env python3
"""
Resume-enabled Temperature Calculation Script

This script can resume temperature calculations from where they were interrupted.
It checks for existing output files and continues from the last completed batch.
"""

import pandas as pd
import numpy as np
import sys
import os
import time
from datetime import datetime
import logging
from multiprocessing import Pool, cpu_count
import multiprocessing as mp

# Add paths for imports
sys.path.append('../..')
sys.path.append('.')

try:
    from colte_new import colte_new
except ImportError:
    from .colte_new import colte_new

def setup_logging():
    """Set up logging."""
    log_dir = "../../logs"
    os.makedirs(log_dir, exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = os.path.join(log_dir, f"temperature_calculation_resume_{timestamp}.log")
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler()
        ]
    )
    
    return log_file

def check_existing_progress(output_file):
    """
    Check existing temperature calculation progress.
    
    Parameters
    ----------
    output_file : str
        Path to the output CSV file
        
    Returns
    -------
    tuple
        (processed_objects_count, last_source_id_processed, existing_df)
    """
    if not os.path.exists(output_file):
        logging.info("No existing output file found. Starting from beginning.")
        return 0, None, None
    
    try:
        existing_df = pd.read_csv(output_file)
        processed_count = len(existing_df)
        last_source_id = existing_df['source_id'].iloc[-1] if processed_count > 0 else None
        
        logging.info(f"Found existing output with {processed_count:,} processed objects")
        logging.info(f"Last processed source_id: {last_source_id}")
        
        return processed_count, last_source_id, existing_df
        
    except Exception as e:
        logging.error(f"Error reading existing output file: {e}")
        logging.info("Starting from beginning due to error reading existing file.")
        return 0, None, None

def get_remaining_data(merged_df, processed_count):
    """
    Get the remaining data to process.
    
    Parameters
    ----------
    merged_df : pd.DataFrame
        Full merged table
    processed_count : int
        Number of objects already processed
        
    Returns
    -------
    pd.DataFrame
        Remaining data to process
    """
    if processed_count == 0:
        return merged_df.copy()
    
    # Skip the already processed objects
    remaining_df = merged_df.iloc[processed_count:].copy()
    logging.info(f"Skipping first {processed_count:,} objects (already processed)")
    logging.info(f"Remaining objects to process: {len(remaining_df):,}")
    
    return remaining_df

def calculate_t_bprp_batch(batch_data):
    """
    Calculate T_bprp for a batch of objects.
    
    Parameters
    ----------
    batch_data : tuple
        (batch_df, batch_num, total_batches)
        
    Returns
    -------
    list
        List of result dictionaries
    """
    batch_df, batch_num, total_batches = batch_data
    results = []
    
    # Filter valid objects first
    valid_mask = (
        (batch_df['gg'].notna()) & 
        (batch_df['bp'].notna()) & 
        (batch_df['rp'].notna()) &
        (batch_df['bp'] >= 5) & 
        (batch_df['rp'] >= 5)
    )
    
    valid_df = batch_df[valid_mask].copy()
    logging.info(f"  Valid objects: {len(valid_df)}/{len(batch_df)}")
    
    # Process each valid object
    for idx, (_, row) in enumerate(valid_df.iterrows()):
        if (idx + 1) % 50 == 0:
            logging.info(f"  Processed {idx + 1}/{len(valid_df)} objects in batch {batch_num}")
        
        try:
            sid = int(row['source_id'])
            logg = float(row['logg_used'])
            feh = float(row['feh_used'])
            gg = float(row['gg'])
            bp = float(row['bp'])
            rp = float(row['rp'])
            
            # Calculate temperatures with 4 different E(B-V) values
            ebv_values = {
                'ebv_sandf': row.get('ebv_sandf', 0.0),
                'ebv_sfd': row.get('ebv_sfd', 0.0),
                'mean_ebv_sandf': row.get('mean_ebv_sandf', 0.0),
                'mean_ebv_sfd': row.get('mean_ebv_sfd', 0.0)
            }
            
            result = {
                'source_id': sid,
                'logg_used': logg,
                'feh_used': feh,
                'data_type': row.get('data_type', 'unknown')
            }
            
            # Calculate T_bprp for each E(B-V) value
            for ebv_key, ebv_val in ebv_values.items():
                if pd.isna(ebv_val):
                    ebv_val = 0.0
                
                try:
                    # Call colte_new function
                    temp_result = colte_new(
                        sid=sid,
                        logg=logg,
                        feh=feh,
                        gg=gg,
                        bp=bp,
                        rp=rp,
                        j2=None,  # No infrared data
                        h2=None,
                        k2=None,
                        ebv=ebv_val,
                        DR3=True,
                        outfile=False  # Don't write to file
                    )
                    
                    # Extract T_bprp from the result
                    if temp_result is not None and len(temp_result) > 0:
                        # Assuming the result contains T_bprp as the first temperature
                        t_bprp = temp_result[0] if isinstance(temp_result, (list, np.ndarray)) else temp_result
                        result[f'T_bprp_{ebv_key}'] = float(t_bprp)
                    else:
                        result[f'T_bprp_{ebv_key}'] = np.nan
                        
                except Exception as e:
                    logging.warning(f"Error calculating T_bprp for {sid} with {ebv_key}={ebv_val}: {e}")
                    result[f'T_bprp_{ebv_key}'] = np.nan
            
            results.append(result)
            
        except Exception as e:
            logging.error(f"Error processing object {row.get('source_id', 'unknown')}: {e}")
            continue
    
    return results

def main():
    """Main temperature calculation function with resume capability."""
    
    # Set up logging
    log_file = setup_logging()
    logging.info("Starting temperature calculation with resume capability")
    
    # File paths
    merged_table_path = "../../data/processed/merged_table.csv"
    output_file = "../../data/processed/temperature_results_t_bprp.csv"
    
    # Check if merged table exists
    if not os.path.exists(merged_table_path):
        logging.error(f"Merged table not found: {merged_table_path}")
        return
    
    # Load merged table
    logging.info(f"Loading merged table: {merged_table_path}")
    merged_df = pd.read_csv(merged_table_path)
    logging.info(f"Loaded {len(merged_df):,} objects")
    
    # Check existing progress
    processed_count, last_source_id, existing_df = check_existing_progress(output_file)
    
    # Get remaining data to process
    remaining_df = get_remaining_data(merged_df, processed_count)
    
    if len(remaining_df) == 0:
        logging.info("All objects have been processed!")
        return
    
    # Calculate batches
    batch_size = 1000
    total_objects = len(remaining_df)
    total_batches = (total_objects + batch_size - 1) // batch_size
    
    logging.info(f"Processing {total_objects:,} remaining objects in {total_batches} batches of {batch_size}")
    
    # Process in batches
    start_batch = (processed_count // batch_size) + 1
    all_results = []
    
    for batch_num in range(total_batches):
        actual_batch_num = start_batch + batch_num
        start_idx = batch_num * batch_size
        end_idx = min(start_idx + batch_size, total_objects)
        
        batch_df = remaining_df.iloc[start_idx:end_idx].copy()
        
        logging.info(f"Processing batch {actual_batch_num}/{start_batch + total_batches - 1} ({len(batch_df)} objects)")
        
        # Process batch
        batch_results = calculate_t_bprp_batch((batch_df, actual_batch_num, start_batch + total_batches - 1))
        all_results.extend(batch_results)
        
        # Save intermediate results every 10 batches or at the end
        if (batch_num + 1) % 10 == 0 or batch_num == total_batches - 1:
            # Combine with existing results if any
            if existing_df is not None:
                new_results_df = pd.DataFrame(all_results)
                combined_df = pd.concat([existing_df, new_results_df], ignore_index=True)
            else:
                combined_df = pd.DataFrame(all_results)
            
            # Save to file
            combined_df.to_csv(output_file, index=False)
            current_total = processed_count + len(all_results)
            logging.info(f"Saved intermediate results: {current_total:,} objects")
            
            # Update existing_df for next iteration
            existing_df = combined_df.copy()
            all_results = []  # Clear results to save memory
    
    logging.info("Temperature calculation completed!")
    logging.info(f"Results saved to: {output_file}")
    logging.info(f"Log file: {log_file}")

if __name__ == "__main__":
    main()