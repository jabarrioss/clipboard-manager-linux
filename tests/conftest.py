"""
Pytest configuration and shared fixtures.
"""

import pytest
import tempfile
import os
from pathlib import Path

try:
    from pysqlcipher3 import dbapi2 as sqlite
    SQLCIPHER_AVAILABLE = True
except ImportError:
    import sqlite3 as sqlite
    SQLCIPHER_AVAILABLE = False


@pytest.fixture
def test_db():
    """Create temporary encrypted database for testing."""
    fd, path = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    
    conn = sqlite.connect(path)
    
    if SQLCIPHER_AVAILABLE:
        conn.execute("PRAGMA key='test_password_123'")
        conn.execute("PRAGMA cipher_page_size=4096")
    
    # Create test tables
    conn.execute("""
        CREATE TABLE clipboard_history (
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
            is_favorite BOOLEAN DEFAULT 0
        )
    """)
    conn.commit()
    
    yield conn, path
    
    conn.close()
    try:
        os.unlink(path)
    except Exception:
        pass


@pytest.fixture
def temp_image_dir():
    """Create temporary directory for image storage."""
    import tempfile
    import shutil
    
    temp_dir = tempfile.mkdtemp()
    yield Path(temp_dir)
    
    try:
        shutil.rmtree(temp_dir)
    except Exception:
        pass


@pytest.fixture
def temp_config_file():
    """Create temporary configuration file."""
    fd, path = tempfile.mkstemp(suffix='.ini')
    os.close(fd)
    
    yield path
    
    try:
        os.unlink(path)
    except Exception:
        pass
