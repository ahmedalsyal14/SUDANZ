#!/usr/bin/env python3
"""Reject executable HTML in article files.

The site renders Markdown with goldmark `unsafe = true` so editors can keep
plain HTML in articles (source links, tables, quotes). That setting also means
raw HTML from a content file reaches the reader's browser unchanged, so this
check is the boundary: it fails when an article carries markup that can run
code or pull in a remote document.

Usage: python3 scripts/check_content_html.py [paths...]
Exit 1 with one line per finding.
"""
from __future__ import annotations

import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_TARGETS = ["content"]

# الصيغة الوحيدة المسموح بها: تضمين إنستغرام الرسمي في مقال منشور.
ALLOWED = {
    '<script async src="https://www.instagram.com/embed.js"></script>',
}

CHECKS = [
    ("script", re.compile(r"<\s*script\b[^>]*>.*?<\s*/\s*script\s*>", re.I | re.S)),
    ("script", re.compile(r"<\s*script\b[^>]*/\s*>", re.I)),
    ("iframe", re.compile(r"<\s*iframe\b", re.I)),
    ("object/embed/applet", re.compile(r"<\s*(object|embed|applet)\b", re.I)),
    ("event-handler", re.compile(r"<[^>]*\son[a-z]+\s*=", re.I)),
    ("javascript-url", re.compile(r"(href|src)\s*=\s*[\"']?\s*(javascript|vbscript)\s*:", re.I)),
    ("data-html-url", re.compile(r"(href|src)\s*=\s*[\"']?\s*data:text/html", re.I)),
    ("srcdoc", re.compile(r"\ssrcdoc\s*=", re.I)),
    ("css-expression", re.compile(r"expression\s*\(|url\s*\(\s*[\"']?\s*javascript:", re.I)),
    ("meta-refresh", re.compile(r"<\s*meta[^>]+http-equiv\s*=\s*[\"']?refresh", re.I)),
]


def scan(path: pathlib.Path) -> list[str]:
    try:
        text = path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError) as error:
        return [f"{path}: unreadable ({error})"]
    findings: list[str] = []
    for name, pattern in CHECKS:
        for match in pattern.finditer(text):
            snippet = match.group(0).strip()
            if any(allowed in snippet for allowed in ALLOWED):
                continue
            line = text.count("\n", 0, match.start()) + 1
            findings.append(f"{path}:{line}: {name}: {snippet[:90]}")
    return findings


def main(argv: list[str]) -> int:
    targets = argv[1:] or DEFAULT_TARGETS
    files: list[pathlib.Path] = []
    for target in targets:
        path = pathlib.Path(target)
        if not path.is_absolute():
            path = ROOT / path
        if path.is_dir():
            files.extend(sorted(path.rglob("*.md")))
        elif path.suffix == ".md":
            files.append(path)
    findings: list[str] = []
    for path in files:
        findings.extend(scan(path))
    if findings:
        print("content HTML guard: found executable markup", file=sys.stderr)
        for finding in findings:
            print(f"  {finding}", file=sys.stderr)
        print(f"\n{len(findings)} finding(s) in {len(files)} file(s).", file=sys.stderr)
        return 1
    print(f"content HTML guard: clean ({len(files)} files)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
