@echo off
setlocal EnableDelayedExpansion
title PlaywrightApp - Windows Build Script
color 0A

echo.
echo  ==========================================
echo   PlaywrightApp  ^|  Windows Build Script
echo  ==========================================
echo.

:: ── 1. Check Python ──────────────────────────────────────────
echo [1/7] Checking Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo  [!] Python not found. Downloading Python 3.12...
    powershell -Command "& {Invoke-WebRequest -Uri 'https://www.python.org/ftp/python/3.12.4/python-3.12.4-amd64.exe' -OutFile 'python_installer.exe'}"
    echo  [+] Installing Python 3.12 silently...
    python_installer.exe /quiet InstallAllUsers=1 PrependPath=1
    del python_installer.exe
    :: Refresh PATH
    call RefreshEnv.cmd 2>nul
    python --version >nul 2>&1
    if errorlevel 1 (
        echo  [ERROR] Python installation failed. Please install manually.
        pause & exit /b 1
    )
)
python --version
echo  [OK] Python found.
echo.

:: ── 2. Install / upgrade pip requirements ────────────────────
echo [2/7] Installing requirements...
python -m pip install --upgrade pip --quiet
python -m pip install PyQt6 playwright pyinstaller --quiet
if errorlevel 1 (
    echo  [ERROR] pip install failed.
    pause & exit /b 1
)
echo  [OK] Requirements installed.
echo.

:: ── 3. Install Playwright browsers ───────────────────────────
echo [3/7] Installing Playwright Chromium...
python -m playwright install chromium
echo  [OK] Chromium installed.
echo.

:: ── 4. Make assets folder if missing ─────────────────────────
echo [4/7] Preparing assets...
if not exist assets mkdir assets
if not exist assets\icon.ico (
    echo  [!] No icon.ico found. Using placeholder.
    :: Generate a minimal valid ICO via Python
    python -c "
import struct, zlib, os
# Tiny 16x16 purple ICO
png = bytes.fromhex('89504e470d0a1a0a0000000d49484452000000100000001008060000001ff3ff61000000'
    '1e4944415478016360f8cfc00000000200018c7d49a90000000049454e44ae426082')
os.makedirs('assets', exist_ok=True)
with open('assets/icon.ico','wb') as f: f.write(png)
"
)
echo  [OK] Assets ready.
echo.

:: ── 5. PyInstaller build ─────────────────────────────────────
echo [5/7] Building EXE with PyInstaller...

:: Locate playwright package path for bundling
for /f "delims=" %%i in ('python -c "import playwright; import os; print(os.path.dirname(playwright.__file__))"') do set PW_PATH=%%i

pyinstaller ^
    --noconfirm ^
    --clean ^
    --windowed ^
    --name "PlaywrightApp" ^
    --icon "assets\icon.ico" ^
    --add-data "assets;assets" ^
    --hidden-import "playwright.sync_api" ^
    --hidden-import "playwright._impl._sync_base" ^
    --collect-all "playwright" ^
    --collect-all "PyQt6" ^
    playwright_app.py

if errorlevel 1 (
    echo  [ERROR] PyInstaller build failed.
    pause & exit /b 1
)
echo  [OK] EXE built at dist\PlaywrightApp\PlaywrightApp.exe
echo.

:: ── 6. Copy Playwright browsers into dist ─────────────────────
echo [6/7] Bundling Playwright browsers...
set "PW_BROWSERS=%USERPROFILE%\AppData\Local\ms-playwright"
if exist "%PW_BROWSERS%" (
    if not exist "playwright_browsers" mkdir "playwright_browsers"
    xcopy "%PW_BROWSERS%\chromium*" "playwright_browsers\" /E /I /Y /Q
    echo  [OK] Browsers bundled.
) else (
    echo  [WARN] Playwright browsers not found at %PW_BROWSERS%
    echo         The installer will download them on first run.
)
echo.

:: ── 7. Compile Inno Setup installer ──────────────────────────
echo [7/7] Compiling Windows installer...
if not exist "installer_output" mkdir "installer_output"

:: Try common Inno Setup paths
set ISCC=""
if exist "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" set ISCC="C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
if exist "C:\Program Files\Inno Setup 6\ISCC.exe"       set ISCC="C:\Program Files\Inno Setup 6\ISCC.exe"

if %ISCC%=="" (
    echo  [WARN] Inno Setup not found. Skipping installer compilation.
    echo         Install from: https://jrsoftware.org/isdl.php
    echo         Then run: ISCC.exe windows\PlaywrightApp.iss
) else (
    %ISCC% windows\PlaywrightApp.iss
    if errorlevel 1 (
        echo  [ERROR] Inno Setup compilation failed.
    ) else (
        echo  [OK] Installer created at installer_output\
    )
)

echo.
echo  ==========================================
echo   Build complete!
echo  ==========================================
echo.
echo   Portable EXE : dist\PlaywrightApp\PlaywrightApp.exe
echo   Installer    : installer_output\PlaywrightApp_Setup_v1.0.0.exe
echo.
pause
