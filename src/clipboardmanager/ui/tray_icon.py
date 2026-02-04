"""
System Tray Icon for clipboard manager.

Provides system tray integration with context menu and notifications.
"""

import logging
from pathlib import Path
from PyQt5.QtWidgets import QSystemTrayIcon, QMenu, QAction, QApplication
from PyQt5.QtGui import QIcon
from PyQt5.QtCore import Qt


class TrayIcon(QSystemTrayIcon):
    """
    System tray icon with context menu.
    
    Provides quick access to clipboard manager features from the system tray.
    """
    
    def __init__(self, main_window, settings_dialog, clipboard_monitor, parent=None):
        """
        Initialize tray icon.
        
        Args:
            main_window: MainWindow instance.
            settings_dialog: SettingsDialog instance.
            clipboard_monitor: ClipboardMonitor instance.
            parent: Parent widget.
        """
        super().__init__(parent)
        
        self.main_window = main_window
        self.settings_dialog = settings_dialog
        self.clipboard_monitor = clipboard_monitor
        
        # Load icon
        icon = self.load_icon()
        self.setIcon(icon)
        
        # Setup menu
        self.setup_menu()
        
        # Connect signals
        self.activated.connect(self.on_activated)
        self.clipboard_monitor.monitoring_changed.connect(self.on_monitoring_changed)
        
        # Initial tooltip
        self.setToolTip("Clipboard Manager")
        
        logging.info("Tray icon initialized")
    
    def load_icon(self) -> QIcon:
        """
        Load application icon with fallback strategy.
        
        Returns:
            QIcon: Application icon.
        """
        # Try themed icon first
        icon = QIcon.fromTheme("clipboard-manager")
        
        if not icon.isNull():
            return icon
        
        # Try standard clipboard icon
        icon = QIcon.fromTheme("edit-paste")
        if not icon.isNull():
            return icon
        
        # Try local paths
        possible_paths = [
            Path.home() / ".local/share/icons/hicolor/scalable/apps/clipboard-manager.svg",
            Path("/usr/share/icons/hicolor/scalable/apps/clipboard-manager.svg"),
            Path(__file__).parent.parent.parent.parent / "resources/icons/source/clipboard-manager.svg",
        ]
        
        for path in possible_paths:
            if path.exists():
                icon = QIcon(str(path))
                if not icon.isNull():
                    logging.info(f"Loaded icon from {path}")
                    return icon
        
        # Ultimate fallback - create a simple icon
        logging.warning("No icon found, using default")
        return QIcon()
    
    def setup_menu(self):
        """Setup context menu."""
        menu = QMenu()
        
        # Open history
        action_open = QAction("Open History", self)
        action_open.triggered.connect(self.show_main_window)
        menu.addAction(action_open)
        
        # Settings
        action_settings = QAction("Settings", self)
        action_settings.triggered.connect(self.show_settings)
        menu.addAction(action_settings)
        
        menu.addSeparator()
        
        # Pause/Resume monitoring
        self.action_pause = QAction("Pause Monitoring", self)
        self.action_pause.setCheckable(True)
        self.action_pause.triggered.connect(self.toggle_monitoring)
        menu.addAction(self.action_pause)
        
        menu.addSeparator()
        
        # About
        action_about = QAction("About", self)
        action_about.triggered.connect(self.show_about)
        menu.addAction(action_about)
        
        # Quit
        action_quit = QAction("Quit", self)
        action_quit.triggered.connect(self.quit_application)
        menu.addAction(action_quit)
        
        self.setContextMenu(menu)
    
    def show_main_window(self):
        """Show main clipboard history window."""
        self.main_window.show()
        self.main_window.raise_()
        self.main_window.activateWindow()
    
    def show_settings(self):
        """Show settings dialog."""
        self.settings_dialog.exec_()
    
    def toggle_monitoring(self):
        """Toggle clipboard monitoring on/off."""
        if self.clipboard_monitor.is_monitoring:
            self.clipboard_monitor.pause()
        else:
            self.clipboard_monitor.resume()
    
    def on_monitoring_changed(self, is_active: bool):
        """
        Handle monitoring state change.
        
        Args:
            is_active: Whether monitoring is active.
        """
        if is_active:
            self.action_pause.setText("Pause Monitoring")
            self.action_pause.setChecked(False)
            self.setToolTip("Clipboard Manager (Active)")
        else:
            self.action_pause.setText("Resume Monitoring")
            self.action_pause.setChecked(True)
            self.setToolTip("Clipboard Manager (Paused)")
    
    def update_tooltip(self, text: str):
        """
        Update tooltip with preview text.
        
        Args:
            text: Preview text (will be truncated).
        """
        if len(text) > 50:
            preview = text[:50] + "..."
        else:
            preview = text
        
        status = "Active" if self.clipboard_monitor.is_monitoring else "Paused"
        self.setToolTip(f"Clipboard Manager ({status})\nLast: {preview}")
    
    def show_about(self):
        """Show about dialog."""
        from PyQt5.QtWidgets import QMessageBox
        
        QMessageBox.about(
            None,
            "About Clipboard Manager",
            """<h3>Clipboard Manager</h3>
            <p>Version 1.0.0</p>
            <p>Encrypted clipboard history with sensitive data detection.</p>
            <p>Features:</p>
            <ul>
            <li>Encrypted storage using SQLCipher</li>
            <li>Automatic sensitive data detection</li>
            <li>Image support with thumbnails</li>
            <li>Global hotkey (Ctrl+Shift+V)</li>
            <li>Password manager blacklisting</li>
            </ul>
            <p>License: MIT</p>
            """
        )
    
    def quit_application(self):
        """Quit the application."""
        from PyQt5.QtWidgets import QMessageBox
        
        reply = QMessageBox.question(
            None,
            "Quit",
            "Are you sure you want to quit Clipboard Manager?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            logging.info("Quitting application")
            QApplication.quit()
    
    def on_activated(self, reason):
        """
        Handle tray icon activation.
        
        Args:
            reason: Activation reason.
        """
        if reason == QSystemTrayIcon.Trigger:  # Left click
            self.show_main_window()
        elif reason == QSystemTrayIcon.MiddleClick:  # Middle click
            self.toggle_monitoring()
