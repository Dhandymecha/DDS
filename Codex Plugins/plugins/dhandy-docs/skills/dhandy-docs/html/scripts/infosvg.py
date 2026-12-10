# 원고의 ```infographic 블록(JSON)을 인쇄용 벡터 그림(SVG)으로 바꾼다. 단위는 pt라서 글자 크기가 그대로 인쇄 크기다(폭 510 pt = 180 mm).
# 종류: steps(순서), lanes(나란한 순서), matrix(비교표), bars(누적 막대), chain(입력→논리→출력), tree(가지 판단)
# 색은 typography-and-infographics.md 3·4절 값. 색만으로 뜻을 전하지 않도록 글자를 함께 쓴다.
import html

W = 510
INK, MUT, LINE, SOFT, ORG, TINT = "#111111", "#6F6F6F", "#C9C9C9", "#F2F2F2", "#F04A17", "#FFF2EC"
ROLE = {"장비": "#4779A8", "사람": "#6F6F6F", "확인": "#419385", "정지": "#111111", "맥락": "#AEB7C2"}
CELL = {"차단": ("#111111", "#FFFFFF"), "정지": ("#4779A8", "#FFFFFF"), "일부": ("#CFDFEC", INK), "유지": (SOFT, INK)}
RAMP = ["#98B8D2", "#76A0C2", "#4F83AD", "#316491", "#17395C"]      # 낮음 → 높음(한 색의 밝기)


def tw(s, fs):
    return sum((.93 if ord(c) > 0x2E7F else .56) * fs for c in s)


def wrap(s, width, fs):
    out = []
    for para in str(s).split("\n"):
        cur = ""
        for w in para.split(" "):
            t = (cur + " " + w).strip()
            if tw(t, fs) <= width or not cur:
                cur = t
            else:
                out.append(cur); cur = w
        # 한 낱말이 칸보다 길면 글자 단위로 자른다
        while tw(cur, fs) > width and len(cur) > 1:
            k = len(cur)
            while k > 1 and tw(cur[:k], fs) > width: k -= 1
            out.append(cur[:k]); cur = cur[k:]
        out.append(cur)
    return out


def text(x, y, lines, fs, fill=INK, bold=False, anchor="middle", lh=1.28):
    if isinstance(lines, str): lines = [lines]
    b = ' font-weight="700"' if bold else ""
    return "".join(f'<text x="{x:.1f}" y="{y + i * fs * lh:.1f}" font-size="{fs}" fill="{fill}" text-anchor="{anchor}"{b}>{html.escape(l)}</text>' for i, l in enumerate(lines))


def arrow(x0, y0, x1, y1):
    if abs(y1 - y0) < .1:
        s = 1 if x1 > x0 else -1
        return f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1 - 4 * s:.1f}" y2="{y1:.1f}" stroke="{MUT}" stroke-width="1.2"/><path d="M{x1:.1f} {y1:.1f} l{-5 * s} -3 v6 z" fill="{MUT}"/>'
    return f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1 - 4:.1f}" stroke="{MUT}" stroke-width="1.2"/><path d="M{x1:.1f} {y1:.1f} l-3 -5 h6 z" fill="{MUT}"/>'


def svg(body, h, label):
    return f'<svg viewBox="0 0 {W} {h:.0f}" width="180mm" font-family="Pretendard, sans-serif" role="img" aria-label="{html.escape(label)}" xmlns="http://www.w3.org/2000/svg">{body}</svg>'


def row_boxes(items, x0, y0, width, gap, label_no=True, tag=False):
    """한 줄 상자들. 돌려주는 값: (그림, 높이)"""
    n = len(items); bw = (width - gap * (n - 1)) / n; fs, fs2 = 9.5 if n <= 5 else 9, 8
    L = [(wrap(i["t"], bw - 12, fs), wrap(i["s"], bw - 12, fs2) if i.get("s") else []) for i in items]
    top = 18 if label_no else 8
    h = max(top + len(a) * fs * 1.28 + (len(b) * fs2 * 1.28 + 3 if b else 0) for a, b in L) + 6
    o = ""
    for k, (i, (a, b)) in enumerate(zip(items, L)):
        x = x0 + k * (bw + gap); c = ROLE.get(i.get("role"), ROLE["장비"])
        o += f'<rect x="{x:.1f}" y="{y0:.1f}" width="{bw:.1f}" height="{h:.1f}" fill="#FFFFFF" stroke="{LINE}" stroke-width=".8"/><rect x="{x:.1f}" y="{y0:.1f}" width="{bw:.1f}" height="3" fill="{c}"/>'
        if label_no: o += text(x + 6, y0 + 14, str(i.get("no", k + 1)), 8.5, MUT, True, "start")
        if tag and i.get("role"): o += text(x + bw - 5, y0 + 14, i["role"], 8, c, True, "end")
        o += text(x + 6, y0 + top + fs * .82, a, fs, INK, True, "start")
        if b: o += text(x + 6, y0 + top + len(a) * fs * 1.28 + fs2 + 1, b, fs2, MUT, False, "start")
        if k < n - 1: o += arrow(x + bw + 1, y0 + h / 2, x + bw + gap - 1, y0 + h / 2)
    return o, h


def legend(roles, y):
    o, x = "", 0
    for r, t in roles:
        o += f'<rect x="{x}" y="{y - 7}" width="10" height="8" fill="{ROLE[r]}"/>' + text(x + 14, y, t, 8, MUT, False, "start"); x += 24 + tw(t, 8)
    return o


def steps(s):
    items, per = s["items"], s.get("per", 5); o, y = "", 0; gap = 13
    rows = [items[i:i + per] for i in range(0, len(items), per)]; no = 1
    for r in rows:
        for i in r: i.setdefault("no", no); no += 1
        wd = W if len(r) == per or len(rows) == 1 else (W - gap * (per - 1)) / per * len(r) + gap * (len(r) - 1)
        b, h = row_boxes(r, 0, y, wd, gap, tag=bool(s.get("legend"))); o += b; y += h + 12
    if s.get("legend"): o += legend(s["legend"], y + 4); y += 10
    return svg(o, y - 6 + (6 if s.get("legend") else 0), s.get("label", ""))


def lanes(s):
    o, y, lw = "", 0, 62
    for ln in s["lanes"]:
        b, h = row_boxes(ln["items"], lw + 8, y, W - lw - 8, 11, tag=bool(s.get("legend")))
        o += f'<rect x="0" y="{y:.1f}" width="{lw}" height="{h:.1f}" fill="{ln.get("color", INK)}"{" stroke=" + chr(34) + ln["edge"] + chr(34) + " stroke-width=" + chr(34) + "1.5" + chr(34) if ln.get("edge") else ""}/>'
        ls = wrap(ln["name"], lw - 8, 10)
        o += text(lw / 2, y + h / 2 - (len(ls) - 1) * 6.4 + 3.4, ls, 10, ln.get("ink", "#FFFFFF"), True) + b; y += h + 10
    if s.get("legend"): o += legend(s["legend"], y + 4); y += 14
    return svg(o, y - 8, s.get("label", ""))


def matrix(s):
    cols, rows = s["cols"], s["rows"]; lw = s.get("label_w", 96); cw = (W - lw) / len(cols); o = ""
    hl = [wrap(c["t"], cw - 10, 9.5) for c in cols]; sl = [wrap(c.get("s", ""), cw - 10, 8) if c.get("s") else [] for c in cols]
    hh = max(len(a) * 12.2 + len(b) * 10.2 for a, b in zip(hl, sl)) + 14
    for k, c in enumerate(cols):
        x = lw + k * cw
        o += f'<rect x="{x + 2:.1f}" y="0" width="{cw - 4:.1f}" height="{hh:.1f}" fill="{c.get("fill", SOFT)}" stroke="{c.get("edge", LINE)}" stroke-width="{1.5 if c.get("edge") else .8}"/>'
        o += text(x + cw / 2, 14, hl[k], 9.5, INK, True) + text(x + cw / 2, 14 + len(hl[k]) * 12.2, sl[k], 8, MUT)
    y = hh + 4
    for r in rows:
        vl = [wrap(v if isinstance(v, str) else v[1], cw - 12, 8.5) for v in r["v"]]; ll = wrap(r["t"], lw - 8, 9)
        h = max(max(len(v) for v in vl) * 11 + 9, len(ll) * 11.5 + 8)
        o += text(lw - 8, y + h / 2 - (len(ll) - 1) * 5.8 + 3, ll, 9, INK, True, "end")
        for k, v in enumerate(r["v"]):
            kind = v if isinstance(v, str) else v[0]; f, ink = CELL.get(kind, (SOFT, INK)); x = lw + k * cw
            o += f'<rect x="{x + 2:.1f}" y="{y:.1f}" width="{cw - 4:.1f}" height="{h - 3:.1f}" fill="{f}"/>' + text(x + cw / 2, y + h / 2 - (len(vl[k]) - 1) * 5.4 + 1.6, vl[k], 8.5, ink, kind in ("차단", "정지"))
        y += h
    return svg(o, y, s.get("label", ""))


def bars(s):
    bh = s.get("bar", 28); o, y, lw = "", (14 if bh > 20 else 4), 86; tot = max(sum(b["v"]) for b in s["bars"]); u = (W - lw - 40) / tot; mid = bh / 2 + 4
    for b in s["bars"]:
        x = lw; o += text(lw - 8, y + mid, b["t"], 9.5 if bh > 20 else 9, INK, True, "end")
        for k, v in enumerate(b["v"]):
            if not v: continue
            w = v * u; c = RAMP[k]
            o += f'<rect x="{x:.1f}" y="{y}" width="{max(w - 1.5, 1):.1f}" height="{bh}" fill="{c}"/>'
            if w > 16: o += text(x + w / 2 - .7, y + mid, str(v), 9.5 if bh > 20 else 9, "#FFFFFF" if k >= 2 else INK, True)
            else: o += text(x + w / 2 - .7, y - 2, str(v), 8, INK, True)
            x += w
        o += text(x + 6, y + mid, f"{sum(b['v'])}건", 9, MUT, False, "start"); y += bh + (16 if bh > 20 else 6)
    x = lw; y += 4
    for k, t in enumerate(s["levels"]):
        o += f'<rect x="{x}" y="{y - 5}" width="10" height="9" fill="{RAMP[k]}"/>' + text(x + 14, y + 3, t, 8.5, INK, False, "start"); x += 26 + tw(t, 8.5)
    return svg(o, y + 10, s.get("label", ""))


def chain(s):
    heads, cw = s["heads"], [60, 138, 138, 150]; gap = 8; xs, x = [], 0
    for c in cw: xs.append(x); x += c + gap
    o = "".join(text(xs[k] + (0 if k == 0 else cw[k] / 2), 10, h, 8.5, MUT, True, "start" if k == 0 else "middle") for k, h in enumerate(heads)); y = 17
    for r in s["rows"]:
        L = [wrap(c, cw[k + 1] - 12, 8.5) for k, c in enumerate(r["c"])]; h = max(len(l) for l in L) * 11.2 + 10
        hot = r.get("hot")
        o += text(xs[0], y + h / 2 - (4 if r.get("s") else -3), r["t"], 10, INK, True, "start")
        if r.get("s"): o += text(xs[0], y + h / 2 + 8, r["s"], 8, MUT, False, "start")
        for k, l in enumerate(L):
            c = [ROLE["확인"], ROLE["장비"], ROLE["정지"]][k]
            o += f'<rect x="{xs[k + 1]:.1f}" y="{y:.1f}" width="{cw[k + 1]}" height="{h:.1f}" fill="{TINT if hot else "#FFFFFF"}" stroke="{LINE}" stroke-width=".8"/><rect x="{xs[k + 1]:.1f}" y="{y:.1f}" width="3" height="{h:.1f}" fill="{c}"/>'
            o += text(xs[k + 1] + 9, y + h / 2 - (len(l) - 1) * 5.6 + 3, l, 8.5, INK, False, "start")
            if k < len(L) - 1: o += arrow(xs[k + 1] + cw[k + 1] + .5, y + h / 2, xs[k + 2] - .5, y + h / 2)
        y += h + 5
    return svg(o, y, s.get("label", ""))


def tree(s):
    """깊이 3의 두 갈래 나무. leaves 8개"""
    lv = s["levels"]; X = [40, 160, 290, 420]; o = ""; ys = [12 + i * 25 for i in range(8)]
    mid = lambda a: sum(a) / len(a)
    p = [[mid(ys)], [mid(ys[:4]), mid(ys[4:])], [mid(ys[i:i + 2]) for i in range(0, 8, 2)], ys]
    def node(x, y, t, w=84, fill="#FFFFFF", ink=INK):
        return f'<rect x="{x - w / 2:.1f}" y="{y - 9:.1f}" width="{w}" height="18" fill="{fill}" stroke="{LINE}" stroke-width=".8"/>' + text(x, y + 3, t, 8.5, ink, True)
    for d in range(3):
        for k, y in enumerate(p[d]):
            for j in (0, 1):
                y2 = p[d + 1][2 * k + j]; xa, xb = X[d] + (32 if d == 0 else 48), X[d + 1] - 48
                m = (xa + xb) / 2; o += f'<path d="M{xa} {y:.1f} H{m:.1f} V{y2:.1f} H{xb}" fill="none" stroke="{MUT}" stroke-width="1"/>'
    o += node(X[0], p[0][0], s.get("root", "시작"), 64, SOFT)
    for d in range(1, 4):
        for k, y in enumerate(p[d]): o += node(X[d], y, lv[d - 1][k % 2], 96)
    ramp = {"a": RAMP[0], "b": RAMP[1], "c": RAMP[2], "d": RAMP[3], "e": RAMP[4]}
    for y, v in zip(ys, s["leaves"]):
        o += f'<line x1="468" y1="{y}" x2="480" y2="{y}" stroke="{MUT}" stroke-width="1"/><rect x="480" y="{y - 9}" width="28" height="18" fill="{ramp.get(v, SOFT)}"/>' + text(494, y + 3.2, v, 10, "#FFFFFF" if v in "cde" else INK, True)
    return svg(o, ys[-1] + 14, s.get("label", ""))


KIND = {"steps": steps, "lanes": lanes, "matrix": matrix, "bars": bars, "chain": chain, "tree": tree}


def render(spec):
    if spec.get("kind") not in KIND: raise SystemExit(f"인포그래픽 종류를 모름: {spec.get('kind')} (가능: {', '.join(KIND)})")
    return KIND[spec["kind"]](spec)
