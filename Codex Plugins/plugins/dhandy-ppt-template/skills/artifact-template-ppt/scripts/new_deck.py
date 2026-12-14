# -*- coding: utf-8 -*-
"""단디메카 PPT 생성기: 테마를 골라 내용 JSON으로 편집 가능한 pptx를 만든다.

  python new_deck.py --theme lumen-light --spec deck.json --out 결과.pptx
  python new_deck.py --theme lumen-dark  --spec deck.json --out 결과.pptx
  python new_deck.py --theme legacy --legacy-template "<사내 공유 폴더>/단디메카 프레젠테이션 템플릿_F_251031.pptx" --out 결과.pptx

--theme은 필수다(기본값 없음). 사용자가 테마를 정하지 않았으면 먼저 물어본다.
 - legacy      : 기존 디자인(템플릿 F_251031). 기준본을 복사만 한다. 내용은 dhandy-docs pptx/README.md의
                 '복제·편집' 방식으로 채운다(이 스크립트가 자동으로 채우지 않는다).
 - lumen-light : Lumen Light 마스터로 생성. 장마다 "theme": "dark"로 바꿔 섞어 쓸 수 있다.
 - lumen-dark  : Lumen Dark 마스터로 생성. 장마다 "theme": "light"로 바꿔 섞어 쓸 수 있다.

spec(JSON) 형식은 references/deck-spec.md, 예시는 references/deck.example.json.
"""
import argparse
import copy
import json
import re
import shutil
import sys
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Pt

sys.path.insert(0, str(Path(__file__).parent))
from lumen_lib import E, ORANGE, THEMES, style_table  # noqa: E402

SKILL = Path(__file__).resolve().parents[1]
REFERENCE = SKILL / 'assets' / 'dhandy-lumen-reference.pptx'
LAYOUTS = ['표지', '보고 순서', '섹션 구분', '본문', '본문+카드 3', '표', '숫자 강조', '타임라인', '2단 비교',
           '이미지+텍스트', '요청 사항·마무리']
TOKEN = re.compile(r'(\*\*.+?\*\*|\{\{.+?\}\}|__.+?__)')


def remove_all_slides(prs):
    sldIdLst = prs.slides._sldIdLst
    for sldId in list(sldIdLst):
        prs.part.drop_rel(sldId.rId)
        sldIdLst.remove(sldId)


def find_layout(prs, theme, name):
    want = f"{THEMES[theme]['name']} · {name}"
    for m in prs.slide_masters:
        for lay in m.slide_layouts:
            if lay.name == want:
                return lay
    raise SystemExit(f'레이아웃을 찾지 못했습니다: {want}\n쓸 수 있는 레이아웃: {", ".join(LAYOUTS)}')


def write_runs(paragraph, text, theme):
    """**굵게**, {{주황 강조}}, __작은 단위__(20 pt 굵게, 숫자 옆 단위용) 표기를 지원한다."""
    for part in TOKEN.split(text):
        if not part:
            continue
        r = paragraph.add_run()
        if part.startswith('**'):
            r.text = part[2:-2]
            r.font.bold = True
        elif part.startswith('__'):
            r.text = ' ' + part[2:-2]
            r.font.bold = True
            r.font.size = Pt(20)
            r.font._rPr.set('spc', '0')
        elif part.startswith('{{'):
            r.text = part[2:-2]
            r.font.color.rgb = RGBColor.from_string(ORANGE)
        else:
            r.text = part


def fill_text(ph, value, theme):
    items = value if isinstance(value, list) else str(value).split('\n')
    tf = ph.text_frame
    tf.clear()
    for i, it in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        write_runs(p, str(it), theme)


def fill_table(ph, rows, theme, widths=None):
    total = ph.width
    gf = ph.insert_table(len(rows), len(rows[0]))
    tb = gf.table
    for r, row in enumerate(rows):
        for c, v in enumerate(row):
            cell = tb.cell(r, c)
            cell.text = ''
            write_runs(cell.text_frame.paragraphs[0], str(v), theme)
    widths = widths or [1 / len(rows[0])] * len(rows[0])
    for c, w in enumerate(widths):
        tb.columns[c].width = int(total * w)
    style_table(tb, theme)


def build_lumen(theme, spec, out):
    if not REFERENCE.exists():
        raise SystemExit(f'기준본이 없습니다: {REFERENCE}')
    prs = Presentation(str(REFERENCE))
    remove_all_slides(prs)
    for n, sd in enumerate(spec['slides'], 1):
        t = sd.get('theme', theme)
        if t not in ('light', 'dark'):
            raise SystemExit(f'{n}번 장 theme은 light 또는 dark여야 합니다: {t}')
        lay = find_layout(prs, t, sd['layout'])
        names = {p.name: p.placeholder_format.idx for p in lay.placeholders}
        s = prs.slides.add_slide(lay)
        phs = {p.placeholder_format.idx: p for p in s.placeholders}
        fields = sd.get('fields', {})
        for key, val in fields.items():
            if key not in names:
                raise SystemExit(f'{n}번 장({sd["layout"]})에 "{key}" 자리가 없습니다. 쓸 수 있는 자리: {", ".join(names)}')
            ph = phs[names[key]]
            if isinstance(val, dict) and 'table' in val:
                fill_table(ph, val['table'], t, val.get('widths'))
            elif isinstance(val, dict) and 'image' in val:
                ph.insert_picture(str(Path(val['image'])))
            else:
                fill_text(ph, val, t)
        # 채우지 않은 자리 표시자는 지운다(발표 화면에 '…을 입력' 글이 남지 않게)
        for idx, ph in list(phs.items()):
            if idx not in [names[k] for k in fields]:
                ph._element.getparent().remove(ph._element)
    prs.save(out)
    print(f'saved {out} ({len(spec["slides"])}장, 테마 {theme})')
    print('다음: powershell -File scripts/qa_lumen.ps1 -Path "<결과.pptx>" -DeckOnly 로 넘침·글꼴을 검사하고 전 장을 렌더해 확인한다.')


def main():
    ap = argparse.ArgumentParser(description='단디메카 PPT 생성기(테마 선택 필수)')
    ap.add_argument('--theme', required=True, choices=['legacy', 'lumen-light', 'lumen-dark'],
                    help='legacy=기존 디자인(F_251031), lumen-light / lumen-dark=Lumen 테마. 기본값 없음.')
    ap.add_argument('--spec', help='내용 JSON(Lumen 테마일 때 필수)')
    ap.add_argument('--out', required=True)
    ap.add_argument('--legacy-template', help='기존 디자인 기준본 pptx 경로(사내 공유 폴더)')
    a = ap.parse_args()
    if a.theme == 'legacy':
        if not a.legacy_template or not Path(a.legacy_template).exists():
            raise SystemExit('기존 디자인은 사내 공유 폴더의 기준본이 필요합니다: --legacy-template "<단디메카 프레젠테이션 템플릿_F_251031.pptx>"')
        shutil.copyfile(a.legacy_template, a.out)
        print(f'기존 디자인 기준본을 복사했습니다: {a.out}\n내용은 dhandy-docs pptx/README.md의 복제·편집 절차로 채웁니다.')
        return
    if not a.spec:
        raise SystemExit('--spec 내용 JSON이 필요합니다(references/deck-spec.md).')
    spec = json.loads(Path(a.spec).read_text(encoding='utf-8'))
    build_lumen('light' if a.theme == 'lumen-light' else 'dark', spec, a.out)


if __name__ == '__main__':
    main()
