r"""앞 정식 판 대비 퇴행 검사. python regress_check.py <앞 정식.pdf> <새.pdf> <out.json> [--expect 예상변경.json]
쪽을 제목으로 짝지어(같은 제목은 나온 순서대로) 쪽마다 두 가지를 센다.
  1. 선번 수: 선번 사선(검정 0.5~0.62 pt, 길이 7.2~8.6 pt 대각선) 가운데 케이블 줄(검정 0.5 pt 직선) 위에 있지 않은 것.
     케이블 심 교차 사선은 선번이 아니다. 모터선 선번 4개가 빠졌는데도 nolabel_geo가
     케이블 줄 교차 사선을 선번으로 보고 통과시켰다.
  2. 선 색: 선 굵기(0.69~0.73 pt) 획을 NET 색(L1 L2/L L3 N PE P M S)별로 센 수.
선번 수가 줄어든 쪽은 '선번 감소', 색별 수가 바뀐 쪽은 '선 색 변화'로 적는다.
--expect JSON {"쪽": ["541", ...], "제목": ["...", ...]} 에 든 쪽(새 판 쪽 번호 또는 제목)의 감소는 '예상'으로 돌린다.
예상 밖 선번 감소가 하나라도 있으면 종료 코드 1. 선 색 변화는 경고만 낸다(종료 코드에 넣지 않음)."""
import collections, json, math, re, sys
import pymupdf
sys.stdout.reconfigure(encoding='utf-8')
PAL = {'L1': (0.612, 0.290, 0), 'L': (0, 0, 0), 'L3': (0.420, 0.420, 0.420), 'N': (0, 0.502, 0.502), 'PE': (0, 0.690, 0),
       'P': (0.878, 0, 0), 'M': (0.039, 0.165, 0.612), 'S': (0.627, 0, 0.627)}
near = lambda a, b: all(abs(x - y) < 0.03 for x, y in zip(a, b))
kind_of = lambda c: next((k for k, v in PAL.items() if c and near(c, v)), None)


def page_no(p, ws):
    w = [x for x in ws if x[1] > 790 and x[0] > 1050 and x[4].isdigit()]
    return w[0][4] if w else f'x{p.number}'


def title_of(ws):
    return ' '.join(x[4] for x in sorted([x for x in ws if x[1] > 800 and 170 < x[0] < 520], key=lambda x: (round(x[1]), x[0])))


def measure(p):
    slashes, clines = [], []; col = collections.Counter()
    for d in p.get_drawings():
        c = d.get('color'); w = d.get('width') or 0; k = kind_of(c)
        if k and 0.69 <= w <= 0.73 and d['items'] and all(i[0] == 'l' for i in d['items']):
            col[k] += 1   # 선 하나(polyline) = 한 획
        for it in d['items']:
            if it[0] != 'l': continue
            a, b = it[1], it[2]; L = math.hypot(a.x - b.x, a.y - b.y)
            if c is None or sum(c) >= 0.15: continue
            if 0.5 <= w <= 0.62 and 7.2 < L < 8.6 and abs(abs(a.x - b.x) - abs(a.y - b.y)) < 0.6: slashes.append(((a.x + b.x) / 2, (a.y + b.y) / 2))
            elif 0.45 <= w <= 0.55 and L > 12 and (abs(a.y - b.y) < 0.05 or abs(a.x - b.x) < 0.05): clines.append((min(a.x, b.x), min(a.y, b.y), max(a.x, b.x), max(a.y, b.y)))
    on_c = lambda x, y: any(x0 - 0.8 <= x <= x1 + 0.8 and y0 - 0.8 <= y <= y1 + 0.8 for x0, y0, x1, y1 in clines)
    lab = [s for s in slashes if not on_c(*s)]
    return len(lab), len(slashes) - len(lab), dict(col)


def scan(pdf):
    out = []
    for p in pymupdf.open(pdf):
        ws = p.get_text('words'); n, cm, col = measure(p)
        out.append(dict(no=page_no(p, ws), title=title_of(ws), labels=n, cable_marks=cm, colors=col))
    return out


def pair(A, B):
    by = collections.defaultdict(list)
    for a in A: by[a['title']].append(a)
    used = collections.Counter(); res = []
    for b in B:
        k = used[b['title']]; used[b['title']] += 1
        res.append((by[b['title']][k] if k < len(by[b['title']]) else None, b))
    took = {id(a) for a, _ in res if a}; left = {a['no']: a for a in A if id(a) not in took}   # 제목만 바뀐 쪽(예: 카드 삭제로 제목 변경)은 같은 쪽 번호의 남은 옛 쪽과 짝
    return [(a or left.pop(b['no'], None), b) for a, b in res]


if __name__ == '__main__':
    args = sys.argv[1:]; exp = {}
    if '--expect' in args:
        i = args.index('--expect'); exp = json.load(open(args[i + 1], encoding='utf-8')); del args[i:i + 2]
    prev, new, outp = args[:3]
    ep, et = set(exp.get('쪽', [])), set(exp.get('제목', []))
    A, B = scan(prev), scan(new); dec, colc, unpaired, inc = [], [], [], []
    for a, b in pair(A, B):
        if a is None: unpaired.append({'쪽': b['no'], '제목': b['title']}); continue
        if b['labels'] > a['labels']: inc.append({'앞 쪽': a['no'], '쪽': b['no'], '제목': b['title'], '선번 전': a['labels'], '선번 후': b['labels']})
        if b['labels'] < a['labels']:
            dec.append({'앞 쪽': a['no'], '쪽': b['no'], '제목': b['title'], '선번 전': a['labels'], '선번 후': b['labels'],
                        '예상': b['no'] in ep or b['title'] in et})
        if a['colors'] != b['colors']:
            ch = {k: [a['colors'].get(k, 0), b['colors'].get(k, 0)] for k in sorted(set(a['colors']) | set(b['colors'])) if a['colors'].get(k, 0) != b['colors'].get(k, 0)}
            colc.append({'앞 쪽': a['no'], '쪽': b['no'], '제목': b['title'], '색별 획 수 전→후': ch, '색 종류 바뀜': set(a['colors']) != set(b['colors'])})
    paired = {id(a) for a, _ in pair(A, B) if a}; gone = [{'쪽': a['no'], '제목': a['title']} for a in A if id(a) not in paired]
    bad = [d for d in dec if not d['예상']]
    rep = {'선번 감소(예상 밖)': bad, '선번 감소(예상)': [d for d in dec if d['예상']], '선번 증가': inc, '선 색 변화': colc, '새 쪽(짝 없음)': unpaired, '빠진 쪽': gone,
           '쪽별': {b['no']: {'제목': b['title'], '선번': b['labels'], '케이블 교차': b['cable_marks'], '색': b['colors']} for b in B}}
    json.dump(rep, open(outp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=list)
    print(f"선번 감소 예상 밖 {len(bad)} · 예상 {len(dec) - len(bad)} · 증가 {len(inc)} · 선 색 변화 {len(colc)}쪽 · 새 쪽 {len(unpaired)} · 빠진 쪽 {len(gone)}")
    for d in bad: print('  감소', d['쪽'], d['제목'][:50], d['선번 전'], '→', d['선번 후'])
    sys.exit(1 if bad else 0)
