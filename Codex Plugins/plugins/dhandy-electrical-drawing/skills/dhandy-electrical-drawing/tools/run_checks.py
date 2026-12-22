r"""도면 HTML을 PDF로 뽑고 검사를 한 번에 돌린다. 하나라도 걸리면 종료 코드 1.

    python run_checks.py <book.html> [--dpi 110] [--no-png] [--groups 묶음 수]

- <book.html>은 tools/book_finish.finish()가 쓴 것. 같은 폴더의 미연결_참조.json · 글_점검.json을 함께 본다.
- 산출: <book>.pdf(GoTo 링크), 검사/(json · 로그), png/p_{쪽}.png
- Edge 인쇄가 들어 있어 Windows PowerShell에서 돌린다. 임시 폴더는 HTML 옆 검사/tmp로 돌린다.
- 하지 않는 것: 도면 값과 원본 자료의 대조, 회로가 맞는지의 판단. 사람이 한다(chapters/14).
"""
import collections, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
T = Path(__file__).resolve().parent; ES = T.parent / 'engine'


def main(html, dpi='110', png=True, groups=None):
    import pymupdf
    html = Path(html).resolve(); D = html.parent; pdf = html.with_suffix('.pdf'); Q = D / '검사'; tmp = Q / 'tmp'
    tmp.mkdir(parents=True, exist_ok=True); bad = []
    env = dict(os.environ, TEMP=str(tmp), TMP=str(tmp), PYTHONIOENCODING='utf-8', PYTHONUTF8='1')

    def run(name, *a):
        r = subprocess.run([sys.executable, str(T / name), *map(str, a)], cwd=ES, env=env, capture_output=True, text=True, encoding='utf-8', errors='replace')
        (Q / f'{Path(name).stem}.log').write_text(r.stdout + r.stderr, encoding='utf-8'); return r

    def judge(name, ok, msg):
        print(('PASS ' if ok else 'FAIL ') + f'{name}: {msg}')
        if not ok: bad.append(name)

    if pdf.exists():   # 앞 결과를 이번 결과로 읽지 않게
        try: pdf.unlink()
        except OSError: sys.exit(f'{pdf.name}가 열려 있어 새로 쓸 수 없다. 닫고 다시 돌린다.')
    want = html.read_text(encoding='utf-8').count('<section class="pg">')
    r = run('fast_pdf.py', html, pdf, groups or (6 if want > 60 else 1))
    if r.returncode or not pdf.is_file(): print(r.stdout[-600:], r.stderr[-1200:]); sys.exit('PDF를 만들지 못했다')
    doc = pymupdf.open(pdf); n = len(doc)
    judge('쪽 수', n == want and n > 0, f'PDF {n} · HTML {want}')
    c = collections.Counter(l['kind'] for p in doc for l in p.get_links())
    judge('링크', c[pymupdf.LINK_GOTO] > 0 and not c[pymupdf.LINK_NAMED] and not c[pymupdf.LINK_URI], f'GoTo {c[pymupdf.LINK_GOTO]} · named {c[pymupdf.LINK_NAMED]} · URI {c[pymupdf.LINK_URI]}')
    fonts = {f[3] for p in doc for f in p.get_fonts()}; judge('글꼴 Pretendard', any('Pretendard' in f for f in fonts), ', '.join(sorted(fonts))[:90]); doc.close()
    jobs = {'page': ('qa_page.py', pdf, Q / '품질검사.json'), 'cross': ('qa_cross.py', pdf, Q / 'qa_cross.json'),
            'nolabel': ('nolabel_geo.py', pdf, Q / 'nolabel.json', '--strict'), 'gfx': ('qa_gfx.py', pdf)}
    if png:
        for f in (D / 'png').glob('p_*.png'): f.unlink()
        jobs['png'] = ('pagecrop.py', pdf, D / 'png', dpi)
    with ThreadPoolExecutor(5) as ex: R = dict(zip(jobs, ex.map(lambda a: run(*a), jobs.values())))
    last = lambda k, pat: next((s.strip() for s in reversed(R[k].stdout.splitlines()) if re.search(pat, s)), '출력 없음: ' + R[k].stderr.strip()[-200:])
    num = lambda s, w: int((re.search(w + r'\s*(\d+)', s) or [0, -1])[1])
    s = last('page', '도곽 밖'); judge('품질 네 가지', R['page'].returncode == 0 and num(s, '검사한 쪽') == n, s)
    s = last('cross', '글자 단위 겹침'); judge('글자 겹침 · 글자 지나는 선', R['cross'].returncode == 0 and all(num(s, w) == 0 for w in ('글자 단위 겹침', '맞닿음', '글자 지나는 선', '세로 줄 붙음')), s)
    s = last('nolabel', '번호 없는 선'); judge('번호 없는 단선', R['nolabel'].returncode == 0 and num(s, '번호 없는 선') == 0 and num(s, '검사한 쪽') == n and num(s, '선 조각') > 0, s + ' (AC 선은 안 봄)')
    s = last('gfx', '문제 쪽'); judge('그래픽', R['gfx'].returncode == 0 and num(s, '문제 쪽') == 0, s)
    f = D / '미연결_참조.json'
    judge('짝 없는 행선', f.is_file() and not json.loads(f.read_text(encoding='utf-8')), str(len(json.loads(f.read_text(encoding='utf-8')))) if f.is_file() else '파일 없음(book_finish.finish로 마무리했는지 확인)')
    f = D / '글_점검.json'
    if f.is_file():
        g = json.loads(f.read_text(encoding='utf-8')); print(f'확인 도면에 쓰지 않을 글 후보 {len(g)}건' + (' (엔진은 지우지 않는다. 원본의 결정 경위 · 날짜 · 설명 문장이면 도면 코드에서 뺀다)' if g else ''))
        for x in g[:15]: print('   ', x['쪽'], x['까닭'], '|', x['글'][:80])
    if png: judge('PNG', len(list((D / 'png').glob('p_*.png'))) == n, f"{len(list((D / 'png').glob('p_*.png')))}장 → {D / 'png'} (전부 눈으로 본다)")
    print('결과', '통과' if not bad else '실패: ' + ' · '.join(bad)); return 1 if bad else 0


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a or a[0].startswith('-'): sys.exit(__doc__)
    sys.exit(main(a[0], a[a.index('--dpi') + 1] if '--dpi' in a else '110', '--no-png' not in a, a[a.index('--groups') + 1] if '--groups' in a else None))
