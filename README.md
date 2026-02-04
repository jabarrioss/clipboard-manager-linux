# Clipboard Manager

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.8+-blue.svg)

**Clipboard Manager** is a powerful, secure clipboard history manager for Linux that keeps your clipboard data encrypted, detects sensitive information, and provides a searchable interface with image support.

## ✨ Features

- 🔐 **Encrypted Storage** - SQLCipher encryption with auto-generated keys stored in system keyring
- 🔍 **Sensitive Data Detection** - Automatically detects passwords, API keys, tokens, and other credentials
- 🖼️ **Image Support** - Store and preview images with thumbnails
- ⌨️ **Global Hotkey** - Quick access with Ctrl+Shift+V (X11)
- 🚫 **Password Manager Blacklisting** - Automatically skips clipboard from password managers
- 🔎 **Searchable History** - Fast search and filtering by type
- 🎨 **System Tray Integration** - Runs quietly in the background
- 🔄 **Deduplication** - Automatically prevents duplicate entries

## 📋 Requirements

- Python 3.8 or higher
- Linux with X11 (Wayland has limited support)
- Qt5 libraries
- System keyring (GNOME Keyring or KWallet)

## 🚀 Installation

### From Source

1. **Clone the repository:**
   ```bash
   git clone https://github.com/yourusername/clipboard-manager.git
   cd clipboard-manager
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Install the application:**
   ```bash
   pip install -e .
   ```

4. **Setup autostart (optional):**
   ```bash
   mkdir -p ~/.config/autostart
   cp clipboardmanager.desktop ~/.config/autostart/
   # Edit the Exec path to match your installation
   ```

### Dependencies

The following system packages may be required:

**Debian/Ubuntu:**
```bash
sudo apt install python3-pyqt5 python3-pil python3-keyring python3-secretstorage python3-xlib libsqlcipher-dev
```

**Fedora:**
```bash
sudo dnf install python3-qt5 python3-pillow python3-keyring python3-secretstorage python3-xlib sqlcipher-devel
```

**Arch Linux:**
```bash
sudo pacman -S python-pyqt5 python-pillow python-keyring python-secretstorage python-xlib sqlcipher
```

## 🎯 Usage

### Starting the Application

```bash
clipboardmanager
```

The application will start in the system tray.

### Using the Hotkey

Press **Ctrl+Shift+V** to open the clipboard history window.

### Searching History

1. Open the main window with the hotkey or tray icon
2. Use the search bar to filter by text content
3. Click filter buttons to show only text or images
4. Click any item to copy it back to your clipboard

### Managing Settings

Right-click the tray icon and select "Settings" to configure:

- **General**: Maximum history items, hotkey configuration
- **Security**: Enable/disable sensitive data detection, manage blacklist
- **Storage**: Auto-delete old items, view statistics

## ⚙️ Configuration

Configuration is stored in `~/.config/clipboardmanager/config.ini`

### Example Configuration

```ini
[General]
max_history = 100
hotkey = ctrl+shift+v

[Security]
skip_sensitive = true
blacklist = keepassxc,bitwarden,1password,lastpass

[Storage]
auto_delete_days = 30
image_threshold_kb = 500
```

### Data Storage

- **Database**: `~/.local/share/clipboardmanager/clipboard.db` (encrypted)
- **Images**: `~/.local/share/clipboardmanager/images/`
- **Logs**: `~/.local/share/clipboardmanager/clipboardmanager.log`
- **Config**: `~/.config/clipboardmanager/config.ini`

## 🔒 Security Features

### Encryption

- Database is encrypted using SQLCipher with AES-256
- Encryption key is automatically generated and stored in system keyring
- Key never appears in logs or configuration files

### Sensitive Data Detection

The application automatically detects:
- Passwords (high entropy, mixed character types)
- API Keys (OpenAI, AWS, Google, GitHub, etc.)
- Private SSH/GPG keys
- JWT tokens
- Credit card numbers
- And more...

Sensitive data can be automatically skipped or flagged in the history.

### Password Manager Blacklisting

By default, clipboard content from these applications is ignored:
- KeePassXC
- Bitwarden
- 1Password
- LastPass
- And other common password managers

You can customize the blacklist in settings.

## 🐛 Troubleshooting

### Icon Not Showing in System Tray

1. Install the icon to system directories:
   ```bash
   sudo cp resources/icons/hicolor/scalable/apps/clipboard-manager.svg \
           /usr/share/icons/hicolor/scalable/apps/
   sudo gtk-update-icon-cache /usr/share/icons/hicolor/
   ```

### Hotkey Not Working

- Ensure you're running X11 (not Wayland): `echo $XDG_SESSION_TYPE`
- Check if another application is using the same hotkey
- Try a different hotkey combination in settings

### Database Locked Errors

- Close any other instances of the application
- Check file permissions: `ls -l ~/.local/share/clipboardmanager/`
- Try compacting the database from settings

### Wayland Limitations

Window detection for blacklisting is limited on Wayland due to security restrictions. You may need to manually configure the blacklist.

## 🧪 Development

### Running Tests

```bash
# Install dev dependencies
pip install -r requirements-dev.txt

# Run all tests
pytest

# Run with coverage
pytest --cov=src/clipboardmanager --cov-report=html

# View coverage report
open htmlcov/index.html
```

### Project Structure

```
clipboard-manager/
├── src/clipboardmanager/
│   ├── core/              # Clipboard monitoring, window detection
│   ├── storage/           # Database and image storage
│   ├── security/          # Encryption and sensitive detection
│   ├── ui/                # PyQt5 user interface
│   ├── utils/             # Configuration and helpers
│   └── daemon.py          # Main entry point
├── tests/                 # Test suite
├── resources/             # Icons and assets
├── docs/                  # Documentation
└── packaging/             # Package configurations
```

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📧 Support

If you encounter any issues or have questions:
- Open an issue on GitHub
- Check the troubleshooting section above
- Review the logs at `~/.local/share/clipboardmanager/clipboardmanager.log`

## 🙏 Acknowledgments

- Built with [PyQt5](https://www.riverbankcomputing.com/software/pyqt/)
- Encryption provided by [SQLCipher](https://www.zetetic.net/sqlcipher/)
- Icons adapted from open source icon sets

---

**Made with ❤️ for the Linux community**
