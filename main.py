"""
main.py -- Naynit Book Studio.

An offline Windows program for setting the inside of a Marathi book and
designing its full-wrap cover, built to be driven entirely from the keyboard by
someone using NVDA or JAWS.

Run it with:      python main.py
Build the .exe:   see README.md, or the GitHub Actions workflow in
                  .github/workflows/build-exe.yml
"""

from __future__ import annotations

import os
import sys
import traceback
from pathlib import Path

import wx

import a11y
import announce
import fonts
import interior_weasy
import pdf_engine
import project as proj
import summary
import store as library
import ui_cover
import ui_details
import ui_dialogs
import ui_interior

APP_NAME = "Naynit Book Studio"

# Menu command ids
ID_NEW = wx.ID_NEW
ID_OPEN = wx.ID_OPEN
ID_SAVE = wx.ID_SAVE
ID_SAVE_AS = wx.ID_SAVEAS
ID_EXIT = wx.ID_EXIT
ID_EXPORT_INTERIOR = wx.NewIdRef()
ID_EXPORT_COVER = wx.NewIdRef()
ID_RENAME_BOOK = wx.NewIdRef()
ID_DELETE_BOOK = wx.NewIdRef()
ID_EXPORT_PROJECT = wx.NewIdRef()
ID_IMPORT_PROJECT = wx.NewIdRef()
ID_ADD_SECTION = wx.NewIdRef()
ID_ADD_ELEMENT = wx.NewIdRef()
ID_DELETE_SELECTED = wx.NewIdRef()
ID_MOVE_UP = wx.NewIdRef()
ID_MOVE_DOWN = wx.NewIdRef()
ID_BRING_FRONT = wx.NewIdRef()
ID_SEND_BACK = wx.NewIdRef()
ID_PAGE_DETAILS = wx.NewIdRef()
ID_PAGE_INTERIOR = wx.NewIdRef()
ID_PAGE_COVER = wx.NewIdRef()
ID_SUMMARY = wx.NewIdRef()
ID_PICTURE_SUMMARY = wx.NewIdRef()
ID_READ_DRAWING = wx.NewIdRef()
ID_CONTRAST = wx.NewIdRef()
ID_COUNT_PAGES = wx.NewIdRef()
ID_SHORTCUTS = wx.NewIdRef()
ID_ABOUT = wx.NewIdRef()

SHORTCUTS: list[tuple[str, int, int, str]] = [
    ("Ctrl+N", wx.ACCEL_CTRL, ID_NEW, "New book"),
    ("Ctrl+O", wx.ACCEL_CTRL, ID_OPEN, "Open a book from your library"),
    ("Ctrl+S", wx.ACCEL_CTRL, ID_SAVE, "Save the book inside the program"),
    ("Ctrl+Shift+S", wx.ACCEL_CTRL | wx.ACCEL_SHIFT, ID_EXPORT_PROJECT,
     "Save a copy of the book as a file"),
    ("Ctrl+Shift+O", wx.ACCEL_CTRL | wx.ACCEL_SHIFT, ID_IMPORT_PROJECT,
     "Open a book from a file"),
    ("F3", wx.ACCEL_NORMAL, ID_RENAME_BOOK, "Rename this book"),
    ("Ctrl+Shift+Delete", wx.ACCEL_CTRL | wx.ACCEL_SHIFT, ID_DELETE_BOOK,
     "Delete this book from the program"),
    ("Ctrl+E", wx.ACCEL_CTRL, ID_EXPORT_INTERIOR, "Export the interior PDF"),
    ("Ctrl+Shift+E", wx.ACCEL_CTRL | wx.ACCEL_SHIFT, ID_EXPORT_COVER,
     "Export the cover PDF"),
    ("Alt+1", wx.ACCEL_ALT, ID_PAGE_DETAILS, "Go to Book details"),
    ("Alt+2", wx.ACCEL_ALT, ID_PAGE_INTERIOR, "Go to Book interior"),
    ("Alt+3", wx.ACCEL_ALT, ID_PAGE_COVER, "Go to Cover"),
    ("Alt+R", wx.ACCEL_ALT, ID_SUMMARY, "Read cover summary"),
    ("Alt+I", wx.ACCEL_ALT, ID_PICTURE_SUMMARY,
     "Read the picture summary for the chosen element"),
    ("Alt+B", wx.ACCEL_ALT, ID_READ_DRAWING,
     "Read what has been drawn with the brush"),
    ("Alt+C", wx.ACCEL_ALT, ID_CONTRAST, "Colour contrast checker"),
    ("Alt+A", wx.ACCEL_ALT, ID_ADD_SECTION, "Add a book section"),
    ("Ctrl+Shift+A", wx.ACCEL_CTRL | wx.ACCEL_SHIFT, ID_ADD_ELEMENT,
     "Add a cover element"),
    ("Ctrl+Delete", wx.ACCEL_CTRL, ID_DELETE_SELECTED,
     "Delete the selected section or element"),
    ("Ctrl+Up", wx.ACCEL_CTRL, ID_MOVE_UP, "Move the selected item up"),
    ("Ctrl+Down", wx.ACCEL_CTRL, ID_MOVE_DOWN, "Move the selected item down"),
    ("Ctrl+Shift+Up", wx.ACCEL_CTRL | wx.ACCEL_SHIFT, ID_BRING_FRONT,
     "Bring the selected cover element to the front"),
    ("Ctrl+Shift+Down", wx.ACCEL_CTRL | wx.ACCEL_SHIFT, ID_SEND_BACK,
     "Send the selected cover element to the back"),
    ("Alt+P", wx.ACCEL_ALT, ID_COUNT_PAGES, "Count the pages"),
    ("F1", wx.ACCEL_NORMAL, ID_SHORTCUTS, "This list of shortcuts"),
    ("F2", wx.ACCEL_NORMAL, ID_ABOUT, "About this program"),
]


def log_path() -> Path:
    base = os.environ.get("APPDATA") or str(Path.home())
    folder = Path(base) / "NaynitBookStudio"
    folder.mkdir(parents=True, exist_ok=True)
    return folder / "log.txt"


def write_crash(error: BaseException) -> Path:
    path = log_path()
    with open(path, "a", encoding="utf-8") as handle:
        handle.write("\n---- crash ----\n")
        handle.write("".join(traceback.format_exception(
            type(error), error, error.__traceback__)))
    return path


class MainFrame(wx.Frame):
    def __init__(self, open_library_at_start: bool = True):
        super().__init__(None, title=APP_NAME, size=(1060, 780))
        self.store = library.ProjectStore()
        self.open_library_at_start = open_library_at_start
        self.project = proj.Project.default()
        self.dirty = False
        self.last_dir = str(Path.home())

        self.announcer = announce.Announcer(self._set_status)
        self.CreateStatusBar(2)
        self.SetStatusWidths([-3, -1])
        self.SetStatusText("Ready", 1)

        self._build_menu()
        self._build_body()
        self.SetAcceleratorTable(wx.AcceleratorTable(
            [(flags, self._keycode(keys), command)
             for keys, flags, command, _description in SHORTCUTS]))

        self.timer = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, self._on_timer, self.timer)
        self.timer.Start(120000)
        self.Bind(wx.EVT_CLOSE, self._on_close)

        self._restore_session()
        # The books are the first thing he meets, but only once the window is
        # really up: a dialog opened from inside a constructor has no parent to
        # sit on yet.
        if self.open_library_at_start and self.store.list():
            wx.CallLater(300, self.show_library)
        self.announce(
            f"{APP_NAME} ready. {self.project.book_title()}. "
            f"Press F1 for the list of shortcut keys.", interrupt=True)

    # ------------------------------------------------------------------ build
    def _keycode(self, keys: str) -> int:
        key = keys.split("+")[-1]
        special = {"Delete": wx.WXK_DELETE, "Up": wx.WXK_UP, "Down": wx.WXK_DOWN,
                   "Left": wx.WXK_LEFT, "Right": wx.WXK_RIGHT,
                   "F1": wx.WXK_F1, "F2": wx.WXK_F2, "F3": wx.WXK_F3}
        if key in special:
            return special[key]
        return ord(key.upper())

    def _build_menu(self) -> None:
        menu_bar = wx.MenuBar()

        file_menu = wx.Menu()
        file_menu.Append(ID_NEW, "New book\tCtrl+N")
        file_menu.Append(ID_OPEN, "Open book...\tCtrl+O")
        file_menu.Append(ID_SAVE, "Save book\tCtrl+S")
        file_menu.Append(ID_RENAME_BOOK, "Rename book...\tF3")
        file_menu.Append(ID_DELETE_BOOK,
                         "Delete book...\tCtrl+Shift+Delete")
        file_menu.AppendSeparator()
        file_menu.Append(ID_EXPORT_PROJECT,
                         "Save a copy as a file...\tCtrl+Shift+S")
        file_menu.Append(ID_IMPORT_PROJECT,
                         "Open a book from a file...\tCtrl+Shift+O")
        file_menu.AppendSeparator()
        file_menu.Append(ID_EXPORT_INTERIOR, "Export interior PDF...\tCtrl+E")
        file_menu.Append(ID_EXPORT_COVER, "Export cover PDF...\tCtrl+Shift+E")
        file_menu.AppendSeparator()
        file_menu.Append(ID_EXIT, "Exit\tAlt+F4")
        menu_bar.Append(file_menu, "File")

        edit_menu = wx.Menu()
        edit_menu.Append(ID_ADD_SECTION, "Add book section...\tAlt+A")
        edit_menu.Append(ID_ADD_ELEMENT, "Add cover element...\tCtrl+Shift+A")
        edit_menu.Append(ID_DELETE_SELECTED,
                         "Delete selected item\tCtrl+Delete")
        edit_menu.Append(ID_MOVE_UP, "Move selected item up\tCtrl+Up")
        edit_menu.Append(ID_MOVE_DOWN, "Move selected item down\tCtrl+Down")
        edit_menu.Append(ID_BRING_FRONT,
                         "Bring element to front\tCtrl+Shift+Up")
        edit_menu.Append(ID_SEND_BACK,
                         "Send element to back\tCtrl+Shift+Down")
        menu_bar.Append(edit_menu, "Edit")

        view_menu = wx.Menu()
        view_menu.Append(ID_PAGE_DETAILS, "Book details\tAlt+1")
        view_menu.Append(ID_PAGE_INTERIOR, "Book interior\tAlt+2")
        view_menu.Append(ID_PAGE_COVER, "Cover\tAlt+3")
        view_menu.AppendSeparator()
        view_menu.Append(ID_SUMMARY, "Read cover summary\tAlt+R")
        view_menu.Append(ID_PICTURE_SUMMARY,
                         "Read picture summary\tAlt+I")
        view_menu.Append(ID_READ_DRAWING, "Read the drawing\tAlt+B")
        view_menu.Append(ID_CONTRAST, "Colour contrast checker\tAlt+C")
        menu_bar.Append(view_menu, "View")

        tools_menu = wx.Menu()
        tools_menu.Append(ID_COUNT_PAGES, "Count pages\tAlt+P")
        menu_bar.Append(tools_menu, "Tools")

        help_menu = wx.Menu()
        help_menu.Append(ID_SHORTCUTS, "Keyboard shortcuts\tF1")
        help_menu.Append(ID_ABOUT, "About\tF2")
        menu_bar.Append(help_menu, "Help")

        self.SetMenuBar(menu_bar)
        self.Bind(wx.EVT_MENU, lambda event: self.new_book(), id=ID_NEW)
        self.Bind(wx.EVT_MENU, lambda event: self.open_book(), id=ID_OPEN)
        self.Bind(wx.EVT_MENU, lambda event: self.save_book(), id=ID_SAVE)
        self.Bind(wx.EVT_MENU, lambda event: self.rename_book(),
                  id=ID_RENAME_BOOK)
        self.Bind(wx.EVT_MENU, lambda event: self.delete_book(),
                  id=ID_DELETE_BOOK)
        self.Bind(wx.EVT_MENU, lambda event: self.export_project_file(),
                  id=ID_EXPORT_PROJECT)
        self.Bind(wx.EVT_MENU, lambda event: self.import_project_file(),
                  id=ID_IMPORT_PROJECT)
        self.Bind(wx.EVT_MENU, lambda event: self.export_interior(),
                  id=ID_EXPORT_INTERIOR)
        self.Bind(wx.EVT_MENU, lambda event: self.export_cover(),
                  id=ID_EXPORT_COVER)
        self.Bind(wx.EVT_MENU, lambda event: self.Close(), id=ID_EXIT)
        self.Bind(wx.EVT_MENU, lambda event: self.add_section(), id=ID_ADD_SECTION)
        self.Bind(wx.EVT_MENU, lambda event: self.add_element(),
                  id=ID_ADD_ELEMENT)
        self.Bind(wx.EVT_MENU, lambda event: self.delete_selected(),
                  id=ID_DELETE_SELECTED)
        self.Bind(wx.EVT_MENU, lambda event: self.move_selected(-1),
                  id=ID_MOVE_UP)
        self.Bind(wx.EVT_MENU, lambda event: self.move_selected(1),
                  id=ID_MOVE_DOWN)
        self.Bind(wx.EVT_MENU, lambda event: self.cover_panel.move_to_layer(
            len(self.project.cover.elements) - 1), id=ID_BRING_FRONT)
        self.Bind(wx.EVT_MENU, lambda event: self.cover_panel.move_to_layer(0),
                  id=ID_SEND_BACK)
        self.Bind(wx.EVT_MENU, lambda event: self.show_page(0), id=ID_PAGE_DETAILS)
        self.Bind(wx.EVT_MENU, lambda event: self.show_page(1), id=ID_PAGE_INTERIOR)
        self.Bind(wx.EVT_MENU, lambda event: self.show_page(2), id=ID_PAGE_COVER)
        self.Bind(wx.EVT_MENU, lambda event: self.read_cover_summary(),
                  id=ID_SUMMARY)
        self.Bind(wx.EVT_MENU, lambda event: self.read_picture_summary(),
                  id=ID_PICTURE_SUMMARY)
        self.Bind(wx.EVT_MENU, lambda event: self.read_drawing(),
                  id=ID_READ_DRAWING)
        self.Bind(wx.EVT_MENU, lambda event: self.contrast_check(),
                  id=ID_CONTRAST)
        self.Bind(wx.EVT_MENU, lambda event: self.count_pages(), id=ID_COUNT_PAGES)
        self.Bind(wx.EVT_MENU, lambda event: self.show_shortcuts(),
                  id=ID_SHORTCUTS)
        self.Bind(wx.EVT_MENU, lambda event: self.show_about(), id=ID_ABOUT)

    def _build_body(self) -> None:
        panel = wx.Panel(self)
        outer = wx.BoxSizer(wx.VERTICAL)
        self.notebook = wx.Notebook(panel)
        a11y.name_control(self.notebook, "Pages of the book")
        self.details_panel = ui_details.DetailsPanel(self.notebook, self)
        self.interior_panel = ui_interior.InteriorPanel(self.notebook, self)
        self.cover_panel = ui_cover.CoverPanel(self.notebook, self)
        self.notebook.AddPage(self.details_panel, "Book details")
        self.notebook.AddPage(self.interior_panel, "Book interior")
        self.notebook.AddPage(self.cover_panel, "Cover")
        self.notebook.Bind(wx.EVT_NOTEBOOK_PAGE_CHANGED, self._on_page_changed)
        outer.Add(self.notebook, 1, wx.EXPAND | wx.ALL, 4)
        panel.SetSizer(outer)

    # ------------------------------------------------------------- announcing
    def _set_status(self, text: str) -> None:
        self.SetStatusText(text[:250], 0)

    def announce(self, text: str, interrupt: bool = False) -> None:
        self.announcer.speak(text, interrupt=interrupt)

    def mark_dirty(self) -> None:
        self.dirty = True
        self._update_title()

    def _update_title(self) -> None:
        name = self.project.book_name or self.project.book_title()
        mark = "*" if self.dirty else ""
        self.SetTitle(f"{APP_NAME} - {name}{mark}")
        self.SetStatusText(("Unsaved changes" if self.dirty else "Saved"), 1)

    # -------------------------------------------------------------- project IO
    def _restore_session(self) -> None:
        """Start in his library, the way a phone app opens on its projects.

        The books live inside the program now, so the first thing on screen is
        the list of them. With no books at all, a new one is started straight
        away rather than showing an empty list.
        """
        self.store.import_old_autosave()
        entries = self.store.list()
        if not entries:
            self.project = self.store.create()
        else:
            book_id = self.store.last_id() or entries[0].book_id
            try:
                self.project = self.store.load(book_id)
            except Exception:
                self.project = self.store.create()
        self.dirty = False
        self.refresh_all()

    def refresh_all(self) -> None:
        self.details_panel.load()
        self.interior_panel.load()
        self.cover_panel.load()
        self._update_title()

    def refresh_cover(self) -> None:
        self.cover_panel.refresh_labels()
        self.cover_panel.refresh_elements()

    def show_library(self) -> None:
        """The list of books. Returns True when a book was chosen or started."""
        dialog = ui_dialogs.LibraryDialog(
            self, self.store, self.project.book_id or self.store.last_id())
        count = len(dialog.entries)
        self.announce(f"Your books. {count} books.", interrupt=True)
        answer = dialog.ShowModal()
        chosen = dialog.chosen_id
        wants_new = dialog.wants_new
        wants_import = dialog.wants_import
        dialog.Destroy()
        if wants_new:
            self.new_book()
            return True
        if wants_import:
            self.import_project_file()
            return True
        if answer == wx.ID_OK and chosen:
            self.open_chosen(chosen)
            return True
        return False

    def open_chosen(self, book_id: str) -> None:
        try:
            self.project = self.store.load(book_id)
        except Exception as error:
            self._show_error("The book could not be opened", error)
            return
        self.dirty = False
        self.refresh_all()
        self.announce(
            f"{self.project.book_name or self.project.book_title()}. "
            f"{self.project.measured_pages} pages. "
            f"{self.project.book_title()}.", interrupt=True)

    def new_book(self) -> None:
        try:
            self.project = self.store.create()
        except Exception as error:
            self._show_error("A new book could not be made", error)
            return
        self.dirty = False
        self.refresh_all()
        self.announce("New book started. Fill in the book details first, "
                      "then set the trim size on the Book interior page.",
                      interrupt=True)

    def open_book(self) -> None:
        self.show_library()

    def save_book(self) -> bool:
        """Save into the program's own store. No question, no file name."""
        try:
            entry = self.store.save(self.project)
        except Exception as error:
            self._show_error("The book could not be saved", error)
            return False
        self.dirty = False
        self._update_title()
        self.announce(f"Saved in the program as {entry.name}.", interrupt=True)
        return True

    def rename_book(self) -> None:
        if not self.project.book_id:
            return
        current = self.project.book_name or self.project.book_title()
        dialog = wx.TextEntryDialog(
            self, "New name for this book", "Rename book", current)
        if dialog.ShowModal() != wx.ID_OK:
            dialog.Destroy()
            return
        new_name = dialog.GetValue().strip()
        dialog.Destroy()
        if not new_name:
            return
        self.store.rename(self.project.book_id, new_name)
        self.project.book_name = new_name
        self._update_title()
        self.announce(f"Book renamed to {new_name}.", interrupt=True)

    def delete_book(self) -> None:
        if not self.project.book_id:
            return
        name = self.project.book_name or self.project.book_title()
        answer = wx.MessageDialog(
            self,
            f"Delete the book \"{name}\"?\n\n"
            "This removes it from the program for good. PDFs you have already "
            "exported are not touched.",
            "Delete book", wx.YES_NO | wx.NO_DEFAULT | wx.ICON_WARNING)
        reply = answer.ShowModal()
        answer.Destroy()
        if reply != wx.ID_YES:
            return
        self.store.delete(self.project.book_id)
        self.project = self.store.create()
        self.dirty = False
        self.refresh_all()
        self.announce(f"{name} deleted. A new empty book is open.",
                      interrupt=True)

    def export_project_file(self) -> None:
        """The secondary route: a copy of the book as a file he can carry."""
        dialog = wx.FileDialog(
            self, "Save a copy of this book as a file",
            defaultDir=self.last_dir,
            defaultFile=f"{self.project.suggested_stem()}.json",
            wildcard="Book files (*.json)|*.json",
            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT)
        if dialog.ShowModal() != wx.ID_OK:
            dialog.Destroy()
            return
        path = Path(dialog.GetPath())
        dialog.Destroy()
        try:
            self.store.export_file(self.project, path)
        except Exception as error:
            self._show_error("The copy could not be saved", error)
            return
        self.last_dir = str(path.parent)
        self.announce(f"A copy of the book is saved as {path}.", interrupt=True)

    def import_project_file(self) -> None:
        dialog = wx.FileDialog(
            self, "Open a book from a file", defaultDir=self.last_dir,
            wildcard="Book files (*.json)|*.json|All files|*.*",
            style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST)
        if dialog.ShowModal() != wx.ID_OK:
            dialog.Destroy()
            return
        path = Path(dialog.GetPath())
        dialog.Destroy()
        try:
            self.project = self.store.import_file(path)
        except Exception as error:
            self._show_error("The book file could not be opened", error)
            return
        self.last_dir = str(path.parent)
        self.dirty = False
        self.refresh_all()
        self.announce(f"Book added from {path} and open now.", interrupt=True)

    # ---------------------------------------------------------------- exports
    def _ask_for_pdf(self, title: str, default_name: str) -> Path | None:
        dialog = wx.FileDialog(
            self, title, defaultDir=self.last_dir, defaultFile=default_name,
            wildcard="PDF files (*.pdf)|*.pdf",
            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT)
        if dialog.ShowModal() != wx.ID_OK:
            dialog.Destroy()
            return None
        path = Path(dialog.GetPath())
        dialog.Destroy()
        self.last_dir = str(path.parent)
        return path

    def export_interior(self) -> None:
        stem = self.project.suggested_stem()
        path = self._ask_for_pdf("Save the interior PDF as",
                                 f"{stem} - interior.pdf")
        if path is None:
            return
        self.announce("Exporting the interior PDF. One moment.", interrupt=True)
        wx.BeginBusyCursor()
        try:
            result, check = pdf_engine.export_interior(
                self.project, path, report=self.announce)
        except Exception as error:
            self._show_error("The interior PDF could not be made", error)
            return
        finally:
            wx.EndBusyCursor()
        self.mark_dirty()
        self.refresh_cover()
        self.interior_panel.refresh_numbers()
        message = (f"Interior PDF saved. {result.pages} pages. "
                   f"Colours: {'all CMYK' if check.colours_are_cmyk else 'RGB found'}. "
                   f"File: {path}")
        if result.warnings:
            message += "\n\n" + "\n".join(result.warnings)
        if result.sections_skipped:
            message += ("\n\nSkipped empty sections: "
                        + ", ".join(result.sections_skipped))
        self.announce(message, interrupt=True)
        self._show_message(message, "Interior PDF exported")

    def export_cover(self) -> None:
        stem = self.project.suggested_stem()
        path = self._ask_for_pdf("Save the cover PDF as",
                                 f"{stem} - cover.pdf")
        if path is None:
            return
        guides = path.with_name(path.stem + " - guides.pdf")
        self.announce("Exporting the cover PDF. One moment.", interrupt=True)
        wx.BeginBusyCursor()
        try:
            result, check = pdf_engine.export_cover(
                self.project, path, guides, report=self.announce)
        except Exception as error:
            self._show_error("The cover PDF could not be made", error)
            return
        finally:
            wx.EndBusyCursor()
        message = (f"Cover PDF saved. {result.width_mm:.1f} by "
                   f"{result.height_mm:.1f} millimetres, spine "
                   f"{result.spine_mm:.2f} millimetres. "
                   f"Colours: {'all CMYK' if check.colours_are_cmyk else 'RGB found'}. "
                   f"File: {path}")
        if result.guides_path:
            message += f"\n\nGuides copy: {result.guides_path}"
        if result.warnings:
            message += "\n\n" + "\n".join(result.warnings)
        self.announce(message, interrupt=True)
        self._show_message(message, "Cover PDF exported")

    # ------------------------------------------------------------------ pages
    def show_page(self, index: int) -> None:
        self.notebook.SetSelection(index)
        page = self.notebook.GetCurrentPage()
        self.notebook.SetFocus()
        titles = ["Book details", "Book interior", "Cover"]
        self.announce(f"{titles[index]} page.", interrupt=True)
        if hasattr(page, "sections"):
            page.sections.SetFocus()

    def _on_page_changed(self, event) -> None:
        index = event.GetSelection()
        titles = ["Book details", "Book interior", "Cover"]
        if 0 <= index < len(titles):
            self.announce(f"{titles[index]} page.")
        event.Skip()

    # --------------------------------------------------------------- edit menu
    def add_section(self) -> None:
        self.show_page(1)
        self.interior_panel._on_add_section(None)

    def add_element(self) -> None:
        self.show_page(2)
        self.cover_panel._on_add_element(None)

    def delete_selected(self) -> None:
        if self.notebook.GetSelection() == 1:
            self.interior_panel._on_delete_section(None)
        elif self.notebook.GetSelection() == 2:
            self.cover_panel._on_delete_element(None)

    def move_selected(self, offset: int) -> None:
        if self.notebook.GetSelection() == 1:
            self.interior_panel._move(offset)
        elif self.notebook.GetSelection() == 2:
            self.cover_panel._move(offset)

    # ------------------------------------------------------------------ tools
    def count_pages(self) -> None:
        self.announce("Counting the pages, one moment.", interrupt=True)
        wx.BeginBusyCursor()
        try:
            pages = interior_weasy.count_pages(self.project)
        except Exception as error:
            self._show_error("The pages could not be counted", error)
            return
        finally:
            wx.EndBusyCursor()
        self.project.measured_pages = pages
        self.mark_dirty()
        self.interior_panel.refresh_numbers()
        self.refresh_cover()
        self.announce(f"{pages} pages. Spine "
                      f"{self.project.spine_mm():.2f} millimetres.",
                      interrupt=True)

    def read_cover_summary(self) -> None:
        text = summary.cover_summary(self.project)
        dialog = ui_dialogs.SummaryDialog(self, text)
        self.announce("Cover summary.", interrupt=True)
        dialog.ShowModal()
        dialog.Destroy()

    def read_picture_summary(self) -> None:
        """Alt+I: what has been done to the picture on the chosen element."""
        self.show_page(2)
        self.cover_panel._on_read_picture(None)

    def read_drawing(self) -> None:
        """Alt+B: what has been drawn with the brush, in words."""
        self.show_page(2)
        self.cover_panel._on_read_drawing(None)

    def contrast_check(self) -> None:
        dialog = ui_dialogs.ContrastDialog(
            self, self.project.interior.text_color,
            self.project.cover.background)
        self.announce("Colour contrast checker.", interrupt=True)
        dialog.ShowModal()
        dialog.Destroy()

    def show_shortcuts(self) -> None:
        entries = [(keys, description)
                   for keys, _flags, _id, description in SHORTCUTS]
        dialog = ui_dialogs.ShortcutsDialog(self, entries)
        dialog.ShowModal()
        dialog.Destroy()

    def show_about(self) -> None:
        text = (f"{APP_NAME}\n\n"
                "Sets the inside of a Marathi book and designs a full wrap "
                "cover, and writes both as print ready CMYK PDFs.\n\n"
                f"Fonts: {fonts.describe()}\n"
                f"Screen reader: {self.announcer.backend_description()}\n"
                f"Project files: JSON, saved wherever you choose.\n"
                f"Log: {log_path()}")
        self.announce(text, interrupt=True)
        self._show_message(text, "About " + APP_NAME)

    # ------------------------------------------------------------------ misc
    def _show_message(self, text: str, title: str) -> None:
        dialog = wx.MessageDialog(self, text, title,
                                  wx.OK | wx.ICON_INFORMATION)
        dialog.ShowModal()
        dialog.Destroy()

    def _show_error(self, what: str, error: BaseException) -> None:
        path = write_crash(error)
        message = (f"{what}.\n\n{type(error).__name__}: {error}\n\n"
                   f"Details were written to {path}")
        self.announce(message, interrupt=True)
        dialog = wx.MessageDialog(self, message, "Something went wrong",
                                  wx.OK | wx.ICON_ERROR)
        dialog.ShowModal()
        dialog.Destroy()

    def _on_timer(self, event) -> None:
        if self.dirty:
            try:
                self.store.save(self.project)
                self.dirty = False
                self._update_title()
            except Exception:
                pass

    def _on_close(self, event) -> None:
        # Saving costs nothing now: the book goes into the program's own store,
        # so there is no question to ask on the way out.
        try:
            self.store.save(self.project)
        except Exception:
            pass
        self.timer.Stop()
        self.Destroy()




# Controls whose own words are what a screen reader reads out. If one of these
# has no label, it is unusable without sight, which is what this program is for.
NEEDS_LABEL = (
    "Button", "BitmapButton", "ToggleButton", "CheckBox", "RadioButton",
    "ColourButton",
)

# Plain containers hold other controls and are never landed on by tabbing, so
# they are listed in the report but are not required to carry a name.
CONTAINERS = ("Panel", "StaticBox", "StatusBar", "ScrollBar")

# wxWidgets gives every window a default name that is not words a person would
# want read out, so a default name is never shown as if it were a label.
DEFAULT_NAMES = {
    "button", "check", "text", "panel", "staticText", "notebook", "choice",
    "listBox", "list", "scrollBar", "spinctrl", "spinCtrlDouble", "grid",
}


def _readable_label(child) -> str:
    """The words a screen reader reads for this control."""
    if isinstance(child, wx.TextCtrl):
        return ""          # GetLabel on a text box returns what is typed in it
    for getter in ("GetLabel", "GetLabelText"):
        method = getattr(child, getter, None)
        if method is None:
            continue
        try:
            text = method()
        except Exception:
            continue
        if text:
            return str(text).strip()
    return ""


def _collect_controls(window, out: list[str], unlabeled: list[str],
                      depth: int = 0) -> None:
    """Every control in the window, with the words a screen reader would read."""
    for child in window.GetChildren():
        kind = type(child).__name__
        label = _readable_label(child)
        try:
            name = child.GetName() or ""
        except Exception:
            name = ""
        if label:
            shown = label
        elif kind in CONTAINERS:
            shown = "(container, holds other controls)"
        elif name and name not in DEFAULT_NAMES:
            shown = f"(name only) {name}"
        else:
            shown = "(NO LABEL)"
            unlabeled.append(f"{kind} with nothing to read: {name or 'no name'}")
        out.append("  " * depth + f"{kind}: {shown}")
        _collect_controls(child, out, unlabeled, depth + 1)


def _collect_menu_shortcuts(bar, out: list[str]) -> None:
    """Every menu command and the keys that reach it."""
    for index in range(bar.GetMenuCount()):
        menu = bar.GetMenu(index)
        if menu is None:
            continue
        out.append(f"menu {bar.GetMenuLabelText(index)}:")
        for position in range(menu.GetMenuItemCount()):
            item = menu.FindItemByPosition(position)
            if item is None or item.IsSeparator():
                continue
            text = item.GetItemLabelText()
            accel = item.GetAccel()
            keys = accel.ToString() if accel else "(no shortcut)"
            out.append(f"  {text} -> {keys}")


def ui_check(target: str = ".") -> int:
    """Open the real window, list its controls, close it again.

    Used by the Windows build: a download that will not open is the worst
    outcome for someone who cannot see the screen, so the build opens the
    program once and fails if that does not work.
    """
    import traceback

    folder = Path(target)
    folder.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    result = {"ok": False}

    def finish(frame, app):
        try:
            lines.append(f"window title: {frame.GetTitle()}")
            lines.append(f"window size: {frame.GetSize()}")
            lines.append(f"menu bar present: {frame.GetMenuBar() is not None}")
            if frame.GetMenuBar() is not None:
                lines.append("menus: " + ", ".join(
                    frame.GetMenuBar().GetMenuLabelText(index)
                    for index in range(frame.GetMenuBar().GetMenuCount())))
            lines.append(f"accelerator table: "
                         f"{frame.GetAcceleratorTable() is not None}")
            lines.append(f"pages: {frame.notebook.GetPageCount()} ("
                         + ", ".join(frame.notebook.GetPageText(index)
                                     for index in range(frame.notebook.GetPageCount()))
                         + ")")
            focus = wx.Window.FindFocus()
            lines.append("keyboard focus on open: "
                         + (type(focus).__name__ if focus else "nothing"))
            lines.append("")
            if frame.GetMenuBar() is not None:
                lines.append("menu commands and their shortcuts:")
                _collect_menu_shortcuts(frame.GetMenuBar(), lines)
                lines.append("")
            lines.append("controls, with the words a screen reader reads:")
            unlabeled: list[str] = []
            _collect_controls(frame, lines, unlabeled)
            lines.append("")
            if unlabeled:
                lines.append("controls with nothing for a screen reader to read:")
                lines.extend("  " + item for item in unlabeled)
            else:
                lines.append("every control a person can land on says what it "
                             "is: no control is left without words a screen "
                             "reader can read")
            result["ok"] = (frame.notebook.GetPageCount() == 3
                            and frame.GetMenuBar() is not None
                            and frame.GetAcceleratorTable() is not None
                            and not unlabeled)
            if not result["ok"]:
                lines.append("FAIL: the window is missing its pages, menus or "
                             "shortcut keys, or a control has no name to read")
        except Exception:
            lines.append("FAIL while inspecting the window:\n"
                         + traceback.format_exc())
        finally:
            try:
                frame.Close(True)
            except Exception:
                pass
            app.ExitMainLoop()

    app = wx.App(redirect=False)
    try:
        frame = MainFrame(open_library_at_start=False)
        frame.Show()
        wx.Yield()
        wx.CallLater(1500, finish, frame, app)
        app.MainLoop()
    except Exception:
        lines.append("FAIL while opening the window:\n" + traceback.format_exc())

    # The library is the first window he meets, so it is checked too: the books
    # list, the details box, and every button, with the words a screen reader
    # would read for each.
    try:
        sample_store = library.ProjectStore(folder / "library check")
        if not sample_store.list():
            one = sample_store.create("Sample book one")
            one.details.title = "कलम फिरंदाज"
            one.details.author = "किरण तवरे"
            one.measured_pages = 97
            sample_store.save(one)
            two = sample_store.create("Sample book two")
            two.details.title = "दुसरं पुस्तक"
            sample_store.save(two)
        dialog = ui_dialogs.LibraryDialog(None, sample_store, "")
        lines.append("")
        lines.append("library window:")
        lines.append(f"title: {dialog.GetTitle()}")
        lines.append(f"books listed: {dialog.list.GetCount()}")
        for index in range(dialog.list.GetCount()):
            lines.append(f"  book {index + 1}: {dialog.list.GetString(index)}")
        library_unlabeled: list[str] = []
        _collect_controls(dialog, lines, library_unlabeled)
        lines.append("")
        if library_unlabeled:
            lines.append("library controls with nothing to read:")
            lines.extend("  " + item for item in library_unlabeled)
        else:
            lines.append("every library control says what it is")
        if dialog.list.GetCount() < 1 or library_unlabeled:
            result["ok"] = False
            lines.append("FAIL: the library is empty, or a control in it has "
                         "no name to read")
        dialog.Destroy()
    except Exception:
        result["ok"] = False
        lines.append("FAIL while opening the library:\n"
                     + traceback.format_exc())

    (folder / "ui check.txt").write_text(
        ("PASS" if result["ok"] else "FAIL") + "\n\n" + "\n".join(lines) + "\n",
        encoding="utf-8")
    return 0 if result["ok"] else 1




class App(wx.App):
    def OnInit(self):
        frame = MainFrame()
        frame.Show()
        self.SetTopWindow(frame)
        return True


def _prepare_weasyprint_runtime() -> None:
    """Point WeasyPrint at the Pango DLLs that travel with the .exe.

    On Windows the Pango, Cairo, HarfBuzz and GLib libraries are native DLLs,
    not pip packages. The build collects them next to the program (or inside
    the one-file bundle). WeasyPrint only reads WEASYPRINT_DLL_DIRECTORIES when
    it is not frozen, so the folder is also handed straight to Windows with
    os.add_dll_directory, which is what actually makes the DLLs load.
    """
    if not sys.platform.startswith("win"):
        return
    candidates = []
    if getattr(sys, "frozen", False):
        candidates.append(Path(sys.executable).parent)
        if hasattr(sys, "_MEIPASS"):
            candidates.append(Path(getattr(sys, "_MEIPASS")))
    candidates.append(Path(__file__).resolve().parent)
    for folder in candidates:
        if (folder / "libpango-1.0-0.dll").exists() or (folder / "libpango-1.0.dll").exists():
            os.environ.setdefault("WEASYPRINT_DLL_DIRECTORIES", str(folder))
            if hasattr(os, "add_dll_directory"):
                try:
                    os.add_dll_directory(str(folder))
                except OSError:
                    pass
            return


def main() -> int:
    _prepare_weasyprint_runtime()

    if "--uicheck" in sys.argv:
        index = sys.argv.index("--uicheck")
        target = sys.argv[index + 1] if len(sys.argv) > index + 1 else "."
        return ui_check(target)

    # Build check: "NaynitBookStudio.exe --selftest <folder>" makes a sample
    # book and exits without opening a window. The Windows build runs this
    # before the .exe is published, so a broken build is never handed out.
    if "--selftest" in sys.argv:
        import selftest
        index = sys.argv.index("--selftest")
        target = sys.argv[index + 1] if len(sys.argv) > index + 1 else "."
        return selftest.run(target)

    app = App(redirect=False)
    try:
        app.MainLoop()
    except Exception as error:      # pragma: no cover - last resort
        write_crash(error)
        raise
    return 0


if __name__ == "__main__":
    sys.exit(main())
