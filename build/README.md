# PlaywrightApp

A PyQt6 desktop application for browser automation with Playwright.  
Includes user accounts, form management, and live browser screenshots.

---

## ✨ Features

| Feature | Details |
|---|---|
| 🔐 Auth | Register / Login with SQLite-backed accounts (SHA-256 passwords) |
| 📋 Forms | Create, edit, delete form objects (JSON key-value fields) |
| 🌐 Browser | Launch Chromium in **headless** or **headed** mode per-form |
| 📸 Screenshot | Captures and displays a screenshot right in the app |
| 💾 Save | Save screenshots to disk |
| 🔄 Threads | QThread keeps the UI responsive during browser tasks |

---

## 🖥️ App Flow

```
First launch (no users)
  └─► Welcome / Create Account ──► First Form prompt ──► Dashboard

Subsequent launches
  └─► Login ──► Dashboard
                  ├── + New Form  →  Form editor dialog
                  ├── Edit form   →  Form editor dialog  
                  ├── Delete form
                  └── 🌐 Open Browser
                          └── Choose: Headless / Headed
                                  └── Chromium opens google.com
                                          └── Screenshot shown in app
```

---

## 🚀 Quick Start (any platform — no build needed)

```bash
# 1. Clone / download the project
cd playwright_app/

# 2. Run the bootstrap script (checks Python, installs deps, launches app)
python setup_and_run.py
```

The script will:
1. Check Python 3.10+, guide you to install it if missing
2. Create a `.venv` virtual environment
3. Install `PyQt6`, `playwright`, and other packages
4. Download Playwright's Chromium browser
5. Launch the app

On subsequent runs it launches directly (skips setup).

---

## 🪟 Windows — Build `.exe` Installer

### Prerequisites
- Windows 10/11 x64
- Python 3.10+ (the build script will download it if missing)
- [Inno Setup 6](https://jrsoftware.org/isdl.php) (for the `.exe` installer)

### Steps

```bat
cd playwright_app\
build_windows.bat
```

This will:
1. Check / install Python
2. Install PyInstaller + Playwright
3. Install Playwright Chromium
4. Bundle everything into `dist\PlaywrightApp\PlaywrightApp.exe`
5. Compile `installer_output\PlaywrightApp_Setup_v1.0.0.exe` (via Inno Setup)

**Distribute** either:
- `dist\PlaywrightApp\` folder (portable, no install needed)
- `installer_output\PlaywrightApp_Setup_v1.0.0.exe` (installer for end users)

---

## 🐧 Linux — Build `.AppImage` + `.deb`

### Prerequisites
- Ubuntu 20.04+ / Debian 11+ / Fedora 36+ / Arch
- Python 3.10+ (script auto-installs via apt/dnf/pacman)
- `dpkg-dev` for `.deb` packaging
- [`appimagetool`](https://github.com/AppImage/AppImageKit/releases) for `.AppImage`

### Steps

```bash
cd playwright_app/
chmod +x build_linux.sh
./build_linux.sh
```

Outputs:
```
dist/PlaywrightApp/            ← portable folder (run ./PlaywrightApp)
appimage_output/*.AppImage     ← single-file portable executable
deb_output/*.deb               ← installable Debian package
```

Install the `.deb`:
```bash
sudo dpkg -i deb_output/PlaywrightApp_1.0.0_amd64.deb
# Fix any dependency issues:
sudo apt-get install -f
```

---

## 📁 File Structure

```
playwright_app/
├── playwright_app.py       ← Main application (all UI + logic)
├── setup_and_run.py        ← Cross-platform setup & launcher
├── playwright_app.spec     ← PyInstaller spec (advanced builds)
├── requirements.txt
├── build_windows.bat       ← Windows build script
├── build_linux.sh          ← Linux build script
├── windows/
│   └── PlaywrightApp.iss   ← Inno Setup installer config
├── assets/
│   └── icon.ico            ← App icon (add your own)
└── data/
    └── app_data.db         ← SQLite database (auto-created)
```

---

## 🔧 Manual Build (any OS)

```bash
# Install tools
pip install pyinstaller playwright PyQt6

# Install browser
playwright install chromium

# Build
pyinstaller playwright_app.spec

# Run
./dist/PlaywrightApp/PlaywrightApp      # Linux/macOS
dist\PlaywrightApp\PlaywrightApp.exe    # Windows
```

---

## ❓ Troubleshooting

| Issue | Fix |
|---|---|
| `libxcb` error on Linux | `sudo apt install libxcb-cursor0 libxcb-icccm4` |
| Playwright browser not found | Run `playwright install chromium` in your venv |
| Black window / Qt crash | Update GPU drivers or add `--no-sandbox` to Chromium args |
| `ModuleNotFoundError: PyQt6` | Activate your venv: `source .venv/bin/activate` |

---

## 📝 Notes

- The SQLite database (`data/app_data.db`) is stored next to the `.exe` on Windows and in `/opt/PlaywrightApp/data/` when installed via `.deb`.
- Headed browser mode requires a display (won't work over pure SSH — use `DISPLAY=:0` or Xvfb).
- The app screenshot feature saves `.png` files wherever you choose via the file dialog.
