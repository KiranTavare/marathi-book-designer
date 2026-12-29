"""
ui_cover.py -- the Cover page: spine, background, spine text, elements.

A cover is a list of elements (text, colour panels, pictures) placed in
millimetres on the full wrap. Everything can be done from the keyboard: choose
an element in the list, then use the numeric fields and the alignment buttons.
Nothing here needs a mouse or a drag.
"""

from __future__ import annotations

import wx
from wx.lib.scrolledpanel import ScrolledPanel

import calculations as calc
import fonts
import a11y
import colors as col
import image_ops
import project as proj
import ui_brush
import ui_dialogs
import ui_fontchoice

KINDS = {"text": "Text", "panel": "Colour panel", "image": "Picture",
         "shape": "Shape"}
ANCHORS = {"front": "Front cover", "back": "Back cover", "spine": "Spine",
           "canvas": "Whole cover"}


class CoverPanel(ScrolledPanel):
    """The full-wrap cover designer."""

    def __init__(self, parent, frame):
        super().__init__(parent)
        self.frame = frame
        self._loading = False

        outer = wx.BoxSizer(wx.VERTICAL)
        outer.Add(self._build_spine_box(), 0, wx.EXPAND | wx.ALL, 8)
        outer.Add(self._build_spine_text_box(), 0, wx.EXPAND | wx.ALL, 8)
        outer.Add(self._build_picture_box(), 0, wx.EXPAND | wx.ALL, 8)
        outer.Add(self._build_elements_box(), 1, wx.EXPAND | wx.ALL, 8)
        outer.Add(self._build_effects_box(), 0, wx.EXPAND | wx.ALL, 8)
        outer.Add(self._build_brush_box(), 0, wx.EXPAND | wx.ALL, 8)
        outer.Add(self._build_export_box(), 0, wx.EXPAND | wx.ALL, 8)

        self.SetSizer(outer)
        self.SetupScrolling()
        a11y.name_inner_fields(self)
        self.load()

    # ------------------------------------------------------------------ boxes
    def _build_spine_box(self) -> wx.Sizer:
        box = wx.StaticBoxSizer(wx.StaticBox(self, label="Spine and background"),
                                wx.VERTICAL)
        self.spine_label = wx.StaticText(self, label="")
        self.spine_label.SetName("Spine width")
        box.Add(self.spine_label, 0, wx.ALL, 6)

        self.use_override = wx.CheckBox(
            self, label="Use the spine width given by the press")
        self.use_override.Bind(wx.EVT_CHECKBOX, self._on_override_toggle)
        box.Add(self.use_override, 0, wx.ALL, 6)

        grid = wx.FlexGridSizer(cols=2, vgap=4, hgap=8)
        grid.AddGrowableCol(1, 1)
        self.spine_override = wx.SpinCtrlDouble(self, min=1, max=60, inc=0.1,
                                                initial=10)
        self.spine_override.SetDigits(2)
        self.spine_override.SetName("Spine width from the press, millimetres")
        self.spine_override.Bind(wx.EVT_SPINCTRLDOUBLE, self._on_override_value)
        grid.Add(wx.StaticText(self, label="Spine width from the press, mm"), 0,
                 wx.ALIGN_CENTER_VERTICAL)
        grid.Add(self.spine_override, 1, wx.EXPAND)

        self.bleed = wx.SpinCtrlDouble(self, min=0, max=10, inc=0.5, initial=3)
        self.bleed.SetDigits(1)
        self.bleed.SetName("Bleed in millimetres")
        self.bleed.Bind(wx.EVT_SPINCTRLDOUBLE, self._on_bleed)
        grid.Add(wx.StaticText(self, label="Bleed all round, mm"), 0,
                 wx.ALIGN_CENTER_VERTICAL)
        grid.Add(self.bleed, 1, wx.EXPAND)

        grid.Add(wx.StaticText(self, label="Background colour"), 0,
                 wx.ALIGN_CENTER_VERTICAL)
        self.background = ui_dialogs.ColourButton(
            self, col.make_color("Cream"), self._on_background)
        grid.Add(self.background, 1, wx.EXPAND)

        box.Add(grid, 0, wx.EXPAND | wx.ALL, 6)
        return box

    def _build_spine_text_box(self) -> wx.Sizer:
        box = wx.StaticBoxSizer(wx.StaticBox(self, label="Spine text"),
                                wx.VERTICAL)
        grid = wx.FlexGridSizer(cols=2, vgap=4, hgap=8)
        grid.AddGrowableCol(1, 1)

        self.spine_mode = wx.Choice(
            self, choices=[proj.SPINE_MODE_LABELS[mode]
                           for mode in proj.SPINE_MODES])
        self.spine_mode.SetName("Spine text")
        self.spine_mode.Bind(wx.EVT_CHOICE, self._on_spine_mode)
        grid.Add(wx.StaticText(self, label="Spine text"), 0,
                 wx.ALIGN_CENTER_VERTICAL)
        grid.Add(self.spine_mode, 1, wx.EXPAND)

        self.spine_title = wx.TextCtrl(self)
        self.spine_title.SetName("Spine title")
        self.spine_title.Bind(wx.EVT_TEXT, self._on_spine_text)
        grid.Add(wx.StaticText(self, label="Spine title"), 0,
                 wx.ALIGN_CENTER_VERTICAL)
        grid.Add(self.spine_title, 1, wx.EXPAND)

        self.spine_author = wx.TextCtrl(self)
        self.spine_author.SetName("Spine author")
        self.spine_author.Bind(wx.EVT_TEXT, self._on_spine_text)
        grid.Add(wx.StaticText(self, label="Spine author"), 0,
                 wx.ALIGN_CENTER_VERTICAL)
        grid.Add(self.spine_author, 1, wx.EXPAND)

        self.spine_size = wx.SpinCtrlDouble(self, min=5, max=36, inc=0.5,
                                            initial=12)
        self.spine_size.SetDigits(1)
        self.spine_size.SetName("Spine text size in points")
        self.spine_size.Bind(wx.EVT_SPINCTRLDOUBLE, self._on_spine_size)
        grid.Add(wx.StaticText(self, label="Spine text size, points"), 0,
                 wx.ALIGN_CENTER_VERTICAL)
        grid.Add(self.spine_size, 1, wx.EXPAND)

        self.spine_direction = wx.Choice(
            self, choices=["Read from the top down",
                           "Read from the bottom up"])
        self.spine_direction.SetName("Spine text direction")
        self.spine_direction.Bind(wx.EVT_CHOICE, self._on_spine_direction)
        grid.Add(wx.StaticText(self, label="Direction"), 0,
                 wx.ALIGN_CENTER_VERTICAL)
        grid.Add(self.spine_direction, 1, wx.EXPAND)

        grid.Add(wx.StaticText(self, label="Spine text colour"), 0,
                 wx.ALIGN_CENTER_VERTICAL)
        self.spine_colour = ui_dialogs.ColourButton(
            self, col.make_color("Black"), self._on_spine_colour)
        grid.Add(self.spine_colour, 1, wx.EXPAND)

        box.Add(grid, 0, wx.EXPAND | wx.ALL, 6)

        self.spine_check = wx.StaticText(self, label="")
        self.spine_check.SetName("Spine text check")
        box.Add(self.spine_check, 0, wx.ALL, 6)
        return box

    def _build_elements_box(self) -> wx.Sizer:
        box = wx.StaticBoxSizer(
            wx.StaticBox(self, label="Cover elements"), wx.VERTICAL)

        row = wx.BoxSizer(wx.HORIZONTAL)
        row.Add(wx.StaticText(self, label="Layout preset"), 0,
                wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 6)
        self.preset = wx.Choice(self, choices=proj.PRESETS)
        self.preset.SetName("Layout preset")
        row.Add(self.preset, 0, wx.RIGHT, 6)
        apply_button = wx.Button(self, label="Apply preset")
        apply_button.Bind(wx.EVT_BUTTON, self._on_apply_preset)
        row.Add(apply_button, 0, wx.RIGHT, 6)
        box.Add(row, 0, wx.ALL, 6)

        self.elements = wx.ListCtrl(
            self, style=wx.LC_REPORT | wx.LC_SINGLE_SEL, size=(-1, 170))
        self.elements.SetName("Cover elements")
        for index, (title, width) in enumerate((
                ("Layer", 55), ("Element", 190), ("Type", 110),
                ("Sits on", 110), ("Left mm", 75), ("Top mm", 75),
                ("Width mm", 80), ("Font pt", 70), ("Colour", 190))):
            self.elements.InsertColumn(index, title, width=width)
        self.elements.Bind(wx.EVT_LIST_ITEM_SELECTED, self._on_select_element)
        box.Add(self.elements, 1, wx.EXPAND | wx.ALL, 6)

        buttons = wx.BoxSizer(wx.HORIZONTAL)
        for label, handler in (
                ("Add element", self._on_add_element),
                ("Edit element", self._on_edit_element),
                ("Delete element", self._on_delete_element),
                ("Move up", self._on_move_up),
                ("Move down", self._on_move_down)):
            button = wx.Button(self, label=label)
            button.Bind(wx.EVT_BUTTON, handler)
            buttons.Add(button, 0, wx.RIGHT, 6)
        box.Add(buttons, 0, wx.ALL, 6)

        align = wx.BoxSizer(wx.HORIZONTAL)
        align.Add(wx.StaticText(self, label="Alignment"), 0,
                  wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 6)
        for label, handler in (
                ("Centre", self._on_align_centre),
                ("Top", self._on_align_top),
                ("Bottom", self._on_align_bottom),
                ("Align left", self._on_align_left),
                ("Align right", self._on_align_right)):
            button = wx.Button(self, label=label)
            button.Bind(wx.EVT_BUTTON, handler)
            align.Add(button, 0, wx.RIGHT, 6)
        box.Add(align, 0, wx.ALL, 6)

        # Front to back. The list above is the stack, lowest layer first, and
        # this row is the keyboard way to put one piece in front of another
        # without pressing Move up ten times.
        layer_row = wx.BoxSizer(wx.HORIZONTAL)
        layer_row.Add(wx.StaticText(self, label="Layer, 1 is the back"), 0,
                      wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 6)
        self.layer = wx.SpinCtrl(self, min=1, max=1, initial=1)
        self.layer.SetName("Layer of the selected element, 1 is the back")
        self.layer.Bind(wx.EVT_SPINCTRL, self._on_layer_changed)
        layer_row.Add(self.layer, 0, wx.RIGHT, 6)
        self.bring_front = wx.Button(self, label="Bring to front")
        self.bring_front.Bind(wx.EVT_BUTTON, self._on_bring_front)
        layer_row.Add(self.bring_front, 0, wx.RIGHT, 6)
        self.send_back = wx.Button(self, label="Send to back")
        self.send_back.Bind(wx.EVT_BUTTON, self._on_send_back)
        layer_row.Add(self.send_back, 0, wx.RIGHT, 6)
        box.Add(layer_row, 0, wx.ALL, 6)

        grid = wx.FlexGridSizer(cols=2, vgap=4, hgap=8)
        grid.AddGrowableCol(1, 1)
        self.fields = {}
        for name, label, low, high, digits in (
                ("x_mm", "Left of its area, mm", -200, 1000, 1),
                ("y_mm", "From the top of the cover, mm", -200, 1000, 1),
                ("w_mm", "Width, mm", 2, 1000, 1),
                ("h_mm", "Height, mm", 2, 1000, 1),
                ("font_pt", "Font size, points", 4, 200, 1)):
            spin = wx.SpinCtrlDouble(self, min=low, max=high, inc=1, initial=0)
            spin.SetDigits(digits)
            spin.SetName(label)
            spin.Bind(wx.EVT_SPINCTRLDOUBLE, self._on_field_changed)
            self.fields[name] = spin
            grid.Add(wx.StaticText(self, label=label), 0,
                     wx.ALIGN_CENTER_VERTICAL)
            grid.Add(spin, 1, wx.EXPAND)

        self.element_font = ui_fontchoice.FontChoice(
            self, "Font of the selected element", self._on_field_changed,
            inherit_label="Same as the cover")
        grid.Add(wx.StaticText(self, label="Font of the selected element"), 0,
                 wx.ALIGN_CENTER_VERTICAL)
        grid.Add(self.element_font, 1, wx.EXPAND)

        self.bold = wx.CheckBox(self, label="Bold")
        self.bold.Bind(wx.EVT_CHECKBOX, self._on_field_changed)
        grid.Add(wx.StaticText(self, label="Weight"), 0, wx.ALIGN_CENTER_VERTICAL)
        grid.Add(self.bold, 1, wx.EXPAND)

        self.align_choice = wx.Choice(self, choices=["Left", "Centre", "Right"])
        self.align_choice.SetName("Horizontal alignment")
        self.align_choice.Bind(wx.EVT_CHOICE, self._on_field_changed)
        grid.Add(wx.StaticText(self, label="Horizontal alignment"), 0,
                 wx.ALIGN_CENTER_VERTICAL)
        grid.Add(self.align_choice, 1, wx.EXPAND)

        self.valign_choice = wx.Choice(self, choices=["Top", "Middle", "Bottom"])
        self.valign_choice.SetName("Vertical alignment")
        self.valign_choice.Bind(wx.EVT_CHOICE, self._on_field_changed)
        grid.Add(wx.StaticText(self, label="Vertical alignment"), 0,
                 wx.ALIGN_CENTER_VERTICAL)
        grid.Add(self.valign_choice, 1, wx.EXPAND)

        grid.Add(wx.StaticText(self, label="Element colour"), 0,
                 wx.ALIGN_CENTER_VERTICAL)
        self.element_colour = ui_dialogs.ColourButton(
            self, col.make_color("Black"), self._on_element_colour)
        grid.Add(self.element_colour, 1, wx.EXPAND)
        box.Add(grid, 0, wx.EXPAND | wx.ALL, 6)

        box.Add(wx.StaticText(self, label="Text of the selected element"), 0,
                wx.LEFT | wx.TOP, 6)
        self.element_text = wx.TextCtrl(
            self, style=wx.TE_MULTILINE | wx.TE_RICH2, size=(-1, 80))
        self.element_text.SetName("Text of the selected element")
        self.element_text.Bind(wx.EVT_TEXT, self._on_element_text)
        box.Add(self.element_text, 0, wx.EXPAND | wx.ALL, 6)
        return box

    def _build_export_box(self) -> wx.Sizer:
        box = wx.StaticBoxSizer(wx.StaticBox(self, label="Back cover and export"),
                                wx.VERTICAL)
        self.barcode = wx.CheckBox(
            self, label="Draw the ISBN barcode placeholder on the back cover")
        self.barcode.Bind(wx.EVT_CHECKBOX, self._on_barcode)
        box.Add(self.barcode, 0, wx.ALL, 6)

        self.guides = wx.CheckBox(
            self, label="Also save a copy with fold and trim guides")
        self.guides.Bind(wx.EVT_CHECKBOX, self._on_guides)
        box.Add(self.guides, 0, wx.ALL, 6)

        font_row = wx.BoxSizer(wx.HORIZONTAL)
        self.cover_font = ui_fontchoice.FontChoice(
            self, "Cover text font", self._on_cover_font)
        font_row.Add(wx.StaticText(self, label="Cover text font"), 0,
                     wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 6)
        font_row.Add(self.cover_font, 1, wx.EXPAND)
        box.Add(font_row, 0, wx.EXPAND | wx.ALL, 6)

        row = wx.BoxSizer(wx.HORIZONTAL)
        self.picture_label = wx.StaticText(self, label="Front cover picture: none")
        self.picture_label.SetName("Front cover picture")
        row.Add(self.picture_label, 1, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 6)
        choose = wx.Button(self, label="Choose picture...")
        choose.Bind(wx.EVT_BUTTON, self._on_choose_picture)
        row.Add(choose, 0, wx.RIGHT, 6)
        clear = wx.Button(self, label="Remove picture")
        clear.Bind(wx.EVT_BUTTON, self._on_clear_picture)
        row.Add(clear, 0)
        box.Add(row, 0, wx.EXPAND | wx.ALL, 6)

        row2 = wx.BoxSizer(wx.HORIZONTAL)
        summary_button = wx.Button(self, label="Read cover summary")
        summary_button.Bind(wx.EVT_BUTTON,
                            lambda event: self.frame.read_cover_summary())
        row2.Add(summary_button, 0, wx.RIGHT, 6)
        export_button = wx.Button(self, label="Export cover PDF...")
        export_button.Bind(wx.EVT_BUTTON,
                           lambda event: self.frame.export_cover())
        row2.Add(export_button, 0, wx.RIGHT, 6)
        box.Add(row2, 0, wx.ALL, 6)
        return box

    # ------------------------------------------------------------------- load
    def load(self) -> None:
        self._loading = True
        cover = self.frame.project.cover
        override = cover.spine_override_mm is not None and cover.spine_override_mm > 0
        self.use_override.SetValue(override)
        self.spine_override.SetValue(cover.spine_override_mm or
                                     max(1.0, self.frame.project.calculated_spine_mm()))
        self.spine_override.Enable(override)
        self.bleed.SetValue(cover.bleed_mm)
        self.background.set_colour(cover.background)
        self.spine_mode.SetSelection(
            proj.SPINE_MODES.index(cover.spine_mode)
            if cover.spine_mode in proj.SPINE_MODES else 0)
        self.spine_title.SetValue(cover.spine_title)
        self.spine_author.SetValue(cover.spine_author)
        self.spine_size.SetValue(cover.spine_font_pt)
        self.spine_direction.SetSelection(
            0 if cover.spine_direction == "top-to-bottom" else 1)
        self.spine_colour.set_colour(cover.spine_color)
        self.barcode.SetValue(cover.show_barcode)
        self.guides.SetValue(cover.export_guides)
        self.cover_font.set_key(getattr(cover, "font_family", fonts.DEFAULT_COVER))
        self.preset.SetSelection(proj.PRESETS.index(cover.preset)
                                 if cover.preset in proj.PRESETS else 0)
        self._update_picture_label()
        self.refresh_elements()
        self.refresh_labels()
        self.refresh_canvas()
        self._loading = False

    def refresh_elements(self, select: int | None = None) -> None:
        elements = self.frame.project.cover.elements
        geometry = self.frame.project.geometry()
        self.elements.DeleteAllItems()
        for index, element in enumerate(elements):
            self.elements.InsertItem(index, f"{index + 1}")
            self.elements.SetItem(index, 1, element.label or "(no name)")
            self.elements.SetItem(index, 2, KINDS.get(element.kind, element.kind))
            self.elements.SetItem(index, 3, ANCHORS.get(element.anchor,
                                                        element.anchor))
            self.elements.SetItem(index, 4, f"{element.abs_x_mm(geometry):.1f}")
            self.elements.SetItem(index, 5, f"{element.y_mm:.1f}")
            self.elements.SetItem(index, 6, f"{element.w_mm:.1f}")
            self.elements.SetItem(index, 7, f"{element.font_pt:g}"
                                  if element.kind == "text" else "")
            self.elements.SetItem(index, 8, col.describe(element.color))
        if select is not None and 0 <= select < len(elements):
            self.elements.Select(select)
            self.elements.Focus(select)
        self._fill_fields()

    def refresh_labels(self) -> None:
        project = self.frame.project
        geometry = project.geometry()
        self.spine_label.SetLabel(
            f"Spine {geometry.spine_mm:.2f} mm, {project.spine_source()}. "
            f"Full wrap {geometry.total_w:.1f} by {geometry.total_h:.1f} mm. "
            f"Back cover {geometry.back_x:.1f} to {geometry.spine_x:.1f} mm, "
            f"front cover {geometry.front_x:.1f} to "
            f"{geometry.front_x + geometry.trim_w:.1f} mm.")
        cover = project.cover
        if cover.spine_mode == "none":
            self.spine_check.SetLabel("The spine will be left blank.")
        else:
            title = (cover.spine_title if cover.spine_mode == "custom"
                     else project.details.title).strip()
            author = (cover.spine_author if cover.spine_mode == "custom"
                      else project.details.author).strip()
            text = "   ".join(part for part in (title, author) if part)
            check = calc.spine_text_check(
                geometry.spine_mm, geometry.trim_h, cover.spine_font_pt, text)
            self.spine_check.SetLabel(check["message"])
        self.Layout()

    def _fill_fields(self) -> None:
        element = self._selected_element()
        enabled = element is not None
        for spin in self.fields.values():
            spin.Enable(enabled)
        self.bold.Enable(enabled)
        self.align_choice.Enable(enabled)
        self.valign_choice.Enable(enabled)
        self.element_colour.Enable(enabled)
        self.element_text.Enable(enabled)
        self.layer.Enable(enabled)
        self.bring_front.Enable(enabled)
        self.send_back.Enable(enabled)
        if element is None:
            self._fill_picture_fields(None)
            self._fill_effect_fields(None)
            return
        was = self._loading
        self._loading = True
        self.fields["x_mm"].SetValue(element.x_mm)
        self.fields["y_mm"].SetValue(element.y_mm)
        self.fields["w_mm"].SetValue(element.w_mm)
        self.fields["h_mm"].SetValue(element.h_mm)
        self.fields["font_pt"].SetValue(element.font_pt)
        if hasattr(self, "element_font"):
            self.element_font.set_key(getattr(element, "font_key", ""))
        self.bold.SetValue(element.bold)
        self.align_choice.SetSelection(
            {"left": 0, "right": 2}.get(element.align, 1))
        self.valign_choice.SetSelection(
            {"top": 0, "bottom": 2}.get(element.valign, 1))
        self.element_colour.set_colour(element.color)
        self.element_text.SetValue(element.text)
        self._loading = was
        self._fill_picture_fields(element)
        self._fill_effect_fields(element)
        self._show_layer(element)

    def _selected_element(self) -> proj.CoverElement | None:
        index = self.elements.GetFirstSelected()
        elements = self.frame.project.cover.elements
        if 0 <= index < len(elements):
            return elements[index]
        return None

    # ------------------------------------------------------------- the picture
    def _build_picture_box(self) -> wx.Sizer:
        """The picture on the chosen element, and what has been done to it."""
        box = wx.StaticBoxSizer(wx.StaticBox(self, label="Picture"), wx.VERTICAL)

        self.picture_label = wx.StaticText(self, label="Picture: none chosen")
        self.picture_label.SetName("Picture of the selected element")
        box.Add(self.picture_label, 0, wx.ALL, 6)

        buttons = wx.BoxSizer(wx.HORIZONTAL)
        self.choose_picture = wx.Button(self, label="Choose picture...")
        self.choose_picture.Bind(wx.EVT_BUTTON, self._on_choose_picture)
        self.remove_picture = wx.Button(self, label="Remove picture")
        self.remove_picture.Bind(wx.EVT_BUTTON, self._on_remove_picture)
        self.read_picture = wx.Button(self, label="Read picture summary")
        self.read_picture.Bind(wx.EVT_BUTTON, self._on_read_picture)
        for button in (self.choose_picture, self.remove_picture,
                       self.read_picture):
            buttons.Add(button, 0, wx.RIGHT, 6)
        box.Add(buttons, 0, wx.ALL, 6)

        grid = wx.FlexGridSizer(cols=2, vgap=4, hgap=8)
        grid.AddGrowableCol(1, 1)
        self.picture_fields = {}
        for name, label, low, high, digits in (
                ("crop_left_pct", "Crop away from the left, per cent", 0, 99, 0),
                ("crop_top_pct", "Crop away from the top, per cent", 0, 99, 0),
                ("crop_w_pct", "Keep this much of the width, per cent", 1, 100, 0),
                ("crop_h_pct", "Keep this much of the height, per cent", 1, 100, 0),
                ("brightness", "Brightness, per cent", -100, 100, 0),
                ("contrast", "Contrast, per cent", -100, 100, 0),
                ("saturation", "Saturation, per cent", -100, 100, 0),
                ("blur_mm", "Blur, millimetres", 0, 20, 1),
                ("overlay_pct", "Colour overlay strength, per cent", 0, 100, 0),
                ("bg_tolerance", "Background removal tolerance, per cent", 0, 100, 0),
                ("edge_fade_pct", "Fade the picture's edges into the background, per cent", 0, 50, 0)):
            spin = wx.SpinCtrlDouble(self, min=low, max=high, inc=1, initial=0)
            spin.SetDigits(digits)
            spin.SetName(label)
            spin.Bind(wx.EVT_SPINCTRLDOUBLE, self._on_picture_field)
            self.picture_fields[name] = spin
            grid.Add(wx.StaticText(self, label=label), 0,
                     wx.ALIGN_CENTER_VERTICAL)
            grid.Add(spin, 1, wx.EXPAND)

        self.greyscale = wx.CheckBox(self, label="Greyscale")
        self.greyscale.Bind(wx.EVT_CHECKBOX, self._on_picture_field)
        grid.Add(wx.StaticText(self, label="Colour"), 0, wx.ALIGN_CENTER_VERTICAL)
        grid.Add(self.greyscale, 1, wx.EXPAND)

        grid.Add(wx.StaticText(self, label="Colour overlay"), 0,
                 wx.ALIGN_CENTER_VERTICAL)
        self.overlay_colour = ui_dialogs.ColourButton(
            self, col.make_color("Cream"), self._on_overlay_colour)
        grid.Add(self.overlay_colour, 1, wx.EXPAND)

        grid.Add(wx.StaticText(self, label="Background colour to remove"), 0,
                 wx.ALIGN_CENTER_VERTICAL)
        self.background_colour = ui_dialogs.ColourButton(
            self, col.make_color("White"), self._on_background_colour)
        grid.Add(self.background_colour, 1, wx.EXPAND)
        box.Add(grid, 0, wx.EXPAND | wx.ALL, 6)
        return box

    def _on_choose_picture(self, event) -> None:
        element = self._selected_element()
        if element is None:
            self.frame.announce(
                "Choose an element in the list first, then choose its picture.",
                interrupt=True)
            return
        dialog = wx.FileDialog(
            self, "Choose the picture for this element",
            wildcard="Pictures (*.jpg;*.jpeg;*.png;*.tif;*.tiff;*.bmp)|"
                     "*.jpg;*.jpeg;*.png;*.tif;*.tiff;*.bmp|All files|*.*",
            style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST)
        if dialog.ShowModal() != wx.ID_OK:
            dialog.Destroy()
            return
        path = dialog.GetPath()
        dialog.Destroy()
        element.image_path = path
        element.kind = "image"
        self.frame.mark_dirty()
        self.refresh_elements(self.elements.GetFirstSelected())
        self.frame.announce(
            f"Picture chosen: {path}. " + image_ops.describe(element),
            interrupt=True)

    def _on_remove_picture(self, event) -> None:
        element = self._selected_element()
        if element is None:
            return
        element.image_path = ""
        self.frame.mark_dirty()
        self.refresh_elements(self.elements.GetFirstSelected())
        self.frame.announce("Picture removed from this element.", interrupt=True)

    def _on_read_picture(self, event) -> None:
        element = self._selected_element()
        if element is None:
            self.frame.announce("No element is chosen.", interrupt=True)
            return
        self.frame.announce(image_ops.describe(element), interrupt=True)

    def _on_picture_field(self, event) -> None:
        if self._loading:
            return
        element = self._selected_element()
        if element is None:
            return
        for name, spin in self.picture_fields.items():
            setattr(element, name, spin.GetValue())
        element.greyscale = self.greyscale.GetValue()
        self.frame.mark_dirty()
        self.frame.announce(image_ops.describe(element))
        self.refresh_elements(self.elements.GetFirstSelected())

    def _on_overlay_colour(self, colour: dict) -> None:
        element = self._selected_element()
        if element is None:
            return
        element.overlay_color = colour
        self.frame.mark_dirty()
        self.frame.announce("Colour overlay " + col.describe(colour))

    def _on_background_colour(self, colour: dict) -> None:
        element = self._selected_element()
        if element is None:
            return
        element.bg_color = colour
        self.frame.mark_dirty()
        self.frame.announce("Background colour to remove " + col.describe(colour))

    def _fill_picture_fields(self, element) -> None:
        is_picture = element is not None and element.kind == "image"
        for spin in self.picture_fields.values():
            spin.Enable(is_picture)
        for control in (self.greyscale, self.overlay_colour,
                        self.background_colour, self.choose_picture,
                        self.remove_picture, self.read_picture):
            control.Enable(element is not None)
        if element is None:
            self.picture_label.SetLabel("Picture: none chosen")
            return
        path = element.image_path.strip()
        self.picture_label.SetLabel(
            f"Picture: {path}" if path else "Picture: none chosen for this element")
        was = self._loading
        self._loading = True
        for name, spin in self.picture_fields.items():
            spin.SetValue(float(getattr(element, name, 0.0)))
        self.greyscale.SetValue(bool(element.greyscale))
        self.overlay_colour.set_colour(
            element.overlay_color or col.make_color("Cream"))
        self.background_colour.set_colour(
            element.bg_color or col.make_color("White"))
        self._loading = was

    # --------------------------------------------------- shapes and text effects
    def _build_effects_box(self) -> wx.Sizer:
        box = wx.StaticBoxSizer(wx.StaticBox(self, label="Shape and text effects"),
                                wx.VERTICAL)
        grid = wx.FlexGridSizer(cols=2, vgap=4, hgap=8)
        grid.AddGrowableCol(1, 1)

        self.shape_choice = wx.Choice(self, choices=["Rectangle", "Ellipse",
                                                    "Line"])
        self.shape_choice.SetName("Shape of the selected element")
        self.shape_choice.Bind(wx.EVT_CHOICE, self._on_effect_field)
        grid.Add(wx.StaticText(self, label="Shape of the selected element"), 0,
                 wx.ALIGN_CENTER_VERTICAL)
        grid.Add(self.shape_choice, 1, wx.EXPAND)

        self.effect_fields = {}
        for name, label, low, high, digits in (
                ("line_width_mm", "Line thickness, millimetres", 0.1, 20, 2),
                ("letter_spacing_pt", "Letter spacing, points", -5, 40, 1),
                ("line_spacing_pct", "Line spacing, per cent", 50, 300, 0),
                ("outline_width_mm", "Outline width, millimetres", 0, 5, 2),
                ("shadow_x_mm", "Shadow across, millimetres", -20, 20, 1),
                ("shadow_y_mm", "Shadow down, millimetres", -20, 20, 1)):
            spin = wx.SpinCtrlDouble(self, min=low, max=high, inc=1, initial=0)
            spin.SetDigits(digits)
            spin.SetName(label)
            spin.Bind(wx.EVT_SPINCTRLDOUBLE, self._on_effect_field)
            self.effect_fields[name] = spin
            grid.Add(wx.StaticText(self, label=label), 0,
                     wx.ALIGN_CENTER_VERTICAL)
            grid.Add(spin, 1, wx.EXPAND)

        grid.Add(wx.StaticText(self, label="Outline colour"), 0,
                 wx.ALIGN_CENTER_VERTICAL)
        self.outline_colour = ui_dialogs.ColourButton(
            self, col.make_color("Cream"), self._on_outline_colour)
        grid.Add(self.outline_colour, 1, wx.EXPAND)

        grid.Add(wx.StaticText(self, label="Shadow colour"), 0,
                 wx.ALIGN_CENTER_VERTICAL)
        self.shadow_colour = ui_dialogs.ColourButton(
            self, col.make_color("Black"), self._on_shadow_colour)
        grid.Add(self.shadow_colour, 1, wx.EXPAND)
        box.Add(grid, 0, wx.EXPAND | wx.ALL, 6)
        return box

    def _on_effect_field(self, event) -> None:
        if self._loading:
            return
        element = self._selected_element()
        if element is None:
            return
        element.shape = ["rectangle", "ellipse", "line"][
            max(0, self.shape_choice.GetSelection())]
        for name, spin in self.effect_fields.items():
            setattr(element, name, spin.GetValue())
        self.frame.mark_dirty()
        self.frame.announce(element.describe())
        self.refresh_elements(self.elements.GetFirstSelected())

    def _on_outline_colour(self, colour: dict) -> None:
        element = self._selected_element()
        if element is None:
            return
        element.outline_color = colour
        self.frame.mark_dirty()
        self.frame.announce("Outline colour " + col.describe(colour))

    def _on_shadow_colour(self, colour: dict) -> None:
        element = self._selected_element()
        if element is None:
            return
        element.shadow_color = colour
        self.frame.mark_dirty()
        self.frame.announce("Shadow colour " + col.describe(colour))

    def _fill_effect_fields(self, element) -> None:
        is_shape = element is not None and element.kind == "shape"
        is_text = element is not None and element.kind == "text"
        self.shape_choice.Enable(is_shape)
        self.effect_fields["line_width_mm"].Enable(is_shape)
        for name in ("letter_spacing_pt", "line_spacing_pct",
                     "outline_width_mm", "shadow_x_mm", "shadow_y_mm"):
            self.effect_fields[name].Enable(is_text)
        self.outline_colour.Enable(is_text)
        self.shadow_colour.Enable(is_text)
        if element is None:
            return
        was = self._loading
        self._loading = True
        self.shape_choice.SetSelection(
            {"ellipse": 1, "line": 2}.get(element.shape, 0))
        for name, spin in self.effect_fields.items():
            spin.SetValue(float(getattr(element, name, 0.0)))
        self.outline_colour.set_colour(
            element.outline_color or col.make_color("Cream"))
        self.shadow_colour.set_colour(
            element.shadow_color or col.make_color("Black"))
        self._loading = was

    # ---------------------------------------------------------------- the brush
    def _build_brush_box(self) -> wx.Sizer:
        box = wx.StaticBoxSizer(wx.StaticBox(self, label="Brush"), wx.VERTICAL)

        row = wx.BoxSizer(wx.HORIZONTAL)
        row.Add(wx.StaticText(self, label="Brush colour"), 0,
                wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 6)
        self.brush_colour = ui_dialogs.ColourButton(
            self, col.make_color("Black"), self._on_brush_colour)
        row.Add(self.brush_colour, 0, wx.RIGHT, 10)
        row.Add(wx.StaticText(self, label="Thickness, millimetres"), 0,
                wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 6)
        self.brush_width = wx.SpinCtrlDouble(
            self, min=0.3, max=40, inc=0.5, initial=2)
        self.brush_width.SetDigits(1)
        self.brush_width.SetName("Brush thickness, millimetres")
        row.Add(self.brush_width, 0, wx.RIGHT, 10)
        self.eraser = wx.CheckBox(self, label="Eraser, paints the paper colour")
        self.eraser.SetName("Eraser, paints the paper colour")
        row.Add(self.eraser, 0, wx.ALIGN_CENTER_VERTICAL)
        box.Add(row, 0, wx.ALL, 6)

        buttons = wx.BoxSizer(wx.HORIZONTAL)
        for label, handler in (
                ("Remove the last stroke", self._on_undo_stroke),
                ("Clear all strokes", self._on_clear_strokes),
                ("Read the drawing", self._on_read_drawing)):
            button = wx.Button(self, label=label)
            button.Bind(wx.EVT_BUTTON, handler)
            buttons.Add(button, 0, wx.RIGHT, 6)
        box.Add(buttons, 0, wx.ALL, 6)

        self.brush_hint = wx.StaticText(
            self,
            label="Drawing: nothing drawn yet. Draw with the mouse in the "
                  "box below; the strokes are saved with the book and "
                  "printed on the cover.")
        self.brush_hint.SetName("Drawing, how many strokes there are")
        box.Add(self.brush_hint, 0, wx.LEFT | wx.BOTTOM, 6)

        heading = wx.StaticText(self, label=ui_brush.CANVAS_NAME)
        heading.SetName("Drawing area heading")
        box.Add(heading, 0, wx.LEFT | wx.TOP, 6)
        self.canvas = ui_brush.BrushCanvas(self, self.frame)
        self.canvas.SetName(ui_brush.CANVAS_NAME)
        self.canvas.SetLabel(ui_brush.CANVAS_NAME)
        box.Add(self.canvas, 0, wx.ALL, 6)
        return box

    def _on_brush_colour(self, colour: dict) -> None:
        self.frame.announce("Brush colour " + col.describe(colour))

    def _on_undo_stroke(self, event) -> None:
        cover = self.frame.project.cover
        if not cover.strokes:
            self.frame.announce("Nothing has been drawn yet.", interrupt=True)
            return
        cover.strokes.pop()
        self.frame.mark_dirty()
        self.canvas.Refresh()
        self.frame.announce(
            f"Last stroke removed. {len(cover.strokes)} strokes left.",
            interrupt=True)

    def _on_clear_strokes(self, event) -> None:
        cover = self.frame.project.cover
        if not cover.strokes:
            self.frame.announce("Nothing has been drawn yet.", interrupt=True)
            return
        answer = wx.MessageDialog(
            self, "Remove every brush stroke from the cover?",
            "Clear the drawing", wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION)
        reply = answer.ShowModal()
        answer.Destroy()
        if reply != wx.YES:
            return
        cover.strokes = []
        self.frame.mark_dirty()
        self.canvas.Refresh()
        self.frame.announce("All brush strokes removed.", interrupt=True)

    def _on_read_drawing(self, event) -> None:
        self.frame.announce(
            ui_brush.describe_strokes(self.frame.project.cover), interrupt=True)

    def refresh_canvas(self) -> None:
        if getattr(self, "canvas", None) is not None:
            self.canvas.Refresh()
        if getattr(self, "brush_hint", None) is not None:
            strokes = len(self.frame.project.cover.strokes or [])
            if not strokes:
                words = "nothing drawn yet"
            elif strokes == 1:
                words = "1 stroke"
            else:
                words = f"{strokes} strokes"
            self.brush_hint.SetLabel(
                f"Drawing: {words}. Draw with the mouse in the box below; "
                "the strokes are saved with the book and printed on the "
                "cover.")
            self.brush_hint.Layout()

    def _show_layer(self, element) -> None:
        """Put the chosen element's place in the stack into the layer box."""
        elements = self.frame.project.cover.elements
        count = max(1, len(elements))
        was = self._loading
        self._loading = True
        self.layer.SetRange(1, count)
        try:
            index = elements.index(element)
        except ValueError:
            index = 0
        self.layer.SetValue(index + 1)
        self._loading = was

    def _update_picture_label(self) -> None:
        path = self.frame.project.cover.front_image_path.strip()
        self.picture_label.SetLabel(
            f"Front cover picture: {path}" if path
            else "Front cover picture: none")
        self.Layout()

    # --------------------------------------------------------------- handlers
    def _on_override_toggle(self, event) -> None:
        cover = self.frame.project.cover
        if self.use_override.GetValue():
            cover.spine_override_mm = self.spine_override.GetValue()
        else:
            cover.spine_override_mm = None
        self.spine_override.Enable(self.use_override.GetValue())
        self.frame.mark_dirty()
        self.refresh_labels()
        self.frame.announce(f"Spine {self.frame.project.spine_mm():.2f} "
                            f"millimetres, {self.frame.project.spine_source()}.")

    def _on_override_value(self, event) -> None:
        if self._loading:
            return
        self.frame.project.cover.spine_override_mm = self.spine_override.GetValue()
        self.use_override.SetValue(True)
        self.frame.mark_dirty()
        self.refresh_labels()
        self.frame.announce(f"Spine set to "
                            f"{self.spine_override.GetValue():.2f} millimetres "
                            "from the press.")

    def _on_cover_font(self, key: str) -> None:
        self.frame.project.cover.font_family = key
        self.frame.mark_dirty()
        self.refresh_canvas()

    def _on_bleed(self, event) -> None:
        self.frame.project.cover.bleed_mm = self.bleed.GetValue()
        self.frame.mark_dirty()
        self.refresh_labels()
        self.frame.announce(f"Bleed {self.bleed.GetValue():.1f} millimetres "
                            "all round.")

    def _on_background(self, colour: dict) -> None:
        self.frame.project.cover.background = colour
        self.frame.mark_dirty()
        self.frame.announce("Cover background " + col.describe(colour))

    def _on_spine_mode(self, event) -> None:
        mode = proj.SPINE_MODES[max(0, self.spine_mode.GetSelection())]
        self.frame.project.cover.spine_mode = mode
        self.frame.mark_dirty()
        self.refresh_labels()
        self.frame.announce(proj.SPINE_MODE_LABELS[mode])

    def _on_spine_text(self, event) -> None:
        if self._loading:
            return
        cover = self.frame.project.cover
        cover.spine_title = self.spine_title.GetValue()
        cover.spine_author = self.spine_author.GetValue()
        cover.spine_mode = "custom"
        self.spine_mode.SetSelection(proj.SPINE_MODES.index("custom"))
        self.frame.mark_dirty()
        self.refresh_labels()

    def _on_spine_size(self, event) -> None:
        if self._loading:
            return
        self.frame.project.cover.spine_font_pt = self.spine_size.GetValue()
        self.frame.mark_dirty()
        self.refresh_labels()
        self.frame.announce(self.spine_check.GetLabel())

    def _on_spine_direction(self, event) -> None:
        self.frame.project.cover.spine_direction = (
            "top-to-bottom" if self.spine_direction.GetSelection() == 0
            else "bottom-to-top")
        self.frame.mark_dirty()
        self.frame.announce("Spine text will "
                            + self.spine_direction.GetStringSelection().lower())

    def _on_spine_colour(self, colour: dict) -> None:
        self.frame.project.cover.spine_color = colour
        self.frame.mark_dirty()
        self.frame.announce("Spine text colour " + col.describe(colour))

    def _on_barcode(self, event) -> None:
        self.frame.project.cover.show_barcode = self.barcode.GetValue()
        self.frame.mark_dirty()
        self.frame.announce("Barcode placeholder "
                            + ("on" if self.barcode.GetValue() else "off"))

    def _on_guides(self, event) -> None:
        self.frame.project.cover.export_guides = self.guides.GetValue()
        self.frame.mark_dirty()

    def _on_choose_picture(self, event) -> None:
        dialog = wx.FileDialog(
            self, "Choose the front cover picture",
            wildcard="Pictures (*.jpg;*.jpeg;*.png;*.tif;*.tiff)|*.jpg;*.jpeg;*.png;*.tif;*.tiff|All files|*.*",
            style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST)
        if dialog.ShowModal() == wx.ID_OK:
            self.frame.project.cover.front_image_path = dialog.GetPath()
            self.frame.mark_dirty()
            self._update_picture_label()
            self.frame.announce("Front cover picture set to "
                                + dialog.GetPath())
        dialog.Destroy()

    def _on_clear_picture(self, event) -> None:
        self.frame.project.cover.front_image_path = ""
        self.frame.mark_dirty()
        self._update_picture_label()
        self.frame.announce("Front cover picture removed.")

    def _on_apply_preset(self, event) -> None:
        name = self.preset.GetStringSelection()
        self.frame.project.cover.elements = proj.build_preset(
            name, self.frame.project)
        self.frame.project.cover.preset = name
        self.frame.mark_dirty()
        self.refresh_elements(0)
        self.frame.announce(f"Layout preset {name} applied. "
                            f"{len(self.frame.project.cover.elements)} "
                            "elements placed.")

    # --------------------------------------------------------------- elements
    def _on_select_element(self, event) -> None:
        self._fill_fields()
        element = self._selected_element()
        if element is not None:
            elements = self.frame.project.cover.elements
            try:
                place = elements.index(element) + 1
            except ValueError:
                place = 1
            self.frame.announce(
                f"Layer {place} of {len(elements)}. " + element.describe())

    def _on_add_element(self, event) -> None:
        dialog = ui_dialogs.ElementDialog(self, None, self.frame.project.geometry())
        if dialog.ShowModal() == wx.ID_OK:
            element = dialog.get_element()
            self.frame.project.cover.elements.append(element)
            self.frame.mark_dirty()
            self.refresh_elements(len(self.frame.project.cover.elements) - 1)
            self.frame.announce("Added " + element.describe())
        dialog.Destroy()

    def _on_edit_element(self, event) -> None:
        element = self._selected_element()
        if element is None:
            self.frame.announce("Choose an element first.")
            return
        dialog = ui_dialogs.ElementDialog(self, element,
                                          self.frame.project.geometry())
        if dialog.ShowModal() == wx.ID_OK:
            index = self.elements.GetFirstSelected()
            self.frame.project.cover.elements[index] = dialog.get_element()
            self.frame.mark_dirty()
            self.refresh_elements(index)
            self.frame.announce("Saved " + dialog.get_element().describe())
        dialog.Destroy()

    def _on_delete_element(self, event) -> None:
        element = self._selected_element()
        if element is None:
            self.frame.announce("Choose an element first.")
            return
        index = self.elements.GetFirstSelected()
        answer = wx.MessageDialog(
            self, f"Delete {element.label or 'this element'}?",
            "Delete element", wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION)
        if answer.ShowModal() == wx.ID_YES:
            del self.frame.project.cover.elements[index]
            self.frame.mark_dirty()
            self.refresh_elements(max(0, index - 1))
            self.frame.announce(f"Deleted {element.label or 'the element'}.")
        answer.Destroy()

    def _move(self, offset: int) -> None:
        index = self.elements.GetFirstSelected()
        elements = self.frame.project.cover.elements
        target = index + offset
        if index < 0 or not (0 <= target < len(elements)):
            return
        elements[index], elements[target] = elements[target], elements[index]
        self.frame.mark_dirty()
        self.refresh_elements(target)
        self.frame.announce(f"{elements[target].label or 'Element'} moved to "
                            f"position {target + 1}.")

    def _on_move_up(self, event) -> None:
        self._move(-1)

    def _on_move_down(self, event) -> None:
        self._move(1)

    def _on_layer_changed(self, event) -> None:
        if self._loading:
            return
        self.move_to_layer(int(self.layer.GetValue()) - 1)

    def _on_bring_front(self, event) -> None:
        self.move_to_layer(len(self.frame.project.cover.elements) - 1)

    def _on_send_back(self, event) -> None:
        self.move_to_layer(0)

    def move_to_layer(self, target: int) -> None:
        """Put the chosen element at a place in the stack, counting from the back."""
        elements = self.frame.project.cover.elements
        index = self.elements.GetFirstSelected()
        if not (0 <= index < len(elements)):
            self.frame.announce("Choose an element in the list first.",
                                interrupt=True)
            return
        target = max(0, min(len(elements) - 1, int(target)))
        if target == index:
            self.frame.announce(f"Already at layer {index + 1}.", interrupt=True)
            return
        element = elements.pop(index)
        elements.insert(target, element)
        self.frame.mark_dirty()
        self.refresh_elements(target)
        self.frame.announce(
            f"{element.label or 'The element'} is now at layer {target + 1} "
            f"of {len(elements)}.", interrupt=True)

    def _on_field_changed(self, event) -> None:
        if self._loading:
            return
        element = self._selected_element()
        if element is None:
            return
        element.x_mm = self.fields["x_mm"].GetValue()
        element.y_mm = self.fields["y_mm"].GetValue()
        element.w_mm = self.fields["w_mm"].GetValue()
        element.h_mm = self.fields["h_mm"].GetValue()
        element.font_pt = self.fields["font_pt"].GetValue()
        if hasattr(self, "element_font"):
            element.font_key = self.element_font.key()
        element.bold = self.bold.GetValue()
        element.align = ["left", "center", "right"][
            max(0, self.align_choice.GetSelection())]
        element.valign = ["top", "middle", "bottom"][
            max(0, self.valign_choice.GetSelection())]
        self.frame.mark_dirty()
        self.refresh_elements(self.elements.GetFirstSelected())
        self.frame.announce(element.describe())

    def _on_element_colour(self, colour: dict) -> None:
        element = self._selected_element()
        if element is None:
            return
        element.color = colour
        self.frame.mark_dirty()
        self.refresh_elements(self.elements.GetFirstSelected())
        self.frame.announce("Colour " + col.describe(colour))

    def _on_element_text(self, event) -> None:
        if self._loading:
            return
        element = self._selected_element()
        if element is None:
            return
        element.text = self.element_text.GetValue()
        self.frame.mark_dirty()

    # -------------------------------------------------------------- alignment
    def _align(self, mode: str) -> None:
        element = self._selected_element()
        if element is None:
            self.frame.announce("Choose an element first.")
            return
        project = self.frame.project
        geometry = project.geometry()
        if mode == "centre":
            zone_width = {"front": geometry.trim_w, "back": geometry.trim_w,
                          "spine": geometry.spine_mm,
                          "canvas": geometry.total_w}.get(element.anchor,
                                                          geometry.trim_w)
            element.x_mm = round(max(0.0, (zone_width - element.w_mm) / 2.0), 2)
        elif mode == "left":
            element.x_mm = 0.0
        elif mode == "right":
            zone_width = {"front": geometry.trim_w, "back": geometry.trim_w,
                          "spine": geometry.spine_mm,
                          "canvas": geometry.total_w}.get(element.anchor,
                                                          geometry.trim_w)
            element.x_mm = round(max(0.0, zone_width - element.w_mm), 2)
        elif mode == "top":
            element.y_mm = round(geometry.bleed_mm, 2)
        elif mode == "bottom":
            element.y_mm = round(geometry.bleed_mm + geometry.trim_h
                                 - element.h_mm, 2)
        self.frame.mark_dirty()
        self.refresh_elements(self.elements.GetFirstSelected())
        words = {"centre": "centred horizontally",
                 "left": "moved to the left edge",
                 "right": "moved to the right edge",
                 "top": "moved to the top",
                 "bottom": "moved to the bottom"}[mode]
        self.frame.announce(f"{element.label or 'Element'} {words}. "
                            f"Left {element.abs_x_mm(geometry):.1f} mm, "
                            f"top {element.y_mm:.1f} mm.")

    def _on_align_centre(self, event) -> None:
        self._align("centre")

    def _on_align_left(self, event) -> None:
        self._align("left")

    def _on_align_right(self, event) -> None:
        self._align("right")

    def _on_align_top(self, event) -> None:
        self._align("top")

    def _on_align_bottom(self, event) -> None:
        self._align("bottom")
