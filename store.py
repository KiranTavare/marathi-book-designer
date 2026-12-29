"""store.py -- the books live inside the program, not in files he has to find.

Each book is one JSON file in the program's own folder:

    %APPDATA%\\NaynitBookStudio\\books\\<id>.json

The file is the same project JSON the program has always written, with three
extra keys (id, name, updated_at), so a book can still be exported as a file and
opened again elsewhere. Nothing outside this module needs to know the path.

A book gets its id the moment it is created, and it is written to the store
then, so there is never a book that exists only in memory: the timer in the main
window saves into the same place, and a crash cannot lose the words.
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import project as proj


def app_folder() -> Path:
    """Where the program keeps its own things: books, the last-used pointer."""
    base = os.environ.get("APPDATA")
    if base:
        return Path(base) / "NaynitBookStudio"
    return Path.home() / ".naynit-book-studio"


@dataclass
class BookEntry:
    """One line in the library."""

    book_id: str
    name: str
    title: str
    author: str
    pages: int
    updated_at: float

    def spoken(self) -> str:
        """What a screen reader says for this book in the list."""
        parts = [self.name]
        extra = [value for value in (self.title, self.author)
                 if value and value != self.name]
        if extra:
            parts.append(", ".join(extra))
        if self.pages:
            parts.append(f"{self.pages} pages")
        parts.append("saved " + self.when())
        return " - ".join(parts)

    def when(self) -> str:
        try:
            moment = time.localtime(self.updated_at)
        except (OSError, ValueError, TypeError):
            return "an unknown time"
        return time.strftime("%d %b %Y, %H:%M", moment)


class ProjectStore:
    """The books the program keeps, in its own folder."""

    def __init__(self, root: Optional[Path] = None):
        self.root = Path(root) if root is not None else app_folder()
        self.books = self.root / "books"
        self.books.mkdir(parents=True, exist_ok=True)
        self.settings_path = self.root / "settings.json"

    # -- listing ------------------------------------------------------------
    def list(self) -> list[BookEntry]:
        entries: list[BookEntry] = []
        for path in sorted(self.books.glob("*.json")):
            entry = self._read_entry(path)
            if entry is not None:
                entries.append(entry)
        entries.sort(key=lambda item: item.updated_at, reverse=True)
        return entries

    def _read_entry(self, path: Path) -> Optional[BookEntry]:
        try:
            with open(path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
        except (OSError, ValueError):
            return None
        details = data.get("details") or {}
        name = str(data.get("name") or "").strip()
        title = str(details.get("title") or "").strip()
        if not name:
            name = title or "Untitled book"
        try:
            updated = float(data.get("updated_at") or path.stat().st_mtime)
        except (OSError, ValueError, TypeError):
            updated = 0.0
        return BookEntry(
            book_id=str(data.get("id") or path.stem),
            name=name,
            title=title,
            author=str(details.get("author") or "").strip(),
            pages=int(data.get("measured_pages") or 0),
            updated_at=updated,
        )

    def path_for(self, book_id: str) -> Path:
        safe = "".join(character for character in book_id
                       if character.isalnum() or character in "-_")
        if not safe:
            safe = str(int(time.time() * 1000))
        return self.books / f"{safe}.json"

    # -- reading and writing ------------------------------------------------
    def load(self, book_id: str) -> proj.Project:
        path = self.path_for(book_id)
        book = proj.Project.load(path)
        book.book_id = book_id
        entry = self._read_entry(path)
        book.book_name = entry.name if entry is not None else ""
        self.set_last(book_id)
        return book

    def save(self, book: proj.Project) -> BookEntry:
        if not book.book_id:
            book.book_id = self._new_id()
        if not book.book_name:
            book.book_name = book.book_title()
        path = self.path_for(book.book_id)
        data = book.to_dict()
        data["id"] = book.book_id
        data["name"] = book.book_name
        data["updated_at"] = time.time()
        tmp = path.with_suffix(".tmp")
        with open(tmp, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
        self.set_last(book.book_id)
        entry = self._read_entry(path)
        if entry is None:
            entry = BookEntry(book.book_id, book.book_name, book.book_title(),
                              book.details.author, book.measured_pages,
                              time.time())
        return entry

    def _new_id(self) -> str:
        stamp = time.strftime("%Y%m%d-%H%M%S")
        candidate = stamp
        counter = 1
        while self.path_for(candidate).exists():
            counter += 1
            candidate = f"{stamp}-{counter}"
        return candidate

    def create(self, name: str = "") -> proj.Project:
        book = proj.Project.default()
        book.book_id = self._new_id()
        book.book_name = name.strip() or "Untitled book"
        self.save(book)
        return book

    def rename(self, book_id: str, new_name: str) -> None:
        new_name = new_name.strip()
        if not new_name:
            return
        path = self.path_for(book_id)
        try:
            with open(path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
        except (OSError, ValueError):
            return
        data["name"] = new_name
        data["updated_at"] = time.time()
        tmp = path.with_suffix(".tmp")
        with open(tmp, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2)
        os.replace(tmp, path)

    def delete(self, book_id: str) -> None:
        try:
            self.path_for(book_id).unlink()
        except OSError:
            return
        if self.last_id() == book_id:
            self.set_last("")

    # -- the book he was last in --------------------------------------------
    def last_id(self) -> str:
        try:
            with open(self.settings_path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
        except (OSError, ValueError):
            return ""
        return str(data.get("last") or "")

    def set_last(self, book_id: str) -> None:
        try:
            self.settings_path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.settings_path.with_suffix(".tmp")
            with open(tmp, "w", encoding="utf-8") as handle:
                json.dump({"last": book_id}, handle)
            os.replace(tmp, self.settings_path)
        except OSError:
            return

    # -- the secondary route: a file he can carry --------------------------
    def export_file(self, book: proj.Project, path: str | Path) -> Path:
        return book.save(Path(path))

    def import_file(self, path: str | Path, name: str = "") -> proj.Project:
        book = proj.Project.load(Path(path))
        book.book_id = self._new_id()
        chosen = name.strip()
        if not chosen:
            chosen = (book.book_title() if book.details.title.strip()
                      else Path(path).stem)
        book.book_name = chosen
        self.save(book)
        return book

    # -- one-time move of the old single autosave file ---------------------
    def import_old_autosave(self) -> Optional[proj.Project]:
        if self.list():
            return None
        old = proj.autosave_path()
        if not old.exists():
            return None
        try:
            book = proj.Project.load(old)
        except (OSError, ValueError):
            return None
        book.book_id = self._new_id()
        book.book_name = book.book_title()
        self.save(book)
        return book
