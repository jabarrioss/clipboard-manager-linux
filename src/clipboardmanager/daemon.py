"""
Clipboard Manager Daemon - Main Entry Point.

Initializes and coordinates all components of the clipboard manager.
"""

import sys
import signal
import logging
from pathlib import Path

from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt

# Import our modules
from clipboardmanager.security.keyring_manager import KeyringManager
from clipboardmanager.security.sensitive_detector import SensitiveDataDetector
from clipboardmanager.core.window_detector import WindowDetector
from clipboardmanager.core.clipboard_monitor import ClipboardMonitor
from clipboardmanager.core.hotkey_handler import HotkeyHandler
from clipboardmanager.storage.database import EncryptedDatabase
from clipboardmanager.storage.image_storage import ImageStorage
from clipboardmanager.utils.config import ConfigManager
from clipboardmanager.ui.main_window import MainWindow
from clipboardmanager.ui.settings_dialog import SettingsDialog
from clipboardmanager.ui.tray_icon import TrayIcon


def setup_logging():
    """Configure application logging."""
    log_dir = Path.home() / '.local' / 'share' / 'clipboardmanager'
    log_dir.mkdir(parents=True, exist_ok=True)
    
    log_file = log_dir / 'clipboardmanager.log'
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler()
        ]
    )
    
    logging.info("=" * 60)
    logging.info("Clipboard Manager starting...")
    logging.info("=" * 60)


def main():
    """Main application entry point."""
    # Setup logging
    setup_logging()
    
    # Create Qt application
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)  # Keep running in system tray
    app.setApplicationName("Clipboard Manager")
    app.setOrganizationName("ClipboardManager")
    
    # Verify QApplication is properly initialized
    logging.info(f"QApplication created: {app}")
    logging.info(f"Platform: {app.platformName()}")
    
    # Test clipboard access early
    test_clipboard = app.clipboard()
    logging.info(f"Clipboard test: {test_clipboard}")
    
    # Global references to prevent garbage collection
    global config, db, image_storage, window_detector, sensitive_detector
    global clipboard_monitor, hotkey_handler, main_window, settings_dialog, tray_icon
    
    try:
        # Load configuration
        config = ConfigManager()
        logging.info("Configuration loaded")
        
        # Get encryption key from keyring
        try:
            encryption_key = KeyringManager.get_encryption_key()
            logging.info("Encryption key retrieved")
        except Exception as e:
            logging.error(f"Failed to get encryption key: {e}")
            sys.exit(1)
        
        # Initialize database
        data_dir = Path.home() / '.local' / 'share' / 'clipboardmanager'
        data_dir.mkdir(parents=True, exist_ok=True)
        
        db_path = data_dir / 'clipboard.db'
        db = EncryptedDatabase(str(db_path), encryption_key)
        db.connect()
        db.create_tables()
        logging.info("Database initialized")
        
        # Initialize image storage
        image_dir = data_dir / 'images'
        image_storage = ImageStorage(db, str(image_dir))
        logging.info("Image storage initialized")
        
        # Initialize detectors
        window_detector = WindowDetector()
        
        # Update window detector blacklist from config
        blacklist = config.get_blacklist()
        for app_name in blacklist:
            window_detector.add_to_blacklist(app_name)
        
        sensitive_detector = SensitiveDataDetector()
        logging.info("Detectors initialized")
        
        # Initialize clipboard monitor
        clipboard_monitor = ClipboardMonitor(
            db=db,
            image_storage=image_storage,
            window_detector=window_detector,
            sensitive_detector=sensitive_detector,
            config=config
        )
        clipboard_monitor.set_clipboard(app.clipboard())
        clipboard_monitor.start()
        logging.info("Clipboard monitoring started")
        
        # Initialize hotkey handler
        hotkey = config.get('General', 'hotkey', 'ctrl+shift+v')
        hotkey_handler = HotkeyHandler(hotkey)
        
        # Initialize UI components
        main_window = MainWindow(db, image_storage)
        settings_dialog = SettingsDialog(config, db, main_window)
        tray_icon = TrayIcon(main_window, settings_dialog, clipboard_monitor)
        
        # Connect hotkey to show main window
        hotkey_handler.hotkey_pressed.connect(lambda: main_window.show())
        
        # Start hotkey handler
        hotkey_handler.start()
        logging.info(f"Hotkey handler started ({hotkey})")
        
        # Show tray icon
        tray_icon.show()
        logging.info("System tray icon shown")
        
        # Setup signal handlers for clean shutdown
        def cleanup_handler(signum, frame):
            """Handle shutdown signals."""
            logging.info(f"Received signal {signum}, shutting down...")
            cleanup()
            sys.exit(0)
        
        signal.signal(signal.SIGTERM, cleanup_handler)
        signal.signal(signal.SIGINT, cleanup_handler)
        
        # Run application
        logging.info("Application ready")
        exit_code = app.exec_()
        
        # Cleanup
        cleanup()
        
        sys.exit(exit_code)
        
    except Exception as e:
        logging.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)


def cleanup():
    """Clean up resources before exit."""
    logging.info("Cleaning up resources...")
    
    try:
        if 'clipboard_monitor' in globals():
            clipboard_monitor.stop()
            logging.info("Stopped clipboard monitor")
    except Exception as e:
        logging.error(f"Error stopping clipboard monitor: {e}")
    
    try:
        if 'hotkey_handler' in globals():
            hotkey_handler.stop()
            hotkey_handler.wait(1000)  # Wait up to 1 second
            logging.info("Stopped hotkey handler")
    except Exception as e:
        logging.error(f"Error stopping hotkey handler: {e}")
    
    try:
        if 'window_detector' in globals():
            window_detector.close()
            logging.info("Closed window detector")
    except Exception as e:
        logging.error(f"Error closing window detector: {e}")
    
    try:
        if 'db' in globals():
            db.close()
            logging.info("Closed database")
    except Exception as e:
        logging.error(f"Error closing database: {e}")
    
    logging.info("Cleanup complete")


if __name__ == '__main__':
    main()
