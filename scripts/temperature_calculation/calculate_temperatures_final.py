#!/usr/bin/env python3
"""
Final temperature calculation script.

For each object, calculates T_bprp using 4 different E(B-V) values.
Output: one line per object with 4 temperature columns.
"""

import pandas as pd
import numpy as np
try:
    from .colte_new import colte_new
except ImportError:
    from colte_new import colte_new
import os
import time
from datetime import datetime
import logging
from multiprocessing import Pool, cpu_count
import multiprocessing as mp

def setup_logging():
    """Set up logging."""
    log_dir = "../../logs"
    os.makedirs(log_dir, exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = os.path.join(log_dir, f"temperature_calculation_{timestamp}.log")
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler()
        ]
    )
    
    return log_file

def calculate_t_bprp_single(sid, logg, feh, gg, bp, rp, ebv):
    """
    Calculate T_bprp for a single object with given parameters.
    
    Parameters
    ----------
    sid : int
        Source ID
    logg : float
        Surface gravity
    feh : float
        Metallicity
    gg : float
        Gaia G magnitude
    bp : float
        Gaia BP magnitude
    rp : float
        Gaia RP magnitude
    ebv : float
        E(B-V) reddening
        
    Returns
    -------
    float or None
        T_bprp temperature or None if calculation failed
    """
    try:
        # Create temporary file
        temp_file = f"temp_colte_{sid}_{int(time.time())}.csv"
        
        # Call colte_new with only Gaia data
        result = colte_new(
            sid=sid,
            logg=logg,
            feh=feh,
            gg=gg,
            bp=bp,
            rp=rp,
            j2=None,  # No infrared data
            h2=None,
            k2=None,
            ebv=ebv,
            DR3=True,
            outfile=temp_file
        )

        # If colte returns False, it means no star passed quality requirements
        if not result:
            # Clean up temp file if it exists
            if os.path.exists(temp_file):
                os.remove(temp_file)
            return None
        
        # Read the result file
        if os.path.exists(temp_file):
            with open(temp_file, 'r') as f:
                lines = f.readlines()
                # Skip header line, get data line
                if len(lines) > 1:
                    data_line = lines[1].strip()

                    # Check if the line contains the error message
                    if "No star passes quality requirements" in data_line:
                        os.remove(temp_file)
                        return None

                    parts = data_line.split(',')
                    if len(parts) >= 5:  # Should have at least sid,logg,feh,ebv,T_bprp
                        t_bprp = parts[4]  # T_bprp is the 5th column
                        try:
                            t_bprp_val = float(t_bprp)
                            # Clean up temp file
                            os.remove(temp_file)
                            return t_bprp_val
                        except ValueError:
                            # Clean up temp file
                            os.remove(temp_file)
                            return None
                else:
                    # No data line found
                    os.remove(temp_file)
                    return None
            # Clean up temp file if still exists
            if os.path.exists(temp_file):
                os.remove(temp_file)
        
        return None
        
    except Exception as e:
        logging.warning(f"Error calculating T_bprp for {sid}: {e}")
        return None

def process_batch_worker(args):
    """
    Worker function for multiprocessing.
    
    Parameters
    ----------
    args : tuple
        (batch_df, batch_idx, total_batches)
        
    Returns
    -------
    tuple
        (batch_idx, results_df)
    """
    batch_df, batch_idx, total_batches = args
    
    print(f"Processing batch {batch_idx + 1}/{total_batches} ({len(batch_df)} objects)")
    
    results = []
    ebv_variants = ['ebv_sandf', 'ebv_sfd', 'mean_ebv_sandf', 'mean_ebv_sfd']
    
    for idx, row in batch_df.iterrows():
        source_id = row['source_id']
        
        # Determine logg and feh values
        if pd.notna(row['logg_gaia']) and pd.notna(row['mh_gaia']):
            # Use original data
            logg = row['logg_gaia']
            feh = row['mh_gaia']
            data_type = 'original'
        else:
            # Use default values
            logg = 4.0
            feh = 0.0
            data_type = 'default'
        
        # Get photometry
        gg = row['g']
        bp = row['bp']
        rp = row['rp']
        
        # Skip if essential photometry is missing
        if pd.isna(gg) or pd.isna(bp) or pd.isna(rp):
            print(f"Skipping {source_id}: missing photometry")
            result_row = {
                'source_id': source_id,
                'logg_used': logg,
                'feh_used': feh,
                'data_type': data_type,
                'T_bprp_ebv_sandf': None,
                'T_bprp_ebv_sfd': None,
                'T_bprp_mean_ebv_sandf': None,
                'T_bprp_mean_ebv_sfd': None
            }
            results.append(result_row)
            continue
        
        # Calculate temperatures for each E(B-V) variant
        temperatures = {}
        for ebv_var in ebv_variants:
            ebv_value = row[ebv_var]
            
            if pd.isna(ebv_value) or ebv_value < 0:
                temperatures[f'T_bprp_{ebv_var}'] = None
                continue
            
            t_bprp = calculate_t_bprp_single(
                source_id, logg, feh, gg, bp, rp, ebv_value
            )
            temperatures[f'T_bprp_{ebv_var}'] = t_bprp
        
        # Create result row
        result_row = {
            'source_id': source_id,
            'logg_used': logg,
            'feh_used': feh,
            'data_type': data_type,
            **temperatures
        }
        results.append(result_row)
        
        # Progress update every 100 objects
        if (idx + 1) % 100 == 0:
            print(f"  Processed {idx + 1}/{len(batch_df)} objects in batch {batch_idx + 1}")
    
    return batch_idx, pd.DataFrame(results)

def process_batch(batch_df, batch_idx, total_batches):
    """
    Process a single batch of objects (single-threaded version for compatibility).
    
    Parameters
    ----------
    batch_df : pd.DataFrame
        Batch of objects to process
    batch_idx : int
        Batch index
    total_batches : int
        Total number of batches
        
    Returns
    -------
    pd.DataFrame
        Results with temperature calculations
    """
    logging.info(f"Processing batch {batch_idx + 1}/{total_batches} ({len(batch_df)} objects)")
    
    results = []
    ebv_variants = ['ebv_sandf', 'ebv_sfd', 'mean_ebv_sandf', 'mean_ebv_sfd']
    
    for idx, row in batch_df.iterrows():
        source_id = row['source_id']
        
        # Determine logg and feh values
        if pd.notna(row['logg_gaia']) and pd.notna(row['mh_gaia']):
            # Use original data
            logg = row['logg_gaia']
            feh = row['mh_gaia']
            data_type = 'original'
        else:
            # Use default values
            logg = 4.0
            feh = 0.0
            data_type = 'default'
        
        # Get photometry
        gg = row['g']
        bp = row['bp']
        rp = row['rp']
        
        # Skip if essential photometry is missing
        if pd.isna(gg) or pd.isna(bp) or pd.isna(rp):
            logging.warning(f"Skipping {source_id}: missing photometry")
            result_row = {
                'source_id': source_id,
                'logg_used': logg,
                'feh_used': feh,
                'data_type': data_type,
                'T_bprp_ebv_sandf': None,
                'T_bprp_ebv_sfd': None,
                'T_bprp_mean_ebv_sandf': None,
                'T_bprp_mean_ebv_sfd': None
            }
            results.append(result_row)
            continue
        
        # Calculate temperatures for each E(B-V) variant
        temperatures = {}
        for ebv_var in ebv_variants:
            ebv_value = row[ebv_var]
            
            if pd.isna(ebv_value) or ebv_value < 0:
                temperatures[f'T_bprp_{ebv_var}'] = None
                continue
            
            t_bprp = calculate_t_bprp_single(
                source_id, logg, feh, gg, bp, rp, ebv_value
            )
            temperatures[f'T_bprp_{ebv_var}'] = t_bprp
        
        # Create result row
        result_row = {
            'source_id': source_id,
            'logg_used': logg,
            'feh_used': feh,
            'data_type': data_type,
            **temperatures
        }
        results.append(result_row)
        
        # Progress update every 100 objects
        if (idx + 1) % 100 == 0:
            logging.info(f"  Processed {idx + 1}/{len(batch_df)} objects in batch {batch_idx + 1}")
    
    return pd.DataFrame(results)

def main():
    """Main processing function."""
    import argparse
    
    # Parse command line arguments
    parser = argparse.ArgumentParser(description='Calculate stellar temperatures using colte_new')
    parser.add_argument('--processes', type=int, default=None, 
                       help='Number of parallel processes (default: min(8, cpu_count()))')
    parser.add_argument('--batch-size', type=int, default=1000,
                       help='Batch size for processing (default: 1000)')
    parser.add_argument('--test', action='store_true',
                       help='Run a small test with first 100 objects')
    
    args = parser.parse_args()
    
    print("="*80)
    print("TEMPERATURE CALCULATION - T_bprp ONLY (MULTIPROCESSING)")
    print("="*80)
    print(f"Start time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*80)
    
    # Setup logging
    log_file = setup_logging()
    logging.info("Starting temperature calculation")
    
    # Load merged table
    merged_table_path = 'data/processed/merged_table.csv'
    if not os.path.exists(merged_table_path):
        logging.error(f"Merged table not found: {merged_table_path}")
        return 1
    
    logging.info(f"Loading merged table: {merged_table_path}")
    merged_df = pd.read_csv(merged_table_path)
    logging.info(f"Loaded {len(merged_df):,} objects")
    
    # Process in batches
    batch_size = args.batch_size
    n_objects = len(merged_df)
    
    # Test mode: use only first 100 objects
    if args.test:
        n_objects = min(100, n_objects)
        merged_df = merged_df.head(n_objects)
        print(f"TEST MODE: Processing only {n_objects} objects")
    
    n_batches = int(np.ceil(n_objects / batch_size))
    
    # Determine number of processes
    if args.processes is not None:
        n_processes = min(args.processes, cpu_count())
    else:
        n_processes = min(cpu_count(), 8)  # Use up to 8 cores, but not more than available
    
    logging.info(f"Processing {n_objects:,} objects in {n_batches} batches of {batch_size:,}")
    logging.info(f"Using {n_processes} parallel processes")
    
    # Create output file
    output_file = 'data/processed/temperature_results_t_bprp.csv'
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    
    # Prepare batch arguments for multiprocessing
    batch_args = []
    for batch_idx in range(n_batches):
        start_idx = batch_idx * batch_size
        end_idx = min((batch_idx + 1) * batch_size, n_objects)
        batch_df = merged_df.iloc[start_idx:end_idx].copy()
        batch_args.append((batch_df, batch_idx, n_batches))
    
    # Process batches with multiprocessing
    all_results = []
    start_time = time.time()
    
    if n_processes > 1:
        logging.info(f"Starting multiprocessing with {n_processes} processes...")
        
        # Process in chunks to avoid memory issues
        chunk_size = max(1, n_batches // (n_processes * 2))  # Process in smaller chunks
        
        for chunk_start in range(0, n_batches, chunk_size):
            chunk_end = min(chunk_start + chunk_size, n_batches)
            chunk_args = batch_args[chunk_start:chunk_end]
            
            logging.info(f"Processing batches {chunk_start + 1}-{chunk_end} of {n_batches}")
            
            with Pool(processes=n_processes) as pool:
                chunk_results = pool.map(process_batch_worker, chunk_args)
            
            # Sort results by batch index and add to all_results
            chunk_results.sort(key=lambda x: x[0])
            for batch_idx, batch_df in chunk_results:
                all_results.append(batch_df)
            
            # Save intermediate results
            if len(all_results) > 0:
                combined_results = pd.concat(all_results, ignore_index=True)
                combined_results.to_csv(output_file, index=False)
                logging.info(f"Saved intermediate results: {len(combined_results):,} objects")
    else:
        logging.info("Using single-threaded processing...")
        for batch_idx in range(n_batches):
            start_idx = batch_idx * batch_size
            end_idx = min((batch_idx + 1) * batch_size, n_objects)
            
            batch_df = merged_df.iloc[start_idx:end_idx].copy()
            
            # Process batch
            batch_results = process_batch(batch_df, batch_idx, n_batches)
            all_results.append(batch_results)
            
            # Save intermediate results every 10 batches
            if (batch_idx + 1) % 10 == 0:
                combined_results = pd.concat(all_results, ignore_index=True)
                combined_results.to_csv(output_file, index=False)
                logging.info(f"Saved intermediate results: {len(combined_results):,} objects")
    
    # Combine all results
    logging.info("Combining all results...")
    final_results = pd.concat(all_results, ignore_index=True)
    
    # Save final results
    final_results.to_csv(output_file, index=False)
    
    total_time = time.time() - start_time
    
    # Print summary
    print(f"\n🎉 SUCCESS! Temperature calculation completed")
    print(f"📊 Results saved to: {output_file}")
    print(f"📝 Log file: {log_file}")
    print(f"⏱️  Total time: {total_time:.1f} seconds")
    print(f"📈 Objects processed: {len(final_results):,}")
    
    # Count successful calculations
    success_counts = {}
    for ebv_var in ['ebv_sandf', 'ebv_sfd', 'mean_ebv_sandf', 'mean_ebv_sfd']:
        col_name = f'T_bprp_{ebv_var}'
        success_count = final_results[col_name].notna().sum()
        success_counts[ebv_var] = success_count
        print(f"  {ebv_var}: {success_count:,} successful calculations")
    
    return 0

if __name__ == "__main__":
    exit_code = main()
    exit(exit_code)
