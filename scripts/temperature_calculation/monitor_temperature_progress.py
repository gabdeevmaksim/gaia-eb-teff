#!/usr/bin/env python3
"""
Monitor the progress of temperature calculations.
"""

import os
import time
import pandas as pd
from datetime import datetime

def monitor_progress():
    """Monitor the progress of temperature calculations."""
    
    output_file = 'data/processed/temperature_results_t_bprp.csv'
    log_dir = 'logs'
    
    print("Temperature Calculation Progress Monitor")
    print("=" * 50)
    
    while True:
        try:
            # Check if output file exists
            if os.path.exists(output_file):
                # Get file size
                file_size = os.path.getsize(output_file) / (1024 * 1024)  # MB
                
                # Count lines in output file
                with open(output_file, 'r') as f:
                    lines = f.readlines()
                    n_lines = len(lines) - 1  # Subtract header
                
                # Count successful calculations
                if n_lines > 0:
                    df = pd.read_csv(output_file)
                    success_counts = {}
                    for col in ['T_bprp_ebv_sandf', 'T_bprp_ebv_sfd', 'T_bprp_mean_ebv_sandf', 'T_bprp_mean_ebv_sfd']:
                        success_counts[col] = df[col].notna().sum()
                    
                    print(f"\n📊 Progress Update - {datetime.now().strftime('%H:%M:%S')}")
                    print(f"   Objects processed: {n_lines:,}")
                    print(f"   File size: {file_size:.1f} MB")
                    print(f"   Success rates:")
                    for col, count in success_counts.items():
                        rate = (count / n_lines) * 100 if n_lines > 0 else 0
                        print(f"     {col}: {count:,} ({rate:.1f}%)")
                else:
                    print(f"\n📊 Progress Update - {datetime.now().strftime('%H:%M:%S')}")
                    print(f"   File exists but no data yet...")
            else:
                print(f"\n📊 Progress Update - {datetime.now().strftime('%H:%M:%S')}")
                print(f"   Output file not found yet...")
            
            # Check for log files
            if os.path.exists(log_dir):
                log_files = [f for f in os.listdir(log_dir) if f.startswith('temperature_calculation_')]
                if log_files:
                    latest_log = max(log_files, key=lambda x: os.path.getmtime(os.path.join(log_dir, x)))
                    log_path = os.path.join(log_dir, latest_log)
                    print(f"   Latest log: {latest_log}")
                    
                    # Show last few lines of log
                    try:
                        with open(log_path, 'r') as f:
                            log_lines = f.readlines()
                            if len(log_lines) > 0:
                                print(f"   Last log entry: {log_lines[-1].strip()}")
                    except:
                        pass
            
            time.sleep(30)  # Check every 30 seconds
            
        except KeyboardInterrupt:
            print("\n\nMonitoring stopped by user.")
            break
        except Exception as e:
            print(f"\nError monitoring progress: {e}")
            time.sleep(30)

if __name__ == "__main__":
    monitor_progress()

