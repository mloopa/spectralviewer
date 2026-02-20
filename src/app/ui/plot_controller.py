"""Plot controller for managing spectral visualizations."""

import logging
import pyqtgraph as pg
from PySide6.QtGui import QColor
from typing import Dict, List
import numpy as np

from ..model.spectrum import Spectrum

logger = logging.getLogger(__name__)


# Color palette for multiple spectra
COLOR_PALETTE = [
    '#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd',
    '#8c564b', '#e377c2', '#7f7f7f', '#bcbd22', '#17becf',
    '#aec7e8', '#ffbb78', '#98df8a', '#ff9896', '#c5b0d5',
]


class PlotController:
    """Controls plotting of spectra in a pyqtgraph PlotWidget."""
    
    def __init__(self, plot_widget: pg.PlotWidget):
        """Initialize plot controller.
        
        Args:
            plot_widget: pyqtgraph PlotWidget to control
        """
        self.plot_widget = plot_widget
        self.plot_items: Dict[str, pg.PlotDataItem] = {}
        self.spectra: Dict[str, Spectrum] = {}
        self.visible: Dict[str, bool] = {}
        
        # Configure plot
        self._setup_plot()
    
    def _setup_plot(self):
        """Configure plot appearance and behavior."""
        # Set labels
        self.plot_widget.setLabel('bottom', 'Wavelength', units='nm')
        self.plot_widget.setLabel('left', 'Reflectance')
        
        # Enable grid
        self.plot_widget.showGrid(x=True, y=True, alpha=0.3)
        
        # Enable legend
        self.plot_widget.addLegend()
        
        # Set background to white
        self.plot_widget.setBackground('w')
        
        # Enable mouse interaction
        self.plot_widget.setMouseEnabled(x=True, y=True)
        
        # Enable crosshair cursor for readout
        self.vline = pg.InfiniteLine(angle=90, movable=False, pen=pg.mkPen('k', width=1, style=pg.QtCore.Qt.DashLine))
        self.hline = pg.InfiniteLine(angle=0, movable=False, pen=pg.mkPen('k', width=1, style=pg.QtCore.Qt.DashLine))
        self.plot_widget.addItem(self.vline, ignoreBounds=True)
        self.plot_widget.addItem(self.hline, ignoreBounds=True)
        
        # Hide crosshair by default
        self.vline.setVisible(False)
        self.hline.setVisible(False)
        
        # Connect mouse move for cursor readout
        self.plot_widget.scene().sigMouseMoved.connect(self._on_mouse_moved)
    
    def add_spectrum(self, spectrum: Spectrum, visible: bool = True):
        """Add a spectrum to the plot.
        
        Args:
            spectrum: Spectrum to add
            visible: Whether to initially show the spectrum
        """
        if spectrum.name in self.spectra:
            logger.warning(f"Spectrum {spectrum.name} already exists, replacing")
            self.remove_spectrum(spectrum.name)
        
        self.spectra[spectrum.name] = spectrum
        self.visible[spectrum.name] = visible
        
        # Choose color
        color_idx = len(self.plot_items) % len(COLOR_PALETTE)
        color = COLOR_PALETTE[color_idx]
        
        # Create plot item
        pen = pg.mkPen(color=color, width=2)
        plot_item = self.plot_widget.plot(
            spectrum.wavelengths,
            spectrum.values,
            pen=pen,
            name=spectrum.name
        )
        
        self.plot_items[spectrum.name] = plot_item
        
        if not visible:
            plot_item.setVisible(False)
        
        logger.info(f"Added spectrum {spectrum.name} to plot")
    
    def remove_spectrum(self, name: str):
        """Remove a spectrum from the plot.
        
        Args:
            name: Name of spectrum to remove
        """
        if name in self.plot_items:
            self.plot_widget.removeItem(self.plot_items[name])
            del self.plot_items[name]
            del self.spectra[name]
            del self.visible[name]
            logger.info(f"Removed spectrum {name} from plot")
    
    def set_spectrum_visible(self, name: str, visible: bool):
        """Set visibility of a spectrum.
        
        Args:
            name: Name of spectrum
            visible: Whether to show the spectrum
        """
        if name in self.plot_items:
            self.plot_items[name].setVisible(visible)
            self.visible[name] = visible
    
    def update_spectrum(self, spectrum: Spectrum):
        """Update an existing spectrum's data.
        
        Args:
            spectrum: Updated spectrum (must have same name as existing)
        """
        if spectrum.name not in self.plot_items:
            logger.warning(f"Spectrum {spectrum.name} not found, adding it")
            self.add_spectrum(spectrum)
            return
        
        # Update data
        self.spectra[spectrum.name] = spectrum
        self.plot_items[spectrum.name].setData(
            spectrum.wavelengths,
            spectrum.values
        )
        
        logger.info(f"Updated spectrum {spectrum.name}")
    
    def clear_all(self):
        """Remove all spectra from plot."""
        for name in list(self.plot_items.keys()):
            self.remove_spectrum(name)
    
    def set_wavelength_range(self, min_wl: float, max_wl: float):
        """Set the visible wavelength range.
        
        Args:
            min_wl: Minimum wavelength in nm
            max_wl: Maximum wavelength in nm
        """
        self.plot_widget.setXRange(min_wl, max_wl, padding=0)
    
    def set_value_range(self, min_val: float, max_val: float):
        """Set the visible value range.
        
        Args:
            min_val: Minimum value
            max_val: Maximum value
        """
        self.plot_widget.setYRange(min_val, max_val, padding=0)
    
    def auto_range(self):
        """Auto-scale the plot to fit all visible data."""
        self.plot_widget.autoRange()
    
    def get_spectra_list(self) -> List[str]:
        """Get list of spectrum names.
        
        Returns:
            List of spectrum names
        """
        return list(self.spectra.keys())
    
    def get_spectrum(self, name: str) -> Spectrum:
        """Get spectrum by name.
        
        Args:
            name: Spectrum name
            
        Returns:
            Spectrum object
        """
        return self.spectra[name]
    
    def _on_mouse_moved(self, pos):
        """Handle mouse movement for cursor readout.
        
        Args:
            pos: Mouse position in scene coordinates
        """
        # Check if mouse is within plot area
        if self.plot_widget.sceneBoundingRect().contains(pos):
            mouse_point = self.plot_widget.plotItem.vb.mapSceneToView(pos)
            
            # Update crosshair position
            self.vline.setPos(mouse_point.x())
            self.hline.setPos(mouse_point.y())
            
            # Show crosshair
            self.vline.setVisible(True)
            self.hline.setVisible(True)
            
            # Update title with cursor position
            title = f"Wavelength: {mouse_point.x():.2f} nm, Value: {mouse_point.y():.4f}"
            self.plot_widget.setTitle(title)
        else:
            # Hide crosshair when outside plot
            self.vline.setVisible(False)
            self.hline.setVisible(False)
