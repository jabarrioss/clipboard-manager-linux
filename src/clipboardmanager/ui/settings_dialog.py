"""
Settings Dialog for application configuration.

Allows users to configure application behavior, blacklist, and storage.
"""

import logging
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTabWidget, QWidget,
    QLabel, QCheckBox, QSpinBox, QListWidget, QPushButton,
    QDialogButtonBox, QMessageBox, QLineEdit, QInputDialog
)
from PyQt5.QtCore import Qt


class SettingsDialog(QDialog):
    """
    Settings dialog for configuring the application.
    
    Provides tabs for general, security, and storage settings.
    """
    
    def __init__(self, config, db, parent=None):
        """
        Initialize settings dialog.
        
        Args:
            config: ConfigManager instance.
            db: EncryptedDatabase instance.
            parent: Parent widget.
        """
        super().__init__(parent)
        
        self.config = config
        self.db = db
        
        self.init_ui()
        self.load_settings()
        
        logging.info("Settings dialog initialized")
    
    def init_ui(self):
        """Initialize user interface."""
        self.setWindowTitle("Settings")
        self.setGeometry(200, 200, 500, 400)
        
        layout = QVBoxLayout()
        
        # Tab widget
        tabs = QTabWidget()
        
        # General tab
        general_tab = self.create_general_tab()
        tabs.addTab(general_tab, "General")
        
        # Security tab
        security_tab = self.create_security_tab()
        tabs.addTab(security_tab, "Security")
        
        # Storage tab
        storage_tab = self.create_storage_tab()
        tabs.addTab(storage_tab, "Storage")
        
        layout.addWidget(tabs)
        
        # Dialog buttons
        button_box = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel | QDialogButtonBox.RestoreDefaults
        )
        button_box.accepted.connect(self.save_settings)
        button_box.rejected.connect(self.reject)
        button_box.button(QDialogButtonBox.RestoreDefaults).clicked.connect(self.restore_defaults)
        
        layout.addWidget(button_box)
        
        self.setLayout(layout)
    
    def create_general_tab(self) -> QWidget:
        """Create general settings tab."""
        tab = QWidget()
        layout = QVBoxLayout()
        
        # Max history items
        max_history_layout = QHBoxLayout()
        max_history_layout.addWidget(QLabel("Maximum history items:"))
        
        self.spin_max_history = QSpinBox()
        self.spin_max_history.setRange(10, 10000)
        self.spin_max_history.setValue(100)
        max_history_layout.addWidget(self.spin_max_history)
        max_history_layout.addStretch()
        
        layout.addLayout(max_history_layout)
        
        # Hotkey display (read-only for now)
        hotkey_layout = QHBoxLayout()
        hotkey_layout.addWidget(QLabel("Global hotkey:"))
        self.label_hotkey = QLabel("Ctrl+Shift+V")
        hotkey_layout.addWidget(self.label_hotkey)
        hotkey_layout.addStretch()
        
        layout.addLayout(hotkey_layout)
        
        layout.addStretch()
        tab.setLayout(layout)
        return tab
    
    def create_security_tab(self) -> QWidget:
        """Create security settings tab."""
        tab = QWidget()
        layout = QVBoxLayout()
        
        # Skip sensitive data checkbox
        self.check_skip_sensitive = QCheckBox("Skip sensitive data (passwords, API keys, etc.)")
        self.check_skip_sensitive.setChecked(True)
        layout.addWidget(self.check_skip_sensitive)
        
        # Blacklist section
        layout.addWidget(QLabel("Blacklisted Applications:"))
        
        self.list_blacklist = QListWidget()
        layout.addWidget(self.list_blacklist)
        
        # Blacklist buttons
        blacklist_btn_layout = QHBoxLayout()
        
        btn_add_blacklist = QPushButton("Add")
        btn_add_blacklist.clicked.connect(self.add_to_blacklist)
        blacklist_btn_layout.addWidget(btn_add_blacklist)
        
        btn_remove_blacklist = QPushButton("Remove")
        btn_remove_blacklist.clicked.connect(self.remove_from_blacklist)
        blacklist_btn_layout.addWidget(btn_remove_blacklist)
        
        blacklist_btn_layout.addStretch()
        
        layout.addLayout(blacklist_btn_layout)
        
        tab.setLayout(layout)
        return tab
    
    def create_storage_tab(self) -> QWidget:
        """Create storage settings tab."""
        tab = QWidget()
        layout = QVBoxLayout()
        
        # Auto-delete old items
        auto_delete_layout = QHBoxLayout()
        auto_delete_layout.addWidget(QLabel("Auto-delete items older than (days):"))
        
        self.spin_auto_delete = QSpinBox()
        self.spin_auto_delete.setRange(0, 365)
        self.spin_auto_delete.setValue(30)
        self.spin_auto_delete.setSpecialValueText("Never")
        auto_delete_layout.addWidget(self.spin_auto_delete)
        auto_delete_layout.addStretch()
        
        layout.addLayout(auto_delete_layout)
        
        # Database statistics
        layout.addWidget(QLabel("Database Statistics:"))
        
        self.label_stats = QLabel("Loading...")
        layout.addWidget(self.label_stats)
        
        # Database management buttons
        db_btn_layout = QHBoxLayout()
        
        btn_clear_history = QPushButton("Clear All History")
        btn_clear_history.clicked.connect(self.clear_history)
        db_btn_layout.addWidget(btn_clear_history)
        
        btn_compact = QPushButton("Compact Database")
        btn_compact.clicked.connect(self.compact_database)
        db_btn_layout.addWidget(btn_compact)
        
        db_btn_layout.addStretch()
        
        layout.addLayout(db_btn_layout)
        
        layout.addStretch()
        tab.setLayout(layout)
        
        # Load stats
        self.update_stats()
        
        return tab
    
    def load_settings(self):
        """Load current settings from config."""
        # General
        max_history = self.config.get('General', 'max_history', 100)
        self.spin_max_history.setValue(max_history)
        
        hotkey = self.config.get('General', 'hotkey', 'ctrl+shift+v')
        self.label_hotkey.setText(hotkey)
        
        # Security
        skip_sensitive = self.config.get('Security', 'skip_sensitive', True)
        self.check_skip_sensitive.setChecked(skip_sensitive)
        
        blacklist = self.config.get_blacklist()
        self.list_blacklist.clear()
        self.list_blacklist.addItems(blacklist)
        
        # Storage
        auto_delete = self.config.get('Storage', 'auto_delete_days', 30)
        self.spin_auto_delete.setValue(auto_delete)
    
    def save_settings(self):
        """Save settings to config."""
        # General
        self.config.set('General', 'max_history', self.spin_max_history.value())
        
        # Security
        self.config.set('Security', 'skip_sensitive', self.check_skip_sensitive.isChecked())
        
        blacklist = [self.list_blacklist.item(i).text() 
                     for i in range(self.list_blacklist.count())]
        self.config.set_blacklist(blacklist)
        
        # Storage
        self.config.set('Storage', 'auto_delete_days', self.spin_auto_delete.value())
        
        # Save to file
        self.config.save()
        
        logging.info("Settings saved")
        self.accept()
    
    def restore_defaults(self):
        """Restore default settings."""
        reply = QMessageBox.question(
            self,
            "Restore Defaults",
            "Are you sure you want to restore default settings?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.config.reset_to_defaults()
            self.load_settings()
            logging.info("Settings restored to defaults")
    
    def add_to_blacklist(self):
        """Add application to blacklist."""
        text, ok = QInputDialog.getText(
            self,
            "Add to Blacklist",
            "Enter application name or window class:"
        )
        
        if ok and text:
            self.list_blacklist.addItem(text.strip())
    
    def remove_from_blacklist(self):
        """Remove selected application from blacklist."""
        current_item = self.list_blacklist.currentItem()
        if current_item:
            self.list_blacklist.takeItem(self.list_blacklist.row(current_item))
    
    def update_stats(self):
        """Update database statistics display."""
        try:
            stats = self.db.get_statistics()
            
            total_items = stats['total_items']
            by_type = stats.get('by_type', {})
            total_size = stats['total_content_size']
            db_size = stats['database_file_size']
            
            stats_text = f"""
Total Items: {total_items}
Text Items: {by_type.get('text', 0)}
Image Items: {by_type.get('image', 0)}
Content Size: {total_size / 1024 / 1024:.2f} MB
Database Size: {db_size / 1024 / 1024:.2f} MB
            """.strip()
            
            self.label_stats.setText(stats_text)
            
        except Exception as e:
            logging.error(f"Error loading stats: {e}")
            self.label_stats.setText(f"Error: {e}")
    
    def clear_history(self):
        """Clear all clipboard history."""
        reply = QMessageBox.question(
            self,
            "Clear History",
            "Are you sure you want to delete ALL clipboard history?\nThis cannot be undone!",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            try:
                count = self.db.clear_all()
                self.update_stats()
                QMessageBox.information(
                    self,
                    "History Cleared",
                    f"Deleted {count} items from history."
                )
                logging.info(f"Cleared {count} items from history")
            except Exception as e:
                logging.error(f"Error clearing history: {e}")
                QMessageBox.critical(self, "Error", f"Failed to clear history: {e}")
    
    def compact_database(self):
        """Compact database to reclaim space."""
        try:
            self.db.conn.execute("VACUUM")
            self.update_stats()
            QMessageBox.information(self, "Success", "Database compacted successfully.")
            logging.info("Database compacted")
        except Exception as e:
            logging.error(f"Error compacting database: {e}")
            QMessageBox.critical(self, "Error", f"Failed to compact database: {e}")
