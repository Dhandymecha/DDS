# 좌우 기준선 검사: 쪽마다(PDF), 화면 폭 1440·900·390마다(HTML) 제목·본문·표·그림·상자의 왼쪽·오른쪽 끝이
# 쪽 여백(기준선)에서 1 mm를 넘게 벗어나면 실패로 잡는다. 좁은 그림은 가운데에 있어야 한다.
# 사용: python -I check_layout.py <빌드 폴더> [--no-html] [--no-pdf]
import sys, pathlib, re
sys.stdout.reconfigure(encoding="utf-8")
build = pathlib.Path(sys.argv[1])
MM = 72 / 25.4
TOL = 1.0
fails, notes = [], []
HL = [(1.0, 0.9373, 0.6196), (1.0, 0.8471, 0.6902)]

# ---------- PDF: 쪽마다 ----------
if "--no-pdf" not in sys.argv and (build / "매뉴얼.pdf").exists():
    import fitz
    doc = fitz.open(build / "매뉴얼.pdf")
    W = doc[0].rect.width
    L, R = 10 * MM, W - 10 * MM
    top, bot = 22 * MM, doc[0].rect.height - 22 * MM          # 머리말·바닥글 밖
    nobj = 0
    for pno in range(1, len(doc)):                           # 1쪽은 표지(여백 없는 전체 면)
        pg = doc[pno]
        rects = []
        for d in pg.get_drawings():
            r = d["rect"]
            if r.y0 < top or r.y1 > bot or r.height > pg.rect.height * 0.9:
                continue
            f = d.get("fill")
            if f and r.height < 1.2 and all(abs(a - .478) < .01 for a in f):          # 머리행 아래 선(#7A7A7A)은 칸마다 조금 넘치게 그려진 뒤 쪽에서 잘린다. 보이는 모양이 아니므로 뺀다
                continue
            if f and any(all(abs(a - b) < 0.02 for a, b in zip(f, hl)) for hl in HL):      # 「입력 필요」·「확정 전」 칠한 글자 바탕은 줄바꿈 때 상자 모양이 달라진다
                continue
            rects.append(fitz.Rect(r))
        rects.sort(key=lambda r: r.y0)
        clusters = []                                         # 위아래로 이어진 선·칸 바탕을 한 덩어리(표, 상자)로 합친다
        for r in rects:
            if clusters and r.y0 <= clusters[-1].y1 + 2.5:
                clusters[-1] |= r
            else:
                clusters.append(fitz.Rect(r))
        objs = [("표·상자", c) for c in clusters if c.width >= 100 * MM]
        imgs = []
        for im in pg.get_image_info():
            r = fitz.Rect(im["bbox"])
            if r.y0 < top or r.y1 > bot:
                continue
            imgs.append(r)
        imgs.sort(key=lambda r: r.y0)
        groups = []                                          # 같은 높이에 나란한 그림은 한 그림으로 본다
        for r in imgs:
            if groups and r.y0 < groups[-1].y1 - 2:
                groups[-1] |= r
            else:
                groups.append(fitz.Rect(r))
        objs += [("그림", g) for g in groups if g.width >= 100 * MM]
        for kind, r in objs:
            nobj += 1
            dl, dr = r.x0 - L, R - r.x1
            full = abs(dl) <= TOL * MM and abs(dr) <= TOL * MM
            centered = abs(dl - dr) <= TOL * MM and dl >= -TOL * MM
            if not (full or centered):
                key = f"[좌우 기준선] {pno+1}쪽 {kind}: 왼쪽 {dl/MM:+.1f} mm, 오른쪽 {dr/MM:+.1f} mm (기준 0, 좁은 것은 가운데)"
                if key not in fails:
                    fails.append(key)
        words = [w for w in pg.get_text("words") if top <= w[1] and w[3] <= bot]
        if words:
            lo, hi = min(w[0] for w in words), max(w[2] for w in words)
            if lo < L - TOL * MM:
                fails.append(f"[좌우 기준선] {pno+1}쪽 글자가 왼쪽 기준선보다 {(L-lo)/MM:.1f} mm 나갔다")
            if hi > R + TOL * MM:
                fails.append(f"[좌우 기준선] {pno+1}쪽 글자가 오른쪽 기준선보다 {(hi-R)/MM:.1f} mm 나갔다")
    notes.append(f"좌우 기준선(PDF): {len(doc)-1}쪽, 넓은 표·그림·상자 {nobj}개 확인")

    # 표 끝 선 검사: 쪽을 넘는 표의 앞쪽 끝에 떨어진 선, 마지막 행 아래 두 줄, 쪽 아래에 걸린 머리행 조각
    page_bot = doc[0].rect.height - 25 * MM
    nrules = 0
    for pno in range(1, len(doc)):
        pg = doc[pno]
        hl, vl, hdr = {}, [], []
        for d in pg.get_drawings():
            r, f = d["rect"], d.get("fill")
            if not f or not all(abs(a - f[0]) < .01 for a in f):
                continue
            g = f[0]
            if abs(g - .8627) < .01 and r.height > 3 and r.y0 < page_bot - .5 < r.y1 - 1:
                msg = f"[표 끝 선] {pno+1}쪽 쪽 아래에 머리행 조각이 걸렸다"
                if msg not in fails:
                    fails.append(msg)
            if .6 < g < .9 and r.height < 1.5 and r.width > 20 and r.y0 < page_bot + 2:
                hl[round(r.y0 * 2) / 2] = hl.get(round(r.y0 * 2) / 2, 0) + r.width
            if .6 < g < .9 and r.width < 1.5 and r.height > 5:
                vl.append(r)
        if not hl:
            continue
        wide = max(hl.values())
        ys = sorted(y for y, w in hl.items() if w >= wide * .6)
        nrules += len(ys)
        words = [(w[1] + w[3]) / 2 for w in pg.get_text("words") if w[1] >= top and w[3] <= page_bot + 2]
        pics = [fitz.Rect(im["bbox"]) for im in pg.get_image_info()]
        for a, b in zip(ys, ys[1:]):
            if b - a < 4:
                fails.append(f"[표 끝 선] {pno+1}쪽 선이 두 줄로 겹쳤다(y {a:.0f}, {b:.0f} pt)")
            elif not any(a < y < b for y in words) and not any(a < v.y1 and v.y0 < b for v in vl) and not any(a < i.y1 and i.y0 < b for i in pics):
                fails.append(f"[표 끝 선] {pno+1}쪽 글자 없이 떨어진 선(y {b:.0f} pt, 앞 선과 {b-a:.0f} pt 떨어짐)")
    notes.append(f"표 끝 선(PDF): 가로선 {nrules}개 확인")

    # 머리말·바닥글 로고 검사: 2쪽부터 모든 쪽에 오른쪽 위와 아래 가운데에 로고(벡터)가 한 번씩 있고, 같은 자리에 글자 「DHANDY MECHA」가 남지 않았는지
    import json as _json
    try:
        _hl = _json.loads((build / "doc_확정.json").read_text(encoding="utf-8")).get("header_logo", True)
    except Exception:
        _hl = True
    if _hl:
        _H = doc[0].rect.height
        def _logo_boxes(pg):
            rs = [d["rect"] for d in pg.get_drawings() if d.get("fill") and all(abs(a - b) < .02 for a, b in zip(d["fill"], (.0588, .0549, .0549)))]
            top = [r for r in rs if r.y1 < 48 and r.x0 > 400]
            bot = [r for r in rs if r.y0 > _H - 48 and 200 < r.x0 < 400]
            u = lambda L: fitz.Rect(min(r.x0 for r in L), min(r.y0 for r in L), max(r.x1 for r in L), max(r.y1 for r in L)) if L else None
            return u(top), u(bot)
        nlogo = 0
        for pno in range(1, len(doc)):
            pg = doc[pno]; t, b = _logo_boxes(pg)
            for name, r, want_cx in (("오른쪽 위", t, None), ("아래 가운데", b, pg.rect.width / 2)):
                if r is None or not (93 <= r.width <= 97) or not (5.5 <= r.height <= 8):
                    fails.append(f"[로고] {pno+1}쪽 {name} 로고가 없거나 크기가 다르다")
                    continue
                nlogo += 1
                if want_cx is None and abs(r.x1 - (pg.rect.width - 10 * MM)) > 0.6 * MM:
                    fails.append(f"[로고] {pno+1}쪽 오른쪽 위 로고의 오른쪽 끝이 본문 오른쪽 선에서 {abs(r.x1 - (pg.rect.width - 10 * MM)) / MM:.1f} mm 어긋났다")
                if want_cx is not None and abs((r.x0 + r.x1) / 2 - want_cx) > 0.6 * MM:
                    fails.append(f"[로고] {pno+1}쪽 아래 로고가 쪽 가운데에서 {abs((r.x0 + r.x1) / 2 - want_cx) / MM:.1f} mm 어긋났다")
            if any(w[4] in ("DHANDY", "MECHA") and (w[1] < 48 or w[1] > _H - 48) for w in pg.get_text("words")):
                fails.append(f"[로고] {pno+1}쪽 머리말·바닥글에 글자 「DHANDY MECHA」가 남아 있다")
        notes.append(f"머리말·바닥글 로고(PDF): {len(doc)-1}쪽 × 2곳 중 {nlogo}곳 확인")

# ---------- HTML: 화면 폭 ----------
if "--no-html" not in sys.argv and (build / "매뉴얼.html").exists():
    from playwright.sync_api import sync_playwright
    JS = """
() => {
  const out = [];
  const tol = 3.78;                       // 1 mm
  const ch = [...document.querySelectorAll('.chapter')];
  for (const c of ch) {
    const cs = getComputedStyle(c), cr = c.getBoundingClientRect();
    const L = cr.left + parseFloat(cs.paddingLeft), R = cr.right - parseFloat(cs.paddingRight);
    const sel = 'h2, h3, h4, .lv1 > p, .lv2 > p, .lv3 > p, .table-wrap, .cap-t, .note, figure, figure img, figure svg, .flow, .figure-pair';
    for (const e of c.querySelectorAll(sel)) {
      if (e.closest('.search-hidden')) continue;
      const r = e.getBoundingClientRect();
      if (r.width < 2) continue;
      const dl = r.left - L, dr = R - r.right;
      const tag = e.tagName.toLowerCase() + (e.className ? '.' + String(e.className).split(' ')[0] : '');
      const isImg = e.tagName === 'IMG' || e.tagName === 'svg';
      const full = Math.abs(dl) <= tol && Math.abs(dr) <= tol;
      const centered = Math.abs(dl - dr) <= tol && dl >= -tol;
      const leftOnly = !isImg && !e.matches('.table-wrap, .note, figure, .flow, .figure-pair') && Math.abs(dl) <= tol && dr >= -tol;   // 제목·본문은 왼쪽이 맞고 오른쪽은 짧아도 된다
      if (!(full || centered || leftOnly)) out.push([c.id, tag, Math.round(dl * 10) / 10, Math.round(dr * 10) / 10, (e.textContent || e.getAttribute('alt') || '').trim().slice(0, 24)]);
    }
  }
  return out;
}
"""
    with sync_playwright() as p:
        b = p.chromium.launch()
        for w in (1440, 900, 390):
            pg = b.new_page(viewport={"width": w, "height": 900})
            pg.goto("file:///" + str((build / "매뉴얼.html").resolve()).replace("\\", "/"))
            pg.wait_for_timeout(600)
            res = pg.evaluate(JS)
            for cid, tag, dl, dr, tx in res[:12]:
                fails.append(f"[좌우 기준선] 화면 {w}px {cid} {tag} 「{tx}」: 왼쪽 {dl:+.1f} px, 오른쪽 {dr:+.1f} px")
            if len(res) > 12:
                fails.append(f"[좌우 기준선] 화면 {w}px: 그 밖에 {len(res)-12}개 더 벗어남")
            notes.append(f"좌우 기준선(HTML {w}px): 벗어난 요소 {len(res)}개")
            if w == 1440:                                     # 안전 상자 위 간격: 바로 위 요소와 6 pt(8 px) 이상 떨어져야 한다
                gaps = pg.evaluate("""() => [...document.querySelectorAll('.chapter .note')].map(n => {
                    let p = n.previousElementSibling; while (p && p.getBoundingClientRect().height === 0) p = p.previousElementSibling; if (!p) return null;   // 높이 0인 들여쓰기 빈 상자는 건너뛴다
                    return [n.closest('.chapter').id, Math.round((n.getBoundingClientRect().top - p.getBoundingClientRect().bottom) * 10) / 10, (n.textContent || '').trim().slice(0, 18)];
                }).filter(x => x)""")
                bad = [g for g in gaps if g[1] < 8 - 0.05]
                for cid, gp, tx in bad[:12]:
                    fails.append(f"[안전 상자 간격] {cid} 「{tx}」: 위 간격 {gp*0.75:.1f} pt (6 pt 이상이어야 한다)")
                notes.append(f"안전 상자 위 간격: {len(gaps)}개 확인, 6 pt 미만 {len(bad)}개, 가장 작은 값 {min(g[1] for g in gaps)*0.75:.1f} pt")
            pg.close()
        b.close()

for n in notes:
    print("·", n)
if fails:
    print(f"\n실패 {len(fails)}건")
    for f in fails[:40]:
        print("  -", f)
    sys.exit(1)
print("\n좌우 기준선 검사 통과")
