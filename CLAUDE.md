# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This project processes stellar effective temperatures for Gaia eclipsing binary stars, focusing on:
1. **E(B-V) reddening calculation** using an efficient hexagonal grid approach
2. **Temperature calculation** using the COLTE (Color-Temperature) algorithm

The main innovation is reducing E(B-V) processing time from ~37 days to ~2-3 hours for 2.18M objects by using spatial grid optimization instead of individual queries.

## Common Commands

### Environment Setup
```bash
# Activate virtual environment (always required before running scripts)
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### Running Main Processing Pipelines
```bash
# Full E(B-V) processing pipeline for all objects (~2-3 hours)
python scripts/ebv_processing/run_full_pipeline.py

# Temperature calculation pipeline (full dataset with optimal multiprocessing)
python scripts/temperature_calculation/calculate_temperatures_final.py --processes 12 --batch-size 2000

# Temperature calculation with test mode
python scripts/temperature_calculation/calculate_temperatures_final.py --test --processes 4

# Test E(B-V) processing with small samples
python scripts/ebv_processing/example_usage.py

# Test temperature calculations
python tests/test_single_object.py
python tests/test_small_batch.py
```

### Testing
```bash
# Run test suite
pytest tests/

# Run specific module tests
python tests/test_colte.py
python tests/test_multiprocessing.py
```

### Debugging and Monitoring
```bash
# Check temperature calculation progress
python scripts/temperature_calculation/check_progress.py

# Monitor E(B-V) processing progress
python scripts/ebv_processing/monitor_progress.py

# Monitor temperature calculation progress
python scripts/temperature_calculation/monitor_temperature_progress.py

# Debug and analyze processing
python scripts/temperature_calculation/analyze_quality_cuts.py
python scripts/temperature_calculation/analyze_temperature_statistics.py
python tests/test_single_object_debug.py
```

### Resume Interrupted Processing
```bash
# Resume temperature calculations from where they stopped
python scripts/temperature_calculation/calculate_temperatures_resume.py

# Clean up invalid entries and resume (if results file is corrupted)
python scripts/temperature_calculation/cleanup_and_resume.py
```

### Analysis and Validation
```bash
# Compare Gaia temperatures with calculated temperatures (comprehensive analysis)
python scripts/temperature_calculation/compare_original_vs_calculated_temperatures.py

# Compare by parameter type (original vs default logg/feh)
python scripts/temperature_calculation/compare_gaia_vs_calculated_by_datatype.py

# Analyze temperature distributions (Gaia vs calculated)
python scripts/temperature_calculation/plot_temperature_distributions.py
```

## Project Architecture

### Core Processing Modules (`src/ebv_processing/`)
- **`main.py`**: Main E(B-V) processing pipeline with 6-step workflow
- **`coordinate_analysis.py`**: Spatial coverage analysis using Astropy coordinates
- **`hexagonal_grid.py`**: Hexagonal grid generation and optimization for efficient coverage
- **`dust_query.py`**: Parallel DUST service queries with concurrent HTTP requests
- **`spatial_clustering.py`**: Object-to-grid assignment and E(B-V) value assignment

### Organized Processing Scripts

#### E(B-V) Processing Scripts (`scripts/ebv_processing/`)
- **`run_full_pipeline.py`**: Full E(B-V) processing pipeline (2-3 hours)
- **`dust_query.py`**: Direct DUST service interface for E(B-V) queries
- **`example_usage.py`**: Simple usage examples for testing
- **`monitor_progress.py`**: Progress monitoring for E(B-V) processing
- **`estimate_processing.py`**: Processing time estimation

#### Temperature Calculation Scripts (`scripts/temperature_calculation/`)
- **`calculate_temperatures_final.py`**: Main temperature calculation with multiprocessing
- **`colte_new.py`**: Core COLTE algorithm for stellar effective temperature calculation
- **`colte.py`**: Original COLTE algorithm (legacy)
- **`analyze_quality_cuts.py`**: Quality cut analysis and debugging
- **`analyze_temperature_statistics.py`**: Statistical analysis of temperature calculation results
- **`monitor_temperature_progress.py`**: Temperature calculation progress monitoring
- **`compare_original_vs_calculated_temperatures.py`**: Compare Gaia vs calculated temperatures (all objects)
- **`compare_gaia_vs_calculated_by_datatype.py`**: Compare Gaia vs calculated temperatures by parameter type
- **`plot_temperature_distributions.py`**: Distribution analysis of Gaia vs calculated temperatures
- **`calculate_temperatures_resume.py`**: Resume interrupted temperature calculations
- **`cleanup_and_resume.py`**: Clean corrupted results and resume processing

## Data Flow

1. **Input**: `data/colours_of_eb_stars-result.ecsv` (2.18M Gaia objects)
2. **E(B-V) Processing**:
   - Spatial analysis → Hexagonal grid → DUST queries → Object assignment
   - Output: `data/processed/ebv_results.csv`
3. **Temperature Calculation**:
   - Input: `data/processed/merged_table.csv` (merged E(B-V) + Gaia data)
   - Uses 4 different E(B-V) values per object (ebv_sandf, ebv_sfd, mean_ebv_sandf, mean_ebv_sfd)
   - Multiprocessing with configurable processes and batch sizes
   - Output: `data/processed/temperature_results_t_bprp.csv` (4 temperature columns per object)
4. **Analysis and Validation**:
   - Statistical analysis of calculation success rates and quality cuts
   - Comparison of Gaia T_eff vs calculated COLTE temperatures
   - Temperature distribution analysis and correlation studies
   - Output: Plots, reports, and statistical summaries in `data/processed/`

## Development Environment

- **Python**: Uses `.venv/bin/python3` (virtual environment)
- **Dependencies**: Astronomy-focused (astropy, numpy, scipy, pandas, matplotlib)
- **Testing**: pytest with coverage
- **Logging**: Automatic logging to `logs/` directory with timestamps

## Performance Characteristics

- **E(B-V) Processing**: ~3,000-5,000 grid queries vs 2.18M individual queries
- **Multiprocessing**: Utilizes all available CPU cores for temperature calculations
- **Memory**: Designed to handle large datasets (2.18M objects) efficiently
- **Caching**: Intermediate results saved to avoid reprocessing

## Temperature Calculation Results & Analysis

### Processing Performance (Latest Run)
- **Total objects processed:** 2,184,477
- **Processing time:** 23.7 minutes (1,423 seconds) using 12 cores
- **Success rate:** 95.8% (2,092,290 successful temperature calculations)
- **Batch configuration:** 2,000 objects per batch, 1,093 batches total
- **Multiprocessing:** Optimal performance with 75% of available cores (12/16)

### Quality Cut Analysis
- **98.1%** of objects pass all quality cuts with default parameters (logg=4.0, feh=0.0)
- **78.4%** pass when using original Gaia logg/[Fe/H] data
- **99.7%** have valid BP/RP magnitudes ≥5
- **100%** have valid E(B-V) values ≥0
- Main failures due to magnitude limits and stellar parameter ranges

### Parameter Usage Statistics
- **Original parameters:** 58.4% (1,276,166 objects) using Gaia logg+[Fe/H] → 97.5% success
- **Default parameters:** 41.6% (908,311 objects) using logg=4.0, feh=0.0 → 93.3% success
- Objects with original Gaia parameters achieve higher calculation success rates

### Gaia vs COLTE Temperature Comparison
**Key Finding:** All objects with Gaia T_eff also have original Gaia logg+[Fe/H] values (100% correlation)

**Distribution Analysis (1.24M objects with both Gaia and calculated temperatures):**
- **Gaia T_eff:** Mean = 5,465K, Median = 5,025K, Std = 1,714K
- **Calculated (SandF):** Mean = 6,655K, Median = 5,440K, Std = 4,256K
- **Calculated (SFD):** Mean = 7,225K, Median = 5,576K, Std = 5,484K

**Systematic Differences:**
- **SandF E(B-V):** +1,198K higher than Gaia on average
- **SFD E(B-V):** +1,769K higher than Gaia on average
- Both calculated distributions are statistically significantly different from Gaia (p < 0.001)
- Calculated temperatures show higher variance than Gaia temperatures

### Output Files Generated
- `data/processed/temperature_results_t_bprp.csv`: Complete temperature results
- `data/processed/temperature_comparison_*.png/pdf`: Correlation analysis plots
- `data/processed/temperature_distributions_*.png/pdf`: Distribution comparison plots
- `data/processed/*_report.txt`: Statistical analysis reports

## Important Notes

- Always activate the virtual environment first: `source .venv/bin/activate`
- Large processing jobs create extensive logging in `logs/` directory
- Intermediate results saved in `data/processed/` for resume capability
- Scripts handle both full datasets and test subsets automatically
- Temperature calculations use 75% of available CPU cores for optimal performance
- Analysis shows systematic differences between Gaia and COLTE temperature scales