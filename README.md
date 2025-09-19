# Gaia Eclipsing Binary Stellar Effective Temperature Processing

This project processes stellar effective temperatures for Gaia eclipsing binary stars, combining efficient E(B-V) reddening calculation with the COLTE (Color-Temperature) algorithm for precise temperature determination.

## 🚀 Key Innovation

**Reduced processing time from ~37 days to ~2-3 hours** for 2.18M objects by using spatial grid optimization instead of individual E(B-V) queries.

## 📊 Project Overview

The project implements a complete pipeline for:

1. **E(B-V) Reddening Calculation** - Efficient hexagonal grid approach for extinction values
2. **Temperature Calculation** - COLTE algorithm implementation for stellar effective temperatures
3. **Analysis & Validation** - Comprehensive comparison with Gaia temperatures

### Processing Performance
- **Dataset size:** 2,184,477 objects
- **Processing time:** ~24 minutes (using 12 cores for temperature calculations)
- **E(B-V) processing:** ~2-3 hours (vs 37 days with individual queries)

## 🏗️ Project Structure

```
gaia_eb_teff/
├── src/ebv_processing/                    # Core E(B-V) processing modules
│   ├── main.py                           # Main processing pipeline
│   ├── coordinate_analysis.py            # Spatial coverage analysis
│   ├── hexagonal_grid.py                 # Grid generation & optimization
│   ├── dust_query.py                     # DUST service interface
│   └── spatial_clustering.py             # Object-to-grid assignment
│
├── scripts/                              # Processing scripts
│   ├── ebv_processing/                   # E(B-V) processing scripts
│   │   ├── run_full_pipeline.py          # Full E(B-V) pipeline (2-3 hours)
│   │   ├── example_usage.py              # Simple usage examples
│   │   └── monitor_progress.py           # Progress monitoring
│   │
│   └── temperature_calculation/          # Temperature calculation scripts
│       ├── calculate_temperatures_final.py    # Main temperature calculation
│       ├── colte_new.py                      # Core COLTE algorithm
│       ├── colte.py                          # Legacy COLTE algorithm
│       ├── analyze_quality_cuts.py           # Quality analysis
│       ├── monitor_temperature_progress.py   # Progress monitoring
│       ├── compare_original_vs_calculated_temperatures.py  # Gaia vs COLTE comparison
│       └── plot_temperature_distributions.py # Distribution analysis
│
├── tests/                                # Test suite
│   ├── test_colte.py                     # COLTE algorithm tests
│   ├── test_coordinate_analysis.py       # Spatial analysis tests
│   ├── test_pipeline.py                  # End-to-end pipeline tests
│   └── test_multiprocessing.py           # Multiprocessing tests
│
├── data/                                 # Data files
│   ├── colours_of_eb_stars-result.ecsv   # Input: 2.18M Gaia objects
│   └── processed/                        # Output files
│       ├── ebv_results.csv               # E(B-V) processing results
│       ├── merged_table.csv              # Merged E(B-V) + Gaia data
│       └── temperature_results_t_bprp.csv # Final temperature results
│
├── notebooks/                            # Jupyter notebooks for analysis
├── logs/                                 # Processing logs with timestamps
├── requirements.txt                      # Python dependencies
├── .gitignore                           # Git ignore rules
└── CLAUDE.md                            # Development instructions
```

## ⚡ Quick Start

### Environment Setup

```bash
# Activate virtual environment (always required)
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### Running the Complete Pipeline

```bash
# 1. Process E(B-V) values for all objects (~2-3 hours)
python scripts/ebv_processing/run_full_pipeline.py

# 2. Calculate temperatures for all objects (~24 minutes with 12 cores)
python scripts/temperature_calculation/calculate_temperatures_final.py --processes 12 --batch-size 2000

# 3. Compare results with Gaia temperatures
python scripts/temperature_calculation/compare_original_vs_calculated_temperatures.py
```

### Quick Testing

```bash
# Test E(B-V) processing with small samples
python scripts/ebv_processing/example_usage.py

# Test temperature calculations
python tests/test_single_object.py
python tests/test_small_batch.py

# Run test suite
pytest tests/
```

## 📋 Detailed Script Usage

### E(B-V) Processing Scripts

#### 1. Full Pipeline Processing
```bash
# Process all 2.18M objects with hexagonal grid optimization
python scripts/ebv_processing/run_full_pipeline.py
```
- **Time:** ~2-3 hours
- **Output:** `data/processed/ebv_results.csv`
- **Method:** Hexagonal grid with ~3,000-5,000 DUST queries

#### 2. Example Usage & Testing
```bash
# Simple examples with small datasets
python scripts/ebv_processing/example_usage.py
```
- **Purpose:** Understanding the workflow with manageable datasets
- **Time:** <1 minute

#### 3. Progress Monitoring
```bash
# Monitor E(B-V) processing progress
python scripts/ebv_processing/monitor_progress.py
```

#### 4. Processing Time Estimation
```bash
# Estimate processing time for different dataset sizes
python scripts/ebv_processing/estimate_processing.py
```

### Temperature Calculation Scripts

#### 1. Main Temperature Calculation
```bash
# Full dataset with optimal multiprocessing
python scripts/temperature_calculation/calculate_temperatures_final.py --processes 12 --batch-size 2000

# Test mode with small subset
python scripts/temperature_calculation/calculate_temperatures_final.py --test --processes 4
```
- **Input:** `data/processed/merged_table.csv`
- **Output:** `data/processed/temperature_results_t_bprp.csv`
- **Features:** 4 different E(B-V) values per object, multiprocessing support

#### 2. Resume Interrupted Processing
```bash
# Resume from where processing stopped
python scripts/temperature_calculation/calculate_temperatures_resume.py

# Clean corrupted results and resume
python scripts/temperature_calculation/cleanup_and_resume.py
```

#### 3. Progress Monitoring
```bash
# Check temperature calculation progress
python scripts/temperature_calculation/check_progress.py
python scripts/temperature_calculation/monitor_temperature_progress.py
```

#### 4. Quality Analysis
```bash
# Analyze quality cuts and success rates
python scripts/temperature_calculation/analyze_quality_cuts.py

# Analyze temperature statistics
python scripts/temperature_calculation/analyze_temperature_statistics.py
```

### Comparison & Analysis Scripts

#### 1. Gaia vs COLTE Temperature Comparison
```bash
# Comprehensive comparison of all objects with both temperatures
python scripts/temperature_calculation/compare_original_vs_calculated_temperatures.py
```
- **Output:** Correlation plots, statistical reports
- **Analysis:** Comprehensive comparison between Gaia and calculated temperatures

#### 2. Parameter-Based Comparison
```bash
# Compare by parameter type (original vs default logg/feh)
python scripts/temperature_calculation/compare_gaia_vs_calculated_by_datatype.py
```

#### 3. Distribution Analysis
```bash
# Temperature distribution analysis and plots
python scripts/temperature_calculation/plot_temperature_distributions.py
```

## 🔬 Algorithm Details

### E(B-V) Reddening Processing

1. **Coordinate Analysis** - Analyze spatial coverage using Astropy coordinates
2. **Hexagonal Grid Generation** - Create optimized grid with 2-degree radius
3. **DUST Service Queries** - Parallel HTTP requests for grid points only
4. **Spatial Assignment** - Assign E(B-V) values to objects via nearest neighbor

### Temperature Calculation (COLTE Algorithm)

The COLTE (Color-Temperature) algorithm calculates stellar effective temperatures using:
- **Input:** Gaia BP-RP colors, E(B-V) values, stellar parameters (logg, [Fe/H])
- **Method:** Color-temperature relations with extinction correction
- **Output:** 4 temperature estimates per object using different E(B-V) values

**Note:** The original COLTE algorithm implementation (`scripts/temperature_calculation/colte.py`) is based on the work from https://github.com/casaluca/colte. This project includes both the original implementation and an optimized version (`colte_new.py`) with enhanced multiprocessing support.

#### Processing Features:
- **Multiprocessing:** Configurable CPU core usage (recommended: 75% of available cores)
- **Batch Processing:** Configurable batch sizes for memory optimization
- **Resume Capability:** Continue from interruption points
- **Quality Cuts:** Magnitude limits and stellar parameter validation

## 📈 Performance Results

### E(B-V) Processing Performance
- **Grid Optimization:** ~3,000-5,000 queries vs 2.18M individual queries
- **Time Reduction:** From ~37 days to ~2-3 hours (99.7% faster)
- **Coverage:** Complete spatial coverage with no gaps

### Temperature Calculation Performance
- **Multiprocessing:** Configurable CPU core usage (recommended: 75% of available cores)
- **Parameter Support:** Both original Gaia logg+[Fe/H] and default parameters (logg=4.0, feh=0.0)
- **Quality Control:** Magnitude limits and stellar parameter validation implemented

### Temperature Analysis Features
- **Multiple E(B-V) Methods:** Uses both Schlegel-Finkbeiner-Davis (SFD) and Schlafly & Finkbeiner approaches
- **Comparison Tools:** Built-in analysis for comparing with Gaia temperature measurements
- **Statistical Analysis:** Distribution analysis and correlation studies included

## 📦 Dependencies

```
astropy>=5.0          # Astronomical coordinates and tables
numpy>=1.20           # Numerical computing
scipy>=1.8            # Scientific computing
requests>=2.25        # HTTP requests for DUST service
pandas>=1.3           # Data manipulation
matplotlib>=3.5       # Plotting and visualization
polars>=0.18.0        # Fast DataFrame library for analysis
pytest>=6.0           # Testing framework
pytest-cov>=3.0       # Test coverage
```

## 🧪 Testing

```bash
# Run full test suite
pytest tests/

# Run specific module tests
python tests/test_colte.py
python tests/test_multiprocessing.py

# Test individual components
python tests/test_single_object_debug.py
```

### Test Coverage
- **Core algorithms:** COLTE temperature calculation
- **E(B-V) processing:** Coordinate analysis, spatial clustering
- **Multiprocessing:** Parallel processing validation
- **Pipeline integration:** End-to-end workflow testing

## 📊 Output Files

### E(B-V) Processing Outputs
- `data/processed/ebv_results.csv` - E(B-V) values for all objects
- `data/processed/merged_table.csv` - Combined E(B-V) and Gaia data

### Temperature Calculation Outputs
- `data/processed/temperature_results_t_bprp.csv` - 4 temperature columns per object
- `data/processed/temperature_comparison_*.png/pdf` - Correlation analysis plots
- `data/processed/temperature_distributions_*.png/pdf` - Distribution plots
- `data/processed/*_report.txt` - Statistical analysis reports

### Log Files
- `logs/` - Automatic logging with timestamps for all processing runs

## 💾 Data Availability

**Note:** Large data files are excluded from the repository to keep it lightweight and fast to clone.

### Excluded Files (gitignored)
The following large data files are not included in the repository:
- `data/colours_of_eb_stars-result.ecsv` (~243MB) - Original Gaia eclipsing binary catalog
- `data/processed/merged_table.csv` (~444MB) - Merged E(B-V) + Gaia data
- `data/processed/temperature_results_t_bprp.csv` (~148MB) - Final temperature calculation results
- `data/processed/ebv_results.csv` (~156MB) - E(B-V) processing results

### Data Generation
All data files can be regenerated using the provided scripts:

1. **Download the original Gaia catalog** and place it in `data/colours_of_eb_stars-result.ecsv`
2. **Run the E(B-V) processing pipeline** to generate `ebv_results.csv` and `merged_table.csv`
3. **Run the temperature calculation pipeline** to generate `temperature_results_t_bprp.csv`

### Requesting Processed Data
If you need access to the processed data files without running the full pipeline:

**📧 Open an issue** in this repository requesting specific data files. Include:
- Which files you need
- Intended use case
- Preferred delivery method

**Available for sharing:**
- Processed temperature results
- E(B-V) calculation results
- Analysis reports and plots (already included in repository)
- Intermediate processing files

The complete pipeline takes ~2-4 hours to run on a modern multi-core system, so generating your own data is often faster than requesting it.

## 🔧 Development

### Code Structure
- **Modular design** with separate E(B-V) and temperature calculation modules
- **Comprehensive logging** for debugging and monitoring
- **Error handling** with graceful degradation
- **Memory optimization** for large dataset processing

### Key Features
- **Resume capability** for long-running processes
- **Configurable multiprocessing** for optimal performance
- **Intermediate result caching** to avoid reprocessing
- **Comprehensive validation** and quality assessment

## 📚 Documentation

- **CLAUDE.md** - Comprehensive development guide and command reference
- **PROJECT_SUMMARY.md** - Project overview and technical details
- **Code comments** - Detailed function and module documentation
- **Test documentation** - Usage examples and validation methods

## 🤝 Contributing

This project follows Python best practices:
- **Virtual environment** management
- **Dependency management** with requirements.txt
- **Comprehensive testing** with pytest
- **Code organization** with clear module separation
- **Logging and monitoring** for production use

## 📄 License

This project processes astronomical data for scientific research purposes.