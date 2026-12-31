# 설비 매뉴얼 인포그래픽 부품: 줄 글로 적은 내용 → 본문 폭(190 mm = 1900 단위)에 맞는 SVG.
# 원고에서는 ```인포 종류 | 캡션 ... ``` 상자로 부른다(manualkit.expand가 읽는다). 글자는 9.6 pt(34단위) 이상, 장식은 넣지 않는다.
# 색: 먹색·회색이 기본, 강조는 번호 표시(주황)와 역할색(--dd-mech-*)만. 안전 색(빨강·주황·노랑·파랑)은 안전 표시(비상정지·기호)에만 쓴다.
import html, re, base64, pathlib

W = 1900
INK, MUTE, RULE, SOFT, MARK = "#111111", "#6F6F6F", "#D2D2D2", "#F2F2F2", "#D9630B"
LINE1 = "#7A7A7A"                       # 표의 머리행 아래 선과 같은 굵고 짙은 선
HEAD = "#DCDCDC"                       # 머리행 바탕(옅은 중성 회색). 머리행에 검은 바탕을 쓰지 않는다
ROLE = {"구동": "#4779A8", "접촉": "#F04A17", "센서": "#419385", "보조": "#9B82B8", "배경": "#AEB7C2"}
SAFE_RED = "#C8102E"
FS, FSB, FSS = 36, 38, 34
esc = lambda t: html.escape(str(t), quote=False)


def cw(ch, fs):
    o = ord(ch)
    return fs * (1.02 if o > 0x2E7F else (0.34 if ch in " .,:;'|!il()[]" else 0.58))


def _greedy(words, width, fs):
    lines, cur, cw_ = [], "", 0.0
    spw = cw(" ", fs)
    for w_ in words:
        ww = sum(cw(c, fs) for c in w_)
        if cur and cw_ + spw + ww > width:
            lines.append(cur); cur, cw_ = "", 0.0
        if ww > width:                                   # 한 낱말이 한 줄보다 길 때만 글자 단위로 나눈다
            if cur:
                lines.append(cur); cur, cw_ = "", 0.0
            for c in w_:
                cc = cw(c, fs)
                if cur and cw_ + cc > width:
                    lines.append(cur); cur, cw_ = "", 0.0
                cur += c; cw_ += cc
            continue
        if cur:
            cur += " "; cw_ += spw
        cur += w_; cw_ += ww
    if cur:
        lines.append(cur)
    return lines


def wrap(text, width, fs):
    """낱말(띄어쓰기) 단위로 줄을 나눈다. 낱말 가운데서 끊지 않고, 줄 길이는 같은 줄 수 안에서 고르게 맞춘다."""
    s = str(text).strip()
    if not s:
        return [""]
    words = [w for w in re.split(r"\s+", s) if w]
    lines = _greedy(words, width, fs)
    n = len(lines)
    if n > 1:
        lo, hi = width * 0.45, width
        for _ in range(12):
            mid = (lo + hi) / 2
            if len(_greedy(words, mid, fs)) <= n:
                hi = mid
            else:
                lo = mid
        lines = _greedy(words, hi, fs)
    return lines or [""]


def svg_open(h, label):
    return f'<svg data-inline="1" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h:.0f}" role="img" aria-label="{esc(label)}" font-family="var(--dd-font)">'


def txt(x, y, s, fs=FS, weight=400, fill=INK, anchor="start"):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{fs}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{esc(s)}</text>'


def lines_text(x, y, lines, fs=FS, weight=400, fill=INK, lh=1.38, anchor="start"):
    return "".join(txt(x, y + i * fs * lh, ln, fs, weight, fill, anchor) for i, ln in enumerate(lines))


def badge(cx, cy, n, r=26):
    return f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="{MARK}"/>' + txt(cx, cy + 12, n, 34, 700, "#fff", "middle")


def arrow(x1, y1, x2, y2, color=INK, w=3):
    import math
    a = math.atan2(y2 - y1, x2 - x1); L = 16
    p1 = (x2 - L * math.cos(a - 0.45), y2 - L * math.sin(a - 0.45)); p2 = (x2 - L * math.cos(a + 0.45), y2 - L * math.sin(a + 0.45))
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2 - 4 * math.cos(a):.1f}" y2="{y2 - 4 * math.sin(a):.1f}" stroke="{color}" stroke-width="{w}"/>'
            f'<polygon points="{x2:.1f},{y2:.1f} {p1[0]:.1f},{p1[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}" fill="{color}"/>')


def cells(line):
    return [c.strip() for c in line.split("|")]


# ---------- 공정 흐름 ----------
def flow(rows, label):
    """줄: 이름 | 설명(선택) | 역할(구동·접촉·센서·보조, 선택). 한 줄에 4칸, 아래 줄은 오른쪽에서 왼쪽으로(뱀 모양)."""
    steps = [cells(r) + ["", "", ""] for r in rows]
    per, bw, gap = (5, 340, 50) if len(steps) > 8 else (4, 400, 100)       # 9칸 이상이면 한 줄에 5칸(그림 높이를 줄인다)
    dl = 1.2 if per == 5 else 1.35
    items = []
    for i, s in enumerate(steps):
        nm = wrap(s[0], bw - 110, FSB); ds = wrap(s[1], bw - 40, FSS) if s[1] else []
        h = (38 if per == 5 else 44) + len(nm) * FSB * 1.3 + (len(ds) * FSS * dl + 12 if ds else 0) + (6 if per == 5 else 24)
        items.append((nm, ds, h, ROLE.get(s[2], INK) if s[2] else INK))
    nrows = -(-len(steps) // per)
    rowh = [max(items[r * per + k][2] for k in range(per) if r * per + k < len(items)) for r in range(nrows)]
    g, y = [], 10
    pos = []
    for r in range(nrows):
        for k in range(per):
            i = r * per + k
            if i >= len(items):
                break
            col = k if r % 2 == 0 else (min(per, len(steps) - r * per) - 1 - k if False else per - 1 - k)
            x = col * (bw + gap)
            nm, ds, h, c = items[i]
            g.append(f'<rect x="{x}" y="{y}" width="{bw}" height="{rowh[r]:.0f}" fill="#fff" stroke="{INK}" stroke-width="2"/><rect x="{x}" y="{y}" width="10" height="{rowh[r]:.0f}" fill="{c}"/>')
            g.append(badge(x + 50, y + 44, i + 1))
            g.append(lines_text(x + 90, y + 52, nm, FSB, 700, lh=1.3) if len(nm) == 1 else lines_text(x + 90, y + 52, nm, FSB, 700, lh=1.3))
            if ds:
                g.append(lines_text(x + 24, y + 52 + (len(nm)) * FSB * 1.3 + 12, ds, FSS, 400, MUTE, lh=dl))
            pos.append((x, y, rowh[r], r, col))
        y += rowh[r] + (38 if per == 5 else 70)
    for i in range(len(pos) - 1):
        (x1, y1, h1, r1, c1), (x2, y2, h2, r2, c2) = pos[i], pos[i + 1]
        if r1 == r2:
            if c2 > c1: g.append(arrow(x1 + bw + 8, y1 + 44, x2 - 8, y2 + 44))
            else: g.append(arrow(x1 - 8, y1 + 44, x2 + bw + 8, y2 + 44))
        else:
            g.append(arrow(x1 + bw / 2, y1 + h1 + 4, x2 + bw / 2, y2 - 4))
    H = y - (38 if per == 5 else 70) + 20
    return svg_open(H, label) + "".join(g) + "</svg>"


# ---------- 켜기·끄기 순서(열 여러 개) ----------
def sequence(rows, label):
    """줄: 열 이름 | 단계 내용. 같은 열 이름은 위에서 아래로 번호를 붙인다."""
    cols = {}
    for r in rows:
        a = cells(r)
        cols.setdefault(a[0], []).append(a[1] if len(a) > 1 else "")
    n = len(cols); gap = 60; cwid = (W - gap * (n - 1)) / n
    out, H = [], 0
    for ci, (name, steps) in enumerate(cols.items()):
        x = ci * (cwid + gap); y = 10
        out.append(f'<rect x="{x:.1f}" y="{y}" width="{cwid:.1f}" height="74" fill="{HEAD}"/><line x1="{x:.1f}" y1="{y + 74}" x2="{x + cwid:.1f}" y2="{y + 74}" stroke="{LINE1}" stroke-width="3"/>' + txt(x + 24, y + 50, name, 40, 700, INK))
        y += 74 + 18
        for i, st in enumerate(steps):
            ln = wrap(st, cwid - 120, FS); h = max(76, len(ln) * FS * 1.38 + 30)
            out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{cwid:.1f}" height="{h:.0f}" fill="#fff" stroke="{RULE}" stroke-width="2"/>')
            out.append(badge(x + 46, y + 38, i + 1))
            out.append(lines_text(x + 92, y + 28 + FS * 0.6, ln, FS))
            if i < len(steps) - 1:
                out.append(f'<line x1="{x + 46:.1f}" y1="{y + h:.1f}" x2="{x + 46:.1f}" y2="{y + h + 14:.1f}" stroke="{INK}" stroke-width="3"/>')
            y += h + 14
        H = max(H, y)
    return svg_open(H + 6, label) + "".join(out) + "</svg>"


# ---------- 전원·공압 차단 단계 ----------
def lockout(rows, label):
    """줄: 단계 이름 | 대상(전기·공압·잔압·표지·확인) | 설명. 마지막 줄은 확인 단계로 굵은 선."""
    out, y = [], 10
    steps = [cells(r) + ["", ""] for r in rows]
    for i, (nm, tag, ds, *_ ) in enumerate(steps):
        ln = wrap(ds, 1900 - 940, FS); h = max(96, 30 + FS * 1.38 * max(1, len(ln)) + 18)
        last = i == len(steps) - 1
        out.append(f'<rect x="0" y="{y:.1f}" width="{W}" height="{h:.0f}" fill="#fff" stroke="{INK}" stroke-width="{4 if last else 2}"/>')
        out.append(badge(48, y + h / 2, i + 1))
        out.append(txt(100, y + h / 2 + 13, nm, FSB, 700))
        if tag:
            tw = 40 + len(tag) * 36
            out.append(f'<rect x="{720}" y="{y + h / 2 - 28:.1f}" width="{tw}" height="56" fill="{INK if tag in ("전기", "공압") else "#fff"}" stroke="{INK}" stroke-width="2.5"/>' + txt(720 + tw / 2, y + h / 2 + 13, tag, 34, 700, "#fff" if tag in ("전기", "공압") else INK, "middle"))
        out.append(lines_text(900, y + (h - FS * 1.38 * len(ln)) / 2 + FS * 0.95, ln, FS))
        y += h + (22 if i < len(steps) - 1 else 0)
        if i < len(steps) - 1:
            out.append(f'<polygon points="{48 - 14},{y - 20:.1f} {48 + 14},{y - 20:.1f} {48},{y - 4:.1f}" fill="{INK}"/>')
    return svg_open(y + 10, label) + "".join(out) + "</svg>"


# ---------- 알람 대응 흐름 ----------
def decision(rows, label):
    """줄: 시작|글 · 단계|글 · 판단|질문|예 쪽 설명(생략 가능)|아니오 쪽 설명 · 끝|글. 위에서 아래로 한 줄, 판단의 아니오는 오른쪽 상자."""
    out, y, cx, bw = [], 10, 640, 1000
    nodes = [cells(r) + ["", "", ""] for r in rows]
    for i, n in enumerate(nodes):
        kind, t, yes, no = n[0], n[1], n[2], n[3]
        ln = wrap(t, bw - 60, FSB if kind in ("시작", "끝") else FS)
        h = max(86, len(ln) * FS * 1.38 + 36)
        x = cx - bw / 2
        if kind in ("시작", "끝"):
            out.append(f'<rect x="{x}" y="{y}" width="{bw}" height="{h:.0f}" rx="{h/2:.0f}" fill="{INK}"/>' + lines_text(cx, y + (h - len(ln) * FS * 1.38) / 2 + FS * 0.95, ln, FSB, 700, "#fff", anchor="middle"))
        elif kind == "판단":
            out.append(f'<polygon points="{cx},{y} {cx + bw / 2},{y + h / 2:.1f} {cx},{y + h:.1f} {cx - bw / 2},{y + h / 2:.1f}" fill="#fff" stroke="{INK}" stroke-width="3"/>' +
                       lines_text(cx, y + (h - len(ln) * FS * 1.38) / 2 + FS * 0.95, wrap(t, bw - 330, FS), FS, 700, anchor="middle"))
            if no:
                nl = wrap(no, 520, FS)
                nh = len(nl) * FS * 1.38 + 36
                bx = cx + bw / 2 + 170
                out.append(arrow(cx + bw / 2 + 4, y + h / 2, bx - 4, y + h / 2))
                out.append(txt(cx + bw / 2 + 85, y + h / 2 - 14, "아니오", 34, 700, anchor="middle"))
                out.append(f'<rect x="{bx}" y="{y + h / 2 - nh / 2:.1f}" width="{W - bx - 6:.0f}" height="{nh:.0f}" fill="{SOFT}" stroke="{INK}" stroke-width="2"/>' + lines_text(bx + 20, y + h / 2 - nh / 2 + 18 + FS * 0.9, wrap(no, W - bx - 60, FS), FS))
            if yes:
                out.append(txt(cx + 14, y + h + 44, "예", 34, 700))
        else:
            out.append(f'<rect x="{x}" y="{y}" width="{bw}" height="{h:.0f}" fill="#fff" stroke="{INK}" stroke-width="2"/>' + lines_text(cx, y + (h - len(ln) * FS * 1.38) / 2 + FS * 0.95, ln, FS, 400, anchor="middle"))
        if i < len(nodes) - 1:
            out.append(arrow(cx, y + h + 4, cx, y + h + 60))
        y += h + 64
    return svg_open(y - 50, label) + "".join(out) + "</svg>"


# ---------- 표시등 상태 ----------
def lamps(rows, label):
    """줄: 색 | 상태(켜짐·깜박임·꺼짐) | 뜻 | 할 일. 색 이름은 설비 표시등의 실제 색을 쓴다."""
    COL = {"녹색": "#2E8B57", "초록": "#2E8B57", "적색": "#C8102E", "빨강": "#C8102E", "황색": "#E5B800", "노랑": "#E5B800", "청색": "#2F6FB5", "파랑": "#2F6FB5", "백색": "#FFFFFF", "흰색": "#FFFFFF"}
    out, y = [f'<rect x="0" y="10" width="{W}" height="64" fill="{HEAD}"/><line x1="0" y1="74" x2="{W}" y2="74" stroke="{LINE1}" stroke-width="3"/>' + txt(150, 54, "표시등", 36, 700, INK, "middle") + txt(330, 54, "상태", 36, 700, INK) + txt(560, 54, "뜻", 36, 700, INK) + txt(1230, 54, "할 일", 36, 700, INK)], 74
    for r in rows:
        c, s, m, d = (cells(r) + ["", "", "", ""])[:4]
        ml, dl = wrap(m, 620, FS), wrap(d, 600, FS)
        h = max(100, max(len(ml), len(dl)) * FS * 1.38 + 36)
        fill = COL.get(c, "#BBBBBB"); blink = "깜박" in s; off = "꺼" in s
        out.append(f'<line x1="0" y1="{y + h:.0f}" x2="{W}" y2="{y + h:.0f}" stroke="{RULE}" stroke-width="2"/>')
        cx, cy = 150, y + h / 2
        if off:
            out.append(f'<circle cx="{cx}" cy="{cy:.1f}" r="30" fill="#fff" stroke="{INK}" stroke-width="3"/>')
        else:
            out.append(f'<circle cx="{cx}" cy="{cy:.1f}" r="30" fill="{fill}" stroke="{INK}" stroke-width="3"/>')
        if blink:
            for a in range(8):
                import math
                out.append(f'<line x1="{cx + 42 * math.cos(a * math.pi / 4):.1f}" y1="{cy + 42 * math.sin(a * math.pi / 4):.1f}" x2="{cx + 56 * math.cos(a * math.pi / 4):.1f}" y2="{cy + 56 * math.sin(a * math.pi / 4):.1f}" stroke="{INK}" stroke-width="4"/>')
        out.append(txt(cx, cy + 62, c, 30, 400, MUTE, "middle") if False else "")
        out.append(txt(260, cy - 4, c, FS, 700) + txt(260, cy + 38, s, FSS, 400, MUTE))
        out.append(lines_text(560, y + (h - len(ml) * FS * 1.38) / 2 + FS * 0.95, ml, FS) + lines_text(1230, y + (h - len(dl) * FS * 1.38) / 2 + FS * 0.95, dl, FS))
        y += h
    return svg_open(y + 8, label) + "".join(out) + "</svg>"


# ---------- 점검 주기 ----------
def cycle(rows, label):
    """줄: 주기 | 점검 항목. 같은 주기는 한 열에 쌓는다."""
    cols = {}
    for r in rows:
        a = cells(r); cols.setdefault(a[0], []).append(a[1] if len(a) > 1 else "")
    n = len(cols); gap = 24; cwid = (W - gap * (n - 1)) / n
    out, H = [], 0
    for ci, (name, its) in enumerate(cols.items()):
        x = ci * (cwid + gap); y = 10
        out.append(f'<rect x="{x:.1f}" y="{y}" width="{cwid:.1f}" height="76" fill="{HEAD}"/><line x1="{x:.1f}" y1="{y + 76}" x2="{x + cwid:.1f}" y2="{y + 76}" stroke="{LINE1}" stroke-width="3"/>' + txt(x + cwid / 2, y + 52, name, 40, 700, INK, "middle"))
        y += 76 + 12
        for it in its:
            ln = wrap(it, cwid - 40, FSS); h = len(ln) * FSS * 1.36 + 28
            out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{cwid:.1f}" height="{h:.0f}" fill="{SOFT}" stroke="{RULE}" stroke-width="2"/>' + lines_text(x + 20, y + 18 + FSS * 0.95, ln, FSS))
            y += h + 10
        H = max(H, y)
    return svg_open(H + 4, label) + "".join(out) + "</svg>"


# ---------- 보호구(ISO 7010 필수 행동 기호) ----------
def ppe(rows, label, sym_dir):
    """줄: 기호 번호(M004 등) | 이름 | 쓰는 작업. 기호는 assets/iso7010의 파일을 그대로 쓴다."""
    items = [cells(r) + ["", ""] for r in rows]
    per = 4; gap = 30; cwid = (W - gap * (per - 1)) / per
    out, y = [], 10
    for r0 in range(0, len(items), per):
        chunk = items[r0:r0 + per]
        hs = []
        for code, nm, ds, *_ in chunk:
            hs.append(len(wrap(ds, cwid - 40, FSS)) * FSS * 1.36)
        h = 240 + max(hs) + 30
        for k, (code, nm, ds, *_ ) in enumerate(chunk):
            x = k * (cwid + gap)
            out.append(f'<rect x="{x:.1f}" y="{y}" width="{cwid:.1f}" height="{h:.0f}" fill="#fff" stroke="{RULE}" stroke-width="2"/>')
            f = pathlib.Path(sym_dir) / f"{code}.svg"
            if f.exists():
                d = base64.b64encode(f.read_bytes()).decode()
                out.append(f'<image x="{x + cwid / 2 - 70:.1f}" y="{y + 20}" width="140" height="140" href="data:image/svg+xml;base64,{d}"/>')
            else:
                out.append(f'<rect x="{x + cwid / 2 - 70:.1f}" y="{y + 20}" width="140" height="140" fill="#FFEF9E" stroke="{INK}"/>' + txt(x + cwid / 2, y + 100, code, 34, 700, INK, "middle"))
            out.append(txt(x + cwid / 2, y + 205, nm, FSB, 700, INK, "middle"))
            out.append(lines_text(x + cwid / 2, y + 245 + FSS * 0.7, wrap(ds, cwid - 40, FSS), FSS, 400, MUTE, anchor="middle"))
        y += h + gap
    return svg_open(y - gap + 6, label) + "".join(out) + "</svg>"


# ---------- 설비 배치와 비상정지·안전문 위치 ----------
def layout(rows, label):
    """줄: 유닛|이름|x|y|w|h · 비상정지|이름|x|y · 안전문|이름|x1|y1|x2|y2 · 통로|이름|x|y|w|h. 좌표는 0~100(가로)·0~100(세로)."""
    ratio, Hh = 0.55, 0
    Hh = W * ratio
    sx, sy = W / 100.0, Hh / 100.0
    out = [f'<rect x="1" y="1" width="{W - 2}" height="{Hh - 2:.0f}" fill="#fff" stroke="{RULE}" stroke-width="2"/>']
    marks = []
    for r in rows:
        a = cells(r)
        k = a[0]
        try:
            v = [float(x) for x in a[2:]]
        except ValueError:
            continue
        if k in ("유닛", "통로"):
            x, y, w, h = v
            fill = "#EEF0F2" if k == "유닛" else "#fff"
            out.append(f'<rect x="{x * sx:.1f}" y="{y * sy:.1f}" width="{w * sx:.1f}" height="{h * sy:.1f}" fill="{fill}" stroke="{INK}" stroke-width="2.5"{" stroke-dasharray=\"14 10\"" if k == "통로" else ""}/>')
            out.append(txt((x + w / 2) * sx, (y + h / 2) * sy + 12, a[1], 40, 700, INK if k == "유닛" else MUTE, "middle"))
        elif k == "안전문":
            x1, y1, x2, y2 = v
            out.append(f'<line x1="{x1 * sx:.1f}" y1="{y1 * sy:.1f}" x2="{x2 * sx:.1f}" y2="{y2 * sy:.1f}" stroke="{INK}" stroke-width="12"/>')
            marks.append((a[1], (x1 + x2) / 2 * sx, (y1 + y2) / 2 * sy, "door"))
        elif k == "비상정지":
            x, y = v
            marks.append((a[1], x * sx, y * sy, "ems"))
    edges = []                                                 # 글자가 겹치면 안 되는 가로선의 y(통로·유닛 상하 변, 안전문 선)
    for r in rows:
        a = cells(r)
        try:
            v = [float(x) for x in a[2:]]
        except ValueError:
            continue
        if a[0] in ("유닛", "통로"):
            edges += [v[1] * sy, (v[1] + v[3]) * sy]
        elif a[0] == "안전문" and abs(v[1] - v[3]) < 1e-6:
            edges.append(v[1] * sy)

    def halo(x, y, s, anchor="middle"):                         # 글자 뒤에 흰 테두리를 둬 선이 글자에 닿아도 읽히게 한다
        return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{FSS}" font-weight="700" fill="{INK}" stroke="#fff" stroke-width="9" stroke-linejoin="round" paint-order="stroke" text-anchor="{anchor}">{esc(s)}</text>'

    def free(base):                                            # 글자 칸(높이 FSS+14)에 가로선이 걸리지 않으면 True
        return not any(base - FSS - 4 <= e <= base + 10 for e in edges)
    for nm, x, y, t in marks:
        lw = len(nm) * FSS * 0.62 / 2 + 8
        lx = min(max(x, lw + 4), W - lw - 4)
        if t == "ems":
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="30" fill="{SAFE_RED}" stroke="#fff" stroke-width="4"/>' + txt(x, y + 11, "E", 34, 700, "#fff", "middle"))
            if free(y + 66):
                out.append(halo(lx, y + 66, nm))
            elif free(y - 44):
                out.append(halo(lx, y - 44, nm))
            elif x > W * 0.8:                                    # 위아래가 모두 선에 걸리면 동그라미 옆에 쓴다(오른쪽 끝은 왼쪽 옆)
                out.append(halo(x - 40, y + 12, nm, "end"))
            else:
                out.append(halo(x + 40, y + 12, nm, "start"))
        else:
            out.append(f'<rect x="{x - 12:.1f}" y="{y - 12:.1f}" width="24" height="24" fill="#fff" stroke="{INK}" stroke-width="3"/>' + halo(lx, y - 22 if free(y - 22) else y + 44, nm))
    out.append(f'<circle cx="40" cy="{Hh - 44:.0f}" r="22" fill="{SAFE_RED}"/>' + txt(80, Hh - 32, "비상정지 스위치", FSS) + f'<line x1="480" y1="{Hh - 44:.0f}" x2="560" y2="{Hh - 44:.0f}" stroke="{INK}" stroke-width="12"/>' + txt(580, Hh - 32, "안전문", FSS))
    return svg_open(Hh, label) + "".join(out) + "</svg>"


KINDS = {"흐름": flow, "공정흐름": flow, "순서": sequence, "켜기끄기": sequence, "차단": lockout, "알람대응": decision, "표시등": lamps, "점검주기": cycle, "배치": layout}


def render(kind, rows, label, sym_dir=None):
    rows = [r for r in rows if r.strip()]
    if kind in ("보호구",):
        return ppe(rows, label, sym_dir)
    if kind not in KINDS:
        raise SystemExit(f"인포그래픽 종류를 모른다: {kind} (쓸 수 있는 것: {', '.join(list(KINDS) + ['보호구'])})")
    return KINDS[kind](rows, label)
