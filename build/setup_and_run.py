#!/usr/bin/env python3
"""
setup_and_run.py
================
Cross-platform bootstrap script.
- Detects OS (Windows / Linux / macOS)
- Checks for Python 3.10+, guides user to install if missing
- Creates a virtual environment
- Installs all requirements
- Installs Playwright Chromium
- Launches the app

Usage:
    python setup_and_run.py        # first-time setup + launch
    python setup_and_run.py --run  # skip checks, just launch
"""

import sys
import os
import subprocess
import platform
import shutil
import urllib.request
from pathlib import Path

# ─────────────────────────────────────────────────────────────
MIN_PY = (3, 10)
VENV_DIR = Path(".venv")
REQUIREMENTS = [
    "PyQt6>=6.5.0",
    "playwright>=1.40.0",
]
PYTHON_DOWNLOAD = {
    "Windows": "https://www.python.org/ftp/python/3.12.4/python-3.12.4-amd64.exe",
    "Darwin":  "https://www.python.org/ftp/python/3.12.4/python-3.12.4-macos11.pkg",
    "Linux":   None,  # use package manager
}
# ─────────────────────────────────────────────────────────────

OS   = platform.system()
ARCH = platform.machine()

COL = {
    "ok":   "\033[92m",
    "warn": "\033[93m",
    "err":  "\033[91m",
    "info": "\033[96m",
    "bold": "\033[1m",
    "rst":  "\033[0m",
}

def c(color, text):
    if OS == "Windows":
        return text  # Windows terminal may not support ANSI without extra setup
    return f"{COL[color]}{text}{COL['rst']}"

def banner():
    print()
    print(c("bold", "  ╔══════════════════════════════════╗"))
    print(c("bold", "  ║   PlaywrightApp  —  Setup Tool   ║"))
    print(c("bold", "  ╚══════════════════════════════════╝"))
    print()

def step(n, total, msg):
    print(c("info", f"  [{n}/{total}] {msg}"))

def ok(msg):   print(c("ok",   f"  ✓  {msg}"))
def warn(msg): print(c("warn", f"  ⚠  {msg}"))
def err(msg):  print(c("err",  f"  ✗  {msg}")); sys.exit(1)

# ─────────────────────────────────────────────────────────────
#  PYTHON CHECK
# ─────────────────────────────────────────────────────────────

def check_python():
    v = sys.version_info
    if v >= MIN_PY:
        ok(f"Python {v.major}.{v.minor}.{v.micro} found.")
        return
    warn(f"Python {v.major}.{v.minor} found but {MIN_PY[0]}.{MIN_PY[1]}+ required.")
    install_python()

def install_python():
    url = PYTHON_DOWNLOAD.get(OS)
    if OS == "Linux":
        print()
        warn("Python 3.10+ is required. Install with:")
        print("    Ubuntu/Debian:  sudo apt install python3 python3-pip python3-venv")
        print("    Fedora/RHEL:    sudo dnf install python3 python3-pip")
        print("    Arch:           sudo pacman -Sy python python-pip")
        print()
        err("Please install Python then re-run this script.")
    elif url:
        print()
        print(c("info", f"  Downloading Python installer from:"))
        print(f"  {url}")
        print()
        installer = Path("python_installer" + (".exe" if OS == "Windows" else ".pkg"))
        try:
            urllib.request.urlretrieve(url, installer, reporthook=_progress)
            print()
        except Exception as e:
            err(f"Download failed: {e}")

        if OS == "Windows":
            print(c("info", "  Running Python installer (silent)…"))
            subprocess.run([
                str(installer),
                "/quiet", "InstallAllUsers=1", "PrependPath=1", "Include_test=0"
            ], check=True)
            installer.unlink(missing_ok=True)
            ok("Python installed. Please restart this script.")
            sys.exit(0)
        elif OS == "Darwin":
            subprocess.run(["open", str(installer)])
            print()
            warn("macOS installer opened. Complete it, then re-run this script.")
            installer.unlink(missing_ok=True)
            sys.exit(0)

def _progress(count, block, total):
    pct = min(int(count * block * 100 / total), 100)
    bar = "█" * (pct // 2) + "░" * (50 - pct // 2)
    print(f"\r  [{bar}] {pct}%", end="", flush=True)

# ─────────────────────────────────────────────────────────────
#  VENV
# ─────────────────────────────────────────────────────────────

def get_venv_python():
    if OS == "Windows":
        return VENV_DIR / "Scripts" / "python.exe"
    return VENV_DIR / "bin" / "python"

def create_venv():
    if VENV_DIR.exists():
        ok("Virtual environment already exists.")
        return
    subprocess.run([sys.executable, "-m", "venv", str(VENV_DIR)], check=True)
    ok("Virtual environment created.")

# ─────────────────────────────────────────────────────────────
#  PIP INSTALL
# ─────────────────────────────────────────────────────────────

def install_requirements():
    py = get_venv_python()
    # Upgrade pip first
    subprocess.run([str(py), "-m", "pip", "install", "--upgrade", "pip", "--quiet"], check=True)

    for pkg in REQUIREMENTS:
        name = pkg.split(">=")[0].split("==")[0]
        print(f"  → Installing {name}…", end=" ", flush=True)
        result = subprocess.run(
            [str(py), "-m", "pip", "install", pkg, "--quiet"],
            capture_output=True, text=True
        )
        if result.returncode != 0:
            print()
            warn(f"Failed to install {name}: {result.stderr.strip()}")
        else:
            print(c("ok", "done"))
    ok("All packages installed.")

def install_playwright_browser():
    py = get_venv_python()
    print("  → Installing Playwright Chromium…")
    result = subprocess.run(
        [str(py), "-m", "playwright", "install", "chromium"],
        capture_output=False
    )
    if result.returncode != 0:
        warn("Playwright browser install may have failed. It will retry on first launch.")
    else:
        ok("Playwright Chromium ready.")

    # Also try installing system deps (Linux only)
    if OS == "Linux":
        subprocess.run(
            [str(py), "-m", "playwright", "install-deps", "chromium"],
            capture_output=True
        )

# ─────────────────────────────────────────────────────────────
#  LAUNCH APP
# ─────────────────────────────────────────────────────────────

def launch_app():
    py     = get_venv_python()
    app_py = Path(__file__).parent / "playwright_app.py"
    if not app_py.exists():
        err(f"playwright_app.py not found at {app_py}")

    print()
    print(c("info", "  🚀  Launching PlaywrightApp…"))
    print()

    # On Windows use pythonw to avoid console window
    if OS == "Windows":
        pythonw = VENV_DIR / "Scripts" / "pythonw.exe"
        if pythonw.exists():
            subprocess.Popen([str(pythonw), str(app_py)])
        else:
            subprocess.Popen([str(py), str(app_py)])
    else:
        subprocess.Popen([str(py), str(app_py)])

# ─────────────────────────────────────────────────────────────
#  STATE FILE  (skip re-setup on future runs)
# ─────────────────────────────────────────────────────────────

SETUP_DONE_FILE = Path(".setup_complete")

def mark_done():
    SETUP_DONE_FILE.write_text("1")

def is_setup_done():
    return SETUP_DONE_FILE.exists()

# ─────────────────────────────────────────────────────────────
#  MAIN
# ─────────────────────────────────────────────────────────────

def main():
    banner()
    TOTAL = 5

    if "--run" in sys.argv or is_setup_done():
        print(c("ok", "  Setup already complete. Launching app…"))
        launch_app()
        return

    step(1, TOTAL, "Checking Python version…")
    check_python()

    step(2, TOTAL, "Creating virtual environment…")
    create_venv()

    step(3, TOTAL, "Installing Python packages…")
    install_requirements()

    step(4, TOTAL, "Installing Playwright browser…")
    install_playwright_browser()

    mark_done()

    step(5, TOTAL, "Launching app…")
    launch_app()

    print()
    print(c("ok", "  Setup complete! Next time just double-click or run:"))
    print(f"        python setup_and_run.py --run")
    print()

if __name__ == "__main__":
    main()
