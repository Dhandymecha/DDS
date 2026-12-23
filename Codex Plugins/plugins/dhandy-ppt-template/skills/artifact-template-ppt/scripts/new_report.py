# -*- coding: utf-8 -*-
"""보고용(업체 주간보고·정기 보고) PPTX 생성기.

  python new_report.py --data report.json --out 결과.pptx            실제 보고. 검사에 걸리면 만들지 않는다
  python new_report.py --data report.json --check                    검사만
  python new_report.py --data references/report.example.json --out 예시.pptx --sample   예시(검사 생략)

검사: 제목 길이와 서술형, 이유·근거·영향의 빈칸, 증빙 번호 연결, 공정률 수치 일치, 예시 값·안내 문구가 남았는지, 한 쪽 행 한도.
"""
import argparse
import json
import re
import shutil
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from report_guide import guide  # noqa: E402
from report_lib import Deck, diff_text, progress  # noqa: E402
from report_pages import PAGES, cover  # noqa: E402

HERE = Path(__file__).resolve().parent.parent
TITLE_MAX, SUB_MAX = 20, 75
LIMIT = '한 쪽 한도: 간트 16행(시작한 작업은 2행), 이슈와 할 일을 합쳐 17행, 금주 작업과 남은 작업을 합쳐 19행. 글이 두 줄인 행은 2행으로 센다. 넘으면 쪽을 나눈다.'
# 판단이 들어가는 표: (쪽 종류, 필드, 이유·근거·영향 열, 상태 열)
JUDGE = [('summary', 'decisions', (1, 2, 3), None), ('work', 'carry', (3, 4, 5), None), ('gantt', 'reasons', (1, 2, 3), None), ('issues', 'issues', (2, 3, 4), None),
         ('material', 'requests', (2, 3, 4), None), ('risk', 'rows', (2, 3, 4), None), ('changes', 'rows', (3, 4, 5), None), ('scurve', 'reasons', (1, 2, 3), None),
         ('inspection', 'fixes', (1, 2, 3), None), ('before_after', 'rows', (1, 3, 4), None)]
NAMES = ('이유', '근거', '영향')


def strings(x):
    if isinstance(x, dict):
        for k, v in x.items():
            if k not in ('type', 'file', 'sample'):
                yield from strings(v)
    elif isinstance(x, list):
        for v in x:
            yield from strings(v)
    elif isinstance(x, str):
        yield x


def check(data):
    bad = []
    for i, p in enumerate(data['pages'], 2):
        t = p['title']
        w = f'{i}쪽 "{t}"'
        if len(t) > TITLE_MAX and p['type'] != 'divider':
            bad.append(f'{w}: 제목이 {len(t)}자다. {TITLE_MAX}자 안으로 줄이고 자세한 내용은 핵심 한 줄로 내린다.')
        if re.search(r'(니다|이다|한다|했다|했음|하였음|[어아에세해]요|[.])$', t):
            bad.append(f'{w}: 제목이 서술형이다. 짧은 명사형으로 고친다.')
        if len(p.get('sub', '')) > SUB_MAX:
            bad.append(f'{w}: 핵심 한 줄이 {len(p["sub"])}자다. {SUB_MAX}자 안으로 줄인다.')
        for ty, f, cols, _ in JUDGE:
            if p['type'] == ty:
                for r, row in enumerate(p.get(f, []), 1):
                    for c, nm in zip(cols, NAMES):
                        v = row[c].strip() if c < len(row) else ''
                        if v in ('', '-'):
                            bad.append(f'{w}: {f} {r}행의 {nm} 칸이 비었다. 사용자에게 묻거나 "확인 중(날짜)"으로 적는다. 영향이 없으면 "없음".')
                        elif '확인 중' in v and not re.search(r'\d+\. ?\d+\.', v):
                            bad.append(f'{w}: {f} {r}행의 {nm} 칸 "{v}"에 확인할 날짜가 없다.')
        if p['type'] == 'gantt':
            nos = {t2['no'] for t2 in p['tasks'] if t2.get('no')}
            low = {r[0] for r in p.get('reasons', [])}
            if nos != low:
                bad.append(f'{w}: 간트 번호 {sorted(nos)}와 아래 이유 표 번호 {sorted(low)}가 다르다.')
            for t2 in p['tasks']:
                g = progress(t2, p['report_week'])
                if t2['status'] == '정상' and (g['plan'] - g['actual']) / 100 * g['n'] * 5 >= 3:
                    bad.append(f'{w}: {t2["name"]}은 계획 {g["plan"]}% / 실제 {g["actual"]}%로 3일 넘게 늦었는데 상태가 정상이다.')
    shown = {str(e['no']): e for p in data['pages'] for e in p.get('evidence', [])}
    text = ' '.join(strings([{k: v for k, v in p.items() if k != 'evidence'} for p in data['pages']]))
    used = set()
    for m in re.finditer(r'증빙 (\d+(?:[·,~]\s?\d+)*)', text):
        used |= set(re.findall(r'\d+', m.group(1)))
    for n in sorted(used - set(shown), key=int):
        bad.append(f'근거에 "증빙 {n}"이 있는데 그 번호의 증빙 자리가 없다.')
    n_ev = sum(len(p.get('evidence', [])) for p in data['pages'])
    if n_ev != len(shown):
        bad.append('증빙 번호가 겹친다.')
    pair = {}
    for p in data['pages']:
        if p['type'] == 'gantt' and p.get('total') and not p.get('detail'):
            pair['간트'] = (p['total']['plan'], p['total']['actual'])
        if p['type'] == 'scurve':
            pair['공정률 곡선'] = (p['plan'][len(p['actual']) - 1], p['actual'][-1])
        for k, v in p.get('kpi', []):
            m = re.fullmatch(r'(\d+)% / (\d+)%', v)
            if '공정률' in k and m:
                pair['요약'] = tuple(map(int, m.groups()))
    if len(set(pair.values())) > 1:
        bad.append(f'전체 공정률이 쪽마다 다르다: {pair}')
    tk = {}
    for p in data['pages']:
        if p['type'] in ('gantt', 'gantt_chart') and not p.get('detail'):
            for t2 in p['tasks']:
                v = (t2['start'], t2['end'], t2.get('actual') or 0, t2['status'])
                if tk.setdefault(t2['name'], v) != v:
                    bad.append(f'"{t2["name"]}"의 기간·실제 %·상태가 간트마다 다르다(같은 이름의 작업은 값이 같아야 한다).')
    return list(dict.fromkeys(bad))


def leftovers(data):
    """예시 값과 안내 문구가 실제 보고에 남았는지 본다."""
    bad = []
    ex = {s.strip() for s in strings(json.loads((HERE / 'references' / 'report.example.json').read_text(encoding='utf-8'))) if len(s) >= 14}
    for s in strings(data):
        if re.search(r'OO|○○|\(예시\)|00주차|0\. 0\.|프로젝트명', s):
            bad.append(f'안내 문구나 예시 표시가 남았다: "{s}"')
        elif s.strip() in ex and not s.startswith('필요한 장만'):
            bad.append(f'예시 파일의 글이 그대로 있다: "{s}"')
    for p in data['pages']:
        for e in p.get('evidence', []):
            if e.get('sample'):
                bad.append(f'증빙 {e["no"]}: 가상 그림(sample)은 실제 보고에 쓰지 않는다. file을 적거나 비워 둔다.')
    if data.get('guide'):
        bad.append('작성 안내 장(guide)은 보고 파일에 넣지 않는다.')
    return bad


def missing(data, base):
    out = []
    for p in data['pages']:
        for e in p.get('evidence', []):
            if e.get('file') and not (Path(base) / e['file']).exists():
                out.append(f'증빙 {e["no"]}: 파일을 찾지 못했다({e["file"]})')
            elif not any(e.get(k) for k in ('file', 'sample', 'chart')):
                out.append(f'증빙 {e["no"]} 자리를 비워 두었다. 필요한 자료: {e.get("what", "")}')
    return out


def to_template(path):
    """.pptx를 .potx(새 프레젠테이션으로 열리는 서식 파일)로 바꾼다."""
    path = Path(path)
    tmp = path.with_suffix('.tmp')
    with zipfile.ZipFile(path) as a, zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as b:
        for it in a.infolist():
            v = a.read(it.filename)
            if it.filename == '[Content_Types].xml':
                v = v.replace(b'presentationml.presentation.main+xml', b'presentationml.template.main+xml')
            b.writestr(it, v)
    shutil.move(tmp, path)


def build(data, base='.'):
    d = Deck(data['footer'])
    d.base, d.limit_text = base, LIMIT
    cover(d, data['cover'])
    for p in data['pages']:
        PAGES[p['type']](d, p)
    if data.get('guide'):
        guide(d)
    c = d.prs.core_properties
    c.author = c.last_modified_by = '단디메카'
    c.title = f"{data['project']} {data['cover'].get('kind', '주간보고')}"
    return d


def main():
    for f in (sys.stdout, sys.stderr):
        f.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', required=True)
    ap.add_argument('--out')
    ap.add_argument('--check', action='store_true', help='만들지 않고 검사만 한다')
    ap.add_argument('--sample', action='store_true', help='예시·작성용 틀을 만들 때만. 예시 값 검사를 건너뛴다')
    ap.add_argument('--blank', action='store_true', help='작성용 빈 틀을 만들 때만. 모든 내용 검사를 건너뛴다')
    a = ap.parse_args()
    data = json.loads(Path(a.data).read_text(encoding='utf-8'))
    base = Path(a.data).resolve().parent
    bad = [] if a.blank else check(data) + ([] if a.sample else leftovers(data))
    for m in missing(data, base) if not a.blank else []:
        print('알림:', m)
    if bad:
        print('\n'.join('고칠 것: ' + b for b in bad))
        sys.exit(1)
    d = build(data, base)
    for w in d.warn:
        print('고칠 것:', w)
    if d.warn:
        sys.exit(1)
    if a.check or not a.out:
        print('검사 통과')
        return
    d.prs.save(a.out)
    if a.out.lower().endswith('.potx'):
        to_template(a.out)
    print('저장', a.out, len(d.prs.slides), '쪽')


if __name__ == '__main__':
    main()
