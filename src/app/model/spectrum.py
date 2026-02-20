"""Spectrum data model."""

from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List
import numpy as np


@dataclass
class Spectrum:
    """Represents a spectral measurement with metadata and processing history.
    
    Attributes:
        name: Human-readable name for the spectrum
        wavelengths: Array of wavelength values in nanometers
        values: Array of reflectance/radiance values
        metadata: Dictionary containing instrument info, timestamp, etc.
        history: List of processing steps applied to this spectrum
        original_values: Original unprocessed values (for revert functionality)
    """
    name: str
    wavelengths: np.ndarray
    values: np.ndarray
    metadata: Dict[str, Any] = field(default_factory=dict)
    history: List[str] = field(default_factory=list)
    original_values: Optional[np.ndarray] = None
    
    def __post_init__(self):
        """Ensure arrays are numpy arrays and store original values."""
        self.wavelengths = np.asarray(self.wavelengths)
        self.values = np.asarray(self.values)
        
        # Store original values if not already set
        if self.original_values is None:
            self.original_values = self.values.copy()
        else:
            self.original_values = np.asarray(self.original_values)
    
    def copy(self) -> 'Spectrum':
        """Create a deep copy of this spectrum."""
        return Spectrum(
            name=self.name,
            wavelengths=self.wavelengths.copy(),
            values=self.values.copy(),
            metadata=self.metadata.copy(),
            history=self.history.copy(),
            original_values=self.original_values.copy() if self.original_values is not None else None
        )
    
    def reset_to_original(self) -> None:
        """Reset values to original unprocessed state."""
        if self.original_values is not None:
            self.values = self.original_values.copy()
            self.history.clear()
    
    @property
    def wavelength_range(self) -> tuple[float, float]:
        """Get the min and max wavelength values."""
        return float(np.min(self.wavelengths)), float(np.max(self.wavelengths))
    
    @property
    def value_range(self) -> tuple[float, float]:
        """Get the min and max reflectance values."""
        return float(np.min(self.values)), float(np.max(self.values))
    
    def get_value_at_wavelength(self, wavelength: float) -> Optional[float]:
        """Get interpolated value at a specific wavelength.
        
        Args:
            wavelength: Target wavelength in nm
            
        Returns:
            Interpolated value or None if wavelength is out of range
        """
        if wavelength < self.wavelengths[0] or wavelength > self.wavelengths[-1]:
            return None
        
        return float(np.interp(wavelength, self.wavelengths, self.values))
