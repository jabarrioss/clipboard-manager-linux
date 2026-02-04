"""
Encrypted Database for clipboard history storage.

Provides encrypted SQLite database using SQLCipher with optimized performance
settings for clipboard history management.
"""

import logging
import hashlib
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, List, Dict, Any

try:
    from pysqlcipher3 import dbapi2 as sqlite
    SQLCIPHER_AVAILABLE = True
except ImportError:
    import sqlite3 as sqlite
    SQLCIPHER_AVAILABLE = False
    logging.warning("pysqlcipher3 not available, using standard sqlite (no encryption)")


class EncryptedDatabase:
    """
    Encrypted SQLite database for clipboard history.
    
    Uses SQLCipher for encryption with performance optimizations.
    Falls back to standard SQLite if SQLCipher is unavailable.
    
    Attributes:
        db_path: Path to database file.
        passphrase: Encryption passphrase.
        conn: Database connection.
    """
    
    def __init__(self, db_path: str, passphrase: str):
        """
        Initialize encrypted database.
        
        Args:
            db_path: Path to database file.
            passphrase: Encryption key/passphrase.
        """
        self.db_path = Path(db_path)
        self.passphrase = passphrase
        self.conn: Optional[sqlite.Connection] = None
        
        # Ensure parent directory exists
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
    
    def connect(self):
        """
        Connect to encrypted database with optimized settings.
        
        Raises:
            ValueError: If passphrase is incorrect or database is corrupted.
            RuntimeError: If connection fails.
        """
        try:
            self.conn = sqlite.connect(str(self.db_path))
            
            if SQLCIPHER_AVAILABLE:
                # Set encryption key
                self.conn.execute(f"PRAGMA key = '{self.passphrase}'")
                
                # Performance optimizations for SQLCipher
                self.conn.execute("PRAGMA cipher_page_size = 4096")
                self.conn.execute("PRAGMA kdf_iter = 64000")
                self.conn.execute("PRAGMA cipher_hmac_algorithm = HMAC_SHA512")
                self.conn.execute("PRAGMA cipher_kdf_algorithm = PBKDF2_HMAC_SHA512")
            
            # General SQLite performance optimizations
            self.conn.execute("PRAGMA synchronous = NORMAL")
            self.conn.execute("PRAGMA journal_mode = WAL")
            self.conn.execute("PRAGMA cache_size = -64000")  # 64MB cache
            self.conn.execute("PRAGMA temp_store = MEMORY")
            
            # Test if database is accessible (validates passphrase for encrypted db)
            try:
                self.conn.execute("SELECT count(*) FROM sqlite_master")
                logging.info(f"Connected to database at {self.db_path}")
            except sqlite.DatabaseError as e:
                raise ValueError(f"Invalid passphrase or corrupted database: {e}")
                
        except Exception as e:
            logging.error(f"Failed to connect to database: {e}")
            raise RuntimeError(f"Database connection failed: {e}")
    
    def create_tables(self):
        """Create database schema if it doesn't exist."""
        if not self.conn:
            raise RuntimeError("Not connected to database")
        
        cursor = self.conn.cursor()
        
        # Main clipboard history table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS clipboard_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                type TEXT NOT NULL,
                content TEXT,
                content_blob BLOB,
                file_path TEXT,
                content_hash TEXT UNIQUE,
                size INTEGER,
                width INTEGER,
                height INTEGER,
                timestamp TEXT NOT NULL,
                is_sensitive BOOLEAN DEFAULT 0,
                is_favorite BOOLEAN DEFAULT 0,
                access_count INTEGER DEFAULT 0,
                last_accessed TEXT
            )
        """)
        
        # Indices for performance
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_timestamp 
            ON clipboard_history(timestamp DESC)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_hash 
            ON clipboard_history(content_hash)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_type 
            ON clipboard_history(type)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_favorite 
            ON clipboard_history(is_favorite DESC, timestamp DESC)
        """)
        
        self.conn.commit()
        logging.info("Database schema created/verified")
    
    def store_text(self, content: str, is_sensitive: bool = False) -> Optional[int]:
        """
        Store text clipboard item.
        
        Args:
            content: Text content to store.
            is_sensitive: Whether content is marked as sensitive.
            
        Returns:
            int: ID of stored item, or None if duplicate.
        """
        if not self.conn:
            raise RuntimeError("Not connected to database")
        
        # Calculate hash for deduplication
        content_hash = hashlib.sha256(content.encode('utf-8')).hexdigest()
        
        # Check for duplicate
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT id FROM clipboard_history WHERE content_hash = ?",
            (content_hash,)
        )
        existing = cursor.fetchone()
        
        if existing:
            # Update timestamp and access count for existing item
            cursor.execute("""
                UPDATE clipboard_history 
                SET timestamp = ?, access_count = access_count + 1, last_accessed = ?
                WHERE id = ?
            """, (datetime.now().isoformat(), datetime.now().isoformat(), existing[0]))
            self.conn.commit()
            logging.debug(f"Updated existing text item {existing[0]}")
            return existing[0]
        
        # Insert new item
        cursor.execute("""
            INSERT INTO clipboard_history 
            (type, content, content_hash, size, timestamp, is_sensitive)
            VALUES (?, ?, ?, ?, ?, ?)
        """, ('text', content, content_hash, len(content), 
              datetime.now().isoformat(), is_sensitive))
        
        self.conn.commit()
        item_id = cursor.lastrowid
        logging.info(f"Stored text item {item_id} (sensitive: {is_sensitive})")
        return item_id
    
    def store_image_reference(
        self, 
        content_hash: str, 
        file_path: Optional[str] = None,
        content_blob: Optional[bytes] = None,
        size: int = 0,
        width: int = 0,
        height: int = 0
    ) -> Optional[int]:
        """
        Store image reference in database.
        
        Args:
            content_hash: SHA256 hash of image.
            file_path: Path to image file (for large images).
            content_blob: Image data (for small images).
            size: Image size in bytes.
            width: Image width in pixels.
            height: Image height in pixels.
            
        Returns:
            int: ID of stored item, or None if duplicate.
        """
        if not self.conn:
            raise RuntimeError("Not connected to database")
        
        # Check for duplicate
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT id FROM clipboard_history WHERE content_hash = ?",
            (content_hash,)
        )
        existing = cursor.fetchone()
        
        if existing:
            logging.debug(f"Image already exists with ID {existing[0]}")
            return existing[0]
        
        # Insert new image
        cursor.execute("""
            INSERT INTO clipboard_history 
            (type, content_blob, file_path, content_hash, size, width, height, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, ('image', content_blob, file_path, content_hash, size, width, height,
              datetime.now().isoformat()))
        
        self.conn.commit()
        item_id = cursor.lastrowid
        logging.info(f"Stored image item {item_id} ({width}x{height}, {size} bytes)")
        return item_id
    
    def get_item(self, item_id: int) -> Optional[Dict[str, Any]]:
        """
        Retrieve clipboard item by ID.
        
        Args:
            item_id: Item ID to retrieve.
            
        Returns:
            dict: Item data or None if not found.
        """
        if not self.conn:
            raise RuntimeError("Not connected to database")
        
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT id, type, content, content_blob, file_path, content_hash,
                   size, width, height, timestamp, is_sensitive, is_favorite
            FROM clipboard_history
            WHERE id = ?
        """, (item_id,))
        
        row = cursor.fetchone()
        if not row:
            return None
        
        return {
            'id': row[0],
            'type': row[1],
            'content': row[2],
            'content_blob': row[3],
            'file_path': row[4],
            'content_hash': row[5],
            'size': row[6],
            'width': row[7],
            'height': row[8],
            'timestamp': row[9],
            'is_sensitive': bool(row[10]),
            'is_favorite': bool(row[11])
        }
    
    def search(
        self, 
        query: str = '', 
        type_filter: Optional[str] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """
        Search clipboard history.
        
        Args:
            query: Text to search for (searches in content).
            type_filter: Filter by type ('text' or 'image').
            limit: Maximum number of results.
            offset: Offset for pagination.
            
        Returns:
            list: List of matching items.
        """
        if not self.conn:
            raise RuntimeError("Not connected to database")
        
        cursor = self.conn.cursor()
        
        sql = """
            SELECT id, type, content, content_hash, size, width, height, 
                   timestamp, is_sensitive, is_favorite
            FROM clipboard_history
            WHERE 1=1
        """
        params = []
        
        if query:
            sql += " AND content LIKE ?"
            params.append(f'%{query}%')
        
        if type_filter:
            sql += " AND type = ?"
            params.append(type_filter)
        
        sql += " ORDER BY timestamp DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        
        cursor.execute(sql, params)
        
        results = []
        for row in cursor.fetchall():
            results.append({
                'id': row[0],
                'type': row[1],
                'content': row[2],
                'content_hash': row[3],
                'size': row[4],
                'width': row[5],
                'height': row[6],
                'timestamp': row[7],
                'is_sensitive': bool(row[8]),
                'is_favorite': bool(row[9])
            })
        
        return results
    
    def delete_old_items(self, days: int):
        """
        Delete items older than specified days.
        
        Args:
            days: Delete items older than this many days.
            
        Returns:
            int: Number of items deleted.
        """
        if not self.conn:
            raise RuntimeError("Not connected to database")
        
        cutoff_date = (datetime.now() - timedelta(days=days)).isoformat()
        
        cursor = self.conn.cursor()
        cursor.execute("""
            DELETE FROM clipboard_history
            WHERE timestamp < ? AND is_favorite = 0
        """, (cutoff_date,))
        
        deleted_count = cursor.rowcount
        self.conn.commit()
        
        logging.info(f"Deleted {deleted_count} items older than {days} days")
        return deleted_count
    
    def clear_all(self):
        """Delete all clipboard history."""
        if not self.conn:
            raise RuntimeError("Not connected to database")
        
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM clipboard_history")
        deleted_count = cursor.rowcount
        self.conn.commit()
        
        # Vacuum to reclaim space
        cursor.execute("VACUUM")
        
        logging.info(f"Cleared all {deleted_count} items from history")
        return deleted_count
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        Get database statistics.
        
        Returns:
            dict: Statistics including total items, size, etc.
        """
        if not self.conn:
            raise RuntimeError("Not connected to database")
        
        cursor = self.conn.cursor()
        
        # Total items
        cursor.execute("SELECT COUNT(*) FROM clipboard_history")
        total_items = cursor.fetchone()[0]
        
        # Items by type
        cursor.execute("SELECT type, COUNT(*) FROM clipboard_history GROUP BY type")
        by_type = dict(cursor.fetchall())
        
        # Total size
        cursor.execute("SELECT SUM(size) FROM clipboard_history")
        total_size = cursor.fetchone()[0] or 0
        
        # Database file size
        db_size = self.db_path.stat().st_size if self.db_path.exists() else 0
        
        return {
            'total_items': total_items,
            'by_type': by_type,
            'total_content_size': total_size,
            'database_file_size': db_size
        }
    
    def close(self):
        """Close database connection."""
        if self.conn:
            try:
                self.conn.close()
                logging.info("Closed database connection")
            except Exception as e:
                logging.error(f"Error closing database: {e}")
