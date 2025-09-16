#!/usr/bin/env python3
"""
Temperature Calculation Progress Checker

This script checks the current progress of temperature calculations
and provides statistics on completion and remaining work.
"""

import pandas as pd
import os
from datetime import datetime

def check_temperature_progress():
    """Check current temperature calculation progress."""
    
    print("=" * 60)
    print("TEMPERATURE CALCULATION PROGRESS CHECK")
    print("=" * 60)
    print(f"Check time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # File paths
    merged_table_path = "../../data/processed/merged_table.csv"
    temperature_results_path = "../../data/processed/temperature_results_t_bprp.csv"
    
    # Check if files exist
    if not os.path.exists(merged_table_path):
        print(f"❌ Merged table not found: {merged_table_path}")
        return
    
    if not os.path.exists(temperature_results_path):
        print(f"❌ Temperature results file not found: {temperature_results_path}")
        print("📝 No temperature calculations completed yet.")
        return
    
    # Load data
    print("\n📊 Loading data...")
    try:
        merged_df = pd.read_csv(merged_table_path)
        temp_results_df = pd.read_csv(temperature_results_path)
    except Exception as e:
        print(f"❌ Error loading data: {e}")
        return
    
    # Calculate statistics
    total_objects = len(merged_df)
    processed_objects = len(temp_results_df)
    remaining_objects = total_objects - processed_objects
    progress_percent = (processed_objects / total_objects) * 100
    
    # Batch statistics
    batch_size = 1000
    total_batches = (total_objects + batch_size - 1) // batch_size
    processed_batches = processed_objects // batch_size
    remaining_batches = total_batches - processed_batches
    
    # Display results
    print(f"\n📈 PROGRESS SUMMARY")
    print(f"   Total objects:      {total_objects:,}")
    print(f"   Processed objects:  {processed_objects:,}")
    print(f"   Remaining objects:  {remaining_objects:,}")
    print(f"   Progress:           {progress_percent:.1f}%")
    
    print(f"\n🔢 BATCH INFORMATION")
    print(f"   Batch size:         {batch_size:,}")
    print(f"   Total batches:      {total_batches:,}")
    print(f"   Processed batches:  {processed_batches:,}")
    print(f"   Remaining batches:  {remaining_batches:,}")
    
    if processed_objects > 0:
        last_source_id = temp_results_df['source_id'].iloc[-1]
        print(f"\n🆔 LAST PROCESSED")
        print(f"   Last source_id:     {last_source_id}")
        
        # Check data quality
        valid_temps = temp_results_df['T_bprp_ebv_sandf'].notna().sum()
        valid_percent = (valid_temps / processed_objects) * 100
        print(f"\n✅ DATA QUALITY")
        print(f"   Valid temperatures: {valid_temps:,}/{processed_objects:,} ({valid_percent:.1f}%)")
    
    # File sizes
    temp_file_size = os.path.getsize(temperature_results_path) / (1024 * 1024)  # MB
    print(f"\n💾 FILE INFORMATION")
    print(f"   Results file size:  {temp_file_size:.1f} MB")
    
    # Estimate remaining time
    if processed_objects > 0:
        # Get creation and modification times
        creation_time = os.path.getctime(temperature_results_path)
        modification_time = os.path.getmtime(temperature_results_path)
        
        # Calculate processing rate (objects per hour)
        time_elapsed = modification_time - creation_time
        if time_elapsed > 0:
            processing_rate = processed_objects / (time_elapsed / 3600)  # objects per hour
            estimated_hours = remaining_objects / processing_rate if processing_rate > 0 else 0
            
            print(f"\n⏱️  TIME ESTIMATES")
            print(f"   Processing rate:    {processing_rate:.0f} objects/hour")
            print(f"   Estimated time:     {estimated_hours:.1f} hours")
            print(f"   Estimated time:     {estimated_hours/24:.1f} days")
    
    # Recommendations
    print(f"\n💡 RECOMMENDATIONS")
    if remaining_objects > 0:
        print(f"   ✅ Run resume script to continue processing")
        print(f"   📂 Command: python scripts/temperature_calculation/calculate_temperatures_resume.py")
    else:
        print(f"   🎉 Temperature calculations are complete!")
    
    print("=" * 60)

if __name__ == "__main__":
    check_temperature_progress()