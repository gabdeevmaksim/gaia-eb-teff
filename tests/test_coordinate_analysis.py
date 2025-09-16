"""
Tests for coordinate analysis module.
"""

import pytest
import numpy as np
from astropy.table import Table
from astropy.coordinates import SkyCoord
from astropy import units as u

from src.ebv_processing.coordinate_analysis import (
    analyze_coordinate_coverage,
    estimate_grid_points_needed,
    validate_coordinate_coverage
)


class TestCoordinateAnalysis:
    """Test cases for coordinate analysis functions."""
    
    def setup_method(self):
        """Set up test data."""
        # Create a small test dataset
        n_objects = 100
        ra = np.random.uniform(0, 360, n_objects)
        dec = np.random.uniform(-90, 90, n_objects)
        source_id = np.arange(n_objects)
        
        self.test_table = Table({
            'source_id': source_id,
            'ra': ra,
            'dec': dec
        })
        
        self.test_coords = SkyCoord(ra=ra, dec=dec, unit='deg', frame='icrs')
    
    def test_analyze_coordinate_coverage(self):
        """Test coordinate coverage analysis."""
        results = analyze_coordinate_coverage(self.test_table)
        
        # Check that all required keys are present
        required_keys = [
            'n_objects', 'ra_range', 'dec_range', 'ra_center', 'dec_center',
            'max_separation_deg', 'coverage_fraction', 'density_per_sq_deg',
            'coordinates', 'center_coordinate'
        ]
        
        for key in required_keys:
            assert key in results, f"Missing key: {key}"
        
        # Check values
        assert results['n_objects'] == len(self.test_table)
        assert isinstance(results['ra_range'], tuple)
        assert isinstance(results['dec_range'], tuple)
        assert 0 <= results['coverage_fraction'] <= 1
        assert results['density_per_sq_deg'] > 0
    
    def test_estimate_grid_points_needed(self):
        """Test grid points estimation."""
        results = analyze_coordinate_coverage(self.test_table)
        n_points = estimate_grid_points_needed(results, grid_radius_deg=2.0)
        
        assert isinstance(n_points, int)
        assert n_points > 0
    
    def test_validate_coordinate_coverage(self):
        """Test coordinate coverage validation."""
        # Create a simple grid
        grid_ra = np.array([0, 10, 20])
        grid_dec = np.array([0, 0, 0])
        grid_coords = SkyCoord(ra=grid_ra, dec=grid_dec, unit='deg', frame='icrs')
        
        validation = validate_coordinate_coverage(
            self.test_table, grid_coords, max_distance_deg=2.0
        )
        
        # Check required keys
        required_keys = [
            'total_objects', 'objects_within_range', 'coverage_fraction',
            'max_distance_found', 'mean_distance', 'nearest_indices',
            'nearest_distances', 'all_covered'
        ]
        
        for key in required_keys:
            assert key in validation, f"Missing key: {key}"
        
        # Check values
        assert validation['total_objects'] == len(self.test_table)
        assert 0 <= validation['coverage_fraction'] <= 1
        assert len(validation['nearest_indices']) == len(self.test_table)
        assert len(validation['nearest_distances']) == len(self.test_table)
