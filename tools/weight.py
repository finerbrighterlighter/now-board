#!/usr/bin/env python3
"""Page weight check: tools/weight.py web/

The page total is the gzip size of every html, css, js and svg file.
The font total is the plain size of every woff2 file. Templates do not count.
Exit code 1 when a total is over its budget. Stdlib only.
"""
import gzip
import pathlib
import sys

PAGE_BUDGET = 61440
FONT_BUDGET = 35000
PAGE_EXT = {".html", ".css", ".js", ".svg"}


def files(root):
    for p in sorted(pathlib.Path(root).rglob("*")):
        if p.is_file() and not p.name.endswith(".tmpl.html"):
            yield p


def measure(root, report=None):
    """Return (page gzip bytes, font bytes) for the tree at `root`."""
    page = fonts = 0
    for p in files(root):
        if p.suffix in PAGE_EXT:
            n = len(gzip.compress(p.read_bytes(), 9))
            page += n
        elif p.suffix == ".woff2":
            n = p.stat().st_size
            fonts += n
        else:
            continue
        if report:
            report(f"{n:>7}  {p.relative_to(root)}")
    return page, fonts


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    root = pathlib.Path(argv[0] if argv else "web")
    page, fonts = measure(root, print)
    print(f"page gzip {page} / {PAGE_BUDGET}")
    print(f"fonts     {fonts} / {FONT_BUDGET}")
    if not (root / "index.html").is_file():
        print("no index.html")
        return 1
    return 0 if page <= PAGE_BUDGET and fonts <= FONT_BUDGET else 1


if __name__ == "__main__":
    raise SystemExit(main())
