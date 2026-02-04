"""
Configuration Manager for application settings.

Manages user configuration using INI files with sensible defaults.
"""

import logging
from pathlib import Path
from configparser import ConfigParser
from typing import Any, List, Union


class ConfigManager:
    """
    Manages application configuration.
    
    Uses ConfigParser to read/write INI configuration files with
    default values and type conversion.
    
    Attributes:
        config_path: Path to configuration file.
        config: ConfigParser instance.
    """
    
    DEFAULTS = {
        'General': {
            'max_history': '100',
            'hotkey': 'ctrl+shift+v',
            'language': 'en',
        },
        'Security': {
            'skip_sensitive': 'true',
            'blacklist': 'keepassxc,bitwarden,1password,lastpass,keepass',
        },
        'Storage': {
            'auto_delete_days': '30',
            'image_threshold_kb': '500',
        },
        'UI': {
            'theme': 'auto',
            'show_thumbnails': 'true',
            'items_per_page': '50',
        }
    }
    
    def __init__(self, config_path: str = None):
        """
        Initialize configuration manager.
        
        Args:
            config_path: Path to config file, or None for default location.
        """
        if config_path is None:
            config_dir = Path.home() / '.config' / 'clipboardmanager'
            config_dir.mkdir(parents=True, exist_ok=True)
            self.config_path = config_dir / 'config.ini'
        else:
            self.config_path = Path(config_path)
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
        
        self.config = ConfigParser()
        self.load()
        
        logging.info(f"Configuration loaded from {self.config_path}")
    
    def load(self):
        """Load configuration from file, creating defaults if needed."""
        if self.config_path.exists():
            try:
                self.config.read(self.config_path)
                logging.debug(f"Loaded existing configuration")
            except Exception as e:
                logging.error(f"Error loading configuration: {e}")
                self._set_defaults()
        else:
            self._set_defaults()
            self.save()
            logging.info("Created default configuration")
    
    def _set_defaults(self):
        """Set default configuration values."""
        for section, options in self.DEFAULTS.items():
            if not self.config.has_section(section):
                self.config.add_section(section)
            for key, value in options.items():
                self.config.set(section, key, value)
    
    def get(self, section: str, key: str, default: Any = None) -> Any:
        """
        Get configuration value with type conversion.
        
        Args:
            section: Configuration section.
            key: Configuration key.
            default: Default value if not found.
            
        Returns:
            Configuration value converted to appropriate type.
        """
        try:
            value = self.config.get(section, key)
            
            # Type conversion based on default value type
            if isinstance(default, bool):
                return value.lower() in ('true', '1', 'yes', 'on')
            elif isinstance(default, int):
                return int(value)
            elif isinstance(default, float):
                return float(value)
            else:
                return value
                
        except Exception as e:
            logging.debug(f"Config get error for [{section}]{key}: {e}")
            return default
    
    def set(self, section: str, key: str, value: Any):
        """
        Set configuration value.
        
        Args:
            section: Configuration section.
            key: Configuration key.
            value: Value to set.
        """
        if not self.config.has_section(section):
            self.config.add_section(section)
        
        # Convert value to string
        str_value = str(value).lower() if isinstance(value, bool) else str(value)
        self.config.set(section, key, str_value)
    
    def save(self):
        """Save configuration to file."""
        try:
            with open(self.config_path, 'w') as f:
                self.config.write(f)
            logging.debug("Configuration saved")
        except Exception as e:
            logging.error(f"Error saving configuration: {e}")
    
    def get_blacklist(self) -> List[str]:
        """
        Get blacklisted applications.
        
        Returns:
            list: List of blacklisted application identifiers.
        """
        blacklist_str = self.get('Security', 'blacklist', '')
        if not blacklist_str:
            return []
        return [app.strip() for app in blacklist_str.split(',') if app.strip()]
    
    def set_blacklist(self, apps: List[str]):
        """
        Set blacklisted applications.
        
        Args:
            apps: List of application identifiers to blacklist.
        """
        blacklist_str = ','.join(apps)
        self.set('Security', 'blacklist', blacklist_str)
    
    def add_to_blacklist(self, app: str):
        """
        Add application to blacklist.
        
        Args:
            app: Application identifier to add.
        """
        blacklist = self.get_blacklist()
        if app not in blacklist:
            blacklist.append(app)
            self.set_blacklist(blacklist)
    
    def remove_from_blacklist(self, app: str):
        """
        Remove application from blacklist.
        
        Args:
            app: Application identifier to remove.
        """
        blacklist = self.get_blacklist()
        if app in blacklist:
            blacklist.remove(app)
            self.set_blacklist(blacklist)
    
    def reset_to_defaults(self):
        """Reset all configuration to defaults."""
        self.config.clear()
        self._set_defaults()
        self.save()
        logging.info("Configuration reset to defaults")
    
    def get_all(self) -> dict:
        """
        Get all configuration as dictionary.
        
        Returns:
            dict: All configuration sections and values.
        """
        result = {}
        for section in self.config.sections():
            result[section] = dict(self.config.items(section))
        return result
