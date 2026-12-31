# PDF 모든 쪽을 그림으로 뽑는다. 쪽마다 PNG와, 눈으로 훑기 좋게 두 쪽씩 나란히 붙인 장(sheet)을 만든다.
# 사용: python -I render_pages.py <문서.pdf> <결과 폴더> [--dpi 90]
import sys, pathlib
import pymupdf
from PIL import Image
sys.stdout.reconfigure(encoding="utf-8")
a = [x for x in sys.argv[1:] if not x.startswith("--")]
if len(a) < 2:
    sys.exit(__doc__)
dpi = int(sys.argv[sys.argv.index("--dpi") + 1]) if "--dpi" in sys.argv else 90
out = pathlib.Path(a[1]); out.mkdir(parents=True, exist_ok=True)
d = pymupdf.open(a[0])
ims = []
for i, p in enumerate(d, 1):
    f = out / f"p{i:02d}.png"
    p.get_pixmap(dpi=dpi).save(f); ims.append(Image.open(f))
for k in range(0, len(ims), 2):
    pair = ims[k:k + 2]
    sheet = Image.new("RGB", (sum(i.width for i in pair) + 8 * (len(pair) - 1), max(i.height for i in pair)), "#888")
    x = 0
    for im in pair:
        sheet.paste(im, (x, 0)); x += im.width + 8
    sheet.save(out / f"sheet{k // 2 + 1:02d}_p{k + 1}-{k + len(pair)}.png")
print(f"{len(ims)}쪽 → {out}")
