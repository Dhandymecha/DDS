# 표지 풀 블리드 검사: PDF 1쪽의 왼쪽 띠가 종이 위·아래·왼쪽 끝까지 닿는지(흰 여백이 없는지), A4인지 본다.
# 사용: python -I check_cover.py <문서.pdf>   (PyMuPDF 필요)
import sys
import pymupdf

sys.stdout.reconfigure(encoding="utf-8")
pdf = sys.argv[1]
with open(pdf, "rb") as f:          # MuPDF는 한글 경로를 못 여는 때가 있어 바이트로 연다
    d = pymupdf.open(stream=f.read(), filetype="pdf")
p = d[0]
w, h = p.rect.width, p.rect.height
pix = p.get_pixmap(dpi=50)
W, H = pix.width, pix.height
def avg(x, y):
    r, g, b = pix.pixel(x, y)[:3]
    return (r + g + b) / 3
def colored(x, y): return avg(x, y) < 250      # 순백이 아니면 띠가 칠해진 것
x = 0
while x < W and avg(x, H // 2) < 235:
    x += 1
band_mm = x / W * 210
checks = {
    "A4 세로": abs(w - 595.3) < 2 and abs(h - 841.9) < 2,
    "띠가 위 끝에 닿음": colored(2, 1),
    "띠가 아래 끝에 닿음": colored(2, H - 2),
    "띠가 왼쪽 끝에 닿음": colored(0, H // 2) and colored(0, H * 3 // 4),
    "띠 폭 25~40 mm": 25 <= band_mm <= 40,
}
print(f"표지 검사 {pdf}: 쪽 {len(d)}, 띠 폭 약 {band_mm:.1f} mm")
for k, v in checks.items():
    print(("  통과 " if v else "  실패 ") + k)
sys.exit(0 if all(checks.values()) else 1)
