# -*- coding: utf-8 -*-
"""레이아웃 미리보기 PNG를 한 장으로 모은다(라이트 열 | 다크 열).

  python make_contact_sheet.py <미리보기 폴더> <출력.png> [--cols 2] [--width 640]
"""
import argparse
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def font(bold=False, size=20):
    names = ['Pretendard-Bold.ttf' if bold else 'Pretendard-Regular.ttf']
    for d in [os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Microsoft', 'Windows', 'Fonts'), r'C:\Windows\Fonts']:
        for n in names:
            p = os.path.join(d, n)
            if os.path.exists(p):
                return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src')
    ap.add_argument('out')
    ap.add_argument('--width', type=int, default=640)
    ap.add_argument('--title', default='단디메카 PPT 테마 Lumen — 레이아웃 11종 × Lumen Light / Lumen Dark')
    a = ap.parse_args()
    files = sorted(Path(a.src).glob('*.png'))
    half = len(files) // 2
    pairs = list(zip(files[:half], files[half:]))
    w = a.width
    h = w * 9 // 16
    g, top, lab = 16, 90, 30
    W = 2 * w + 3 * g
    H = top + len(pairs) * (h + lab + g) + g
    sheet = Image.new('RGB', (W, H), (232, 230, 227))
    d = ImageDraw.Draw(sheet)
    d.text((g, 24), a.title, font=font(True, 26), fill=(15, 14, 14))
    d.text((g + 4, 64), 'Lumen Light', font=font(True, 18), fill=(235, 79, 27))
    d.text((2 * g + w + 4, 64), 'Lumen Dark', font=font(True, 18), fill=(15, 14, 14))
    f = font(False, 16)
    for r, (lf, df) in enumerate(pairs):
        y = top + r * (h + lab + g)
        for c, p in enumerate((lf, df)):
            x = g + c * (w + g)
            sheet.paste(Image.open(p).convert('RGB').resize((w, h), Image.LANCZOS), (x, y + lab))
            name = p.stem.split('-', 1)[1] if '-' in p.stem else p.stem
            d.text((x, y + 6), name, font=f, fill=(60, 60, 60))
    sheet.save(a.out)
    print(a.out, sheet.size)


if __name__ == '__main__':
    main()
