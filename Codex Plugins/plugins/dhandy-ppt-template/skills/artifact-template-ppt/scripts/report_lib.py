# -*- coding: utf-8 -*-
"""보고용(주간보고) 틀 공용 도구: 레이아웃, 표, 간트, 차트, 증빙 자리.

좌표는 슬라이드 폭의 1/100(=1cqw, 121920 EMU). 16:9에서 1cqw = 9.6 pt = 3.39 mm.
격자: 좌우 4~96을 12칸(칸 5.83, 사이 2)으로 나눈다. 표의 열과 아래 표의 시작선을 C[1]~C[12]에 맞춘다.
세로: 본문은 9.2에서 시작해 51.0에서 끝난다.
글자: 제목 21 / 핵심 숫자 14 / 핵심 한 줄·표 제목 12 / 표·차트 10.5 / 보조 9 pt(이보다 작게 쓰지 않는다).
"""
import datetime
import io
import re
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION, XL_MARKER_STYLE, XL_TICK_MARK
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.oxml.ns import qn
from pptx.util import Pt

from lumen_lib import E, FONT, FONT_XML, NS, clr, hline

ASSETS = Path(__file__).resolve().parent.parent / 'assets' / 'report'
ORANGE, INK, GR, DARK, PLAN, TINT, RULE, HEADC, HEADF = 'EB4F1B', '0F0E0E', '6F6F6F', '3D3D3D', 'D3CEC7', 'DFDBD4', 'D9D5CF', '5C5C5C', 'EFEDEA'
# 상태 색. 색만으로 구분하지 않고 글자를 함께 쓴다. 회사 주황은 상태에 쓰지 않는다.
ST = {'정상': '2E7D5B', '주의': 'C99A06', '지연': 'B8322C', '완료': '6F6F6F', '예정': '8A8782'}
LATE = ST['주의']
X0, X1, TOP, BOT = 4, 96, 9.2, 51.0
C = [None] + [round(4 + k * (92 - 22) / 12 + k * 2, 3) for k in range(12)]
HD, TH, GAP = 1.95, 2.352, 1.9          # 표 제목→표, 머리행 높이, 묶음 사이
MM = 100 / 338.667                      # 1 mm
LOGO_H = 2.2                            # 바닥글 로고 높이(mm). 정해진 크기이므로 바꾸지 않는다
MIN_R = 1.46                            # 한 줄 행의 최소 높이
A = 'http://schemas.openxmlformats.org/drawingml/2006/main'


def rgb(h):
    return RGBColor.from_string(h)


def day(s):
    return s if isinstance(s, datetime.date) else datetime.date.fromisoformat(s)


def monday(d):
    d = day(d)
    return d - datetime.timedelta(days=d.weekday())


def md(d):
    d = day(d)
    return f'{d.month}. {d.day}.'


def weeks_between(a, b):
    """a가 든 주부터 b가 든 주까지의 주 수(양 끝 포함)."""
    return (monday(b) - monday(a)).days // 7 + 1


def progress(task, now):
    """계획 진행률과 막대 칸 수. 계획 % = 이번 주까지 지난 주 수 ÷ 전체 주 수(이번 주 포함)."""
    n = weeks_between(task['start'], task['end'])
    past = max(0, min(n, weeks_between(task['start'], now))) if monday(now) >= monday(task['start']) else 0
    plan = round(past / n * 100)
    act = task.get('actual') or 0
    fill = min(n, int(act / 100 * n + .5))
    if act and act < 100 and fill == n:
        fill = n - 1
    return dict(n=n, past=past, plan=plan, actual=act, fill=fill, late=max(0, past - fill) if act < plan else 0)


def diff_text(plan, act):
    v = act - plan
    return f'▼{-v}%p' if v < 0 else (f'▲{v}%p' if v > 0 else '0')


# ======================================================================= 레이아웃
def _ph(sid, name, ptype, idx, x, y, w, h, pt, color, bold=False, prompt=None, lnspc=None, algn='l', lvl2=False):
    t = f' type="{ptype}"' if ptype else ''
    ls = f'<a:lnSpc><a:spcPct val="{int(lnspc * 100000)}"/></a:lnSpc>' if lnspc else ''
    prompts = prompt if isinstance(prompt, list) else [prompt or name]
    if ptype == 'sldNum':
        para = '<a:p><a:fld id="{7D1C2A11-4E5B-4C3D-9A1E-2B3C4D5E6F70}" type="slidenum"><a:rPr lang="ko-KR"/><a:t>‹#›</a:t></a:fld></a:p>'
    else:
        para = ''.join(f'<a:p><a:pPr lvl="{i}"/><a:r><a:rPr lang="ko-KR"/><a:t>{q}</a:t></a:r></a:p>' for i, q in enumerate(prompts))

    def lv(k, p, c, b):
        return (f'<a:lvl{k}pPr marL="0" indent="0" algn="{algn}">{ls}<a:spcBef><a:spcPts val="0"/></a:spcBef><a:buNone/>'
                f'<a:defRPr sz="{int(p * 100)}" b="{int(b)}"><a:solidFill>{clr(c)}</a:solidFill>{FONT_XML}</a:defRPr></a:lvl{k}pPr>')
    styles = lv(1, pt, color, bold) + (lv(2, 9, GR, False) if lvl2 else '')
    return f'''<p:sp {NS}><p:nvSpPr><p:cNvPr id="{sid}" name="{name}"/><p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr><p:nvPr><p:ph{t} idx="{idx}"/></p:nvPr></p:nvSpPr>
<p:spPr><a:xfrm><a:off x="{E(x)}" y="{E(y)}"/><a:ext cx="{E(w)}" cy="{E(h)}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr>
<p:txBody><a:bodyPr lIns="0" tIns="0" rIns="0" bIns="0" anchor="t" wrap="square"><a:noAutofit/></a:bodyPr><a:lstStyle>{styles}</a:lstStyle>{para}</p:txBody></p:sp>'''


def _rect(sid, x, y, w, h, fill, name):
    return f'''<p:sp {NS}><p:nvSpPr><p:cNvPr id="{sid}" name="{name}"/><p:cNvSpPr/><p:nvPr userDrawn="1"/></p:nvSpPr>
<p:spPr><a:xfrm><a:off x="{E(x)}" y="{E(y)}"/><a:ext cx="{E(w)}" cy="{E(h)}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:solidFill>{clr(fill)}</a:solidFill><a:ln><a:noFill/></a:ln></p:spPr>
<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:endParaRPr lang="ko-KR"/></a:p></p:txBody></p:sp>'''


def _label(sid, x, y, w, h, text, pt, color, bold, name):
    return f'''<p:sp {NS}><p:nvSpPr><p:cNvPr id="{sid}" name="{name}"/><p:cNvSpPr txBox="1"/><p:nvPr userDrawn="1"/></p:nvSpPr>
<p:spPr><a:xfrm><a:off x="{E(x)}" y="{E(y)}"/><a:ext cx="{E(w)}" cy="{E(h)}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr>
<p:txBody><a:bodyPr wrap="square" lIns="0" tIns="0" rIns="0" bIns="0"/><a:lstStyle/><a:p><a:r><a:rPr lang="ko-KR" sz="{int(pt * 100)}" b="{int(bold)}"><a:solidFill>{clr(color)}</a:solidFill>{FONT_XML}</a:rPr><a:t>{text}</a:t></a:r></a:p></p:txBody></p:sp>'''


def _wordmark(sid, right, mid):
    """바닥글 로고: 공식 CI 원본(AI)의 경로를 옮긴 도형. 그림이 아니어서 PDF에서도 흐려지지 않는다."""
    svg = (ASSETS / 'brand' / 'wordmark-en.svg').read_text(encoding='utf-8')
    vw, vh = re.search(r'viewBox="0 0 (\d+) (\d+)"', svg).groups()
    out = []
    for cmd, args in re.findall(r'([MLC])([^MLC"]+)', re.search(r' d="([^"]+)"', svg).group(1)):
        pts = ''.join('<a:pt x="{}" y="{}"/>'.format(*p.split(',')) for p in args.split())
        if cmd == 'M' and out:
            out.append('<a:close/>')
        tag = {'M': 'moveTo', 'L': 'lnTo', 'C': 'cubicBezTo'}[cmd]
        out.append(f'<a:{tag}>{pts}</a:{tag}>')
    h = LOGO_H * MM
    w = h * int(vw) / int(vh)
    return f'''<p:sp {NS}><p:nvSpPr><p:cNvPr id="{sid}" name="로고(영문 가로형, 높이 2.2 mm 고정)" descr="DHANDY MECHA"/><p:cNvSpPr><a:spLocks noChangeAspect="1"/></p:cNvSpPr><p:nvPr userDrawn="1"/></p:nvSpPr>
<p:spPr><a:xfrm><a:off x="{E(right - w)}" y="{E(mid - h / 2)}"/><a:ext cx="{E(w)}" cy="{E(h)}"/></a:xfrm>
<a:custGeom><a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst/><a:rect l="0" t="0" r="r" b="b"/><a:pathLst><a:path w="{vw}" h="{vh}">{''.join(out)}<a:close/></a:path></a:pathLst></a:custGeom>
<a:solidFill>{clr(INK)}</a:solidFill><a:ln><a:noFill/></a:ln></p:spPr>
<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:endParaRPr lang="ko-KR"/></a:p></p:txBody></p:sp>'''


CAP = ['증빙 번호와 보여 주는 것 한 줄', '찍은 날 / 장소·장비 / 확인한 사람']
CAP_H = 3.1
# 증빙 자리: (idx, x, y, w, h). 사진은 그림 개체 틀(pic), 시험 자료는 무엇이든 들어가는 개체 틀(obj)
SLOTS = {
    '본문+증빙': [('pic', 30, C[9], TOP, X1 - C[9], 15.2), ('pic', 31, C[9], TOP + 15.2 + .6 + CAP_H + 1.4, X1 - C[9], 15.2)],
    '증빙 전후': [('pic', 30, X0, TOP, 45, 24.4), ('pic', 31, C[7], TOP, 45, 24.4)],
    '증빙 4장': [('pic', 30 + i, (X0, C[7])[i % 2], TOP + (i // 2) * 21.2, 45, 16.6) for i in range(4)],
    '증빙 6장': [('pic', 30 + i, C[1 + 4 * (i % 3)], TOP + (i // 3) * 21.2, 29.33, 16.6) for i in range(6)],
    '시험 증빙': [('pic', 30, C[7], TOP, 21.5, 16.4), (None, 31, C[10], TOP, 21.5, 16.4), (None, 32, C[7], TOP + 16.4 + .6 + CAP_H + 1.2, 45, 0)],
    '사안 설명': [('pic', 30, C[7], 0, 21.5, 0)],
}
SLOTS['시험 증빙'][2] = (None, 32, C[7], 30.5, 45, BOT - CAP_H - .6 - 30.5)
SLOTS['사안 설명'] = [('pic', 30, C[7] + 1.5, 24.4, 19.6, 11.4)]
LAYOUTS = ['표지', '본문', '구분', '본문+증빙', '증빙 전후', '증빙 4장', '증빙 6장', '시험 증빙', '사안 설명', '작성 안내']


def _bg(el, color):
    c = el.find(qn('p:cSld'))
    old = c.find(qn('p:bg'))
    if old is not None:
        c.remove(old)
    c.insert(0, etree.fromstring(f'<p:bg {NS}><p:bgPr><a:solidFill>{clr(color)}</a:solidFill><a:effectLst/></p:bgPr></p:bg>'))


def _theme(prs):
    part = prs.slide_master.part.part_related_by(RT.THEME)
    root = etree.fromstring(part.blob)
    q = '{%s}' % A
    root.set('name', '단디메카 보고용')
    te = root.find(f'{q}themeElements')
    cs = te.find(f'{q}clrScheme')
    cs.set('name', '단디메카 보고용')
    for k, v in dict(dk1=INK, lt1='FFFFFF', dk2='1A1817', lt2='F4F2EF', accent1=ORANGE, accent2=ST['정상'], accent3=ST['주의'], accent4=ST['지연'],
                     accent5=DARK, accent6=PLAN, hlink=ORANGE, folHlink='9F3300').items():
        el = cs.find(f'{q}{k}')
        for ch in list(el):
            el.remove(ch)
        etree.SubElement(el, f'{q}srgbClr').set('val', v)
    fs = te.find(f'{q}fontScheme')
    fs.set('name', FONT)
    for tag in ('majorFont', 'minorFont'):
        f = fs.find(f'{q}{tag}')
        for ch in list(f):
            f.remove(ch)
        for t in ('latin', 'ea', 'cs'):
            etree.SubElement(f, f'{q}{t}').set('typeface', FONT)
        h = etree.SubElement(f, f'{q}font')
        h.set('script', 'Hang')
        h.set('typeface', FONT)
    part._blob = etree.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True)


def build_layouts(prs):
    _bg(prs.slide_master._element, 'FFFFFF')
    _theme(prs)
    out = {}
    lays = list(prs.slide_layouts)
    mt = prs.slide_master.shapes._spTree
    for el in list(mt)[2:]:
        if el.find('.//' + qn('p:ph')) is None:
            mt.remove(el)
    mt.insert(2, etree.fromstring(_wordmark(301, X1, 53.77)))      # 본문은 흰 바탕. 장식 없이 바닥글 로고만 둔다
    for lay, nm in zip(lays, LAYOUTS):
        lay.name = nm
        lay._element.attrib.pop('type', None)
        out[nm] = lay
        tree = lay.shapes._spTree
        for el in list(tree)[2:]:
            tree.remove(el)
        _bg(lay._element, 'FFFFFF')
        n = [200]

        def nid():
            n[0] += 1
            return n[0]
        own = nm in ('표지', '구분')            # 표지와 구분 장은 자기 로고를 갖고, 나머지는 마스터의 로고를 쓴다
        lay._element.set('showMasterSp', '0' if own else '1')
        it = [_rect(nid(), X0, 16.4, 5.833, .5, ORANGE, '표지 표시')] if nm == '표지' else []
        if nm == '표지':
            _, rid = lay.part.get_or_add_image_part(str(ASSETS / 'brand' / 'symbol-en.png'))
            h = 15 * MM
            it += [f'''<p:pic {NS}><p:nvPicPr><p:cNvPr id="{nid()}" name="로고(영문, 심볼 포함)" descr="DHANDY MECHA"/><p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr userDrawn="1"/></p:nvPicPr>
<p:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></p:blipFill><p:spPr><a:xfrm><a:off x="{E(X0)}" y="{E(4)}"/><a:ext cx="{E(h * 2176 / 473)}" cy="{E(h)}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>''',
                   _ph(nid(), '보고처', 'body', 1, X0, 18.6, 60, 2.2, 13, GR, prompt='OO(고객사) 귀중'),
                   _ph(nid(), '제목', 'ctrTitle', 0, X0, 21.3, 80, 9, 32, INK, True, lnspc=1.1, prompt='프로젝트명 주간보고'),
                   hline(nid(), X0, 45.4, X1 - X0, INK, 1.0, .07), _ph(nid(), '주차·기간', 'body', 2, X0, 47.0, 44, 4, 13, INK, lnspc=1.3, prompt='2026년 00주차'),
                   _ph(nid(), '작성', 'body', 3, C[7], 47.0, 36, 4, 13, GR, lnspc=1.3, prompt='작성 부서 · 담당')]
        elif nm == '구분':
            it += [_ph(nid(), '구분 번호', 'body', 1, X0, 18, 40, 3, 14, GR, True, prompt='부록'), _ph(nid(), '제목', 'title', 0, X0, 21.5, 80, 6, 28, INK, True, prompt='구분 제목'),
                   _ph(nid(), '설명', 'body', 2, X0, 28.6, 70, 8, 13, GR, lnspc=1.4, prompt='이 묶음의 쓰임')]
        else:
            it += [_ph(nid(), '제목', 'title', 0, X0, 2.2, X1 - X0, 3, 21, INK, True, prompt='짧은 명사형 제목(20자 안)'),
                   _ph(nid(), '핵심 한 줄', 'body', 1, X0, 5.5, X1 - X0, 2, 12, '555555', prompt='제목을 받치는 수치와 사실 한 줄(60자 안)'),
                   hline(nid(), X0, 8.0, X1 - X0, INK, 1.0, .08, name='제목 아래 선')]
            if nm == '작성 안내':
                it += [_label(nid(), X0, .5, 80, 1.3, '작성 안내 · 보고에 넣지 않는 장(슬라이드 쇼에서 숨김). 보고 파일에서는 지운다.', 9, GR, True, '작성 안내 표시')]
            for i, (tp, idx, x, y, w, h) in enumerate(SLOTS.get(nm, [])):
                it += [_ph(nid(), f'증빙 {i + 1} ' + ('그림' if tp == 'pic' else '자료'), tp, idx, x, y, w, h, 10.5, GR,
                           prompt='사진을 끌어 놓거나 가운데 단추로 넣기' if tp == 'pic' else '그림·차트·표 넣기')]
                if nm != '사안 설명':
                    it += [_ph(nid(), f'증빙 {i + 1} 설명', 'body', idx + 10, x, y + h + .6, w, CAP_H, 10.5, INK, prompt=CAP, lvl2=True)]
                else:
                    it += [_ph(nid(), f'증빙 {i + 1} 설명', 'body', idx + 10, x, y + h + .4, w, CAP_H, 10.5, INK, prompt=CAP, lvl2=True)]
        if nm != '표지':
            it += ([_wordmark(nid(), X1, 53.77)] if own else []) + [_ph(nid(), '쪽 번호', 'sldNum', 12, X0, 53.2, 3, 1.3, 9, INK, True),
                   _ph(nid(), '바닥글', 'ftr', 11, X0 + 2.6, 53.2, 60, 1.3, 9, GR, prompt='단디메카 · 프로젝트명 · 주간보고 00주차')]
        for x in it:
            tree.append(etree.fromstring(x))
    for lay in lays[len(LAYOUTS):]:
        prs.slide_layouts.remove(lay)
    return out


# ======================================================================= 도구
AX_ORDER = ['c:axId', 'c:scaling', 'c:delete', 'c:axPos', 'c:majorGridlines', 'c:minorGridlines', 'c:title', 'c:numFmt', 'c:majorTickMark', 'c:minorTickMark',
            'c:tickLblPos', 'c:spPr', 'c:txPr', 'c:crossAx', 'c:crosses', 'c:crossesAt', 'c:crossBetween', 'c:auto', 'c:lblAlgn', 'c:lblOffset', 'c:tickLblSkip',
            'c:tickMarkSkip', 'c:majorUnit', 'c:minorUnit', 'c:dispUnits', 'c:noMultiLvlLbl', 'c:extLst']


def axis_child(ax, tag, val):
    """축 요소를 스키마 순서대로 넣는다(순서가 틀리면 PowerPoint가 복구를 요구한다)."""
    el = ax.find(qn(tag))
    if el is None:
        el = etree.Element(qn(tag))
        after = None
        for ch in ax:
            nm = 'c:' + ch.tag.split('}')[1]
            if nm in AX_ORDER and AX_ORDER.index(nm) < AX_ORDER.index(tag):
                after = ch
        ax.insert(0, el) if after is None else after.addnext(el)
    el.set('val', val)


def fontify(run):
    rPr = run._r.get_or_add_rPr()
    if rPr.find(qn('a:latin')) is None:
        run.font.name = FONT
    for tag in ('ea', 'cs'):
        el = rPr.find(qn(f'a:{tag}'))
        if el is None:
            el = etree.SubElement(rPr, qn(f'a:{tag}'))
        el.set('typeface', FONT)


def border(cell, side, w, col):
    tcPr = cell._tc.get_or_add_tcPr()
    old = tcPr.find(qn(f'a:{side}'))
    body = f'<a:solidFill>{clr(col)}</a:solidFill>' if col else '<a:noFill/>'
    old.addprevious(etree.fromstring(f'<a:{side} {NS} w="{E(w)}">{body}</a:{side}>'))
    tcPr.remove(old)


def cell_fill(cell, col):
    """칸 바탕. None=없음, 'hatch'=만회 계획 빗금, 그 밖은 색 번호."""
    tcPr = cell._tc.get_or_add_tcPr()
    for tag in ('noFill', 'solidFill', 'pattFill'):
        for el in tcPr.findall(qn(f'a:{tag}')):
            tcPr.remove(el)
    x = ('<a:noFill/>' if col is None else f'<a:pattFill prst="wdUpDiag"><a:fgClr>{clr(DARK)}</a:fgClr><a:bgClr>{clr("FFFFFF")}</a:bgClr></a:pattFill>' if col == 'hatch'
         else f'<a:solidFill>{clr(col)}</a:solidFill>')
    tcPr.append(etree.fromstring(f'<x {NS}>{x}</x>')[0])


class Deck:
    def __init__(self, footer):
        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = E(100), E(56.25)
        self.L = build_layouts(self.prs)
        self.footer = footer
        self.warn = []

    # ----------------------------------------------------------- 쪽과 글
    def add(self, layout, title=None, sub=None, hidden=False):
        s = self.prs.slides.add_slide(self.L[layout])
        phs = {p.placeholder_format.idx: p for p in s.placeholders}
        if title is not None:
            self.rich(phs[0].text_frame, title)
        if sub is not None and 1 in phs:
            self.rich(phs[1].text_frame, sub)
        if layout != '표지':
            for idx, tp, nm in ((12, 'sldNum', '쪽 번호'), (11, 'ftr', '바닥글')):
                run = ('<a:fld id="{7D1C2A11-4E5B-4C3D-9A1E-2B3C4D5E6F70}" type="slidenum"><a:rPr lang="ko-KR"/><a:t>‹#›</a:t></a:fld>' if idx == 12
                       else f'<a:r><a:rPr lang="ko-KR"/><a:t>{esc(self.footer)}</a:t></a:r>')
                s.shapes._spTree.append(etree.fromstring(
                    f'<p:sp {NS}><p:nvSpPr><p:cNvPr id="{900 + idx}" name="{nm}"/><p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr><p:nvPr><p:ph type="{tp}" idx="{idx}"/></p:nvPr></p:nvSpPr>'
                    f'<p:spPr/><p:txBody><a:bodyPr/><a:lstStyle/><a:p>{run}</a:p></p:txBody></p:sp>'))
        if hidden:
            s._element.set('show', '0')
        return s

    def rich(self, tf, text, pt=None, color=None, bold=None, algn=None):
        """글: **굵게**, {{주황}} 표기. 줄바꿈은 \\n 또는 목록."""
        lines = text if isinstance(text, list) else str(text).split('\n')
        tf.clear()
        for i, ln in enumerate(lines):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            if algn is not None:
                p.alignment = algn
            for part in re.split(r'(\*\*.+?\*\*|\{\{.+?\}\})', ln):
                if not part:
                    continue
                r = p.add_run()
                mark = part[:2] if part[:2] in ('**', '{{') else ''
                r.text = part[2:-2] if mark else part
                if pt:
                    r.font.size = Pt(pt)
                if mark:
                    r.font.bold = True
                elif bold is not None:
                    r.font.bold = bold
                if mark == '{{':
                    r.font.color.rgb = rgb(ORANGE)
                elif color:
                    r.font.color.rgb = rgb(color)
                fontify(r)

    def text(self, s, x, y, w, h, text, pt=10.5, color=INK, bold=False, algn=PP_ALIGN.LEFT, name=None):
        tb = s.shapes.add_textbox(E(x), E(y), E(w), E(h))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        self.rich(tf, text, pt, color, bold, algn)
        for p in tf.paragraphs:
            p.line_spacing = 1.2
        if name:
            tb.name = name
        return tb

    def head(self, s, x, y, t, color=INK, w=44):
        self.text(s, x, y, w, 1.55, t, 12, color, True, name=f'표 제목 {t}')
        return y + HD

    def kind(self, s, label):
        self.text(s, C[8], 2.95, X1 - C[8], 1.4, f'인포그래픽: {label}', 10.5, GR, False, PP_ALIGN.RIGHT, '도표 이름')

    def caption(self, s, idx, cap):
        """증빙 설명: [번호와 한 줄, 날짜 / 장소·장비 / 확인한 사람]"""
        q = {p.placeholder_format.idx: p for p in s.placeholders}[idx]
        tf = q.text_frame
        for i, t in enumerate(cap):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.level = i
            for part in re.split(r'(\*\*.+?\*\*)', t):
                if part:
                    r = p.add_run()
                    r.text = part.strip('*') if part.startswith('**') else part
                    if part.startswith('**'):
                        r.font.bold = True
                    fontify(r)

    def picture(self, s, idx, path, fit=None):
        """그림을 자리에 넣는다. 자리의 크기는 그대로다.

        잘려 나가는 부분이 15% 안이면 자리를 가득 채우고, 넘으면 사진 전체가 보이게 맞춘다(옆이 빈다).
        """
        from PIL import Image, ImageOps
        im = Image.open(path)
        im = ImageOps.exif_transpose(im)                       # 휴대폰 사진의 회전 정보
        q = {p.placeholder_format.idx: p for p in s.placeholders}[idx]
        ratio = q.width / q.height
        long = 1920 if q.width > E(30) else 1280               # 파일이 커지지 않게 화면·인쇄에 필요한 만큼만 남긴다
        im = im.convert('RGB')
        im.thumbnail((long, long))
        buf = io.BytesIO()
        im.save(buf, 'JPEG', quality=85)
        buf.seek(0)
        have = im.width / im.height
        cut = 1 - min(have / ratio, ratio / have)
        if fit is None:
            fit = cut > .15
        if q.placeholder_format.type is not None and hasattr(q, 'insert_picture'):
            pic = q.insert_picture(buf)
            pic.line.color.rgb, pic.line.width = rgb(RULE), E(.06)
            if fit:                                            # 음수 자르기 = 자리 안에 전체를 보이고 남는 곳을 비운다
                pic.crop_left = pic.crop_right = pic.crop_top = pic.crop_bottom = 0
                if have < ratio:
                    pic.crop_left = pic.crop_right = -(ratio / have - 1) / 2
                else:
                    pic.crop_top = pic.crop_bottom = -(have / ratio - 1) / 2
            return pic
        x, y, w, h = q.left, q.top, q.width, q.height          # 개체 자리: 전체가 보이게 가운데에 놓는다
        q._element.getparent().remove(q._element)
        k = min(w / im.width, h / im.height)
        return s.shapes.add_picture(buf, int(x + (w - im.width * k) / 2), int(y + (h - im.height * k) / 2), int(im.width * k), int(im.height * k))

    # ----------------------------------------------------------- 표
    def tbl(self, s, y, starts, end, cols, rows, r, al='', status=None, bold0=False, fills=None, name='표', links=None):
        """열 시작선(starts)과 오른쪽 끝(end)으로 표를 놓는다. al: 열마다 l/r/c. r: 행 높이(수 하나 또는 행마다)."""
        al = al or 'l' * len(cols)
        xs = list(starts) + [end]
        hs = r if isinstance(r, list) else [r] * len(rows)
        gf = s.shapes.add_table(len(rows) + 1, len(cols), E(xs[0]), E(y), E(end - xs[0]), E(TH + sum(hs)))
        gf.name = name
        t = gf.table
        pr = t._tbl.tblPr
        pr.set('firstRow', '0')
        pr.set('bandRow', '0')
        sid = pr.find(qn('a:tableStyleId'))
        if sid is not None:
            pr.remove(sid)
        for c, (p, q) in enumerate(zip(xs, xs[1:])):
            t.columns[c].width = int(E(q - p))
        for i, row in enumerate([cols] + [list(v) for v in rows]):
            t.rows[i].height = int(E(hs[i - 1] if i else TH))
            if len(row) != len(cols):
                raise SystemExit(f'"{name}" {i}행: 열이 {len(row)}개다. {len(cols)}개({", ".join(map(str, cols))})로 맞춘다.')
            for c, val in enumerate(row):
                self._cell(t.cell(i, c), str(val), i == 0, i == len(rows), (fills or {}).get((i, c), HEADF if i == 0 else None), al[c],
                           bold0 and c == 0, status is not None and c == status)
        return gf

    def _cell(self, cell, text, head, last, fill, algn, bold, status):
        tcPr = cell._tc.get_or_add_tcPr()
        for ch in list(tcPr):
            tcPr.remove(ch)
        for k, v in (('marL', .6), ('marR', .6), ('marT', .1), ('marB', .1)):
            tcPr.set(k, str(E(v)))
        tcPr.set('anchor', 'ctr')
        w, a = (.09, 1) if head else ((.06, .35) if last else (.05, .14))
        x = ''.join(f'<a:{sd} w="0"><a:noFill/></a:{sd}>' for sd in ('lnL', 'lnR', 'lnT')) + f'<a:lnB w="{E(w)}"><a:solidFill>{clr(INK, a if a < 1 else None)}</a:solidFill></a:lnB>'
        for el in etree.fromstring(f'<x {NS}>{x}</x>'):
            tcPr.append(el)
        cell_fill(cell, fill)
        cell.text_frame.word_wrap = True
        ag = {'l': PP_ALIGN.LEFT, 'c': PP_ALIGN.CENTER, 'r': PP_ALIGN.RIGHT}[algn]
        if status and not head and text in ST:
            self.rich(cell.text_frame, '● ' + text, 10.5, ST[text], True, ag)
        else:
            self.rich(cell.text_frame, text, 10.5, HEADC if head else INK, True if head or bold else None, ag)
        for p in cell.text_frame.paragraphs:          # 빈 칸이 행을 밀어 올리지 않게 한다
            if not p.runs:
                ep = p._p.find(qn('a:endParaRPr'))
                if ep is None:
                    ep = etree.SubElement(p._p, qn('a:endParaRPr'))
                ep.set('lang', 'ko-KR')
                ep.set('sz', '600')

    def kpi(self, s, y, items):
        g = self.tbl(s, y, [C[k] for k in (1, 3, 5, 7, 9, 11)][:len(items)], X1, [k for k, _ in items], [[v if v in ST else f'**{v}**' for _, v in items]], 2.3, name='핵심 숫자 표')
        t = g.table
        t.rows[0].height = int(E(1.85))
        for c, (_, v) in enumerate(items):
            for r in (0, 1):
                cell = t.cell(r, c)
                cell_fill(cell, None)
                border(cell, 'lnB', 0, None)
                if c:
                    border(cell, 'lnL', .06, RULE)
                if c < len(items) - 1:
                    border(cell, 'lnR', .06, RULE)
                for p in cell.text_frame.paragraphs:
                    for ru in p.runs:
                        ru.font.size = Pt(14 if r else 10.5)
            if v in ST:
                self.rich(t.cell(1, c).text_frame, '● ' + v, 14, ST[v], True)
        g.height = sum(rw.height for rw in t.rows)
        return y + 1.85 + 2.3 + .75

    # ----------------------------------------------------------- 간트
    def gantt(self, s, y, g, r, name='간트', name_w=8.2, detail=False, per_w=7.7):
        """간트(표). 위 칸 = 계획 기간, 아래 칸 = 진행률(계획 기간 × 실제 %).

        진행률 끝과 이번 주 사이가 비면 그만큼 늦은 것이고 그 칸은 황토색 ▼로 칠한다.
        """
        first, now, nw = monday(g['first_week']), monday(g['report_week']), g.get('weeks', 18)
        wl = [first + datetime.timedelta(weeks=i) for i in range(nw)]
        pos = {d: i for i, d in enumerate(wl)}
        lab = g.get('labels') or [f'{d.isocalendar()[1]}\n{d.month}.{d.day}' for d in wl]
        cols = ['작업', '기간', '계획', '실제', '차이'] + lab + ['상태']
        xp = X0 + name_w + per_w
        x_g = xp + 3.4 + 3.4 + 5.2
        ww = (C[12] - x_g) / nw
        starts = [X0, X0 + name_w, xp, xp + 3.4, xp + 6.8] + [x_g + i * ww for i in range(nw)] + [C[12]]
        k0 = 5
        rows, fills, kind, late_rows, txt = [], {}, [], [], {}
        tot = g.get('total')
        if tot:
            q = len(rows) + 1
            ev = [''] * nw
            for e in g.get('events', []):
                i = pos.get(monday(e['date']))
                if i is not None:
                    ev[i] = e['mark']
                    if e['mark'] == '결정':
                        fills[(q, k0 + i)] = ORANGE
            rows.append([f"**{tot.get('name', '전체 공정률')}**", tot.get('period_text') or f"{md(tot['start'])}~{md(tot['end'])}", tot.get('plan_text') or f"{tot['plan']}%",
                         tot.get('actual_text') or f"**{tot['actual']}%**", tot.get('diff_text') or diff_text(tot['plan'], tot['actual'])] + ev + [tot.get('status', '')])
            if '▼' in rows[-1][4]:
                late_rows.append((q, tot.get('status')))
            for c in list(range(5)) + [k0 + nw]:
                fills[(q, c)] = 'F6F5F3'
            kind.append('t')
        for t in g['tasks']:
            p = progress(t, now)
            q, a, b = len(rows) + 1, [''] * nw, [''] * nw
            i0 = (monday(t['start']) - first).days // 7
            started = p['actual'] > 0 or monday(t['start']) <= now
            if t.get('group'):
                started = False
            for j in range(p['n']):
                i = i0 + j
                if not 0 <= i < nw:
                    continue
                fills[(q, k0 + i)] = 'B9B2A8' if t.get('group') else PLAN
                if started:
                    if j < p['fill']:
                        fills[(q + 1, k0 + i)] = DARK
                    elif j < p['past']:
                        fills[(q + 1, k0 + i)] = LATE
                        b[i] = '▼'
            if t.get('recover'):
                u, v = (monday(z) for z in t['recover'])
                for i, d in enumerate(wl):
                    if u <= d <= v:
                        fills[(q + 1, k0 + i)] = 'hatch'
            if t.get('forecast') and monday(t['forecast']) in pos:
                b[pos[monday(t['forecast'])]] = '◇'
            for e in t.get('marks', []):
                if monday(e['date']) in pos:
                    a[pos[monday(e['date'])]] = e['mark']
            nm = t['name']
            nm = ('　' if detail and not t.get('group') else '') + (f"{t['no']} " if t.get('no') else '') + (f'**{nm}**' if t.get('key') or t.get('group') else nm)
            d = t.get('diff_text') or ('-' if not started and not t.get('group') else diff_text(p['plan'], p['actual']))
            rows.append([nm, t.get('period_text') or f"{md(t['start'])}~{md(t['end'])}", t.get('plan_text') or f"{p['plan']}%", t.get('actual_text') or (f"{p['actual']}%" if started or t.get('group') else '-'), d] + a + [t.get('status', '')])
            kind.append('g' if t.get('group') else ('p' if started else 's'))
            if '▼' in d:
                late_rows.append((q, t.get('status')))
            if t.get('no'):
                for c in range(5):
                    fills.setdefault((q, c), 'F6F5F3')
                    if started:
                        fills.setdefault((q + 1, c), 'F6F5F3')
            if started:
                note = t.get('note') or (f"완료 예상 {md(t['forecast'])}" if t.get('forecast') else (f"만회 {md(t['recover'][1])}" if t.get('recover') else ''))
                rows.append(['', note, '', '', ''] + b + [''])
                kind.append('a')
        gf = self.tbl(s, y, starts, X1, cols, rows, r, 'llrrr' + 'c' * nw + 'l', status=k0 + nw, fills=fills, name=name)
        t = gf.table
        t.rows[0].height = int(E(2.75))
        for q in range(len(rows) + 1):
            kd = kind[q - 1] if q else ''
            for c in range(len(cols)):
                cell = t.cell(q, c)
                pr = cell._tc.get_or_add_tcPr()
                wk = k0 <= c < k0 + nw
                pr.set('marT', str(E(.05)))
                pr.set('marB', str(E(.05)))
                runs = [ru for p in cell.text_frame.paragraphs for ru in p.runs]
                if wk:
                    pr.set('marL', '0')
                    pr.set('marR', '0')
                    for ru in runs:
                        ru.font.size = Pt(9)
                    for ep in cell._tc.iter(qn('a:endParaRPr')):      # 빈 칸에 ▼·◇를 쳐도 다른 칸과 같은 크기가 되게
                        ep.set('sz', '900')
                        ep.set('b', '1')
                    if q == 0:
                        for p in cell.text_frame.paragraphs[1:]:
                            for ru in p.runs:
                                ru.font.bold = False
                        continue
                    tight = kd in ('p', 'a')
                    border(cell, 'lnT', .06 if kd == 'a' else .5, 'FFFFFF')
                    border(cell, 'lnB', .06 if kd == 'p' else .5, 'FFFFFF')
                    border(cell, 'lnL', .05, 'FFFFFF')
                    border(cell, 'lnR', .05, 'FFFFFF')
                    for ru in runs:
                        ru.font.bold = True
                        if ru.text in ('◆', '◇', '①', '②', '③') or not tight:
                            ru.font.size = Pt(10.5 if ru.text != '결정' else 9)
                elif q:
                    pr.set('anchor', {'p': 'b', 'a': 't'}.get(kd, 'ctr'))
                    if c in (2, 3, 4):
                        pr.set('marL', '0')
                    if kd == 'p':
                        border(cell, 'lnB', 0, None)
                    if kd == 'a':
                        border(cell, 'lnT', 0, None)
                        for ru in runs:
                            ru.font.size, ru.font.bold = Pt(9), True
                    if kd == 't':
                        border(cell, 'lnB', .06, INK)
                elif c in (2, 3, 4):
                    pr.set('marL', '0')
        for q, st in late_rows:                       # 차이가 난 작업: 상태 색 글자 + 옅은 바탕
            cell = t.cell(q, 4)
            cell_fill(cell, 'F6DEDC' if st == '지연' else 'F7EFD2')
            for ru in cell.text_frame.paragraphs[0].runs:
                ru.font.bold = True
        used = {'late': any(v == LATE for v in fills.values()), 'hatch': 'hatch' in fills.values(), '결정': ORANGE in fills.values(),
                '①': any(u.get('no') for u in g['tasks']), '굵게': any(u.get('key') for u in g['tasks'])}
        flat = {v for row in rows for v in row}
        used.update({m: m in flat for m in ('◆', '◇')})
        self.used = [(m, l) for m, l in self.LEGEND if used.get(m, True)]      # 쓰지 않은 표시는 범례에서 뺀다
        gf.height = sum(rw.height for rw in t.rows)
        bottom = y + gf.height / 121920
        if now in pos:
            self.now_mark(s, x_g + pos[now] * ww, ww, y, bottom, g.get('now_label') or f'이번 주\n{now.month}.{now.day}')
        return bottom, len(rows)

    def now_mark(self, s, x, w, y, bottom, label):
        """이번 주 표시: 검은 머리와 테두리를 묶은 도형 하나. 한 칸 옮기면 끝난다."""
        g = s.shapes.add_group_shape()
        g.name = '이번 주 표시'
        fr = g.shapes.add_shape(1, E(x), E(y), E(w), E(bottom - y))
        fr.fill.background()
        fr.line.color.rgb, fr.line.width = rgb(INK), Pt(1.25)
        hd = g.shapes.add_shape(1, E(x), E(y), E(w), E(2.75))
        hd.fill.solid()
        hd.fill.fore_color.rgb = rgb(INK)
        hd.line.color.rgb, hd.line.width = rgb(INK), Pt(1.25)
        fr.name, hd.name = '이번 주 테두리', '이번 주 머리'
        tf = hd.text_frame
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        tf.word_wrap = False
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        self.rich(tf, label, 9, 'FFFFFF', True, PP_ALIGN.CENTER)
        plain(fr)
        plain(hd)

    LEGEND = [('plan', '계획 기간'), ('done', '진행률'), ('late', '계획에 못 미친 주'), ('hatch', '만회 계획'), ('◆', '마일스톤'), ('◇', '완료 예상'), ('결정', '고객 결정'), ('①', '아래 표 번호'), ('굵게', '주요 공정')]

    def legend(self, s, y, h=1.62, x=X0, end=X1, items=None):
        """간트 표시 모음. 색은 스포이트로 찍고 기호는 복사해 쓴다."""
        items = items or self.LEGEND
        sw = 3.2
        wd = [sum(1.02 if ord(ch) > 0x2000 else .55 for ch in l) + 1.5 for _, l in items]
        k = (end - x - sw * len(items)) / sum(wd)
        starts, xx, cells, fl = [], x, [], {}
        for i, ((m, l), w) in enumerate(zip(items, wd)):
            starts += [xx, xx + sw]
            xx += sw + w * k
            cells += [{'plan': '', 'done': '', 'hatch': '', 'late': '▼'}.get(m, m), l]
            col = {'plan': PLAN, 'done': DARK, 'late': LATE, 'hatch': 'hatch', '결정': ORANGE}.get(m)
            if col:
                fl[(1, 2 * i)] = col
        gf = self.tbl(s, y, starts, end, [''] * len(cells), [cells], h, 'cl' * len(items), fills=fl, name='간트 표시 모음(범례)')
        t = gf.table
        t._tbl.remove(t._tbl.tr_lst[0])
        for c in range(len(cells)):
            cell = t.cell(0, c)
            pr = cell._tc.tcPr
            for sd in ('lnT', 'lnB', 'lnL', 'lnR'):
                border(cell, sd, .2 if c % 2 == 0 and sd in ('lnT', 'lnB') else .05, 'FFFFFF')
            for ru in cell.text_frame.paragraphs[0].runs:
                ru.font.size = Pt(9 if c % 2 or ru.text in ('▼', '결정', '굵게') else 10.5)
                ru.font.bold = c % 2 == 0
                if c % 2:
                    ru.font.color.rgb = rgb('555555')
            if c % 2 == 0:
                pr.set('marL', '0')
                pr.set('marR', '0')
            else:
                pr.set('marR', '0')
        gf.height = t.rows[0].height
        return y + h


def plain(sh):
    """도형·선에 딸려 오는 테마 효과(그림자)를 없앤다."""
    st = sh._element.find(qn('p:style'))
    if st is not None:
        sh._element.remove(st)


def esc(t):
    return str(t).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
