"""Spectral processing and transformation functions.

All functions are pure (non-destructive) and return new Spectrum objects.
"""

import numpy as np
from scipy.signal import savgol_filter
from typing import Optional

from ..model.spectrum import Spectrum


def crop_wavelength_range(
    spectrum: Spectrum,
    min_wavelength: float,
    max_wavelength: float
) -> Spectrum:
    """Crop spectrum to a specific wavelength range.
    
    Args:
        spectrum: Input spectrum
        min_wavelength: Minimum wavelength in nm
        max_wavelength: Maximum wavelength in nm
        
    Returns:
        New spectrum with cropped wavelength range
    """
    # Find indices within range
    mask = (spectrum.wavelengths >= min_wavelength) & (spectrum.wavelengths <= max_wavelength)
    
    if not np.any(mask):
        raise ValueError(
            f"No data points in range {min_wavelength}-{max_wavelength} nm"
        )
    
    # Create new spectrum
    result = spectrum.copy()
    result.wavelengths = spectrum.wavelengths[mask]
    result.values = spectrum.values[mask]
    result.history.append(
        f"Cropped to {min_wavelength:.1f}-{max_wavelength:.1f} nm"
    )
    
    return result


def normalize_minmax(spectrum: Spectrum) -> Spectrum:
    """Normalize spectrum values to 0-1 range using min-max normalization.
    
    Args:
        spectrum: Input spectrum
        
    Returns:
        New spectrum with normalized values
    """
    result = spectrum.copy()
    
    min_val = np.min(result.values)
    max_val = np.max(result.values)
    
    if max_val - min_val < 1e-10:
        # Avoid division by zero for flat spectra
        result.values = np.ones_like(result.values) * 0.5
    else:
        result.values = (result.values - min_val) / (max_val - min_val)
    
    result.history.append("Normalized (min-max)")
    
    return result


def normalize_at_wavelength(
    spectrum: Spectrum,
    reference_wavelength: float
) -> Spectrum:
    """Normalize spectrum by dividing by value at a reference wavelength.
    
    Args:
        spectrum: Input spectrum
        reference_wavelength: Wavelength to normalize to (in nm)
        
    Returns:
        New spectrum normalized to reference wavelength
        
    Raises:
        ValueError: If reference wavelength is outside spectrum range
    """
    if (reference_wavelength < spectrum.wavelengths[0] or 
        reference_wavelength > spectrum.wavelengths[-1]):
        raise ValueError(
            f"Reference wavelength {reference_wavelength} nm is outside "
            f"spectrum range {spectrum.wavelengths[0]:.1f}-{spectrum.wavelengths[-1]:.1f} nm"
        )
    
    result = spectrum.copy()
    
    # Interpolate value at reference wavelength
    ref_value = np.interp(reference_wavelength, spectrum.wavelengths, spectrum.values)
    
    if abs(ref_value) < 1e-10:
        raise ValueError(
            f"Reference value at {reference_wavelength} nm is too close to zero"
        )
    
    result.values = result.values / ref_value
    result.history.append(f"Normalized at {reference_wavelength:.1f} nm")
    
    return result


def smooth_savgol(
    spectrum: Spectrum,
    window_length: int = 11,
    polyorder: int = 2
) -> Spectrum:
    """Apply Savitzky-Golay smoothing filter.
    
    Args:
        spectrum: Input spectrum
        window_length: Length of filter window (must be odd, >= polyorder + 2)
        polyorder: Order of polynomial used to fit samples
        
    Returns:
        New spectrum with smoothed values
        
    Raises:
        ValueError: If parameters are invalid
    """
    if window_length % 2 == 0:
        raise ValueError("window_length must be odd")
    
    if window_length < polyorder + 2:
        raise ValueError("window_length must be >= polyorder + 2")
    
    if window_length > len(spectrum.values):
        raise ValueError(
            f"window_length ({window_length}) must be <= number of data points "
            f"({len(spectrum.values)})"
        )
    
    result = spectrum.copy()
    result.values = savgol_filter(spectrum.values, window_length, polyorder)
    result.history.append(
        f"Smoothed (Savitzky-Golay, window={window_length}, order={polyorder})"
    )
    
    return result


def smooth_moving_average(
    spectrum: Spectrum,
    window_size: int = 5
) -> Spectrum:
    """Apply simple moving average smoothing.
    
    Args:
        spectrum: Input spectrum
        window_size: Number of points to average
        
    Returns:
        New spectrum with smoothed values
        
    Raises:
        ValueError: If window_size is invalid
    """
    if window_size < 1:
        raise ValueError("window_size must be >= 1")
    
    if window_size > len(spectrum.values):
        raise ValueError(
            f"window_size ({window_size}) must be <= number of data points "
            f"({len(spectrum.values)})"
        )
    
    result = spectrum.copy()
    
    # Use numpy convolve for moving average
    kernel = np.ones(window_size) / window_size
    result.values = np.convolve(spectrum.values, kernel, mode='same')
    
    result.history.append(f"Smoothed (moving average, window={window_size})")
    
    return result


def resample_to_wavelengths(
    spectrum: Spectrum,
    target_wavelengths: np.ndarray
) -> Spectrum:
    """Resample spectrum to a new wavelength grid using linear interpolation.
    
    Args:
        spectrum: Input spectrum
        target_wavelengths: New wavelength array to resample to
        
    Returns:
        New spectrum resampled to target wavelengths
        
    Raises:
        ValueError: If target wavelengths are outside original range
    """
    target_wavelengths = np.asarray(target_wavelengths)
    
    # Check if target wavelengths are within original range
    if (np.min(target_wavelengths) < spectrum.wavelengths[0] or
        np.max(target_wavelengths) > spectrum.wavelengths[-1]):
        raise ValueError(
            f"Target wavelengths must be within original range "
            f"{spectrum.wavelengths[0]:.1f}-{spectrum.wavelengths[-1]:.1f} nm"
        )
    
    result = spectrum.copy()
    result.wavelengths = target_wavelengths
    result.values = np.interp(target_wavelengths, spectrum.wavelengths, spectrum.values)
    result.history.append(f"Resampled to {len(target_wavelengths)} wavelengths")
    
    return result
