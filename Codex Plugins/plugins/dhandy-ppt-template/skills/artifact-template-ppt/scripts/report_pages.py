# -*- coding: utf-8 -*-
"""보고용 틀의 쪽 종류. JSON의 "pages" 한 항목이 한 쪽이 된다. 필드는 references/report-spec.md에 있다."""
import copy
import datetime
import functools
import io
import os
from pathlib import Path

import xlsxwriter
from PIL import Image, ImageDraw, ImageFont
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION, XL_MARKER_STYLE, XL_TICK_MARK
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Pt
from lxml import etree

from report_lib import (BOT, C, CAP_H, DARK, FONT, GAP, GR, HD, INK, LATE, MIN_R, NS, ORANGE, PLAN, RULE, SLOTS, ST, TH, TINT, TOP, X0, X1, E, axis_child,
                        border, cell_fill, day, diff_text, md, monday, plain, progress, rgb, weeks_between)

LINE = 1.34      # 10.5 pt 한 줄 높이


def font_file(bold=False):
    nm = 'Pretendard-Bold' if bold else 'Pretendard-Regular'
    for d in (os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Microsoft', 'Windows', 'Fonts'), r'C:\Windows\Fonts', os.path.expanduser('~/Library/Fonts'), '/usr/share/fonts'):
        for x in ('.ttf', '.otf'):
            p = os.path.join(d, nm + x)
            if os.path.exists(p):
                return p
    return None


@functools.lru_cache(None)
def _font():
    p = font_file()
    return ImageFont.truetype(p, 100) if p else None


def lines(text, w):
    """10.5 pt 글이 폭 w(cqw)의 칸에서 몇 줄이 되는지. 한글은 글자, 숫자·영문은 낱말 단위로 넘긴다."""
    f, k = _font(), 10.5 / 9.6 / 100
    n = 0
    for ln in str(text).replace('**', '').split('\n'):
        words, cur = [], ''
        for ch in ln:
            if '가' <= ch <= '힣' or ch == ' ':
                words += ([cur] if cur else []) + [ch]
                cur = ''
            else:
                cur += ch
        words += [cur] if cur else []
        n, x = n + 1, 0
        for u in words:
            d = (f.getlength(u) if f else sum(92 if ord(c) > 0x2000 else 55 for c in u)) * k
            if x + d > w and u != ' ':
                n, x = n + 1, 0
            x += d
    return max(n, 1)


def fit_rows(d, title, tables, fixed, top=TOP, cap=1.35, bottom=BOT):
    """표들의 행 높이를 정한다. 글이 몇 줄인지 재고, 남는 높이는 모든 행에 고르게(한 행 cap까지) 나눈다.

    tables: [(rows, starts, end)], fixed: 머리행·표 제목·사이처럼 정해진 높이의 합.
    """
    need = []
    for rows, xs, end in tables:
        ws = [b - a - 1.25 for a, b in zip(xs, list(xs[1:]) + [end])]
        need.append([max(lines(v, w) for v, w in zip(row, ws)) * LINE + .24 for row in rows])
    n = sum(len(x) for x in need)
    spare = bottom - top - fixed - sum(sum(x) for x in need)
    if spare < -.05:
        d.warn.append(f'"{title}": 행이 많아 {-spare / LINE:.0f}줄쯤 넘친다. 행을 줄이거나 쪽을 나눈다.')
    add = max(0, min(cap, spare / max(n, 1)))
    return [[h + add for h in x] for x in need]


# ======================================================================= 본문
def cover(d, p):
    s = d.add('표지')
    q = {x.placeholder_format.idx: x for x in s.placeholders}
    d.rich(q[1].text_frame, p['to'])
    d.rich(q[0].text_frame, [p['project'], p.get('kind', '주간보고')])
    d.rich(q[2].text_frame, [f"**{p['week']}**", p['period']])
    d.rich(q[3].text_frame, [p['by'], p.get('next', '')])


REASON = ['이유', '근거', '영향']


def summary(d, p):
    s = d.add('본문', p['title'], p['sub'])
    y = d.kpi(s, TOP, p['kpi'])
    xa = [C[k] for k in (1, 2, 3, 5, 9, 11)]
    xb = [X0, C[4] - 3, C[6] - 4, C[8] - 2, C[12]]
    xc, xd = [X0, SP], [C[7], C[8] + 1.2]
    a, b, c, e = p['areas'], p['decisions'], p['changes'], p['next']
    n = max(len(c), len(e))
    pad = lambda rows, k: rows + [[''] * k] * (n - len(rows))
    h = fit_rows(d, p['title'], [(a, xa, X1), (b, xb, X1), ([list(u) + list(v) for u, v in zip(pad(c, 2), pad(e, 2))], xc + xd, X1)], 3 * TH + 2 * HD + 2 * GAP, top=y)
    d.tbl(s, y, xa, X1, ['분야', '상태', '공정률 계획/실제', '이번 주', '다음 주', '고객 확인'], a, h[0], status=1, bold0=True, name='분야별 현황 표')
    y += TH + sum(h[0]) + GAP
    y = d.head(s, X0, y, '고객 결정 필요', ORANGE)
    d.tbl(s, y, xb, X1, ['결정할 일', '이유', '근거', '영향(늦을 때)', '기한'], b, h[1], bold0=True, name='결정 필요 표')
    y += TH + sum(h[1]) + GAP
    d.head(s, X0, y, '이슈 변화')
    y2 = d.head(s, C[7], y, '다음 주 주요 일정')
    d.tbl(s, y2, xc, C[7] - 2, ['No', '지난주와 달라진 점'], c, h[2][:len(c)], name='이슈 변화 표')
    d.tbl(s, y2, xd, X1, ['날짜', '일정'], e, h[2][:len(e)], name='다음 주 일정 표')


SP = 8.4


def work(d, p):
    s = d.add('본문', p['title'], p['sub'])
    xa = [X0, 7.4, 14.8, 36.4, C[6] - 1.4, C[7] - 1, C[11], C[12]]
    xb = [X0, 7.4, 14.8, 30.4, 46.8, 62.6, C[11], C[12]]
    rows = [[str(i), f'**{w[0]}**'] + list(w[1:]) for i, w in enumerate(p['rows'], 1)]
    carry = p.get('carry', [])
    h = fit_rows(d, p['title'], [(rows, xa, X1), (carry, xb, X1)], TH + ((TH + HD + GAP) if carry else 0))
    g = d.tbl(s, TOP, xa, X1, ['No', '분야', '이번 주에 한 일', '진척', '상태', '다음 주에 할 일', '기한', '담당'], rows, h[0], 'lllrllll', status=4, name='금주 실적·차주 계획 표')
    for q in range(len(rows) + 1):
        border(g.table.cell(q, 4), 'lnR', .06, RULE)
        border(g.table.cell(q, 5), 'lnL', .06, RULE)
    if carry:
        y = d.head(s, X0, TOP + TH + sum(h[0]) + GAP, p.get('carry_title', '남은 작업: 이유·근거·영향'), w=70)
        d.tbl(s, y, xb, X1, ['No', '분야', '남은 작업', '이유', '근거', '영향', '기한', '담당'], carry, h[1], name='남은 작업 표')


def gantt(d, p):
    """본문 간트: 간트 + 표시 모음 + 마일스톤 + 차이가 난 이유. detail이면 간트만 크게."""
    s = d.add('본문', p['title'], p['sub'])
    if p.get('kind'):
        d.kind(s, p['kind'])
    detail = p.get('detail')
    n = (1 if p.get('total') else 0) + sum(1 if t.get('group') or not ((t.get('actual') or 0) > 0 or monday(t['start']) <= monday(p['report_week'])) else 2 for t in p['tasks'])
    lg = 1.62
    ms, why = p.get('milestones', []), p.get('reasons', [])
    low = []
    xr = [X0, 7.2, 27, 46, 64.5, C[12]]
    if detail and why:
        low = fit_rows(d, p['title'], [(why, xr, X1)], 0, top=0, bottom=99, cap=.4)[0]
    if not detail:
        xm, xw = [X0, 11.4, 19.6], [C[4], 30.7, 45.3, 58, 70.4, C[12]]
        k = max(len(ms), len(why))
        m2, w2 = ms + [[''] * 3] * (k - len(ms)), why + [[''] * 6] * (k - len(why))
        low = fit_rows(d, p['title'], [([list(a) + list(b) for a, b in zip(m2, w2)], xm + xw, X1)], 0, top=0, bottom=99, cap=.6)[0]
        base = 1.7 if sum(low) > 6.9 else 0      # 아래 표가 두 줄이면 여백을 줄여 간트에 자리를 준다
        low = [max(v - (.6 if base else 0), 1.58) for v in low]
    under = GAP - .3 + HD + TH + sum(low) if low else 0
    r = (BOT - TOP - 2.75 - .35 - lg - under) / n
    if r < MIN_R:
        d.warn.append(f'"{p["title"]}": 간트 {n}행은 한 쪽에 들어가지 않는다(한 행 {r:.2f} < {MIN_R}). 끝난 작업을 빼거나 상세 간트로 나눈다.')
    marks = sum(1 for t in p['tasks'] if t.get('no'))
    if marks > 3:
        d.warn.append(f'"{p["title"]}": 번호 강조가 {marks}개다. 한 쪽 3개까지만 쓴다.')
    y, _ = d.gantt(s, TOP, p, min(r, 2.3), name='상세 간트' if detail else '간트', name_w=11.6 if detail else 8.2, detail=detail, per_w=8.8 if detail else 7.7)
    y = d.legend(s, y + .35, lg, items=d.used)
    y += GAP - .3
    if detail:
        if why:
            y = d.head(s, X0, y, '차이가 난 이유와 만회')
            d.tbl(s, y, xr, X1, ['', '이유', '근거', '영향', '만회 조치', '기한'], why, low, name='지연 사유·만회 표')
        return
    y2 = d.head(s, X0, y, '마일스톤')
    d.tbl(s, y2, xm, C[4] - 2, ['이름', '계획', '예상'], ms, low[:len(ms)], name='마일스톤 표')
    d.head(s, C[4], y, '차이가 난 이유와 만회')
    d.tbl(s, y2, xw, X1, ['', '이유', '근거', '영향', '만회 조치', '기한'], why, low[:len(why)], name='지연 사유·만회 표')


ISS_X = [X0, SP, 21.6, 35.4, 48.6, 61.4, C[10], C[11], C[12]]
ISS_C = ['No', '이슈', '이유', '근거', '영향', '조치', '담당', '기한', '상태']
ACT_X = [X0, SP, C[4], 38.4, C[9], C[10], C[11], C[12]]
ACT_C = ['No', '할 일', '관련', '지금 상황', '요청일', '담당(소속)', '기한', '상태']


def issues(d, p):
    s = d.add('본문', p['title'], p['sub'])
    h = fit_rows(d, p['title'], [(p['issues'], ISS_X, X1), (p['actions'], ACT_X, X1)], 2 * HD + 2 * TH + GAP)
    y = d.head(s, X0, TOP, '이슈·리스크')
    d.tbl(s, y, ISS_X, X1, ISS_C, p['issues'], h[0], status=8, name='이슈·리스크 표')
    y = d.head(s, X0, y + TH + sum(h[0]) + GAP, '할 일')
    d.tbl(s, y, ACT_X, X1, ACT_C, p['actions'], h[1], status=7, name='할 일 표')


def _stock_rows(st):
    rows = [[a, str(n), str(i), str(o), str(m), f'{round(i / n * 100)}%'] for a, n, i, o, m in st]
    t = [sum(x[k] for x in st) for k in (1, 2, 3, 4)]
    return rows + [['**합계**'] + [f'**{v}**' for v in t] + [f'**{round(t[1] / t[0] * 100)}%**']]


STOCK_C = ['분류', '전체', '입고', '발주(미입고)', '미발주', '입고율']
LATE_C = ['품목', '이유', '입고 예정', '조치']


def material(d, p):
    s = d.add('본문', p['title'], p['sub'])
    xs = [X0, 18, 23.6, 29.2, 37.6, 43.2]
    rows = p.get('stock_text') or _stock_rows(p['stock'])
    xr = [X0, SP, 23.6, 38, C[6] + 5.6, 65.4, C[11], C[12]]
    xl, xt = [X0, 18, 30.6, 37.6], [C[7], C[8], C[11] - 5.4]
    lt, tk = p['late'], p['talks']
    n = max(len(lt), len(tk))
    pad = lambda a, k: a + [[''] * k] * (n - len(a))
    h = fit_rows(d, p['title'], [(rows, xs, C[7] - 2), (p['requests'], xr, X1), ([list(a) + list(b) for a, b in zip(pad(lt, 4), pad(tk, 3))], xl + xt, X1)], 3 * HD + 3 * TH + 2 * GAP)
    r = max(h[0])
    y = d.head(s, X0, TOP, '자재 입고·발주(품목 수)')
    d.tbl(s, y, xs, C[7] - 2, STOCK_C, rows, r, 'lrrrrr', name='자재 현황 표')
    w, lab, hh = 45, 10.2, TH + len(p['stock']) * r + .4
    gf = d_bar(d, s, C[7], y, w, hh, [m[0] for m in p['stock']], [('입고', [m[2] for m in p['stock']]), ('발주(미입고)', [m[3] for m in p['stock']]), ('미발주', [m[4] for m in p['stock']])], [DARK, 'BDB5AC', GR], '자재 입고·발주 차트')
    bar_align(gf, lab / w, TH / hh, len(p['stock']) * r / hh)
    legend_left(gf, (lab - .4) / w, .02, .62, 1.6 / hh)
    y = d.head(s, X0, y + TH + len(rows) * r + GAP, '고객 요청', ORANGE)
    d.tbl(s, y, xr, X1, ['No', '요청', '이유', '근거', '영향(늦을 때)', '받는 곳', '기한', '상태'], p['requests'], h[1], status=7, name='요청 표')
    y += TH + sum(h[1]) + GAP
    y2 = d.head(s, X0, y, '납기 주의 품목')
    d.tbl(s, y2, xl, C[7] - 2, LATE_C, lt, h[2][:len(lt)], name='납기 주의 품목 표')
    d.head(s, C[7], y, '최근 협의 결과')
    d.tbl(s, y2, xt, X1, ['날짜', '내용', '결과'], tk, h[2][:len(tk)], name='협의 결과 표')


def divider(d, p):
    s = d.add('구분')
    q = {x.placeholder_format.idx: x for x in s.placeholders}
    d.rich(q[1].text_frame, p['label'])
    d.rich(q[0].text_frame, p['title'])
    d.rich(q[2].text_frame, p.get('text', ''))


# ======================================================================= 차트
def chart_font(ch, pt=10.5):
    ch.font.size, ch.font.name, ch.font.color.rgb = Pt(pt), FONT, rgb(DARK)
    for rPr in ch._chartSpace.find(qn('c:txPr')).iter(qn('a:defRPr')):
        for tag in ('ea', 'cs'):
            el = rPr.find(qn(f'a:{tag}'))
            if el is None:
                el = etree.SubElement(rPr, qn(f'a:{tag}'))
            el.set('typeface', FONT)


def plot_layout(ch, x, y, w, h):
    pa = ch._chartSpace.find(qn('c:chart')).find(qn('c:plotArea'))
    old = pa.find(qn('c:layout'))
    if old is not None:
        pa.remove(old)
    pa.insert(0, etree.fromstring('<c:layout xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart"><c:manualLayout><c:layoutTarget val="inner"/><c:xMode val="edge"/><c:yMode val="edge"/>'
                                  f'<c:x val="{x:.5f}"/><c:y val="{y:.5f}"/><c:w val="{w:.5f}"/><c:h val="{h:.5f}"/></c:manualLayout></c:layout>'))


def legend_left(gf, x, y, w, h):
    lg = gf.chart._chartSpace.find(qn('c:chart')).find(qn('c:legend'))
    old = lg.find(qn('c:layout'))
    if old is not None:
        lg.remove(old)
    lg.find(qn('c:legendPos')).addnext(etree.fromstring(
        '<c:layout xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart"><c:manualLayout><c:xMode val="edge"/><c:yMode val="edge"/>'
        f'<c:x val="{x}"/><c:y val="{y}"/><c:w val="{w}"/><c:h val="{h}"/></c:manualLayout></c:layout>'))


def d_bar(d, s, x, y, w, h, cats, series, colors, name, horizontal=True):
    cd = CategoryChartData()
    cd.categories = cats
    for nm, v in series:
        cd.add_series(nm, v)
    gf = s.shapes.add_chart(XL_CHART_TYPE.BAR_STACKED if horizontal else XL_CHART_TYPE.COLUMN_CLUSTERED, E(x), E(y), E(w), E(h), cd)
    gf.name = name
    ch = gf.chart
    chart_font(ch)
    ch.has_legend = len(series) > 1
    if ch.has_legend:
        ch.legend.position, ch.legend.include_in_layout = XL_LEGEND_POSITION.TOP, False
    pl = ch.plots[0]
    pl.gap_width = 70
    if horizontal:
        pl.overlap = 100
        ch.category_axis.reverse_order = True
    for ser, col in zip(pl.series, colors):
        ser.format.fill.solid()
        ser.format.fill.fore_color.rgb = rgb(col)
        ser.format.line.fill.background()
    ch.category_axis.format.line.color.rgb = rgb('A3A09B')
    ch.category_axis.major_tick_mark = XL_TICK_MARK.NONE
    va = ch.value_axis
    va.has_major_gridlines = False
    va.minimum_scale = 0
    va.format.line.fill.background()
    axis_child(va._element, 'c:tickLblPos', 'none')
    return gf


def ser_label(ser, color='FFFFFF', fmt='0;-0;;@'):
    dl = ser.data_labels
    dl.show_value = True
    dl.font.size, dl.font.bold, dl.font.color.rgb = Pt(10.5), True, rgb(color)
    dl.number_format, dl.number_format_is_linked = fmt, False


def bar_align(gf, lx, ty, ph, keep=(0,)):
    ch = gf.chart
    plot_layout(ch, lx, ty, 1 - lx - .01, ph)
    for i, ser in enumerate(ch.plots[0].series):
        if i in keep:
            ser_label(ser, INK if i and len(keep) > 1 else 'FFFFFF')


# ======================================================================= 인포그래픽
def calendar2w(d, p):
    s = d.add('본문', p['title'], p['sub'])
    d.kind(s, '주간 일정표(2주)')
    step = (C[11] - 15) / 5
    xs = [X0] + [15 + i * step for i in range(5)] + [C[11], C[11] + (X1 - C[11]) / 2]
    h = fit_rows(d, p['title'], [(w['rows'], xs, X1) for w in p['weeks']], 2 * HD + 2 * TH + GAP, cap=2.4)
    y = TOP
    for w, hh in zip(p['weeks'], h):
        mon = day(w['monday'])
        y = d.head(s, X0, y, w['name'])
        fl = {}
        for i in range(7):
            q = str(mon + datetime.timedelta(days=i))
            if q in p.get('off', []) or i > 4:
                fl.update({(k, i + 1): 'F1EFEC' for k in range(1, len(w['rows']) + 1)})
            if q == p.get('today'):                    # 오늘: 진한 회색 칸과 굵은 글씨(주황은 고객 결정·요청에만 쓴다)
                fl.update({(k, i + 1): TINT for k in range(len(w['rows']) + 1)})
                w['rows'] = [r[:i + 1] + [f'**{r[i + 1]}**'] + r[i + 2:] for r in w['rows']]
        lab = w.get('labels') or [f'{a} {md(mon + datetime.timedelta(days=i))}' for i, a in enumerate('월화수목금토일')]
        d.tbl(s, y, xs, X1, ['구분'] + lab, w['rows'], hh, fills=fl, bold0=True, name=f"주간 일정표 {w['name']}")
        y += TH + sum(hh) + GAP


def month(d, p):
    s = d.add('본문', p['title'], p['sub'])
    d.kind(s, '월간 일정표')
    y0, m0 = p['year'], p['month']
    first = datetime.date(y0, m0, 1)
    last = (datetime.date(y0 + m0 // 12, m0 % 12 + 1, 1) - datetime.timedelta(days=1)).day
    cells = [''] * first.weekday() + [str(i) for i in range(1, last + 1)]
    cells += [''] * (-len(cells) % 7)
    ev, key, off = p['events'], p.get('key', []), p.get('off', [])
    rows, fl = [], {}
    for wi in range(len(cells) // 7):
        rr = []
        for di in range(7):
            c = cells[wi * 7 + di]
            big = c and int(c) in key
            rr.append('\n'.join([f'**{c}**'] + [f'**{v}**' if big else v for v in ev.get(c, [])]) if c else '')
            if big:
                fl[(wi + 1, di)] = TINT
            elif c and (di >= 5 or int(c) in off):
                fl[(wi + 1, di)] = 'F6F5F3'
        rows.append(rr)
    st = (C[11] - X0) / 5
    t = d.tbl(s, TOP, [X0 + i * st for i in range(5)] + [C[11], C[11] + (X1 - C[11]) / 2], X1, list('월화수목금토일'), rows, (BOT - TOP - TH) / len(rows), fills=fl, name=f'월간 일정표 {y0}년 {m0}월')
    for k in range(1, len(rows) + 1):
        for c in range(7):
            cell = t.table.cell(k, c)
            cell.vertical_anchor = MSO_ANCHOR.TOP
            cell._tc.tcPr.set('marT', str(E(.5)))
            if c:
                border(t.table.cell(k, c - 1), 'lnR', .05, 'E7E4DF')
                border(cell, 'lnL', .05, 'E7E4DF')


def _gantt_book(tasks, first, now_k):
    """간트(차트)의 데이터 시트. 고치는 칸은 노란 칸(실제 %, 이번 주)뿐이고 막대는 수식으로 바뀐다."""
    buf = io.BytesIO()
    wb = xlsxwriter.Workbook(buf, {'in_memory': True})
    ws = wb.add_worksheet('Sheet1')
    hd, inp, cal = wb.add_format({'bold': True}), wb.add_format({'bg_color': '#FFF2CC', 'border': 1}), wb.add_format({'font_color': '#7F7F7F', 'num_format': '0.0'})
    for c, t in enumerate(['작업', '시작 주', '계획 기간(주)', '진행 시작', '진행률 막대', '계획에 못 미친 주', '', '실제 %', '계획 %', '차이 %p', '', '이번 주(몇째 주)']):
        ws.write(0, c, t, hd)
    ws.write_number(1, 11, now_k + 1, inp)
    ws.write(3, 11, '노란 칸만 고친다: 실제 %(H열)와 이번 주(L2). 새 작업은 B·C열도 적는다.')
    out = []
    for i, (nm, st, du, act) in enumerate(tasks, 1):
        r = i + 1
        past = max(0, min(now_k + 1 - st, du))
        e = du * act / 100
        f = max(0, past - e)
        ws.write_string(i, 0, nm)
        ws.write_number(i, 1, st, inp)
        ws.write_number(i, 2, du, inp)
        ws.write_formula(i, 3, f'=B{r}', cal, st)
        ws.write_formula(i, 4, f'=C{r}*H{r}/100', cal, e)
        ws.write_formula(i, 5, f'=MAX(0,MIN($L$2-B{r},C{r})-E{r})', cal, f)
        ws.write_number(i, 7, act, inp)
        ws.write_formula(i, 8, f'=ROUND(MAX(0,MIN($L$2-B{r},C{r}))/C{r}*100,0)', cal, round(past / du * 100))
        ws.write_formula(i, 9, f'=H{r}-I{r}', cal, act - round(past / du * 100))
        out.append((st, du, st, e, f))
    ws.set_column(0, 0, 14)
    ws.set_column(1, 9, 11)
    ws.set_column(11, 11, 16)
    wb.close()
    return buf.getvalue(), out


def gantt_chart(d, p):
    s = d.add('본문', p['title'], p['sub'])
    d.kind(s, '간트(차트)')
    first, now = monday(p['start']), monday(p['report_week'])
    nw = weeks_between(p['start'], p['end'])
    now_k = (now - first).days // 7
    ts = [(t['name'], (monday(t['start']) - first).days // 7, weeks_between(t['start'], t['end']), t.get('actual') or 0) for t in p['tasks']]
    blob, vals = _gantt_book(ts, first, now_k)
    x, y, w, h = X0, TOP, C[10] - 3.6 - X0, BOT - TOP
    cd = CategoryChartData()
    cd.categories = [t[0] for t in ts]
    for i, nm in enumerate(('시작 주', '계획 기간(주)', '진행 시작', '진행률 막대', '계획에 못 미친 주')):
        cd.add_series(nm, [round(v[i], 3) for v in vals])
    gf = s.shapes.add_chart(XL_CHART_TYPE.BAR_STACKED, E(x), E(y), E(w), E(h), cd)
    gf.name = '간트(겹침 막대 차트)'
    ch = gf.chart
    ch.part.chart_workbook.update_from_xlsx_blob(blob)
    ch.has_legend = False
    chart_font(ch)
    pl = ch.plots[0]
    pl.gap_width, pl.overlap = 35, 100
    for ser, col in zip(pl.series, [None, PLAN, None, DARK, LATE]):
        ser.format.line.fill.background()
        if col is None:
            ser.format.fill.background()
        else:
            ser.format.fill.solid()
            ser.format.fill.fore_color.rgb = rgb(col)
    ca, va = ch.category_axis, ch.value_axis
    ca.reverse_order = True
    ca.format.line.fill.background()
    ca.tick_labels.font.size = Pt(10.5)
    va.minimum_scale, va.maximum_scale, va.major_unit = 0, nw, 1
    va.has_major_gridlines = True
    va.major_gridlines.format.line.color.rgb, va.major_gridlines.format.line.width = rgb('E7E4DF'), Pt(.5)
    va.format.line.fill.background()
    axis_child(va._element, 'c:tickLblPos', 'none')
    pa = ch._chartSpace.find(qn('c:chart')).find(qn('c:plotArea'))      # 진행 계열을 보조 축으로 옮겨 계획 막대 안쪽에 겹친다
    b1 = pa.find(qn('c:barChart'))
    b2 = copy.deepcopy(b1)
    for i, e in enumerate(b1.findall(qn('c:ser'))):
        if i >= 2:
            b1.remove(e)
    for i, e in enumerate(b2.findall(qn('c:ser'))):
        if i < 2:
            b2.remove(e)
    b2.find(qn('c:gapWidth')).set('val', '190')
    ids = dict(zip([a.get('val') for a in b1.findall(qn('c:axId'))], ('50001', '50002')))
    for a in b2.findall(qn('c:axId')):
        a.set('val', ids[a.get('val')])
    b1.addnext(b2)
    last = pa.findall(qn('c:valAx'))[-1]
    for ax in (pa.find(qn('c:valAx')), pa.find(qn('c:catAx'))):
        n = copy.deepcopy(ax)
        for t in ('c:axId', 'c:crossAx'):
            n.find(qn(t)).set('val', ids[n.find(qn(t)).get('val')])
        n.find(qn('c:delete')).set('val', '1')
        gl = n.find(qn('c:majorGridlines'))
        if gl is not None:
            n.remove(gl)
        last.addnext(n)
    top, foot, lab = 3.4, 3.4, 8.5
    plot_layout(ch, lab / w, top / h, 1 - lab / w - .005, (h - top - foot) / h)
    px, pw, py, phh = x + lab, w * (1 - lab / w - .005), y + top, h - top - foot
    months, q = [], first
    for k in range(nw):
        q = first + datetime.timedelta(weeks=k)
        if not months or q.month != months[-1][0]:
            months.append((q.month, k))
    for i, (m, k) in enumerate(months):
        if (months[i + 1][1] if i + 1 < len(months) else nw) - k > 1:
            d.text(s, px + pw * k / nw, y, 5, 1.4, p.get('month_text') or f'{m}월', 10.5, DARK, True)
    for k in range(0, nw, 2):
        d.text(s, px + pw * k / nw, y + 1.6, pw / nw * 2, 1.3, p.get('week_text') or f'{(first + datetime.timedelta(weeks=k)).isocalendar()[1]}주', 9, GR)
    g = s.shapes.add_group_shape()
    g.name = '이번 주 표시'
    tx = px + pw * (now_k + 1) / nw
    ln = g.shapes.add_connector(1, E(tx), E(py - .3), E(tx), E(py + phh + 1.4))
    ln.line.color.rgb, ln.line.width = rgb(INK), Pt(1.5)
    plain(ln)
    tb = g.shapes.add_textbox(E(tx - 5), E(py + phh + 1.5), E(10), E(1.5))
    tb.text_frame.margin_left = tb.text_frame.margin_right = tb.text_frame.margin_top = tb.text_frame.margin_bottom = 0
    d.rich(tb.text_frame, p.get('now_text') or f'이번 주 {now.month}. {now.day}.', 10.5, INK, True, PP_ALIGN.CENTER)
    for m in p.get('milestones', []):
        mx = px + pw * ((day(m['date']) - first).days + 1) / 7 / nw
        dm = s.shapes.add_shape(4, E(mx - .55), E(py + phh + .2), E(1.1), E(1.1))
        dm.fill.solid()
        dm.fill.fore_color.rgb = rgb(INK)
        dm.line.fill.background()
        dm.shadow.inherit = False
        dm.name = f"마일스톤 {m['name']}"
        d.text(s, min(mx - 5, px + pw - 8.6), py + phh + 1.5, 10, 1.4, m['name'], 10.5, INK, True, PP_ALIGN.CENTER, f"마일스톤 이름 {m['name']}")
    rows, fl = [], {}
    for i, t in enumerate(p['tasks'], 1):
        pr = progress(t, now)
        on = pr['actual'] > 0 or monday(t['start']) <= now
        rows.append(t.get('text') or [f"{pr['plan']}%", f"{pr['actual']}%" if on else '-', diff_text(pr['plan'], pr['actual']) if on else '-', t['status']])
        if '▼' in rows[-1][2]:
            rows[-1][2] = f'**{rows[-1][2]}**'
            fl[(i, 2)] = 'F7EFD2' if t['status'] != '지연' else 'F6DEDC'
    d.tbl(s, TOP + top - TH, [C[10] - 3, C[10] + 2.2, C[10] + 7.2, C[12] - .2], X1, ['계획', '실제', '차이', '상태'], rows, phh / len(rows), 'rrrl', status=3, fills=fl, name='간트 진행률 표')


def scurve(d, p):
    s = d.add('본문', p['title'], p['sub'])
    d.kind(s, '공정률 곡선')
    H, w = BOT - TOP, C[7] - 2 - X0
    first = monday(p['start'])
    wk = [(first + datetime.timedelta(weeks=k)).isocalendar()[1] for k in range(len(p['plan']))]
    cd = CategoryChartData()
    cd.categories = [p.get('week_text') or f'{k}주' for k in wk]
    cd.add_series('계획', p['plan'])
    cd.add_series('실제', p['actual'] + [None] * (len(p['plan']) - len(p['actual'])))
    gf = s.shapes.add_chart(XL_CHART_TYPE.LINE, E(X0), E(TOP), E(w), E(H), cd)
    gf.name = '공정률 곡선'
    ch = gf.chart
    chart_font(ch)
    ch.has_legend = True
    ch.legend.position, ch.legend.include_in_layout, ch.legend.font.size = XL_LEGEND_POSITION.TOP, False, Pt(10.5)
    for ser, col, wd, dash in zip(ch.plots[0].series, ('8A8782', INK), (1.75, 2.5), (1, 0)):
        ser.format.line.color.rgb, ser.format.line.width, ser.smooth = rgb(col), Pt(wd), False
        ser.marker.style = XL_MARKER_STYLE.NONE
        if dash:
            ser.format.line._get_or_add_ln().append(etree.fromstring(f'<a:prstDash {NS} val="dash"/>'))
    va, ca = ch.value_axis, ch.category_axis
    va.minimum_scale, va.maximum_scale, va.major_unit = 0, 100, 25
    va.major_gridlines.format.line.color.rgb = rgb('E2DFDA')
    va.format.line.fill.background()
    va.tick_labels.number_format, va.tick_labels.number_format_is_linked = '0"%"', False
    ca.format.line.color.rgb = rgb('A3A09B')
    axis_child(ca._element, 'c:tickLblSkip', '3')
    n = len(p['actual'])
    pick = range(max(0, n - 6), n)
    vals = p.get('values') or [[f'{wk[k]}주', f"{p['plan'][k]}%", f"{p['actual'][k]}%", diff_text(p['plan'][k], p['actual'][k])] for k in pick]
    xw = [C[7], C[7] + 4.8, C[7] + 17.6, C[7] + 30.4]
    h = fit_rows(d, p['title'], [(vals, [C[7], 62, 74, 85], X1), (p['reasons'], xw, X1)], 2 * HD + 2 * TH + GAP)
    y = d.head(s, C[7], TOP, '최근 6주')
    d.tbl(s, y, [C[7], 62, 74, 85], X1, ['주차', '계획', '실제', '차이'], vals, h[0], 'lrrr', name='공정률 값 표')
    y = d.head(s, C[7], y + TH + sum(h[0]) + GAP, '차이가 난 이유')
    d.tbl(s, y, xw, X1, ['작업', '이유', '근거', '영향·조치'], p['reasons'], h[1], bold0=True, name='차이 이유 표')


def stages(d, p):
    s = d.add('본문', p['title'], p['sub'])
    d.kind(s, '단계 흐름')
    n, gap, hh = len(p['flow']), .4, 8.6
    bw = (X1 - X0 - gap * (n - 1)) / n
    for i, (nm, txt, per, st) in enumerate(p['flow']):
        q = s.shapes.add_shape(52 if i else 51, E(X0 + i * (bw + gap)), E(TOP), E(bw + (1.2 if i < n - 1 else 0)), E(hh))
        q.name = f'단계 {nm}'
        live = st in ('정상', '주의', '지연')
        q.fill.solid()
        q.fill.fore_color.rgb = rgb(DARK if st == '완료' else ('FFFFFF' if live else 'ECEAE6'))
        q.line.color.rgb, q.line.width = rgb(ST[st] if live else RULE), Pt(1.5 if live else .75)
        q.shadow.inherit = False
        q.adjustments[0] = .32
        tf = q.text_frame
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        d.rich(tf, [f'**{nm}**', txt, per], 12, 'FFFFFF' if st == '완료' else INK, None, PP_ALIGN.CENTER)
        for k, pp in enumerate(tf.paragraphs[1:]):
            for r in pp.runs:
                r.font.size = Pt(10.5)
                r.font.color.rgb = rgb('D9D5CF' if st == '완료' else (INK if live and not k else GR))
    y = TOP + hh + GAP
    xs = [X0, C[2], 24, C[6] - 1, C[9], C[12]]
    h = fit_rows(d, p['title'], [(p['rows'], xs, X1)], TH, top=y, cap=3)
    d.tbl(s, y, xs, X1, ['단계', '기간', '완료 기준', '지금 상황(근거)', '다음 단계로 넘어갈 조건', '상태'], p['rows'], h[0], status=5, bold0=True, name='단계 기준 표')


def risk(d, p):
    s = d.add('본문', p['title'], p['sub'])
    d.kind(s, '이슈·리스크 표')
    wr = C[10] - 2
    xs, xb = [X0, 7.2, 20.4, 34.4, 47.4, 60.2, 66.2], [X0, C[2], C[5], C[8]]
    h = fit_rows(d, p['title'], [(p['rows'], xs, wr), (p['scale'], xb, X1)], 2 * TH + HD + GAP, cap=3)
    d.tbl(s, TOP, xs, wr, ['No', '이슈', '이유', '근거', '영향', '기한', '상태'], p['rows'], h[0], status=6, name='이슈·리스크 표')
    y = d.head(s, X0, TOP + TH + sum(h[0]) + GAP, '영향·가능성 기준')
    d.tbl(s, y, xb, X1, ['등급', '영향', '가능성', '대응'], p['scale'], h[1], bold0=True, name='위험 기준 표')
    sz = min(TH + sum(h[0]) - 4.6, 19)
    x, y, cell = X1 - sz + .15, TOP + 1.7, sz / 3
    for r in range(3):
        for c in range(3):
            b = s.shapes.add_shape(1, E(x + c * cell), E(y + (2 - r) * cell), E(cell - .15), E(cell - .15))
            b.fill.solid()
            b.fill.fore_color.rgb = rgb(['F1EFEC', 'F7EFD2', 'F6DEDC'][0 if r + c <= 1 else (1 if r + c == 2 else 2)])
            b.line.fill.background()
            b.shadow.inherit = False
            b.name = '위험 칸'
    for k, r, c in p['map']:
        r, c = '소중대'.index(r), ['낮음', '중간', '높음'].index(c)
        o = s.shapes.add_shape(9, E(x + c * cell + cell / 2 - .9), E(y + (2 - r) * cell + cell / 2 - .9), E(1.8), E(1.8))
        o.fill.solid()
        o.fill.fore_color.rgb = rgb(INK)
        o.line.fill.background()
        o.shadow.inherit = False
        tf = o.text_frame
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        d.rich(tf, k, 10.5, 'FFFFFF', True, PP_ALIGN.CENTER)
        o.name = f'이슈 {k} 위치'
    for i, l in enumerate(('낮음', '중간', '높음')):
        d.text(s, x + i * cell, y + sz + .2, cell, 1.3, l, 10.5, GR, algn=PP_ALIGN.CENTER)
        d.text(s, x - 2.4, y + (2 - i) * cell + cell / 2 - .7, 2, 1.3, '소중대'[i], 10.5, GR, algn=PP_ALIGN.RIGHT)
    d.text(s, x, y + sz + 1.6, sz, 1.3, '가능성 →', 10.5, GR, True, PP_ALIGN.CENTER)
    d.text(s, x - 2.4, y - 1.6, 6, 1.3, '영향 ↑', 10.5, GR, True)


def actions(d, p):
    s = d.add('본문', p['title'], p['sub'])
    d.kind(s, '할 일 표')
    o = p['owners']
    xs = [C[1], C[5], C[9]][:len(o)]
    h = fit_rows(d, p['title'], [(p['rows'], ACT_X, X1), ([[v for _, v in o]], xs, X1)], 2 * TH + HD + GAP, cap=2)
    d.tbl(s, TOP, ACT_X, X1, ACT_C, p['rows'], h[0], status=7, name='할 일 표')
    y = d.head(s, X0, TOP + TH + sum(h[0]) + GAP, '담당별 열린 일')
    d.tbl(s, y, xs, X1, [k for k, _ in o], [[v for _, v in o]], h[1], name='담당별 표')


def stock(d, p):
    s = d.add('본문', p['title'], p['sub'])
    d.kind(s, '자재 입고·발주 현황')
    rows = p.get('stock_text') or _stock_rows(p['stock'])
    xs, xl, xo = [C[7], C[8] + 4.2, 68.4, 73.6, 82, 88.4], [C[7], 64.6, 76, 83.4], [C[7], 64.6, 76, 83.4]
    H = BOT - TOP
    h = fit_rows(d, p['title'], [(rows, xs, X1), (p['late'], xl, X1), (p['open'], xo, X1)], 3 * TH + 2 * HD + 2 * GAP)
    d.tbl(s, TOP, xs, X1, STOCK_C, rows, h[0], 'lrrrrr', name='자재 현황 표')
    st = p['stock']
    gf = d_bar(d, s, X0, TOP, 45, H, [m[0] for m in st], [('입고', [m[2] for m in st]), ('발주(미입고)', [m[3] for m in st]), ('미발주', [m[4] for m in st])], [DARK, 'BDB5AC', GR], '자재 입고·발주 차트')
    bar_align(gf, 10.8 / 45, TH / H, 1 - TH / H)
    legend_left(gf, 10.4 / 45, .008, .62, 1.6 / H)
    y = d.head(s, C[7], TOP + TH + sum(h[0]) + GAP, '납기 주의 품목')
    d.tbl(s, y, xl, X1, LATE_C, p['late'], h[1], name='납기 주의 품목 표')
    y = d.head(s, C[7], y + TH + sum(h[1]) + GAP, '남은 발주')
    d.tbl(s, y, xo, X1, ['분류', '이유', '기한', '담당'], p['open'], h[2], name='남은 발주 표')


def inspection(d, p):
    s = d.add('본문', p['title'], p['sub'])
    d.kind(s, '검사 결과')
    it = p['items']
    t = [sum(x[k] for x in it) for k in (1, 2, 3, 4)]
    rows = p.get('text') or [[a, str(k), str(c), str(e), str(f), f'{round(c / k * 100)}%'] for a, k, c, e, f in it] + [['**합계**'] + [f'**{v}**' for v in t] + [f'**{round(t[1] / t[0] * 100)}%**']]
    xs, xb = [X0, 18.6, 25.4, 30.6, 35.8, 42.4], [X0, 20.6, 37, 53, 69, C[11], C[12]]
    h = fit_rows(d, p['title'], [(rows, xs, C[7] - 2), (p['fixes'], xb, X1)], 2 * TH + HD + GAP)
    r = max(h[0])
    d.tbl(s, TOP, xs, C[7] - 2, ['검사 항목', '항목 수', '합격', '보완', '미실시', '합격률'], rows, r, 'lrrrrr', name='검사 결과 표')
    hh = TH + len(it) * r + .4
    gf = d_bar(d, s, C[7], TOP, 45, hh, [q[0] for q in it], [('합격', [q[2] for q in it]), ('보완', [q[3] for q in it]), ('미실시', [q[4] for q in it])], [ST['정상'], ST['주의'], 'BDB5AC'], '검사 결과 차트')
    bar_align(gf, 13.6 / 45, TH / hh, len(it) * r / hh, keep=(0, 1, 2))
    legend_left(gf, 13.2 / 45, .02, .45, 1.6 / hh)
    y = d.head(s, X0, TOP + TH + len(rows) * r + GAP, '보완 항목')
    d.tbl(s, y, xb, X1, ['보완할 내용', '이유', '근거', '영향', '조치(담당)', '기한', '상태'], p['fixes'], h[1], status=6, name='보완 항목 표')


def changes(d, p):
    s = d.add('본문', p['title'], p['sub'])
    d.kind(s, '변경 이력')
    xa, xb = [X0, 9.4, 15.6, 33, 49, 64, C[11] - .6, C[12]], [X0, C[2], C[8], C[11], C[12]]
    h = fit_rows(d, p['title'], [(p['rows'], xa, X1), (p['steps'], xb, X1)], 2 * HD + 2 * TH + GAP, cap=1.8)
    y = d.head(s, X0, TOP, '변경 이력')
    d.tbl(s, y, xa, X1, ['개정', '일자', '변경 내용', '이유', '근거', '영향', '요청', '승인'], p['rows'], h[0], name='변경 이력 표')
    y = d.head(s, X0, y + TH + sum(h[0]) + GAP, p.get('steps_title', '처리 순서'))
    d.tbl(s, y, xb, X1, ['순서', '할 일', '담당', '날짜', '상태'], p['steps'], h[1], status=4, name='변경 처리 순서 표')


def org(d, p):
    s = d.add('본문', p['title'], p['sub'])
    d.kind(s, '조직·연락 체계')
    low = 2.4
    y3 = BOT - len(p['meetings']) * low - TH - HD
    h = y3 - GAP - TOP
    bw = C[3] - 2 - C[1]
    lx, rx, y0 = C[1], C[7] - 2 - bw, TOP + 1.9
    bh, step = 3.9, (h - 1.9 - 3.9) / 4
    for x, ttl, ppl in ((lx, p['left_name'], p['left']), (rx, p['right_name'], p['right'])):
        d.head(s, x, TOP, ttl, w=bw)
        for i, (a, c) in enumerate(ppl[:5]):
            q = s.shapes.add_shape(1, E(x), E(y0 + i * step), E(bw), E(bh))
            q.fill.solid()
            q.fill.fore_color.rgb = rgb('FFFFFF' if i else DARK)
            q.line.color.rgb, q.line.width = rgb('BDB5AC' if i else DARK), Pt(.75)
            q.shadow.inherit = False
            tf = q.text_frame
            tf.margin_top = tf.margin_bottom = 0
            tf.vertical_anchor = MSO_ANCHOR.MIDDLE
            d.rich(tf, [f'**{a}**', c], 10.5, INK if i else 'FFFFFF', None, PP_ALIGN.CENTER)
            q.name = f'조직 {a}'
    ln = s.shapes.add_connector(1, E(lx + bw), E(y0 + bh / 2), E(rx), E(y0 + bh / 2))
    ln.line.color.rgb, ln.line.width, ln.name = rgb(INK), Pt(1.25), '공식 창구 선'
    plain(ln)
    d.text(s, lx + bw + .4, y0 + bh / 2 - 1.7, rx - lx - bw - .8, 1.4, '주간 회의, 공식 창구', 10.5, INK, False, PP_ALIGN.CENTER)
    y = d.head(s, C[7], TOP, '사안별 창구')
    d.tbl(s, y, [C[7], 64, 73.6, 83.6], X1, ['사안', '고객 담당', '단디메카 담당', '연락 방법'], p['contacts'], (h - HD - TH) / len(p['contacts']), name='연락 체계 표')
    y = d.head(s, X0, y3, '정기 회의·보고')
    d.tbl(s, y, [X0, C[3], C[5] + 5, C[8] + 5.1], X1, ['이름', '언제', '참석·받는 곳', '다루는 내용'], p['meetings'], low, bold0=True, name='정기 회의 표')


# ======================================================================= 증빙
def sample(kind, ratio):
    """예시 파일에만 쓰는 가상의 그림. 실제 사진이 아니다."""
    W, H = 1500, int(1500 / ratio)
    im = Image.new('RGB', (W, H), (226, 223, 218))
    q = ImageDraw.Draw(im)
    a, b, c = (166, 160, 152), (190, 184, 176), (122, 117, 110)
    k = min(W, H) / 100
    cx, cy = W / 2, H * .56
    R = lambda x0, y0, x1, y1, f: q.rectangle((cx + x0 * k, cy + y0 * k, cx + x1 * k, cy + y1 * k), fill=f)
    if kind == 'chart' or kind == 'screen':
        q.rectangle((0, 0, W, H), fill=(248, 247, 245))
        for i in range(4):
            q.line((10 * k, H * (.3 + .17 * i), W - 6 * k, H * (.3 + .17 * i)), fill=(222, 218, 212), width=3)
        if kind == 'chart':
            pts = [(10 * k + (W - 18 * k) * i / 11, H * (.74 - .035 * i + .05 * (i % 3))) for i in range(12)]
            q.line(pts, fill=(61, 61, 61), width=9)
            q.line((10 * k, H * .34, W - 6 * k, H * .34), fill=(184, 50, 44), width=5)
        else:
            for i in range(6):
                q.ellipse((W * (.12 + .135 * i), H * .4, W * (.12 + .135 * i) + 11 * k, H * .4 + 11 * k), fill=c if i != 4 else (201, 154, 6))
            q.rectangle((W * .1, H * .72, W * .5, H * .78), fill=b)
    else:
        q.rectangle((0, H * .82, W, H), fill=(208, 204, 198))
        R(-52, -14, 52, 22, b)
        R(-44, -32, -12, -14, a)
        R(6, -28, 40, -14, a)
        if kind == 'before':
            for i in range(4):
                q.line((cx - 60 * k, cy + (2 + 6 * i) * k, cx + 58 * k, cy + (-4 + 7 * i) * k), fill=c, width=int(2 * k))
        elif kind == 'after':
            R(-46, 4, 46, 12, c)
        elif kind == 'part':
            q.ellipse((cx - 16 * k, cy - 14 * k, cx + 16 * k, cy + 18 * k), fill=c)
        elif kind == 'panel':
            for i in range(3):
                R(-42 + 30 * i, -8, -20 + 30 * i, 16, c)
    f = font_file(True)
    if f:
        q.text((3 * k, 3 * k), '가상 그림(예시)', font=ImageFont.truetype(f, int(5.2 * k)), fill=(110, 105, 98))
    b2 = io.BytesIO()
    im.save(b2, 'PNG')
    b2.seek(0)
    return b2


def put(d, s, idx, ev, base):
    """증빙 하나: 그림과 설명. 파일이 없으면 그림 자리를 비워 둔다(인쇄·쇼에는 안내 문구가 나오지 않는다)."""
    q = {x.placeholder_format.idx: x for x in s.placeholders}[idx]
    f = ev.get('file')
    if f:
        d.picture(s, idx, Path(base) / f, ev.get('fit'))
    elif ev.get('sample'):
        d.picture(s, idx, sample(ev['sample'], q.width / q.height), fit=False)
    if ev.get('what'):
        d.caption(s, idx + 10, [f"**증빙 {ev['no']}** {ev['what']}", ' / '.join(x for x in (ev.get('when'), ev.get('where'), f"확인 {ev['by']}" if ev.get('by') else '') if x)])


def photos(layout, kind):
    def page(d, p):
        s = d.add(layout, p['title'], p['sub'])
        d.kind(s, kind)
        for (_, idx, *_r), ev in zip(SLOTS[layout], p['evidence']):
            put(d, s, idx, ev, d.base)
        if p.get('rows'):
            y = TOP + 24.4 + .6 + CAP_H + 1.1
            xs = [X0, C[2] + 1, C[4], C[7], C[9] + 1, C[11] + 2]
            h = fit_rows(d, p['title'], [(p['rows'], xs, X1)], TH, top=y)
            d.tbl(s, y, xs, X1, ['위치', '이유', '조치', '근거', '영향', '확인'], p['rows'], h[0], bold0=True, name='증빙 설명 표')
    return page


def with_evidence(d, p):
    s = d.add('본문+증빙', p['title'], p['sub'])
    if p.get('kind'):
        d.kind(s, p['kind'])
    end = C[9] - 2
    ts = p['tables']
    xs = [[X0] + [X0 + (end - X0) * sum(t['widths'][:i]) / sum(t['widths']) for i in range(1, len(t['widths']))] for t in ts]
    h = fit_rows(d, p['title'], [(t['rows'], x, end) for t, x in zip(ts, xs)], len(ts) * (HD + TH) + (len(ts) - 1) * GAP, cap=1.8)
    y = TOP
    for t, x, hh in zip(ts, xs, h):
        y = d.head(s, X0, y, t['name'])
        d.tbl(s, y, x, end, t['cols'], t['rows'], hh, status=t['cols'].index('상태') if '상태' in t['cols'] else None, bold0=t.get('bold0', False), name=t['name'])
        y += TH + sum(hh) + GAP
    for (_, idx, *_r), ev in zip(SLOTS['본문+증빙'], p['evidence']):
        put(d, s, idx, ev, d.base)


def test(d, p):
    s = d.add('시험 증빙', p['title'], p['sub'])
    d.kind(s, '현장 시험 증빙')
    end = C[7] - 2
    xa, xb, xc = [X0, 14], [X0, 18, 27, 36, 43], [X0, 14]
    h = fit_rows(d, p['title'], [(p['setup'], xa, end), (p['results'], xb, end), (p['logic'], xc, end)], 3 * (HD + TH) + 2 * GAP, cap=1)
    y = d.head(s, X0, TOP, '시험 조건')
    d.tbl(s, y, xa, end, ['항목', '내용'], p['setup'], h[0], bold0=True, name='시험 조건 표')
    y = d.head(s, X0, y + TH + sum(h[0]) + GAP, '측정값과 판정')
    d.tbl(s, y, xb, end, ['항목', '기준', '측정값', '판정', '증빙'], p['results'], h[1], bold0=True, name='시험 결과 표')
    y = d.head(s, X0, y + TH + sum(h[1]) + GAP, '이유·영향·다음 할 일')
    d.tbl(s, y, xc, end, ['구분', '내용'], p['logic'], h[2], bold0=True, name='시험 해석 표')
    for (_, idx, x, yy, w, hh), ev in zip(SLOTS['시험 증빙'], p['evidence']):
        c = ev.get('chart')
        if c:
            q = {k.placeholder_format.idx: k for k in s.placeholders}[idx]
            q._element.getparent().remove(q._element)
            cd = CategoryChartData()
            cd.categories = c['x']
            cd.add_series(c['name'], c['y'])
            cd.add_series(c.get('limit_name', '기준'), [c['limit']] * len(c['x']))
            gf = s.shapes.add_chart(XL_CHART_TYPE.LINE_MARKERS, E(x), E(yy), E(w), E(hh), cd)
            gf.name = f"증빙 {ev['no']} 측정 그래프"
            ch = gf.chart
            chart_font(ch)
            ch.has_legend = True
            ch.legend.position, ch.legend.include_in_layout = XL_LEGEND_POSITION.TOP, False
            for ser, col, wd in zip(ch.plots[0].series, (INK, ST['지연']), (2.25, 1.5)):
                ser.format.line.color.rgb, ser.format.line.width, ser.smooth = rgb(col), Pt(wd), False
                ser.marker.style = XL_MARKER_STYLE.CIRCLE if col == INK else XL_MARKER_STYLE.NONE
                if col == INK:
                    ser.marker.size = 6
                    ser.marker.format.fill.solid()
                    ser.marker.format.fill.fore_color.rgb = rgb(INK)
                    ser.marker.format.line.fill.background()
                else:
                    ser.format.line._get_or_add_ln().append(etree.fromstring(f'<a:prstDash {NS} val="dash"/>'))
            va = ch.value_axis
            va.major_gridlines.format.line.color.rgb = rgb('E2DFDA')
            va.format.line.fill.background()
            if c.get('min') is not None:
                va.minimum_scale, va.maximum_scale = c['min'], c['max']
            ch.category_axis.format.line.color.rgb = rgb('A3A09B')
            d.caption(s, idx + 10, [f"**증빙 {ev['no']}** {ev['what']}", ' / '.join(v for v in (ev.get('when'), ev.get('where'), f"확인 {ev['by']}" if ev.get('by') else '') if v)])
        else:
            put(d, s, idx, ev, d.base)


def case(d, p):
    """사안 설명: 이유 → 근거 → 영향 → 조치·요청을 한 쪽에 잇는다."""
    s = d.add('사안 설명', p['title'], p['sub'])
    d.kind(s, '사안 설명')
    w1, x2, x3 = C[4] - 2, C[4], C[10]
    foot = HD + TH + .4 + GAP
    xa = [X0, C[8], C[10], C[11], C[12]]
    ha = fit_rows(d, p['title'], [(p['actions'], xa, X1)], 0, top=0, bottom=99, cap=.35)[0]
    y_act = BOT - HD - TH - sum(ha)
    bottom = y_act - GAP
    for x, end, n, t in ((X0, w1, 1, '이유'), (x2, x3 - 2, 2, '근거'), (x3, X1, 3, '영향')):
        d.head(s, x, TOP, f'{n}. {t}' + ('  →' if n < 3 else '  ↓'), w=end - x)
    y = TOP + HD
    h1 = fit_rows(d, p['title'], [([[f'**{a}**\n{b}'] for a, b in p['why']], [X0], w1)], TH, top=y, cap=2.2, bottom=bottom)[0]
    d.tbl(s, y, [X0], w1, ['왜 바꾸거나 늦었나'], [[f'**{a}**\n{b}'] for a, b in p['why']], h1, name='이유 표')
    xe = [x2, x2 + 4.8, x2 + 23.4]
    h2 = fit_rows(d, p['title'], [(p['proof'], xe, x3 - 2)], TH, top=y, cap=.3, bottom=22.6)[0]
    d.tbl(s, y, xe, x3 - 2, ['No', '근거 자료', '값·결과'], p['proof'], h2, name='근거 표')
    h3 = fit_rows(d, p['title'], [([[f'**{a}**\n{b}'] for a, b in p['effect']], [x3], X1)], TH, top=y, cap=2.2, bottom=bottom)[0]
    d.tbl(s, y, [x3], X1, ['일정·품질·비용·고객'], [[f'**{a}**\n{b}'] for a, b in p['effect']], h3, name='영향 표')
    c = p.get('chart')
    if c:
        gf = d_bar(d, s, x2, 24.0, C[7] - 1 - x2, bottom - 24.0, c['x'], [(c['name'], c['y'])], [DARK], '근거 차트', horizontal=False)
        gf.chart.has_title = True
        tf = gf.chart.chart_title.text_frame
        d.rich(tf, c['name'], 10.5, INK, True)
        gf.chart.plots[0].gap_width = 90
        ser_label(gf.chart.plots[0].series[0], INK, '0')
        gf.chart.plots[0].series[0].data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
        for i, col in enumerate(c.get('colors', [])):
            pt = gf.chart.plots[0].series[0].points[i]
            pt.format.fill.solid()
            pt.format.fill.fore_color.rgb = rgb(col)
    put(d, s, 30, p['evidence'][0], d.base)
    y = d.head(s, X0, y_act, '4. 조치·요청', ORANGE)
    d.tbl(s, y, xa, X1, ['할 일', '근거·관련', '담당', '기한', '상태'], p['actions'], ha, status=4, name='조치·요청 표')


PAGES = dict(summary=summary, work=work, gantt=gantt, issues=issues, material=material, divider=divider, calendar2w=calendar2w, month=month, gantt_chart=gantt_chart,
             scurve=scurve, stages=stages, risk=risk, actions=actions, stock=stock, inspection=inspection, changes=changes, org=org, case=case, test=test,
             with_evidence=with_evidence, before_after=photos('증빙 전후', '증빙 전후 비교'), photos4=photos('증빙 4장', '증빙 모음(4장)'), photos6=photos('증빙 6장', '증빙 모음(6장)'))
