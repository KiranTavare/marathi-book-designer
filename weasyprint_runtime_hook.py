"""Runtime hook: tell WeasyPrint where its Pango and Cairo DLLs are.

PyInstaller runs this before the program's own code, which matters because the
libraries have to be found before WeasyPrint imports them. In a one-file build
they are unpacked into sys._MEIPASS; in a one-folder build they sit beside the
exe. Either way this points WEASYPRINT_DLL_DIRECTORIES at the right place, and
if anything about it fails the program simply carries on and main.py tries the
same thing again.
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
        if not folder:
            continue
        names = os.listdir(folder)
        if any(name.lower().startswith("libpango-1.0") for name in names):
            os.environ.setdefault("WEASYPRINT_DLL_DIRECTORIES", folder)
            break
except Exception:
    pass
