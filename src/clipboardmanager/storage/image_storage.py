"""
Image Storage for clipboard images.

Handles image storage with hybrid approach: small images in database BLOB,
large images in filesystem with references.
"""

import hashlib
import logging
from pathlib import Path
from typing import Optional, Dict, Any, Tuple

from PyQt5.QtGui import QImage, QPixmap
from PyQt5.QtCore import Qt, QByteArray, QBuffer, QIODevice


class ImageStorage:
    """
    Manages storage and retrieval of clipboard images.
    
    Uses a hybrid approach: images smaller than SIZE_THRESHOLD are stored
    directly in the database as BLOBs, larger images are saved to the
    filesystem with database references.
    
    Attributes:
        SIZE_THRESHOLD: Size threshold for BLOB vs file storage (500KB).
        MAX_IMAGE_SIZE: Maximum allowed image size (10MB).
        MAX_IMAGE_DIMENSION: Maximum allowed image dimension (8192px).
    """
    
    SIZE_THRESHOLD = 500 * 1024  # 500 KB
    MAX_IMAGE_SIZE = 10 * 1024 * 1024  # 10 MB
    MAX_IMAGE_DIMENSION = 8192  # pixels
    
    def __init__(self, db, image_dir: str):
        """
        Initialize image storage.
        
        Args:
            db: EncryptedDatabase instance.
            image_dir: Directory path for storing large images.
        """
        self.db = db
        self.image_dir = Path(image_dir)
        self.image_dir.mkdir(parents=True, exist_ok=True)
        logging.info(f"Image storage initialized at {self.image_dir}")
    
    @staticmethod
    def image_to_bytes(image: QImage, format: str = 'PNG') -> bytes:
        """
        Convert QImage to bytes.
        
        Args:
            image: QImage to convert.
            format: Image format (PNG, JPEG, etc.).
            
        Returns:
            bytes: Image data.
        """
        byte_array = QByteArray()
        buffer = QBuffer(byte_array)
        buffer.open(QIODevice.WriteOnly)
        image.save(buffer, format)
        return byte_array.data()
    
    @staticmethod
    def bytes_to_image(image_bytes: bytes) -> QImage:
        """
        Convert bytes to QImage.
        
        Args:
            image_bytes: Image data as bytes.
            
        Returns:
            QImage: Loaded image.
        """
        image = QImage()
        image.loadFromData(image_bytes)
        return image
    
    @staticmethod
    def validate_image(image: QImage) -> Tuple[bool, str]:
        """
        Validate image size and dimensions.
        
        Args:
            image: QImage to validate.
            
        Returns:
            tuple: (is_valid, error_message)
        """
        # Check dimensions
        if image.width() > ImageStorage.MAX_IMAGE_DIMENSION or \
           image.height() > ImageStorage.MAX_IMAGE_DIMENSION:
            return False, f"Image dimensions exceed {ImageStorage.MAX_IMAGE_DIMENSION}px"
        
        # Estimate size (rough calculation)
        estimated_size = image.width() * image.height() * 4  # RGBA
        if estimated_size > ImageStorage.MAX_IMAGE_SIZE:
            max_mb = ImageStorage.MAX_IMAGE_SIZE // (1024 * 1024)
            return False, f"Image size exceeds {max_mb}MB"
        
        return True, "OK"
    
    @staticmethod
    def create_thumbnail(image: QImage, max_size: int = 150) -> QPixmap:
        """
        Create thumbnail maintaining aspect ratio.
        
        Args:
            image: Source QImage.
            max_size: Maximum dimension for thumbnail.
            
        Returns:
            QPixmap: Thumbnail image.
        """
        return QPixmap.fromImage(
            image.scaled(
                max_size, max_size,
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation
            )
        )
    
    def store_image(self, image_bytes: bytes, metadata: Optional[Dict] = None) -> Optional[int]:
        """
        Store image in database or filesystem.
        
        Args:
            image_bytes: Image data as bytes.
            metadata: Optional metadata dict (width, height, format).
            
        Returns:
            int: ID of stored item, or None if failed.
        """
        if metadata is None:
            metadata = {}
        
        size = len(image_bytes)
        content_hash = hashlib.sha256(image_bytes).hexdigest()
        
        width = metadata.get('width', 0)
        height = metadata.get('height', 0)
        
        # Determine storage location
        if size < self.SIZE_THRESHOLD:
            # Store in database BLOB
            item_id = self.db.store_image_reference(
                content_hash=content_hash,
                content_blob=image_bytes,
                size=size,
                width=width,
                height=height
            )
            logging.debug(f"Stored image in database BLOB ({size} bytes)")
        else:
            # Store in filesystem
            filename = f"{content_hash}.png"
            filepath = self.image_dir / filename
            
            try:
                filepath.write_bytes(image_bytes)
                item_id = self.db.store_image_reference(
                    content_hash=content_hash,
                    file_path=str(filepath),
                    size=size,
                    width=width,
                    height=height
                )
                logging.debug(f"Stored image in filesystem at {filepath}")
            except Exception as e:
                logging.error(f"Failed to store image file: {e}")
                return None
        
        return item_id
    
    def get_image(self, entry_id: int) -> Optional[bytes]:
        """
        Retrieve image bytes by entry ID.
        
        Args:
            entry_id: Database entry ID.
            
        Returns:
            bytes: Image data, or None if not found.
        """
        item = self.db.get_item(entry_id)
        if not item:
            logging.warning(f"Image entry {entry_id} not found")
            return None
        
        if item['type'] != 'image':
            logging.warning(f"Entry {entry_id} is not an image")
            return None
        
        # Try to get from BLOB first
        if item['content_blob']:
            logging.debug(f"Retrieved image from database BLOB")
            return item['content_blob']
        
        # Try to get from filesystem
        if item['file_path']:
            filepath = Path(item['file_path'])
            if filepath.exists():
                try:
                    image_bytes = filepath.read_bytes()
                    logging.debug(f"Retrieved image from {filepath}")
                    return image_bytes
                except Exception as e:
                    logging.error(f"Failed to read image file {filepath}: {e}")
                    return None
            else:
                logging.error(f"Image file not found: {filepath}")
                return None
        
        logging.error(f"No image data found for entry {entry_id}")
        return None
    
    def get_thumbnail(self, entry_id: int, max_size: int = 150) -> Optional[QPixmap]:
        """
        Get thumbnail for an image entry.
        
        Args:
            entry_id: Database entry ID.
            max_size: Maximum thumbnail dimension.
            
        Returns:
            QPixmap: Thumbnail, or None if failed.
        """
        image_bytes = self.get_image(entry_id)
        if not image_bytes:
            return None
        
        image = self.bytes_to_image(image_bytes)
        if image.isNull():
            logging.error(f"Failed to load image for entry {entry_id}")
            return None
        
        return self.create_thumbnail(image, max_size)
    
    def cleanup_orphaned_files(self):
        """
        Remove image files that don't have database entries.
        
        Returns:
            int: Number of orphaned files removed.
        """
        removed_count = 0
        
        # Get all content hashes from database
        results = self.db.search(type_filter='image', limit=10000)
        db_hashes = {item['content_hash'] for item in results}
        
        # Check filesystem files
        for filepath in self.image_dir.glob('*.png'):
            file_hash = filepath.stem  # Filename without extension
            if file_hash not in db_hashes:
                try:
                    filepath.unlink()
                    removed_count += 1
                    logging.info(f"Removed orphaned file: {filepath}")
                except Exception as e:
                    logging.error(f"Failed to remove {filepath}: {e}")
        
        return removed_count
