"""Main application window."""

import logging
from pathlib import Path
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QSplitter,
    QListWidget, QListWidgetItem, QPushButton, QGroupBox, QLabel,
    QSpinBox, QDoubleSpinBox, QFileDialog, QMessageBox, QComboBox,
    QCheckBox, QFormLayout
)
from PySide6.QtCore import Qt
import pyqtgraph as pg

from ..io import load_multiple_asd, ASDLoaderError
from ..model import Spectrum
from ..processing import (
    crop_wavelength_range,
    normalize_minmax,
    normalize_at_wavelength,
    smooth_savgol,
    smooth_moving_average
)
from ..export import export_plot_to_png, PNGExportError
from .plot_controller import PlotController

logger = logging.getLogger(__name__)


class MainWindow(QMainWindow):
    """Main application window for spectral viewer."""
    
    def __init__(self):
        super().__init__()
        
        self.plot_controller = None
        self.spectra = {}  # name -> Spectrum mapping
        self.processed_spectra = {}  # name -> processed Spectrum
        
        self._setup_ui()
        self._setup_menu()
        
        logger.info("Main window initialized")
    
    def _setup_ui(self):
        """Setup the user interface."""
        self.setWindowTitle("Spectral Reflectance Viewer")
        self.setGeometry(100, 100, 1400, 800)
        
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        main_layout = QHBoxLayout(central_widget)
        
        # Create splitter for resizable panels
        splitter = QSplitter(Qt.Horizontal)
        
        # Left panel - file list and controls
        left_panel = self._create_left_panel()
        splitter.addWidget(left_panel)
        
        # Right panel - plot
        right_panel = self._create_right_panel()
        splitter.addWidget(right_panel)
        
        # Set initial splitter sizes (30% left, 70% right)
        splitter.setSizes([400, 1000])
        
        main_layout.addWidget(splitter)
    
    def _create_left_panel(self) -> QWidget:
        """Create the left control panel.
        
        Returns:
            Widget containing controls
        """
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # File list group
        file_group = QGroupBox("Loaded Spectra")
        file_layout = QVBoxLayout(file_group)
        
        self.file_list = QListWidget()
        self.file_list.itemChanged.connect(self._on_spectrum_toggled)
        file_layout.addWidget(self.file_list)
        
        # File buttons
        btn_layout = QHBoxLayout()
        btn_open = QPushButton("Open Files...")
        btn_open.clicked.connect(self._on_open_files)
        btn_clear = QPushButton("Clear All")
        btn_clear.clicked.connect(self._on_clear_all)
        btn_layout.addWidget(btn_open)
        btn_layout.addWidget(btn_clear)
        file_layout.addLayout(btn_layout)
        
        layout.addWidget(file_group)
        
        # Processing controls
        process_group = self._create_processing_controls()
        layout.addWidget(process_group)
        
        # Export controls
        export_group = self._create_export_controls()
        layout.addWidget(export_group)
        
        layout.addStretch()
        
        return panel
    
    def _create_processing_controls(self) -> QWidget:
        """Create processing controls group.
        
        Returns:
            Widget containing processing controls
        """
        group = QGroupBox("Processing")
        layout = QVBoxLayout(group)
        
        # Crop controls
        crop_layout = QFormLayout()
        self.crop_min = QDoubleSpinBox()
        self.crop_min.setRange(0, 10000)
        self.crop_min.setValue(400)
        self.crop_min.setSuffix(" nm")
        
        self.crop_max = QDoubleSpinBox()
        self.crop_max.setRange(0, 10000)
        self.crop_max.setValue(2500)
        self.crop_max.setSuffix(" nm")
        
        crop_layout.addRow("Min λ:", self.crop_min)
        crop_layout.addRow("Max λ:", self.crop_max)
        
        btn_crop = QPushButton("Crop Range")
        btn_crop.clicked.connect(self._on_crop)
        
        layout.addLayout(crop_layout)
        layout.addWidget(btn_crop)
        
        # Normalization
        norm_layout = QFormLayout()
        self.norm_type = QComboBox()
        self.norm_type.addItems(["Min-Max", "At Wavelength"])
        self.norm_type.currentIndexChanged.connect(self._on_norm_type_changed)
        
        self.norm_wavelength = QDoubleSpinBox()
        self.norm_wavelength.setRange(0, 10000)
        self.norm_wavelength.setValue(1000)
        self.norm_wavelength.setSuffix(" nm")
        self.norm_wavelength.setEnabled(False)
        
        norm_layout.addRow("Type:", self.norm_type)
        norm_layout.addRow("Ref λ:", self.norm_wavelength)
        
        btn_normalize = QPushButton("Normalize")
        btn_normalize.clicked.connect(self._on_normalize)
        
        layout.addLayout(norm_layout)
        layout.addWidget(btn_normalize)
        
        # Smoothing
        smooth_layout = QFormLayout()
        self.smooth_type = QComboBox()
        self.smooth_type.addItems(["Savitzky-Golay", "Moving Average"])
        
        self.smooth_window = QSpinBox()
        self.smooth_window.setRange(3, 101)
        self.smooth_window.setValue(11)
        self.smooth_window.setSingleStep(2)
        
        smooth_layout.addRow("Type:", self.smooth_type)
        smooth_layout.addRow("Window:", self.smooth_window)
        
        btn_smooth = QPushButton("Smooth")
        btn_smooth.clicked.connect(self._on_smooth)
        
        layout.addLayout(smooth_layout)
        layout.addWidget(btn_smooth)
        
        # Reset button
        btn_reset = QPushButton("Reset to Original")
        btn_reset.clicked.connect(self._on_reset)
        layout.addWidget(btn_reset)
        
        return group
    
    def _create_export_controls(self) -> QWidget:
        """Create export controls group.
        
        Returns:
            Widget containing export controls
        """
        group = QGroupBox("Export")
        layout = QVBoxLayout(group)
        
        # PNG export settings
        png_layout = QFormLayout()
        
        self.export_width = QSpinBox()
        self.export_width.setRange(640, 7680)
        self.export_width.setValue(1920)
        self.export_width.setSuffix(" px")
        
        self.export_height = QSpinBox()
        self.export_height.setRange(480, 4320)
        self.export_height.setValue(1080)
        self.export_height.setSuffix(" px")
        
        self.export_dpi = QSpinBox()
        self.export_dpi.setRange(72, 600)
        self.export_dpi.setValue(96)
        self.export_dpi.setSuffix(" DPI")
        
        png_layout.addRow("Width:", self.export_width)
        png_layout.addRow("Height:", self.export_height)
        png_layout.addRow("DPI:", self.export_dpi)
        
        layout.addLayout(png_layout)
        
        btn_export_png = QPushButton("Export as PNG...")
        btn_export_png.clicked.connect(self._on_export_png)
        layout.addWidget(btn_export_png)
        
        return group
    
    def _create_right_panel(self) -> QWidget:
        """Create the right plot panel.
        
        Returns:
            Widget containing plot
        """
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # Create plot widget
        self.plot_widget = pg.PlotWidget()
        self.plot_controller = PlotController(self.plot_widget)
        
        layout.addWidget(self.plot_widget)
        
        # Plot controls
        controls_layout = QHBoxLayout()
        
        btn_auto_range = QPushButton("Auto Range")
        btn_auto_range.clicked.connect(self._on_auto_range)
        controls_layout.addWidget(btn_auto_range)
        
        controls_layout.addStretch()
        
        layout.addLayout(controls_layout)
        
        return panel
    
    def _setup_menu(self):
        """Setup the menu bar."""
        menubar = self.menuBar()
        
        # File menu
        file_menu = menubar.addMenu("&File")
        
        open_action = file_menu.addAction("&Open ASD Files...")
        open_action.setShortcut("Ctrl+O")
        open_action.triggered.connect(self._on_open_files)
        
        file_menu.addSeparator()
        
        export_png_action = file_menu.addAction("&Export as PNG...")
        export_png_action.setShortcut("Ctrl+E")
        export_png_action.triggered.connect(self._on_export_png)
        
        file_menu.addSeparator()
        
        quit_action = file_menu.addAction("&Quit")
        quit_action.setShortcut("Ctrl+Q")
        quit_action.triggered.connect(self.close)
        
        # Help menu
        help_menu = menubar.addMenu("&Help")
        about_action = help_menu.addAction("&About")
        about_action.triggered.connect(self._on_about)
    
    def _on_open_files(self):
        """Handle open files action."""
        file_paths, _ = QFileDialog.getOpenFileNames(
            self,
            "Open ASD Files",
            "",
            "ASD Files (*.asd);;All Files (*)"
        )
        
        if not file_paths:
            return
        
        try:
            spectra = load_multiple_asd(file_paths)
            
            if not spectra:
                QMessageBox.warning(
                    self,
                    "No Files Loaded",
                    "No valid ASD files could be loaded."
                )
                return
            
            # Add to list and plot
            for spectrum in spectra:
                self._add_spectrum(spectrum)
            
            # Auto-range to show all data
            self.plot_controller.auto_range()
            
            QMessageBox.information(
                self,
                "Files Loaded",
                f"Successfully loaded {len(spectra)} spectra."
            )
            
        except Exception as e:
            logger.error(f"Error loading files: {e}", exc_info=True)
            QMessageBox.critical(
                self,
                "Error",
                f"Failed to load files:\n{str(e)}"
            )
    
    def _add_spectrum(self, spectrum: Spectrum):
        """Add a spectrum to the list and plot.
        
        Args:
            spectrum: Spectrum to add
        """
        # Store original and processed versions
        self.spectra[spectrum.name] = spectrum
        self.processed_spectra[spectrum.name] = spectrum.copy()
        
        # Add to list widget with checkbox
        item = QListWidgetItem(spectrum.name)
        item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
        item.setCheckState(Qt.Checked)
        self.file_list.addItem(item)
        
        # Add to plot
        self.plot_controller.add_spectrum(spectrum, visible=True)
    
    def _on_spectrum_toggled(self, item: QListWidgetItem):
        """Handle spectrum visibility toggle.
        
        Args:
            item: List item that was toggled
        """
        name = item.text()
        visible = item.checkState() == Qt.Checked
        self.plot_controller.set_spectrum_visible(name, visible)
    
    def _on_clear_all(self):
        """Handle clear all action."""
        reply = QMessageBox.question(
            self,
            "Clear All",
            "Remove all loaded spectra?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.file_list.clear()
            self.plot_controller.clear_all()
            self.spectra.clear()
            self.processed_spectra.clear()
    
    def _get_selected_spectra(self) -> list[str]:
        """Get names of selected (checked) spectra.
        
        Returns:
            List of spectrum names
        """
        selected = []
        for i in range(self.file_list.count()):
            item = self.file_list.item(i)
            if item.checkState() == Qt.Checked:
                selected.append(item.text())
        return selected
    
    def _on_crop(self):
        """Handle crop action."""
        selected = self._get_selected_spectra()
        if not selected:
            QMessageBox.warning(self, "No Selection", "Please select spectra to process.")
            return
        
        min_wl = self.crop_min.value()
        max_wl = self.crop_max.value()
        
        if min_wl >= max_wl:
            QMessageBox.warning(self, "Invalid Range", "Min wavelength must be less than max.")
            return
        
        try:
            for name in selected:
                spectrum = self.processed_spectra[name]
                cropped = crop_wavelength_range(spectrum, min_wl, max_wl)
                self.processed_spectra[name] = cropped
                self.plot_controller.update_spectrum(cropped)
            
            logger.info(f"Cropped {len(selected)} spectra to {min_wl}-{max_wl} nm")
            
        except Exception as e:
            logger.error(f"Error cropping: {e}", exc_info=True)
            QMessageBox.critical(self, "Error", f"Failed to crop:\n{str(e)}")
    
    def _on_normalize(self):
        """Handle normalize action."""
        selected = self._get_selected_spectra()
        if not selected:
            QMessageBox.warning(self, "No Selection", "Please select spectra to process.")
            return
        
        try:
            norm_type = self.norm_type.currentText()
            
            for name in selected:
                spectrum = self.processed_spectra[name]
                
                if norm_type == "Min-Max":
                    normalized = normalize_minmax(spectrum)
                else:  # At Wavelength
                    ref_wl = self.norm_wavelength.value()
                    normalized = normalize_at_wavelength(spectrum, ref_wl)
                
                self.processed_spectra[name] = normalized
                self.plot_controller.update_spectrum(normalized)
            
            logger.info(f"Normalized {len(selected)} spectra ({norm_type})")
            
        except Exception as e:
            logger.error(f"Error normalizing: {e}", exc_info=True)
            QMessageBox.critical(self, "Error", f"Failed to normalize:\n{str(e)}")
    
    def _on_smooth(self):
        """Handle smooth action."""
        selected = self._get_selected_spectra()
        if not selected:
            QMessageBox.warning(self, "No Selection", "Please select spectra to process.")
            return
        
        try:
            smooth_type = self.smooth_type.currentText()
            window = self.smooth_window.value()
            
            # Ensure window is odd for Savitzky-Golay
            if smooth_type == "Savitzky-Golay" and window % 2 == 0:
                window += 1
                self.smooth_window.setValue(window)
            
            for name in selected:
                spectrum = self.processed_spectra[name]
                
                if smooth_type == "Savitzky-Golay":
                    smoothed = smooth_savgol(spectrum, window_length=window)
                else:  # Moving Average
                    smoothed = smooth_moving_average(spectrum, window_size=window)
                
                self.processed_spectra[name] = smoothed
                self.plot_controller.update_spectrum(smoothed)
            
            logger.info(f"Smoothed {len(selected)} spectra ({smooth_type}, window={window})")
            
        except Exception as e:
            logger.error(f"Error smoothing: {e}", exc_info=True)
            QMessageBox.critical(self, "Error", f"Failed to smooth:\n{str(e)}")
    
    def _on_reset(self):
        """Handle reset to original action."""
        selected = self._get_selected_spectra()
        if not selected:
            QMessageBox.warning(self, "No Selection", "Please select spectra to reset.")
            return
        
        for name in selected:
            original = self.spectra[name]
            self.processed_spectra[name] = original.copy()
            self.plot_controller.update_spectrum(original)
        
        logger.info(f"Reset {len(selected)} spectra to original")
    
    def _on_norm_type_changed(self):
        """Handle normalization type change."""
        is_at_wavelength = self.norm_type.currentText() == "At Wavelength"
        self.norm_wavelength.setEnabled(is_at_wavelength)
    
    def _on_auto_range(self):
        """Handle auto range action."""
        self.plot_controller.auto_range()
    
    def _on_export_png(self):
        """Handle PNG export action."""
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Export as PNG",
            "",
            "PNG Files (*.png);;All Files (*)"
        )
        
        if not file_path:
            return
        
        # Ensure .png extension
        if not file_path.lower().endswith('.png'):
            file_path += '.png'
        
        try:
            width = self.export_width.value()
            height = self.export_height.value()
            dpi = self.export_dpi.value()
            
            export_plot_to_png(self.plot_widget, file_path, width, height, dpi)
            
            QMessageBox.information(
                self,
                "Export Successful",
                f"Plot exported to:\n{file_path}"
            )
            
        except Exception as e:
            logger.error(f"Error exporting PNG: {e}", exc_info=True)
            QMessageBox.critical(
                self,
                "Export Failed",
                f"Failed to export PNG:\n{str(e)}"
            )
    
    def _on_about(self):
        """Handle about action."""
        QMessageBox.about(
            self,
            "About Spectral Viewer",
            "<h3>Spectral Reflectance Viewer</h3>"
            "<p>Version 0.1.0</p>"
            "<p>A desktop tool for viewing and exporting ASD spectral reflectance data.</p>"
            "<p>Features:</p>"
            "<ul>"
            "<li>Load ASD spectral files (.asd format)</li>"
            "<li>Interactive plotting with zoom and pan</li>"
            "<li>Spectral processing (crop, normalize, smooth)</li>"
            "<li>Export to PNG</li>"
            "</ul>"
        )
