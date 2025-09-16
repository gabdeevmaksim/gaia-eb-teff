"""
Hexagonal Grid Generation Module

This module provides functions to create hexagonal grids for efficient
spatial coverage using Astropy coordinates.
"""

import numpy as np
from astropy.coordinates import SkyCoord
from astropy import units as u
from typing import Tuple, Optional
import matplotlib.pyplot as plt
from scipy.spatial import cKDTree


def create_hexagonal_grid(ra_center: float, 
                         dec_center: float,
                         coverage_radius_deg: float,
                         grid_radius_deg: float = 2.0) -> SkyCoord:
    """
    Create a hexagonal grid covering the specified area.
    
    Parameters
    ----------
    ra_center : float
        Right ascension center in degrees
    dec_center : float
        Declination center in degrees
    coverage_radius_deg : float
        Radius of area to cover in degrees
    grid_radius_deg : float
        Radius of each grid cell in degrees
        
    Returns
    -------
    SkyCoord
        Coordinates of grid points
    """
    # Calculate grid spacing for hexagonal packing
    # For hexagonal grid with radius R, spacing = sqrt(3) * R
    grid_spacing = np.sqrt(3) * grid_radius_deg
    
    # Calculate number of grid points needed
    n_points_side = int(np.ceil(2 * coverage_radius_deg / grid_spacing)) + 1
    
    # Create grid in Cartesian coordinates
    x_coords = []
    y_coords = []
    
    for i in range(n_points_side):
        for j in range(n_points_side):
            # Offset every other row for hexagonal packing
            x_offset = grid_spacing * j
            y_offset = grid_spacing * i
            
            if i % 2 == 1:
                x_offset += grid_spacing / 2
            
            # Convert to RA/DEC offsets
            # For small angles, we can approximate:
            # delta_ra = x_offset / cos(dec_center)
            # delta_dec = y_offset
            delta_ra = x_offset / np.cos(np.radians(dec_center))
            delta_dec = y_offset
            
            ra = ra_center + delta_ra
            dec = dec_center + delta_dec
            
            # Ensure coordinates are within valid ranges
            ra = ra % 360  # Wrap RA to 0-360
            dec = np.clip(dec, -90, 90)  # Clip DEC to -90 to 90
            
            # Check if point is within coverage radius
            center_coord = SkyCoord(ra=ra_center, dec=dec_center, unit='deg', frame='icrs')
            point_coord = SkyCoord(ra=ra, dec=dec, unit='deg', frame='icrs')
            distance = center_coord.separation(point_coord).to(u.deg).value
            
            if distance <= coverage_radius_deg:
                x_coords.append(ra)
                y_coords.append(dec)
    
    # Create SkyCoord object
    grid_coords = SkyCoord(ra=x_coords, dec=y_coords, unit='deg', frame='icrs')
    
    return grid_coords


def create_adaptive_hexagonal_grid(table_coords: SkyCoord,
                                 grid_radius_deg: float = 2.0,
                                 margin_deg: float = 0.5) -> SkyCoord:
    """
    Create a hexagonal grid that adapts to the actual data distribution.
    
    Parameters
    ----------
    table_coords : SkyCoord
        Coordinates of all objects in the table
    grid_radius_deg : float
        Radius of each grid cell in degrees
    margin_deg : float
        Additional margin around the data
        
    Returns
    -------
    SkyCoord
        Coordinates of grid points
    """
    # Find bounding box
    ra_coords = table_coords.ra.deg
    dec_coords = table_coords.dec.deg
    
    ra_min, ra_max = ra_coords.min(), ra_coords.max()
    dec_min, dec_max = dec_coords.min(), dec_coords.max()
    
    # Handle RA wrap-around
    ra_range = ra_max - ra_min
    if ra_range > 180:
        ra_centered = np.where(ra_coords > 180, ra_coords - 360, ra_coords)
        ra_min, ra_max = ra_centered.min(), ra_centered.max()
        ra_center = (ra_max + ra_min) / 2
        if ra_center < 0:
            ra_center += 360
    else:
        ra_center = (ra_max + ra_min) / 2
    
    dec_center = (dec_max + dec_min) / 2
    
    # Calculate coverage radius
    center_coord = SkyCoord(ra=ra_center, dec=dec_center, unit='deg', frame='icrs')
    max_distance = center_coord.separation(table_coords).max().to(u.deg).value
    coverage_radius = max_distance + margin_deg
    
    # Create grid
    grid_coords = create_hexagonal_grid(
        ra_center, dec_center, coverage_radius, grid_radius_deg
    )
    
    return grid_coords


def optimize_grid_coverage(grid_coords: SkyCoord,
                          table_coords: SkyCoord,
                          grid_radius_deg: float = 2.0) -> SkyCoord:
    """
    Optimize grid coverage by removing redundant points.
    
    Parameters
    ----------
    grid_coords : SkyCoord
        Initial grid coordinates
    table_coords : SkyCoord
        Object coordinates
    grid_radius_deg : float
        Grid cell radius in degrees
        
    Returns
    -------
    SkyCoord
        Optimized grid coordinates
    """
    # Find which grid points actually have objects within their radius
    active_grid_points = []
    
    for i, grid_point in enumerate(grid_coords):
        # Find objects within grid_radius_deg of this grid point
        separations = grid_point.separation(table_coords).to(u.deg).value
        objects_within_radius = np.sum(separations <= grid_radius_deg)
        
        if objects_within_radius > 0:
            active_grid_points.append(i)
    
    # Return only active grid points
    optimized_coords = grid_coords[active_grid_points]
    
    return optimized_coords


def plot_hexagonal_grid(grid_coords: SkyCoord,
                       table_coords: Optional[SkyCoord] = None,
                       grid_radius_deg: float = 2.0,
                       save_path: Optional[str] = None) -> None:
    """
    Plot the hexagonal grid and optionally overlay object positions.
    
    Parameters
    ----------
    grid_coords : SkyCoord
        Grid point coordinates
    table_coords : SkyCoord, optional
        Object coordinates to overlay
    grid_radius_deg : float
        Grid cell radius for visualization
    save_path : str, optional
        Path to save the plot
    """
    fig, ax = plt.subplots(figsize=(12, 8))
    
    # Plot grid points
    ax.scatter(grid_coords.ra.deg, grid_coords.dec.deg, 
              c='red', s=50, marker='o', label=f'Grid Points ({len(grid_coords)})')
    
    # Plot grid cell boundaries (approximate circles)
    for grid_point in grid_coords:
        circle = plt.Circle((grid_point.ra.deg, grid_point.dec.deg), 
                          grid_radius_deg, fill=False, color='red', alpha=0.3)
        ax.add_patch(circle)
    
    # Plot object positions if provided
    if table_coords is not None:
        ax.scatter(table_coords.ra.deg, table_coords.dec.deg, 
                  c='blue', s=1, alpha=0.5, label=f'Objects ({len(table_coords)})')
    
    ax.set_xlabel('RA (degrees)')
    ax.set_ylabel('DEC (degrees)')
    ax.set_title('Hexagonal Grid Coverage')
    ax.legend()
    ax.grid(True, alpha=0.3)
    
    # Set equal aspect ratio
    ax.set_aspect('equal')
    
    if save_path:
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
    
    plt.show()


def calculate_grid_statistics(grid_coords: SkyCoord,
                            table_coords: SkyCoord,
                            grid_radius_deg: float = 2.0) -> dict:
    """
    Calculate statistics about grid coverage.
    
    Parameters
    ----------
    grid_coords : SkyCoord
        Grid point coordinates
    table_coords : SkyCoord
        Object coordinates
    grid_radius_deg : float
        Grid cell radius in degrees
        
    Returns
    -------
    dict
        Grid statistics
    """
    n_grid_points = len(grid_coords)
    n_objects = len(table_coords)
    
    # Calculate objects per grid point
    objects_per_grid = []
    for grid_point in grid_coords:
        separations = grid_point.separation(table_coords).to(u.deg).value
        objects_within_radius = np.sum(separations <= grid_radius_deg)
        objects_per_grid.append(objects_within_radius)
    
    objects_per_grid = np.array(objects_per_grid)
    
    # Calculate coverage statistics
    total_coverage = np.sum(objects_per_grid)
    coverage_efficiency = total_coverage / n_objects
    
    # Calculate area coverage
    grid_spacing = np.sqrt(3) * grid_radius_deg
    cell_area = 3 * np.sqrt(3) / 2 * grid_radius_deg**2
    total_grid_area = n_grid_points * cell_area
    
    # Estimate total sky area covered
    ra_range = table_coords.ra.deg.max() - table_coords.ra.deg.min()
    dec_range = table_coords.dec.deg.max() - table_coords.dec.deg.min()
    if ra_range > 180:
        ra_range = 360 - ra_range  # Handle wrap-around
    estimated_sky_area = ra_range * dec_range
    
    area_efficiency = total_grid_area / estimated_sky_area
    
    stats = {
        'n_grid_points': n_grid_points,
        'n_objects': n_objects,
        'objects_per_grid_mean': np.mean(objects_per_grid),
        'objects_per_grid_std': np.std(objects_per_grid),
        'objects_per_grid_min': np.min(objects_per_grid),
        'objects_per_grid_max': np.max(objects_per_grid),
        'coverage_efficiency': coverage_efficiency,
        'area_efficiency': area_efficiency,
        'grid_spacing_deg': grid_spacing,
        'cell_area_sq_deg': cell_area,
        'total_grid_area_sq_deg': total_grid_area
    }
    
    return stats
