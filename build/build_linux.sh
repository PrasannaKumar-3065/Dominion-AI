#!/usr/bin/env bash
# ============================================================
#  PlaywrightApp  —  Linux Build Script
#  Produces: .AppImage  AND  .deb  package
# ============================================================
set -euo pipefail
IFS=$'\n\t'

APP_NAME="PlaywrightApp"
APP_VERSION="1.0.0"
ARCH=$(uname -m)   # x86_64 or aarch64

COL_OK="\033[0;32m"
COL_WN="\033[1;33m"
COL_ER="\033[0;31m"
COL_IN="\033[0;36m"
COL_RS="\033[0m"

ok() { echo -e "${COL_OK}[OK]${COL_RS} $*"; }
wn() { echo -e "${COL_WN}[WARN]${COL_RS} $*"; }
er() { echo -e "${COL_ER}[ERROR]${COL_RS} $*"; exit 1; }
info() { echo -e "${COL_IN}[....] $*${COL_RS}"; }

echo ""
echo "  ==========================================="
echo "   ${APP_NAME}  |  Linux Build Script"
echo "  ==========================================="
echo ""

# ── 1. Check / install Python ────────────────────────────────
info "1/8  Checking Python 3..."
if ! command -v python3 &>/dev/null; then
    wn "Python not found. Attempting install..."
    if command -v apt-get &>/dev/null; then
        sudo apt-get update -qq
        sudo apt-get install -y python3 python3-pip python3-venv
    elif command -v dnf &>/dev/null; then
        sudo dnf install -y python3 python3-pip
    elif command -v pacman &>/dev/null; then
        sudo pacman -Sy --noconfirm python python-pip
    else
        er "Cannot auto-install Python. Install Python 3.10+ manually."
    fi
fi
PY_VER=$(python3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
ok "Python ${PY_VER} found."

# ── 2. System libs for Qt6 ───────────────────────────────────
info "2/8  Installing system dependencies..."
if command -v apt-get &>/dev/null; then
    sudo apt-get install -y \
        libxcb-cursor0 libxcb-icccm4 libxcb-keysyms1 libxcb-randr0 \
        libxcb-render-util0 libxcb-shape0 libxcb-xinerama0 libxcb-xkb1 \
        libxkbcommon-x11-0 libgl1 libglib2.0-0 libnss3 libnspr4 \
        libatk1.0-0 libatk-bridge2.0-0 libcups2 libdrm2 libxcomposite1 \
        libxdamage1 libxfixes3 libxrandr2 libgbm1 libpango-1.0-0 \
        libcairo2 libasound2 libfuse2 patchelf 2>/dev/null || true
fi
ok "System deps ready."

# ── 3. Python venv + pip packages ────────────────────────────
info "3/8  Creating virtual environment..."
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip --quiet
pip install PyQt6 playwright pyinstaller --quiet
ok "Python packages installed."

# ── 4. Playwright browsers ───────────────────────────────────
info "4/8  Installing Playwright Chromium..."
playwright install chromium
playwright install-deps chromium 2>/dev/null || true
ok "Chromium ready."

# ── 5. PyInstaller build ─────────────────────────────────────
info "5/8  Building binary with PyInstaller..."
pyinstaller \
    --noconfirm \
    --clean \
    --windowed \
    --name "${APP_NAME}" \
    --collect-all "playwright" \
    --collect-all "PyQt6" \
    --hidden-import "playwright.sync_api" \
    playwright_app.py

ok "Binary built at dist/${APP_NAME}/"

# ── 6. Create .desktop file ──────────────────────────────────
info "6/8  Creating .desktop file..."
mkdir -p "dist/${APP_NAME}"
cat > "dist/${APP_NAME}/${APP_NAME}.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=${APP_NAME}
Comment=Playwright Browser Automation GUI
Exec=${APP_NAME}
Icon=${APP_NAME}
Terminal=false
Categories=Utility;Network;
Keywords=playwright;browser;automation;
EOF
ok ".desktop file created."

# ── 7. Build AppImage ─────────────────────────────────────────
info "7/8  Building AppImage..."
APPIMAGETOOL_URL="https://github.com/AppImage/AppImageKit/releases/download/continuous/appimagetool-x86_64.AppImage"

if ! command -v appimagetool &>/dev/null; then
    if [ -f "appimagetool.AppImage" ]; then
        TOOL="./appimagetool.AppImage"
    else
        wn "appimagetool not found. Skipping AppImage (needs internet)."
        wn "Download: ${APPIMAGETOOL_URL}"
        TOOL=""
    fi
else
    TOOL="appimagetool"
fi

if [ -n "${TOOL}" ]; then
    # AppImage directory structure
    APPDIR="AppDir"
    rm -rf "${APPDIR}"
    mkdir -p "${APPDIR}/usr/bin" "${APPDIR}/usr/share/applications"

    # Copy binary
    cp -r "dist/${APP_NAME}/." "${APPDIR}/usr/bin/"

    # AppRun
    cat > "${APPDIR}/AppRun" <<'APPRUN'
#!/bin/bash
HERE="$(dirname "$(readlink -f "${0}")")"
export PATH="${HERE}/usr/bin:${PATH}"
export LD_LIBRARY_PATH="${HERE}/usr/lib:${LD_LIBRARY_PATH:-}"
exec "${HERE}/usr/bin/PlaywrightApp" "$@"
APPRUN
    chmod +x "${APPDIR}/AppRun"

    # Desktop + icon
    cp "${APPDIR}/usr/bin/${APP_NAME}.desktop" "${APPDIR}/"
    # Placeholder icon
    python3 -c "
from pathlib import Path
Path('AppDir/PlaywrightApp.png').write_bytes(
    bytes.fromhex(
        '89504e470d0a1a0a0000000d4948445200000040000000400806000000aa6971'
        'de0000004e4944415478016362f8cf80010000000200013f003000'
    )
)
" 2>/dev/null || cp "${APPDIR}/usr/bin/PlaywrightApp.png" "${APPDIR}/" 2>/dev/null || true

    mkdir -p "appimage_output"
    ARCH=${ARCH} "${TOOL}" "${APPDIR}" "appimage_output/${APP_NAME}-${APP_VERSION}-${ARCH}.AppImage" 2>/dev/null
    chmod +x "appimage_output/${APP_NAME}-${APP_VERSION}-${ARCH}.AppImage" 2>/dev/null || true
    ok "AppImage → appimage_output/${APP_NAME}-${APP_VERSION}-${ARCH}.AppImage"
fi

# ── 8. Build .deb package ─────────────────────────────────────
info "8/8  Building .deb package..."

DEB_DIR="deb_build/${APP_NAME}_${APP_VERSION}_amd64"
rm -rf "${DEB_DIR}"
mkdir -p \
    "${DEB_DIR}/DEBIAN" \
    "${DEB_DIR}/opt/${APP_NAME}" \
    "${DEB_DIR}/usr/share/applications" \
    "${DEB_DIR}/usr/share/pixmaps" \
    "${DEB_DIR}/usr/local/bin"

# Copy app
cp -r "dist/${APP_NAME}/." "${DEB_DIR}/opt/${APP_NAME}/"

# Launcher wrapper
cat > "${DEB_DIR}/usr/local/bin/${APP_NAME,,}" <<EOF
#!/bin/bash
exec "/opt/${APP_NAME}/${APP_NAME}" "\$@"
EOF
chmod +x "${DEB_DIR}/usr/local/bin/${APP_NAME,,}"

# Desktop entry
cat > "${DEB_DIR}/usr/share/applications/${APP_NAME}.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=${APP_NAME}
Comment=Playwright Browser Automation GUI
Exec=/opt/${APP_NAME}/${APP_NAME}
Icon=${APP_NAME}
Terminal=false
Categories=Utility;Network;
EOF

# Control file
INSTALLED_SIZE=$(du -sk "${DEB_DIR}/opt" | cut -f1)
cat > "${DEB_DIR}/DEBIAN/control" <<EOF
Package: playwright-app
Version: ${APP_VERSION}
Architecture: amd64
Maintainer: PlaywrightApp <noreply@example.com>
Installed-Size: ${INSTALLED_SIZE}
Depends: libxcb1, libxcb-cursor0, libgl1, libnss3, libasound2
Section: utils
Priority: optional
Homepage: https://github.com/your-repo/playwright-app
Description: PlaywrightApp - Browser Automation GUI
 A PyQt6 desktop application that uses Playwright to automate
 Chromium, with user accounts, forms management, and screenshot capture.
EOF

# Post-install: register desktop entry
cat > "${DEB_DIR}/DEBIAN/postinst" <<'EOF'
#!/bin/bash
set -e
update-desktop-database /usr/share/applications 2>/dev/null || true
gtk-update-icon-cache /usr/share/icons/hicolor 2>/dev/null || true
exit 0
EOF
chmod +x "${DEB_DIR}/DEBIAN/postinst"

if command -v dpkg-deb &>/dev/null; then
    mkdir -p "deb_output"
    dpkg-deb --build "${DEB_DIR}" "deb_output/${APP_NAME}_${APP_VERSION}_amd64.deb"
    ok ".deb → deb_output/${APP_NAME}_${APP_VERSION}_amd64.deb"
else
    wn "dpkg-deb not found. Skipping .deb (install dpkg-dev)."
fi

deactivate 2>/dev/null || true

echo ""
echo "  ==========================================="
echo "   Build complete!"
echo "  ==========================================="
echo ""
echo "  Portable dir : dist/${APP_NAME}/"
echo "  AppImage     : appimage_output/${APP_NAME}-${APP_VERSION}-${ARCH}.AppImage"
echo "  .deb package : deb_output/${APP_NAME}_${APP_VERSION}_amd64.deb"
echo ""
echo "  Install .deb : sudo dpkg -i deb_output/${APP_NAME}_${APP_VERSION}_amd64.deb"
echo ""
