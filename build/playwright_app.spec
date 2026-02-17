# playwright_app.spec
# Run with: pyinstaller playwright_app.spec

import sys
from pathlib import Path
import playwright

block_cipher = None

PW_PATH = Path(playwright.__file__).parent

a = Analysis(
    ['playwright_app.py'],
    pathex=['.'],
    binaries=[],
    datas=[
        # Bundle ALL playwright package files
        (str(PW_PATH), 'playwright'),
        # Assets folder
        ('assets', 'assets'),
    ],
    hiddenimports=[
        'playwright.sync_api',
        'playwright._impl._sync_base',
        'playwright._impl._api_types',
        'playwright._impl._browser',
        'playwright._impl._browser_context',
        'playwright._impl._page',
        'playwright._impl._locator',
        'playwright._impl._element_handle',
        'PyQt6.QtWidgets',
        'PyQt6.QtCore',
        'PyQt6.QtGui',
        'PyQt6.sip',
        'sqlite3',
        'hashlib',
        'json',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'matplotlib', 'numpy', 'pandas', 'scipy',
        'tkinter', 'wx', 'gi',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='PlaywrightApp',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,             # no black console window
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='assets/icon.ico' if sys.platform == 'win32' else None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='PlaywrightApp',
)
