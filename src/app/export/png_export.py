"""PNG export functionality."""

import logging
from pathlib import Path
from typing import Optional
from PySide6.QtWidgets import QWidget
from PySide6.QtGui import QImage, QPainter
from PySide6.QtCore import QSize

logger = logging.getLogger(__name__)


class PNGExportError(Exception):
    """Exception raised when PNG export fails."""
    pass


def export_widget_to_png(
    widget: QWidget,
    output_path: str | Path,
    width: int = 1920,
    height: int = 1080,
    dpi: int = 96
) -> None:
    """Export a Qt widget to PNG file.
    
    Args:
        widget: Widget to export (typically a plot widget)
        output_path: Path where PNG will be saved
        width: Image width in pixels
        height: Image height in pixels
        dpi: Dots per inch for the output image
        
    Raises:
        PNGExportError: If export fails
    """
    output_path = Path(output_path)
    
    try:
        # Create image with specified size
        image = QImage(QSize(width, height), QImage.Format_ARGB32)
        image.fill(0xFFFFFFFF)  # White background
        
        # Set DPI
        dpm = int(dpi * 39.3701)  # Convert DPI to dots per meter
        image.setDotsPerMeterX(dpm)
        image.setDotsPerMeterY(dpm)
        
        # Render widget to image
        painter = QPainter(image)
        widget.render(painter)
        painter.end()
        
        # Save to file
        success = image.save(str(output_path), "PNG")
        
        if not success:
            raise PNGExportError(f"Failed to save PNG to {output_path}")
        
        logger.info(f"Successfully exported PNG to {output_path} ({width}x{height}, {dpi} DPI)")
        
    except Exception as e:
        logger.error(f"Error exporting PNG: {e}", exc_info=True)
        raise PNGExportError(f"Failed to export PNG: {str(e)}")


def export_plot_to_png(
    plot_widget,
    output_path: str | Path,
    width: int = 1920,
    height: int = 1080,
    dpi: int = 96
) -> None:
    """Export a pyqtgraph PlotWidget to PNG.
    
    This is a convenience wrapper around export_widget_to_png for plot widgets.
    
    Args:
        plot_widget: pyqtgraph PlotWidget to export
        output_path: Path where PNG will be saved
        width: Image width in pixels
        height: Image height in pixels
        dpi: Dots per inch for the output image
        
    Raises:
        PNGExportError: If export fails
    """
    export_widget_to_png(plot_widget, output_path, width, height, dpi)
