"""
announce.py -- getting the app's feedback into the screen reader.

Three layers, in order of preference:

1. NVDA's controller client, if it is next to the program or installed with
   NVDA. That speaks the message straight into NVDA, which is the only way to
   make a status change be heard without stealing focus.
2. The window's status bar, which every screen reader can read on demand
   (NVDA: NVDA+End reads the status bar).
3. A dialog, used only for things that must not be missed, such as a finished
   export or an error.

Nothing here is required for the app to run: if the NVDA library is missing the
app simply uses the status bar and dialogs, which JAWS reads perfectly well.
"""

from __future__ import annotations

import ctypes
import os
import sys
from pathlib import Path

NVDA_DLL_NAMES = ["nvdaControllerClient64.dll", "nvdaControllerClient.dll"]


class Announcer:
    """Speaks through NVDA when possible, and always updates the status bar."""

    def __init__(self, status_callback=None):
        self.status_callback = status_callback
        self._nvda = None
        self._nvda_name = ""
        self._load_nvda()

    # ------------------------------------------------------------------ NVDA
    def _candidate_dirs(self) -> list[Path]:
        dirs: list[Path] = []
        if getattr(sys, "frozen", False):
            dirs.append(Path(sys.executable).parent)
            if hasattr(sys, "_MEIPASS"):
                dirs.append(Path(getattr(sys, "_MEIPASS")))
        else:
            dirs.append(Path(__file__).resolve().parent)
        program_files = os.environ.get("PROGRAMFILES", r"C:\Program Files")
        program_files_x86 = os.environ.get(
            "PROGRAMFILES(X86)", r"C:\Program Files (x86)")
        dirs.append(Path(program_files) / "NVDA")
        dirs.append(Path(program_files_x86) / "NVDA")
        system32 = os.environ.get("SYSTEMROOT", r"C:\Windows")
        dirs.append(Path(system32) / "System32")
        return dirs

    def _load_nvda(self) -> None:
        if not sys.platform.startswith("win"):
            return
        for folder in self._candidate_dirs():
            for name in NVDA_DLL_NAMES:
                path = folder / name
                if not path.exists():
                    continue
                try:
                    library = ctypes.windll.LoadLibrary(str(path))
                    library.nvdaController_testIfRunning.restype = ctypes.c_int
                    library.nvdaController_speakText.argtypes = [
                        ctypes.c_wchar_p]
                    library.nvdaController_cancelSpeech.argtypes = []
                    if library.nvdaController_testIfRunning() == 0:
                        self._nvda = library
                        self._nvda_name = str(path)
                        return
                except OSError:
                    continue

    @property
    def nvda_available(self) -> bool:
        return self._nvda is not None

    def backend_description(self) -> str:
        if self._nvda is not None:
            return f"NVDA, through {Path(self._nvda_name).name}"
        if sys.platform.startswith("win"):
            return ("the status bar only. NVDA was not running, or its "
                    "controller library is not installed")
        return "the status bar only"

    # --------------------------------------------------------------- speaking
    def speak(self, text: str, interrupt: bool = False) -> None:
        """Say something, and put it in the status bar either way."""
        text = (text or "").strip()
        if not text:
            return
        if self.status_callback is not None:
            try:
                self.status_callback(text)
            except Exception:
                pass
        if self._nvda is None:
            return
        try:
            if interrupt:
                self._nvda.nvdaController_cancelSpeech()
            self._nvda.nvdaController_speakText(text)
        except OSError:
            self._nvda = None

    def stop(self) -> None:
        if self._nvda is not None:
            try:
                self._nvda.nvdaController_cancelSpeech()
            except OSError:
                self._nvda = None
