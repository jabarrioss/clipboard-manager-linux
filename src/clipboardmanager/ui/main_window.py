"""
Main Window for clipboard history browser.

Displays clipboard history with search, filtering, and thumbnails.
"""

import logging
from typing import Optional

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QPushButton,
    QListWidget, QListWidgetItem, QStyledItemDelegate, QStyleOptionViewItem,
    QApplication, QLabel, QMessageBox, QStyle
)
from PyQt5.QtCore import Qt, QSize, pyqtSignal
from PyQt5.QtGui import QIcon, QPixmap, QPainter


class ClipboardItemDelegate(QStyledItemDelegate):
    """Custom delegate for rendering clipboard items with thumbnails."""
    
    def __init__(self, image_storage):
        super().__init__()
        self.image_storage = image_storage
    
    def sizeHint(self, option: QStyleOptionViewItem, index) -> QSize:
        """Return size hint for list items."""
        item_data = index.data(Qt.UserRole)
        if item_data and item_data.get('type') == 'image':
            return QSize(400, 160)  # Larger for images with thumbnails
        return QSize(400, 50)  # Smaller for text
    
    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index):
        """Custom paint for items."""
        painter.save()
        
        # Draw selection background
        if option.state & QStyle.State_Selected:
            painter.fillRect(option.rect, option.palette.highlight())
        
        item_data = index.data(Qt.UserRole)
        if not item_data:
            painter.restore()
            return
        
        x = option.rect.x() + 10
        y = option.rect.y() + 10
        
        if item_data['type'] == 'image':
            # Draw thumbnail
            thumbnail = index.data(Qt.DecorationRole)
            if thumbnail and isinstance(thumbnail, QPixmap):
                painter.drawPixmap(x, y, thumbnail)
                x += thumbnail.width() + 10
            
            # Draw image info
            text = f"Image ({item_data.get('width', 0)}x{item_data.get('height', 0)})"
            painter.drawText(x, y + 20, text)
            
        else:
            # Draw text preview
            content = item_data.get('content', '')
            preview = content[:100] + ('...' if len(content) > 100 else '')
            painter.drawText(x, y + 20, preview)
        
        # Draw timestamp
        timestamp = item_data.get('timestamp', '')
        if timestamp:
            painter.drawText(x, y + 40, f"Time: {timestamp[:19]}")
        
        # Draw sensitive indicator
        if item_data.get('is_sensitive'):
            painter.setPen(Qt.red)
            painter.drawText(x, y + 60, "⚠ Sensitive")
        
        painter.restore()


class MainWindow(QWidget):
    """
    Main clipboard history browser window.
    
    Displays clipboard history with search, filtering, and pagination.
    Allows selecting items to copy back to clipboard.
    """
    
    def __init__(self, db, image_storage):
        """
        Initialize main window.
        
        Args:
            db: EncryptedDatabase instance.
            image_storage: ImageStorage instance.
        """
        super().__init__()
        
        self.db = db
        self.image_storage = image_storage
        self.current_offset = 0
        self.items_per_page = 50
        self.current_filter = None
        self.current_query = ''
        
        self.init_ui()
        logging.info("Main window initialized")
    
    def init_ui(self):
        """Initialize user interface."""
        self.setWindowTitle("Clipboard Manager")
        self.setGeometry(100, 100, 600, 700)
        
        layout = QVBoxLayout()
        
        # Search bar
        search_layout = QHBoxLayout()
        self.search_bar = QLineEdit()
        self.search_bar.setPlaceholderText("Search clipboard history...")
        self.search_bar.textChanged.connect(self.on_search_changed)
        search_layout.addWidget(self.search_bar)
        
        layout.addLayout(search_layout)
        
        # Filter buttons
        filter_layout = QHBoxLayout()
        
        self.btn_all = QPushButton("All")
        self.btn_all.setCheckable(True)
        self.btn_all.setChecked(True)
        self.btn_all.clicked.connect(lambda: self.set_filter(None))
        
        self.btn_text = QPushButton("Text")
        self.btn_text.setCheckable(True)
        self.btn_text.clicked.connect(lambda: self.set_filter('text'))
        
        self.btn_images = QPushButton("Images")
        self.btn_images.setCheckable(True)
        self.btn_images.clicked.connect(lambda: self.set_filter('image'))
        
        filter_layout.addWidget(self.btn_all)
        filter_layout.addWidget(self.btn_text)
        filter_layout.addWidget(self.btn_images)
        filter_layout.addStretch()
        
        layout.addLayout(filter_layout)
        
        # History list
        self.history_list = QListWidget()
        self.history_list.setItemDelegate(ClipboardItemDelegate(self.image_storage))
        self.history_list.itemClicked.connect(self.on_item_clicked)
        layout.addWidget(self.history_list)
        
        # Pagination controls
        pagination_layout = QHBoxLayout()
        
        self.btn_prev = QPushButton("Previous")
        self.btn_prev.clicked.connect(self.load_previous_page)
        
        self.page_label = QLabel("Page 1")
        
        self.btn_next = QPushButton("Next")
        self.btn_next.clicked.connect(self.load_next_page)
        
        pagination_layout.addWidget(self.btn_prev)
        pagination_layout.addWidget(self.page_label)
        pagination_layout.addWidget(self.btn_next)
        
        layout.addLayout(pagination_layout)
        
        # Status bar
        self.status_label = QLabel("Ready")
        layout.addWidget(self.status_label)
        
        self.setLayout(layout)
    
    def showEvent(self, event):
        """Handle window show event."""
        super().showEvent(event)
        self.refresh_list()
    
    def set_filter(self, filter_type: Optional[str]):
        """
        Set content type filter.
        
        Args:
            filter_type: 'text', 'image', or None for all.
        """
        self.current_filter = filter_type
        self.current_offset = 0
        
        # Update button states
        self.btn_all.setChecked(filter_type is None)
        self.btn_text.setChecked(filter_type == 'text')
        self.btn_images.setChecked(filter_type == 'image')
        
        self.refresh_list()
    
    def on_search_changed(self, text: str):
        """Handle search text change."""
        self.current_query = text
        self.current_offset = 0
        self.refresh_list()
    
    def refresh_list(self):
        """Reload clipboard history from database."""
        self.history_list.clear()
        
        try:
            results = self.db.search(
                query=self.current_query,
                type_filter=self.current_filter,
                limit=self.items_per_page,
                offset=self.current_offset
            )
            
            for item in results:
                list_item = QListWidgetItem()
                
                # Set item data
                list_item.setData(Qt.UserRole, item)
                
                # Load thumbnail for images
                if item['type'] == 'image':
                    thumbnail = self.image_storage.get_thumbnail(item['id'], 150)
                    if thumbnail:
                        list_item.setData(Qt.DecorationRole, thumbnail)
                
                self.history_list.addItem(list_item)
            
            # Update pagination info
            page_num = (self.current_offset // self.items_per_page) + 1
            self.page_label.setText(f"Page {page_num} ({len(results)} items)")
            
            # Enable/disable pagination buttons
            self.btn_prev.setEnabled(self.current_offset > 0)
            self.btn_next.setEnabled(len(results) == self.items_per_page)
            
            self.status_label.setText(f"Loaded {len(results)} items")
            
        except Exception as e:
            logging.error(f"Error loading history: {e}")
            self.status_label.setText(f"Error: {e}")
    
    def load_next_page(self):
        """Load next page of results."""
        self.current_offset += self.items_per_page
        self.refresh_list()
    
    def load_previous_page(self):
        """Load previous page of results."""
        self.current_offset = max(0, self.current_offset - self.items_per_page)
        self.refresh_list()
    
    def on_item_clicked(self, item: QListWidgetItem):
        """
        Handle item click - copy to clipboard.
        
        Args:
            item: Clicked list item.
        """
        item_data = item.data(Qt.UserRole)
        if not item_data:
            return
        
        clipboard = QApplication.clipboard()
        
        try:
            if item_data['type'] == 'text':
                # Copy text to clipboard
                clipboard.setText(item_data['content'])
                self.status_label.setText("Copied text to clipboard")
                
            elif item_data['type'] == 'image':
                # Copy image to clipboard
                image_bytes = self.image_storage.get_image(item_data['id'])
                if image_bytes:
                    from PyQt5.QtGui import QImage
                    image = QImage()
                    image.loadFromData(image_bytes)
                    clipboard.setImage(image)
                    self.status_label.setText("Copied image to clipboard")
                else:
                    self.status_label.setText("Error: Image not found")
            
            # Optionally hide window after copying
            self.hide()
            
        except Exception as e:
            logging.error(f"Error copying item: {e}")
            self.status_label.setText(f"Error: {e}")
    
    def keyPressEvent(self, event):
        """Handle keyboard events."""
        if event.key() == Qt.Key_Escape:
            self.hide()
        else:
            super().keyPressEvent(event)
