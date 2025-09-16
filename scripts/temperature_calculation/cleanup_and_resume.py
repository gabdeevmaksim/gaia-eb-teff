#!/usr/bin/env python3
"""
Cleanup and Resume Temperature Calculations

This script cleans up invalid entries from the temperature results file
and resumes processing from the correct point.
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
    log_dir = "logs"
    os.makedirs(log_dir, exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = os.path.join(log_dir, f"temperature_cleanup_resume_{timestamp}.log")
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler()
        ]
    )
    
    return log_file

def cleanup_results_file(results_file):
    """
    Clean up the results file by removing invalid entries and finding safe resume point.
    
    Parameters
    ----------
    results_file : str
        Path to the temperature results file
        
    Returns
    -------
    tuple
        (cleaned_df, resume_row_index, resume_batch)
    """
    logging.info(f"Loading results file: {results_file}")
    df = pd.read_csv(results_file)
    logging.info(f"Original file has {len(df):,} rows")
    
    # Find last valid temperature entry
    valid_temp_mask = df['T_bprp_ebv_sandf'].notna()
    if not valid_temp_mask.any():
        logging.warning("No valid temperatures found in results file!")
        return pd.DataFrame(), 0, 1
    
    last_valid_idx = valid_temp_mask[::-1].idxmax()
    logging.info(f"Last valid temperature at row {last_valid_idx + 1}")
    logging.info(f"Last valid source_id: {df.iloc[last_valid_idx]['source_id']}")
    
    # Calculate safe resume point (start of batch containing last valid entry)
    batch_size = 1000
    last_valid_batch = last_valid_idx // batch_size
    safe_resume_batch = last_valid_batch  # Resume from the same batch to reprocess partially completed batch
    safe_resume_row = safe_resume_batch * batch_size
    
    logging.info(f"Last valid entry was in batch {last_valid_batch + 1}")
    logging.info(f"Will resume from batch {safe_resume_batch + 1} (row {safe_resume_row + 1})")
    
    # Keep only the safely completed entries
    cleaned_df = df.iloc[:safe_resume_row].copy()
    removed_rows = len(df) - len(cleaned_df)
    
    logging.info(f"Cleaned results: keeping {len(cleaned_df):,} rows, removing {removed_rows:,} rows")
    
    return cleaned_df, safe_resume_row, safe_resume_batch + 1

def calculate_t_bprp_single(args):
    """Calculate T_bprp for a single object."""
    row_data = args
    
    try:
        sid = int(row_data['source_id'])
        # Use logg_gaia if available, otherwise use default value
        logg = float(row_data.get('logg_gaia', row_data.get('logg_default_4', 4.0)))
        # Use mh_gaia if available, otherwise use default value  
        feh = float(row_data.get('mh_gaia', row_data.get('feh_default', 0.0)))
        gg = float(row_data['g'])
        bp = float(row_data['bp'])
        rp = float(row_data['rp'])
        
        # E(B-V) values
        ebv_values = {
            'ebv_sandf': row_data.get('ebv_sandf', 0.0),
            'ebv_sfd': row_data.get('ebv_sfd', 0.0),
            'mean_ebv_sandf': row_data.get('mean_ebv_sandf', 0.0),
            'mean_ebv_sfd': row_data.get('mean_ebv_sfd', 0.0)
        }
        
        result = {
            'source_id': sid,
            'logg_used': logg,
            'feh_used': feh,
            'data_type': 'original' if not pd.isna(row_data.get('logg_gaia')) else 'default'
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
                if temp_result is not None and hasattr(temp_result, '__len__') and len(temp_result) > 0:
                    if isinstance(temp_result, dict):
                        t_bprp = temp_result.get('T_bprp', np.nan)
                    elif isinstance(temp_result, (list, np.ndarray)):
                        t_bprp = temp_result[0] if len(temp_result) > 0 else np.nan
                    else:
                        t_bprp = temp_result
                    
                    result[f'T_bprp_{ebv_key}'] = float(t_bprp) if not pd.isna(t_bprp) else np.nan
                else:
                    result[f'T_bprp_{ebv_key}'] = np.nan
                    
            except Exception as e:
                logging.warning(f"Error calculating T_bprp for {sid} with {ebv_key}={ebv_val}: {e}")
                result[f'T_bprp_{ebv_key}'] = np.nan
        
        return result
        
    except Exception as e:
        logging.error(f"Error processing object {row_data.get('source_id', 'unknown')}: {e}")
        return None

def process_batch(batch_data):
    """Process a batch of objects with multiprocessing."""
    batch_df, batch_num, total_batches = batch_data
    
    logging.info(f"Processing batch {batch_num}/{total_batches} ({len(batch_df)} objects)")
    
    # Filter valid objects
    valid_mask = (
        (batch_df['g'].notna()) & 
        (batch_df['bp'].notna()) & 
        (batch_df['rp'].notna()) &
        (batch_df['bp'] >= 5) & 
        (batch_df['rp'] >= 5)
    )
    
    valid_df = batch_df[valid_mask].copy()
    logging.info(f"  Valid objects: {len(valid_df)}/{len(batch_df)}")
    
    if len(valid_df) == 0:
        return []
    
    # Process sequentially (more reliable than multiprocessing)
    results = []
    for idx, (_, row) in enumerate(valid_df.iterrows()):
        if (idx + 1) % 50 == 0:
            logging.info(f"  Processed {idx + 1}/{len(valid_df)} objects in batch {batch_num}")
        
        result = calculate_t_bprp_single(row.to_dict())
        if result is not None:
            results.append(result)
    
    logging.info(f"  Successfully processed: {len(results)}/{len(valid_df)}")
    
    return results

def main():
    """Main function to cleanup and resume temperature calculations."""
    
    log_file = setup_logging()
    logging.info("Starting cleanup and resume of temperature calculations")
    
    # File paths
    merged_table_path = "data/processed/merged_table.csv"
    results_file = "data/processed/temperature_results_t_bprp.csv"
    backup_file = f"data/processed/temperature_results_t_bprp_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    
    # Check files exist
    if not os.path.exists(merged_table_path):
        logging.error(f"Merged table not found: {merged_table_path}")
        return
    
    if not os.path.exists(results_file):
        logging.error(f"Results file not found: {results_file}")
        return
    
    # Backup original results file
    logging.info(f"Creating backup: {backup_file}")
    import shutil
    shutil.copy2(results_file, backup_file)
    
    # Cleanup results file
    cleaned_df, resume_row, resume_batch = cleanup_results_file(results_file)
    
    # Save cleaned results
    cleaned_df.to_csv(results_file, index=False)
    logging.info(f"Saved cleaned results file with {len(cleaned_df):,} valid entries")
    
    # Load merged table
    logging.info(f"Loading merged table: {merged_table_path}")
    merged_df = pd.read_csv(merged_table_path)
    logging.info(f"Loaded {len(merged_df):,} total objects")
    
    # Get remaining data to process
    remaining_df = merged_df.iloc[resume_row:].copy()
    logging.info(f"Remaining objects to process: {len(remaining_df):,}")
    
    if len(remaining_df) == 0:
        logging.info("No remaining objects to process!")
        return
    
    # Process in batches
    batch_size = 1000
    total_batches = (len(remaining_df) + batch_size - 1) // batch_size
    
    logging.info(f"Processing {len(remaining_df):,} objects in {total_batches} batches")
    
    all_results = []
    
    for batch_idx in range(total_batches):
        start_idx = batch_idx * batch_size
        end_idx = min(start_idx + batch_size, len(remaining_df))
        batch_df = remaining_df.iloc[start_idx:end_idx].copy()
        
        actual_batch_num = resume_batch + batch_idx
        batch_results = process_batch((batch_df, actual_batch_num, resume_batch + total_batches - 1))
        all_results.extend(batch_results)
        
        # Save intermediate results every 1 batch
        if (batch_idx + 1) % 1 == 0 or batch_idx == total_batches - 1:
            if all_results:
                new_results_df = pd.DataFrame(all_results)
                combined_df = pd.concat([cleaned_df, new_results_df], ignore_index=True)
                combined_df.to_csv(results_file, index=False)
                
                total_processed = len(combined_df)
                logging.info(f"Saved intermediate results: {total_processed:,} total objects")
                
                # Update for next iteration
                cleaned_df = combined_df.copy()
                all_results = []
    
    logging.info("Temperature calculation resumed and completed!")
    logging.info(f"Results saved to: {results_file}")
    logging.info(f"Backup saved to: {backup_file}")
    logging.info(f"Log file: {log_file}")

if __name__ == "__main__":
    main()