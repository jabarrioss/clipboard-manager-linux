"""
Hotkey Handler for global keyboard shortcuts using X11.

Registers and listens for global hotkeys to trigger the clipboard manager UI.
"""

import logging
from typing import Optional, Tuple

from PyQt5.QtCore import QThread, pyqtSignal

try:
    import Xlib
    import Xlib.display
    import Xlib.X
    import Xlib.XK
    XLIB_AVAILABLE = True
except ImportError:
    XLIB_AVAILABLE = False
    logging.warning("python-xlib not available, hotkey support disabled")


class HotkeyHandler(QThread):
    """
    Handles global hotkey registration and detection using X11.
    
    Runs in a separate thread to listen for X11 keyboard events
    without blocking the main application.
    
    Signals:
        hotkey_pressed: Emitted when the registered hotkey is pressed.
    """
    
    hotkey_pressed = pyqtSignal()
    
    def __init__(self, hotkey: str = 'ctrl+shift+v'):
        """
        Initialize hotkey handler.
        
        Args:
            hotkey: Hotkey combination (e.g., 'ctrl+shift+v').
        """
        super().__init__()
        
        self.hotkey = hotkey
        self.display = None
        self.root = None
        self.keycode = None
        self.modifiers = None
        self.running = False
        
        if not XLIB_AVAILABLE:
            logging.error("X11 hotkey support requires python-xlib")
    
    def _parse_hotkey(self, hotkey: str) -> Tuple[int, int]:
        """
        Parse hotkey string to X11 keycode and modifiers.
        
        Args:
            hotkey: Hotkey string (e.g., 'ctrl+shift+v').
            
        Returns:
            tuple: (keycode, modifiers_mask)
        """
        parts = hotkey.lower().split('+')
        key = parts[-1]
        modifiers_list = parts[:-1]
        
        # Map modifiers to X11 masks
        modifiers_mask = 0
        for mod in modifiers_list:
            if mod == 'ctrl' or mod == 'control':
                modifiers_mask |= Xlib.X.ControlMask
            elif mod == 'shift':
                modifiers_mask |= Xlib.X.ShiftMask
            elif mod == 'alt':
                modifiers_mask |= Xlib.X.Mod1Mask
            elif mod == 'super' or mod == 'win':
                modifiers_mask |= Xlib.X.Mod4Mask
        
        # Get keysym for the key
        keysym_name = f'XK_{key}'
        keysym = getattr(Xlib.XK, keysym_name, None)
        
        if keysym is None:
            # Try uppercase
            keysym_name = f'XK_{key.upper()}'
            keysym = getattr(Xlib.XK, keysym_name, None)
        
        if keysym is None:
            raise ValueError(f"Unknown key: {key}")
        
        # Convert keysym to keycode
        keycode = self.display.keysym_to_keycode(keysym)
        
        return keycode, modifiers_mask
    
    def run(self):
        """Main thread execution - listen for hotkey events."""
        if not XLIB_AVAILABLE:
            logging.error("Cannot run hotkey handler without python-xlib")
            return
        
        try:
            # Connect to X display
            self.display = Xlib.display.Display()
            self.root = self.display.screen().root
            
            # Parse and register hotkey
            self.keycode, self.modifiers = self._parse_hotkey(self.hotkey)
            
            # Grab the key globally
            # We need to grab with and without NumLock/CapsLock/ScrollLock
            # X.Mod2Mask is typically NumLock
            modifiers_combinations = [
                self.modifiers,
                self.modifiers | Xlib.X.Mod2Mask,  # NumLock
                self.modifiers | Xlib.X.LockMask,  # CapsLock
                self.modifiers | Xlib.X.Mod2Mask | Xlib.X.LockMask,  # Both
            ]
            
            for mod_combo in modifiers_combinations:
                self.root.grab_key(
                    self.keycode,
                    mod_combo,
                    1,  # owner_events
                    Xlib.X.GrabModeAsync,
                    Xlib.X.GrabModeAsync
                )
            
            self.running = True
            logging.info(f"Registered global hotkey: {self.hotkey}")
            
            # Event loop
            while self.running:
                event = self.display.next_event()
                
                if event.type == Xlib.X.KeyPress:
                    # Check if this is our hotkey
                    if event.detail == self.keycode:
                        # Emit signal
                        self.hotkey_pressed.emit()
                        logging.debug("Hotkey pressed")
                        
        except Exception as e:
            logging.error(f"Hotkey handler error: {e}", exc_info=True)
        finally:
            self._cleanup()
    
    def stop(self):
        """Stop the hotkey handler."""
        self.running = False
        logging.info("Stopping hotkey handler")
    
    def _cleanup(self):
        """Clean up X11 resources."""
        if self.display and self.root and self.keycode:
            try:
                # Ungrab the keys
                modifiers_combinations = [
                    self.modifiers,
                    self.modifiers | Xlib.X.Mod2Mask,
                    self.modifiers | Xlib.X.LockMask,
                    self.modifiers | Xlib.X.Mod2Mask | Xlib.X.LockMask,
                ]
                
                for mod_combo in modifiers_combinations:
                    self.root.ungrab_key(self.keycode, mod_combo)
                
                logging.info("Ungrabbed hotkey")
            except Exception as e:
                logging.error(f"Error ungrabbing key: {e}")
        
        if self.display:
            try:
                self.display.close()
                logging.info("Closed X11 display")
            except Exception as e:
                logging.error(f"Error closing display: {e}")
