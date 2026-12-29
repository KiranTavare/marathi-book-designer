"""
ui_interior.py -- the Book interior page.

Trim size, paper, margins, type and the list of sections, with a live readout of
the spine width so the number that goes to the press is never a surprise.
"""

from __future__ import annotations

import wx
from wx.lib.scrolledpanel import ScrolledPanel

import calculations as calc
import a11y
import colors as col
import interior_weasy
import project as proj
import ui_dialogs
import ui_fontchoice


class InteriorPanel(ScrolledPanel):
    """Everything about the inside of the book."""

    def __init__(self, parent, frame):
        super().__init__(parent)
        self.frame = frame
        self._loading = False

        outer = wx.BoxSizer(wx.VERTICAL)
        outer.Add(self._build_size_box(), 0, wx.EXPAND | wx.ALL, 8)
        outer.Add(self._build_margin_box(), 0, wx.EXPAND | wx.ALL, 8)
        outer.Add(self._build_type_box(), 0, wx.EXPAND | wx.ALL, 8)
        outer.Add(self._build_sections_box(), 1, wx.EXPAND | wx.ALL, 8)
        outer.Add(self._build_footer_box(), 0, wx.EXPAND | wx.ALL, 8)

        self.SetSizer(outer)
        self.SetupScrolling()
        a11y.name_inner_fields(self)
        self.load()

    # ------------------------------------------------------------------ boxes
    def _build_size_box(self) -> wx.Sizer:
        box = wx.StaticBoxSizer(wx.StaticBox(self, label="Size and paper"),
                                wx.VERTICAL)
        grid = wx.FlexGridSizer(cols=2, vgap=4, hgap=8)
        grid.AddGrowableCol(1, 1)

        self.trim = wx.Choice(self, choices=calc.TRIM_ORDER)
        self.trim.SetName("Trim size")
        grid.Add(wx.StaticText(self, label="Trim size"), 0,
                 wx.ALIGN_CENTER_VERTICAL)
        grid.Add(self.trim, 1, wx.EXPAND)
        self.trim.Bind(wx.EVT_CHOICE, self._on_trim)

        self.custom_w = wx.SpinCtrlDouble(self, min=80, max=400, inc=1,
                                          initial=148)
        self.custom_w.SetDigits(1)
        self.custom_w.SetName("Custom width in millimetres")
        grid.Add(wx.StaticText(self, label="Custom width, mm"), 0,
                 wx.ALIGN_CENTER_VERTICAL)
        grid.Add(self.custom_w, 1, wx.EXPAND)
        self.custom_w.Bind(wx.EVT_SPINCTRLDOUBLE, self._on_custom_size)

        self.custom_h = wx.SpinCtrlDouble(self, min=80, max=400, inc=1,
                                          initial=210)
        self.custom_h.SetDigits(1)
        self.custom_h.SetName("Custom height in millimetres")
        grid.Add(wx.StaticText(self, label="Custom height, mm"), 0,
                 wx.ALIGN_CENTER_VERTICAL)
        grid.Add(self.custom_h, 1, wx.EXPAND)
        self.custom_h.Bind(wx.EVT_SPINCTRLDOUBLE, self._on_custom_size)

        self.paper = wx.Choice(self, choices=calc.PAPER_ORDER)
        self.paper.SetName("Paper")
        grid.Add(wx.StaticText(self, label="Paper"), 0,
                 wx.ALIGN_CENTER_VERTICAL)
        grid.Add(self.paper, 1, wx.EXPAND)
        self.paper.Bind(wx.EVT_CHOICE, self._on_paper)

        self.gsm = wx.SpinCtrl(self, min=calc.GSM_MIN, max=calc.GSM_MAX,
                               initial=80)
        self.gsm.SetName("Paper weight in gsm")
        grid.Add(wx.StaticText(self, label="Paper weight, gsm"), 0,
                 wx.ALIGN_CENTER_VERTICAL)
        grid.Add(self.gsm, 1, wx.EXPAND)
        self.gsm.Bind(wx.EVT_SPINCTRL, self._on_gsm)

        box.Add(grid, 0, wx.EXPAND | wx.ALL, 6)

        self.spine_label = wx.StaticText(self, label="")
        self.spine_label.SetName("Spine width")
        box.Add(self.spine_label, 0, wx.EXPAND | wx.ALL, 6)
        return box

    def _build_margin_box(self) -> wx.Sizer:
        box = wx.StaticBoxSizer(wx.StaticBox(self, label="Margins"), wx.VERTICAL)
        grid = wx.FlexGridSizer(cols=2, vgap=4, hgap=8)
        grid.AddGrowableCol(1, 1)
        self.margins = {}
        for name, label in (
                ("top_margin_mm", "Top margin, mm"),
                ("bottom_margin_mm", "Bottom margin, mm"),
                ("outer_margin_mm", "Outer margin, mm"),
                ("gutter_extra_mm", "Extra gutter for the binding, mm")):
            spin = wx.SpinCtrlDouble(self, min=0, max=60, inc=1, initial=15)
            spin.SetDigits(1)
            spin.SetName(label)
            spin.Bind(wx.EVT_SPINCTRLDOUBLE, self._on_margins)
            self.margins[name] = spin
            grid.Add(wx.StaticText(self, label=label), 0,
                     wx.ALIGN_CENTER_VERTICAL)
            grid.Add(spin, 1, wx.EXPAND)
        box.Add(grid, 0, wx.EXPAND | wx.ALL, 6)
        note = wx.StaticText(
            self, label="The gutter is added to the outer margin, so the inner "
                        "margin is wider and the text block stays the same "
                        "width on both sides of the spread.")
        note.Wrap(660)
        box.Add(note, 0, wx.ALL, 6)
        return box

    def _build_type_box(self) -> wx.Sizer:
        box = wx.StaticBoxSizer(wx.StaticBox(self, label="Type"),
                                wx.VERTICAL)
        grid = wx.FlexGridSizer(cols=2, vgap=4, hgap=8)
        grid.AddGrowableCol(1, 1)

        self.body_font = ui_fontchoice.FontChoice(
            self, "Body font", self._on_font_pick)
        grid.Add(wx.StaticText(self, label="Body font"), 0,
                 wx.ALIGN_CENTER_VERTICAL)
        grid.Add(self.body_font, 1, wx.EXPAND)

        self.heading_font = ui_fontchoice.FontChoice(
            self, "Chapter heading font", self._on_font_pick)
        grid.Add(wx.StaticText(self, label="Chapter heading font"), 0,
                 wx.ALIGN_CENTER_VERTICAL)
        grid.Add(self.heading_font, 1, wx.EXPAND)

        self.body_size = wx.SpinCtrlDouble(self, min=6, max=24, inc=0.5,
                                           initial=11)
        self.body_size.SetDigits(1)
        self.body_size.SetName("Body text size in points")
        grid.Add(wx.StaticText(self, label="Body size, points"), 0,
                 wx.ALIGN_CENTER_VERTICAL)
        grid.Add(self.body_size, 1, wx.EXPAND)
        self.body_size.Bind(wx.EVT_SPINCTRLDOUBLE, self._on_type)

        self.leading = wx.SpinCtrlDouble(self, min=8, max=40, inc=0.5,
                                         initial=17)
        self.leading.SetDigits(1)
        self.leading.SetName("Line spacing in points")
        grid.Add(wx.StaticText(self, label="Line spacing, points"), 0,
                 wx.ALIGN_CENTER_VERTICAL)
        grid.Add(self.leading, 1, wx.EXPAND)
        self.leading.Bind(wx.EVT_SPINCTRLDOUBLE, self._on_type)

        self.heading_size = wx.SpinCtrlDouble(self, min=8, max=48, inc=1,
                                              initial=18)
        self.heading_size.SetDigits(1)
        self.heading_size.SetName("Chapter heading size in points")
        grid.Add(wx.StaticText(self, label="Chapter heading size, points"), 0,
                 wx.ALIGN_CENTER_VERTICAL)
        grid.Add(self.heading_size, 1, wx.EXPAND)
        self.heading_size.Bind(wx.EVT_SPINCTRLDOUBLE, self._on_type)

        grid.Add(wx.StaticText(self, label="Text colour"), 0,
                 wx.ALIGN_CENTER_VERTICAL)
        self.text_colour = ui_dialogs.ColourButton(
            self, col.make_color("Black"), self._on_colour)
        grid.Add(self.text_colour, 1, wx.EXPAND)

        box.Add(grid, 0, wx.EXPAND | wx.ALL, 6)

        self.show_numbers = wx.CheckBox(self, label="Print page numbers")
        self.show_numbers.Bind(wx.EVT_CHECKBOX, self._on_switches)
        box.Add(self.show_numbers, 0, wx.ALL, 6)

        place_row = wx.BoxSizer(wx.HORIZONTAL)
        place_row.Add(wx.StaticText(self, label="Where the page number sits"), 0,
                      wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 8)
        self.number_place = wx.Choice(
            self, choices=[label for _, label in proj.PAGE_NUMBER_PLACEMENTS])
        self.number_place.SetName("Where the page number sits")
        self.number_place.Bind(wx.EVT_CHOICE, self._on_placement)
        place_row.Add(self.number_place, 1, wx.EXPAND)
        box.Add(place_row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 6)

        self.front_numbers = wx.CheckBox(
            self, label="Number the front matter in roman numerals")
        self.front_numbers.Bind(wx.EVT_CHECKBOX, self._on_switches)
        box.Add(self.front_numbers, 0, wx.ALL, 6)

        self.odd_start = wx.CheckBox(
            self, label="Start every chapter on a right hand page")
        self.odd_start.Bind(wx.EVT_CHECKBOX, self._on_switches)
        box.Add(self.odd_start, 0, wx.ALL, 6)
        return box

    def _build_sections_box(self) -> wx.Sizer:
        box = wx.StaticBoxSizer(
            wx.StaticBox(self, label="Sections of the book"), wx.VERTICAL)
        self.sections = wx.ListBox(self, style=wx.LB_SINGLE, size=(-1, 190))
        self.sections.SetName("Sections of the book")
        self.sections.Bind(wx.EVT_LISTBOX_DCLICK, self._on_edit_section)
        box.Add(self.sections, 1, wx.EXPAND | wx.ALL, 6)

        row = wx.BoxSizer(wx.HORIZONTAL)
        for label, handler in (
                ("Add section", self._on_add_section),
                ("Edit section", self._on_edit_section),
                ("Delete section", self._on_delete_section),
                ("Move up", self._on_move_up),
                ("Move down", self._on_move_down)):
            button = wx.Button(self, label=label)
            button.Bind(wx.EVT_BUTTON, handler)
            row.Add(button, 0, wx.RIGHT, 6)
        box.Add(row, 0, wx.ALL, 6)
        return box

    def _build_footer_box(self) -> wx.Sizer:
        box = wx.StaticBoxSizer(wx.StaticBox(self, label="Pages and export"),
                                wx.VERTICAL)
        self.pages_label = wx.StaticText(self, label="")
        self.pages_label.SetName("Page count")
        box.Add(self.pages_label, 0, wx.ALL, 6)

        row = wx.BoxSizer(wx.HORIZONTAL)
        self.count_button = wx.Button(self, label="Count pages")
        self.count_button.Bind(wx.EVT_BUTTON, self._on_count)
        row.Add(self.count_button, 0, wx.RIGHT, 6)
        self.export_button = wx.Button(self, label="Export interior PDF...")
        self.export_button.Bind(wx.EVT_BUTTON, lambda event: self.frame.export_interior())
        row.Add(self.export_button, 0, wx.RIGHT, 6)
        box.Add(row, 0, wx.ALL, 6)
        return box

    # ------------------------------------------------------------------- load
    def load(self) -> None:
        self._loading = True
        interior = self.frame.project.interior
        if interior.trim_name in calc.TRIM_ORDER:
            self.trim.SetSelection(calc.TRIM_ORDER.index(interior.trim_name))
        else:
            self.trim.SetSelection(0)
        self.custom_w.SetValue(interior.custom_width_mm)
        self.custom_h.SetValue(interior.custom_height_mm)
        if interior.paper_name in calc.PAPER_ORDER:
            self.paper.SetSelection(calc.PAPER_ORDER.index(interior.paper_name))
        else:
            self.paper.SetSelection(0)
        self.gsm.SetValue(int(interior.gsm))
        for name, spin in self.margins.items():
            spin.SetValue(getattr(interior, name))
        self.body_font.set_key(interior.body_font)
        self.heading_font.set_key(interior.heading_font)
        self.body_size.SetValue(interior.body_size_pt)
        self.leading.SetValue(interior.leading_pt)
        self.heading_size.SetValue(interior.heading_size_pt)
        self.text_colour.set_colour(interior.text_color)
        self.show_numbers.SetValue(interior.show_page_numbers)
        self.number_place.SetSelection(
            proj.PAGE_NUMBER_KEYS.index(interior.page_number_placement)
            if interior.page_number_placement in proj.PAGE_NUMBER_KEYS else 0)
        self.number_place.Enable(interior.show_page_numbers)
        self.front_numbers.SetValue(interior.number_front_matter)
        self.odd_start.SetValue(interior.chapter_starts_on_odd_page)
        self._update_custom_enabled()
        self.refresh_sections()
        self.refresh_numbers()
        self._loading = False

    def refresh_sections(self, select: int | None = None) -> None:
        self.sections.Set([f"{index + 1}. {section.label()}"
                           for index, section in
                           enumerate(self.frame.project.sections)])
        if select is not None and 0 <= select < self.sections.GetCount():
            self.sections.SetSelection(select)

    def refresh_numbers(self) -> None:
        project = self.frame.project
        spine = project.spine_mm()
        trim_w, trim_h = project.trim_mm()
        self.spine_label.SetLabel(
            f"Trim {trim_w:.1f} by {trim_h:.1f} mm. Spine {spine:.2f} mm, "
            f"{project.spine_source()}.")
        pages = project.measured_pages
        if pages:
            self.pages_label.SetLabel(f"The book has {pages} pages.")
        else:
            self.pages_label.SetLabel(
                "Page count not known yet. Count the pages, or export the "
                "interior once, so the spine can be worked out.")
        self.Layout()

    # --------------------------------------------------------------- handlers
    def _update_custom_enabled(self) -> None:
        custom = self.trim.GetStringSelection() == "Custom"
        self.custom_w.Enable(custom)
        self.custom_h.Enable(custom)

    def _on_trim(self, event) -> None:
        interior = self.frame.project.interior
        interior.trim_name = self.trim.GetStringSelection()
        self._update_custom_enabled()
        width, height = interior.trim_mm()
        self.frame.mark_dirty()
        self.refresh_numbers()
        self.frame.refresh_cover()
        self.frame.announce(f"Trim size {interior.trim_name}: "
                            f"{width:.0f} by {height:.0f} millimetres.")

    def _on_custom_size(self, event) -> None:
        interior = self.frame.project.interior
        interior.custom_width_mm = self.custom_w.GetValue()
        interior.custom_height_mm = self.custom_h.GetValue()
        interior.trim_name = "Custom"
        self.trim.SetStringSelection("Custom")
        self.frame.mark_dirty()
        self.refresh_numbers()
        self.frame.refresh_cover()
        self.frame.announce(f"Custom trim size {interior.custom_width_mm:.1f} "
                            f"by {interior.custom_height_mm:.1f} millimetres.")

    def _on_paper(self, event) -> None:
        interior = self.frame.project.interior
        interior.paper_name = self.paper.GetStringSelection()
        self.frame.mark_dirty()
        self.refresh_numbers()
        paper = interior.paper()
        self.frame.refresh_cover()
        self.frame.announce(f"Paper {paper.name}. {paper.note} Spine "
                            f"{self.frame.project.spine_mm():.2f} millimetres.")

    def _on_gsm(self, event) -> None:
        interior = self.frame.project.interior
        interior.gsm = int(self.gsm.GetValue())
        self.frame.mark_dirty()
        self.refresh_numbers()
        self.frame.refresh_cover()
        self.frame.announce(f"Paper weight {interior.gsm} gsm. Spine "
                            f"{self.frame.project.spine_mm():.2f} millimetres.")

    def _on_margins(self, event) -> None:
        interior = self.frame.project.interior
        for name, spin in self.margins.items():
            setattr(interior, name, spin.GetValue())
        self.frame.mark_dirty()
        block = self.frame.project.text_block()
        self.frame.announce(
            f"Text block {block.width_mm:.1f} millimetres wide. Inner margin "
            f"{block.inner_mm:.1f}, outer {block.outer_mm:.1f}.")

    def _on_font_pick(self, key: str) -> None:
        interior = self.frame.project.interior
        interior.body_font = self.body_font.key()
        interior.heading_font = self.heading_font.key()
        self.frame.mark_dirty()

    def _on_type(self, event) -> None:
        interior = self.frame.project.interior
        interior.body_font = self.body_font.key()
        interior.heading_font = self.heading_font.key()
        interior.body_size_pt = self.body_size.GetValue()
        interior.leading_pt = self.leading.GetValue()
        interior.heading_size_pt = self.heading_size.GetValue()
        self.frame.mark_dirty()
        self.frame.announce(f"Body {interior.body_size_pt:g} points on "
                            f"{interior.leading_pt:g} points of line spacing.")

    def _on_colour(self, colour: dict) -> None:
        self.frame.project.interior.text_color = colour
        self.frame.mark_dirty()
        self.frame.announce("Text colour " + col.describe(colour))

    def _on_placement(self, event) -> None:
        interior = self.frame.project.interior
        index = self.number_place.GetSelection()
        if 0 <= index < len(proj.PAGE_NUMBER_KEYS):
            interior.page_number_placement = proj.PAGE_NUMBER_KEYS[index]
        self.frame.mark_dirty()
        self.frame.announce(
            "Page number " + proj.PAGE_NUMBER_LABELS.get(
                interior.page_number_placement, "").lower() + ".")

    def _on_switches(self, event) -> None:
        interior = self.frame.project.interior
        interior.show_page_numbers = self.show_numbers.GetValue()
        interior.number_front_matter = self.front_numbers.GetValue()
        interior.chapter_starts_on_odd_page = self.odd_start.GetValue()
        self.number_place.Enable(interior.show_page_numbers)
        self.frame.mark_dirty()
        if interior.show_page_numbers:
            self.frame.announce(
                "Page numbers on, " + proj.PAGE_NUMBER_LABELS.get(
                    interior.page_number_placement, "").lower() + ".")
        else:
            self.frame.announce("Page numbers off.")

    # --------------------------------------------------------------- sections
    def _selected_section(self) -> int:
        return self.sections.GetSelection()

    def _on_add_section(self, event) -> None:
        dialog = ui_dialogs.SectionDialog(self)
        if dialog.ShowModal() == wx.ID_OK:
            section = dialog.get_section()
            self.frame.project.sections.append(section)
            self.frame.mark_dirty()
            self.refresh_sections(len(self.frame.project.sections) - 1)
            self.frame.announce(f"Added {section.label()}.")
        dialog.Destroy()

    def _on_edit_section(self, event) -> None:
        index = self._selected_section()
        if index < 0:
            self.frame.announce("Choose a section first.")
            return
        section = self.frame.project.sections[index]
        dialog = ui_dialogs.SectionDialog(self, section)
        if dialog.ShowModal() == wx.ID_OK:
            self.frame.project.sections[index] = dialog.get_section()
            self.frame.mark_dirty()
            self.refresh_sections(index)
            self.frame.announce("Section saved: "
                                + self.frame.project.sections[index].label())
        dialog.Destroy()

    def _on_delete_section(self, event) -> None:
        index = self._selected_section()
        if index < 0:
            self.frame.announce("Choose a section first.")
            return
        section = self.frame.project.sections[index]
        answer = wx.MessageDialog(
            self, f"Delete {section.label()}?", "Delete section",
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION)
        if answer.ShowModal() == wx.ID_YES:
            del self.frame.project.sections[index]
            self.frame.mark_dirty()
            self.refresh_sections(max(0, index - 1))
            self.frame.announce(f"Deleted {section.label()}.")
        answer.Destroy()

    def _move(self, offset: int) -> None:
        index = self._selected_section()
        target = index + offset
        sections = self.frame.project.sections
        if index < 0 or not (0 <= target < len(sections)):
            return
        sections[index], sections[target] = sections[target], sections[index]
        self.frame.mark_dirty()
        self.refresh_sections(target)
        self.frame.announce(f"{sections[target].label()} is now number "
                            f"{target + 1} of {len(sections)}.")

    def _on_move_up(self, event) -> None:
        self._move(-1)

    def _on_move_down(self, event) -> None:
        self._move(1)

    # ---------------------------------------------------------------- counting
    def _on_count(self, event) -> None:
        project = self.frame.project
        self.frame.announce("Counting the pages, one moment.")
        wx.BeginBusyCursor()
        try:
            pages = interior_weasy.count_pages(project)
        finally:
            wx.EndBusyCursor()
        project.measured_pages = pages
        self.frame.mark_dirty()
        self.refresh_numbers()
        spine = project.spine_mm()
        self.frame.announce(
            f"The book has {pages} pages. Spine {spine:.2f} millimetres "
            f"on {project.interior.paper_name} {project.interior.gsm} gsm.",
            interrupt=True)
        self.frame.refresh_cover()
