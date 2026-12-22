"""도면 공통 글자 · 표 스타일. 기술 값은 줄바꿈만 하며 줄이거나 생략하지 않는다."""
import html
import math
import re
from iec_lib import F_MIN, F_DET, text_len, strip_notes

F_TITLE, F_SECTION, F_BODY = 13, 10, F_DET
INK, MUTED, ACCENT = '#000000', '#777777', '#E85A1E'
HEADER, FIRST, RULE = '#2E3238', '#F4F5F7', '#C8CCD1'
ROW_HEIGHT, RULE_WIDTH, LINE_HEIGHT = 15, 0.45, 10
NOWRAP_ID = re.compile(r'(?:W-[A-Za-z0-9_.?\-]+|[+=]{1,2}[A-Za-z0-9_.+\-]+|-[A-Za-z]+\d[\w.\-]*|\d+(?:\.\d+)?[XSY][A-Za-z0-9]+)')


def prepare(p, value, x=None, y=None):
    return strip_notes(str(value if value is not None else ''))


def page_title(p, x, y, text, sub='', bar=True):
    """y는 기존 제목 기준선. 그림 쪽의 이미 있는 제목에도 같은 크기를 쓴다."""
    if bar:
        p.add(f'<rect x="{x:g}" y="{y - 13:g}" width="4" height="16" fill="{ACCENT}"/>')
    p.t(x + (10 if bar else 0), y, text, F_TITLE, weight='bold', color=INK)
    if sub:
        p.t(x + (10 if bar else 0), y + 13, sub, F_BODY, color=MUTED)


def section_title(p, x, y, text):
    p.t(x, y, text, F_SECTION, weight='bold', color=INK)


def wrap(value, width, nowrap=False):
    """값 전량을 보존한다. 태그·케이블·채널 ID 안에는 줄바꿈을 넣지 않는다."""
    value = str(value) if value is not None else ''
    if '\n' in value:
        return [line for paragraph in value.split('\n') for line in wrap(paragraph, width, nowrap)]
    if nowrap:
        # 여러 ID를 모은 칸은 ID 사이에서만 줄바꿈한다.
        tokens = re.findall(r'\S+?(?:[·,]\s*|\s+|$)', value) or [value]
    else:
        tokens, at = [], 0
        def chars(seg):   # 한글은 글자 단위, 영문 · 숫자 낱말('ABC800')은 한 덩어리. 칸보다 긴 낱말만 글자로 쪼갠다
            out_ = []
            for w_ in re.findall(r'[A-Za-z0-9][A-Za-z0-9_.\-/×]*|.', seg, re.S):
                out_.extend(w_ if text_len(w_, F_BODY) > width else [w_])
            return out_
        for m in NOWRAP_ID.finditer(value):
            tokens.extend(chars(value[at:m.start()])); tokens.append(m[0]); at = m.end()
        tokens.extend(chars(value[at:]))
    out, line = [], ''
    for token in tokens:
        if line and text_len(line + token, F_BODY) > width:
            out.append(line.rstrip()); line = ''
        line += token
    if line.strip() or not out:
        out.append(line.rstrip())
    return out


def row_height(cells, widths, nowrap=()):
    lines = [wrap(v, w - 8, i in nowrap) for i, (v, w) in enumerate(zip(cells, widths))]
    return ROW_HEIGHT * max(1, math.ceil((max(map(len, lines), default=1) * LINE_HEIGHT + 4) / ROW_HEIGHT)), lines


def table_cell(p, x, y, width, height, value='', *, head=False, first=False,
               align='start', color=None, bold=False, lines=None, raw=False, link=None):
    fill = HEADER if head else FIRST if first else '#fff'
    p.add(f'<rect x="{x:g}" y="{y:g}" width="{width:g}" height="{height:g}" fill="{fill}" stroke="{RULE}" stroke-width="{RULE_WIDTH}"/>')
    ls = lines if lines is not None else wrap(prepare(p, value, x, y), width - 8)
    color = '#ffffff' if head else color or INK
    weight = 'bold' if head or first or bold else 'normal'
    for j, line in enumerate(ls):
        yy = y + 10 + j * LINE_HEIGHT
        xx = x + width / 2 if align == 'middle' else x + width - 4 if align == 'end' else x + 4
        p.t(xx, yy, html.escape(str(line)) if raw else line, F_BODY, align, color=color, weight=weight, raw=raw, link=link)


def table_header(p, x, y, cols, aligns=None):
    """cols=[(폭, 제목), ...], 표 머리의 높이는 15 pt다."""
    for i, (width, title) in enumerate(cols):
        table_cell(p, x, y, width, ROW_HEIGHT, title, head=True, align=(aligns or {}).get(i, 'middle'), lines=[title])
        x += width
    return y + ROW_HEIGHT


def table_row(p, x, y, widths, values, *, nowrap=(), numeric=(), raw=(), colors=None,
              height=None, links=None, skip=()):
    values = [prepare(p, value, x, y) for value in values]
    rh, cells = row_height(values, widths, nowrap)
    rh = max(rh, height or 0)
    rh = ROW_HEIGHT * math.ceil(rh / ROW_HEIGHT)
    for i, (width, value, lines) in enumerate(zip(widths, values, cells)):
        align = 'end' if i in numeric else 'start'
        table_cell(p, x, y, width, rh, value, first=i == 0, align=align,
                   lines=[] if i in skip else lines, raw=i in raw or i in nowrap,
                   color=(colors or {}).get(i), link=(links or {}).get(i))
        x += width
    return y + rh
