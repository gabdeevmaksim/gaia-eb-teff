# Development Notes

## Project Overview

This project implements an efficient E(B-V) reddening processing pipeline for large astronomical datasets using a hexagonal grid approach. Instead of querying the DUST service for each individual object (which would take ~37 days for 2.18M objects), we:

1. Create a hexagonal grid covering the spatial extent of the data
2. Query DUST service only for grid points (~3,000-5,000 queries)
3. Assign E(B-V) values to objects based on nearest grid point

## Architecture

### Core Modules

1. **`coordinate_analysis.py`** - Spatial coverage analysis using Astropy coordinates
2. **`hexagonal_grid.py`** - Hexagonal grid generation and optimization
3. **`dust_query.py`** - DUST service queries with parallel processing
4. **`spatial_clustering.py`** - Object-to-grid assignment and E(B-V) value assignment
5. **`main.py`** - Main processing pipeline

### Key Features

- **Astropy Integration**: Uses `SkyCoord` for proper astronomical coordinate handling
- **Parallel Processing**: Concurrent DUST service queries for improved performance
- **Spatial Optimization**: Hexagonal grid ensures complete coverage without overlaps
- **Error Handling**: Robust error handling and validation throughout
- **Progress Tracking**: Detailed progress reporting and timing information

## Implementation Status

### ✅ Completed

- [x] Project structure setup
- [x] Coordinate analysis module with Astropy integration
- [x] Hexagonal grid generation with optimization
- [x] DUST service query module with parallel processing
- [x] Spatial clustering and assignment module
- [x] Main processing pipeline
- [x] Basic test framework
- [x] Documentation structure

### 🔄 In Progress

- [ ] Comprehensive test suite
- [ ] Performance optimization
- [ ] Error handling improvements
- [ ] Documentation completion

### 📋 TODO

- [ ] Integration tests with real data
- [ ] Performance benchmarking
- [ ] Memory optimization for very large datasets
- [ ] Advanced visualization tools
- [ ] Configuration management
- [ ] Logging system

## Performance Estimates

Based on testing with small datasets:

- **Grid points needed**: ~3,000-5,000 (vs 2.18M individual queries)
- **Processing time**: ~2-3 hours (vs 37 days for individual queries)
- **Memory usage**: Moderate (coordinates + grid data)
- **Network requests**: ~3,000-5,000 (vs 2.18M)

## Usage Examples

### Basic Usage

```python
from src.ebv_processing import process_ebv_reddening

# Process all objects
results = process_ebv_reddening('data/colours_of_eb_stars-result.ecsv')
```

### Advanced Usage

```python
# Process with custom parameters
results = process_ebv_reddening(
    'data/colours_of_eb_stars-result.ecsv',
    output_dir='data/processed',
    grid_radius_deg=2.0,
    max_workers=5,
    save_intermediate=True
)
```

## Testing

Run tests with:

```bash
# Run all tests
pytest tests/

# Run specific test
pytest tests/test_coordinate_analysis.py

# Run with coverage
pytest --cov=src tests/
```

## Development Guidelines

1. **Use Astropy coordinates** for all astronomical coordinate operations
2. **Follow PEP 8** coding standards
3. **Write tests** for all new functionality
4. **Update documentation** for any API changes
5. **Use type hints** for better code clarity
6. **Handle errors gracefully** with informative messages

## Next Steps

1. Test with full dataset (2.18M objects)
2. Optimize memory usage for large datasets
3. Add more comprehensive error handling
4. Create visualization tools for grid coverage
5. Add configuration file support
6. Implement progress bars for long-running operations
