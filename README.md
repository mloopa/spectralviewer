# Spectral Reflectance Viewer

A desktop application for viewing, manipulating, and exporting ASD spectral reflectance data.

## Features

- Load ASD spectral files (.asd format, versions 1-8)
- Interactive plotting with zoom, pan, and cursor readout
- Spectral manipulation tools:
  - Wavelength range cropping
  - Normalization (min-max and reference wavelength)
  - Smoothing (Savitzky-Golay filter)
- Export plots to PNG with configurable resolution
- Export processed data to CSV

## Installation

### Requirements

- Python 3.9 or higher

### Setup

```bash
# Install dependencies
pip install -e .

# For development
pip install -e ".[dev]"
```

## Usage

```bash
# Run the application (recommended)
python run.py

# Or run directly
python src/app/main.py

# After pip install -e .
spectral-viewer
```

## Quick Start

1. **Open Files**: File → Open ASD Files (or Ctrl+O)
2. **View Spectra**: Select spectra from the list to toggle visibility
3. **Manipulate**: Use the processing panel to apply transforms
4. **Export**: File → Export as PNG (or Ctrl+E)

## Architecture

- `src/app/io/` - File loading and parsing
- `src/app/model/` - Data models (Spectrum)
- `src/app/processing/` - Transform functions
- `src/app/ui/` - User interface components
- `src/app/export/` - Export functionality

## Development

Run tests:
```bash
pytest tests/
```

## License

MIT License
