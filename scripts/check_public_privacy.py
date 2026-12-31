#!/usr/bin/env python3
"""Fail if commercial-venture names or domains appear in public repo output."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Built from fragments so this file itself stays free of the forbidden strings.
PATTERNS = [
    re.compile(p, re.I)
    for p in [
        "square" + "d" + r"\.engineering",
        r"\b" + "Square" + "d" + r"\b",
        "heat" + "map" + r"finance\.com",
        "Heat" + "Map" + " Finance",
        r"\b" + "Heat" + "Map" + r"\b",
        "sankey" + r"\.it",
        "Sankey" + " It",
        "threenplus" + r"one\.com",
        r"\b3n" + r"\+1\b",
        r"\b" + "thre" + "en" + r"\b",
        "bmp" + r"\.engineering",
        "BMP" + " Engineering",
        "tesla" + r"pnw\.com",
        "tesla" + r"fsd\.ca",
        "related" + r"\.ca",
        "prsa" + r"\.me",
        r"apps\.apple\.com/app/id" + "6775304006",
    ]
]

SKIP_DIRS = {".git"}
TEXT_SUFFIXES = {".md", ".svg", ".html", ".txt", ".yml", ".yaml", ".json", ".css", ".js", ".py", ".sh"}
DATA_URI = re.compile(r"data:[^\"'\s>]+", re.I)


def iter_files() -> list[Path]:
    files: list[Path] = []
    for path in ROOT.rglob("*"):
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.is_file():
            files.append(path)
    return files


def scan_text(text: str) -> list[str]:
    cleaned = DATA_URI.sub("", text)
    hits = []
    for pattern in PATTERNS:
        if pattern.search(cleaned):
            hits.append(pattern.pattern)
    return hits


def main() -> int:
    failures: list[str] = []
    for path in iter_files():
        rel = path.relative_to(ROOT).as_posix()
        name_hits = scan_text(path.name)
        if name_hits:
            failures.append(f"{rel}: filename matches {', '.join(name_hits)}")
        if path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        hits = scan_text(text)
        if hits:
            failures.append(f"{rel}: content matches {', '.join(hits)}")
    if failures:
        print("Public privacy check failed:")
        for item in failures:
            print(f"  - {item}")
        return 1
    print("Public privacy check passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
