"""
ui_dialogs.py -- the dialogs: colours, contrast, cover summary, shortcuts,
sections and cover elements.

Every dialog here is built for a keyboard and a screen reader: each control has
a visible label, the tab order follows the reading order, Enter presses the
default button and Escape cancels.
"""

from __future__ import annotations

from typing import Optional

import wx

import a11y
import colors as col
import project as proj


def _row(grid: wx.FlexGridSizer, parent, label: str, control: wx.Window,
         help_text: str = "") -> wx.Window:
    """One labelled row: a static text label, then the control."""
    text = wx.StaticText(parent, label=label)
    if help_text:
        text.SetToolTip(help_text)
    control.SetName(label)
    grid.Add(text, 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 4)
    grid.Add(control, 1, wx.EXPAND | wx.ALL, 4)
    return control


class ColourDialog(wx.Dialog):
    """Choose a print colour: a named ink from the palette, or custom CMYK."""

    def __init__(self, parent, initial=None, title="Choose a colour"):
        super().__init__(parent, title=title)
        self._colour = dict(initial or col.make_color("Black"))
        panel = wx.Panel(self)
        outer = wx.BoxSizer(wx.VERTICAL)

        outer.Add(wx.StaticText(panel, label="Named print colours"), 0,
                  wx.ALL, 6)
        self.palette = wx.ListBox(
            panel, choices=[ink.describe() for ink in col.PALETTE],
            style=wx.LB_SINGLE)
        self.palette.SetName("Named print colours")
        outer.Add(self.palette, 1, wx.EXPAND | wx.ALL, 6)

        grid = wx.FlexGridSizer(cols=2, vgap=2, hgap=6)
        grid.AddGrowableCol(1, 1)
        self.spins = {}
        for channel, label in (("c", "Cyan percent"), ("m", "Magenta percent"),
                               ("y", "Yellow percent"), ("k", "Black percent")):
            spin = wx.SpinCtrlDouble(panel, min=0, max=100, inc=1, initial=0)
            spin.SetDigits(1)
            self.spins[channel] = _row(grid, panel, label, spin)
        outer.Add(grid, 0, wx.EXPAND | wx.ALL, 6)

        self.preview = wx.StaticText(panel, label="")
        self.preview.SetName("Colour description")
        outer.Add(self.preview, 0, wx.EXPAND | wx.ALL, 6)

        buttons = self.CreateButtonSizer(wx.OK | wx.CANCEL)
        if buttons:
            outer.Add(buttons, 0, wx.EXPAND | wx.ALL, 6)

        panel.SetSizer(outer)
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(panel, 1, wx.EXPAND)
        self.SetSizer(sizer)
        a11y.name_inner_fields(self)
        self.SetMinSize((520, 520))
        self.SetSize((540, 540))

        self.palette.Bind(wx.EVT_LISTBOX, self._on_palette)
        for spin in self.spins.values():
            spin.Bind(wx.EVT_SPINCTRLDOUBLE, self._on_custom)
        self._set_from_colour(self._colour)
        self.palette.SetFocus()

    # ------------------------------------------------------------------ state
    def _set_from_colour(self, colour: dict) -> None:
        c, m, y, k = col.as_cmyk(colour)
        for channel, value in zip("cmyk", (c, m, y, k)):
            self.spins[channel].SetValue(value)
        name = col.name_of(colour)
        for index, ink in enumerate(col.PALETTE):
            if ink.name == name:
                self.palette.SetSelection(index)
                break
        self._update_preview()

    def _update_preview(self) -> None:
        colour = self.get_colour()
        self.preview.SetLabel(col.describe(colour))
        self.Layout()

    def _on_palette(self, event) -> None:
        index = self.palette.GetSelection()
        if 0 <= index < len(col.PALETTE):
            ink = col.PALETTE[index]
            self._set_from_colour({"name": ink.name, "cmyk": list(ink.cmyk)})

    def _on_custom(self, event) -> None:
        self.palette.SetSelection(wx.NOT_FOUND)
        self._update_preview()

    def get_colour(self) -> dict:
        values = [self.spins[channel].GetValue() for channel in "cmyk"]
        colour = col.make_custom(*values)
        name = col.name_of(self._colour)
        for ink in col.PALETTE:
            if all(abs(a - b) < 0.01 for a, b in
                   zip(ink.cmyk, [float(v) for v in values])):
                return {"name": ink.name, "cmyk": [float(v) for v in values]}
        del name
        return colour


class ColourButton(wx.Button):
    """A button that shows a colour's name and CMYK values and opens the
    colour dialog when pressed."""

    def __init__(self, parent, colour: dict, on_change=None):
        super().__init__(parent, label=col.describe(colour))
        self.colour = dict(colour)
        self.on_change = on_change
        self.Bind(wx.EVT_BUTTON, self._choose)

    def _choose(self, event) -> None:
        dialog = ColourDialog(self.GetParent(), self.colour,
                              title="Choose a colour")
        if dialog.ShowModal() == wx.ID_OK:
            self.set_colour(dialog.get_colour(), notify=True)
        dialog.Destroy()

    def set_colour(self, colour: dict, notify: bool = False) -> None:
        self.colour = dict(colour)
        self.SetLabel(col.describe(colour))
        self.SetName("Colour: " + col.describe(colour))
        self.GetParent().Layout()
        if notify and self.on_change is not None:
            self.on_change(self.colour)


class ContrastDialog(wx.Dialog):
    """The built-in colour contrast checker."""

    def __init__(self, parent, text_colour=None, background_colour=None):
        super().__init__(parent, title="Colour contrast checker")
        self.text_colour = dict(text_colour or col.make_color("Black"))
        self.background_colour = dict(background_colour
                                      or col.make_color("White"))
        panel = wx.Panel(self)
        outer = wx.BoxSizer(wx.VERTICAL)

        outer.Add(wx.StaticText(
            panel,
            label="Compare the text colour with the colour behind it."), 0,
            wx.ALL, 8)

        self.text_button = ColourButton(panel, self.text_colour,
                                        self._on_colour_change)
        outer.Add(wx.StaticText(panel, label="Text colour"), 0, wx.LEFT, 8)
        outer.Add(self.text_button, 0, wx.EXPAND | wx.ALL, 8)

        self.background_button = ColourButton(panel, self.background_colour,
                                              self._on_colour_change)
        outer.Add(wx.StaticText(panel, label="Background colour"), 0, wx.LEFT, 8)
        outer.Add(self.background_button, 0, wx.EXPAND | wx.ALL, 8)

        check = wx.Button(panel, label="Check contrast")
        check.Bind(wx.EVT_BUTTON, lambda event: self.check())
        outer.Add(check, 0, wx.ALL, 8)

        self.result = wx.StaticText(panel, label="")
        self.result.SetName("Contrast result")
        outer.Add(self.result, 1, wx.EXPAND | wx.ALL, 8)

        buttons = self.CreateButtonSizer(wx.CLOSE)
        if buttons:
            outer.Add(buttons, 0, wx.EXPAND | wx.ALL, 6)

        panel.SetSizer(outer)
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(panel, 1, wx.EXPAND)
        self.SetSizer(sizer)
        a11y.name_inner_fields(self)
        self.SetMinSize((560, 420))
        self.SetSize((600, 460))
        self.check()
        check.SetFocus()

    def _on_colour_change(self, colour: dict) -> None:
        self.check()

    def check(self) -> str:
        reading = col.readability(self.text_button.colour,
                                  self.background_button.colour)
        self.result.SetLabel(reading["description"])
        self.result.Wrap(500)
        self.Layout()
        return reading["description"]


class SummaryDialog(wx.Dialog):
    """Read cover summary: the whole cover in words."""

    def __init__(self, parent, text: str, title="Cover summary"):
        super().__init__(parent, title=title, size=(760, 620))
        outer = wx.BoxSizer(wx.VERTICAL)
        self.text = wx.TextCtrl(
            self, value=text,
            style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2)
        self.text.SetName("Cover summary text")
        outer.Add(self.text, 1, wx.EXPAND | wx.ALL, 8)
        buttons = self.CreateButtonSizer(wx.CLOSE)
        if buttons:
            outer.Add(buttons, 0, wx.EXPAND | wx.ALL, 6)
        self.SetSizer(outer)
        self.text.SetFocus()
        self.text.SetInsertionPoint(0)


class ShortcutsDialog(wx.Dialog):
    """The list of shortcut keys."""

    def __init__(self, parent, shortcuts: list[tuple[str, str]]):
        super().__init__(parent, title="Keyboard shortcuts", size=(620, 560))
        outer = wx.BoxSizer(wx.VERTICAL)
        text = "\n".join(f"{keys}    {action}" for keys, action in shortcuts)
        self.text = wx.TextCtrl(
            self, value=text,
            style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2)
        self.text.SetName("Keyboard shortcuts")
        outer.Add(self.text, 1, wx.EXPAND | wx.ALL, 8)
        buttons = self.CreateButtonSizer(wx.CLOSE)
        if buttons:
            outer.Add(buttons, 0, wx.EXPAND | wx.ALL, 6)
        self.SetSizer(outer)
        self.text.SetFocus()
        self.text.SetInsertionPoint(0)


class SectionDialog(wx.Dialog):
    """Add or edit one part of the book."""

    def __init__(self, parent, section: Optional[proj.Section] = None):
        super().__init__(parent, title="Book section")
        self.section = section or proj.Section(kind="chapter")
        panel = wx.Panel(self)
        outer = wx.BoxSizer(wx.VERTICAL)
        grid = wx.FlexGridSizer(cols=2, vgap=4, hgap=8)
        grid.AddGrowableCol(1, 1)

        self.kind = wx.Choice(
            panel, choices=[proj.SECTION_LABELS[k] for k in proj.SECTION_KINDS])
        _row(grid, panel, "Type of section", self.kind)
        outer.Add(grid, 0, wx.EXPAND | wx.ALL, 8)

        outer.Add(wx.StaticText(panel, label="Heading"), 0, wx.LEFT, 8)
        self.heading = wx.TextCtrl(panel, value=self.section.heading)
        self.heading.SetName("Heading")
        outer.Add(self.heading, 0, wx.EXPAND | wx.ALL, 8)

        outer.Add(wx.StaticText(panel, label="Text of the section"), 0,
                  wx.LEFT, 8)
        self.body = wx.TextCtrl(
            panel, value=self.section.body,
            style=wx.TE_MULTILINE | wx.TE_RICH2, size=(-1, 260))
        self.body.SetName("Text of the section")
        outer.Add(self.body, 1, wx.EXPAND | wx.ALL, 8)

        self.start_odd = wx.CheckBox(
            panel, label="Start on a right hand page")
        self.start_odd.SetValue(self.section.start_on_odd_page)
        outer.Add(self.start_odd, 0, wx.ALL, 8)

        self.in_toc = wx.CheckBox(
            panel, label="List this section in the contents page")
        self.in_toc.SetValue(self.section.include_in_toc)
        outer.Add(self.in_toc, 0, wx.ALL, 8)

        buttons = self.CreateButtonSizer(wx.OK | wx.CANCEL)
        if buttons:
            outer.Add(buttons, 0, wx.EXPAND | wx.ALL, 6)

        panel.SetSizer(outer)
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(panel, 1, wx.EXPAND)
        self.SetSizer(sizer)
        a11y.name_inner_fields(self)
        self.SetMinSize((680, 600))
        self.SetSize((700, 620))
        self._load()

    def _load(self) -> None:
        try:
            index = proj.SECTION_KINDS.index(self.section.kind)
        except ValueError:
            index = proj.SECTION_KINDS.index("chapter")
        self.kind.SetSelection(index)
        self.kind.SetFocus()

    def get_section(self) -> proj.Section:
        kind = proj.SECTION_KINDS[max(0, self.kind.GetSelection())]
        return proj.Section(
            kind=kind,
            heading=self.heading.GetValue().strip(),
            body=self.body.GetValue(),
            start_on_odd_page=self.start_odd.GetValue(),
            include_in_toc=self.in_toc.GetValue())


class ElementDialog(wx.Dialog):
    """Add or edit one piece of the cover."""

    def __init__(self, parent, element: Optional[proj.CoverElement] = None,
                 geometry=None):
        super().__init__(parent, title="Cover element")
        self.element = element or proj.CoverElement(kind="text", label="New text")
        self.geometry = geometry
        panel = wx.Panel(self)
        outer = wx.BoxSizer(wx.VERTICAL)
        grid = wx.FlexGridSizer(cols=2, vgap=4, hgap=8)
        grid.AddGrowableCol(1, 1)

        self.label_field = wx.TextCtrl(panel, value=self.element.label)
        _row(grid, panel, "Name of this element", self.label_field)

        self.kind = wx.Choice(panel, choices=["Text", "Colour panel", "Picture", "Shape"])
        _row(grid, panel, "Type", self.kind)
        kinds = ["text", "panel", "image", "shape"]
        self.kind.SetSelection(kinds.index(self.element.kind)
                               if self.element.kind in kinds else 0)

        self.anchor = wx.Choice(
            panel, choices=["Front cover", "Back cover", "Spine", "Whole cover"])
        _row(grid, panel, "Sits on", self.anchor)
        anchors = ["front", "back", "spine", "canvas"]
        self.anchor.SetSelection(anchors.index(self.element.anchor)
                                 if self.element.anchor in anchors else 0)

        self.x = wx.SpinCtrlDouble(panel, min=-200, max=1000, inc=1,
                                   initial=self.element.x_mm)
        self.x.SetDigits(1)
        _row(grid, panel, "Distance from the left of its area, mm", self.x)

        self.y = wx.SpinCtrlDouble(panel, min=-200, max=1000, inc=1,
                                   initial=self.element.y_mm)
        self.y.SetDigits(1)
        _row(grid, panel, "Distance from the top of the cover, mm", self.y)

        self.width = wx.SpinCtrlDouble(panel, min=2, max=1000, inc=1,
                                       initial=self.element.w_mm)
        self.width.SetDigits(1)
        _row(grid, panel, "Width, mm", self.width)

        self.height = wx.SpinCtrlDouble(panel, min=2, max=1000, inc=1,
                                        initial=self.element.h_mm)
        self.height.SetDigits(1)
        _row(grid, panel, "Height, mm", self.height)

        self.font = wx.SpinCtrlDouble(panel, min=4, max=200, inc=0.5,
                                      initial=self.element.font_pt)
        self.font.SetDigits(1)
        _row(grid, panel, "Font size, points", self.font)

        self.bold = wx.CheckBox(panel, label="Bold")
        self.bold.SetValue(self.element.bold)
        _row(grid, panel, "Weight", self.bold)

        self.align = wx.Choice(panel, choices=["Left", "Centre", "Right"])
        _row(grid, panel, "Horizontal alignment", self.align)
        self.align.SetSelection({"left": 0, "right": 2}.get(
            self.element.align, 1))

        self.valign = wx.Choice(panel, choices=["Top", "Middle", "Bottom"])
        _row(grid, panel, "Vertical alignment", self.valign)
        self.valign.SetSelection({"top": 0, "bottom": 2}.get(
            self.element.valign, 1))

        outer.Add(grid, 0, wx.EXPAND | wx.ALL, 8)

        outer.Add(wx.StaticText(panel, label="Colour"), 0, wx.LEFT, 8)
        self.colour = ColourButton(panel, self.element.color)
        outer.Add(self.colour, 0, wx.EXPAND | wx.ALL, 8)

        outer.Add(wx.StaticText(panel, label="Text"), 0, wx.LEFT, 8)
        self.text = wx.TextCtrl(
            panel, value=self.element.text,
            style=wx.TE_MULTILINE | wx.TE_RICH2, size=(-1, 120))
        self.text.SetName("Text")
        outer.Add(self.text, 1, wx.EXPAND | wx.ALL, 8)

        buttons = self.CreateButtonSizer(wx.OK | wx.CANCEL)
        if buttons:
            outer.Add(buttons, 0, wx.EXPAND | wx.ALL, 6)

        panel.SetSizer(outer)
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(panel, 1, wx.EXPAND)
        self.SetSizer(sizer)
        a11y.name_inner_fields(self)
        self.SetMinSize((600, 620))
        self.SetSize((620, 640))
        self.label_field.SetFocus()

    def get_element(self) -> proj.CoverElement:
        kinds = ["text", "panel", "image"]
        anchors = ["front", "back", "spine", "canvas"]
        element = proj.CoverElement(
            kind=kinds[max(0, self.kind.GetSelection())],
            label=self.label_field.GetValue().strip(),
            anchor=anchors[max(0, self.anchor.GetSelection())],
            text=self.text.GetValue(),
            x_mm=self.x.GetValue(),
            y_mm=self.y.GetValue(),
            w_mm=self.width.GetValue(),
            h_mm=self.height.GetValue(),
            font_pt=self.font.GetValue(),
            bold=self.bold.GetValue(),
            color=self.colour.colour,
            align=["left", "center", "right"][max(0, self.align.GetSelection())],
            valign=["top", "middle", "bottom"][max(0, self.valign.GetSelection())],
            visible=self.element.visible,
        )
        return element


class LibraryDialog(wx.Dialog):
    """The books the program keeps: open one, start a new one, rename, delete.

    This is the first thing he meets when the program starts, because the books
    live inside it now. Everything here works from the keyboard: the list takes
    the focus, Enter opens the chosen book, and every button has its own label
    and its own Alt letter through wxWidgets' button sizer behaviour.
    """

    def __init__(self, parent, store, current_id: str = ""):
        super().__init__(parent, title="Your books")
        self.store = store
        self.chosen_id = ""
        self.wants_new = False
        self.wants_import = False

        panel = wx.Panel(self)
        outer = wx.BoxSizer(wx.VERTICAL)

        heading = wx.StaticText(
            panel,
            label="Your books. Choose one and press Enter to open it.")
        heading.SetName("Your books")
        outer.Add(heading, 0, wx.EXPAND | wx.ALL, 8)

        self.list = wx.ListBox(panel, style=wx.LB_SINGLE | wx.LB_NEEDED_SB)
        self.list.SetName("Your books, the list")
        outer.Add(self.list, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)

        self.detail = wx.TextCtrl(
            panel, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2,
            size=(-1, 110))
        self.detail.SetName("Details of the chosen book")
        outer.Add(self.detail, 0, wx.EXPAND | wx.ALL, 8)

        buttons = wx.BoxSizer(wx.HORIZONTAL)
        self.open_button = wx.Button(panel, wx.ID_OPEN, "Open")
        self.new_button = wx.Button(panel, wx.NewIdRef(), "New book")
        self.rename_button = wx.Button(panel, wx.NewIdRef(), "Rename...")
        self.delete_button = wx.Button(panel, wx.NewIdRef(), "Delete...")
        self.import_button = wx.Button(panel, wx.NewIdRef(),
                                       "Open a book from a file...")
        self.close_button = wx.Button(panel, wx.ID_CANCEL, "Close")
        for button in (self.open_button, self.new_button, self.rename_button,
                       self.delete_button, self.import_button,
                       self.close_button):
            buttons.Add(button, 0, wx.ALL, 6)
        outer.Add(buttons, 0, wx.ALIGN_RIGHT | wx.ALL, 4)

        panel.SetSizer(outer)
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(panel, 1, wx.EXPAND)
        self.SetSizer(sizer)
        a11y.name_inner_fields(self)
        self.SetMinSize((700, 520))
        self.SetSize((720, 540))

        self.list.Bind(wx.EVT_LISTBOX, self._on_select)
        self.list.Bind(wx.EVT_LISTBOX_DCLICK, lambda event: self._open())
        self.open_button.Bind(wx.EVT_BUTTON, lambda event: self._open())
        self.new_button.Bind(wx.EVT_BUTTON, lambda event: self._new())
        self.rename_button.Bind(wx.EVT_BUTTON, lambda event: self._rename())
        self.delete_button.Bind(wx.EVT_BUTTON, lambda event: self._delete())
        self.import_button.Bind(wx.EVT_BUTTON, lambda event: self._import())
        self.close_button.Bind(wx.EVT_BUTTON,
                               lambda event: self.EndModal(wx.ID_CANCEL))

        self.entries = []
        self._fill(current_id)

    # -- filling -----------------------------------------------------------
    def _fill(self, select_id: str = "") -> None:
        self.entries = self.store.list()
        self.list.Set([entry.spoken() for entry in self.entries])
        index = 0
        for position, entry in enumerate(self.entries):
            if select_id and entry.book_id == select_id:
                index = position
                break
        if self.entries:
            self.list.SetSelection(index)
            self._on_select(None)
        else:
            self.detail.SetValue("No books yet. Press New book to start one.")
        self.open_button.Enable(bool(self.entries))
        self.rename_button.Enable(bool(self.entries))
        self.delete_button.Enable(bool(self.entries))

    def selected_entry(self):
        index = self.list.GetSelection()
        if index < 0 or index >= len(self.entries):
            return None
        return self.entries[index]

    def _on_select(self, event) -> None:
        entry = self.selected_entry()
        if entry is None:
            return
        self.detail.SetValue(
            f"Name: {entry.name}\n"
            f"Title: {entry.title or 'not filled in yet'}\n"
            f"Author: {entry.author or 'not filled in yet'}\n"
            f"Pages: {entry.pages or 'not counted yet'}\n"
            f"Last saved: {entry.when()}")

    # -- actions -----------------------------------------------------------
    def _open(self) -> None:
        entry = self.selected_entry()
        if entry is None:
            return
        self.chosen_id = entry.book_id
        self.EndModal(wx.ID_OK)

    def _new(self) -> None:
        self.wants_new = True
        self.EndModal(wx.ID_OK)

    def _import(self) -> None:
        self.wants_import = True
        self.EndModal(wx.ID_OK)

    def _rename(self) -> None:
        entry = self.selected_entry()
        if entry is None:
            return
        dialog = wx.TextEntryDialog(
            self, "New name for this book", "Rename book", entry.name)
        if dialog.ShowModal() == wx.ID_OK:
            new_name = dialog.GetValue().strip()
            dialog.Destroy()
            if new_name:
                self.store.rename(entry.book_id, new_name)
                self._fill(entry.book_id)
            return
        dialog.Destroy()

    def _delete(self) -> None:
        entry = self.selected_entry()
        if entry is None:
            return
        answer = wx.MessageDialog(
            self,
            f"Delete the book \"{entry.name}\"?\n\n"
            "This removes it from the program for good. PDFs you have already "
            "exported are not touched.",
            "Delete book", wx.YES_NO | wx.NO_DEFAULT | wx.ICON_WARNING)
        reply = answer.ShowModal()
        answer.Destroy()
        if reply == wx.ID_YES:
            self.store.delete(entry.book_id)
            self._fill()
