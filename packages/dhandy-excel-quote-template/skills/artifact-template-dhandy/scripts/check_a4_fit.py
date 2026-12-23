"""Check that every page of a quotation PDF fills an A4 portrait page edge to edge.

Run on the native Excel PDF (and again on the final customer PDF):

    python check_a4_fit.py quotation.native.pdf --expected-pages 3 --preview-dir _preview

Checks per page
- media box is A4 portrait (595.28 x 841.89 pt) within --size-tolerance-pt,
- the non-white content box touches all four page edges within --tolerance-pt
  (the top gradient spans the width, the footer frame reaches the bottom),
- no vector shape hangs over the bottom edge (a next-page block that starts
  above the page break shows up as a coloured sliver under the footer).

Exits with status 1 and prints the failing pages when a check fails.
Requires PyMuPDF and Pillow: pip install pymupdf pillow
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import fitz  # PyMuPDF
from PIL import Image, ImageChops

A4_PT = (595.276, 841.890)


def content_bbox_pt(page: "fitz.Page", dpi: int) -> tuple[Image.Image, tuple[float, float, float, float] | None]:
    pixmap = page.get_pixmap(dpi=dpi, alpha=False)
    image = Image.frombytes("RGB", (pixmap.width, pixmap.height), pixmap.samples)
    difference = ImageChops.difference(image, Image.new("RGB", image.size, (255, 255, 255)))
    # The gradient's first strip is close to white; keep the threshold low.
    box = difference.convert("L").point(lambda value: 255 if value > 3 else 0).getbbox()
    if box is None:
        return image, None
    scale = 72 / dpi
    return image, tuple(round(value * scale, 2) for value in box)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--expected-pages", type=int)
    parser.add_argument("--tolerance-pt", type=float, default=1.5,
                        help="largest white gap allowed at any edge (Excel starts drawing about 1 pt in; continuation gradients sit 1.5 pt x zoom below the break)")
    parser.add_argument("--size-tolerance-pt", type=float, default=0.5)
    parser.add_argument("--skip-bleed-pages", type=int, nargs="*", default=[],
                        help="1-based pages checked for A4 size only (pages without a full-bleed header/footer)")
    parser.add_argument("--dpi", type=int, default=200)
    parser.add_argument("--preview-dir", type=Path)
    parser.add_argument("--report-json", type=Path)
    args = parser.parse_args()

    document = fitz.open(args.pdf)
    failures: list[str] = []
    pages = []
    if args.expected_pages is not None and len(document) != args.expected_pages:
        failures.append(f"page count {len(document)} != expected {args.expected_pages}")
    if args.preview_dir:
        args.preview_dir.mkdir(parents=True, exist_ok=True)

    for number, page in enumerate(document, 1):
        width, height = page.rect.width, page.rect.height
        entry: dict = {"page": number, "size_pt": [round(width, 2), round(height, 2)]}
        if abs(width - A4_PT[0]) > args.size_tolerance_pt or abs(height - A4_PT[1]) > args.size_tolerance_pt:
            failures.append(f"page {number}: size {width:.1f} x {height:.1f} pt is not A4 portrait (595.3 x 841.9)")
        image, box = content_bbox_pt(page, args.dpi)
        if args.preview_dir:
            preview = args.preview_dir / f"page-{number}.png"
            image.save(preview)
            entry["preview"] = str(preview.resolve())
        if box is None:
            failures.append(f"page {number}: blank page")
        else:
            left, top, right, bottom = box
            gaps = {"left": left, "top": top, "right": round(width - right, 2), "bottom": round(height - bottom, 2)}
            entry["content_bbox_pt"] = list(box)
            entry["gaps_pt"] = gaps
            if number not in args.skip_bleed_pages:
                for edge, gap in gaps.items():
                    if gap > args.tolerance_pt:
                        failures.append(f"page {number}: {gap:.2f} pt white gap at the {edge} edge (limit {args.tolerance_pt})")
        overhang = [
            drawing["rect"] for drawing in page.get_drawings()
            if drawing["rect"].y0 < height and drawing["rect"].y1 > height + 2
        ]
        entry["shapes_over_bottom_edge"] = len(overhang)
        if overhang:
            failures.append(f"page {number}: {len(overhang)} shapes cross the bottom edge (next page block starts above the page break)")
        pages.append(entry)

    report = {"pdf": str(args.pdf.resolve()), "pages": len(document), "a4_fit": not failures, "failures": failures, "page_reports": pages}
    if args.report_json:
        args.report_json.parent.mkdir(parents=True, exist_ok=True)
        args.report_json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for entry in pages:
        print(f"page {entry['page']}: size={entry['size_pt']} gaps={entry.get('gaps_pt')} over_bottom={entry['shapes_over_bottom_edge']}")
    if failures:
        print("a4_fit=false")
        for failure in failures:
            print("FAIL", failure)
        return 1
    print(f"pages={len(document)} a4_fit=true")
    return 0


if __name__ == "__main__":
    sys.exit(main())
