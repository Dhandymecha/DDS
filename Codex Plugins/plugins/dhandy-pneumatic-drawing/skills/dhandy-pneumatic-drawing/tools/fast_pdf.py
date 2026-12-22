r"""make_pdf.py의 빠른 판. 책을 묶음으로 나눠 Edge 여러 개로 인쇄하고 합친 뒤 쪽 링크를 다시 건다. 품질 검사는 make_pdf.check 그대로.
Edge는 126 MB 한 파일 인쇄에 12분이 걸리지만 묶음마다 쓰는 사진만 넣으면 몇백 쪽도 몇 분 안에 끝난다.
다른 도면 PDF로 가는 링크(href="상대경로.pdf#page=쪽순번")는 상대 경로 GoToR로 넣는다. 두 PDF를 같은 상대 위치에 두면 열린다.
python fast_pdf.py <html> <pdf> [묶음 수. 비우면 60쪽까지 1, 넘으면 6]  """
import json, re, subprocess, sys, tempfile, time, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pymupdf
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'engine'))
import make_pdf as MP


def wait_pdf(p, limit=600):
    """Edge 157부터 헤드리스 인쇄가 파일을 다 쓰기 전에 돌아올 수 있다. 파일이 생기고 크기가 1.5초 동안 그대로이며 끝이 %%EOF일 때까지 기다린다."""
    import time
    p = Path(p); t0 = time.time(); last = -1; still = 0
    while time.time() - t0 < limit:
        n = p.stat().st_size if p.exists() else -1
        if n > 0 and n == last:
            still += 1
            if still >= 3:
                with open(p, 'rb') as f:
                    f.seek(max(0, n - 1024)); tail = f.read()
                if b'%%EOF' in tail: return p
        else: still = 0
        last = n; time.sleep(0.5)
    raise FileNotFoundError(f'Edge PDF 출력이 {limit}초 안에 끝나지 않음: {p}')


XB = 'https://xbook.invalid/?'   # 인쇄하는 동안만 쓰는 가짜 주소. Edge는 상대 경로 PDF 링크를 임시 폴더 기준 절대 경로로 바꿔 버린다


def hide(m):
    return f'href="{XB}' + urllib.parse.urlencode(dict(f=m[1].replace('&amp;', '&'), p=m[2])).replace('&', '&amp;') + '"'


def gotor(doc, ext):
    """다른 PDF 링크를 상대 경로 GoToR로. 파일 이름 /UF는 UTF-16BE로 다시 쓴다(pymupdf는 UTF-8로 써서 한글 경로를 못 여는 뷰어가 있다)."""
    for pg, r, f, n in ext: doc[pg].insert_link({'kind': pymupdf.LINK_GOTOR, 'from': r, 'file': f, 'page': n - 1, 'to': pymupdf.Point(0, 0)})
    for p in doc:
        for l in p.get_links():
            if l['kind'] == pymupdf.LINK_GOTOR: doc.xref_set_key(l['xref'], 'A/F/UF', '<FEFF' + urllib.parse.unquote(l['file']).encode('utf-16-be').hex().upper() + '>')


def main(html, pdf, n=None):
    t0 = time.time(); pdf = Path(pdf); s = re.sub(r'href="([^"#]+\.pdf)#page=(\d+)"', hide, Path(html).read_text(encoding='utf-8'), flags=re.I); ext = []
    i = s.index('<section class="pg">'); head = s[:i]
    secs = re.findall(r'<section class="pg">.*?</section>', s[i:], re.S); n = int(n) if n else 6 if len(secs) > 60 else 1; k = -(-len(secs) // n); n = -(-len(secs) // k)      # 빈 묶음은 만들지 않는다
    ids = {}; edge = MP.find_edge()
    for j, x in enumerate(secs):
        for a in re.findall(r'\sid="([^"]+)"', x): ids.setdefault(a, j)   # 앵커 id → 전체 쪽 순서
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        def one(j):
            part = secs[j * k:(j + 1) * k]; used = set(re.findall(r'#(ph-[^"\s]+)"', ''.join(part)))
            h = re.sub(r'<symbol id="(ph-[^"]+)".*?</symbol>', lambda m: m.group(0) if m.group(1) in used else '', head, flags=re.S)
            body = ''.join(part); own = set(re.findall(r'\sid="([^"]+)"', body))
            stub = ''.join(f'<i id="{t}" style="position:absolute;left:0;top:0;width:0;height:0"></i>' for t in sorted(set(re.findall(r'href="#([^"]+)"', body)) - own) if t in ids)   # 다른 묶음 앵커 자리표: 없으면 Edge가 링크를 버린다
            f = Path(d) / f'p{j}.html'; f.write_text(h + stub + '\n'.join(part) + '</body></html>', encoding='utf-8'); o = Path(d) / f'p{j}.pdf'
            subprocess.run([str(edge), '--headless=new', '--disable-gpu', f'--user-data-dir={Path(d) / f"e{j}"}', '--no-pdf-header-footer', f'--print-to-pdf={o}', f.as_uri()],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=600)
            return wait_pdf(o)
        with ThreadPoolExecutor(n) as ex: outs = list(ex.map(one, range(n)))
        doc = pymupdf.open(); L = []; off = 0
        for o in outs:
            q = pymupdf.open(o)
            for p_ in q:
                for l in p_.get_links():
                    tgt = None; u = l.get('uri') or ''
                    if u.startswith(XB): a = urllib.parse.parse_qs(u[len(XB):]); ext.append((off + p_.number, l['from'], a['f'][0], int(a['p'][0]))); continue
                    if l['kind'] == pymupdf.LINK_URI and '#' in (l.get('uri') or ''): tgt = ids.get(l['uri'].rsplit('#', 1)[1])
                    elif l['kind'] == pymupdf.LINK_NAMED:
                        tgt = ids.get((l.get('nameddest') or l.get('name') or '').lstrip('#'))
                        if tgt is None and l.get('page', -1) >= 0: tgt = off + l['page']
                    elif l['kind'] == pymupdf.LINK_GOTO: tgt = off + l['page']
                    if tgt is not None: L.append((off + p_.number, l['from'], tgt, l.get('to')))
            doc.insert_pdf(q, links=False); off += len(q); q.close()
        for pg, r, tgt, to in L: doc[pg].insert_link({'kind': pymupdf.LINK_GOTO, 'from': r, 'page': tgt, 'to': to or pymupdf.Point(0, 0)})
        gotor(doc, ext); rep = MP.check(doc)
        try: doc.save(pdf, garbage=3, deflate=True); saved = pdf
        except Exception: saved = pdf.with_name(pdf.stem + '_새판.pdf'); doc.save(saved, garbage=3, deflate=True)
        pages = len(doc); doc.close()
    (pdf.parent / '품질검사.json').write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding='utf-8')
    tot = [sum(v['수'][m] for v in rep.values()) for m in range(4)]
    print(f'saved {saved.name} · pages {pages} · links {len(L)} · 다른 PDF 링크 {len(ext)} · 도곽밖 {tot[0]} · 글자겹침 {tot[1]} · 선걸침 {tot[2]} · 사진겹침 {tot[3]} · {time.time() - t0:.0f} s')


if __name__ == '__main__': main(*sys.argv[1:4])
