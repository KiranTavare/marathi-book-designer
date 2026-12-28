"""
ui_details.py -- the Book details page.

These are the words that appear on the title page, the copyright page and the
cover, so they live in one place and both modules read them from here.
"""

from __future__ import annotations

import wx
from wx.lib.scrolledpanel import ScrolledPanel

import a11y

FIELDS = [
    ("title", "Book title", False),
    ("subtitle", "Subtitle", False),
    ("author", "Author name", False),
    ("publisher", "Publisher", False),
    ("place", "Place of publication", False),
    ("year", "Year", False),
    ("isbn", "ISBN", False),
    ("price", "Price, as it should print on the cover", False),
    ("blurb", "Text for the back cover", True),
    ("author_bio", "About the author, for the back cover", True),
    ("copyright_text", "Copyright page text (leave empty to build it "
                       "from the fields above)", True),
]


class DetailsPanel(ScrolledPanel):
    """Book details, one labelled field per line."""

    def __init__(self, parent, frame):
        super().__init__(parent)
        self.frame = frame
        self._loading = False
        self.controls: dict[str, wx.Window] = {}

        outer = wx.BoxSizer(wx.VERTICAL)
        intro = wx.StaticText(
            self, label="These details fill the title page, the copyright page "
                        "and the cover. Every change is saved with the project.")
        intro.Wrap(700)
        outer.Add(intro, 0, wx.ALL, 10)

        for name, label, multiline in FIELDS:
            outer.Add(wx.StaticText(self, label=label), 0,
                      wx.LEFT | wx.RIGHT | wx.TOP, 10)
            if multiline:
                control = wx.TextCtrl(
                    self, style=wx.TE_MULTILINE | wx.TE_RICH2,
                    size=(-1, 110))
            else:
                control = wx.TextCtrl(self)
            control.SetName(label)
            control.Bind(wx.EVT_TEXT, self._on_edit)
            self.controls[name] = control
            outer.Add(control, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)

        self.SetSizer(outer)
        self.SetupScrolling()
        a11y.name_inner_fields(self)
        self.load()

    def load(self) -> None:
        self._loading = True
        details = self.frame.project.details
        for name, control in self.controls.items():
            control.SetValue(getattr(details, name, ""))
        self._loading = False

    def _on_edit(self, event) -> None:
        if self._loading:
            return
        details = self.frame.project.details
        for name, control in self.controls.items():
            setattr(details, name, control.GetValue())
        self.frame.mark_dirty()
