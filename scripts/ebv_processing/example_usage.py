#!/usr/bin/env python3
"""
Example usage of the dust_query module for querying E(B-V) reddening statistics.
"""

from .dust_query import query_dust_for_gaia_sources

def main():
    # Path to your ECSV file
    ecsv_file = "../../data/colours_of_eb_stars-result.ecsv"
    
    # Query DUST service for E(B-V) reddening statistics
    # Set max_sources=None to process all sources, or specify a number for testing
    results = query_dust_for_gaia_sources(ecsv_file, max_sources=10)
    
    # Print results
    print(f"Retrieved E(B-V) data for {len(results)} sources:")
    print("-" * 50)
    
    for source_id, stats in results.items():
        print(f"Gaia DR3 {source_id}:")
        print(f"  E(B-V) SandF (reference pixel): {stats.get('ebv_sandf', 'N/A'):.4f}")
        print(f"  E(B-V) SFD (reference pixel):   {stats.get('ebv_sfd', 'N/A'):.4f}")
        print(f"  E(B-V) SandF (mean):            {stats.get('mean_ebv_sandf', 'N/A'):.4f}")
        print(f"  E(B-V) SFD (mean):              {stats.get('mean_ebv_sfd', 'N/A'):.4f}")
        print()

if __name__ == "__main__":
    main()
