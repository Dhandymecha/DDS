r"""글자 단위 겹침 검사 (make_pdf 글자겹침 보완). 세로 글과 가로 글은 상자 교차 면적이 작아 25 % 기준에 안 걸린다.
글자마다 줄 높이의 위아래 여백을 뺀 상자로 다른 글 묶음과 겹치는지, 가로 · 세로 선(점선 포함)이 글자를 지나는지 본다. 겹침 = 두 글자 상자가 양방향 MIN 이상 파고듦, 맞닿음 = 두 상자 틈 TOUCH 미만.
세로 글끼리는 글자 상자로는 안 잡혀 기준선 간격이 글자 크기의 PITCH배 미만이고 길이 방향으로 나란하면 세로줄로 잡는다.
실행: python qa_cross.py <pdf> [출력.json]"""
import json, sys
from collections import defaultdict
from pathlib import Path
import pymupdf
MIN, TOUCH, CELL = 0.25, 0.5, 24
PAD = 0.2   # 글자 상자에서 줄 방향 수직으로 뺄 비율 (ascender · descender 여백)
PITCH = 1.15   # 세로 글 두 줄 기준선 간격 하한 (글자 크기 배수)


def chars(page):
    out = []; sid = 0
    for b in page.get_text('rawdict')['blocks']:
        for ln in b.get('lines', []):
            vert = abs(ln['dir'][0]) < 0.5
            for s in ln['spans']:
                sid += 1
                txt = ''.join(c['c'] for c in s['chars']).strip()
                if not txt: continue
                for c in s['chars']:
                    if not c['c'].strip(): continue
                    x0, y0, x1, y1 = c['bbox']
                    if vert: d = (x1 - x0) * PAD; x0 += d; x1 -= d
                    else: d = (y1 - y0) * PAD; y0 += d; y1 -= d
                    out.append((x0, y0, x1, y1, sid, vert, txt, c['c'], s['color']))
    return out


def check_page(page):
    cs = chars(page); grid = defaultdict(list)
    for i, c in enumerate(cs):
        for gx in range(int(c[0] // CELL), int(c[2] // CELL) + 1):
            for gy in range(int(c[1] // CELL), int(c[3] // CELL) + 1): grid[gx, gy].append(i)
    hit, touch, seen = {}, {}, set()
    for lst in grid.values():
        for a in range(len(lst)):
            for b in range(a + 1, len(lst)):
                i, j = lst[a], lst[b]
                if (i, j) in seen: continue
                seen.add((i, j)); p, q = cs[i], cs[j]
                if p[4] == q[4]: continue
                if p[6] == q[6] and abs(p[0] - q[0]) < 0.3 and abs(p[1] - q[1]) < 0.3: continue   # 같은 글 두 번 그림
                w = min(p[2], q[2]) - max(p[0], q[0]); h = min(p[3], q[3]) - max(p[1], q[1])
                key = tuple(sorted((p[6][:32], q[6][:32]))); cross = p[5] != q[5]
                pos = (round(max(p[0], q[0])), round(max(p[1], q[1])))
                if w > MIN and h > MIN: hit.setdefault(key, (cross, pos))
                elif cross and w > -TOUCH and h > -TOUCH: touch.setdefault(key, (cross, pos))
    touch = {k: v for k, v in touch.items() if k not in hit}
    return hit, touch


def vert_close(page):
    """나란한 세로 글 두 줄의 기준선 간격이 PITCH배 미만인 곳."""
    ls = []
    for b in page.get_text('dict')['blocks']:
        for ln in b.get('lines', []):
            t = ''.join(s['text'] for s in ln['spans']).strip()
            if t and abs(ln['dir'][0]) < 0.5: ls.append((ln['spans'][0]['origin'][0], ln['bbox'][1], ln['bbox'][3], max(s['size'] for s in ln['spans']), t))
    ls.sort(); hit = {}
    for i, a in enumerate(ls):
        for c in ls[i + 1:]:
            dx = c[0] - a[0]
            if dx >= PITCH * max(a[3], c[3]): break
            if dx > 0.2 and min(a[2], c[2]) - max(a[1], c[1]) > 2: hit.setdefault((a[4][:32], c[4][:32]), [round(dx, 1), round(a[0]), round(max(a[1], c[1]))])
    return hit


def segs(page):
    """가로 · 세로 선 (점선 포함). 네모는 네 변으로."""
    out = []
    for d in page.get_drawings():
        if (d.get('width') or 1) < 0.35: continue   # 흰 상자에 가려지는 레일 같은 가는 선
        for it in d['items']:
            if it[0] == 'l': out.append((it[1].x, it[1].y, it[2].x, it[2].y))
            elif it[0] == 're':
                R = it[1]
                if R.width < 1 or R.height < 1: out.append((R.x0, R.y0, R.x1, R.y1)); continue
                if d.get('fill') is not None and d.get('color') is None: continue
                out += [(R.x0, R.y0, R.x1, R.y0), (R.x0, R.y1, R.x1, R.y1), (R.x0, R.y0, R.x0, R.y1), (R.x1, R.y0, R.x1, R.y1)]
    return [s_ for s_ in out if abs(s_[0] - s_[2]) < 0.05 or abs(s_[1] - s_[3]) < 0.05]


def line_hits(page):
    """선이 글자 상자 안쪽(가장자리 15 % 뺀)을 지나는 곳. 줄표 · 점 같은 가는 글자는 뺀다."""
    ss = segs(page); hit = {}
    hs = [s_ for s_ in ss if abs(s_[1] - s_[3]) < 0.05 and abs(s_[0] - s_[2]) > 0.5]
    vs = [s_ for s_ in ss if abs(s_[0] - s_[2]) < 0.05 and abs(s_[1] - s_[3]) > 0.5]
    for x0, y0, x1, y1, sid, vert, txt, ch, col in chars(page):
        if col == 0xE30613 and txt.isdigit(): continue   # 배치도 번호: 흰 상자 아래로 가려진 선은 안 보임
        if ch in '·-−–—_=~|/\\:.,>': continue
        dx, dy = (x1 - x0) * 0.15, (y1 - y0) * 0.15
        a0, b0, a1, b1 = x0 + dx, y0 + dy, x1 - dx, y1 - dy
        if any(b0 < s_[1] < b1 and min(s_[0], s_[2]) < a1 and max(s_[0], s_[2]) > a0 for s_ in hs): hit.setdefault(txt[:40], ['가로선', round(x0), round(y0)])
        elif any(a0 < s_[0] < a1 and min(s_[1], s_[3]) < b1 and max(s_[1], s_[3]) > b0 for s_ in vs): hit.setdefault(txt[:40], ['세로선', round(x0), round(y0)])
    for (x0, y0, x1, y1), vert, txt in runs(page):      # 글자와 글자 사이(빈칸 포함)로 가로질러 가는 선
        if vert and any(y0 < s_[1] < y1 and min(s_[0], s_[2]) < x1 and max(s_[0], s_[2]) > x0 for s_ in hs): hit.setdefault(txt[:40], ['가로선', round(x0), round(y0)])
        elif not vert and any(x0 < s_[0] < x1 and min(s_[1], s_[3]) < y1 and max(s_[1], s_[3]) > y0 for s_ in vs): hit.setdefault(txt[:40], ['세로선', round(x0), round(y0)])
    return hit


def runs(page):
    """글 묶음의 안쪽 상자: 양 끝 글자는 0.4 크기만큼, 줄 두께는 30 %씩 뺀다. 글자 크기의 0.6배 넘게 벌어진 곳은 다른 칸의 글로 보고 나눈다. 두 글자 이하는 기호 속 글자('I>')라 뺀다."""
    out = []
    for b in page.get_text('rawdict')['blocks']:
        for ln in b.get('lines', []):
            vert = abs(ln['dir'][0]) < 0.5; k = 1 if vert else 0
            for s in ln['spans']:
                cs = [c for c in s['chars'] if c['c'].strip()]; cs.sort(key=lambda c: c['bbox'][k]); g = []
                for c in cs + [None]:
                    if g and (c is None or c['bbox'][k] - g[-1]['bbox'][k + 2] > 0.6 * s['size']):
                        x0, y0 = (min(q['bbox'][i] for q in g) for i in (0, 1)); x1, y1 = (max(q['bbox'][i] for q in g) for i in (2, 3)); e = 0.4 * s['size']; w = 0.3 * ((x1 - x0) if vert else (y1 - y0))
                        r = (x0 + w, y0 + e, x1 - w, y1 - e) if vert else (x0 + e, y0 + w, x1 - e, y1 - w)
                        if len(g) > 2 and r[2] > r[0] and r[3] > r[1]: out.append((r, vert, ''.join(q['c'] for q in g)))
                        g = []
                    if c: g.append(c)
    return out


def main(pdf, out=None):
    doc = pymupdf.open(pdf); rep = {}; nh = nc = nt = nl = nv = 0
    for page in doc:
        w = [x for x in page.get_text('words') if x[1] > 790 and x[0] > 1050 and x[4].isdigit()]
        no = w[0][4] if w else f'#{page.number + 1}'
        hit, touch = check_page(page); ln = line_hits(page); vc = vert_close(page)
        if hit or touch or ln or vc:
            rep[no] = {'겹침': [[*k, '세로↔가로' if v[0] else '같은 방향', v[1]] for k, v in hit.items()], '맞닿음': [[*k, v[1]] for k, v in touch.items()], '선교차': [[k, *v] for k, v in ln.items()], '세로줄': [[*k, *v] for k, v in vc.items()]}
            nh += len(hit); nc += sum(v[0] for v in hit.values()); nt += len(touch); nl += len(ln); nv += len(vc)
    if out: Path(out).write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'글자 단위 겹침 {nh} (세로↔가로 {nc}) · 맞닿음 {nt} · 글자 지나는 선 {nl} · 세로 줄 붙음 {nv} · 쪽 {len(rep)}')
    return rep


if __name__ == '__main__': main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
