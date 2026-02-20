"""ASD file loader using pyASDReader."""

import logging
from pathlib import Path
from typing import Optional
import numpy as np

try:
    from pyASDReader import ASDFile
    HAS_ASD_READER = True
except ImportError:
    HAS_ASD_READER = False
    logging.warning("pyASDReader not available. ASD file loading will not work.")

from ..model.spectrum import Spectrum


logger = logging.getLogger(__name__)


class ASDLoaderError(Exception):
    """Exception raised when ASD file loading fails."""
    pass


def load_asd(file_path: str | Path) -> Spectrum:
    """Load an ASD spectral file.
    
    Args:
        file_path: Path to the .asd file
        
    Returns:
        Spectrum object containing wavelengths, reflectance, and metadata
        
    Raises:
        ASDLoaderError: If file cannot be loaded or parsed
    """
    if not HAS_ASD_READER:
        raise ASDLoaderError(
            "pyASDReader is not installed. Please install it with: pip install pyASDReader"
        )
    
    file_path = Path(file_path)
    
    if not file_path.exists():
        raise ASDLoaderError(f"File not found: {file_path}")
    
    if not file_path.suffix.lower() == '.asd':
        raise ASDLoaderError(f"File is not an ASD file: {file_path}")
    
    try:
        # Load ASD file
        logger.info(f"Loading ASD file: {file_path}")
        asd_file = ASDFile(str(file_path))
        
        # Extract wavelengths and reflectance
        wavelengths = np.array(asd_file.wavelengths)
        
        # Try to get reflectance, fall back to spectrum if not available
        try:
            values = np.array(asd_file.reflectance)
        except (AttributeError, KeyError):
            try:
                values = np.array(asd_file.spectrum)
            except (AttributeError, KeyError):
                raise ASDLoaderError(
                    f"Could not extract reflectance or spectrum data from {file_path.name}"
                )
        
        # Extract metadata
        metadata = {}
        
        # Try to extract common metadata fields
        metadata_fields = [
            'instrument_type',
            'file_version',
            'instrument_num',
            'sample_count',
            'dc_time',
            'dc_corr',
            'data_type',
            'ref_time',
            'ch1_wavel',
            'wavel_step',
            'data_format',
            'old_dc_count',
            'old_ref_count',
            'old_sample_count',
            'application',
            'channels',
            'app_data',
            'gps_data',
            'it',
            'fo',
            'dcc',
            'calibration',
            'instrument_num',
        ]
        
        for field in metadata_fields:
            try:
                value = getattr(asd_file, field, None)
                if value is not None:
                    metadata[field] = value
            except Exception:
                pass
        
        # Create spectrum object
        spectrum = Spectrum(
            name=file_path.stem,
            wavelengths=wavelengths,
            values=values,
            metadata=metadata
        )
        
        logger.info(
            f"Successfully loaded {file_path.name}: "
            f"{len(wavelengths)} wavelengths, "
            f"range {wavelengths[0]:.1f}-{wavelengths[-1]:.1f} nm"
        )
        
        return spectrum
        
    except ASDLoaderError:
        raise
    except Exception as e:
        logger.error(f"Error loading ASD file {file_path}: {e}", exc_info=True)
        raise ASDLoaderError(f"Failed to load {file_path.name}: {str(e)}")


def load_multiple_asd(file_paths: list[str | Path]) -> list[Spectrum]:
    """Load multiple ASD files.
    
    Args:
        file_paths: List of paths to .asd files
        
    Returns:
        List of successfully loaded Spectrum objects
        
    Note:
        Failed loads are logged but don't stop processing of other files
    """
    spectra = []
    errors = []
    
    for file_path in file_paths:
        try:
            spectrum = load_asd(file_path)
            spectra.append(spectrum)
        except ASDLoaderError as e:
            errors.append((file_path, str(e)))
            logger.error(f"Failed to load {file_path}: {e}")
    
    if errors:
        error_count = len(errors)
        logger.warning(f"Failed to load {error_count} out of {len(file_paths)} files")
    
    return spectra
