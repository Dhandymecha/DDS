r"""번호 없는 단선 검사 (PDF 기하). python nolabel_geo.py <pdf> <out.json> [--strict]
선(폭 0.708 · 색 P M S PE N) 조각을 끝점으로 이어 한 선으로 보고, 선번 사선(검정 7.9 pt 대각선) 또는 쪽 연결 화살표(채운 삼각형)가
선 몸체 2.5 pt 안에 없으면 '번호 없음'. 기존 검사(unlabeled_wires)는 mark()가 가짜 표식을 넣어 통과시킨다."""
import json, sys, collections, math, re
import pymupdf
sys.stdout.reconfigure(encoding='utf-8')
PAL = {'P': (0.878, 0, 0), 'M': (0.039, 0.165, 0.612), 'S': (0.627, 0, 0.627), 'PE': (0, 0.69, 0), 'N': (0, 0.502, 0.502)}
near = lambda a, b: all(abs(x - y) < 0.03 for x, y in zip(a, b))
kind_of = lambda c: next((k for k, v in PAL.items() if c and near(c, v)), None)


NOT_LABEL = re.compile(r'^(?:DBU|BK|BN|BU|RD|WH|GN|GNYE|YE|OG|VT|GY|PK|GNWH|BUWH|RDBU|mm²|m|[\d.]+)$')


def page_no(p):
    w = [x for x in p.get_text('words') if x[1] > 790 and x[0] > 1050 and x[4].isdigit()]
    return w[0][4] if w else f'x{p.number}'


def seg_dist(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1; L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / L))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


STAT = {'쪽': 0, '선 조각': 0}
STRICT = '--strict' in sys.argv   # 케이블 줄(검정 0.5 pt 직선) 위 심 교차 사선은 선번으로 치지 않는다


def run(pdf):
    out = {}; doc = pymupdf.open(pdf); STAT['쪽'] = len(doc)
    for p in doc:
        segs = []; slashes = []; arrows = []; clines = []
        for d in p.get_drawings():
            c = d.get('color'); f = d.get('fill'); w = d.get('width') or 0
            k = kind_of(c)
            for it in d['items']:
                if it[0] == 'l':
                    a, b = it[1], it[2]
                    if k and 0.69 <= w <= 0.73 and (abs(a.x - b.x) < 0.05 or abs(a.y - b.y) < 0.05): segs.append((k, a.x, a.y, b.x, b.y))
                    elif c is not None and sum(c) < 0.15 and 0.5 <= w <= 0.62 and 7.2 < math.hypot(a.x - b.x, a.y - b.y) < 8.6 and abs(abs(a.x - b.x) - abs(a.y - b.y)) < 0.6:
                        slashes.append(((a.x + b.x) / 2, (a.y + b.y) / 2))
                    elif c is not None and sum(c) < 0.15 and 0.45 <= w <= 0.55 and math.hypot(a.x - b.x, a.y - b.y) > 12 and (abs(a.y - b.y) < 0.05 or abs(a.x - b.x) < 0.05):
                        clines.append((min(a.x, b.x), min(a.y, b.y), max(a.x, b.x), max(a.y, b.y)))
            if f is not None and d['items'] and all(i[0] == 'l' for i in d['items']) and 2 <= len(d['items']) <= 4:   # 채운 삼각형 = 화살표 (선 색은 상관없음)
                r = d['rect']
                if 3 < r.width < 9 and 3 < r.height < 10: arrows.append(((r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2))
        STAT['선 조각'] += len(segs)
        if STRICT: slashes = [(x, y) for x, y in slashes if not any(x0 - 0.8 <= x <= x1 + 0.8 and y0 - 0.8 <= y <= y1 + 0.8 for x0, y0, x1, y1 in clines)]
        # 끝점 합치기
        par = list(range(len(segs)))
        def fd(i):
            while par[i] != i: par[i] = par[par[i]]; i = par[i]
            return i
        words = [(w[0], w[1], w[2], w[3], w[4]) for w in p.get_text('words') if any(ch.isalpha() or ch.isdigit() for ch in w[4]) and len(w[4]) >= 2 and not (w[1] > 790) and not NOT_LABEL.match(w[4])]   # 색 · 굵기 글자는 선번이 아니다 (E-06: 'DBU 0.75 mm²'만 옆에 있는 선을 통과시키던 구멍)
        by = collections.defaultdict(list)
        for i, s in enumerate(segs):
            for x, y in ((s[1], s[2]), (s[3], s[4])): by[(round(x * 2), round(y * 2), s[0])].append(i)
        for v in by.values():
            for j in v[1:]: par[fd(j)] = fd(v[0])
        comp = collections.defaultdict(list)
        for i in range(len(segs)): comp[fd(i)].append(segs[i])
        bad = []
        for cs in comp.values():
            ln = sum(abs(s[3] - s[1]) + abs(s[4] - s[2]) for s in cs)
            if ln < 20: continue
            ok = any(seg_dist(sx, sy, s[1], s[2], s[3], s[4]) < 2.5 for s in cs for sx, sy in slashes) or any(seg_dist(ax, ay, s[1], s[2], s[3], s[4]) < 6 for s in cs for ax, ay in arrows)
            if not ok:   # 선 가운데 부분(끝 8 pt 뺌) 옆 5 pt 안의 글 = 선 위 글 선번 (hlabel · 쪽 연결 글)
                for sg in cs:
                    x1, y1, x2, y2 = sg[1:]; L = math.hypot(x2 - x1, y2 - y1)
                    if L < 14: continue
                    for wx0, wy0, wx1, wy1, wt in words:
                        cx, cy = (wx0 + wx1) / 2, (wy0 + wy1) / 2
                        if min(math.hypot(cx - x1, cy - y1), math.hypot(cx - x2, cy - y2)) < 8: continue
                        if seg_dist(cx, cy, x1, y1, x2, y2) < 5.5 or (abs(x1 - x2) < 0.05 and abs(cx - x1) < 7 and min(y1, y2) < cy < max(y1, y2)) or (abs(y1 - y2) < 0.05 and abs(cy - y1) < 7 and min(x1, x2) < cx < max(x1, x2)): ok = True; break
                    if ok: break
            if not ok:
                xs = [v for s in cs for v in (s[1], s[3])]; ys = [v for s in cs for v in (s[2], s[4])]
                bad.append([cs[0][0], round(min(xs)), round(min(ys)), round(max(xs)), round(max(ys)), round(ln)])
        if bad: out[page_no(p)] = bad
    return out


if __name__ == '__main__':
    sys.argv = [a for a in sys.argv if a != '--strict']
    r = run(sys.argv[1]); json.dump(r, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    n = sum(len(v) for v in r.values()); print('번호 없는 선', n, '/', len(r), '쪽 · 검사한 쪽', STAT['쪽'], '· 선 조각', STAT['선 조각'])   # 검사한 쪽 · 선 조각이 0이면 거짓 0이다
    kc = collections.Counter(b[0] for v in r.values() for b in v); print(dict(kc))
    for k in sorted(r, key=lambda s: int(s) if s.isdigit() else 0): print(k, len(r[k]), r[k][:2])
