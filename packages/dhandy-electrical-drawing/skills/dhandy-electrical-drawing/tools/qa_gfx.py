"""그래픽 QA: PDF에서
1) PLC 박스 신호명(진한 파랑 #0B2E8A 글자)이 둘러싼 사각형 안에 있는지,
2) RJ45 개구부(검정 #262626 다각형)가 쉘(#E4E7EB 사각형) 안에 있는지,
3) 박스 안 사진이 박스 밖으로 나가지 않는지 쪽마다 확인한다.
실행: python qa_gfx.py 도면.pdf  → 그래픽_QA.json"""
import json
import sys
from pathlib import Path
import pymupdf as fitz

BLUE = (0x0B / 255, 0x2E / 255, 0x8A / 255)
DARK = (0x26 / 255, 0x26 / 255, 0x26 / 255)
SHELL = (0xE4 / 255, 0xE7 / 255, 0xEB / 255)


def near(c, ref, tol=0.03):
    return c is not None and all(abs(a - b) <= tol for a, b in zip(c, ref))


def main(pdf):
    doc = fitz.open(pdf); out = {}; nbox = nport = nphoto = 0
    for pg in doc:
        bad = []
        dr = pg.get_drawings()
        rects = [d['rect'] for d in dr if d.get('items') and all(i[0] == 're' for i in d['items']) and d.get('color') is not None]
        shells = [d['rect'] for d in dr if near(d.get('fill'), SHELL)]
        darks = [d['rect'] for d in dr if near(d.get('fill'), DARK)]
        for b in pg.get_text('dict')['blocks']:
            for ln in b.get('lines', []):
                for sp in ln['spans']:
                    c = sp['color']; rgb = ((c >> 16) & 255) / 255, ((c >> 8) & 255) / 255, (c & 255) / 255
                    if not near(rgb, BLUE) or not sp['text'].strip(): continue
                    r = fitz.Rect(sp['bbox']); cx, cy = (r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2
                    box = [q for q in rects if q.x0 <= cx <= q.x1 and q.y0 <= cy <= q.y1 and q.width < 200 and q.height < 120]
                    if not box: continue
                    q = min(box, key=lambda q: q.width * q.height); nbox += 1
                    if r.x0 < q.x0 - 0.8 or r.x1 > q.x1 + 0.8: bad.append(('PLC 박스 글자 넘침', sp['text'][:20]))
        for im in pg.get_image_info():   # 3) 사진이 둘러싼 박스(가장 작은 사각형)를 넘는지
            r = fitz.Rect(im['bbox']); cx, cy = (r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2
            box = [q for q in rects if q.x0 < cx < q.x1 and q.y0 < cy < q.y1 and q.width < 900 and q.height < 500 and q.width > 20]
            if not box: continue
            q = min(box, key=lambda q: q.width * q.height); nphoto += 1
            if r.x0 < q.x0 - 1 or r.x1 > q.x1 + 1 or r.y0 < q.y0 - 1 or r.y1 > q.y1 + 1: bad.append(('사진이 박스 밖', f'{r.x0:.0f},{r.y0:.0f} {r.width:.0f}x{r.height:.0f} in {q.width:.0f}x{q.height:.0f}'))
        for d in darks:
            sh = [s for s in shells if s.x0 - 1 <= (d.x0 + d.x1) / 2 <= s.x1 + 1 and s.y0 - 1 <= (d.y0 + d.y1) / 2 <= s.y1 + 1]
            if not sh: continue
            s = sh[0]; nport += 1
            if d.x0 < s.x0 - 0.3 or d.x1 > s.x1 + 0.3 or d.y1 > s.y1 + 0.3: bad.append(('RJ45 개구부가 쉘 밖', f'{d.x0:.0f},{d.y0:.0f}'))
        if bad: out[pg.get_label() or str(pg.number + 1)] = bad
    Path(pdf).with_name('그래픽_QA.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'PLC 박스 글자 {nbox} · RJ45 {nport} · 박스 안 사진 {nphoto} 검사 · 문제 쪽 {len(out)} · 건수 {sum(len(v) for v in out.values())}')


if __name__ == '__main__':
    main(sys.argv[1])
