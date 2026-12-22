r"""품질 검사 네 가지(도곽 밖 글자 · 글자 겹침 · 선 걸침 · 사진 겹침)를 아무 PDF에나 돌린다.
fast_pdf(도면)가 하는 make_pdf.check와 같은 검사다. 작은 샘플 · part_pdf 결과에 쓴다.

    python qa_page.py <pdf> [out.json]
"""
import json, sys
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'engine'))
import pymupdf
import make_pdf

if __name__ == '__main__':
    if len(sys.argv) < 2: sys.exit(__doc__)
    doc = pymupdf.open(sys.argv[1])
    rep = make_pdf.check(doc)
    tot = [sum(v['수'][i] for v in rep.values()) for i in range(4)]
    if len(sys.argv) > 2: Path(sys.argv[2]).write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding='utf-8')
    for pg, v in rep.items(): print(pg, v['수'], (v['도곽밖'] + v['글자겹침'] + v['선걸침'] + v['사진겹침'])[:4])
    print(f'도곽 밖 {tot[0]} · 글자 겹침 {tot[1]} · 선 걸침 {tot[2]} · 사진 겹침 {tot[3]} · 검사한 쪽 {len(doc)}')
    sys.exit(1 if any(tot) else 0)
