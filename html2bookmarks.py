#!/usr/bin/env python3
"""Convert a Netscape/Chrome bookmarks.html export into a flat TSV.

Output format (one bookmark per line):

    <folder path / title> <TAB> <url>

The "Bookmarks bar" root folder is omitted. Entries without a title (common
for toolbar icons in Chrome exports) get a readable name based on their URL.

Usage:
    ./html2bookmarks.py [bookmarks.html] [bookmarks.tsv]
"""

from __future__ import annotations

import argparse
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

ROOT_FOLDER = "Bookmarks bar"


class BookmarkParser(HTMLParser):
    """Parse the nested <DL>/<H3>/<A> structure of a Netscape bookmark file."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.folders: list[str | None] = []
        self.pending_folder: str | None = None
        self.anchor: tuple[str, list[str]] | None = None
        self.in_h3 = False
        self.h3_parts: list[str] = []
        self.entries: list[tuple[list[str], str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        if tag == "h3":
            self.in_h3 = True
            self.h3_parts = []
        elif tag == "dl":
            self.folders.append(self.pending_folder)
            self.pending_folder = None
        elif tag == "a":
            href = dict(attrs).get("href") or ""
            self.anchor = (href, [])

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag == "h3":
            self.in_h3 = False
            self.pending_folder = clean("".join(self.h3_parts))
        elif tag == "dl":
            if self.folders:
                self.folders.pop()
        elif tag == "a" and self.anchor is not None:
            href, parts = self.anchor
            self.anchor = None
            problem = href.strip()
            if not problem or problem.lower().startswith(("javascript:", "place:")):
                return
            title = clean("".join(parts))
            folder = [f for f in self.folders if f]
            self.entries.append((folder, title, problem))

    def handle_data(self, data: str) -> None:
        if self.in_h3:
            self.h3_parts.append(data)
        elif self.anchor is not None:
            self.anchor[1].append(data)


def clean(text: str) -> str:
    """Collapse whitespace and remove characters that would break the TSV."""
    text = re.sub(r"\s+", " ", text).strip()
    # Drop dangling browser-title separators such as "OpenGameArt.org |".
    return re.sub(r"\s+[|–—-]$", "", text)


# Chrome exports toolbar icons without a text label. Map the well-known ones
# to readable names, then fall back to the hostname for anything else.
FALLBACK_RULES = [
    (lambda u: u.hostname == "calendar.google.com", "Google Calendar"),
    (lambda u: u.hostname == "mail.google.com", "Gmail"),
    (lambda u: u.hostname == "meet.google.com", "Google Meet"),
    (lambda u: u.hostname == "drive.google.com", "Google Drive"),
    (lambda u: u.hostname == "docs.google.com" and "/document" in u.path, "Google Docs"),
    (
        lambda u: u.hostname == "docs.google.com" and "/spreadsheets" in u.path,
        "Google Sheets",
    ),
    (
        lambda u: u.hostname == "www.google.com" and u.path.startswith("/maps"),
        "Google Maps",
    ),
    (
        lambda u: u.hostname == "www.icloud.com" and u.path.startswith("/notes"),
        "iCloud Notes",
    ),
    (lambda u: u.hostname == "www.youtube.com", "YouTube"),
    (lambda u: u.hostname == "excalidraw.com", "Excalidraw"),
    (lambda u: u.hostname == "open.spotify.com", "Spotify"),
    (lambda u: u.hostname == "lichess.org", "Lichess"),
    (
        lambda u: u.hostname == "github.com" and u.path.startswith("/hguedesvalois"),
        "GitHub (hguedesvalois)",
    ),
    (
        lambda u: u.hostname == "www.timeanddate.com" and "weather" in u.path,
        "Madrid Weather",
    ),
    (lambda u: u.hostname == "192.168.1.130", "Local server (192.168.1.130)"),
    (
        lambda u: u.hostname == "www.linkedin.com" and "/in/" in u.path,
        "LinkedIn (Henrique Guedes)",
    ),
]


def fallback_title(url: str) -> str:
    parsed = urlparse(url)
    for matches, name in FALLBACK_RULES:
        if matches(parsed):
            return name

    host = (parsed.hostname or url).removeprefix("www.")
    host = host.rstrip(".")
    return host or url


def folder_path(folders: list[str]) -> str:
    # Drop the toolbar root so entries read "AI tools / ChatGPT" instead of
    # "Bookmarks bar / AI tools / ChatGPT".
    if folders and folders[0] == ROOT_FOLDER:
        folders = folders[1:]
    return " / ".join(folders)


def convert(source: Path) -> list[tuple[str, str]]:
    parser = BookmarkParser()
    parser.feed(source.read_text(encoding="utf-8", errors="replace"))

    rows: list[tuple[str, str]] = []
    seen: set[str] = set()

    for folders, title, url in parser.entries:
        title = title or fallback_title(url)
        folder = folder_path(folders)
        display = f"{folder} / {title}" if folder else title
        display = clean(display)

        # Keep the left column unique so a picker can map it back to one URL.
        candidate = display
        counter = 2
        while candidate in seen:
            candidate = f"{display} ({counter})"
            counter += 1
        seen.add(candidate)
        rows.append((candidate, url))

    return rows


def main() -> int:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", nargs="?", default="bookmarks.html", type=Path)
    cli.add_argument("output", nargs="?", default="bookmarks.tsv", type=Path)
    args = cli.parse_args()

    if not args.source.is_file():
        print(f"error: {args.source} not found", file=sys.stderr)
        return 1

    rows = convert(args.source)
    with args.output.open("w", encoding="utf-8", newline="\n") as handle:
        for display, url in rows:
            handle.write(f"{display}\t{url}\n")

    print(f"wrote {len(rows)} bookmarks to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
