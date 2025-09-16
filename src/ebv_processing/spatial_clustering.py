"""
Spatial Clustering Module

This module provides functions to assign objects to grid points based on
spatial proximity using Astropy coordinates.
"""

import numpy as np
from astropy.coordinates import SkyCoord
from astropy import units as u
from typing import Dict, List, Tuple, Optional
from scipy.spatial import cKDTree
import pandas as pd


def assign_objects_to_grid(table_coords: SkyCoord,
                          grid_coords: SkyCoord,
                          dust_results: Dict[int, Dict[str, float]],
                          max_distance_deg: float = 2.0) -> Dict[str, any]:
    """
    Assign objects to grid points and assign E(B-V) values.
    
    Parameters
    ----------
    table_coords : SkyCoord
        Object coordinates
    grid_coords : SkyCoord
        Grid point coordinates
    dust_results : Dict[int, Dict[str, float]]
        DUST query results for grid points
    max_distance_deg : float
        Maximum allowed distance for assignment
        
    Returns
    -------
    Dict[str, any]
        Assignment results including E(B-V) values for all objects
    """
    n_objects = len(table_coords)
    n_grid_points = len(grid_coords)
    
    print(f"Assigning {n_objects} objects to {n_grid_points} grid points...")
    
    # Find nearest grid point for each object
    nearest_indices = []
    nearest_distances = []
    
    for i, obj_coord in enumerate(table_coords):
        # Calculate separations to all grid points
        separations = obj_coord.separation(grid_coords).to(u.deg).value
        
        # Find nearest grid point
        nearest_idx = np.argmin(separations)
        nearest_dist = separations[nearest_idx]
        
        nearest_indices.append(nearest_idx)
        nearest_distances.append(nearest_dist)
        
        if i % 10000 == 0:
            print(f"Processed {i}/{n_objects} objects ({i/n_objects*100:.1f}%)")
    
    nearest_indices = np.array(nearest_indices)
    nearest_distances = np.array(nearest_distances)
    
    # Check coverage
    within_range = nearest_distances <= max_distance_deg
    coverage_fraction = np.sum(within_range) / n_objects
    
    print(f"Coverage: {np.sum(within_range)}/{n_objects} objects within {max_distance_deg}° ({coverage_fraction*100:.1f}%)")
    
    # Assign E(B-V) values
    object_ebv_values = {}
    assignment_stats = {}
    
    for i, (obj_idx, grid_idx, distance) in enumerate(zip(range(n_objects), nearest_indices, nearest_distances)):
        if grid_idx in dust_results:
            ebv_stats = dust_results[grid_idx]
            object_ebv_values[obj_idx] = ebv_stats
        else:
            # No DUST data available for this grid point
            object_ebv_values[obj_idx] = None
        
        # Track assignment statistics
        if grid_idx not in assignment_stats:
            assignment_stats[grid_idx] = {
                'n_objects': 0,
                'distances': [],
                'has_dust_data': grid_idx in dust_results
            }
        
        assignment_stats[grid_idx]['n_objects'] += 1
        assignment_stats[grid_idx]['distances'].append(distance)
    
    # Calculate summary statistics
    grid_usage = {idx: stats['n_objects'] for idx, stats in assignment_stats.items()}
    objects_per_grid = list(grid_usage.values())
    
    results = {
        'object_ebv_values': object_ebv_values,
        'nearest_grid_indices': nearest_indices,
        'nearest_distances': nearest_distances,
        'coverage_fraction': coverage_fraction,
        'objects_within_range': np.sum(within_range),
        'assignment_stats': assignment_stats,
        'grid_usage_stats': {
            'mean_objects_per_grid': np.mean(objects_per_grid),
            'std_objects_per_grid': np.std(objects_per_grid),
            'min_objects_per_grid': np.min(objects_per_grid),
            'max_objects_per_grid': np.max(objects_per_grid),
            'grids_with_objects': len([x for x in objects_per_grid if x > 0]),
            'grids_without_objects': len([x for x in objects_per_grid if x == 0])
        }
    }
    
    return results


def create_ebv_table(table: 'Table', 
                    assignment_results: Dict[str, any],
                    source_id_column: str = 'source_id') -> pd.DataFrame:
    """
    Create a pandas DataFrame with E(B-V) values for all objects.
    
    Parameters
    ----------
    table : Table
        Original astropy table
    assignment_results : Dict[str, any]
        Results from assign_objects_to_grid
    source_id_column : str
        Name of the source ID column
        
    Returns
    -------
    pd.DataFrame
        DataFrame with source IDs and E(B-V) values
    """
    object_ebv_values = assignment_results['object_ebv_values']
    
    # Create lists for DataFrame
    source_ids = []
    ebv_sandf = []
    ebv_sfd = []
    mean_ebv_sandf = []
    mean_ebv_sfd = []
    std_ebv_sandf = []
    std_ebv_sfd = []
    nearest_grid_idx = []
    nearest_distance = []
    
    for i, source_id in enumerate(table[source_id_column]):
        source_ids.append(source_id)
        
        if object_ebv_values[i] is not None:
            ebv_stats = object_ebv_values[i]
            ebv_sandf.append(ebv_stats.get('ebv_sandf', np.nan))
            ebv_sfd.append(ebv_stats.get('ebv_sfd', np.nan))
            mean_ebv_sandf.append(ebv_stats.get('mean_ebv_sandf', np.nan))
            mean_ebv_sfd.append(ebv_stats.get('mean_ebv_sfd', np.nan))
            std_ebv_sandf.append(ebv_stats.get('std_ebv_sandf', np.nan))
            std_ebv_sfd.append(ebv_stats.get('std_ebv_sfd', np.nan))
        else:
            ebv_sandf.append(np.nan)
            ebv_sfd.append(np.nan)
            mean_ebv_sandf.append(np.nan)
            mean_ebv_sfd.append(np.nan)
            std_ebv_sandf.append(np.nan)
            std_ebv_sfd.append(np.nan)
        
        nearest_grid_idx.append(assignment_results['nearest_grid_indices'][i])
        nearest_distance.append(assignment_results['nearest_distances'][i])
    
    # Create DataFrame
    df = pd.DataFrame({
        source_id_column: source_ids,
        'ebv_sandf': ebv_sandf,
        'ebv_sfd': ebv_sfd,
        'mean_ebv_sandf': mean_ebv_sandf,
        'mean_ebv_sfd': mean_ebv_sfd,
        'std_ebv_sandf': std_ebv_sandf,
        'std_ebv_sfd': std_ebv_sfd,
        'nearest_grid_idx': nearest_grid_idx,
        'nearest_distance_deg': nearest_distance
    })
    
    return df


def validate_assignments(assignment_results: Dict[str, any],
                        max_distance_deg: float = 2.0) -> Dict[str, any]:
    """
    Validate object assignments to grid points.
    
    Parameters
    ----------
    assignment_results : Dict[str, any]
        Results from assign_objects_to_grid
    max_distance_deg : float
        Maximum allowed distance
        
    Returns
    -------
    Dict[str, any]
        Validation results
    """
    nearest_distances = assignment_results['nearest_distances']
    coverage_fraction = assignment_results['coverage_fraction']
    
    # Check distance distribution
    within_range = nearest_distances <= max_distance_deg
    max_distance_found = np.max(nearest_distances)
    mean_distance = np.mean(nearest_distances)
    median_distance = np.median(nearest_distances)
    
    # Check for objects without E(B-V) data
    object_ebv_values = assignment_results['object_ebv_values']
    objects_with_data = sum(1 for v in object_ebv_values.values() if v is not None)
    objects_without_data = len(object_ebv_values) - objects_with_data
    
    # Check grid usage
    grid_usage_stats = assignment_results['grid_usage_stats']
    
    validation = {
        'total_objects': len(nearest_distances),
        'objects_within_range': np.sum(within_range),
        'coverage_fraction': coverage_fraction,
        'max_distance_found': max_distance_found,
        'mean_distance': mean_distance,
        'median_distance': median_distance,
        'objects_with_ebv_data': objects_with_data,
        'objects_without_ebv_data': objects_without_data,
        'data_coverage_fraction': objects_with_data / len(object_ebv_values),
        'grid_usage_stats': grid_usage_stats
    }
    
    return validation


def plot_assignment_statistics(assignment_results: Dict[str, any],
                              save_path: Optional[str] = None) -> None:
    """
    Plot statistics about object assignments.
    
    Parameters
    ----------
    assignment_results : Dict[str, any]
        Results from assign_objects_to_grid
    save_path : str, optional
        Path to save the plot
    """
    import matplotlib.pyplot as plt
    
    fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(15, 10))
    
    # Distance distribution
    distances = assignment_results['nearest_distances']
    ax1.hist(distances, bins=50, alpha=0.7, edgecolor='black')
    ax1.axvline(2.0, color='red', linestyle='--', label='2° limit')
    ax1.set_xlabel('Distance to Nearest Grid Point (degrees)')
    ax1.set_ylabel('Number of Objects')
    ax1.set_title('Distance Distribution')
    ax1.legend()
    ax1.grid(True, alpha=0.3)
    
    # Objects per grid point
    grid_usage = assignment_results['grid_usage_stats']
    objects_per_grid = [stats['n_objects'] for stats in assignment_results['assignment_stats'].values()]
    ax2.hist(objects_per_grid, bins=30, alpha=0.7, edgecolor='black')
    ax2.set_xlabel('Objects per Grid Point')
    ax2.set_ylabel('Number of Grid Points')
    ax2.set_title('Grid Point Usage')
    ax2.grid(True, alpha=0.3)
    
    # E(B-V) value distribution (if available)
    object_ebv_values = assignment_results['object_ebv_values']
    ebv_values = [v['ebv_sandf'] for v in object_ebv_values.values() if v is not None and 'ebv_sandf' in v]
    
    if ebv_values:
        ax3.hist(ebv_values, bins=50, alpha=0.7, edgecolor='black')
        ax3.set_xlabel('E(B-V) SandF')
        ax3.set_ylabel('Number of Objects')
        ax3.set_title('E(B-V) Distribution')
        ax3.grid(True, alpha=0.3)
    else:
        ax3.text(0.5, 0.5, 'No E(B-V) data available', 
                ha='center', va='center', transform=ax3.transAxes)
        ax3.set_title('E(B-V) Distribution')
    
    # Coverage summary
    coverage_fraction = assignment_results['coverage_fraction']
    data_coverage = sum(1 for v in object_ebv_values.values() if v is not None) / len(object_ebv_values)
    
    categories = ['Spatial Coverage', 'Data Coverage']
    values = [coverage_fraction, data_coverage]
    colors = ['green' if v > 0.95 else 'orange' if v > 0.9 else 'red' for v in values]
    
    bars = ax4.bar(categories, values, color=colors, alpha=0.7)
    ax4.set_ylabel('Coverage Fraction')
    ax4.set_title('Coverage Summary')
    ax4.set_ylim(0, 1)
    
    # Add value labels on bars
    for bar, value in zip(bars, values):
        height = bar.get_height()
        ax4.text(bar.get_x() + bar.get_width()/2., height + 0.01,
                f'{value:.3f}', ha='center', va='bottom')
    
    ax4.grid(True, alpha=0.3)
    
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
    
    plt.show()
