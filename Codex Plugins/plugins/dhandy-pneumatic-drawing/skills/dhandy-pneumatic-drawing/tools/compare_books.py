r"""앞 판과 새 판 PDF를 쪽 번호로 짝지어 무엇이 바뀌었는지 적는다.   python compare_books.py <앞.pdf> <새.pdf> [out.json] [--dpi 60]

쪽마다: 사라진 글 · 새 글, 자리만 옮긴 글(두 줄의 값이 서로 바뀐 것도 여기에 나온다), 배관 번호 사선 수, 링크 수, 그림이 달라진 넓이(%). 표제란의 판 · 날짜 · 쪽 수는 뺀다.
바꾸려던 쪽만 바뀌었는지 본다. 사선 수가 줄어든 쪽은 배관 번호가 빠진 것이므로 까닭을 확인한다. 바뀐 것이 있으면 목록만 적고 종료 코드는 0이다.
"""
import collections, json, sys
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
sys.path[:0] = [str(Path(__file__).resolve().parents[1] / 'engine'), str(Path(__file__).resolve().parent)]
import pymupdf
import elec_refs as E


def load(pdf):
    d = pymupdf.open(pdf); return d, {(E.title_block(p) or (f'x{p.number + 1}',))[0]: p for p in d}


def words(p):
    s = p.rect.width / 1190.55; return collections.Counter(w[4] for w in p.get_text('words') if w[1] / s < E.L.TITLE_Y - 2)


def moved(p, q, d=3):
    """글은 그대로인데 3 pt 넘게 자리가 바뀐 낱말. 표에서 두 줄의 값이 서로 바뀌면 글 목록은 같아도 여기에 잡힌다."""
    def at(p):
        o = collections.defaultdict(list); s = p.rect.width / 1190.55
        for w in p.get_text('words'):
            if w[1] / s < E.L.TITLE_Y - 2: o[w[4]].append((w[0] / s, w[1] / s))
        return o
    a, b = at(p), at(q)
    return sorted(t for t in a if len(a[t]) == len(b.get(t, ())) and any(abs(x - u) > d or abs(y - v) > d for (x, y), (u, v) in zip(sorted(a[t]), sorted(b[t]))))


def slashes(p):
    n = 0
    for d in p.get_drawings():
        for it in d['items']:
            if it[0] == 'l' and 0.5 <= (d.get('width') or 0) <= 0.62:
                w, h = abs(it[1].x - it[2].x), abs(it[1].y - it[2].y); n += abs(w - h) < 0.2 and 5 < w < 6
    return n


def main(a, b, out=None, dpi=60):
    da, A = load(a); db, B = load(b); rep = {}
    for k in [k for k in B if k in A]:
        p, q = A[k], B[k]; wa, wb = words(p), words(q); x, y = (r.get_pixmap(dpi=dpi, colorspace=pymupdf.csGRAY) for r in (p, q))
        px = 100 * sum(abs(i - j) > 60 for i, j in zip(x.samples, y.samples)) / max(1, len(x.samples)) if len(x.samples) == len(y.samples) else 100
        r = dict(사라진글=sorted((wa - wb).elements()), 새글=sorted((wb - wa).elements()), 사선=[slashes(p), slashes(q)], 링크=[len(p.get_links()), len(q.get_links())], 그림=round(px, 3), 옮긴글=moved(p, q))
        if r['사라진글'] or r['새글'] or r['사선'][0] != r['사선'][1] or r['링크'][0] != r['링크'][1] or r['옮긴글'] or px > 0.02: rep[str(k)] = r
    gone, new = [k for k in A if k not in B], [k for k in B if k not in A]
    print(f'앞 {len(A)}쪽 · 새 {len(B)}쪽 · 없어진 쪽 {gone} · 새 쪽 {new} · 바뀐 쪽 {len(rep)}')
    for k, r in rep.items(): print(f"  {k}: 사라진 글 {r['사라진글'][:8]} · 새 글 {r['새글'][:8]} · 옮긴 글 {len(r['옮긴글'])} {r['옮긴글'][:6]} · 사선 {r['사선']} · 링크 {r['링크']} · 그림 {r['그림']} %" + (' ← 배관 번호가 줄었다' if r['사선'][1] < r['사선'][0] else '') + ('' if r['사라진글'] or r['새글'] or r['옮긴글'] else ' ← 그림만 다르다. 눈으로 본다'))
    if out: Path(out).write_text(json.dumps(dict(없어진쪽=gone, 새쪽=new, 바뀐쪽=rep), ensure_ascii=False, indent=1), encoding='utf-8')
    return 0


if __name__ == '__main__':
    v = sys.argv[1:]; dpi = 60
    if '--dpi' in v: i = v.index('--dpi'); dpi = int(v[i + 1]); del v[i:i + 2]
    if len(v) < 2: sys.exit(__doc__)
    sys.exit(main(v[0], v[1], v[2] if len(v) > 2 else None, dpi))
