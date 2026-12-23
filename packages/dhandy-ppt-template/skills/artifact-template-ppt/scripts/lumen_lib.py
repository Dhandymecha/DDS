# -*- coding: utf-8 -*-
"""Lumen 테마 공용 도구: 좌표 단위, 테마 토큰, DrawingML 조각, 표 서식.

좌표는 슬라이드 폭의 1/100(=1cqw, 121920 EMU) 단위로 적는다. 16:9(13.333 in) 기준 1cqw = 9.6 pt.
"""
import math
from lxml import etree

CQW = 121920
SLIDE_W, SLIDE_H = 100, 56.25
NS = ('xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"')
FONT = 'Pretendard'
FONT_XML = f'<a:latin typeface="{FONT}"/><a:ea typeface="{FONT}"/><a:cs typeface="{FONT}"/>'
ORANGE, BLACK = 'EB4F1B', '0F0E0E'   # CI 전용색 Dhandy Orange · Dhandy Black


def E(c):
    return int(round(c * CQW))


def PT(pt):
    return int(round(pt * 100))


def clr(h, a=None):
    al = f'<a:alpha val="{int(round(a * 100000))}"/>' if a is not None else ''
    return f'<a:srgbClr val="{h}">{al}</a:srgbClr>'


THEMES = {
    'light': dict(
        name='Lumen Light', bg='F4F2EF', fg=BLACK, sub='555555', mut='6F6F6F', faint='A3A09B',
        card=('FFFFFF', .62, 'FFFFFF', .95, '3C2314', .22),
        hi=('1A1817', None, '1A1817', None, '1E0F08', .35), hi_fg='F6F5F3', hi_sub='D3CFC9', hi_faint='8B8782',
        line=(BLACK, .12), rule=(BLACK, 1.0), track=(BLACK, .22), wordmark='dhandy-wordmark.png'),
    'dark': dict(
        name='Lumen Dark', bg=BLACK, fg='FFFFFF', sub='B9B5AF', mut='A9A49E', faint='7E7A75',
        card=('FFFFFF', .07, 'FFFFFF', .16, '000000', .35),
        hi=('F4F2EF', None, 'F4F2EF', None, '000000', .35), hi_fg=BLACK, hi_sub='3D3D3D', hi_faint='A3A09B',
        line=('FFFFFF', .14), rule=('FFFFFF', .7), track=('FFFFFF', .28), wordmark='dhandy-wordmark-white.png'),
}

# ---------------------------------------------------------------- 빛 그래픽
DARK_STOPS = [(0, .9), (16, .55), (36, .2), (54, .05), (68, 0)]


def glow_dark(sid, cx, cy, d):
    """다크: 큰 주황 빛. CSS radial-gradient(circle farthest-corner)와 같게 하려고
    PowerPoint 원형 경로(100% = 경계 사각형 모서리)의 사각형을 지름 d로 둔다."""
    r = d / 2
    gs = ''.join(f'<a:gs pos="{int(p * 1000)}">{clr(ORANGE, a)}</a:gs>' for p, a in DARK_STOPS)
    gs += f'<a:gs pos="100000">{clr(ORANGE, 0)}</a:gs>'
    return _grad_ellipse(sid, 'Lumen 빛(주황)', cx - r, cy - r, 2 * r, 2 * r, gs)


AURA_COLORS = {'o': ORANGE, 'p': 'F5A27F', 'w': 'BDB5AC'}


def aura_light(sid, kind, cx, cy, w, h, op, sigma=6.0):
    """라이트: 흐린(6cqw) 단색 타원을 방사형 그라데이션 타원으로 재현."""
    color = AURA_COLORS[kind]
    a = (w + h) / 4
    ext = 2.2 * sigma
    A = a + ext
    stops = []
    for i in range(9):
        s = i / 8
        al = op * 0.5 * (1 + math.erf((a - s * A) / (sigma * math.sqrt(2))))
        stops.append((s / math.sqrt(2) * 100, max(al, 0)))
    gs = ''.join(f'<a:gs pos="{int(p * 1000)}">{clr(color, al)}</a:gs>' for p, al in stops)
    gs += f'<a:gs pos="100000">{clr(color, 0)}</a:gs>'
    name = {'o': 'Lumen 오라(주황)', 'p': 'Lumen 오라(피치)', 'w': 'Lumen 오라(웜그레이)'}[kind]
    return _grad_ellipse(sid, name, cx - w / 2 - ext, cy - h / 2 - ext, w + 2 * ext, h + 2 * ext, gs)


def _grad_ellipse(sid, name, x, y, w, h, gs):
    return f'''<p:sp {NS}><p:nvSpPr><p:cNvPr id="{sid}" name="{name}"/><p:cNvSpPr/><p:nvPr userDrawn="1"/></p:nvSpPr>
<p:spPr><a:xfrm><a:off x="{E(x)}" y="{E(y)}"/><a:ext cx="{E(w)}" cy="{E(h)}"/></a:xfrm><a:prstGeom prst="ellipse"><a:avLst/></a:prstGeom>
<a:gradFill rotWithShape="1"><a:gsLst>{gs}</a:gsLst><a:path path="circle"><a:fillToRect l="50000" t="50000" r="50000" b="50000"/></a:path></a:gradFill><a:ln><a:noFill/></a:ln></p:spPr>
<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:endParaRPr lang="ko-KR"/></a:p></p:txBody></p:sp>'''


# ---------------------------------------------------------------- 도형
def card(sid, name, x, y, w, h, spec):
    """유리 카드: 반투명 채우기 + 얇은 흰 테두리 + 부드러운 그림자. spec=(fill,a,line,a,shadow,a)"""
    f, fa, l, la, s, sa = spec
    adj = int(1.0 / min(w, h) * 100000)
    return f'''<p:sp {NS}><p:nvSpPr><p:cNvPr id="{sid}" name="{name}"/><p:cNvSpPr/><p:nvPr userDrawn="1"/></p:nvSpPr>
<p:spPr><a:xfrm><a:off x="{E(x)}" y="{E(y)}"/><a:ext cx="{E(w)}" cy="{E(h)}"/></a:xfrm><a:prstGeom prst="roundRect"><a:avLst><a:gd name="adj" fmla="val {adj}"/></a:avLst></a:prstGeom>
<a:solidFill>{clr(f, fa)}</a:solidFill><a:ln w="{E(.08)}"><a:solidFill>{clr(l, la)}</a:solidFill></a:ln>
<a:effectLst><a:outerShdw blurRad="{E(3.6)}" dist="{E(1.2)}" dir="5400000" algn="t" rotWithShape="0">{clr(s, sa)}</a:outerShdw></a:effectLst></p:spPr>
<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:endParaRPr lang="ko-KR"/></a:p></p:txBody></p:sp>'''


def hline(sid, x, y, w, color, alpha, weight=.07, name='선'):
    return f'''<p:cxnSp {NS}><p:nvCxnSpPr><p:cNvPr id="{sid}" name="{name}"/><p:cNvCxnSpPr/><p:nvPr userDrawn="1"/></p:nvCxnSpPr>
<p:spPr><a:xfrm><a:off x="{E(x)}" y="{E(y)}"/><a:ext cx="{E(w)}" cy="0"/></a:xfrm><a:prstGeom prst="line"><a:avLst/></a:prstGeom>
<a:ln w="{E(weight)}"><a:solidFill>{clr(color, alpha)}</a:solidFill></a:ln></p:spPr></p:cxnSp>'''


def dot(sid, cx, cy, d, color, name='점'):
    return f'''<p:sp {NS}><p:nvSpPr><p:cNvPr id="{sid}" name="{name}"/><p:cNvSpPr/><p:nvPr userDrawn="1"/></p:nvSpPr>
<p:spPr><a:xfrm><a:off x="{E(cx - d / 2)}" y="{E(cy - d / 2)}"/><a:ext cx="{E(d)}" cy="{E(d)}"/></a:xfrm><a:prstGeom prst="ellipse"><a:avLst/></a:prstGeom>
<a:solidFill>{clr(color)}</a:solidFill><a:ln><a:noFill/></a:ln></p:spPr>
<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:endParaRPr lang="ko-KR"/></a:p></p:txBody></p:sp>'''


def label(sid, x, y, w, h, text, pt, color, bold=False, name=None, algn='l'):
    return f'''<p:sp {NS}><p:nvSpPr><p:cNvPr id="{sid}" name="{name or '라벨 ' + text}"/><p:cNvSpPr txBox="1"/><p:nvPr userDrawn="1"/></p:nvSpPr>
<p:spPr><a:xfrm><a:off x="{E(x)}" y="{E(y)}"/><a:ext cx="{E(w)}" cy="{E(h)}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr>
<p:txBody><a:bodyPr wrap="none" lIns="0" tIns="0" rIns="0" bIns="0"/><a:lstStyle/><a:p><a:pPr algn="{algn}"/><a:r><a:rPr lang="ko-KR" sz="{PT(pt)}" b="{int(bold)}"><a:solidFill>{clr(color)}</a:solidFill>{FONT_XML}</a:rPr><a:t>{text}</a:t></a:r></a:p></p:txBody></p:sp>'''


def slide_number(sid, color):
    return f'''<p:sp {NS}><p:nvSpPr><p:cNvPr id="{sid}" name="쪽 번호"/><p:cNvSpPr txBox="1"/><p:nvPr userDrawn="1"/></p:nvSpPr>
<p:spPr><a:xfrm><a:off x="{E(85)}" y="{E(50.6)}"/><a:ext cx="{E(10)}" cy="{E(1.6)}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr>
<p:txBody><a:bodyPr wrap="none" lIns="0" tIns="0" rIns="0" bIns="0" anchor="b"/><a:lstStyle/><a:p><a:pPr algn="r"/>
<a:fld id="{{6B7C1F7A-3E2D-4C1B-9A55-1D0C4E7B2A01}}" type="slidenum"><a:rPr lang="ko-KR" sz="{PT(10)}"><a:solidFill>{clr(color)}</a:solidFill>{FONT_XML}</a:rPr><a:t>‹#›</a:t></a:fld></a:p></p:txBody></p:sp>'''


def picture(sid, rid, x, y, w, h, name='로고(가로형 워드마크)'):
    return f'''<p:pic {NS}><p:nvPicPr><p:cNvPr id="{sid}" name="{name}"/><p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr userDrawn="1"/></p:nvPicPr>
<p:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></p:blipFill>
<p:spPr><a:xfrm><a:off x="{E(x)}" y="{E(y)}"/><a:ext cx="{E(w)}" cy="{E(h)}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>'''


def placeholder(sid, name, ptype, idx, x, y, w, h, pt, color, bold=False, anchor='t', spc=0,
                lnspc=None, bullet=None, para_after=0, prompt=None, algn='l', geom='rect'):
    """편집 가능한 자리 표시자. 글꼴·크기·색은 lstStyle에 고정한다(넘치면 자동 축소하지 않음: 문구를 줄인다)."""
    t = f' type="{ptype}"' if ptype else ''
    ls = f'<a:lnSpc><a:spcPct val="{int(lnspc * 100000)}"/></a:lnSpc>' if lnspc else ''
    sa = f'<a:spcAft><a:spcPts val="{PT(para_after)}"/></a:spcAft>'
    if bullet:
        bu = (f'<a:buClr>{clr(ORANGE)}</a:buClr><a:buSzPct val="100000"/><a:buFont typeface="Arial"/><a:buChar char="{bullet}"/>')
        mar = f'marL="{E(1.6)}" indent="-{E(1.6)}"'
    else:
        bu = '<a:buNone/>'
        mar = 'marL="0" indent="0"'
    geo = f'<a:prstGeom prst="{geom}"><a:avLst/></a:prstGeom>'
    body = (f'<a:bodyPr lIns="0" tIns="0" rIns="0" bIns="0" anchor="{anchor}" wrap="square"><a:noAutofit/></a:bodyPr>'
            if ptype != 'pic' else '<a:bodyPr anchor="ctr"/>')
    return f'''<p:sp {NS}><p:nvSpPr><p:cNvPr id="{sid}" name="{name}"/><p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr><p:nvPr><p:ph{t} idx="{idx}"/></p:nvPr></p:nvSpPr>
<p:spPr><a:xfrm><a:off x="{E(x)}" y="{E(y)}"/><a:ext cx="{E(w)}" cy="{E(h)}"/></a:xfrm>{geo}</p:spPr>
<p:txBody>{body}
<a:lstStyle><a:lvl1pPr {mar} algn="{algn}">{ls}<a:spcBef><a:spcPts val="0"/></a:spcBef>{sa}{bu}<a:defRPr sz="{PT(pt)}" b="{int(bold)}" spc="{spc}"><a:solidFill>{clr(color)}</a:solidFill>{FONT_XML}</a:defRPr></a:lvl1pPr></a:lstStyle>
<a:p><a:r><a:rPr lang="ko-KR"/><a:t>{prompt or name}</a:t></a:r></a:p></p:txBody></p:sp>'''


# ---------------------------------------------------------------- 표 서식
def style_table(table, theme, pt_body=15, pt_head=11, first_col_num=True):
    """Lumen 표: 채우기 없음, 머리행 아래 굵은 선, 행 사이 얇은 선. 머리행 회색 굵게, 첫 열 숫자형 강조."""
    T = THEMES[theme]
    tbl = table._tbl
    tblPr = tbl.tblPr
    for attr in ('firstRow', 'bandRow'):
        tblPr.set(attr, '0')
    sid = tblPr.find('{http://schemas.openxmlformats.org/drawingml/2006/main}tableStyleId')
    if sid is not None:
        tblPr.remove(sid)
    nrows = len(table.rows)
    for r, row in enumerate(table.rows):
        for c, cell in enumerate(row.cells):
            tc = cell._tc
            tcPr = tc.get_or_add_tcPr()
            for child in list(tcPr):
                tcPr.remove(child)
            tcPr.set('marL', str(E(0)))
            tcPr.set('marR', str(E(1)))
            tcPr.set('marT', str(E(1.1 if r else .2)))
            tcPr.set('marB', str(E(1.1)))
            tcPr.set('anchor', 'ctr')
            if r == 0:
                bcol, ba, bw = T['rule'][0], T['rule'][1], .1
            elif r < nrows - 1:
                bcol, ba, bw = T['line'][0], T['line'][1], .07
            else:
                bcol, ba, bw = None, None, None
            xml = ''
            for side in ('lnL', 'lnR', 'lnT'):
                xml += f'<a:{side} w="0"><a:noFill/></a:{side}>'
            if bcol:
                xml += f'<a:lnB w="{E(bw)}"><a:solidFill>{clr(bcol, ba)}</a:solidFill></a:lnB>'
            else:
                xml += '<a:lnB w="0"><a:noFill/></a:lnB>'
            xml += '<a:noFill/>'
            for el in etree.fromstring(f'<x {NS}>{xml}</x>'):
                tcPr.append(el)
            for p in cell.text_frame.paragraphs:
                for run in p.runs:
                    f = run.font
                    f.name = FONT
                    _ea(run)
                    if r == 0:
                        f.size, f.bold = PT(pt_head) * 127, True
                        _color(run, T['mut'])
                    else:
                        f.size = PT(pt_body) * 127
                        if f.color.type is None:      # {{주황}} 같이 이미 색을 지정한 글은 그대로 둔다
                            _color(run, T['fg'] if c == 0 or f.bold else T['sub'])
                        if c == 0 and first_col_num:
                            f.size = PT(pt_body + 1) * 127


def _color(run, hexv):
    from pptx.dml.color import RGBColor
    run.font.color.rgb = RGBColor.from_string(hexv)


def _ea(run):
    rPr = run._r.get_or_add_rPr()
    for tag in ('ea', 'cs'):
        el = rPr.find(f'{{http://schemas.openxmlformats.org/drawingml/2006/main}}{tag}')
        if el is None:
            el = etree.SubElement(rPr, f'{{http://schemas.openxmlformats.org/drawingml/2006/main}}{tag}')
        el.set('typeface', FONT)
