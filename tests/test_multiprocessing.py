#!/usr/bin/env python3
"""
Test the multiprocessing temperature calculation.
"""

import subprocess
import time
import os

def test_multiprocessing():
    """Test the multiprocessing functionality."""
    
    print("Testing multiprocessing temperature calculation...")
    print("="*60)
    
    # Test with different numbers of processes
    test_cases = [
        {"processes": 1, "desc": "Single process"},
        {"processes": 2, "desc": "2 processes"},
        {"processes": 4, "desc": "4 processes"},
    ]
    
    for case in test_cases:
        processes = case["processes"]
        desc = case["desc"]
        
        print(f"\n--- {desc} ---")
        
        # Run the test
        start_time = time.time()
        
        cmd = [
            "python", "calculate_temperatures_final.py",
            "--test",
            "--processes", str(processes),
            "--batch-size", "50"
        ]
        
        print(f"Running: {' '.join(cmd)}")
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            
            end_time = time.time()
            duration = end_time - start_time
            
            if result.returncode == 0:
                print(f"✅ SUCCESS: {desc} completed in {duration:.1f} seconds")
                
                # Check if output file was created
                if os.path.exists('data/processed/temperature_results_t_bprp.csv'):
                    with open('data/processed/temperature_results_t_bprp.csv', 'r') as f:
                        lines = f.readlines()
                        print(f"   Output file has {len(lines)} lines")
                else:
                    print("   ⚠️  No output file created")
            else:
                print(f"❌ FAILED: {desc}")
                print(f"   Return code: {result.returncode}")
                print(f"   Error: {result.stderr}")
                
        except subprocess.TimeoutExpired:
            print(f"⏰ TIMEOUT: {desc} took too long")
        except Exception as e:
            print(f"❌ ERROR: {desc} - {e}")
    
    print("\n" + "="*60)
    print("Multiprocessing test completed!")

if __name__ == "__main__":
    test_multiprocessing()

