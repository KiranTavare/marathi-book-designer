import tempfile
from pathlib import Path

from PIL import Image

import pdf_engine
import project as proj

work = Path(tempfile.mkdtemp())
source = work / "photo.jpg"
image = Image.new("RGB", (600, 400), (255, 255, 255))
for x in range(150, 450):
    for y in range(100, 300):
        image.putpixel((x, y), (200, 40, 60))
image.save(source, quality=95)

book = proj.Project.default()
book.details.title = "कलम फिरंदाज"
book.details.subtitle = "निबंध आणि कविता"
book.details.author = "किरण तवरे"
book.measured_pages = 97
# Rebuild the preset now that the title exists, the way the program does when
# the details change.
book.cover.elements = proj.build_preset("Classic centre", book)

picture = proj.CoverElement(kind="image", label="Front picture", anchor="front",
                            x_mm=20, y_mm=95, w_mm=100, h_mm=70)
picture.image_path = str(source)
# Put the picture at the back of the stack, the way a user would with Move down.
book.cover.elements.insert(0, picture)

pdf = work / "cover.pdf"
result, check = pdf_engine.export_cover(book, pdf, work / "guides.pdf")
print("work", work)
print("cmyk", check.cmyk_ops, "rgb", check.rgb_ops)
for element in book.cover.elements:
    print(element.kind, "|", element.label, "|", repr(element.text)[:40])
