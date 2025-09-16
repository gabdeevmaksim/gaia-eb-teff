"""
DUST Service Query Module

This module provides functions to query the DUST service for E(B-V) reddening
statistics using Astropy coordinates.
"""

import requests
import xml.etree.ElementTree as ET
from astropy.coordinates import SkyCoord
from astropy import units as u
from typing import Dict, List, Optional
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
import numpy as np


def query_dust_for_coordinates(ra: float, dec: float, regsize: int = 2) -> Optional[Dict[str, float]]:
    """
    Query DUST service for E(B-V) reddening statistics at given coordinates.
    
    Parameters
    ----------
    ra : float
        Right ascension in degrees
    dec : float
        Declination in degrees
    regsize : int
        Region size for the query (default: 2)
        
    Returns
    -------
    Optional[Dict[str, float]]
        Dictionary containing E(B-V) statistics or None if failed
    """
    try:
        # Make HTTP GET request to DUST service
        url = "http://irsa.ipac.caltech.edu/cgi-bin/DUST/nph-dust"
        params = {
            'regsize': regsize,
            'locstr': f"{ra},{dec}"
        }
        
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()
        
        # Parse XML response
        root = ET.fromstring(response.content)
        
        # Extract E(B-V) reddening statistics
        ebv_stats = extract_ebv_stats(root)
        
        return ebv_stats
        
    except Exception as e:
        print(f"Error querying DUST service for RA={ra}, DEC={dec}: {e}")
        return None


def query_dust_for_grid_points(grid_coords: SkyCoord, 
                              regsize: int = 2,
                              max_workers: int = 5,
                              delay_seconds: float = 0.1) -> Dict[int, Dict[str, float]]:
    """
    Query DUST service for E(B-V) reddening statistics for all grid points.
    
    Parameters
    ----------
    grid_coords : SkyCoord
        Grid point coordinates
    regsize : int
        Region size for the query (default: 2)
    max_workers : int
        Maximum number of concurrent workers
    delay_seconds : float
        Delay between requests to avoid overwhelming the service
        
    Returns
    -------
    Dict[int, Dict[str, float]]
        Dictionary mapping grid point index to E(B-V) statistics
    """
    results = {}
    n_points = len(grid_coords)
    
    print(f"Querying DUST service for {n_points} grid points...")
    
    def query_single_point(idx):
        coord = grid_coords[idx]
        ra = coord.ra.deg
        dec = coord.dec.deg
        
        # Add small delay to avoid overwhelming the service
        time.sleep(delay_seconds)
        
        stats = query_dust_for_coordinates(ra, dec, regsize)
        return idx, stats
    
    # Use ThreadPoolExecutor for concurrent requests
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        # Submit all tasks
        future_to_idx = {
            executor.submit(query_single_point, i): i 
            for i in range(n_points)
        }
        
        # Process completed tasks
        completed = 0
        for future in as_completed(future_to_idx):
            idx, stats = future.result()
            
            if stats is not None:
                results[idx] = stats
            
            completed += 1
            if completed % 100 == 0:
                print(f"Completed {completed}/{n_points} queries ({completed/n_points*100:.1f}%)")
    
    print(f"Successfully retrieved E(B-V) data for {len(results)}/{n_points} grid points")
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


def save_dust_results(results: Dict[int, Dict[str, float]], 
                     grid_coords: SkyCoord,
                     filename: str) -> None:
    """
    Save DUST query results to a file.
    
    Parameters
    ----------
    results : Dict[int, Dict[str, float]]
        DUST query results
    grid_coords : SkyCoord
        Grid point coordinates
    filename : str
        Output filename
    """
    import json
    
    # Convert results to a more structured format
    structured_results = {}
    for idx, stats in results.items():
        coord = grid_coords[idx]
        structured_results[idx] = {
            'ra': coord.ra.deg,
            'dec': coord.dec.deg,
            'ebv_stats': stats
        }
    
    # Save to JSON file
    with open(filename, 'w') as f:
        json.dump(structured_results, f, indent=2)
    
    print(f"Saved DUST results to {filename}")


def load_dust_results(filename: str) -> Dict[int, Dict[str, float]]:
    """
    Load DUST query results from a file.
    
    Parameters
    ----------
    filename : str
        Input filename
        
    Returns
    -------
    Dict[int, Dict[str, float]]
        DUST query results
    """
    import json
    
    with open(filename, 'r') as f:
        data = json.load(f)
    
    # Convert back to the expected format
    results = {}
    for idx, item in data.items():
        results[int(idx)] = item['ebv_stats']
    
    return results


def validate_dust_results(results: Dict[int, Dict[str, float]], 
                         grid_coords: SkyCoord) -> Dict[str, any]:
    """
    Validate DUST query results.
    
    Parameters
    ----------
    results : Dict[int, Dict[str, float]]
        DUST query results
    grid_coords : SkyCoord
        Grid point coordinates
        
    Returns
    -------
    Dict[str, any]
        Validation statistics
    """
    n_grid_points = len(grid_coords)
    n_successful = len(results)
    success_rate = n_successful / n_grid_points
    
    # Check for missing data
    missing_indices = []
    for i in range(n_grid_points):
        if i not in results:
            missing_indices.append(i)
    
    # Analyze E(B-V) value ranges
    ebv_values = []
    for stats in results.values():
        if 'ebv_sandf' in stats:
            ebv_values.append(stats['ebv_sandf'])
    
    if ebv_values:
        ebv_values = np.array(ebv_values)
        ebv_stats = {
            'mean': np.mean(ebv_values),
            'std': np.std(ebv_values),
            'min': np.min(ebv_values),
            'max': np.max(ebv_values),
            'median': np.median(ebv_values)
        }
    else:
        ebv_stats = None
    
    validation = {
        'n_grid_points': n_grid_points,
        'n_successful': n_successful,
        'success_rate': success_rate,
        'missing_indices': missing_indices,
        'ebv_statistics': ebv_stats
    }
    
    return validation
