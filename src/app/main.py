"""Main application entry point."""

import sys
import logging
from pathlib import Path

# Add src directory to path for imports to work
src_dir = Path(__file__).parent.parent
if str(src_dir) not in sys.path:
    sys.path.insert(0, str(src_dir))

from PySide6.QtWidgets import QApplication
from app.ui import MainWindow


def setup_logging():
    """Configure logging for the application."""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('spectral_viewer.log')
        ]
    )


def main():
    """Main application entry point."""
    # Setup logging
    setup_logging()
    logger = logging.getLogger(__name__)
    
    logger.info("Starting Spectral Reflectance Viewer")
    
    # Create Qt application
    app = QApplication(sys.argv)
    app.setApplicationName("Spectral Reflectance Viewer")
    app.setOrganizationName("SpectralViewer")
    
    # Create and show main window
    window = MainWindow()
    window.show()
    
    # Run application
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
