"""HTML 도면 → PDF 출력 + 링크 보정 + 품질 검사.

사용: python make_pdf.py <html> <pdf>
1. Edge 헤드리스로 임시 PDF를 만든다(대상 PDF가 뷰어에 열려 잠겨 있어도 실패하지 않게).
2. Edge가 만든 '이름 대상(named destination)' 링크를 쪽 번호 직접 이동(GoTo) 링크로 바꾼다.
   이름 대상은 일부 뷰어(앱 내장 뷰어 등)에서 동작하지 않는다.
3. 품질 검사: 도곽 밖 글자, 글자끼리 겹침, 글자를 지나는 선을 쪽별로 센다 → 품질검사.json.
대상 PDF가 잠겨 있으면 같은 폴더에 '_새판' 이름으로 저장하고 알린다.
"""
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
import pymupdf

def find_edge():
    """Edge 실행 파일: 환경 변수 EDGE_PATH → 기본 설치 자리 → PATH 순서로 찾는다."""
    e = os.environ; c = [e.get('EDGE_PATH')] + [str(Path(e[k]) / 'Microsoft/Edge/Application/msedge.exe') for k in ('ProgramFiles(x86)', 'ProgramFiles', 'LOCALAPPDATA') if e.get(k)] + [shutil.which('msedge'), shutil.which('microsoft-edge')]
    f = next((Path(x) for x in c if x and Path(x).is_file()), None)
    if not f: raise SystemExit('Microsoft Edge를 찾지 못했다. 설치하거나 환경 변수 EDGE_PATH에 msedge.exe 경로를 준다')
    return f


FRAME = (3.0, 3.0, 1189.0, 841.0)   # 도곽 안쪽 (A3 1190.55 × 841.89 pt)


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


def print_pdf(html, tmp):
    url = Path(html).resolve().as_uri()
    subprocess.run([str(find_edge()), '--headless=new', '--disable-gpu', f'--user-data-dir={Path(tmp).parent / "edge"}', '--no-pdf-header-footer', f'--print-to-pdf={tmp}', url],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=600)
    wait_pdf(tmp)


def fix_links(doc):
    n = 0
    for page in doc:
        for l in page.get_links():
            if l['kind'] == pymupdf.LINK_NAMED and l.get('page', -1) >= 0:
                tgt = l['page']; to = l.get('to') or pymupdf.Point(0, 0)
                page.delete_link(l)
                page.insert_link({'kind': pymupdf.LINK_GOTO, 'from': l['from'], 'page': tgt, 'to': to})
                n += 1
    return n


def _inter(a, b):
    w = min(a[2], b[2]) - max(a[0], b[0]); h = min(a[3], b[3]) - max(a[1], b[1])
    return w * h if w > 0 and h > 0 else 0


def _seg_hits(r, p, q):
    """선분 pq가 사각형 r 안쪽(가장자리 20 % 뺀)을 지나는지."""
    x0, y0, x1, y1 = r; dx, dy = (x1 - x0) * 0.2, (y1 - y0) * 0.2
    x0, y0, x1, y1 = x0 + dx, y0 + dy, x1 - dx, y1 - dy
    if x1 <= x0 or y1 <= y0: return False
    seg = pymupdf.Rect(min(p.x, q.x), min(p.y, q.y), max(p.x, q.x), max(p.y, q.y))
    if seg.x1 < x0 or seg.x0 > x1 or seg.y1 < y0 or seg.y0 > y1: return False
    if abs(p.x - q.x) < 0.01 or abs(p.y - q.y) < 0.01: return True   # 수평·수직선(도면 선은 거의 다 이것)
    return False


def check(doc):
    rep = {}
    for page in doc:
        spans = []
        for b in page.get_text('dict')['blocks']:
            for ln in b.get('lines', []):
                for s in ln['spans']:
                    if s['text'].strip(): spans.append((tuple(s['bbox']), s['text'].strip()))
        segs = []
        for d in page.get_drawings():
            if (d.get('width') or 0) < 0.3: continue
            for it in d['items']:
                if it[0] == 'l': segs.append((it[1], it[2]))
                elif it[0] == 're':
                    R = it[1]; segs += [(R.tl, R.tr), (R.bl, R.br), (R.tl, R.bl), (R.tr, R.br)]
        out = [t for r, t in spans if r[0] < FRAME[0] or r[1] < FRAME[1] or r[2] > FRAME[2] or r[3] > FRAME[3]]
        ov = []
        for i in range(len(spans)):
            for j in range(i + 1, len(spans)):
                a, b = spans[i][0], spans[j][0]; ar = min((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1]))
                if ar > 0 and _inter(a, b) > 0.25 * ar: ov.append(f'{spans[i][1][:20]} ↔ {spans[j][1][:20]}')
        hit = [t for r, t in spans if len(t) > 2 and any(_seg_hits(r, p, q) for p, q in segs)]
        # 사진이 글자를 가림: 사진 영역이 글자 상자의 25 % 넘게 덮음 (사진은 글자 위에 그려져 글자가 안 보인다)
        imgs = [tuple(i['bbox']) for i in page.get_image_info()]
        pic = [t for r, t in spans if any(_inter(r, b) > 0.25 * max(1e-6, (r[2] - r[0]) * (r[3] - r[1])) for b in imgs)]
        if out or ov or hit or pic:
            rep[page.number + 1] = {'도곽밖': out[:10], '글자겹침': ov[:15], '선걸침': hit[:20], '사진겹침': pic[:20], '수': [len(out), len(ov), len(hit), len(pic)]}
    return rep


def main(html, pdf):
    pdf = Path(pdf)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        tmp = Path(td) / 'out.pdf'; print_pdf(html, tmp)
        doc = pymupdf.open(tmp); n = fix_links(doc)
        rep = check(doc)
        try:
            doc.save(pdf, garbage=3, deflate=True); saved = pdf
        except Exception:
            saved = pdf.with_name(pdf.stem + '_새판.pdf'); doc.save(saved, garbage=3, deflate=True)
        pages, links = len(doc), sum(len(p.get_links()) for p in doc); doc.close()
    (pdf.parent / '품질검사.json').write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding='utf-8')
    tot = [sum(v['수'][k] for v in rep.values()) for k in range(4)]
    print(f'saved {saved.name} · pages {pages} · links {links} (GoTo 변환 {n}) · 도곽밖 {tot[0]} · 글자겹침 {tot[1]} · 선걸침 {tot[2]} · 사진겹침 {tot[3]}')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
