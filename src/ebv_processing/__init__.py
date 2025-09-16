"""
E(B-V) Reddening Processing Package

This package provides tools for efficiently processing E(B-V) reddening values
for large astronomical datasets using a hexagonal grid approach.
"""

from .coordinate_analysis import analyze_coordinate_coverage
from .hexagonal_grid import create_hexagonal_grid, create_adaptive_hexagonal_grid
from .dust_query import query_dust_for_grid_points
from .spatial_clustering import assign_objects_to_grid
from .main import process_ebv_reddening

__version__ = "0.1.0"
__all__ = [
    "analyze_coordinate_coverage",
    "create_hexagonal_grid",
    "create_adaptive_hexagonal_grid", 
    "query_dust_for_grid_points",
    "assign_objects_to_grid",
    "process_ebv_reddening"
]
