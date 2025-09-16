"""
Coordinate Analysis Module

This module provides functions to analyze the spatial coverage of astronomical
objects using Astropy coordinates.
"""

import numpy as np
from astropy.coordinates import SkyCoord
from astropy.table import Table
from astropy import units as u
from typing import Dict, Tuple, Optional
import matplotlib.pyplot as plt


def analyze_coordinate_coverage(table: Table) -> Dict[str, any]:
    """
    Analyze the spatial coverage of objects in the table.
    
    Parameters
    ----------
    table : Table
        Astropy table containing 'ra' and 'dec' columns
        
    Returns
    -------
    Dict[str, any]
        Dictionary containing coverage analysis results
    """
    # Extract coordinates
    ra = table['ra']
    dec = table['dec']
    
    # Create SkyCoord object
    coords = SkyCoord(ra=ra, dec=dec, unit='deg', frame='icrs')
    
    # Calculate spatial extent
    ra_min, ra_max = ra.min(), ra.max()
    dec_min, dec_max = dec.min(), dec.max()
    
    # Calculate RA range (handle 0/360 crossing)
    ra_range = ra_max - ra_min
    if ra_range > 180:
        # Handle RA wrap-around
        ra_centered = np.where(ra > 180, ra - 360, ra)
        ra_range = ra_centered.max() - ra_centered.min()
        ra_center = (ra_centered.max() + ra_centered.min()) / 2
        if ra_center < 0:
            ra_center += 360
    else:
        ra_center = (ra_max + ra_min) / 2
    
    dec_center = (dec_max + dec_min) / 2
    
    # Calculate angular distances
    center_coord = SkyCoord(ra=ra_center, dec=dec_center, unit='deg', frame='icrs')
    separations = coords.separation(center_coord)
    max_separation = separations.max()
    
    # Calculate density
    total_area = 4 * np.pi * (180/np.pi)**2  # Total sky area in square degrees
    covered_area = np.pi * (max_separation.to(u.deg).value)**2
    coverage_fraction = covered_area / total_area
    
    # Calculate object density
    density = len(table) / covered_area
    
    results = {
        'n_objects': len(table),
        'ra_range': (ra_min, ra_max),
        'dec_range': (dec_min, dec_max),
        'ra_center': ra_center,
        'dec_center': dec_center,
        'max_separation_deg': max_separation.to(u.deg).value,
        'coverage_fraction': coverage_fraction,
        'density_per_sq_deg': density,
        'coordinates': coords,
        'center_coordinate': center_coord
    }
    
    return results


def plot_coordinate_coverage(table: Table, 
                           results: Optional[Dict] = None,
                           save_path: Optional[str] = None) -> None:
    """
    Create a plot showing the spatial coverage of objects.
    
    Parameters
    ----------
    table : Table
        Astropy table containing coordinates
    results : Dict, optional
        Results from analyze_coordinate_coverage
    save_path : str, optional
        Path to save the plot
    """
    if results is None:
        results = analyze_coordinate_coverage(table)
    
    coords = results['coordinates']
    
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6))
    
    # RA vs DEC scatter plot
    ax1.scatter(coords.ra.deg, coords.dec.deg, alpha=0.5, s=1)
    ax1.set_xlabel('RA (degrees)')
    ax1.set_ylabel('DEC (degrees)')
    ax1.set_title('Spatial Distribution of Objects')
    ax1.grid(True, alpha=0.3)
    
    # Add center point
    center = results['center_coordinate']
    ax1.scatter(center.ra.deg, center.dec.deg, 
               color='red', s=100, marker='x', label='Center')
    ax1.legend()
    
    # RA histogram
    ax2.hist(coords.ra.deg, bins=50, alpha=0.7, edgecolor='black')
    ax2.set_xlabel('RA (degrees)')
    ax2.set_ylabel('Number of Objects')
    ax2.set_title('RA Distribution')
    ax2.grid(True, alpha=0.3)
    
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
    
    plt.show()


def estimate_grid_points_needed(results: Dict, grid_radius_deg: float = 2.0) -> int:
    """
    Estimate the number of hexagonal grid points needed for complete coverage.
    
    Parameters
    ----------
    results : Dict
        Results from analyze_coordinate_coverage
    grid_radius_deg : float
        Radius of each grid cell in degrees
        
    Returns
    -------
    int
        Estimated number of grid points needed
    """
    max_separation = results['max_separation_deg']
    
    # Calculate area to cover (with some margin)
    coverage_radius = max_separation + grid_radius_deg
    coverage_area = np.pi * coverage_radius**2
    
    # Area covered by each hexagonal cell
    # For hexagonal grid with radius R, each cell covers area = 3*sqrt(3)/2 * R^2
    cell_area = 3 * np.sqrt(3) / 2 * grid_radius_deg**2
    
    # Estimate number of cells needed
    n_cells = int(np.ceil(coverage_area / cell_area))
    
    return n_cells


def validate_coordinate_coverage(table: Table, 
                               grid_points: SkyCoord,
                               max_distance_deg: float = 2.0) -> Dict[str, any]:
    """
    Validate that all objects are within the specified distance of a grid point.
    
    Parameters
    ----------
    table : Table
        Astropy table containing coordinates
    grid_points : SkyCoord
        Grid point coordinates
    max_distance_deg : float
        Maximum allowed distance in degrees
        
    Returns
    -------
    Dict[str, any]
        Validation results
    """
    coords = SkyCoord(ra=table['ra'], dec=table['dec'], unit='deg', frame='icrs')
    
    # Find nearest grid point for each object
    nearest_indices = []
    nearest_distances = []
    
    for coord in coords:
        separations = coord.separation(grid_points)
        nearest_idx = np.argmin(separations)
        nearest_dist = separations[nearest_idx].to(u.deg).value
        
        nearest_indices.append(nearest_idx)
        nearest_distances.append(nearest_dist)
    
    nearest_distances = np.array(nearest_distances)
    
    # Check coverage
    within_range = nearest_distances <= max_distance_deg
    coverage_fraction = np.sum(within_range) / len(table)
    
    results = {
        'total_objects': len(table),
        'objects_within_range': np.sum(within_range),
        'coverage_fraction': coverage_fraction,
        'max_distance_found': np.max(nearest_distances),
        'mean_distance': np.mean(nearest_distances),
        'nearest_indices': np.array(nearest_indices),
        'nearest_distances': nearest_distances,
        'all_covered': coverage_fraction == 1.0
    }
    
    return results
