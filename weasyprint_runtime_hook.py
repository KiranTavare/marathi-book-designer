"""Runtime hook: tell Windows where WeasyPrint's Pango DLLs are.

PyInstaller runs this before the program's own code, which matters because the
DLLs have to be findable before WeasyPrint imports them. In a one-file build
they are unpacked into sys._MEIPASS; in a one-folder build they sit beside the
exe. Either way this hands that folder to Windows with os.add_dll_directory,
which is what actually works: WeasyPrint skips its own version of this when it
detects a frozen program, so setting the environment variable alone is not
enough. If anything here fails the program carries on and main.py tries again.
"""

import os
import sys

try:
    candidates = []
    if hasattr(sys, "_MEIPASS"):
        candidates.append(sys._MEIPASS)
    if getattr(sys, "frozen", False):
        candidates.append(os.path.dirname(sys.executable))
    for folder in candidates:
        if not folder or not os.path.isdir(folder):
            continue
        names = os.listdir(folder)
        if not any(name.lower().startswith("libpango-1.0") for name in names):
            continue
        os.environ.setdefault("WEASYPRINT_DLL_DIRECTORIES", folder)
        if hasattr(os, "add_dll_directory"):
            os.add_dll_directory(folder)
        os.environ["PATH"] = folder + os.pathsep + os.environ.get("PATH", "")
        break
except Exception:
    pass
