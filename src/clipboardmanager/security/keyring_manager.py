"""
Keyring Manager for secure encryption key storage.

This module handles automatic generation and secure storage of encryption keys
using the system keyring (GNOME Keyring, KWallet, etc.).
"""

import base64
import secrets
import logging
from pathlib import Path
from typing import Optional

try:
    import keyring
    KEYRING_AVAILABLE = True
except ImportError:
    KEYRING_AVAILABLE = False
    logging.warning("keyring module not available, falling back to file storage")


class KeyringManager:
    """
    Manages encryption keys using system keyring services.
    
    This class provides automatic key generation and secure storage using
    the Linux system keyring (via secretstorage). If keyring is unavailable,
    it falls back to secure file storage.
    """
    
    APP_NAME = "clipboard-manager"
    KEY_NAME = "db_encryption_key"
    
    @staticmethod
    def get_encryption_key() -> str:
        """
        Retrieve or generate encryption key for database.
        
        Attempts to retrieve the encryption key from the system keyring.
        If not found, generates a new 32-byte random key, stores it in
        the keyring, and returns it.
        
        Returns:
            str: Base64-encoded encryption key (44 characters).
            
        Raises:
            RuntimeError: If key generation/retrieval fails.
            
        Examples:
            >>> key = KeyringManager.get_encryption_key()
            >>> len(key)
            44
        """
        # Try to retrieve from keyring first
        if KEYRING_AVAILABLE:
            try:
                key = keyring.get_password(
                    KeyringManager.APP_NAME,
                    KeyringManager.KEY_NAME
                )
                if key:
                    logging.info("Retrieved encryption key from system keyring")
                    return key
            except Exception as e:
                logging.warning(f"Failed to access keyring: {e}")
        
        # Generate new key if not found
        logging.info("Generating new encryption key")
        key = KeyringManager._generate_key()
        
        # Store in keyring
        if KEYRING_AVAILABLE:
            try:
                keyring.set_password(
                    KeyringManager.APP_NAME,
                    KeyringManager.KEY_NAME,
                    key
                )
                logging.info("Stored encryption key in system keyring")
                return key
            except Exception as e:
                logging.warning(f"Failed to store in keyring: {e}, using file fallback")
        
        # Fallback to file storage
        return KeyringManager._file_fallback(key)
    
    @staticmethod
    def _generate_key() -> str:
        """
        Generate a cryptographically secure random key.
        
        Returns:
            str: Base64-encoded 32-byte random key.
        """
        random_bytes = secrets.token_bytes(32)
        return base64.b64encode(random_bytes).decode('utf-8')
    
    @staticmethod
    def _file_fallback(key: Optional[str] = None) -> str:
        """
        Store/retrieve key from local file as fallback.
        
        Args:
            key: Key to store, or None to retrieve existing key.
            
        Returns:
            str: The encryption key.
            
        Raises:
            RuntimeError: If file operations fail.
        """
        config_dir = Path.home() / ".config" / "clipboardmanager"
        config_dir.mkdir(parents=True, exist_ok=True)
        
        key_file = config_dir / ".key"
        
        if key is None:
            # Try to read existing key
            if key_file.exists():
                try:
                    key = key_file.read_text().strip()
                    logging.info("Retrieved encryption key from file")
                    return key
                except Exception as e:
                    raise RuntimeError(f"Failed to read key file: {e}")
            else:
                # Generate new key
                key = KeyringManager._generate_key()
        
        # Store key in file with restricted permissions
        try:
            key_file.write_text(key)
            key_file.chmod(0o600)  # Owner read/write only
            logging.info("Stored encryption key in file with 0600 permissions")
            return key
        except Exception as e:
            raise RuntimeError(f"Failed to write key file: {e}")
    
    @staticmethod
    def delete_key() -> bool:
        """
        Delete stored encryption key from keyring and file.
        
        WARNING: This will make all existing encrypted data inaccessible!
        
        Returns:
            bool: True if key was deleted successfully.
        """
        success = True
        
        # Delete from keyring
        if KEYRING_AVAILABLE:
            try:
                keyring.delete_password(
                    KeyringManager.APP_NAME,
                    KeyringManager.KEY_NAME
                )
                logging.info("Deleted key from keyring")
            except Exception as e:
                logging.warning(f"Failed to delete from keyring: {e}")
                success = False
        
        # Delete from file
        key_file = Path.home() / ".config" / "clipboardmanager" / ".key"
        if key_file.exists():
            try:
                key_file.unlink()
                logging.info("Deleted key file")
            except Exception as e:
                logging.warning(f"Failed to delete key file: {e}")
                success = False
        
        return success
