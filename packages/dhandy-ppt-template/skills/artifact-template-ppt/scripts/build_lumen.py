# -*- coding: utf-8 -*-
"""Lumen 테마 원본 생성기.

테마 하나(light 또는 dark)마다 마스터 1개 + 레이아웃 11개 + 견본 슬라이드 11장을 가진 pptx를 만든다.
두 파일은 assemble_lumen.ps1이 PowerPoint에서 한 파일(마스터 2개)로 합쳐 dhandy-lumen.potx와
dhandy-lumen-reference.pptx를 만든다.

  python build_lumen.py --theme light --out lumen-light.pptx
  python build_lumen.py --theme dark  --out lumen-dark.pptx
"""
import argparse
import sys
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.oxml.ns import qn
from pptx.util import Pt

sys.path.insert(0, str(Path(__file__).parent))
from lumen_lib import (BLACK, E, FONT, NS, ORANGE, SLIDE_H, SLIDE_W, THEMES, aura_light, card, clr,  # noqa: E402
                       dot, glow_dark, hline, label, picture, placeholder, slide_number, style_table)

SKILL = Path(__file__).resolve().parents[1]
BRAND = SKILL / 'assets' / 'brand'
WM_AR = 2975 / 216            # 가로형 워드마크 원본 비율(CI 원본 2975×216 px)
WM_H = 1.5                    # 1.5cqw ≈ 5.1 mm: CI 최소 크기 5 mm 이상

# 레이아웃별 빛 배치(다크 중심·지름 / 라이트 오라 3덩어리). 라이트 주황 덩어리는 다크 빛과 같은 자리.
LIGHT_FX = {
    '표지':        [('o', 86, 30, 46, 40, .55), ('p', 72, 46, 30, 26, .5), ('w', 64, 14, 30, 24, .42)],
    '보고 순서':   [('o', 12, 58, 46, 40, .5), ('p', 28, 46, 28, 24, .45), ('w', 80, -2, 36, 26, .45)],
    '섹션 구분':   [('o', 84, 46, 48, 42, .55), ('p', 70, 34, 30, 26, .48), ('w', 34, 60, 36, 24, .45)],
    '본문':        [('o', 92, 2, 46, 40, .5), ('p', 78, 16, 28, 24, .45), ('w', 34, 58, 40, 26, .5)],
    '본문+카드 3': [('o', 92, 2, 46, 40, .5), ('p', 78, 16, 28, 24, .45), ('w', 34, 58, 40, 26, .5)],
    '표':          [('o', 4, 60, 46, 40, .45), ('p', 20, 50, 28, 24, .42), ('w', 80, -4, 34, 26, .45)],
    '숫자 강조':   [('o', 20, 62, 46, 40, .5), ('p', 36, 52, 30, 24, .42), ('w', 80, -4, 36, 26, .45)],
    '타임라인':    [('o', 88, 64, 46, 40, .5), ('p', 74, 52, 28, 24, .42), ('w', 52, -8, 36, 24, .42)],
    '2단 비교':    [('o', 96, 6, 44, 38, .48), ('p', 82, 20, 28, 24, .42), ('w', 30, 62, 40, 24, .45)],
    '이미지+텍스트': [('o', 98, 58, 44, 38, .48), ('p', 84, 46, 28, 24, .42), ('w', 60, -6, 36, 24, .42)],
    '요청 사항·마무리': [('o', 64, -8, 46, 40, .5), ('p', 78, 6, 28, 24, .42), ('w', 20, 62, 40, 24, .45)],
}
DARK_FX = {'표지': (86, 30, 96), '보고 순서': (12, 58, 90), '섹션 구분': (84, 46, 100), '본문': (92, 2, 84),
           '본문+카드 3': (92, 2, 84), '표': (4, 60, 80), '숫자 강조': (20, 62, 92), '타임라인': (88, 64, 86),
           '2단 비교': (96, 6, 80), '이미지+텍스트': (98, 58, 80), '요청 사항·마무리': (64, -8, 90)}
ORDER = list(LIGHT_FX)


def set_bg(el, color):
    cSld = el.find(qn('p:cSld'))
    old = cSld.find(qn('p:bg'))
    if old is not None:
        cSld.remove(old)
    cSld.insert(0, etree.fromstring(f'<p:bg {NS}><p:bgPr><a:solidFill>{clr(color)}</a:solidFill><a:effectLst/></p:bgPr></p:bg>'))


def set_theme(prs, theme):
    """PPT 테마에 Lumen 색·글꼴 등록. 테마 이름 Lumen, 색 구성 Lumen Light/Dark, 글꼴 구성 Pretendard."""
    T = THEMES[theme]
    part = prs.slide_master.part.part_related_by(RT.THEME)
    root = etree.fromstring(part.blob)
    A = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
    root.set('name', 'Lumen')
    te = root.find(f'{A}themeElements')
    cs = te.find(f'{A}clrScheme')
    cs.set('name', T['name'])
    colors = dict(dk1=BLACK, lt1='FFFFFF', dk2='1A1817', lt2='F4F2EF', accent1=ORANGE, accent2='F5A27F',
                  accent3='BDB5AC', accent4='6F6F6F', accent5='A3A09B', accent6='3D3D3D', hlink=ORANGE, folHlink='9F3300')
    for k, v in colors.items():
        el = cs.find(f'{A}{k}')
        for ch in list(el):
            el.remove(ch)
        etree.SubElement(el, f'{A}srgbClr').set('val', v)
    fs = te.find(f'{A}fontScheme')
    fs.set('name', 'Lumen · Pretendard')
    for tag in ('majorFont', 'minorFont'):
        f = fs.find(f'{A}{tag}')
        for ch in list(f):
            f.remove(ch)
        for t in ('latin', 'ea', 'cs'):
            etree.SubElement(f, f'{A}{t}').set('typeface', FONT)
        h = etree.SubElement(f, f'{A}font')
        h.set('script', 'Hang')
        h.set('typeface', FONT)
    root.find(f'{A}themeElements').find(f'{A}fmtScheme').set('name', 'Lumen')
    part._blob = etree.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True)


def setup_master(prs, theme):
    T = THEMES[theme]
    m = prs.slide_master._element
    set_bg(m, T['bg'])
    m.find(qn('p:cSld')).set('name', T['name'])
    cm = m.find(qn('p:clrMap'))
    if theme == 'dark':   # 다크: 기본 글자색 흰색, 바탕 검정
        cm.set('bg1', 'dk1'); cm.set('tx1', 'lt1'); cm.set('bg2', 'dk2'); cm.set('tx2', 'lt2')
    set_theme(prs, theme)


def build_layout(layout, key, theme):
    T = THEMES[theme]
    layout.name = f"{T['name']} · {key}"
    set_bg(layout._element, T['bg'])
    tree = layout.shapes._spTree
    for el in list(tree)[2:]:
        tree.remove(el)
    sid = [100]

    def nid():
        sid[0] += 1
        return sid[0]

    items = []
    # 빛
    if theme == 'dark':
        cx, cy, d = DARK_FX[key]
        items.append(glow_dark(nid(), cx, cy, d))
    else:
        for k, cx, cy, w, h, op in LIGHT_FX[key]:
            items.append(aura_light(nid(), k, cx, cy, w, h, op))
    # 로고: 가로형 워드마크(라이트=기본형, 다크=반전형), 왼쪽 위 고정
    _, rid = layout.part.get_or_add_image_part(str(BRAND / T['wordmark']))
    top = 5 if key == '표지' else 4.4
    items.append(picture(nid(), rid, 5, top, WM_H * WM_AR, WM_H))
    fg, sub, mut = T['fg'], T['sub'], T['mut']

    def headline(with_sub=True):
        r = [placeholder(nid(), '결론', 'title', 0, 5, 10.4, 82, 4.4, 26, fg, True, spc=-60, prompt='결론 한 문장(26 pt)')]
        if with_sub:
            r.append(placeholder(nid(), '보조 문장', 'body', 1, 5, 15.6, 82, 2.6, 15, sub, prompt='결론을 받치는 보조 문장(15 pt)'))
        return r

    def meta():
        return placeholder(nid(), '장 제목', 'body', 40, 60, 4.5, 35, 1.6, 10, mut, algn='r', prompt='장 제목')

    if key == '표지':
        items += [card(nid(), '유리 카드(보고 정보)', 5, 45.2, 40, 6.4, T['card']),
                  placeholder(nid(), '보고 대상', 'body', 1, 5, 18.6, 60, 2.4, 14, ORANGE, True, prompt='씨젠 회장님 보고'),
                  placeholder(nid(), '제목', 'ctrTitle', 0, 5, 21.6, 80, 16, 50, fg, True, lnspc=1.1, spc=-150, prompt='보고서 제목'),
                  placeholder(nid(), '보고자 · 일자', 'body', 2, 7.2, 45.2, 36, 6.4, 14, fg, anchor='ctr', prompt='단디메카  보고자 · 일자')]
    elif key == '보고 순서':
        items += [placeholder(nid(), '제목', 'title', 0, 5, 10.4, 40, 4.4, 26, fg, True, prompt='보고 순서'),
                  placeholder(nid(), '보조 문장', 'body', 1, 5, 15.6, 40, 6, 15, sub, lnspc=1.3, prompt='보고 범위·기준일'),
                  card(nid(), '유리 카드(목차)', 48, 10.4, 47, 38, T['card']),
                  placeholder(nid(), '목차', 'body', 2, 51, 13, 41, 33, 19, fg, lnspc=1.0, para_after=13, prompt='01  첫 번째 장')]
    elif key == '섹션 구분':
        items += [placeholder(nid(), '장 번호', 'body', 1, 5, 11, 40, 15.5, 110, ORANGE, spc=-500, prompt='01'),
                  placeholder(nid(), '제목', 'title', 0, 5, 28, 60, 5, 32, fg, True, spc=-80, prompt='장 제목'),
                  placeholder(nid(), '보조 문장', 'body', 2, 5, 34, 60, 6, 16, sub, lnspc=1.3, prompt='이 장에서 보고할 내용')]
    elif key == '본문':
        items += [meta()] + headline() + [
            card(nid(), '유리 카드(근거)', 5, 22.5, 90, 26, T['card']),
            placeholder(nid(), '근거', 'body', 2, 7.6, 25, 84.8, 21.5, 17, fg, lnspc=1.3, bullet='•', para_after=8, prompt='근거 1(17 pt)')]
    elif key == '본문+카드 3':
        items += [meta()] + headline()
        x0, y0, h, gap = 5, 22.5, 26, 1.4
        tw = 90 - 2 * gap
        ws = [tw * 1.15 / 3.15, tw / 3.15, tw / 3.15]
        xs = [x0, x0 + ws[0] + gap, x0 + ws[0] + ws[1] + 2 * gap]
        for i in range(3):
            hi = i == 0
            items += [card(nid(), f'카드 {i + 1}' + (' (강조)' if hi else ''), xs[i], y0, ws[i], h, T['hi'] if hi else T['card']),
                      label(nid(), xs[i] + 2.2, y0 + 2.2, 4, 1.4, f'0{i + 1}', 11, T['hi_faint'] if hi else T['faint']),
                      placeholder(nid(), f'카드 {i + 1} 제목', 'body', 11 + i, xs[i] + 2.2, y0 + 8.4, ws[i] - 4.4, 3.6, 19,
                                  T['hi_fg'] if hi else fg, True, anchor='b', prompt='카드 제목'),
                      placeholder(nid(), f'카드 {i + 1} 내용', 'body', 21 + i, xs[i] + 2.2, y0 + 12.8, ws[i] - 4.4, 11, 15,
                                  T['hi_sub'] if hi else sub, lnspc=1.3, prompt='내용(15 pt)')]
    elif key == '표':
        items += [meta()] + headline() + [
            card(nid(), '유리 카드(표)', 5, 22.5, 90, 26, T['card']),
            placeholder(nid(), '표', 'tbl', 2, 7.4, 24.4, 85.2, 22.4, 15, fg, prompt='표 삽입')]
    elif key == '숫자 강조':
        items += [meta()] + headline(with_sub=False)
        x0, y0, h, gap = 5, 17.2, 31.2, 1.4
        cw = (90 - 2 * gap) / 3
        for i in range(3):
            x = x0 + i * (cw + gap)
            items += [card(nid(), f'지표 카드 {i + 1}', x, y0, cw, h, T['card']),
                      placeholder(nid(), f'지표 {i + 1} 이름', 'body', 11 + i, x + 2.2, y0 + 2.2, cw - 4.4, 2, 14, fg, True, prompt='지표 이름'),
                      placeholder(nid(), f'지표 {i + 1} 값', 'body', 21 + i, x + 2.2, y0 + 5.4, cw - 4.4, 10.5, 80,
                                  ORANGE if i == 0 else fg, spc=-300, prompt='00'),
                      hline(nid(), x + 2.2, y0 + h - 7, cw - 4.4, *T['line']),
                      placeholder(nid(), f'지표 {i + 1} 기준', 'body', 31 + i, x + 2.2, y0 + h - 6, cw - 4.4, 4, 12, mut, lnspc=1.25,
                                  prompt='기준·단위·기준일')]
    elif key == '타임라인':
        items += [meta()] + headline()
        items.append(card(nid(), '유리 카드(일정)', 5, 22.5, 90, 26, T['card']))
        x0, gap = 7.6, 1.6
        cw = (84.8 - 3 * gap) / 4
        items.append(hline(nid(), x0, 29.6, 84.8, *T['track'], weight=.1, name='일정 축'))
        for i in range(4):
            x = x0 + i * (cw + gap)
            items += [dot(nid(), x + .5, 29.6, 1.0, ORANGE if i == 0 else T['faint'], name=f'단계 {i + 1} 점'),
                      placeholder(nid(), f'단계 {i + 1} 시점', 'body', 11 + i, x, 25, cw, 2, 13, ORANGE, True, prompt='1Q'),
                      placeholder(nid(), f'단계 {i + 1} 제목', 'body', 21 + i, x, 32, cw, 3, 18, fg, True, prompt='단계 제목'),
                      placeholder(nid(), f'단계 {i + 1} 내용', 'body', 31 + i, x, 36, cw, 10.5, 15, sub, lnspc=1.3, prompt='내용(15 pt)')]
    elif key == '2단 비교':
        items += [meta()] + headline()
        w = (90 - 1.4) / 2
        for i in range(2):
            x = 5 + i * (w + 1.4)
            items += [card(nid(), f'비교 카드 {i + 1}', x, 22.5, w, 26, T['card']),
                      placeholder(nid(), f'비교 {i + 1} 제목', 'body', 11 + i, x + 2.4, 24.8, w - 4.8, 3, 18,
                                  ORANGE if i == 1 else fg, True, prompt='비교 대상'),
                      hline(nid(), x + 2.4, 28.6, w - 4.8, *T['line']),
                      placeholder(nid(), f'비교 {i + 1} 내용', 'body', 21 + i, x + 2.4, 30, w - 4.8, 16.5, 16, fg, lnspc=1.3,
                                  bullet='•', para_after=6, prompt='항목(16 pt)')]
    elif key == '이미지+텍스트':
        items += [meta()] + headline() + [
            placeholder(nid(), '그림', 'pic', 2, 5, 22.5, 52, 26, 14, mut, prompt='그림 삽입', geom='roundRect'),
            card(nid(), '유리 카드(설명)', 58.4, 22.5, 36.6, 26, T['card']),
            placeholder(nid(), '설명 제목', 'body', 11, 60.8, 24.8, 31.8, 3, 18, fg, True, prompt='그림 설명 제목'),
            placeholder(nid(), '설명', 'body', 21, 60.8, 29, 31.8, 17.5, 15, sub, lnspc=1.35, bullet='•', para_after=6,
                        prompt='설명(15 pt)')]
    elif key == '요청 사항·마무리':
        items += [meta()] + headline(with_sub=False)
        w = (90 - 1.4) / 2
        for i, (hd, idx) in enumerate([('요청 사항', 11), ('향후 일정', 12)]):
            x = 5 + i * (w + 1.4)
            items += [card(nid(), f'{hd} 카드', x, 17.2, w, 31.2, T['card']),
                      placeholder(nid(), f'{hd} 제목', 'body', idx, x + 2.4, 19.6, w - 4.8, 2.6, 15, fg, True, prompt=hd),
                      hline(nid(), x + 2.4, 22.8, w - 4.8, *T['rule'], weight=.1),
                      placeholder(nid(), f'{hd} 내용', 'body', idx + 10, x + 2.4, 24.4, w - 4.8, 22, 17, fg, lnspc=1.3,
                                  para_after=10, prompt='항목(17 pt)')]
    if key not in ('표지', '섹션 구분', '보고 순서'):
        items.append(slide_number(nid(), mut))
    for x in items:
        tree.append(etree.fromstring(x))


# ---------------------------------------------------------------- 견본 내용
def runs(p, parts):
    for t, kw in parts:
        r = p.add_run()
        r.text = t
        if 'b' in kw:
            r.font.bold = kw['b']
        if 'c' in kw:
            r.font.color.rgb = RGBColor.from_string(kw['c'])
        if 'sz' in kw:
            r.font.size = Pt(kw['sz'])
        if 'spc' in kw:
            r.font._rPr.set('spc', str(kw['spc']))


def lines(ph, items):
    tf = ph.text_frame
    first = True
    for it in items:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        if isinstance(it, str):
            p.text = it
        else:
            runs(p, it)


def fill_sample(slide, key, theme, image_path):
    T = THEMES[theme]
    ph = {p.placeholder_format.idx: p for p in slide.placeholders}
    if 40 in ph:
        ph[40].text_frame.text = {'본문': '2026 주요 성과', '본문+카드 3': '2026 주요 성과', '표': '씨젠 과제 현황',
                                  '숫자 강조': '핵심 지표', '타임라인': '2027 일정', '2단 비교': '방식 비교',
                                  '이미지+텍스트': '장비 구성', '요청 사항·마무리': '요청 사항 및 향후 일정'}[key]
    if key == '표지':
        ph[1].text_frame.text = '씨젠 회장님 보고'
        lines(ph[0], ['2026년 성과 및', '2027년 사업계획'])
        runs(ph[2].text_frame.paragraphs[0], [('단디메카', {'b': True}), ('   국형주 이사 · CTO', {'c': T['mut']}),
                                              ('      2026. 12.', {'c': T['mut']})])
    elif key == '보고 순서':
        ph[0].text_frame.text = '보고 순서'
        ph[1].text_frame.text = '2026년 1~12월 실적 기준\n2026. 12. 작성'
        lines(ph[2], [[('01   ', {'c': ORANGE}), ('2026 주요 성과', {'b': True})], [('02   ', {'c': T['faint']}), ('씨젠 과제 현황', {'c': T['sub']})],
                      [('03   ', {'c': T['faint']}), ('핵심 지표', {'c': T['sub']})], [('04   ', {'c': T['faint']}), ('요청 사항 및 향후 일정', {'c': T['sub']})]])
    elif key == '섹션 구분':
        ph[1].text_frame.text = '01'
        ph[0].text_frame.text = '2026 주요 성과'
        ph[2].text_frame.text = '검증에서 납품까지, 올해 마친 일을 보고드립니다.'
    elif key == '본문':
        runs(ph[0].text_frame.paragraphs[0], [('씨젠 Prep 2set은 ', {}), ('LIOS 연동까지', {'c': ORANGE}), (' 마쳤습니다.', {})])
        ph[1].text_frame.text = '제작·검수·반입·연동을 한 해에 모두 끝냈습니다.'
        lines(ph[2], ['FAT 승인: 2set 동시 검수 통과', '재단 반입: 현장 설치와 시운전 완료', 'LIOS 연동: 상위 정보시스템과 데이터 연결 확인'])
    elif key == '본문+카드 3':
        runs(ph[0].text_frame.paragraphs[0], [('씨젠 Prep 2set은 FAT 승인부터 ', {}), ('LIOS 연동까지', {'c': ORANGE}), (' 마쳤습니다.', {})])
        ph[1].text_frame.text = '요소기술 검증과 대외 납품으로 자동화 역량을 넓혔습니다.'
        for i, t in enumerate(['씨젠 Prep 2set', '요소기술 2건', '대외 납품']):
            ph[11 + i].text_frame.text = t
        lines(ph[21], ['제작부터 상위 시스템 연동까지 완료',
                       [('FAT 승인 — 재단 반입 — ', {'sz': 12}), ('LIOS 연동', {'sz': 12, 'c': ORANGE, 'b': True})]])
        runs(ph[22].text_frame.paragraphs[0], [('400건 비교 검증', {'b': True, 'c': T['fg']}), ('으로 일치율 ', {}), ('99.9%', {'b': True, 'c': ORANGE}), (' 확인', {})])
        runs(ph[23].text_frame.paragraphs[0], [('포스코 SDL', {'b': True, 'c': T['fg']}), ('과 ', {}), ('삼성 세라믹', {'b': True, 'c': T['fg']}), ('에 납품', {})])
    elif key == '표':
        ph[0].text_frame.text = '씨젠 과제 4건 모두 다음 단계가 정해져 있습니다.'
        ph[1].text_frame.text = '26CA는 연동을 마쳤고, 나머지 3건은 2027년에 이어 갑니다.'
        data = [['과제', '범위', '현재', '다음 단계'], ['26CA', 'Prep 자동화 장비 2set', 'LIOS 연동 완료', '운영 안정화'],
                ['26SA', '요소기술 A 검증', '400건 비교 완료', '장비 적용 설계'], ['26SB', '요소기술 B 검증', '일치율 99.9%', '표준 공정화'],
                ['TASS', '시험 자동화 시스템', '사양 협의', '2027년 착수']]
        gf = ph[2].insert_table(len(data), 4)
        tb = gf.table
        for r, row in enumerate(data):
            for c, v in enumerate(row):
                tb.cell(r, c).text = v
        widths = [.14, .34, .26, .26]
        for c, w in enumerate(widths):
            tb.columns[c].width = int(E(85.2) * w)
        style_table(tb, theme)
        for r in range(1, len(data)):
            for run in tb.cell(r, 2).text_frame.paragraphs[0].runs:
                run.font.bold = True
                run.font.color.rgb = RGBColor.from_string(ORANGE if r == 1 else T['fg'])
    elif key == '숫자 강조':
        runs(ph[0].text_frame.paragraphs[0], [('검증 일치율 ', {}), ('99.9%', {'c': ORANGE}), (', 2027년 대외 파이프라인 11건입니다.', {})])
        data = [('요소기술 결과 일치율', '99.9', '%', '수작업 대비 400건 비교 검증\n2026년 기준'),
                ('씨젠 Prep 장비', '2', 'set', 'FAT 승인 · 재단 반입 · LIOS 연동 완료\n2026년 12월 기준'),
                ('2027 대외 파이프라인', '11', '건', '제약 · 소재 · 연구소\n2026년 12월 기준')]
        for i, (k, v, u, b) in enumerate(data):
            ph[11 + i].text_frame.text = k
            runs(ph[21 + i].text_frame.paragraphs[0], [(v, {}), ('  ' + u, {'sz': 20, 'b': True, 'spc': 0})])
            lines(ph[31 + i], b.split('\n'))
    elif key == '타임라인':
        ph[0].text_frame.text = '2027년 일정은 분기마다 한 단계씩 진행합니다.'
        ph[1].text_frame.text = '씨젠 과제 3건과 TASS 착수를 순서대로 묶었습니다(일정 문구는 예시).'
        steps = [('1Q', '운영 안정화', '26CA LIOS 연동 운영 점검'), ('2Q', '장비 적용 설계', '26SA 요소기술을 장비에 반영'),
                 ('3Q', '표준 공정화', '26SB 시험 절차 표준화'), ('4Q', 'TASS 착수', '사양 확정 후 제작 시작')]
        for i, (w, t, d) in enumerate(steps):
            ph[11 + i].text_frame.text = w
            ph[21 + i].text_frame.text = t
            ph[31 + i].text_frame.text = d
    elif key == '2단 비교':
        ph[0].text_frame.text = '자동 분주 방식이 수작업보다 편차가 작습니다.'
        ph[1].text_frame.text = '같은 시료 400건을 두 방식으로 처리해 비교했습니다(예시).'
        ph[11].text_frame.text = '수작업'
        ph[12].text_frame.text = '자동 분주'
        lines(ph[21], ['작업자마다 분주량 편차', '하루 처리량 한정', '기록은 수기 입력'])
        lines(ph[22], ['결과 일치율 99.9%', '24시간 연속 운전', 'LIOS로 결과 자동 전송'])
    elif key == '이미지+텍스트':
        ph[0].text_frame.text = 'Prep 장비는 세 구역으로 나뉩니다.'
        ph[1].text_frame.text = '시료 투입 → 전처리 → 결과 전송 순서로 움직입니다(그림은 자리 표시용).'
        ph[2].insert_picture(str(image_path))
        ph[11].text_frame.text = '구역별 역할'
        lines(ph[21], ['투입부: 시료 랙 인식', '전처리부: 분주·혼합', '전송부: LIOS로 결과 전송'])
    elif key == '요청 사항·마무리':
        ph[0].text_frame.text = '2건의 결정을 요청드리며, 2027년 일정은 다음과 같습니다.'
        ph[11].text_frame.text = '요청 드릴 사항'
        ph[12].text_frame.text = '향후 일정 (2027년)'
        lines(ph[21], [[('1  ', {'c': ORANGE}), ('26SB 표준 공정화 범위 확정', {'b': True})],
                       [('2  ', {'c': ORANGE}), ('TASS 2027년 착수 시점 협의', {'b': True})]])
        lines(ph[22], [[('1Q   ', {'b': True}), ('26CA 운영 안정화', {})], [('2Q   ', {'b': True}), ('26SA 장비 적용 설계', {})],
                       [('3Q   ', {'b': True}), ('TASS 착수', {})]])


def sample_image(path, theme):
    """이미지+텍스트 견본용 중립 그림(실제 사진으로 바꿔 쓴다)."""
    from PIL import Image, ImageDraw, ImageFilter
    w, h = 1600, 800
    base = (60, 56, 52) if theme == 'dark' else (214, 208, 201)
    im = Image.new('RGB', (w, h), base)
    d = ImageDraw.Draw(im)
    for i, c in enumerate([(150, 140, 130), (120, 112, 104), (235, 79, 27)]):
        d.rounded_rectangle((160 + i * 460, 220, 520 + i * 460, 600), 40, outline=c, width=10)
    im = im.filter(ImageFilter.GaussianBlur(1))
    im.save(path)


def main():
    ap = argparse.ArgumentParser(description='Lumen 테마 원본(테마 1개) 생성')
    ap.add_argument('--theme', choices=['light', 'dark'], required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    prs = Presentation()
    prs.slide_width, prs.slide_height = E(SLIDE_W), E(SLIDE_H)
    setup_master(prs, a.theme)
    layouts = list(prs.slide_layouts)
    assert len(layouts) == len(ORDER) == 11
    for lay, key in zip(layouts, ORDER):
        build_layout(lay, key, a.theme)
    img = Path(a.out).with_suffix('.sample.png')
    sample_image(img, a.theme)
    for lay, key in zip(prs.slide_layouts, ORDER):
        s = prs.slides.add_slide(lay)
        fill_sample(s, key, a.theme, img)
    prs.save(a.out)
    img.unlink(missing_ok=True)
    print('saved', a.out)


if __name__ == '__main__':
    main()
