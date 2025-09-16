#!/usr/bin/env python3
"""
Progress Monitoring Script

This script monitors the progress of the E(B-V) processing pipeline.
"""

import os
import json
import time
from datetime import datetime

def monitor_progress():
    """Monitor the progress of the processing pipeline."""
    output_dir = 'data/processed_full'
    dust_results_file = os.path.join(output_dir, 'dust_results.json')
    
    print("E(B-V) Processing Progress Monitor")
    print("=" * 50)
    
    while True:
        try:
            # Check if DUST results file exists
            if os.path.exists(dust_results_file):
                with open(dust_results_file, 'r') as f:
                    dust_data = json.load(f)
                
                n_dust_results = len(dust_data)
                print(f"[{datetime.now().strftime('%H:%M:%S')}] DUST queries completed: {n_dust_results}")
                
                # Check if processing is complete
                ebv_results_file = os.path.join(output_dir, 'ebv_results.csv')
                if os.path.exists(ebv_results_file):
                    # Count lines in CSV (subtract 1 for header)
                    with open(ebv_results_file, 'r') as f:
                        n_lines = sum(1 for line in f) - 1
                    
                    print(f"[{datetime.now().strftime('%H:%M:%S')}] Processing complete!")
                    print(f"Objects processed: {n_lines:,}")
                    break
            else:
                print(f"[{datetime.now().strftime('%H:%M:%S')}] Waiting for DUST queries to start...")
            
            time.sleep(30)  # Check every 30 seconds
            
        except KeyboardInterrupt:
            print("\nMonitoring stopped by user")
            break
        except Exception as e:
            print(f"Error monitoring progress: {e}")
            time.sleep(30)

if __name__ == "__main__":
    monitor_progress()

