# 단디메카 문서용 인포그래픽(PNG). references/typography-and-infographics.md 4장 규칙을 기본값으로 묶었다.
# 그림 크기를 인쇄 mm로 정하고 글자를 pt로 지정하므로, 문서에 넣었을 때 라벨이 정확히 그 pt로 인쇄된다.
#
# 사용: python -I infographic.py steps <입력.json> <출력.png>
#   입력 예: {"width_mm": 180, "cols": 4,
#             "steps": [{"text": "컵 반입", "sub": "로봇", "role": "drive"}, ...],
#             "legend": true}
#   role: drive(장비 동작) · operator(작업자 조작) · sensor(감지·확인) · stop(안전 정지) · context(맥락)
import sys, json, pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, FancyArrowPatch

sys.stdout.reconfigure(encoding="utf-8")
FONT = "Pretendard"
INK, MUTED, LINE, SOFT, ORANGE = "#111111", "#6F6F6F", "#C9C9C9", "#F2F2F2", "#F04A17"
ROLE = {"drive": ("#4779A8", "장비 동작"), "operator": (ORANGE, "작업자 조작"), "sensor": ("#419385", "감지·확인"),
        "stop": ("#111111", "안전 정지"), "context": ("#AEB7C2", "맥락")}
MM = 1 / 25.4
LABEL_PT, SUB_PT, LEGEND_PT, NO_PT = 9, 7.5, 7.5, 8      # 4.2: 라벨 8 pt 이상, 범례·보조 7 pt 이상
DPI = 300

def steps(cfg, out):
    plt.rcParams["font.family"] = FONT
    W = cfg.get("width_mm", 180)
    cols = cfg.get("cols", 4)
    st = cfg["steps"]
    rows = (len(st) + cols - 1) // cols
    gap_x, box_h, gap_y, top, leg_h = 7, 13, 8, 1, (9 if cfg.get("legend", True) else 0)
    box_w = (W - gap_x * (cols - 1)) / cols
    H = top + rows * box_h + (rows - 1) * gap_y + leg_h + 2
    fig = plt.figure(figsize=(W * MM, H * MM), dpi=DPI)
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(-0.6, W + 0.6); ax.set_ylim(H, 0); ax.axis("off")
    pos = []
    for k, s in enumerate(st):
        r, c = divmod(k, cols)
        x, y = c * (box_w + gap_x), top + r * (box_h + gap_y)
        pos.append((x, y))
        col = ROLE.get(s.get("role", "drive"), ROLE["drive"])[0]
        ax.add_patch(Rectangle((x, y), box_w, box_h, facecolor="#FFFFFF", edgecolor=LINE, linewidth=0.6))
        ax.add_patch(Rectangle((x, y), 1.6, box_h, facecolor=col, edgecolor="none"))         # 역할 색 띠(왼쪽 2.25 pt 선과 같은 뜻)
        ax.text(x + 3.6, y + 4.4, f"{k + 1}", fontsize=NO_PT, fontweight="bold", color=col if col != ROLE["context"][0] else MUTED, va="center")
        ax.text(x + 7.6, y + 4.4, s["text"], fontsize=LABEL_PT, fontweight="bold", color=INK, va="center")
        if s.get("sub"):
            ax.text(x + 3.6, y + 9.4, s["sub"], fontsize=SUB_PT, color=MUTED, va="center", wrap=True)
    for k in range(len(st) - 1):          # 흐름 화살표 1.2 pt, 화살촉 하나의 모양
        (x0, y0), (x1, y1) = pos[k], pos[k + 1]
        if y0 == y1:
            a = FancyArrowPatch((x0 + box_w + .8, y0 + box_h / 2), (x1 - .8, y1 + box_h / 2), arrowstyle="-|>", mutation_scale=7, lw=1.2 / 2.835 * 2.835, color=MUTED)
            ax.add_patch(a)
        else:
            mid = y0 + box_h + gap_y / 2
            ax.plot([x0 + box_w / 2, x0 + box_w / 2, x1 + box_w / 2], [y0 + box_h, mid, mid], color=MUTED, lw=1.2, solid_capstyle="butt")
            ax.add_patch(FancyArrowPatch((x1 + box_w / 2, mid), (x1 + box_w / 2, y1 - .6), arrowstyle="-|>", mutation_scale=7, lw=1.2, color=MUTED))
    if leg_h:                              # 범례: 그림 아래 한 줄, 가운데
        used = [r for r in ROLE if any(s.get("role", "drive") == r for s in st)]
        items = [(ROLE[r][0], ROLE[r][1]) for r in used]
        y = H - leg_h / 2 - 1
        widths = [4 + 2 + len(t) * 2.9 + 6 for _, t in items]
        x = (W - sum(widths)) / 2
        for (c, t), w in zip(items, widths):
            ax.add_patch(Rectangle((x, y - 1.6), 4, 3.2, facecolor=c, edgecolor="none"))
            ax.text(x + 5.5, y, t, fontsize=LEGEND_PT, color=INK, va="center")
            x += w
    fig.savefig(out, dpi=DPI, facecolor="white")
    print("ok", out, f"{W:.0f}×{H:.0f} mm, {DPI} dpi, 라벨 {LABEL_PT} pt · 범례 {LEGEND_PT} pt")

if __name__ == "__main__":
    kind, src, out = sys.argv[1], pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
    cfg = json.loads(src.read_text(encoding="utf-8"))
    {"steps": steps}[kind](cfg, out)
