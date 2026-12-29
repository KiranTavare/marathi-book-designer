"""ui_fontchoice.py -- the font picker used on the pages and on the cover.

A plain list of family names, arrow keys to move, and the chosen name read out
together with a short description of what the face looks like, so the font can
be chosen by ear rather than by name alone. Every family says which languages
it sets.
"""

from __future__ import annotations

import wx

import fonts


def _announce(win, text: str) -> None:
    """Speak through the frame, whichever panel the picker sits on."""
    widget = win
    while widget is not None and not hasattr(widget, "announce"):
        widget = widget.GetParent()
    if widget is not None:
        try:
            widget.announce(text)
        except Exception:
            pass


class FontChoice(wx.Choice):
    """A named family list that speaks the name and the description."""

    def __init__(self, parent, label: str, on_pick=None, inherit_label: str = ""):
        self._keys = fonts.keys()
        choices = [fonts.family_name(k) for k in self._keys]
        self._inherit = inherit_label
        if inherit_label:
            choices = [inherit_label] + choices
        super().__init__(parent, choices=choices)
        self._on_pick = on_pick
        self.SetName(label)
        self.SetToolTip("Arrow up and down to hear each font described")
        self.Bind(wx.EVT_CHOICE, self._changed)

    # -- value ---------------------------------------------------------------
    def key(self) -> str:
        index = self.GetSelection()
        offset = 1 if self._inherit else 0
        if index < offset:
            return ""
        index -= offset
        if index >= len(self._keys):
            return ""
        return self._keys[index]

    def set_key(self, key: str) -> None:
        offset = 1 if self._inherit else 0
        if key in self._keys:
            self.SetSelection(self._keys.index(key) + offset)
        else:
            self.SetSelection(0)

    def speak(self) -> None:
        key = self.key()
        if not key:
            _announce(self, "This text uses the cover's own font.")
        else:
            _announce(self, fonts.describe_choice(key))

    # -- events --------------------------------------------------------------
    def _changed(self, event) -> None:
        self.speak()
        if self._on_pick is not None:
            self._on_pick(self.key())
