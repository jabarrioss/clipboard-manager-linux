"""
Clipboard Monitor for detecting and handling clipboard changes.

Monitors system clipboard for changes, detects sensitive data,
checks against window blacklist, and stores clipboard history.
"""

import logging
from typing import Optional

from PyQt5.QtCore import QObject, pyqtSignal
from PyQt5.QtWidgets import QApplication
from PyQt5.QtGui import QImage


class ClipboardMonitor(QObject):
    """
    Monitors clipboard changes and stores history.
    
    Connects to system clipboard, detects changes, applies security checks,
    and stores non-blacklisted content in encrypted database.
    
    Signals:
        item_added: Emitted when new item is added (int: item_id).
        monitoring_changed: Emitted when monitoring state changes (bool: is_active).
    """
    
    item_added = pyqtSignal(int)
    monitoring_changed = pyqtSignal(bool)
    
    def __init__(
        self,
        db,
        image_storage,
        window_detector,
        sensitive_detector,
        config
    ):
        """
        Initialize clipboard monitor.
        
        Args:
            db: EncryptedDatabase instance.
            image_storage: ImageStorage instance.
            window_detector: WindowDetector instance.
            sensitive_detector: SensitiveDataDetector instance.
            config: ConfigManager instance.
        """
        super().__init__()
        
        self.db = db
        self.image_storage = image_storage
        self.window_detector = window_detector
        self.sensitive_detector = sensitive_detector
        self.config = config
        
        self.clipboard = None
        self.is_monitoring = False
        self.last_content_hash = None
        
        logging.info("Clipboard monitor initialized")
    
    def set_clipboard(self, clipboard):
        """
        Set the clipboard instance to monitor.
        
        Args:
            clipboard: QClipboard instance from QApplication.
        """
        self.clipboard = clipboard
        logging.info("Clipboard instance set")
    
    def start(self):
        """Start monitoring clipboard changes."""
        if self.is_monitoring:
            logging.warning("Already monitoring clipboard")
            return
        
        if self.clipboard is None:
            logging.error("Clipboard not set. Call set_clipboard() first.")
            raise RuntimeError("Clipboard instance not set")
        
        self.clipboard.dataChanged.connect(self.on_clipboard_change)
        self.is_monitoring = True
        self.monitoring_changed.emit(True)
        logging.info("Started clipboard monitoring")
    
    def stop(self):
        """Stop monitoring clipboard changes."""
        if not self.is_monitoring:
            return
        
        self.clipboard.dataChanged.disconnect(self.on_clipboard_change)
        self.is_monitoring = False
        self.monitoring_changed.emit(False)
        logging.info("Stopped clipboard monitoring")
    
    def pause(self):
        """Pause monitoring (alias for stop)."""
        self.stop()
    
    def resume(self):
        """Resume monitoring (alias for start)."""
        self.start()
    
    def on_clipboard_change(self):
        """Handle clipboard change event."""
        if not self.is_monitoring:
            return
        
        try:
            # Check if current window is blacklisted
            window_info = self.window_detector.get_active_window_info()
            if self.window_detector.is_password_manager(window_info):
                logging.info(f"Ignoring clipboard from blacklisted app: {window_info.get('class')}")
                return
            
            mime_data = self.clipboard.mimeData()
            
            if mime_data.hasImage():
                self._handle_image()
            elif mime_data.hasText():
                self._handle_text()
            else:
                logging.debug("Clipboard contains unsupported data type")
                
        except Exception as e:
            logging.error(f"Error handling clipboard change: {e}", exc_info=True)
    
    def _handle_text(self):
        """Handle text clipboard content."""
        text = self.clipboard.text()
        
        if not text or len(text.strip()) == 0:
            logging.debug("Ignoring empty text")
            return
        
        # Check for sensitive data
        detection = self.sensitive_detector.detect_sensitive_data(text)
        
        if detection['is_sensitive']:
            logging.info(f"Sensitive data detected: {detection['reasons']}")
            
            skip_sensitive = self.config.get('Security', 'skip_sensitive', True)
            if skip_sensitive:
                logging.info("Skipping sensitive data (skip_sensitive=True)")
                return
        
        # Store in database
        try:
            item_id = self.db.store_text(text, is_sensitive=detection['is_sensitive'])
            if item_id:
                self.item_added.emit(item_id)
                logging.debug(f"Stored text item {item_id}")
        except Exception as e:
            logging.error(f"Failed to store text: {e}")
    
    def _handle_image(self):
        """Handle image clipboard content."""
        image = self.clipboard.image()
        
        if image.isNull():
            logging.debug("Ignoring null image")
            return
        
        # Validate image
        is_valid, error_msg = self.image_storage.validate_image(image)
        if not is_valid:
            logging.warning(f"Invalid image: {error_msg}")
            return
        
        # Convert to bytes
        try:
            image_bytes = self.image_storage.image_to_bytes(image, 'PNG')
            
            # Store with metadata
            metadata = {
                'width': image.width(),
                'height': image.height(),
                'format': 'PNG'
            }
            
            item_id = self.image_storage.store_image(image_bytes, metadata)
            if item_id:
                self.item_added.emit(item_id)
                logging.debug(f"Stored image item {item_id}")
                
        except Exception as e:
            logging.error(f"Failed to store image: {e}")
