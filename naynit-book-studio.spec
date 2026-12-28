# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller build: one file, no console window.

    python -m pip install pyinstaller
    python -m PyInstaller --noconfirm naynit-book-studio.spec

The result is dist/Naynit Book Studio.exe. The fonts in assets/fonts are
carried inside the .exe, because they are what makes Devanagari print correctly
on a machine that has no Marathi fonts installed.

This spec is written for PyInstaller 6 and newer (the version the Windows build
installs). On PyInstaller 5 the same file works, because the cipher argument
was optional there too.
"""

import glob

a = Analysis(
    ['main.py'],
    pathex=[],
    # WeasyPrint opens Pango, HarfBuzz and Fontconfig with dlopen, so
    # PyInstaller cannot find them by following imports. tools/collect_dlls.py
    # copies them (and everything they need) into dlls/ first, and they travel
    # inside the .exe from there.
    binaries=[(path, '.') for path in sorted(glob.glob('dlls/*.dll'))],
    datas=[('assets/fonts', 'assets/fonts')],
    # WeasyPrint loads Pango, Cairo and HarfBuzz from DLLs that pip does not
    # install; on Windows they come from the MSYS2 GTK runtime. The build
    # workflow puts them next to the exe (see README, "Building the .exe").
    hiddenimports=[
        'weasyprint', 'weasyprint.text.ffi', 'pydyf', 'tinyhtml5', 'tinycss2',
        'cssselect2', 'pyphen', 'fontTools',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=['weasyprint_runtime_hook.py'],
    excludes=[
        'numpy', 'scipy', 'matplotlib', 'pandas',
        'tkinter', 'PyQt5', 'PyQt6', 'PySide2', 'PySide6', 'uharfbuzz',
        'test', 'unittest', 'pydoc',
    ],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='Naynit Book Studio',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
