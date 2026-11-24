#!/usr/bin/env python3
"""Combine authored HTML slides with the Dhandy presentation shell."""
from argparse import ArgumentParser
from base64 import b64encode
from html import escape
from pathlib import Path


def data_url(path: Path, media_type: str) -> str:
    payload = b64encode(path.read_bytes()).decode("ascii")
    return f"data:{media_type};base64,{payload}"


def embedded_fonts(directory: Path | None) -> str:
    if directory is None:
        return ""
    return "\n".join(
        "@font-face { font-family:Pretendard; "
        f'src:url("{data_url(directory / filename, "font/woff2")}") format("woff2"); '
        f"font-style:normal; font-weight:{weight}; font-display:swap; }}"
        for filename, weight in (("Pretendard-Regular.woff2", 400), ("Pretendard-Bold.woff2", 700))
    )


def main() -> None:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--title", required=True)
    parser.add_argument("--slides", type=Path, required=True, help="Trusted HTML with one article.slide per slide")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--style", type=Path)
    parser.add_argument("--script", type=Path)
    parser.add_argument("--brand-dir", type=Path, help="Local authorized brand-cover.png and brand-bar.png")
    parser.add_argument("--font-dir", type=Path, help="Optional licensed Pretendard WOFF2 files")
    args = parser.parse_args()

    assets = Path(__file__).resolve().parents[1] / "assets"
    shell = (assets / "deck-shell.html").read_text(encoding="utf-8")
    custom_script = args.script.read_text(encoding="utf-8-sig") if args.script else ""
    def brand_background(filename: str) -> str:
        if args.brand_dir is None:
            return "none"
        return f'url("{data_url(args.brand_dir / filename, "image/png")}")'

    content = {
        "__DECK_TITLE__": escape(args.title),
        "__EMBEDDED_FONTS__": embedded_fonts(args.font_dir),
        "__BAR_IMAGE__": brand_background("brand-bar.png"),
        "__COVER_IMAGE__": brand_background("brand-cover.png"),
        "__BRAND_MODE__": "exact" if args.brand_dir else "color",
        "__SLIDE_STYLES__": args.style.read_text(encoding="utf-8-sig") if args.style else "",
        "__SLIDE_SCRIPTS__": f"<script>\n{custom_script}\n</script>" if custom_script else "",
        "<!-- SLIDE_CONTENT -->": args.slides.read_text(encoding="utf-8-sig"),
    }
    for marker, value in content.items():
        if shell.count(marker) != 1:
            raise ValueError(f"Expected one marker in deck shell: {marker}")
        shell = shell.replace(marker, value)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(shell, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
