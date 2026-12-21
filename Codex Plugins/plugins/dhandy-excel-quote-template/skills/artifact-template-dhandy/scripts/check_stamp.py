#!/usr/bin/env python3
"""Check that a customer quotation PDF/XLSX carries the company stamp and this edition's issue date.

Usage:
  python check_stamp.py <quotation.pdf> --issue-date 2026-12-21 [--xlsx <quotation.xlsx>]

Checks (exit code 1 if any fails):
  1. PDF page 1 has the stamp image (a square-ish image that is not the logo) beside SUPPLIER INFORMATION.
  2. The stamp lies fully inside the page, right of the supplier text column start.
  3. Page 1 shows the issue date of this edition (YYYY. MM. DD), not a date inherited from an earlier edition.
  4. With --xlsx: the cover sheet drawing contains the stamp picture (same bytes as assets/company-stamp.png).
Needs pymupdf.
"""
from __future__ import annotations

import argparse
import re
import sys
import zipfile
from pathlib import Path

import pymupdf

STAMP_PNG = Path(__file__).resolve().parents[1] / "assets" / "company-stamp.png"


def check_pdf(pdf: Path, issue_date: str) -> list[str]:
    errors: list[str] = []
    doc = pymupdf.open(pdf)
    page = doc[0]
    anchors = page.search_for("SUPPLIER INFORMATION")
    if not anchors:
        return ["PDF page 1: 'SUPPLIER INFORMATION' not found (is this the cover page?)"]
    sup = anchors[0]
    stamp_rect = None
    for img in page.get_images(full=True):
        for rect in page.get_image_rects(img[0]):
            w, h = rect.width, rect.height
            if 0.7 < w / h < 1.4 and 20 <= w <= 80:
                stamp_rect = rect
    if stamp_rect is None:
        errors.append("PDF page 1: company stamp image not found (square image 20-80 pt)")
    else:
        if not (page.rect.contains(stamp_rect)):
            errors.append(f"PDF page 1: stamp outside page {stamp_rect}")
        if stamp_rect.x0 < sup.x0 or not (sup.y0 - 15 <= stamp_rect.y0 <= sup.y0 + 90):
            errors.append(f"PDF page 1: stamp {tuple(round(v) for v in stamp_rect)} is not beside SUPPLIER INFORMATION {tuple(round(v) for v in sup)}")
    y, m, d = issue_date.split("-")
    want = f"{y}. {m}. {d}"
    text = re.sub(r"\s+", " ", page.get_text())
    if want not in text:
        errors.append(f"PDF page 1: issue date '{want}' not found; page shows {re.findall(r'20\d\d\. \d\d\. \d\d', text) or 'no date'}")
    return errors


def check_xlsx(xlsx: Path) -> list[str]:
    if not STAMP_PNG.exists():
        return [f"reference stamp missing: {STAMP_PNG}"]
    want = STAMP_PNG.read_bytes()
    with zipfile.ZipFile(xlsx) as z:
        for name in z.namelist():
            if name.startswith("xl/media/") and z.read(name) == want:
                drawing_rels = [n for n in z.namelist() if n.startswith("xl/drawings/_rels/drawing1.xml")]
                if drawing_rels and name.split("/")[-1] in z.read(drawing_rels[0]).decode("utf8", "ignore"):
                    return []
    return ["XLSX: cover sheet (drawing1) does not contain company-stamp.png"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf", type=Path)
    ap.add_argument("--issue-date", required=True, help="YYYY-MM-DD of this edition")
    ap.add_argument("--xlsx", type=Path)
    args = ap.parse_args()
    errors = check_pdf(args.pdf, args.issue_date)
    if args.xlsx:
        errors += check_xlsx(args.xlsx)
    for e in errors:
        print("FAIL", e)
    if not errors:
        print("OK stamp present beside supplier info; issue date", args.issue_date)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
