import sys
sys.path.insert(0, "/workspace/book-designer")
import project as proj, cover_weasy, colors as col, summary

PIC = "/workspace/book-designer/assets/showcase-candle.jpg"

p = proj.Project()
d = p.details
d.title = "कलम फिरंदाज"
d.subtitle = "कवितासंग्रह"
d.author = "किरण तावरे"
d.publisher = "नयनीत प्रकाशन"
d.place = "औरंगाबाद"
d.year = "२०२६"
d.isbn = "978-93-0000-00-0"
d.price = "₹ २५०"
d.blurb = ("एका काळ्या रात्रीतला दिवा, आणि त्याभोवती फिरणारं कलम. "
           "या संग्रहातल्या कविता शब्द शोधतात, हरवतात आणि पुन्हा सापडतात.")
d.author_bio = "किरण तावरे यांचा हा पहिला काव्यसंग्रह."

p.interior.paper_name = "NS Maplitho Cream"
p.interior.gsm = 80
p.measured_pages = 192

p.cover.background = col.make_color("Rich Black")
p.cover.font_family = "tiro"
p.cover.spine_mode = "custom"
p.cover.spine_title = "कलम फिरंदाज"
p.cover.spine_author = "नयनीत प्रकाशन"
p.cover.spine_font_pt = 10
p.cover.spine_color = col.make_color("Gold")
p.cover.show_barcode = True
p.cover.barcode_x_mm = 3 + 148 - 38 - 12
p.cover.barcode_y_mm = 3 + 210 - 21 - 12

gold = col.make_color("Gold")
cream = col.make_color("Cream")


def text(label, body, anchor, x, y, w, h, pt, colour, align="center",
         valign="middle", font="", bold=False, spacing=0.0, leading=100.0):
    e = proj.CoverElement(kind="text", label=label, text=body, anchor=anchor,
                          x_mm=x, y_mm=y, w_mm=w, h_mm=h, font_pt=pt,
                          bold=bold, color=colour, align=align, valign=valign)
    e.font_key = font
    e.letter_spacing_pt = spacing
    e.line_spacing_pct = leading
    return e


picture = proj.CoverElement(kind="image", label="Candle picture", anchor="front",
                            image_path=PIC, x_mm=0, y_mm=0, w_mm=151, h_mm=216)
picture.crop_left_pct = 15
picture.crop_top_pct = 0
picture.crop_w_pct = 70
picture.crop_h_pct = 66.5
picture.contrast = 22
picture.blur_mm = 1.5
picture.edge_fade_pct = 22
picture.bg_color = col.make_color("Black")
picture.bg_tolerance = 20

p.cover.elements = [
    picture,
    text("Kicker", "कवितासंग्रह", "front", 12, 10, 124, 8, 11, cream, font="mukta"),
    text("Title", "कलम फिरंदाज", "front", 10, 18, 128, 22, 34, gold, font="rozha"),
    text("Author", "किरण तावरे", "front", 12, 46, 124, 10, 15, cream, font="tiro"),
    text("Publisher", "नयनीत प्रकाशन", "front", 12, 58, 124, 7, 9, gold, font="mukta"),

    text("Back title", "कलम फिरंदाज", "back", 14, 40, 120, 12, 18, gold,
         font="rozha", align="left"),
    text("Blurb", d.blurb, "back", 14, 62, 120, 28, 12, cream,
         font="tiro", align="left", valign="top", leading=145.0),
    proj.CoverElement(kind="shape", label="Gold rule", anchor="back",
                      shape="line", x_mm=14, y_mm=82, w_mm=40, h_mm=1,
                      line_width_mm=0.5, color=gold),
    text("Quote", "शब्द हरवतो तेव्हा कविता सुरू होते.", "back", 14, 90, 120, 18,
         14, gold, font="rozha", align="left", valign="top", leading=125.0),
    proj.CoverElement(kind="shape", label="Gold rule 2", anchor="back",
                      shape="line", x_mm=14, y_mm=110, w_mm=40, h_mm=1,
                      line_width_mm=0.5, color=gold),
    text("Author bio", d.author_bio, "back", 14, 118, 120, 18, 10, cream,
         font="tiro", align="left", valign="top", leading=135.0),
    text("Back publisher", "नयनीत प्रकाशन, औरंगाबाद", "back", 14, 168, 120, 8,
         10, gold, font="mukta", align="left"),
    text("Price", "₹ २५०", "back", 14, 180, 120, 8, 10, cream,
         font="mukta", align="left"),
]

print("spine mm:", round(p.geometry().spine_mm, 2))
print(summary.spine_report(p))
cover_weasy.render(p, "/tmp/cover-showcase.pdf")
p.save("/tmp/cover-showcase.json")
print("written")
