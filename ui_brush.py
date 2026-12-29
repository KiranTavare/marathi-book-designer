"""ui_brush.py -- the drawing area for freehand brush strokes on the cover.

The brush is the one part of this program that needs a pointing device: drawing
with a mouse is what a brush is. Everything around it stays keyboard work - the
colour, the thickness, the eraser, removing the last stroke, clearing all of
them, and reading back what has been drawn - and the strokes themselves are
saved in the book, drawn into the PDF in CMYK, and described in words when
asked.

A stroke is a list of points in millimetres on the full wrap, so it means the
same thing at any window size and at any zoom.
"""

from __future__ import annotations

import wx

import colors as col

CANVAS_NAME = "Drawing area, mouse only: draw on the cover here"


class BrushCanvas(wx.Control):
    """A small picture of the cover that you can draw on with the mouse."""

    def __init__(self, parent, frame, width: int = 560, height: int = 400):
        # A wx.Control rather than a bare panel, so the name below reaches
        # Windows as the control's accessible name and a screen reader can
        # land on it and hear what it is.
        super().__init__(parent, size=(width, height),
                         style=wx.FULL_REPAINT_ON_RESIZE)
        self.frame = frame
        self.SetName(CANVAS_NAME)
        self.SetLabel(CANVAS_NAME)
        self.SetBackgroundStyle(wx.BG_STYLE_PAINT)
        self._drawing = False
        self._last_point = None
        self.Bind(wx.EVT_PAINT, self._on_paint)
        self.Bind(wx.EVT_SIZE, lambda event: self.Refresh())
        self.Bind(wx.EVT_LEFT_DOWN, self._on_down)
        self.Bind(wx.EVT_MOTION, self._on_motion)
        self.Bind(wx.EVT_LEFT_UP, self._on_up)
        self.Bind(wx.EVT_LEAVE_WINDOW, self._on_up)

    # -- geometry ----------------------------------------------------------
    def _geometry(self):
        return self.frame.project.geometry()

    def _scale(self) -> float:
        """Millimetres to pixels for this window."""
        geometry = self._geometry()
        width, height = self.GetClientSize()
        if geometry.total_w <= 0 or geometry.total_h <= 0:
            return 1.0
        return min(width / geometry.total_w, height / geometry.total_h)

    def _to_mm(self, x: int, y: int) -> tuple[float, float]:
        scale = self._scale() or 1.0
        return (x / scale, y / scale)

    # -- painting ----------------------------------------------------------
    def _on_paint(self, event) -> None:
        dc = wx.AutoBufferedPaintDC(self)
        dc.SetBackground(wx.Brush(wx.Colour(250, 247, 240)))
        dc.Clear()
        geometry = self._geometry()
        scale = self._scale()
        cover = self.frame.project.cover

        # The paper of the cover itself.
        paper = col.as_rgb(cover.background)
        dc.SetBrush(wx.Brush(wx.Colour(*[int(round(v * 255)) for v in paper])))
        dc.SetPen(wx.Pen(wx.Colour(180, 180, 180)))
        dc.DrawRectangle(0, 0, int(geometry.total_w * scale),
                         int(geometry.total_h * scale))

        # Where the spine and the folds are, so a sighted designer can see them.
        dc.SetPen(wx.Pen(wx.Colour(200, 200, 200), 1, wx.PENSTYLE_DOT))
        for x in (geometry.back_x, geometry.spine_x,
                  geometry.spine_x + geometry.spine_mm):
            dc.DrawLine(int(x * scale), 0, int(x * scale),
                        int(geometry.total_h * scale))

        for stroke in cover.strokes:
            self._draw_stroke(dc, stroke, scale)

        dc.SetTextForeground(wx.Colour(90, 90, 90))
        dc.DrawText(f"{geometry.total_w:.0f} by {geometry.total_h:.0f} mm",
                    4, int(geometry.total_h * scale) + 4)

    def _draw_stroke(self, dc, stroke: dict, scale: float) -> None:
        points = stroke.get("points") or []
        if len(points) < 2:
            return
        width = max(1, int(round(float(stroke.get("width_mm", 1.0)) * scale)))
        if stroke.get("erase"):
            colour = col.as_rgb(self.frame.project.cover.background)
        else:
            colour = col.as_rgb(stroke.get("colour") or {})
        dc.SetPen(wx.Pen(wx.Colour(*[int(round(v * 255)) for v in colour]),
                         width, wx.PENSTYLE_SOLID))
        dc.SetBrush(wx.TRANSPARENT_BRUSH)
        dc.DrawLines([(int(x * scale), int(y * scale)) for x, y in points])

    # -- drawing with the mouse -------------------------------------------
    def _on_down(self, event) -> None:
        self._drawing = True
        self._last_point = self._to_mm(event.GetX(), event.GetY())
        self._add_point(self._last_point, new_stroke=True)

    def _on_motion(self, event) -> None:
        if not self._drawing or not event.LeftIsDown():
            return
        point = self._to_mm(event.GetX(), event.GetY())
        if self._last_point is not None:
            gap = abs(point[0] - self._last_point[0]) + abs(
                point[1] - self._last_point[1])
            if gap < 0.4:
                return
        self._last_point = point
        self._add_point(point, new_stroke=False)

    def _on_up(self, event) -> None:
        if not self._drawing:
            return
        self._drawing = False
        self._last_point = None
        cover = self.frame.project.cover
        self.frame.mark_dirty()
        self.Refresh()
        count = len(cover.strokes)
        last = cover.strokes[-1] if cover.strokes else None
        if last is not None:
            self.frame.announce(
                f"Stroke finished. {len(last['points'])} points, "
                f"{last['width_mm']:g} millimetres wide, "
                f"{'eraser' if last.get('erase') else col.name_of(last['colour'])}. "
                f"{count} strokes on the cover now.")

    def _add_point(self, point, new_stroke: bool) -> None:
        cover = self.frame.project.cover
        panel = self.frame.cover_panel
        if new_stroke or not cover.strokes:
            cover.strokes.append({
                "colour": dict(panel.brush_colour.colour),
                "width_mm": float(panel.brush_width.GetValue()),
                "erase": bool(panel.eraser.GetValue()),
                "points": [[round(point[0], 2), round(point[1], 2)]],
            })
        else:
            cover.strokes[-1]["points"].append(
                [round(point[0], 2), round(point[1], 2)])
        self.Refresh()


def describe_strokes(cover) -> str:
    """What has been drawn, in words."""
    strokes = cover.strokes or []
    if not strokes:
        return "Nothing drawn on the cover yet."
    drawn = [s for s in strokes if not s.get("erase")]
    erased = [s for s in strokes if s.get("erase")]
    bits = [f"{len(strokes)} strokes on the cover"]
    if drawn:
        inks = []
        for stroke in drawn:
            name = col.name_of(stroke.get("colour") or {})
            if name not in inks:
                inks.append(name)
        widths = [float(s.get("width_mm", 1)) for s in drawn]
        bits.append(f"{len(drawn)} of them drawing, in {', '.join(inks)}")
        bits.append(f"from {min(widths):g} to {max(widths):g} millimetres wide")
        xs = [p[0] for s in drawn for p in s["points"]]
        ys = [p[1] for s in drawn for p in s["points"]]
        if xs and ys:
            bits.append(f"reaching {max(xs) - min(xs):.0f} millimetres across "
                        f"and {max(ys) - min(ys):.0f} millimetres down")
    if erased:
        bits.append(f"{len(erased)} eraser strokes")
    return ", ".join(bits) + "."
