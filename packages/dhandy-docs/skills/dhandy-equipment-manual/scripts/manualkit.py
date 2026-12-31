# 설비 매뉴얼 공용 함수: 파일(csv·xlsx) → md 표, 그림 + 번호 표시 → SVG, 원고 지시문 풀기.
# 외부 패키지는 openpyxl(xlsx 읽기)과 Pillow(그림 크기)만 쓴다.
import json, re, csv, io, base64, pathlib, html

NEED = "「입력 필요」"


def need(label=""):
    return f"「입력 필요: {label}」" if label else NEED


# ---------- 표 ----------
def read_rows(path, sheet=None):
    """csv(utf-8·cp949) 또는 xlsx의 첫 시트를 글자 칸 목록으로 읽는다. 첫 행은 머리행."""
    p = pathlib.Path(path)
    if p.suffix.lower() in (".xlsx", ".xlsm"):
        import openpyxl
        wb = openpyxl.load_workbook(p, read_only=True, data_only=True)
        ws = wb[sheet] if sheet else wb.worksheets[0]
        rows = [["" if c is None else str(c).strip() for c in r] for r in ws.iter_rows(values_only=True)]
    else:
        raw = p.read_bytes()
        for enc in ("utf-8-sig", "cp949"):
            try:
                txt = raw.decode(enc)
                break
            except UnicodeDecodeError:
                continue
        rows = [[c.strip() for c in r] for r in csv.reader(io.StringIO(txt))]
    rows = [r for r in rows if any(c for c in r)]
    if not rows:
        raise SystemExit(f"빈 표: {p}")
    return rows


def cell(c):
    c = str(c).replace("|", "/").replace("\r", "")
    return "<br>".join(x.strip() for x in c.split("\n") if x.strip())


def table_md(path, title, cols=None, where=None, widths=None, wide=False, sheet=None, blank_label=True):
    """파일 → 원고 표 한 덩어리. 빈 칸은 「입력 필요」로 채운다.
    cols: 쓸 열 이름 목록(없으면 전부), where: (열, 값) 같은 값인 행만."""
    rows = read_rows(path, sheet)
    head, body = rows[0], rows[1:]
    if where:
        k = head.index(where[0])
        body = [r for r in body if (r[k] if k < len(r) else "") == where[1]]
    idx = [head.index(c) for c in cols] if cols else list(range(len(head)))
    out = [[head[i] for i in idx]]
    for r in body:
        out.append([cell(r[i]) if i < len(r) and r[i].strip() else need() for i in idx])
    spec = f" {{w={widths}}}" if widths else ""
    wd = " {wide}" if wide else ""
    lines = [f"표: {title}{spec}{wd}", "| " + " | ".join(out[0]) + " |", "|" + "---|" * len(idx)]
    lines += ["| " + " | ".join(r) + " |" for r in out[1:]]
    return "\n".join(lines)


# ---------- 그림 ----------
def _img_data(path, max_w=1500, crop=None):
    from PIL import Image
    im = Image.open(path)
    if crop:                                   # 잘라 낸 그림만 넣어야 쪽 검사가 원본 크기로 오해하지 않는다
        W0, H0 = im.size
        im = im.crop((round(crop[0] * W0), round(crop[1] * H0), round(crop[2] * W0), round(crop[3] * H0)))
    w, h = im.size
    if w > max_w:
        im = im.resize((max_w, round(h * max_w / w)))
        w, h = im.size
    buf = io.BytesIO()
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        bg = Image.new("RGB", im.size, "white")
        bg.paste(im, mask=im.getchannel("A"))
        im = bg
    else:
        im = im.convert("RGB")
    im.save(buf, "JPEG", quality=88, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode(), w, h


def parse_marks(s):
    """'1:0.4:0.2,2:0.7:0.5:0.9:0.1' → [(번호, 가리킬 x, y, 표시 x, y)] (비율 0~1). 표시 위치를 적으면 선을 긋는다."""
    out = []
    for part in [x for x in (s or "").split(",") if x.strip()]:
        v = part.strip().split(":")
        n, nums = v[0], [float(x) for x in v[1:]]
        if len(nums) == 2:
            nums = nums + [None, None]
        out.append((n, nums[0], nums[1], nums[2], nums[3]))
    return out


def figure_svg(path, caption, marks=None, color="#111111", ratio=(1600, 700)):
    """그림 파일에 번호 표시를 얹은 SVG 글자열. 파일이 없으면 노란 「입력 필요」 자리를 만든다."""
    esc = html.escape
    if path is None or not pathlib.Path(path).exists():
        W, H = ratio
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="{esc(caption)} 자리">'
                f'<rect x="4" y="4" width="{W-8}" height="{H-8}" fill="#FFEF9E" stroke="#8A7A1F" stroke-width="3" stroke-dasharray="18 12"/>'
                f'<text x="{W/2}" y="{H/2-8}" text-anchor="middle" font-size="44" font-weight="700" fill="#111">입력 필요: 그림</text>'
                f'<text x="{W/2}" y="{H/2+48}" text-anchor="middle" font-size="36" fill="#333">{esc(caption)}</text></svg>')
    data, w, h = _img_data(path)
    r = max(22, round(w * 0.017))
    g = []
    for n, x, y, lx, ly in (marks or []):
        px, py = x * w, y * h
        if lx is not None:
            cx, cy = lx * w, ly * h
            g.append(f'<line x1="{px:.0f}" y1="{py:.0f}" x2="{cx:.0f}" y2="{cy:.0f}" stroke="{color}" stroke-width="3"/>'
                     f'<circle cx="{px:.0f}" cy="{py:.0f}" r="5" fill="{color}"/>')
        else:
            cx, cy = px, py
        g.append(f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="{r}" fill="{color}"/>'
                 f'<text x="{cx:.0f}" y="{cy + r*0.36:.0f}" text-anchor="middle" font-size="{r*1.05:.0f}" font-weight="700" fill="#fff">{esc(n)}</text>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(caption)}">'
            f'<image href="{data}" width="{w}" height="{h}"/>{"".join(g)}</svg>')


def parse_crop(s):
    """'0.1:0.0:0.9:0.5' → (x0, y0, x1, y1) 비율. 없으면 전체."""
    if not s:
        return (0.0, 0.0, 1.0, 1.0)
    v = [float(x) for x in s.split(":")]
    return tuple(v)


LEADER_DIAG = {}              # 지시선이 글자·단추 가장자리를 지나는 번호(그림 이름, 번호, 지나는 비율). build_manual이 빌드 끝에 보고한다
_CAP = [""]


def _auto_place(loaded, items, r, Hc, Wtot):
    """화면 캡처용 번호 자동 배치. 글자와 선이 있는 자리(변화가 큰 픽셀)를 피해 번호 동그라미와 지시선을 놓는다.
    items의 각 항목에 lx, ly(동그라미 중심), dx, dy(점 위치)를 넣는다. 좌표는 그림 위쪽 가장자리를 0으로 둔다."""
    import numpy as np
    from PIL import Image as _I
    cs = 2.0
    nx, ny = int(Wtot / cs) + 2, int(Hc / cs)
    ink = np.zeros((ny, nx), bool)
    for p in loaded:
        im = _I.open(p["path"]).convert("L")
        box = (round(p["x0"] * p["w"]), round(p["y0"] * p["h"]), round((p["x0"] + p["cw"] / p["w"]) * p["w"]), round((p["y0"] + p["ch"] / p["h"]) * p["h"]))
        c = im.crop(box).resize((max(1, int(p["W"] / cs)), ny), _I.LANCZOS)
        a = np.asarray(c, dtype=np.int16)
        gx = np.abs(np.diff(a, axis=1, prepend=a[:, :1]))
        gy = np.abs(np.diff(a, axis=0, prepend=a[:1, :]))
        m = (gx > 28) | (gy > 28)
        d = m.copy()
        for k in (1, 2):
            d[:, k:] |= m[:, :-k]; d[:, :-k] |= m[:, k:]
        d2 = d.copy()
        for k in (1, 2):
            d2[k:, :] |= d[:-k, :]; d2[:-k, :] |= d[k:, :]
        ox = int(p["ox"] / cs)
        w_ = min(d2.shape[1], nx - ox)
        ink[:, ox:ox + w_] |= d2[:, :w_]
    ii = np.zeros((ny + 1, nx + 1), np.int32)
    ii[1:, 1:] = ink.cumsum(0).cumsum(1)

    def boxfrac(x, y, hw):
        x0, x1 = int((x - hw) / cs), int((x + hw) / cs)
        y0, y1 = int((y - hw) / cs), int((y + hw) / cs)
        area = max(1, (x1 - x0) * (y1 - y0))
        x0, x1, y0, y1 = max(0, x0), min(nx, x1), max(0, y0), min(ny, y1)
        if x1 <= x0 or y1 <= y0:
            return 0.0
        return float(ii[y1, x1] - ii[y0, x1] - ii[y1, x0] + ii[y0, x0]) / area

    def at(x, y):
        ix, iy = int(x / cs), int(y / cs)
        if 0 <= ix < nx and 0 <= iy < ny:
            return bool(ink[iy, ix])
        return False

    import math

    def segx(a, b, c, d):
        def o(p, q, s):
            return (q[0] - p[0]) * (s[1] - p[1]) - (q[1] - p[1]) * (s[0] - p[0])
        return o(a, b, c) * o(a, b, d) < 0 and o(c, d, a) * o(c, d, b) < 0

    def segdist(px, py, a, b):
        vx, vy = b[0] - a[0], b[1] - a[1]
        L = vx * vx + vy * vy or 1.0
        t = max(0.0, min(1.0, ((px - a[0]) * vx + (py - a[1]) * vy) / L))
        return math.hypot(px - (a[0] + t * vx), py - (a[1] + t * vy))

    # 점 위치: 목표 가까이에서 글자가 없는 자리(단추 가장자리나 빈 곳)로 조금 옮긴다
    for it in items:
        best, bc = (it["tx"], it["ty"]), 1e9
        if it.get("tag"):
            it["dx"], it["dy"] = best
            continue
        for ddx in range(-int(1.4 * r), int(1.4 * r) + 1, 3):
            for ddy in range(-int(1.4 * r), int(1.4 * r) + 1, 3):
                dd = math.hypot(ddx, ddy)
                if dd > 1.4 * r:
                    continue
                x, y = it["tx"] + ddx, it["ty"] + ddy
                if not (it["plo"] <= x <= it["phi"] and 0 <= y <= Hc):
                    continue
                cst = boxfrac(x, y, r * 0.5) * 500 + dd / r * 2.5
                if cst < bc:
                    best, bc = (x, y), cst
        it["dx"], it["dy"] = best
        if not it.get("tag"):                          # 점 후보: 글자가 적은 자리를 몇 곳 더 두고, 아래에서 지시선까지 함께 따져 가장 좋은 것을 고른다
            pool = []
            for ddx in range(-int(1.9 * r), int(1.9 * r) + 1, 3):
                for ddy in range(-int(1.9 * r), int(1.9 * r) + 1, 3):
                    dd = math.hypot(ddx, ddy)
                    if dd > 1.9 * r:
                        continue
                    x, y = it["tx"] + ddx, it["ty"] + ddy
                    if not (it["plo"] <= x <= it["phi"] and 0 <= y <= Hc):
                        continue
                    pool.append((boxfrac(x, y, r * 0.5) * 500 + dd / r * 2.5, x, y, dd))
            pool.sort()
            dots = [(best[0], best[1], math.hypot(best[0] - it["tx"], best[1] - it["ty"]))]
            for c, x, y, dd in pool:
                if all(math.hypot(x - a, y - b) > 0.7 * r for a, b, _ in dots):
                    dots.append((x, y, dd))
                if len(dots) >= 7:
                    break
            it["dots"] = dots
    placed = []                                        # (lx, ly, 점 x, 점 y, 충돌 반지름)
    for it in sorted(items, key=lambda i: not i.get("tag")):          # 틀의 이름표를 먼저 놓고 번호는 그 사이에 놓는다
        if it.get("tag"):                              # 이름표는 틀 위(또는 아래) 가장자리 바로 바깥 여백에 가로로 겹치지 않게 놓는다
            up = it["ty"] <= Hc / 2
            half = it["rad"] * 0.92
            x = min(max(it["tx"], half), Wtot - half)
            for (px, py, _qx, _qy, prad) in sorted(placed, key=lambda q: q[0]):
                if abs(py - (-1.3 * r if up else Hc + 1.3 * r)) < 1e-6 and abs(px - x) < half + prad * 0.92 + r * 0.3:
                    x = px + half + prad * 0.92 + r * 0.3
            x = min(x, Wtot - half)
            it["lx"], it["ly"] = x, (-1.3 * r if up else Hc + 1.3 * r)
            it["dx"], it["dy"] = min(max(x, it["frame"][0] + r), it["frame"][2] - r), it["ty"]
            placed.append((it["lx"], it["ly"], it["dx"], it["dy"], it["rad"]))
            continue
        if it["fixed"]:
            it["lx"], it["ly"] = it["fixed"]
            placed.append((it["lx"], it["ly"], it["dx"], it["dy"], it.get("rad", r)))
            continue
        dots = it.get("dots") or [(it["dx"], it["dy"], 0.0)]
        pick = None
        for (DX, DY, DD) in dots:
            it["dx"], it["dy"] = DX, DY
            cands = []
            zoom = bool(it.get("zoom"))
            rad_i = it.get("rad", r)
            if not zoom:
                for rad in (1.7, 2.4, 3.3, 4.4, 5.8, 7.5, 9.5):
                    for k in range(20):
                        ang = 2 * math.pi * k / 20
                        cands.append((it["dx"] + rad * r * math.cos(ang), it["dy"] + rad * r * math.sin(ang), 0.0, ""))
            step = r * (0.5 if zoom else 1.2)
            hw = max(r, rad_i * 0.95) if zoom else r
            xs = [it["plo"] + hw + k * step for k in range(int((it["phi"] - it["plo"] - 2 * hw) / step) + 1)]
            # 확대 그림과 틀의 이름표: 가장 가까운 바깥 가장자리 쪽 여백에 둔다(더 먼 가장자리는 벌점)
            dist = {"T": it["dy"], "B": Hc - it["dy"]}
            if zoom and not it.get("tag"):                            # 그림 맨 왼쪽·오른쪽 가장자리 바깥도 후보(양쪽 여백은 같게 맞춘다)
                if it["plo"] <= 1e-6:
                    dist["L"] = it["dx"] - it["plo"]
                if abs(it["phi"] - Wtot) < 1.0:
                    dist["R"] = it["phi"] - it["dx"]
            dmin = min(dist.values())
            pen = (lambda e: 0.0) if not zoom else (lambda e: (dist[e] - dmin) / r * 1.6 if e in dist else 1e3)
            for x in xs:
                cands.append((x, -1.3 * r, 1.0 + pen("T"), "T"))
                cands.append((x, Hc + 1.3 * r, 1.0 + pen("B"), "B"))
            if zoom:
                for e in ("L", "R"):
                    if e in dist:
                        ys = [r + k * step for k in range(int((Hc - 2 * r) / step) + 1)] + [min(max(it["dy"] + k * r * 0.35, r), Hc - r) for k in range(-6, 7)]
                        for yy in ys:
                            cands.append((-1.3 * r - (rad_i - r) if e == "L" else Wtot + 1.3 * r + (rad_i - r), yy, 1.0 + pen(e), e))
            best, bc = None, 1e18
            for x, y, extra, side in cands:
                if side in ("L", "R"):
                    pass
                elif not (it["plo"] + hw <= x <= it["phi"] - hw):
                    continue
                if extra == 0.0 and (zoom or not (r <= y <= Hc - r)):
                    continue                                        # 확대 그림은 번호를 그림 바깥 여백에만 둔다(글자를 가리지 않게)
                cst = extra + boxfrac(x, y, r * 1.0) * 300 + math.hypot(x - it["dx"], y - it["dy"]) / r * (0.7 if zoom else 1.1)
                if cst >= bc:
                    continue
                L = math.hypot(it["dx"] - x, it["dy"] - y)
                n = max(1, int((L - r) / 3))
                hits = run = brun = 0
                for s in range(n):
                    t = (r + (L - r) * s / n) / (L or 1)
                    px_, py_ = x + (it["dx"] - x) * t, y + (it["dy"] - y) * t
                    if math.hypot(px_ - it["dx"], py_ - it["dy"]) < 1.5 * r:
                        continue                                   # 가리키는 점 둘레는 원래 글자 위이므로 뺀다
                    if at(px_, py_):
                        hits += 1; run += 1; brun = max(brun, run)
                    else:
                        run = 0
                cst += hits / n * (260 if zoom else 90) + brun * (14 if zoom else 6) + (10 if hits else 0)
                if cst >= bc:
                    continue
                bad = False
                for (px, py, qx, qy, prad) in placed:
                    if math.hypot(px - x, py - y) < (prad + rad_i) * 1.12:
                        bad = True
                        break
                    if segx((x, y), (it["dx"], it["dy"]), (px, py), (qx, qy)):
                        cst += 6
                    if segdist(px, py, (x, y), (it["dx"], it["dy"])) < 1.05 * r:
                        cst += 20
                    if segdist(x, y, (px, py), (qx, qy)) < 1.05 * r:
                        cst += 20
                if bad:
                    continue
                for ot in items:
                    if ot is not it and not ot.get("tag") and math.hypot(ot["dx"] - x, ot["dy"] - y) < 1.4 * r:
                        cst += 25
                if cst < bc:
                    best, bc = (x, y), cst
            if best is not None:
                bc += DD / r * 2.0
            if best is not None and (pick is None or bc < pick[0]):
                pick = (bc, best, DX, DY)
        if pick:
            _, best, it["dx"], it["dy"] = pick
        else:
            best = None
        if best is None:
            best = (it["tx"], -1.3 * r)
        it["lx"], it["ly"] = best
        placed.append((best[0], best[1], it["dx"], it["dy"], it.get("rad", r)))
    for it in items:                                   # 고른 지시선이 글자 자리를 지나는지 잰다(가리키는 점 둘레 1.5 r는 뺀다)
        if it.get("tag") or it.get("fixed"):
            continue
        x, y = it["lx"], it["ly"]
        L = math.hypot(it["dx"] - x, it["dy"] - y)
        n = max(1, int((L - r) / 3)); run = best_run = hits = 0
        for s in range(n):
            tt = (r + (L - r) * s / n) / (L or 1)
            px, py = x + (it["dx"] - x) * tt, y + (it["dy"] - y) * tt
            if math.hypot(px - it["dx"], py - it["dy"]) < 1.5 * r:
                continue
            if at(px, py):
                hits += 1; run += 1; best_run = max(best_run, run)
            else:
                run = 0
        it["hit_run"] = best_run
        LEADER_DIAG[(_CAP[0], it["n"])] = (best_run, round(hits / n, 2))
    return items


def _figure_panels(panels, caption, color="#D9630B", max_h_mm=None, r_override=None, frames=None):
    """그림 한 장 또는 여러 장을 가로로 붙이고 번호 표시를 얹은 SVG 글자열.
    panels = [{path, marks, crop}]. 번호 동그라미는 그림 위아래 여백에 두고 지시선과 작은 점으로 가리킨다.
    marks의 좌표는 원본 그림 기준 비율이다. crop 밖의 표시는 그리지 않는다. 표시 위치(lx, ly)를 적으면 그 자리에 둔다."""
    esc = html.escape
    Hc = 1000.0
    loaded = []
    for pn in panels:
        from PIL import Image as _I
        w, h = _I.open(pn["path"]).size
        x0, y0, x1, y1 = pn.get("crop") or (0.0, 0.0, 1.0, 1.0)
        data, _w, _h = _img_data(pn["path"], max_w=1800, crop=pn.get("crop"))
        cw, ch = (x1 - x0) * w, (y1 - y0) * h
        sc = Hc / ch
        loaded.append(dict(pn, data=data, w=w, h=h, x0=x0, y0=y0, cw=cw, ch=ch, sc=sc, W=cw * sc))
    gap = 24.0
    W = sum(p["W"] for p in loaded) + gap * (len(loaded) - 1)
    r = r_override or max(15.0, 0.014 * W)
    items = []                                   # (밴드, 번호, 목표 x, 목표 y, 고정 라벨 x, y)
    ox = 0.0
    for p in loaded:
        p["ox"] = ox
        for n, mx, my, lx, ly in (p.get("marks") or []):
            tx = ox + (mx - p["x0"]) * p["w"] * p["sc"]
            ty = (my - p["y0"]) * p["h"] * p["sc"]           # 여백을 더하기 전 그림 안 좌표
            if not (ox <= tx <= ox + p["W"] and 0 <= ty <= Hc):
                continue                                       # 잘라 낸 범위 밖의 표시는 그리지 않는다
            fixed = None if lx is None else (ox + (lx - p["x0"]) * p["w"] * p["sc"], (ly - p["y0"]) * p["h"] * p["sc"])
            items.append(dict(n=n, tx=tx, ty=ty, fixed=fixed, lo=ox + r, hi=ox + p["W"] - r, plo=ox, phi=ox + p["W"], zoom=bool(p.get("crop") and p["crop"] != (0.0, 0.0, 1.0, 1.0))))
        ox += p["W"] + gap
    for crop_f, label_f in (frames or []):         # 뒤에 이어지는 확대 그림의 범위를 틀로 그리고 이름표(그림 번호)를 여백에 둔다
        p0 = loaded[0]
        fx0 = p0["ox"] + (crop_f[0] - p0["x0"]) * p0["w"] * p0["sc"]
        fx1 = p0["ox"] + (crop_f[2] - p0["x0"]) * p0["w"] * p0["sc"]
        fy0 = (crop_f[1] - p0["y0"]) * p0["h"] * p0["sc"]
        fy1 = (crop_f[3] - p0["y0"]) * p0["h"] * p0["sc"]
        up = fy0 <= Hc - fy1
        items.append(dict(n=label_f, tag=True, tx=(fx0 + fx1) / 2, ty=fy0 if up else fy1, fixed=None, rad=r * 2.3, frame=(fx0, fy0, fx1, fy1),
                          lo=0, hi=W, plo=0.0, phi=W, zoom=True))
    auto = items and all("화면" in str(p["path"]).replace("\\", "/") for p in loaded)
    if auto:
        try:
            _auto_place(loaded, items, r, Hc, sum(p["W"] for p in loaded) + gap * (len(loaded) - 1))
        except ImportError:
            auto = False
    if auto:
        Wp = sum(p["W"] for p in loaded) + gap * (len(loaded) - 1)
        mt = max(6.0, -min(i["ly"] - i.get("rad", r) * (0.45 if i.get("tag") else 1) for i in items) + 4)
        mb = max(6.0, max(i["ly"] + i.get("rad", r) * (0.45 if i.get("tag") else 1) for i in items) - Hc + 4)
        ml = max(0.0, -min(i["lx"] - r for i in items) + 4)
        mr = max(0.0, max(i["lx"] + r for i in items) - Wp + 4)
        ml = mr = max(ml, mr)                                # 좌우 여백은 같게 두어 그림이 가운데에 선다
        H = mt + Hc + mb
        W = Wp + ml + mr
        g = []
        for p in loaded:
            g.append(f'<image x="{p["ox"] + ml:.1f}" y="{mt:.1f}" width="{p["W"]:.1f}" height="{Hc:.1f}" preserveAspectRatio="none" href="{p["data"]}"/>'
                     f'<rect x="{p["ox"] + ml:.1f}" y="{mt:.1f}" width="{p["W"]:.1f}" height="{Hc:.1f}" fill="none" stroke="#B5B5B5" stroke-width="2"/>')
        lines, dots, circles = [], [], []
        for i in items:
            ty = mt + i["dy"]
            if i.get("frame"):
                a, b, c_, d_ = i["frame"]
                g.append(f'<rect x="{a + ml:.1f}" y="{mt + b:.1f}" width="{c_ - a:.1f}" height="{d_ - b:.1f}" fill="none" stroke="{color}" stroke-width="{r*0.16:.1f}" stroke-dasharray="{r*0.7:.1f} {r*0.35:.1f}"/>')
            lines.append(f'<line x1="{i["lx"] + ml:.1f}" y1="{mt + i["ly"]:.1f}" x2="{i["dx"] + ml:.1f}" y2="{ty:.1f}" stroke="#fff" stroke-width="{r*0.24:.1f}" stroke-opacity="0.85" stroke-linecap="round"/>'
                         f'<line x1="{i["lx"] + ml:.1f}" y1="{mt + i["ly"]:.1f}" x2="{i["dx"] + ml:.1f}" y2="{ty:.1f}" stroke="{color}" stroke-width="{r*0.09:.1f}" stroke-opacity="0.95"/>')
            if i.get("tag"):
                tw, th = i["rad"] * 2 * 0.92, r * 1.7
                circles.append(f'<rect x="{i["lx"] + ml - tw/2:.1f}" y="{mt + i["ly"] - th/2:.1f}" width="{tw:.1f}" height="{th:.1f}" rx="{th*0.3:.1f}" fill="{color}" stroke="#fff" stroke-width="{r*0.06:.1f}"/>'
                               f'<text x="{i["lx"] + ml:.1f}" y="{mt + i["ly"] + r*0.4:.1f}" text-anchor="middle" font-size="{r*1.05:.1f}" font-weight="700" fill="#fff">{esc(i["n"])}</text>')
                continue
            dots.append(f'<circle cx="{i["dx"] + ml:.1f}" cy="{ty:.1f}" r="{r*0.2:.1f}" fill="{color}" stroke="#fff" stroke-width="{r*0.06:.1f}"/>')
            circles.append(f'<circle cx="{i["lx"] + ml:.1f}" cy="{mt + i["ly"]:.1f}" r="{r:.1f}" fill="{color}" stroke="#fff" stroke-width="{r*0.06:.1f}"/>'
                           f'<text x="{i["lx"] + ml:.1f}" y="{mt + i["ly"] + r*0.36:.1f}" text-anchor="middle" font-size="{r*1.1:.1f}" font-weight="700" fill="#fff">{esc(i["n"])}</text>')
        body = "".join(g) + "".join(lines) + "".join(dots) + "".join(circles)
        pad = 0.0
        if max_h_mm:
            want = H * 170.0 / max_h_mm
            if want > W:
                pad = (want - W) / 2
        Wt = W + 2 * pad
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {Wt:.0f} {H:.0f}" role="img" aria-label="{esc(caption)}">'
                f'<rect width="{Wt:.0f}" height="{H:.0f}" fill="#fff"/><g transform="translate({pad:.1f} 0)">' + body + "</g></svg>")
    top = [i for i in items if i["fixed"] is None and i["ty"] < Hc / 2]
    bot = [i for i in items if i["fixed"] is None and i["ty"] >= Hc / 2]
    band = r * 2.6
    mt = band if top else 6.0
    mb = band if bot else 6.0
    def spread(group):
        group.sort(key=lambda i: i["tx"])
        pos = [min(max(i["tx"], i["lo"]), i["hi"]) for i in group]
        for k in range(1, len(pos)):
            pos[k] = max(pos[k], pos[k - 1] + 2.3 * r)
        for k in range(len(pos) - 2, -1, -1):
            pos[k] = min(pos[k], pos[k + 1] - 2.3 * r) if pos[k + 1] - pos[k] < 2.3 * r else pos[k]
        for i, x in zip(group, pos):
            i["lx"] = x
    spread(top); spread(bot)
    for i in top:
        i["ly"] = mt / 2 - 1
    for i in bot:
        i["ly"] = mt + Hc + mb / 2 + 1
    for i in items:
        if i["fixed"]:
            i["lx"], i["ly"] = i["fixed"][0], mt + i["fixed"][1]
    H = mt + Hc + mb
    g = []
    for p in loaded:
        g.append(f'<image x="{p["ox"]:.1f}" y="{mt:.1f}" width="{p["W"]:.1f}" height="{Hc:.1f}" preserveAspectRatio="none" href="{p["data"]}"/>'
                 f'<rect x="{p["ox"]:.1f}" y="{mt:.1f}" width="{p["W"]:.1f}" height="{Hc:.1f}" fill="none" stroke="#B5B5B5" stroke-width="2"/>')
    lines, dots, circles = [], [], []
    for i in items:
        ty = mt + i["ty"]
        lines.append(f'<line x1="{i["lx"]:.1f}" y1="{i["ly"]:.1f}" x2="{i["tx"]:.1f}" y2="{ty:.1f}" stroke="{color}" stroke-width="{r*0.09:.1f}" stroke-opacity="0.85"/>')
        dots.append(f'<circle cx="{i["tx"]:.1f}" cy="{ty:.1f}" r="{r*0.2:.1f}" fill="{color}" stroke="#fff" stroke-width="{r*0.06:.1f}"/>')
        circles.append(f'<circle cx="{i["lx"]:.1f}" cy="{i["ly"]:.1f}" r="{r:.1f}" fill="{color}"/>'
                       f'<text x="{i["lx"]:.1f}" y="{i["ly"] + r*0.36:.1f}" text-anchor="middle" font-size="{r*1.1:.1f}" font-weight="700" fill="#fff">{esc(i["n"])}</text>')
    body = "".join(g) + "".join(lines) + "".join(dots) + "".join(circles)
    pad = 0.0
    if max_h_mm:                                   # 본문 폭 170 mm에서 높이가 max_h_mm를 넘지 않도록 좌우에 흰 여백을 둔다
        want = H * 170.0 / max_h_mm
        if want > W:
            pad = (want - W) / 2
    Wt = W + 2 * pad
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {Wt:.0f} {H:.0f}" role="img" aria-label="{esc(caption)}">'
            f'<rect width="{Wt:.0f}" height="{H:.0f}" fill="#fff"/><g transform="translate({pad:.1f} 0)">' + body + "</g></svg>")


def figure_panels(panels, caption, color="#D9630B", max_h_mm=None, frames=None):
    _CAP[0] = caption
    svg = _figure_panels_fit(panels, caption, color, max_h_mm, frames)
    if max_h_mm and max_h_mm > 112:                    # 112 mm보다 큰 그림은 쪽에서 높이 상한을 이 값으로 올린다(manualhtml.figfx)
        svg = svg.replace("<svg ", f'<svg data-maxh="{int(max_h_mm)}" ', 1)
    return svg


def _figure_panels_fit(panels, caption, color="#D9630B", max_h_mm=None, frames=None):
    """_figure_panels를 되풀이해 번호 동그라미가 인쇄했을 때 지름 약 6 mm가 되게 한다.
    인쇄 폭은 본문 폭 170 mm와 그림 높이 상한(112 mm 또는 h=) 가운데 작은 쪽으로 계산한다(좁고 긴 확대 그림도 같은 크기)."""
    r = None
    hmax = max_h_mm if max_h_mm else 112.0
    for _ in range(6):
        svg = _figure_panels(panels, caption, color, max_h_mm, r, frames)
        m = re.search(r'viewBox="0 0 (\d+) (\d+)"', svg)
        Wt, Ht = float(m.group(1)), float(m.group(2))
        wmm = min(170.0, hmax * Wt / Ht)
        r_new = max(15.0, min(3.0 * Wt / wmm, 0.06 * Wt))
        if r is not None and abs(r_new - r) < 0.5:
            break
        r = r_new
    return svg


def symbol_manifest():
    f = pathlib.Path(__file__).resolve().parents[1] / "assets" / "iso7010" / "iso7010.json"
    return json.loads(f.read_text(encoding="utf-8"))


def safety_table_md(spec, meta):
    """@안전표지 캡션 | W012=위치 | W017=위치 … → 기호·번호·뜻·관련 위치 표. 위치를 비우면 「입력 필요」."""
    parts = [x.strip() for x in spec.split("|")]
    man = symbol_manifest()
    rows = []
    for x in parts[1:]:
        code, _, where = x.partition("=")
        code = code.strip()
        if code not in man:
            raise SystemExit(f"안전표지: 목록에 없는 번호 {code}")
        m = man[code]
        rows.append(f"| ⟦sym:{code}⟧ | {code} | {m['ko']}<br>({m['en']}) | {where.strip() or need('관련 위치')} |")
    tbl = "\n".join([f"표: {parts[0]} {{w=!1200,!1000,4200,4600}}", "| 기호 | 번호 | 뜻 | 관련 위치 |", "|---|---|---|---|"] + rows)
    cc = [c.strip().partition("=")[0].strip() for c in parts[1:]]
    cc = [c for c in cc if c in man and not man[c].get("license", "").lower().startswith("public domain")]
    if cc:                           # 저작자 표시 조건이 붙은 기호는 표 바로 아래에도 밝힌다
        tbl += "\n\n" + "; ".join(f"{c} 기호: 저작자 {man[c].get('author', '')}, {man[c].get('license', '')}(같은 조건으로 공유, 원본 그대로 사용)" for c in cc) + ". 자세한 조건은 부록의 「그림 출처」에 있다."
    return tbl



def _cond_text(m):
    lic = m.get("license", "")
    if lic.lower().startswith("public domain"):
        return "퍼블릭 도메인(Wikimedia Commons 표시)"
    return f"{lic}. 저작자 {m.get('author', '')}를 밝히고 같은 조건으로 공유한다. 원본 파일을 고치지 않았다. 출처: Wikimedia Commons"


def used_symbols(md):
    """원고에서 쓰인 ISO 7010 기호 번호(글 속 ⟦sym:…⟧와 ```인포 보호구 블록의 번호 줄)를 처음 나온 순서로 돌려준다."""
    out = []
    for mm in re.finditer(r"⟦sym:([A-Z0-9, ]+)⟧", md):
        for c in re.split(r"[ ,]+", mm.group(1).strip()):
            if c and c not in out:
                out.append(c)
    for blk in re.finditer(r"```인포 보호구[^\n]*\n(.*?)```", md, re.S):
        for ln in blk.group(1).split("\n"):
            m = re.match(r"\s*([A-Z]\d{3})\s*\|", ln)
            if m and m.group(1) not in out:
                out.append(m.group(1))
    return out


def symbol_source_table(md):
    """문서에 쓰인 ISO 7010 기호 전부의 사용 조건 표(저작자 표시가 필요한 기호는 조건 칸에 저작자를 적는다). 퍼블릭 도메인이 아닌 기호(저작자 표시 조건)는 맨 앞에 둔다."""
    man = symbol_manifest()
    used = [c for c in used_symbols(md) if c in man]
    if not used:
        return ""
    used.sort(key=lambda c: (man[c].get("license", "").lower().startswith("public domain"), c))
    rows = [f"| ⟦sym:{c}⟧ | {c} | {_cond_text(man[c])} |" for c in used]
    return "\n".join(["표: 안전 기호 그림의 출처와 사용 조건 {w=!1200,!1000,7600}", "| 기호 | 번호 | 사용 조건 |", "|---|---|---|"] + rows)


FRAMED_H = 82.0            # 확대 그림이 뒤따르는 전체 화면 그림의 높이 상한(mm). 번호가 없으니 조금 줄여 쪽을 덜 비운다


def _follow_zooms(src_lines, k, names, figs, kw):
    """전체 화면 그림(crop 없음, marks 있음) 뒤에 같은 그림 파일의 확대 그림(crop)이 이어지면 [(crop, 이름표)]를 돌려준다.
    다음 소절 제목이나 다른 그림 파일이 나오면 거기서 멈춘다. 이름표는 확대 그림의 그림 번호다."""
    if "crop" in kw or "marks" not in kw:
        return []
    out, n = [], figs
    while k < len(src_lines):
        ln = src_lines[k]; k += 1
        if re.match(r"^#{1,3} ", ln):
            break
        if ln.startswith("```인포 "):
            n += 1
            continue
        if ln.startswith("@그림 "):
            parts = [x.strip() for x in ln[4:].split("|")]
            n += 1
            kv = dict(x.split("=", 1) for x in parts[2:] if "=" in x)
            if parts[0].strip() != names[0]:
                break
            if "crop" in kv:
                out.append((parse_crop(kv["crop"]), f"그림 {n}"))
    return out


def expand(md, base, meta, outdir):
    """원고의 지시문을 풀어 build_html.py가 읽는 일반 md로 바꾼다.
    @표 파일 | 제목 | cols=A,B | where=열=값 | w=!800,2000 | wide
    @그림 파일 | 캡션 | marks=1:0.4:0.2,2:0.7:0.5 | crop=0:0:1:0.5 | color=#D9630B
    @그림 가.png | 캡션 | h=90 (그림 높이를 90 mm 안으로 줄인다)
    @그림 가.png+나.png | 캡션 | marks=… | marks2=… (그림을 가로로 붙인다)
    {{이름}} → doc.json vars 값(없으면 「입력 필요: 이름」)
    <!-- 위험: 고온 --> … <!-- /위험 --> → doc.json hazards에 있을 때만 남긴다
    <!-- 해당: 로봇 --> … <!-- /해당 --> → doc.json features에 있을 때만 남긴다
    <!-- 한쪽 --> → 바로 앞 제목 절을 한 쪽 단위로 표시(검사용, 원고에서는 지운다)"""
    base = pathlib.Path(base)
    outdir = pathlib.Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    hazards = set(meta.get("hazards", []))
    vars_ = dict(meta.get("vars", {}))
    tdir = pathlib.Path(__file__).resolve().parents[1] / "templates"
    def inc(m):                       # @포함 skill:파일.md → 이 스킬의 기본 문구, 그 밖은 원고 폴더 기준
        name = m.group(1).strip()
        p = tdir / name[6:] if name.startswith("skill:") else base / name
        return p.read_text(encoding="utf-8").rstrip("\n")
    md = re.sub(r"^@포함 (.+)$", inc, md, flags=re.M)
    # 위험 조건 블록
    def cond(m):
        names = {x.strip() for x in re.split(r"[,/]", m.group(1))}
        return m.group(2) if names & hazards else ""
    md = re.sub(r"<!--\s*위험:\s*(.+?)\s*-->\n(.*?)<!--\s*/위험\s*-->\n?", cond, md, flags=re.S)
    feats = set(meta.get("features", []))                 # <!-- 해당: 로봇 --> … <!-- /해당 --> 는 features에 있을 때만 남는다
    def cond2(m):
        names = {x.strip() for x in re.split(r"[,/]", m.group(1))}
        return m.group(2) if names & feats else ""
    md = re.sub(r"<!--\s*해당:\s*(.+?)\s*-->\n(.*?)<!--\s*/해당\s*-->\n?", cond2, md, flags=re.S)
    md = re.sub(r"<!--(?!\s*(한쪽|쪽나눔|pagebreak)\s*-->).*?-->\n?", "", md, flags=re.S)       # 안내 주석은 지운다
    JOSA = {"은": "는", "는": "는", "을": "를", "를": "를", "이": "가", "가": "가", "과": "와", "와": "와"}
    def var(m):                                  # {{이름}}은 → 받침에 맞춰 은/는, 을/를, 이/가, 과/와
        val = vars_.get(m.group(1))
        if not val:
            return need(m.group(1)) + (m.group(2) or "")
        j = m.group(2)
        last = str(val).rstrip()[-1:]
        if j and "가" <= last <= "힣":
            batchim = (ord(last) - 0xAC00) % 28
            j = {"는": ("은", "는"), "를": ("을", "를"), "가": ("이", "가"), "와": ("과", "와")}[JOSA[j]][0 if batchim else 1]
        return str(val) + (j or "")
    md = re.sub(r"\{\{\s*([^{}]+?)\s*\}\}(?:(은|는|을|를|이|가|과|와)(?![가-힣]))?", var, md)
    md = re.sub(r"^> (위험|경고|주의|중요|알림)\[([A-Z]\d{3}(?:[ ,]+[A-Z]\d{3})*)\]\s*[:：]\s*",
                lambda m: f"> {'중요' if m.group(1) == '알림' else m.group(1)}: ⟦sym:{','.join(re.split(r'[ ,]+', m.group(2)))}⟧", md, flags=re.M)
    md = re.sub(r"^> 알림\s*[:：]", "> 중요:", md, flags=re.M)
    out, figs, n = [], 0, 0
    drawn_marks = {}                      # 그림 파일 이름 → 그림에 실제로 그려진 번호(검사용)
    src_lines = md.replace("\r\n", "\n").split("\n")
    k_ln = 0
    while k_ln < len(src_lines):
        ln = src_lines[k_ln]; k_ln += 1
        if ln.startswith("```인포 "):                                # ```인포 종류 | 캡션 … ``` → 인포그래픽 SVG(infographics.py)
            body = []
            while k_ln < len(src_lines) and not src_lines[k_ln].startswith("```"):
                body.append(src_lines[k_ln]); k_ln += 1
            k_ln += 1
            head = [x.strip() for x in ln[5:].split("|")]
            import infographics
            figs += 1
            cap = head[1] if len(head) > 1 else ""
            svg = infographics.render(head[0], body, cap, pathlib.Path(__file__).resolve().parents[1] / "assets" / "iso7010")
            fp = outdir / "fig" / f"fig{figs:02d}.svg"
            fp.parent.mkdir(exist_ok=True)
            fp.write_text(svg, encoding="utf-8")
            drawn_marks[f"fig{figs:02d}"] = []
            out.append(f"![{cap}]({fp.as_posix()})")
            continue
        if ln.startswith("@표 "):
            parts = [x.strip() for x in ln[3:].split("|")]
            kw = dict(x.split("=", 1) for x in parts[2:] if "=" in x)
            where = tuple(kw["where"].split("=", 1)) if "where" in kw else None
            out.append(table_md(base / parts[0], parts[1] if len(parts) > 1 else "표", cols=kw["cols"].split(",") if "cols" in kw else None,
                                where=where, widths=kw.get("w"), wide="wide" in parts[2:]))
            continue
        if ln.strip() == "@기호출처":
            out.append("⟦기호출처⟧")
            continue
        if ln.startswith("@안전표지 "):
            out.append(safety_table_md(ln[6:], meta))
            continue
        if ln.startswith("@그림 "):
            parts = [x.strip() for x in ln[4:].split("|")]
            kw = dict(x.split("=", 1) for x in parts[2:] if "=" in x)
            cap = parts[1] if len(parts) > 1 else ""
            names = [x.strip() for x in parts[0].split("+")] if parts[0] and parts[0] != "-" else []
            srcs = [base / x for x in names]
            figs += 1
            if srcs and all(x.exists() for x in srcs):
                panels = [dict(path=x, marks=parse_marks(kw.get("marks" if k == 0 else f"marks{k+1}")),
                               crop=parse_crop(kw.get("crop" if k == 0 else f"crop{k+1}"))) for k, x in enumerate(srcs)]
                frames = _follow_zooms(src_lines, k_ln, names, figs, kw) if len(srcs) == 1 and "화면" in names[0] else []
                full_marks = [m[0] for m in panels[0]["marks"]]
                if frames:                       # 뒤에 확대 그림이 이어지면 전체 그림에는 틀만 그리고, 틀 안의 번호는 확대 그림에만 그린다
                    inside = lambda m: any(c[0] <= m[1] <= c[2] and c[1] <= m[2] <= c[3] for c, _ in frames)
                    panels[0]["marks"] = [m for m in panels[0]["marks"] if not inside(m)]
                svg = figure_panels(panels, cap, kw.get("color", "#D9630B"), float(kw["h"]) if "h" in kw else (FRAMED_H if frames else None), frames or None)
            else:
                svg = figure_svg(None, cap)
            if srcs and all(x.exists() for x in srcs):
                drawn_marks[f"fig{figs:02d}"] = [m[0] for pn in panels for m in pn["marks"]
                                                 if pn["crop"][0] <= m[1] <= pn["crop"][2] and pn["crop"][1] <= m[2] <= pn["crop"][3]]
                if frames:                       # 틀 안의 번호는 확대 그림에서 확인하므로 전체 그림의 번호로 센다
                    drawn_marks[f"fig{figs:02d}"] = full_marks
            fp = outdir / "fig" / f"fig{figs:02d}.svg"
            fp.parent.mkdir(exist_ok=True)
            fp.write_text(svg, encoding="utf-8")
            out.append(f"![{cap}]({fp.as_posix()})")
            continue
        out.append(ln)
    joined = "\n".join(out)
    if "⟦기호출처⟧" in joined:
        joined = joined.replace("⟦기호출처⟧", symbol_source_table(joined) or "이 매뉴얼은 ISO 7010 기호 그림을 쓰지 않는다.")
        out = joined.split("\n")
    (outdir / "fig").mkdir(exist_ok=True)
    (outdir / "fig" / "marks.json").write_text(json.dumps(drawn_marks, ensure_ascii=False), encoding="utf-8")
    return autobreak("\n".join(out))


def autobreak(md):
    """한 쪽 단위(<!-- 한쪽 -->) 절은 새 쪽에서 시작하고, 그 다음 절도 새 쪽에서 시작하게 쪽 나눔을 넣는다.
    ## 제목 바로 아래 첫 ### 소절이 한 쪽 단위이면 ## 제목부터 새 쪽에서 시작한다(제목만 쪽 끝에 남지 않게)."""
    ls, out, unit, carry = md.split("\n"), [], False, False
    mark = r"^<!--\s*한쪽\s*-->"
    for k, ln in enumerate(ls):
        m = re.match(r"^(##{1,2}) ", ln)
        if m:
            rest = [x for x in ls[k + 1:] if x.strip()]
            nxt = rest[0] if rest else ""
            carry_next = False
            starts_unit = bool(re.match(mark, nxt)) or (m.group(1) == "##" and nxt.startswith("### ") and len(rest) > 1 and bool(re.match(mark, rest[1])))
            if m.group(1) == "##" and not starts_unit and rest and not nxt.startswith("#"):      # 짧은 설명 글(3줄 이내) 뒤에 한 쪽 단위 소절이 바로 오면 ## 제목도 그 쪽에서 시작한다
                k2 = next((j for j, x in enumerate(rest) if x.startswith("#")), None)
                if k2 is not None and 0 < k2 <= 3 and rest[k2].startswith("### ") and k2 + 1 < len(rest) and re.match(mark, rest[k2 + 1]):
                    starts_unit = True
                    carry_next = True
            last = next((x for x in reversed(out) if x.strip()), "")
            if (unit or starts_unit) and not re.match(r"^<!--\s*(쪽나눔|pagebreak)\s*-->", last) and not (m.group(1) == "###" and (last.startswith("## ") or carry)):
                out.append("<!-- 쪽나눔 -->")
            unit = starts_unit
            carry = carry_next
            carry_next = False
        elif re.match(r"^# ", ln):
            unit = False
        out.append(ln)
    return "\n".join(out)
