#!/usr/bin/env python3
"""
Function to query DUST service for E(B-V) reddening statistics using Gaia source IDs.
"""

import requests
import xml.etree.ElementTree as ET
from astropy.table import Table
from typing import Dict, List, Optional
import time


def get_ebv_reddening_stats(table: Table, source_ids: List[int], regsize: int = 2) -> Dict[int, Dict[str, float]]:
    """
    Query DUST service for E(B-V) reddening statistics for given Gaia source IDs.
    
    Parameters
    ----------
    table : Table
        Astropy table containing source_id, ra, and dec columns
    source_ids : List[int]
        List of Gaia source IDs to query
    regsize : int, optional
        Region size for the query (default: 2)
        
    Returns
    -------
    Dict[int, Dict[str, float]]
        Dictionary mapping source_id to E(B-V) statistics dictionary
    """
    results = {}
    
    for source_id in source_ids:
        try:
            # Find the row with this source_id
            mask = table['source_id'] == source_id
            if not mask.any():
                print(f"Source ID {source_id} not found in table")
                continue
                
            row = table[mask][0]
            ra = row['ra']
            dec = row['dec']
            
            # Make HTTP GET request to DUST service using coordinates
            url = "http://irsa.ipac.caltech.edu/cgi-bin/DUST/nph-dust"
            params = {
                'regsize': regsize,
                'locstr': f"{ra},{dec}"
            }
            
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            # Debug: print the response content for the first source (uncomment for debugging)
            # if source_id == source_ids[0]:
            #     print(f"Response for source_id {source_id} at RA={ra}, DEC={dec}:")
            #     print(response.text[:1000])  # First 1000 characters
            #     print("..." if len(response.text) > 1000 else "")
            
            # Parse XML response
            root = ET.fromstring(response.content)
            
            # Extract E(B-V) reddening statistics
            ebv_stats = extract_ebv_stats(root)
            
            if ebv_stats:
                results[source_id] = ebv_stats
            else:
                print(f"No E(B-V) data found for source_id: {source_id}")
                
        except Exception as e:
            print(f"Error processing source_id {source_id}: {e}")
            continue
            
        # Note: Removed delay to improve processing speed
        # The DUST service can handle requests without significant delay
    
    return results


def extract_ebv_stats(xml_root: ET.Element) -> Optional[Dict[str, float]]:
    """
    Extract E(B-V) reddening statistics from DUST XML response.
    
    Parameters
    ----------
    xml_root : ET.Element
        Root element of the parsed XML response
        
    Returns
    -------
    Optional[Dict[str, float]]
        Dictionary containing E(B-V) statistics or None if not found
    """
    try:
        stats = {}
        
        # Look for the statistics section
        statistics = xml_root.find('.//statistics')
        if statistics is not None:
            # Extract refPixelValueSandF (Schlegel, Finkbeiner & Davis 1998)
            ref_pixel_sandf = statistics.find('refPixelValueSandF')
            if ref_pixel_sandf is not None and ref_pixel_sandf.text:
                try:
                    # Extract the numerical value (remove " (mag)" suffix)
                    value_text = ref_pixel_sandf.text.strip()
                    value = float(value_text.split()[0])
                    stats['ebv_sandf'] = value
                except (ValueError, IndexError):
                    pass
            
            # Extract refPixelValueSFD (Schlegel, Finkbeiner & Davis 1998)
            ref_pixel_sfd = statistics.find('refPixelValueSFD')
            if ref_pixel_sfd is not None and ref_pixel_sfd.text:
                try:
                    # Extract the numerical value (remove " (mag)" suffix)
                    value_text = ref_pixel_sfd.text.strip()
                    value = float(value_text.split()[0])
                    stats['ebv_sfd'] = value
                except (ValueError, IndexError):
                    pass
            
            # Extract mean values
            mean_sandf = statistics.find('meanValueSandF')
            if mean_sandf is not None and mean_sandf.text:
                try:
                    value_text = mean_sandf.text.strip()
                    value = float(value_text.split()[0])
                    stats['mean_ebv_sandf'] = value
                except (ValueError, IndexError):
                    pass
            
            mean_sfd = statistics.find('meanValueSFD')
            if mean_sfd is not None and mean_sfd.text:
                try:
                    value_text = mean_sfd.text.strip()
                    value = float(value_text.split()[0])
                    stats['mean_ebv_sfd'] = value
                except (ValueError, IndexError):
                    pass
            
            # Extract standard deviation
            std_sandf = statistics.find('stdSandF')
            if std_sandf is not None and std_sandf.text:
                try:
                    value = float(std_sandf.text.strip())
                    stats['std_ebv_sandf'] = value
                except ValueError:
                    pass
            
            std_sfd = statistics.find('stdSFD')
            if std_sfd is not None and std_sfd.text:
                try:
                    value = float(std_sfd.text.strip())
                    stats['std_ebv_sfd'] = value
                except ValueError:
                    pass
        
        # Return stats if we found any E(B-V) data
        if stats:
            return stats
        else:
            return None
        
    except Exception as e:
        print(f"Error extracting E(B-V) stats from XML: {e}")
        return None


def query_dust_for_gaia_sources(ecsv_path: str, max_sources: Optional[int] = None) -> Dict[int, Dict[str, float]]:
    """
    Process an ECSV file and query DUST service for E(B-V) reddening statistics.
    
    Parameters
    ----------
    ecsv_path : str
        Path to the ECSV file
    max_sources : int, optional
        Maximum number of sources to process (for testing)
        
    Returns
    -------
    Dict[int, Dict[str, float]]
        Dictionary mapping source_id to E(B-V) statistics
    """
    # Read the ECSV table
    print(f"Reading ECSV file: {ecsv_path}")
    table = Table.read(ecsv_path)
    
    # Extract source_ids
    source_ids = table['source_id'].tolist()
    
    if max_sources:
        source_ids = source_ids[:max_sources]
        print(f"Processing first {max_sources} sources for testing")
    
    print(f"Found {len(source_ids)} source IDs")
    
    # Query DUST service
    print("Querying DUST service...")
    results = get_ebv_reddening_stats(table, source_ids)
    
    print(f"Successfully processed {len(results)} sources")
    return results


if __name__ == "__main__":
    # Example usage
    ecsv_file = "/Users/wera/Max_astro/Slovakia/gaia_eb_teff/data/colours_of_eb_stars-result.ecsv"
    
    # Process a small subset for testing
    print("Processing first 5 sources for testing...")
    results = query_dust_for_gaia_sources(ecsv_file, max_sources=5)
    
    # Print results
    print("\nResults:")
    for source_id, stats in results.items():
        print(f"Source ID {source_id}:")
        for key, value in stats.items():
            print(f"  {key}: {value:.4f}")
        print()
