"""Tests for spectral transforms."""

import pytest
import numpy as np

from app.model import Spectrum
from app.processing import (
    crop_wavelength_range,
    normalize_minmax,
    normalize_at_wavelength,
    smooth_savgol,
    smooth_moving_average,
    resample_to_wavelengths
)


def create_test_spectrum():
    """Create a test spectrum."""
    wavelengths = np.linspace(400, 2500, 2101)
    values = np.sin(wavelengths / 100) * 0.5 + 0.5
    return Spectrum(
        name="test",
        wavelengths=wavelengths,
        values=values
    )


def test_crop_wavelength_range():
    """Test cropping wavelength range."""
    spectrum = create_test_spectrum()
    cropped = crop_wavelength_range(spectrum, 500, 1500)
    
    assert len(cropped.wavelengths) < len(spectrum.wavelengths)
    assert cropped.wavelengths[0] >= 500
    assert cropped.wavelengths[-1] <= 1500
    assert "Cropped" in cropped.history[0]


def test_crop_invalid_range():
    """Test cropping with invalid range."""
    spectrum = create_test_spectrum()
    
    with pytest.raises(ValueError):
        crop_wavelength_range(spectrum, 3000, 4000)


def test_normalize_minmax():
    """Test min-max normalization."""
    spectrum = create_test_spectrum()
    normalized = normalize_minmax(spectrum)
    
    assert np.min(normalized.values) >= 0
    assert np.max(normalized.values) <= 1
    assert "Normalized (min-max)" in normalized.history[0]


def test_normalize_at_wavelength():
    """Test normalization at reference wavelength."""
    spectrum = create_test_spectrum()
    normalized = normalize_at_wavelength(spectrum, 1000)
    
    # Value at 1000nm should be close to 1.0
    ref_value = normalized.get_value_at_wavelength(1000)
    assert ref_value is not None
    assert abs(ref_value - 1.0) < 0.01
    assert "Normalized at" in normalized.history[0]


def test_normalize_at_invalid_wavelength():
    """Test normalization with invalid reference wavelength."""
    spectrum = create_test_spectrum()
    
    with pytest.raises(ValueError):
        normalize_at_wavelength(spectrum, 5000)


def test_smooth_savgol():
    """Test Savitzky-Golay smoothing."""
    spectrum = create_test_spectrum()
    smoothed = smooth_savgol(spectrum, window_length=11, polyorder=2)
    
    assert len(smoothed.values) == len(spectrum.values)
    assert "Smoothed (Savitzky-Golay" in smoothed.history[0]


def test_smooth_savgol_invalid_params():
    """Test Savitzky-Golay with invalid parameters."""
    spectrum = create_test_spectrum()
    
    # Even window length
    with pytest.raises(ValueError):
        smooth_savgol(spectrum, window_length=10)
    
    # Window too small
    with pytest.raises(ValueError):
        smooth_savgol(spectrum, window_length=3, polyorder=3)


def test_smooth_moving_average():
    """Test moving average smoothing."""
    spectrum = create_test_spectrum()
    smoothed = smooth_moving_average(spectrum, window_size=5)
    
    assert len(smoothed.values) == len(spectrum.values)
    assert "Smoothed (moving average" in smoothed.history[0]


def test_resample_to_wavelengths():
    """Test resampling to new wavelength grid."""
    spectrum = create_test_spectrum()
    new_wavelengths = np.linspace(500, 2000, 1501)
    resampled = resample_to_wavelengths(spectrum, new_wavelengths)
    
    assert len(resampled.wavelengths) == len(new_wavelengths)
    assert np.allclose(resampled.wavelengths, new_wavelengths)
    assert "Resampled" in resampled.history[0]


def test_spectrum_copy_independence():
    """Test that spectrum copy is independent."""
    spectrum = create_test_spectrum()
    cropped = crop_wavelength_range(spectrum, 500, 1500)
    
    # Original should be unchanged
    assert len(spectrum.wavelengths) > len(cropped.wavelengths)
    assert len(spectrum.history) == 0
    assert len(cropped.history) == 1
