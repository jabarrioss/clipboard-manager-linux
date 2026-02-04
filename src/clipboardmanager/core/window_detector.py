"""
Window Detector for identifying active windows and applications.

Provides functionality to detect the currently active window on X11 and Wayland,
with special handling for password manager detection.
"""

import os
import logging
from typing import Dict, Optional, Set

try:
    import Xlib
    import Xlib.display
    import Xlib.X
    XLIB_AVAILABLE = True
except ImportError:
    XLIB_AVAILABLE = False
    logging.warning("python-xlib not available, window detection will be limited")


class WindowDetector:
    """
    Detects active windows and identifies password managers.
    
    Supports X11 through python-xlib with limited Wayland support via gdbus.
    Used to blacklist password managers from clipboard history.
    
    Attributes:
        PASSWORD_MANAGERS: Set of known password manager window classes.
    """
    
    PASSWORD_MANAGERS: Set[str] = {
        'keepassxc',
        'keepass',
        'keepass2',
        'bitwarden',
        '1password',
        'lastpass',
        'dashlane',
        'enpass',
        'pass',
        'gnome-keyring',
        'seahorse',
        'kwalletmanager',
        'kwallet',
        'org.kde.kwalletmanager5',
    }
    
    def __init__(self):
        """Initialize window detector with appropriate display server."""
        self.display = None
        self.wayland_mode = self._is_wayland()
        
        if not self.wayland_mode and XLIB_AVAILABLE:
            try:
                self.display = Xlib.display.Display()
                logging.info("Initialized X11 window detection")
            except Exception as e:
                logging.error(f"Failed to initialize X11 display: {e}")
                self.display = None
        else:
            logging.info(f"Running in Wayland mode: {self.wayland_mode}")
    
    @staticmethod
    def _is_wayland() -> bool:
        """
        Check if running under Wayland.
        
        Returns:
            bool: True if Wayland display server is detected.
        """
        return 'WAYLAND_DISPLAY' in os.environ
    
    def get_active_window_info(self) -> Dict[str, Optional[str]]:
        """
        Get information about the currently active window.
        
        Returns:
            dict: Window information with keys:
                - class: Window class name
                - name: Window title/name
                - pid: Process ID (if available)
                - display_server: 'x11', 'wayland', or 'unknown'
                - error: Error message if detection failed
                
        Examples:
            >>> detector = WindowDetector()
            >>> info = detector.get_active_window_info()
            >>> 'class' in info
            True
        """
        if self.wayland_mode:
            return self._get_wayland_window()
        elif self.display:
            return self._get_x11_window()
        else:
            return {
                'class': None,
                'name': None,
                'pid': None,
                'display_server': 'unknown',
                'error': 'No display connection available'
            }
    
    def _get_x11_window(self) -> Dict[str, Optional[str]]:
        """
        Get active window info on X11.
        
        Uses EWMH properties to query the active window.
        
        Returns:
            dict: Window information.
        """
        try:
            root = self.display.screen().root
            
            # Get active window
            NET_ACTIVE_WINDOW = self.display.intern_atom('_NET_ACTIVE_WINDOW')
            active_window_prop = root.get_full_property(
                NET_ACTIVE_WINDOW,
                Xlib.X.AnyPropertyType
            )
            
            if not active_window_prop:
                return {
                    'class': None,
                    'name': None,
                    'pid': None,
                    'display_server': 'x11',
                    'error': 'No active window'
                }
            
            active_window_id = active_window_prop.value[0]
            window = self.display.create_resource_object('window', active_window_id)
            
            # Get window class
            window_class = None
            try:
                wm_class = window.get_wm_class()
                if wm_class:
                    window_class = wm_class[1] if len(wm_class) > 1 else wm_class[0]
            except Exception as e:
                logging.debug(f"Failed to get WM_CLASS: {e}")
            
            # Get window name
            window_name = None
            try:
                NET_WM_NAME = self.display.intern_atom('_NET_WM_NAME')
                wm_name = window.get_full_property(NET_WM_NAME, 0)
                if wm_name:
                    window_name = wm_name.value.decode('utf-8', errors='ignore')
                else:
                    # Fallback to WM_NAME
                    wm_name_legacy = window.get_wm_name()
                    if wm_name_legacy:
                        window_name = wm_name_legacy
            except Exception as e:
                logging.debug(f"Failed to get window name: {e}")
            
            # Get PID
            pid = None
            try:
                NET_WM_PID = self.display.intern_atom('_NET_WM_PID')
                wm_pid = window.get_full_property(NET_WM_PID, 0)
                if wm_pid:
                    pid = wm_pid.value[0]
            except Exception as e:
                logging.debug(f"Failed to get PID: {e}")
            
            return {
                'class': window_class,
                'name': window_name,
                'pid': pid,
                'display_server': 'x11'
            }
            
        except Exception as e:
            logging.error(f"Error getting X11 window info: {e}")
            return {
                'class': None,
                'name': None,
                'pid': None,
                'display_server': 'x11',
                'error': str(e)
            }
    
    def _get_wayland_window(self) -> Dict[str, Optional[str]]:
        """
        Get active window info on Wayland (limited).
        
        Wayland has security restrictions that prevent direct window introspection.
        This attempts compositor-specific methods (GNOME Shell).
        
        Returns:
            dict: Window information (limited).
        """
        try:
            import subprocess
            
            # Try GNOME Shell specific method
            result = subprocess.run(
                [
                    'gdbus', 'call', '--session',
                    '--dest', 'org.gnome.Shell',
                    '--object-path', '/org/gnome/Shell',
                    '--method', 'org.gnome.Shell.Eval',
                    'global.display.focus_window.get_wm_class()'
                ],
                capture_output=True,
                text=True,
                timeout=1
            )
            
            if result.returncode == 0:
                # Parse the output
                import ast
                output = result.stdout.strip()
                # Output format: (true, '"WindowClass"')
                try:
                    success, window_class = ast.literal_eval(output)
                    if success:
                        return {
                            'class': window_class.strip('"'),
                            'name': None,
                            'pid': None,
                            'display_server': 'wayland'
                        }
                except Exception as e:
                    logging.debug(f"Failed to parse gdbus output: {e}")
                    
        except FileNotFoundError:
            logging.debug("gdbus not available")
        except subprocess.TimeoutExpired:
            logging.debug("gdbus timed out")
        except Exception as e:
            logging.debug(f"Wayland window detection failed: {e}")
        
        return {
            'class': None,
            'name': None,
            'pid': None,
            'display_server': 'wayland',
            'error': 'Wayland security restrictions prevent window detection'
        }
    
    def is_password_manager(self, window_info: Optional[Dict] = None) -> bool:
        """
        Check if the window is a password manager.
        
        Args:
            window_info: Window info dict, or None to detect current window.
            
        Returns:
            bool: True if window is identified as a password manager.
            
        Examples:
            >>> detector = WindowDetector()
            >>> detector.is_password_manager({'class': 'keepassxc', 'name': 'KeePassXC'})
            True
            >>> detector.is_password_manager({'class': 'firefox', 'name': 'Mozilla Firefox'})
            False
        """
        if window_info is None:
            window_info = self.get_active_window_info()
        
        window_class = (window_info.get('class') or '').lower()
        window_name = (window_info.get('name') or '').lower()
        
        # Check if window class or name contains any password manager identifier
        for pm in self.PASSWORD_MANAGERS:
            if pm in window_class or pm in window_name:
                logging.info(f"Detected password manager: {window_class or window_name}")
                return True
        
        return False
    
    def add_to_blacklist(self, app_identifier: str):
        """
        Add an application to the password manager blacklist.
        
        Args:
            app_identifier: Window class or name to blacklist.
        """
        self.PASSWORD_MANAGERS.add(app_identifier.lower())
        logging.info(f"Added {app_identifier} to blacklist")
    
    def remove_from_blacklist(self, app_identifier: str):
        """
        Remove an application from the password manager blacklist.
        
        Args:
            app_identifier: Window class or name to remove.
        """
        self.PASSWORD_MANAGERS.discard(app_identifier.lower())
        logging.info(f"Removed {app_identifier} from blacklist")
    
    def close(self):
        """Clean up display connection."""
        if self.display:
            try:
                self.display.close()
                logging.info("Closed X11 display connection")
            except Exception as e:
                logging.error(f"Error closing display: {e}")
