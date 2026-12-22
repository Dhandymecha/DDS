r"""전장도면 PDF에서 PLC 채널 · 장치명 글자의 '쪽.열' 주소를 뽑는다(읽기만). 공압도면의 초록 주소와 링크가 이 표를 쓴다.

    python elec_refs.py <전장도면.pdf> <elec_refs.json> [--pattern '채널 정규식']

- 전장도면 스킬(같은 엔진)로 만든 PDF를 읽는다: 표제란의 PAGE · & 칸 · 쪽 제목, 열 0~9.
- 채널 꼴은 '1.01X00'(I/O 카드 비트), '2.05Q1'(통신 마스터 포트)이 기본이다. 다른 꼴이면 --pattern으로 준다(json에 남아 링크 검사도 그 꼴로 본다).
- 다른 프로그램으로 그린 전장도면이면 같은 모양의 json을 따로 만든다:
  {"pdf": 이름, "page_idx": {"330": 41}, "refs": {"1.01X00": [{"page": 330, "col": 1, "doc": "PLC", "title": "..."}]}}   page_idx = PDF 쪽 순번(0부터)
- 전장도면 판이 바뀔 때마다 다시 뽑는다. 쪽 번호만 더하고 빼서 맞추지 않는다.
"""
import json, re, sys
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'engine'))
import iec_lib as L
CH = r'\d{1,2}\.\d{2}(?:S?[XY]\d{2}|Q\d{1,2})'
TAG = r'(?:\+\+[A-Z]+\d*)?(?:\+[A-Z]+\d*)?-[A-Z]{1,4}\d+[A-Z0-9.\-]*'


def title_block(p):
    """표제란 글자: (쪽 번호, 문서 종류, 쪽 제목). 표제란이 없으면 None."""
    s = p.rect.width / L.W; ws = [(w[0] / s, w[1] / s, w[4]) for w in p.get_text('words') if w[1] / s > L.TITLE_Y - 2]
    no = next((t for x, y, t in ws if x > 1133 and t.isdigit() and y < L.TITLE_Y + 14), None)
    if no is None: return None
    dk = next((t for x, y, t in ws if 1027 < x < 1078 and y > L.TITLE_Y + 14 and t != '&'), '')
    return int(no), dk, ' '.join(t for x, y, t in ws if 172 < x < 522)


def main(pdf, out, pattern=CH):
    import pymupdf
    want = re.compile(rf'^(?:{pattern}|{TAG})$'); d = pymupdf.open(pdf); refs, idx, pages = {}, {}, {}
    dx = L.W * (1 - L.CONTENT_SCALE) / 2
    for i, p in enumerate(d):
        tb = title_block(p)
        if not tb: continue
        no, dk, title = tb; idx[str(no)] = i; pages[str(no)] = dict(title=title, doc=dk); s = p.rect.width / L.W
        for w in p.get_text('words'):
            if w[1] / s > L.TITLE_Y - 2: continue
            for t in re.split(r'[(),]', w[4]):
                t = t.strip('·:;')
                if not want.match(t): continue
                x = (w[0] / s - dx) / L.CONTENT_SCALE; refs.setdefault(t, []).append(dict(page=no, col=max(0, min(9, int((x - 1.5) // L.COL_W))), doc=dk, title=title))
    if not refs: sys.exit('채널 · 장치명을 하나도 찾지 못했다. 표제란 형식이나 --pattern을 확인한다')
    Path(out).write_text(json.dumps(dict(pdf=Path(pdf).name, pattern=pattern, page_idx=idx, pages=pages, refs=refs), ensure_ascii=False), encoding='utf-8')
    ch = sum(bool(re.fullmatch(pattern, k)) for k in refs); print('쪽', len(idx), '· 채널', ch, '· 장치명', len(refs) - ch, '→', Path(out).name, *([] if ch else ['· 채널이 하나도 없다: --pattern을 확인한다'])); return 0


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) < 2: sys.exit(__doc__)
    sys.exit(main(a[0], a[1], a[a.index('--pattern') + 1] if '--pattern' in a else CH))
