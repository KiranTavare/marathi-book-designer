# Naynit Book Studio

An offline Windows program for setting the inside of a Marathi book and
designing its full-wrap cover, then writing both as print-ready CMYK PDFs. It is
built to be driven entirely from the keyboard by someone using NVDA or JAWS.

Everything runs on the machine. No internet, no account, no cloud.

---

## What it does

**Book interior**

- Trim sizes: A5, Demy 8vo, Crown 8vo, Royal 8vo, or any custom size in mm.
- Paper: NS Maplitho Cream, White Maplitho, Art Paper, at 60, 70, 80, 100, 130
  or 170 gsm, each with its own bulk factor.
- Sections: title page, copyright page, dedication, preface, auto-generated
  contents with real page numbers, chapters, poems, blank pages. Add, edit,
  delete and reorder them.
- Mirrored margins: the gutter is added to the outer margin, so the inner
  margin is wider and the text block is the same width on both sides of the
  spread. Page numbers alternate with it, roman numerals in the front matter.
- Chapters can start on a right-hand page, with a blank left-hand page inserted
  when needed.
- Body and heading type in Noto Serif and Noto Sans Devanagari, with HarfBuzz
  shaping, so conjuncts (जोडाक्षरे), matras and velantis stay joined.

**Cover**

- Spine width calculated from page count, paper bulk and gsm, plus 0.5 mm of
  glue, with a manual override for the number the press gives you.
- Full wrap: 3 mm bleed + back cover + spine + front cover + 3 mm bleed, with
  the spine and fold positions worked out for you.
- Elements are layers: the list runs from the back to the front, there is a
  Layer number for the chosen element, and Bring to front and Send to back.
- Elements: text, colour panels, a picture. Each one has numeric controls for
  left, top, width, height and font size in mm and points, plus Centre, Top,
  Bottom, Align left and Align right buttons. No dragging, ever.
- Shapes as elements: rectangle, ellipse, or a line of a chosen thickness,
  filled with any of the inks, and stacked like everything else.
- Text effects on a text element: letter spacing, line spacing, an outline
  in its own colour and width, and a shadow with its own colour and offset.
  WeasyPrint has no outline of its own, so the outline is drawn the old way:
  the same words in the outline colour nudged around the real ones, with the
  real words on top.
- A freehand brush: draw with the mouse on the cover, in any ink, at any
  thickness, with an eraser that paints the paper colour back on. The
  strokes are saved with the book, printed in CMYK, and Alt+B reads back
  what has been drawn. Removing the last stroke and clearing them all are
  buttons; drawing itself is the one thing here that needs a mouse.
- Pictures, worked on inside the program: crop by numbers, brightness, contrast
  and saturation, greyscale, blur in millimetres, a colour overlay, and removal
  of a background colour with a tolerance. Every one of those is a named number
  field, and Alt+I reads back what has been done to the chosen picture. Each
  picture is converted to CMYK before it reaches the PDF, so a photograph never
  puts RGB into the print file.
- Spine text, rotated 90 degrees, reading top-down or bottom-up, with its own
  size and colour, and a warning when the spine is under 6 mm.
- Back cover blurb, author bio, price and an ISBN barcode placeholder.
- Three layout presets: Classic centre, Modern split, Full image.
- Optional second copy of the cover with fold and trim guides, kept separate so
  the print file never contains guide lines.

**Colour**

- Every colour is a named ink with its CMYK values, e.g.
  "Navy Blue - C:100, M:80, Y:0, K:20".
- A colour contrast checker grades the pair from Excellent down to Poor and
  warns above 300% total ink.
- Both PDFs are written with DeviceCMYK operators only. The program reads the
  finished file back and tells you whether any RGB leaked in.

**Saving**

- The books live inside the program. There is no save dialog and no file to
  keep track of: the library lists them when the program starts, and Ctrl+S
  saves silently into the program's own folder. The work is also saved every
  two minutes and again when the window closes, so a crash cannot lose a book.
- A copy of a book can still be written out as a `.json` file and opened again
  on another machine, but that is the secondary route, not the normal one.
- The PDFs are only ever made when asked for, and the save box for a PDF is
  kept, because that file is what goes to the press.

---

## Where the books live

```
%APPDATA%\NaynitBookStudio\books\<id>.json    one file per book
%APPDATA%\NaynitBookStudio\settings.json      the book he was last in
%APPDATA%\NaynitBookStudio\log.txt            the log, and any crash
```

One file per book, in the same JSON the program has always written, with the
book's name and id added. Opening the program shows the library: the books
newest first, each line reading its name, title, author, page count and when it
was saved. Enter opens the chosen one; the same window has New book, Rename,
Delete, and Open a book from a file.

---

## Screen reader behaviour

- Every control is labelled, the tab order follows the reading order, and every
  action has a shortcut key. F1 lists them.
- Feedback goes to the status bar, and into NVDA itself when NVDA's controller
  client is available (it ships with NVDA, and the program looks for it in the
  program folder, `C:\Program Files\NVDA` and `System32`). JAWS reads the status
  bar and every dialog in the usual way.
- Alt+R, Read cover summary, prints the whole cover as structured text: trim,
  paper, page count, spine and where that number came from, the wrap size, the
  three zones, the background, every element with its position, size, colour and
  alignment, the spine text, the barcode, contrast against what is behind each
  piece of text, and whether anything sits in the bleed.

| Key | Action |
| --- | --- |
| Ctrl+N / Ctrl+O | New book / open a book from your library |
| Ctrl+S | Save the book inside the program |
| Ctrl+Shift+S / Ctrl+Shift+O | Save a copy as a file / open a book from a file |
| F3 | Rename this book |
| Ctrl+Shift+Delete | Delete this book from the program |
| Ctrl+E | Export the interior PDF |
| Ctrl+Shift+E | Export the cover PDF |
| Alt+1 / Alt+2 / Alt+3 | Book details / Book interior / Cover |
| Alt+R | Read cover summary |
| Alt+I | Read the picture summary for the chosen element |
| Alt+B | Read what has been drawn with the brush |
| Alt+C | Colour contrast checker |
| Alt+A | Add a book section |
| Ctrl+Shift+A | Add a cover element |
| Ctrl+Delete | Delete the selected section or element |
| Ctrl+Up / Ctrl+Down | Move the selected item up / down |
| Ctrl+Shift+Up / Ctrl+Shift+Down | Bring the chosen cover element to the front / send it to the back |
| Alt+P | Count the pages |
| F1 / F2 | Shortcut list / About |

---

## Running it from source

Windows, Python 3.12:

```
python -m pip install -r requirements.txt
python main.py
```

`python selftest.py <folder>` builds a sample 97-page book and checks both PDFs
without opening a window. That is also how the Windows build checks itself:

```
NaynitBookStudio.exe --selftest <folder>
```

---

## Building the single .exe

PyInstaller cannot cross-compile, so the .exe has to be built on Windows. Two
ways:

**On a Windows machine you own**

```
python -m pip install -r requirements.txt pyinstaller pefile
python tools\collect_dlls.py C:\msys64\ucrt64\bin
python -m PyInstaller --noconfirm naynit-book-studio.spec
```

The result is `dist\NaynitBookStudio.exe`, one file, around 60-90 MB.
`collect_dlls.py` is the step that makes it self-contained: it copies the
Pango DLLs, and everything those DLLs need, into `dlls/`, and the spec puts
them inside the .exe. Without it the .exe would start and then fail the first
time it tried to make a PDF.

**With GitHub Actions, which needs no Windows machine**

`.github/workflows/build-exe.yml` builds on a `windows-latest` runner, runs the
self test on the finished .exe, and then:

- keeps the .exe as a downloadable artifact of the run (Actions tab, the run,
  Artifacts, `NaynitBookStudio-windows`); artifacts need you to be signed in
  to GitHub;
- if you pushed a tag such as `v1.0`, also attaches the .exe to a GitHub
  Release, which anyone can download without signing in.

Start it from the Actions tab with "Run workflow", or:

```
git tag v1.0
git push origin v1.0
```

The first build takes about five minutes. Nothing else is needed on the user's
machine: no Python, no GTK, no Ghostscript.

---

## The PDF engine, and what it costs to package

The PDFs are made with **WeasyPrint**, which lays out HTML and CSS and shapes
text with Pango. That matters more than anything else here: Pango is the engine
GTK uses for Devanagari, so conjuncts, matras, velantis and the headstroke come
out the way a Marathi book needs. Colours are written with `device-cmyk()`, so
the PDF stores ink percentages directly and no conversion step is needed; the
export reads its own file back and reports whether any RGB got in.

An earlier version of this program drew the pages with **fpdf2** and HarfBuzz
instead, because that stack packs into a single .exe with nothing but pip
wheels. It was abandoned after looking at the output: fpdf2 2.8.x misplaces the
glyphs HarfBuzz returns for Devanagari, which lifts the headstroke off the
letters and tears the last matra off a word. Correct type beats convenient
packaging, so the engine went back to the one the specification named.

The price is on the build, not on the user:

- WeasyPrint needs Pango, Cairo, HarfBuzz and GLib as **native DLLs**. They are
  not pip packages. On Windows they come from the MSYS2 GTK runtime, which is
  what WeasyPrint's own Windows build uses, and the workflow installs them on
  the runner.
- WeasyPrint opens those DLLs at run time rather than importing them, so
  PyInstaller cannot see them on its own. `tools/collect_dlls.py` follows their
  imports and copies the whole set into `dlls/`, and the spec packs that folder
  into the .exe.
- Inside the .exe the DLLs sit next to the program's own files, and the runtime
  hook hands that folder to Windows with `os.add_dll_directory`. WeasyPrint
  skips its own version of that step when it notices it is frozen, which is why
  the hook does it explicitly.
- A one-file build of this stack is large, roughly 150 to 250 MB, and the first
  start takes a few seconds while the bundle unpacks itself. The user still
  installs nothing: no Python, no GTK, no Ghostscript.

## Known limits

- **The barcode is a placeholder.** It draws a box saying "BARCODE PLACEHOLDER"
  with the ISBN inside, in the size a real EAN-13 needs. A real barcode has to be
  generated and pasted over it before printing.
- **Pictures stay in their own colour space.** A JPEG or PNG placed on the cover
  is RGB, and the program says so in the export message. Ask the press to
  convert it, or supply a CMYK file.
- **The spine is an estimate.** Page count × paper caliper + 0.5 mm glue is a
  good estimate, not a measurement. The press's figure always wins, which is
  what the manual override is for.
- **No hyphenation.** Marathi words are not broken at line ends, so a long word
  moves to the next line whole. Conjuncts are never split, because only spaces
  are break opportunities.

---

## Files

| File | What it is |
| --- | --- |
| `main.py` | the window, menus, shortcut keys, saving and exporting |
| `ui_details.py` | the Book details page |
| `ui_interior.py` | the Book interior page |
| `ui_cover.py` | the Cover page |
| `ui_dialogs.py` | colour, contrast, cover summary, section and element dialogs |
| `announce.py` | speaking to NVDA, and the status bar fallback |
| `calculations.py` | trim sizes, paper, spine, bleed geometry, contrast maths |
| `colors.py` | named CMYK inks and the readability check |
| `project.py` | the book project, JSON save and load, cover presets |
| `interior_weasy.py` | the book as HTML and CSS, then printed to PDF |
| `cover_weasy.py` | the full-wrap cover and the guides copy |
| `pdf_engine.py` | export, warnings, and the CMYK read-back check |
| `summary.py` | the cover summary text |
| `fonts.py` | finds and registers the Devanagari fonts |
| `selftest.py` | builds a sample book and checks both PDFs |
| `tools/collect_dlls.py` | copies the Pango DLLs the .exe must carry |
| `assets/fonts/` | Noto Serif and Noto Sans Devanagari, regular and bold |
| `naynit-book-studio.spec` | PyInstaller recipe |
| `.github/workflows/build-exe.yml` | the Windows build |

The fonts are Noto, by Google, under the SIL Open Font Licence, which allows
them to be bundled and redistributed with this program.
