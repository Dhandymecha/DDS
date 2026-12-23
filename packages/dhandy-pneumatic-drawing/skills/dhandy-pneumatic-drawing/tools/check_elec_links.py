r"""공압도면 PDF에서 다른 PDF(전장도면)로 가는 링크를 전부 따라가 본다. 하나라도 틀리면 종료 코드 1.

    python check_elec_links.py <공압도면.pdf> [출력.json]

채널 꼴은 elec_refs.json(tools/elec_refs.py 출력)에 적힌 것을 쓴다. 공압도면 PDF와 같은 폴더, 그 위 폴더 순으로 찾고 없으면 기본 꼴이다.

1. 링크가 가리키는 파일이 그 상대 경로에 있다.
2. 링크 글자 'E&PLC/330.1'의 쪽 번호가 대상 쪽 표제란 PAGE와 같다.
3. 같은 줄(왼쪽이나 바로 위)에 적힌 채널 · 장치명이 대상 쪽에 실제로 있다. 짝을 못 찾은 링크는 '짝 못 찾음'으로 센다(사람이 본다).
4. 주소처럼 생긴 글자에 링크가 빠진 곳이 없다.
"""
import json, re, sys, urllib.parse
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
sys.path[:0] = [str(Path(__file__).resolve().parents[1] / 'engine'), str(Path(__file__).resolve().parent)]
import elec_refs as E
ADDR = re.compile(r'^E&[A-Z]*/(\d+)\.(\d)$'); 


def main(pdf, out=None):
    import pymupdf
    pdf = Path(pdf).resolve(); d = pymupdf.open(pdf); rj = next((q for q in (pdf.with_name('elec_refs.json'), pdf.parent.parent / 'elec_refs.json') if q.is_file()), None); ch = json.loads(rj.read_text(encoding='utf-8')).get('pattern', E.CH) if rj else E.CH; KEY = re.compile(rf'^(?:{ch}|{E.TAG})$')
    tgt, bad, lost, n = {}, [], [], 0
    for p in d:
        tb = E.title_block(p); me = tb[0] if tb else p.number + 1
        ws = [(pymupdf.Rect(w[:4]), w[4]) for w in p.get_text('words')]; ext = [l for l in p.get_links() if l['kind'] == pymupdf.LINK_GOTOR]; used = set()
        for l in ext:
            n += 1; f = (pdf.parent / urllib.parse.unquote(l['file'])).resolve(); r = l['from']
            i = next((i for i, (b, t) in enumerate(ws) if ADDR.match(t) and r.contains(pymupdf.Point((b.x0 + b.x1) / 2, (b.y0 + b.y1) / 2))), None)
            if i is None: bad.append([me, '링크 자리에 주소 글자가 없다', str(r)]); continue
            used.add(i); b, t = ws[i]
            if not f.is_file(): bad.append([me, '없는 파일', l['file']]); continue
            if f not in tgt: q = pymupdf.open(f); tgt[f] = [(E.title_block(x), set(re.split(r'[\s(),]+', x.get_text()))) for x in q]
            if not 0 <= l['page'] < len(tgt[f]): bad.append([me, '대상 쪽이 없다', t]); continue
            tb2, words = tgt[f][l['page']]
            if not tb2 or tb2[0] != int(ADDR.match(t)[1]): bad.append([me, f'주소 {t}인데 대상 쪽은 {tb2 and tb2[0]}', t]); continue
            near = [(abs(b.y0 - q.y0) * 3 + max(0, b.x0 - q.x1, q.x0 - b.x1), k) for q, k in ws if KEY.match(k) and -26 < q.y0 - b.y0 < 4]
            near = sorted(x for x in near if x[0] < 90)
            if not near: lost.append([me, t]); continue
            if not any(k in words for _, k in near[:2]): bad.append([me, f'{t} 쪽에 {near[0][1]} 글자가 없다', near[0][1]])
        for i, (b, t) in enumerate(ws if not tb or tb[1] != 'SPEC' else []):      # 사양표의 주소 예시는 링크가 없다
            if ADDR.match(t) and i not in used: bad.append([me, '링크가 빠진 주소 글자', t])
    if out: Path(out).write_text(json.dumps(dict(틀림=bad, 짝못찾음=lost), ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'전장 링크 {n} · 틀림 {len(bad)} · 짝 못 찾음 {len(lost)} · 대상 PDF {len(tgt)}')
    for x in bad[:20] + lost[:10]: print('  ', x)
    if n and len(lost) > n / 2: print('짝을 못 찾은 링크가 절반을 넘는다. elec_refs.py --pattern의 채널 꼴이 도면과 맞는지 본다'); return 1
    return 1 if bad else 0


if __name__ == '__main__':
    if len(sys.argv) < 2: sys.exit(__doc__)
    sys.exit(main(*sys.argv[1:3]))
