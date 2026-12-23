"""가상 설비 전장도면 18쪽 예제: 표지 · 사양표 · 기기 구성 · 목차 · 단선도 · 주 회로 · 제어 전원 · 단자대 · 접지 · 안전 회로 · PLC 입출력 · I/O 목록.

실행:  python -I build_book.py out/예제.html
검사:  python ../../tools/run_checks.py out/예제.html      (PowerShell에서)

값과 회로는 모두 지어낸 예시다. 그리는 법과 배치만 가져다 쓰고 정격 · 결선 · 안전 회로는 자기 설비의 승인된 자료로 바꾼다.
"""
import os, sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
sys.dont_write_bytecode = True
REPO = Path(os.environ.get('EDRAW_HOME') or Path(__file__).resolve().parents[2])   # 스킬 폴더. 복사해 쓸 때는 절대 경로로 바꾸거나 EDRAW_HOME을 준다
sys.path[:0] = [str(REPO / 'engine'), str(REPO / 'tools')]
from iec_lib import Book, F_TAG, F_DET, GREEN
import iec_lib as L
import book_style as S

REV, DATE = 'v0.2.0', '2026-12-20'
BLUE, ORANGE, GREYT = '#0B2E8A', '#E85A1E', '#505050'
book = Book(dict(date=DATE, design='', project='DEMO', func='DEMO', group='MA', loc='MP', doc='MUL', rev=REV, total=''))
PAGES = []   # (no, title, doc)


def new(no, title, doc, loc='MP', grp='MA'):
    p = book.page(no, '', '', title)
    p.loc, p.doc, p.grp = loc, doc, grp
    PAGES.append(p)
    return p


def title(p, text, sub=''):
    S.page_title(p, 24, 44, text, sub)


def desc(p, x, y, tag, rating, fn, part, dev=None):
    """설명 블록: 태그 → 정격 → 기능 → 형번 → 제조사 → 쪽 링크."""
    p.t(x, y, tag, F_TAG)
    yy = y + 11
    for s, c in [(s, '#000') for s in rating] + ([(fn, BLUE)] if fn else []) + [(s, '#000') for s in part]:
        p.t(x, yy, s, F_DET, color=c); yy += 10
    if dev:
        p.xref_inline(x, yy, f'DEV:{dev}', plan='?')


def nophoto(p, x, y, w=44, h=28):
    p.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#F4F5F7" stroke="#9AA0A6" stroke-width="0.5"/>')
    p.t(x + w / 2, y + h / 2 + 2.5, '사진 없음', F_DET, 'middle', color=GREYT)


def locbox(p, x0, y0, x1, y1, name):
    p.line([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], dash='4 3')
    p.t(x0 + 4, y0 + 10, name, F_TAG)


def wl(p, x, y, num, color, sq):
    p.wire_label(x, y, num, color, sq)


DBU, SQ = 'DBU', '0.75 mm²'

# ======================================================================= 앞부분
p1 = new(1, '표지', '', '', ' ')
p1.add(L.logo_svg(60, 90, 220, 54))
p1.line([(60, 170), (760, 170)], 0.5)
p1.add(f'<rect x="60" y="174" width="90" height="4" fill="{ORANGE}"/>')
p1.t(60, 214, 'ELECTRICAL DRAWINGS', 11, color=ORANGE, weight='bold')
p1.t(60, 256, 'DEMO 시료 건조 컨베이어 전장도면', 28, weight='bold')
p1.t(60, 284, 'Sample drying conveyor, control panel +MP / local +LOC', 12, color=BLUE)
for i, (a, av, b, bv) in enumerate((('설비 코드', '=DEMO', '장소', '++MA'), ('제어반', '+MP', '로컬', '+LOC'),
                                     ('입력 전원', 'AC 380 V 3상 3선', '제어 전원', 'DC 24 V'), ('판', REV, '날짜', DATE))):
    y = 330 + i * 24
    p1.t(60, y, a, F_DET, color=GREYT); p1.t(150, y, av, 10)
    p1.t(360, y, b, F_DET, color=GREYT); p1.t(450, y, bv, 10)
y = S.table_header(p1, 60, 460, [(80, '판'), (100, '날짜'), (100, '원본 판')])
S.table_row(p1, 60, y, [80, 100, 100], [REV, DATE, REV])

p2 = new(2, '전기사양표', 'SPEC', '', ' ')
title(p2, '전기사양표')
y = S.table_header(p2, 140, 100, [(50, 'No'), (220, 'Division'), (620, 'Content')])
for i, (d, c) in enumerate((
        ('설비', '시료 건조 컨베이어 (설비 코드 DEMO, 장소 ++MA)'),
        ('입력 전원', 'AC 380 V 3상 3선, 4 mm²'),
        ('주 차단기', '-MCCB1 3P 16 A'),
        ('제어 전원', '-SMPS1 AC 380 V → DC 24 V 10 A'),
        ('모터', '-M1 3상 380 V 4 kW (건조 팬)'),
        ('PLC', '입력 -PLC1.1 DM-DI8 · 출력 -PLC1.2 DM-DO8 (PNP 소스), 데모PLC'),
        ('안전', '-SR1 DM-SR3, 비상정지 2NC 2채널'),
        ('DC 배선', 'DBU 0.75 mm²'),
        ('접지', '-PE1 접지 볼트, 0 V 1점 접지'),
        ('위치', '+MP 제어반 · +LOC 로컬'))):
    y = S.table_row(p2, 140, y, [50, 220, 620], [f'{i + 1:02d}', d, c], height=30)

p3 = new(3, '기기 구성 · 식별 코드', 'SPEC', '', ' ')
title(p3, '기기 구성 · 식별 코드', '= 설비   ++ 장소   + 위치   - 장치   & 문서 종류')
DEVS = [('+MP-MCCB1', '주 전원 차단', 'DM-MCB16', '데모전기', 112), ('+MP-CP1', '제어 전원 SMPS 1차', 'DM-CP3', '데모전기', 112),
        ('+MP-MC1', '건조 팬 모터 개폐', 'DM-MC18', '데모전기', 112), ('+MP-OL1', '팬 모터 과부하 보호', 'DM-OL13', '데모전기', 112),
        ('+LOC-M1', '건조 팬 모터', 'DM-MT40', '데모모터', 112), ('+MP-SMPS1', '제어 전원', 'DM-PS240', '데모전원', 113),
        ('+MP-CP11', 'PLC · 센서 전원', 'DM-DC3', '데모전기', 113), ('+MP-CP12', '안전 릴레이 · 출력 전원', 'DM-DC2', '데모전기', 113),
        ('+MP-TB1', 'DC 분배 단자대', 'DM-TB25', '데모단자', 114), ('+MP-PE1', '접지 볼트', '🟨', '🟨', 115),
        ('+MP-SR1', '안전 릴레이', 'DM-SR3', '데모안전', 116), ('+LOC-S1', '비상정지', 'DM-EMS2', '데모스위치', 116),
        ('+MP-S2', '안전 리셋', 'DM-PB1', '데모스위치', 116), ('+LOC-B1', '시료 도착 감지', 'DM-PX3', '데모센서', 117),
        ('+LOC-TS1', '팬 과열 감지', 'DM-TS80', '데모센서', 117), ('+MP-PLC1.1', '입력 카드', 'DM-DI8', '데모PLC', 117),
        ('+MP-PLC1.2', '출력 카드', 'DM-DO8', '데모PLC', 118), ('+MP-R1', '운전 LED 릴레이', 'DM-RY24', '데모전기', 118),
        ('+LOC-H1', '운전 램프 녹색', 'DM-LP24', '데모램프', 118)]
widths = [130, 260, 130, 130, 60]
y = S.table_header(p3, 140, 80, list(zip(widths, ['장치', '기능', '형번', '제조사', '쪽'])))
for tag, fn, model, maker, pg in DEVS:
    yn = S.table_row(p3, 140, y, widths, [tag, fn, model, maker, ''], nowrap=(0, 2))
    p3.t(140 + sum(widths[:4]) + 4, y + 10, str(pg), F_DET, color=GREEN, link=f'p{pg}')
    y = yn
y += 20
y = S.table_header(p3, 140, y, [(130, '케이블'), (150, 'From'), (150, 'To'), (130, '심수 · 단면적'), (150, '길이')])
for row in (('W-M1', '+MP-OL1', '+LOC-M1', '4C 2.5 mm²', '8 m 🟨'), ('W-B1', '+LOC-B1', '+MP-PLC1.1', '3C 0.34 mm²', '5 m'),
            ('W-TS1', '+LOC-TS1', '+MP-PLC1.1', '2C 0.5 mm²', '6 m'), ('W-S1', '+LOC-S1', '+MP-SR1', '4C 0.5 mm²', '4 m 🟨'),
            ('W-H1', '+MP-PLC1.2', '+LOC-H1', '2C 0.5 mm²', '6 m')):
    y = S.table_row(p3, 140, y, [130, 150, 150, 130, 150], list(row), nowrap=(0, 1, 2))

p4 = new(4, '목차', 'SPEC', '', ' ')
p100 = new(100, '단선도', 'SIN', '', ' ')
p101 = new(101, 'AC 단선도', 'SIN')
p102 = new(102, 'DC 단선도', 'SIN')
p110 = new(110, '제어반', 'MUL', '', ' ')
p111 = new(111, '전위 요약표', 'SPEC')
p112 = new(112, '주 회로 (전원 인입 · 팬 모터)', 'MUL')
p113 = new(113, '제어 전원 (SMPS · CP)', 'MUL')
p114 = new(114, 'DC 분배 -TB1', 'MUL')
p115 = new(115, '접지 -PE1', 'MUL')
p116 = new(116, '안전 회로', 'SAF')
p117 = new(117, 'PLC 입력 -PLC1.1', 'PLC')
p118 = new(118, 'PLC 출력 -PLC1.2', 'PLC')
p119 = new(119, 'I/O 목록', 'PLC')
p120 = new(120, 'I/O 요약표', 'PLC')

# ======================================================================= 101 AC 단선도
p = p101
title(p, 'AC 단선도', 'AC 380 V 3상 3선')


def slashes(p, x, y, n=3):
    for k in range(n):
        p.line([(x - 5, y + k * 4 + 3), (x + 5, y + k * 4 - 3)])


def sld_pole(p, x, y, name='cb_pole'):
    p.use(name, x, y)


p.t(230, 80, 'AC 380 V 3상 3선 인입', F_DET)
p.wire([(300, 86), (300, 150)], 'L'); slashes(p, 300, 96); wl(p, 300, 128, '100L1~L3', '', '4 mm²')
sld_pole(p, 300, 150)
desc(p, 330, 158, '+MP-MCCB1', ['3P 16 A', '예상 부하 10.6 A'], '주 전원 차단', ['DM-MCB16', '데모전기'], 'MCCB1')
p.wire([(300, 216), (300, 280)], 'L'); slashes(p, 300, 228); wl(p, 300, 262, '110L1~L3', '', '🟨')
p.wire([(300, 280), (640, 280)], 'L'); p.junction(300, 280); p.hlabel(470, 280, '110L1~L3')
p.wire([(300, 280), (300, 340)], 'L'); slashes(p, 300, 290); wl(p, 300, 325, '110L1~L3', '', '🟨')
sld_pole(p, 300, 340, 'mc_pole')
desc(p, 330, 348, '+MP-MC1', ['3P 18 A · 코일 DC 24 V'], '건조 팬 모터 개폐', ['DM-MC18', '데모전기'], 'MC1')
p.wire([(300, 406), (300, 470)], 'L'); slashes(p, 300, 416); wl(p, 300, 450, '🟨', '', '🟨')
p.rect(275, 470, 50, 34); p.t(300, 490, '-OL1', F_TAG, 'middle')
desc(p, 340, 476, '+MP-OL1', ['9~13 A', '예상 부하 9.8 A'], '팬 모터 과부하 보호', ['DM-OL13', '데모전기'], 'OL1')
p.wire([(300, 504), (300, 620)], 'L'); slashes(p, 300, 520); wl(p, 300, 575, '🟨', '', '2.5 mm²')
p.t(312, 560, 'W-M1', F_DET); p.t(312, 570, '4C 2.5 mm² · 8 m 🟨', F_DET)
p.add('<circle cx="300" cy="648" r="28" fill="none" stroke="#000" stroke-width="0.7"/>')
p.t(300, 646, 'M', 10, 'middle'); p.t(300, 658, '3~', F_DET, 'middle')
desc(p, 340, 628, '+LOC-M1', ['3상 380 V 4 kW', '부하 9.8 A'], '건조 팬 모터', ['DM-MT40', '데모모터'], 'M1')
p.wire([(640, 280), (640, 340)], 'L'); slashes(p, 640, 292, 2); wl(p, 640, 325, '110L1·L2', '', '1.5 mm²')
sld_pole(p, 640, 340)
desc(p, 670, 348, '+MP-CP1', ['2P 3 A', '예상 부하 0.8 A'], '제어 전원 SMPS 1차', ['DM-CP3', '데모전기'], 'CP1')
p.wire([(640, 406), (640, 470)], 'L'); slashes(p, 640, 416, 2); wl(p, 640, 450, '🟨', '', '1.5 mm²')
p.rect(590, 470, 100, 60); p.t(640, 494, '-SMPS1', F_TAG, 'middle'); p.t(640, 508, 'AC → DC 24 V', F_DET, 'middle')
desc(p, 710, 476, '+MP-SMPS1', ['AC 380 V → DC 24 V 10 A'], '제어 전원', ['DM-PS240', '데모전원'], 'SMPS1')
p.wire([(640, 530), (640, 652)], 'P'); wl(p, 640, 560, 'P24E10', DBU, SQ)
p.xref(640, 660, 'out_down', 'P24E10', 'DC 단선도', key='SLD:P24E10')

# ======================================================================= 102 DC 단선도
p = p102
title(p, 'DC 단선도', 'DC 24 V')
p.xref(300, 150, 'in_down', 'P24E10', '-SMPS1', key='SLD:P24E10', up=True)
p.wire([(300, 150), (300, 240)], 'P'); wl(p, 300, 200, 'P24E10', DBU, SQ)
p.wire([(300, 240), (600, 240)], 'P'); p.junction(300, 240, 'P'); p.hlabel(450, 240, 'P24E10')
for x, tag, rt, ld, fn, net, dest in ((300, 'CP11', '3', '2.2', 'PLC · 센서 전원', 'P24E11', '-TB1 · -SR1 41'),
                                  (600, 'CP12', '2', '1.6', '안전 릴레이 · 출력 전원', 'P24E12', '-SR1 A1 · 13')):
    p.wire([(x, 240), (x, 300)], 'P'); wl(p, x, 278, 'P24E10', DBU, SQ)
    p.use('cb_pole', x, 300)
    desc(p, x + 26, 308, f'+MP-{tag}', [f'1P {rt} A', f'예상 부하 {ld} A'], fn, [f'DM-DC{rt}', '데모전기'], tag)
    p.wire([(x, 366), (x, 502)], 'P'); wl(p, x, 440, net, DBU, SQ)
    p.use('terminal', x, 504)
    p.t(x, 522, f'{net} → {dest}', F_DET, 'middle', color=GREEN, link='p113')

# ======================================================================= 111 전위 요약표
p = p111
title(p, '전위 요약표')
widths = [110, 170, 190, 270, 90, 90]
y = S.table_header(p, 130, 80, list(zip(widths, ['전위', '공급 기기', '공급 정격', '용도', '예상 부하', '단선도'])))
for net, src, rating, use_, load, pg in (
        ('100L1~L3', '인입', 'AC 380 V 3상 3선', '-MCCB1 1차', '10.6 A', 101),
        ('110L1~L3', '-MCCB1', '3P 16 A', '-CP1 (L1·L2) · -MC1', '10.6 A', 101),
        ('P24E10', '-SMPS1', 'DC 24 V 10 A', '-CP11 · -CP12', '3.8 A', 102),
        ('P24E11', '-CP11', '1P 3 A', 'PLC · 센서 전원', '2.2 A', 102),
        ('P24E12', '-CP12', '1P 2 A', '안전 릴레이 · 출력 전원', '1.6 A', 102),
        ('M00E01', '-SMPS1', '0 V', '0 V 공통, -PE1 1점 접지', '', 102)):
    yn = S.table_row(p, 130, y, widths, [net, src, rating, use_, load, ''], nowrap=(0, 1), numeric=(4,))
    p.t(130 + sum(widths[:5]) + 4, y + 10, str(pg), F_DET, color=GREEN, link=f'p{pg}')
    y = yn

# ======================================================================= 112 주 회로
p = p112
title(p, '주 회로 (전원 인입 · 팬 모터)')
X3 = [220.0, 265.3, 310.6]
p.t(X3[0] - 20, 72, 'AC 380 V 3상 3선 인입', F_DET)
for i, x in enumerate(X3):
    k = f'L{i + 1}'
    p.wire([(x, 82), (x, 150)], k); wl(p, x, 122, f'100{k}', '', '4 mm²')
p.breaker(X3, 150, [('', '')] * 3, handle=True)
desc(p, 372, 140, '+MP-MCCB1', ['3P 16 A', '예상 부하 10.6 A'], '주 전원 차단', ['DM-MCB16', '데모전기'], 'MCCB1')
for i, (x, yb) in enumerate(zip(X3, (268, 286, 304))):
    k = f'L{i + 1}'
    p.wire([(x, 216), (x, 380)], k); wl(p, x, 248, f'110{k}', '', '🟨')
# CP1 분기 (L1 · L2)
XC = [640.0, 685.3]
for x, xc, yb, k in zip(X3[:2], XC, (268, 286), ('L1', 'L2')):
    p.wire([(x, yb), (xc, yb), (xc, 380)], k); p.junction(x, yb, k)
    p.hlabel(480, yb, f'110{k}'); wl(p, xc, 352, f'110{k}', '', '1.5 mm²')
p.breaker(XC, 380, [('', '')] * 2)
desc(p, 730, 388, '+MP-CP1', ['2P 3 A', '예상 부하 0.8 A'], '제어 전원 SMPS 1차', ['DM-CP3', '데모전기'], 'CP1')
for x, k in zip(XC, ('L1', 'L2')):
    p.wire([(x, 446), (x, 592)], k); wl(p, x, 480, '🟨', '', '1.5 mm²')
    p.xref(x, 600, 'out_down', '🟨', '-SMPS1', key=f'CP1OUT:{k}')
# MC1 주접점
p.contactor(X3, 380, [('', '')] * 3)
p.t(80, 396, '-MC1', F_TAG)
for i in range(3):
    p.t(80, 408 + i * 11, f'L{i + 1}', F_DET)
    p.xref_inline(96, 408 + i * 11, f'RC:MC1:L{i + 1}', plan='?', col_x=X3[i])
desc(p, 372, 388, '+MP-MC1', ['3P 18 A · 코일 DC 24 V'], '건조 팬 모터 개폐', ['DM-MC18', '데모전기'], 'MC1')
for x, k in zip(X3, ('L1', 'L2', 'L3')):
    p.wire([(x, 446), (x, 498)], k); wl(p, x, 480, '🟨', '', '🟨')
p.rect(195, 498, 141, 42); p.t(265.3, 522, '-OL1', F_TAG, 'middle')
p.t(200, 510, '단자 🟨', F_DET)
p.t(80, 510, '-OL1', F_TAG); p.t(80, 522, '95-96', F_DET); p.xref_inline(108, 522, 'AUX:OL1:95-96', plan='?', col_x=X3[0])
desc(p, 372, 498, '+MP-OL1', ['9~13 A', '예상 부하 9.8 A'], '팬 모터 과부하 보호', ['DM-OL13', '데모전기'], 'OL1')
for x, k in zip(X3, ('L1', 'L2', 'L3')):
    p.wire([(x, 540), (x, 690)], k); p.wire_name(x, 590, '🟨')
p.xref(356, 560, 'in_down', 'PE', '-PE1 2', key='PE:M1', up=False)
p.wire([(356, 560), (356, 690)], 'PE'); p.wire_name(356, 610, 'PE')
p.cable(X3 + [356.0], 648, 'W-M1', '4C 2.5 mm² · 8 m 🟨', ('🟨', '🟨', '🟨', 'GNYE'), 'right')
p.rect(195, 690, 180, 70)
p.add('<circle cx="265.3" cy="725" r="24" fill="none" stroke="#000" stroke-width="0.7"/>')
p.t(265.3, 723, 'M', 10, 'middle'); p.t(265.3, 736, '3~', F_DET, 'middle')
p.t(356, 702, 'PE', F_DET, 'middle'); p.t(200, 754, '단자 🟨', F_DET)
desc(p, 390, 700, '+LOC-M1', ['3상 380 V 4 kW', '부하 9.8 A'], '건조 팬 모터', ['DM-MT40', '데모모터'], 'M1')

# ======================================================================= 113 제어 전원
p = p113
title(p, '제어 전원 (SMPS · CP)')
for x, k in ((200.0, 'L1'), (260.0, 'L2')):
    p.xref(x, 150, 'in_down', '🟨', f'-CP1 {k}', key=f'CP1OUT:{k}', up=True)
    p.wire([(x, 150), (x, 260)], k); wl(p, x, 215, '🟨', '', '1.5 mm²')
p.rect(160, 260, 220, 90)
p.t(270, 292, '-SMPS1', F_TAG, 'middle'); p.t(270, 304, 'AC 380 V → DC 24 V 10 A', F_DET, 'middle')
nophoto(p, 248, 312, 44, 24)
p.t(200, 272, 'AC', F_DET, 'middle'); p.t(260, 272, 'AC', F_DET, 'middle')
p.t(200, 344, '0 V', F_DET, 'middle'); p.t(290, 344, '+24 V', F_DET, 'middle'); p.t(350, 344, 'FG', F_DET, 'middle')
desc(p, 396, 268, '+MP-SMPS1', ['AC 380 V → DC 24 V 10 A', '부하 3.8 A'], '제어 전원', ['DM-PS240', '데모전원'], 'SMPS1')
# FG
p.wire([(350, 350), (350, 412)], 'PE'); p.wire_name(350, 385, 'PE', right=True)
p.xref(350, 420, 'out_down', 'PE', '-PE1 3', key='PE:SMPS')
# +24
p.wire([(290, 350), (290, 470), (620, 470), (620, 494)], 'P'); p.wire([(620, 470), (760, 470), (760, 494)], 'P'); wl(p, 290, 410, 'P24E10', DBU, SQ)
p.hlabel(520, 470, 'P24E10'); p.hlabel(690, 470, 'P24E10'); p.junction(620, 470, 'P')
for x, tag, rt, ld, fn, net in ((620.0, 'CP11', '3', '2.2', 'PLC · 센서 전원', 'P24E11'), (760.0, 'CP12', '2', '1.6', '안전 릴레이 · 출력 전원', 'P24E12')):
    p.use('cb_pole', x, 494)
    desc(p, x + 14, 500, f'+MP-{tag}', [f'1P {rt} A', f'예상 부하 {ld} A'], fn, [f'DM-DC{rt}', '데모전기'], tag)
    p.wire([(x, 560), (x, 757)], 'P'); wl(p, x, 640, net, DBU, SQ)
p.xref(620, 765, 'out_down', 'P24E11', '-TB1 1', key='P11:TB1')
p.wire([(620, 590), (680, 590), (680, 757)], 'P'); p.junction(620, 590, 'P'); wl(p, 680, 650, 'P24E11', DBU, SQ)
p.xref(680, 765, 'out_down', 'P24E11', '-SR1 41', key='P11:SAF')
p.xref(760, 765, 'out_down', 'P24E12', '-SR1 A1 · 13', key='P12:SAF')
# 0 V
p.wire([(200, 350), (200, 620), (460, 620)], 'M'); wl(p, 200, 430, 'M00E01', DBU, SQ)
p.hlabel(232, 620, 'M00E01')
for x, dest, key in ((260.0, '-PE1 4', 'M0:PE'), (360.0, '-TB1 3', 'M0:TB1'), (460.0, '-SR1 A2 · -MC1 A2', 'M0:SAF')):
    if x < 460: p.junction(x, 620, 'M')
    p.wire([(x, 620), (x, 757)], 'M'); wl(p, x, 650, 'M00E01', DBU, SQ)
    p.xref(x, 765, 'out_down', 'M00E01', dest, key=key)

# ======================================================================= 114 TB1
p = p114
title(p, 'DC 분배 -TB1', 'DM-TB25 데모단자')
TX = [260.0, 380.0, 540.0, 660.0, 780.0]
p.xref(TX[0], 150, 'in_down', 'P24E11', '-CP11', key='P11:TB1', up=True)
p.wire([(TX[0], 150), (TX[0], 320)], 'P'); wl(p, TX[0], 215, 'P24E11', DBU, SQ)
p.wire([(TX[0], 280), (TX[1], 280), (TX[1], 320)], 'P'); p.junction(TX[0], 280, 'P'); p.hlabel(320, 280, 'P24E11')
p.xref(TX[2], 150, 'in_down', 'M00E01', '-SMPS1 0 V', key='M0:TB1', up=True)
p.wire([(TX[2], 150), (TX[2], 320)], 'M'); wl(p, TX[2], 215, 'M00E01', DBU, SQ)
p.wire([(TX[2], 280), (TX[4], 280), (TX[4], 320)], 'M'); p.junction(TX[2], 280, 'M'); p.junction(TX[3], 280, 'M')
p.wire([(TX[3], 280), (TX[3], 320)], 'M'); p.hlabel(600, 280, 'M00E01'); p.hlabel(720, 280, 'M00E01')
p.wire_name(TX[3], 296, 'M00E01')
p.t(140, 323, '-TB1', F_TAG)
p.rect(200, 310, 640, 28, 0.45)
for i, (x, net, kind, dest, key) in enumerate(zip(
        TX, ('P24E11', 'P24E11', 'M00E01', 'M00E01', 'M00E01'), 'PPMMM',
        ('-B1 핀 1', '-TS1', '-B1 핀 3', '-H1 (−)', '-R1 14'), ('TB:1', 'TB:2', 'TB:3', 'TB:4', 'TB:5'))):
    p.terminal(x, 320); p.t(x + 7, 332, str(i + 1), F_TAG)
    p.wire([(x, 320), (x, 472)], kind); wl(p, x, 420, net, DBU, SQ)
    p.xref(x, 480, 'out_down', net, dest, key=key)
desc(p, 870, 290, '+MP-TB1', ['DC 24 V'], 'DC 분배', ['DM-TB25', '데모단자'])

# ======================================================================= 115 접지
p = p115
title(p, '접지 -PE1')
BX = [260.0, 420.0, 580.0, 740.0]
p.rect(200, 390, 620, 50)
p.t(140, 418, '-PE1', F_TAG)
for i, x in enumerate(BX):
    p.use('terminal', x, 405); p.t(x + 7, 418, str(i + 1), F_TAG)
p.t(BX[0], 176, '인입 PE', F_DET, 'middle'); p.t(BX[0], 188, '🟨 mm²', F_DET, 'middle')
p.wire([(BX[0], 196), (BX[0], 405)], 'PE'); p.wire_name(BX[0], 290, 'PE')
for x, dest, key, sq in ((BX[1], '-M1 PE (W-M1 GNYE)', 'PE:M1', '2.5 mm²'), (BX[2], '-SMPS1 FG', 'PE:SMPS', '🟨')):
    p.xref(x, 200, 'in_down', 'PE', dest, key=key, up=True)
    p.wire([(x, 200), (x, 405)], 'PE'); p.wire_name(x, 290, 'PE'); p.t(x + 6, 330, sq, F_DET)
p.xref(BX[3], 200, 'in_down', 'M00E01', '-SMPS1 0 V', key='M0:PE', up=True)
p.wire([(BX[3], 200), (BX[3], 405)], 'M'); wl(p, BX[3], 290, 'M00E01', DBU, SQ)
p.t(BX[3], 454, '0 V 1점 접지', F_DET, 'middle')

# ======================================================================= 116 안전 회로
p = p116
title(p, '안전 회로', '-SR1 비상정지 2채널 · 리셋 · 팬 접촉기')
T = {'A1': 400.0, 'S11': 450.0, 'S12': 505.0, 'S21': 565.0, 'S22': 620.0, 'S33': 690.0, 'S34': 750.0}
B = {'A2': 400.0, '13': 470.0, '14': 525.0, '23': 580.0, '24': 620.0, '41': 690.0, '42': 750.0}
p.rect(375, 350, 405, 90)
p.t(577, 382, '-SR1', F_TAG, 'middle'); p.t(577, 394, 'DM-SR3', F_DET, 'middle'); nophoto(p, 555, 402, 44, 22)
for n, x in T.items():
    p.use('terminal', x, 350); p.t(x, 364, n, F_DET, 'middle')
for n, x in B.items():
    p.use('terminal', x, 440); p.t(x, 432, n, F_DET, 'middle')
p.t(600, 456, '예비', F_DET, 'middle')
desc(p, 800, 366, '+MP-SR1', ['DC 24 V'], '비상정지 안전 릴레이', ['DM-SR3', '데모안전'])
# 비상정지 2채널
for a, b in (('S11', 'S12'), ('S21', 'S22')):
    xa, xb = T[a], T[b]
    p.wire([(xa, 350), (xa, 120), (xb, 120), (xb, 140)], 'S')
    p.contact(xb, 140, 'nc', op='emo', pins=('11', '12') if a == 'S11' else ('21', '22'))
    p.wire([(xb, 180), (xb, 350)], 'S')
    p.wire_name(xa, 260, f'+MP-SR1-{a}'); p.wire_name(xb, 260, f'+MP-SR1-{b}')
locbox(p, 420, 100, 645, 196, '+LOC-S1')
p.cable([T['S11'], T['S12'], T['S21'], T['S22']], 310, 'W-S1', '4C 0.5 mm² · 4 m 🟨', ('🟨', '🟨', '🟨', '🟨'), 'left')
desc(p, 200, 110, '+LOC-S1', ['2NC (11-12 · 21-22)'], '비상정지', ['DM-EMS2', '데모스위치'])
# 리셋 + EDM
p.wire([(T['S33'], 350), (T['S33'], 120), (850, 120), (850, 140)], 'S')
p.contact(850, 140, 'no', op='pb', pins=('13', '14'))
p.wire([(850, 180), (850, 250)], 'S')
p.contact(850, 250, 'nc', pins=('21', '22'))
p.wire([(850, 290), (850, 310), (T['S34'], 310), (T['S34'], 350)], 'S')
p.wire_name(T['S33'], 260, '+MP-SR1-S33'); p.wire_name(850, 216, '+MP-S2-14')
p.hlabel(800, 310, '+MP-SR1-S34')
desc(p, 880, 140, '+MP-S2', ['NO 13-14'], '안전 리셋', ['DM-PB1', '데모스위치'])
p.t(880, 264, '-MC1', F_TAG); p.coil_ref(880, 276, 'MC1', '21-22')
# 전원 P24E12 → A1 · 13
p.xref(330, 150, 'in_down', 'P24E12', '-CP12', key='P12:SAF', up=True)
p.wire([(330, 150), (330, 490), (B['13'], 490), (B['13'], 440)], 'P'); wl(p, 330, 260, 'P24E12', DBU, SQ)
p.wire([(330, 330), (T['A1'], 330), (T['A1'], 350)], 'P'); p.junction(330, 330, 'P'); p.hlabel(365, 330, 'P24E12')
p.hlabel(440, 490, 'P24E12')
# 출력 14 → MC1 코일
p.wire([(B['14'], 440), (B['14'], 510)], 'S'); p.wire_name(B['14'], 500, '+MP-SR1-14')
p.contact(B['14'], 510, 'nc', pins=('95', '96')); p.t(B['14'] + 24, 526, '-OL1', F_TAG); p.xref_inline(B['14'] + 24, 538, 'AUX:OL1:95-96', plan='?', col_x=B['14'])
p.wire([(B['14'], 550), (B['14'], 610)], 'S'); p.wire_name(B['14'], 600, '+MP-OL1-96')
p.coil(B['14'], 610)
p.t(B['14'] - 16, 634, '-MC1', F_TAG, 'end')
for i, (lab, k) in enumerate((('주접점 L1', 'L1'), ('주접점 L2', 'L2'), ('주접점 L3', 'L3'), ('보조 21-22', '21-22'))):
    p.t(B['14'] + 20, 620 + i * 11, lab, F_DET); p.coil_ref(B['14'] + 68, 620 + i * 11, 'MC1', k)
desc(p, 180, 565, '+MP-MC1', ['3P 18 A · 코일 DC 24 V'], '건조 팬 모터 개폐', ['DM-MC18', '데모전기'])
# 0 V
p.wire([(B['14'], 650), (B['14'], 720)], 'M'); wl(p, B['14'], 690, 'M00E01', DBU, SQ)
p.wire([(B['A2'], 440), (B['A2'], 720)], 'M'); wl(p, B['A2'], 660, 'M00E01', DBU, SQ)
p.wire([(300, 720), (B['14'], 720)], 'M'); p.junction(B['A2'], 720, 'M'); p.hlabel(360, 720, 'M00E01')
p.xref(300, 720, 'in_right', 'M00E01', '-SMPS1 0 V', key='M0:SAF')
# 41 · 42
p.wire([(B['41'], 440), (B['41'], 652)], 'P'); wl(p, B['41'], 560, 'P24E11', DBU, SQ)
p.xref(B['41'], 660, 'up', 'P24E11', '-CP11', key='P11:SAF')
p.wire([(B['42'], 440), (B['42'], 652)], 'S'); wl(p, B['42'], 560, '1.01X02', DBU, SQ)
p.xref(B['42'], 660, 'out_down', '1.01X02', '-PLC1.1 3', key='SIG:X02')

# ======================================================================= 117 PLC 입력
p = p117
title(p, 'PLC 입력 -PLC1.1', 'DM-DI8 데모PLC')
# B1
locbox(p, 110, 80, 300, 210, '+LOC-B1')
p.rect(130, 100, 150, 90)
p.t(205, 114, '-B1', F_TAG, 'middle'); p.t(205, 125, 'PNP 광전 센서', F_DET, 'middle'); nophoto(p, 183, 136, 44, 24)
for x, pin, col in ((150.0, '1', 'BN'), (200.0, '3', 'BU'), (260.0, '4', 'BK')):
    p.use('terminal', x, 190); p.t(x, 182, pin, F_DET, 'middle')
p.t(150, 172, '+24 V', F_DET, 'middle'); p.t(200, 172, '0 V', F_DET, 'middle'); p.t(260, 172, '출력', F_DET, 'middle')
desc(p, 312, 104, '+LOC-B1', ['DC 24 V · PNP'], '시료 도착 감지', ['DM-PX3', '데모센서'])
p.wire([(150, 190), (150, 392)], 'P'); p.wire_name(150, 250, 'P24E11')
p.xref(150, 400, 'up', 'P24E11', '-TB1 1', key='TB:1')
p.wire([(200, 190), (200, 392)], 'M'); p.wire_name(200, 250, 'M00E01')
p.xref(200, 400, 'up', 'M00E01', '-TB1 3', key='TB:3')
p.wire([(260, 190), (260, 560)], 'S'); p.wire_name(260, 250, '1.01X00')
p.cable([150, 200, 260], 290, 'W-B1', '3C 0.34 mm² · 5 m', ('BN', 'BU', 'BK'), 'right')
# TS1
locbox(p, 460, 80, 640, 210, '+LOC-TS1')
p.rect(480, 100, 130, 90)
p.t(545, 114, '-TS1', F_TAG, 'middle')
p.contact(545, 130, 'nc')
p.line([(500, 190), (500, 122), (545, 122), (545, 130)])
p.line([(545, 170), (545, 178), (590, 178), (590, 190)])
for x in (500.0, 590.0):
    p.use('terminal', x, 190); p.t(x + 4, 186, '🟨', F_DET)
desc(p, 650, 104, '+LOC-TS1', ['온도 스위치 · NC 접점'], '팬 과열 알람 (정상 ON)', ['DM-TS80', '데모센서'])
p.wire([(500, 190), (500, 392)], 'P'); p.wire_name(500, 250, 'P24E11')
p.xref(500, 400, 'up', 'P24E11', '-TB1 2', key='TB:2')
p.wire([(590, 190), (590, 500), (390, 500), (390, 560)], 'S'); p.wire_name(590, 250, '1.01X01'); p.hlabel(460, 500, '1.01X01')
p.cable([500, 590], 290, 'W-TS1', '2C 0.5 mm² · 6 m', ('🟨', '🟨'), 'right')
# X02
p.xref(720, 440, 'in_down', '1.01X02', '-SR1 42', key='SIG:X02', up=True)
p.wire([(720, 440), (720, 520), (520, 520), (520, 560)], 'S'); wl(p, 720, 485, '1.01X02', DBU, SQ); p.hlabel(620, 520, '1.01X02')
desc(p, 760, 470, '+MP-SR1', ['보조 접점 41-42'], '안전 릴레이 꺼짐 확인', ['DM-SR3', '데모안전'])


def card(p, x0, y, xs, tag, part, chans, sigs, pins_top=True):
    """PLC 카드 상자: 단자 8개. pins_top=True면 단자가 위(입력), False면 아래(출력)."""
    h = 84
    p.rect(x0, y, xs[-1] + 55 - x0, h)
    p.t(x0 + 6, y + 36, tag, F_TAG); p.t(x0 + 6, y + 48, part, F_DET)
    ty = y if pins_top else y + h
    for i, x in enumerate(xs):
        p.use('terminal', x, ty)
        d = 1 if pins_top else -1
        p.t(x, ty + (14 if pins_top else -7), str(i + 1), F_TAG, 'middle')
        base = y + 32 if pins_top else y + 18
        p.t(x, base, chans[i], F_DET, 'middle')
        p.t(x, base + 12, sigs[i], F_DET, 'middle', color=BLUE)
        if sigs[i] != '예비':
            p.xref_inline(x, base + 24, f'IO:{chans[i]}', plan='?', anchor='middle')


CH_I = [f'1.01X0{i}' for i in range(8)]
CH_Q = [f'1.02Y0{i}' for i in range(8)]
card(p, 90, 560, [260, 390, 520, 640, 745, 850, 955, 1060], '-PLC1.1', 'DM-DI8', CH_I,
     ['시료 도착', '팬 과열 (정상 ON)', '안전 릴레이 꺼짐'] + ['예비'] * 5)
p.t(96, 626, '전원 · 공통 단자 🟨', F_DET)

# ======================================================================= 118 PLC 출력
p = p118
title(p, 'PLC 출력 -PLC1.2', 'DM-DO8 데모PLC · PNP 소스')
card(p, 90, 80, [240, 380, 520, 640, 745, 850, 955, 1060], '-PLC1.2', 'DM-DO8', CH_Q,
     ['운전 LED 릴레이', '운전 램프 녹색'] + ['예비'] * 6, pins_top=False)
p.t(96, 156, '전원 · 공통 단자 🟨', F_DET)
# R1 코일
p.wire([(240, 164), (240, 470)], 'S'); wl(p, 240, 300, '1.02Y00', DBU, SQ)
p.coil(240, 470, pins=('13 (+)', '14 (−)'))
p.t(224, 494, '-R1', F_TAG, 'end')
p.wire([(240, 510), (240, 632)], 'M'); wl(p, 240, 580, 'M00E01', DBU, SQ)
p.xref(240, 640, 'up', 'M00E01', '-TB1 5', key='TB:5')
p.t(264, 500, '5-9', F_DET); p.coil_ref(284, 500, 'R1', '5-9')
desc(p, 110, 540, '+MP-R1', ['코일 DC 24 V 🟨'], '운전 LED 릴레이', ['DM-RY24', '데모전기'])
# H1 램프
p.wire([(380, 164), (380, 470)], 'S'); p.wire_name(380, 260, '1.02Y01')
p.add('<circle cx="380" cy="478" r="8" fill="#fff" stroke="#000" stroke-width="0.6"/>')
p.line([(374.3, 472.3), (385.7, 483.7)]); p.line([(385.7, 472.3), (374.3, 483.7)])
p.wire([(380, 486), (380, 530), (450, 530), (450, 210)], 'M'); p.wire_name(450, 300, 'M00E01')
p.xref(450, 210, 'up', 'M00E01', '-TB1 4', key='TB:4')
p.cable([380, 450], 350, 'W-H1', '2C 0.5 mm² · 6 m', ('🟨', '🟨'), 'right')
locbox(p, 340, 444, 480, 512, '+LOC-H1')
desc(p, 490, 456, '+LOC-H1', ['DC 24 V 🟨 · 녹색'], '운전 램프', ['DM-LP24', '데모램프'])
# R1 접점 (상위 설비 '운전 중')
p.t(780, 330, '상위 설비 운전 중 신호', F_DET)
p.wire([(800, 360), (800, 430)], 'S'); p.wire_name(800, 400, '+MP-R1-5')
p.contact(800, 430, 'no', pins=('5', '9'))
p.wire([(800, 470), (800, 540)], 'S'); p.wire_name(800, 515, '+MP-R1-9')
p.use('terminal', 800, 360); p.use('terminal', 800, 540)
p.t(808, 358, '-TB2 미배정 🟨', F_DET); p.t(808, 543, '-TB2 미배정 🟨', F_DET)
p.t(786, 448, '-R1', F_TAG, 'end'); p.coil_ref(812, 453, 'R1', '5-9')

# ======================================================================= 119 I/O 목록
IN = [('+LOC-B1', '시료 도착 감지', 'PNP', 117), ('+LOC-TS1', '팬 과열 알람 (정상 ON)', 'NC 접점', 117),
      ('+MP-SR1', '안전 릴레이 꺼짐 확인', '보조 접점 41-42', 116)] + [('', '예비', '', None)] * 5
OUT = [('+MP-R1', '운전 LED 릴레이 R1', '코일 13(+) · 14(−)', 118), ('+LOC-H1', '운전 램프 녹색', '', 118)] + [('', '예비', '', None)] * 6
p = p119
title(p, 'I/O 목록', '-PLC1.1 입력 · -PLC1.2 출력')
widths = [42, 62, 72, 140, 66]
for x0, tag, chans, rows in ((60, '-PLC1.1  DM-DI8', CH_I, IN), (600, '-PLC1.2  DM-DO8', CH_Q, OUT)):
    S.section_title(p, x0, 80, tag)
    y = S.table_header(p, x0, 90, list(zip(widths, ['단자', '채널', '장치', '신호', '장치 쪽'])))
    for i, (ch, (dev, sig, _, pg)) in enumerate(zip(chans, rows)):
        yn = S.table_row(p, x0, y, widths, [str(i + 1), ch, dev, sig, ''], nowrap=(1, 2), height=30)
        if pg: p.xref_inline(x0 + sum(widths[:4]) + 4, y + 10, f'IO:{ch}', plan='?')
        y = yn

# ======================================================================= 120 I/O 요약표
p = p120
title(p, 'I/O 요약표', '+MP')
widths = [80, 50, 100, 220, 200, 60]
y = S.table_header(p, 120, 80, list(zip(widths, ['채널', '방향', '장치', '신호', '비고', '쪽'])))
for d, chans, rows in (('입력', CH_I, IN), ('출력', CH_Q, OUT)):
    for ch, (dev, sig, note, pg) in zip(chans, rows):
        yn = S.table_row(p, 120, y, widths, [ch, d, dev, sig, note, ''], nowrap=(0, 2))
        if pg: p.t(120 + sum(widths[:5]) + 4, y + 10, str(pg), F_DET, color=GREEN, link=f'p{pg}')
        y = yn

# ======================================================================= 목차 · 중간 표지 · 쪽 넘김 글
p = p4
title(p, '목차')
y = S.table_header(p, 300, 80, [(80, '쪽'), (460, '제목')])
for q in PAGES:
    yn = S.table_row(p, 300, y, [80, 460], ['', ''])
    p.t(304, y + 10, str(q.no), F_DET, color=GREEN, link=f'p{q.no}')
    p.t(384, y + 10, q.title, F_DET, color=GREEN, link=f'p{q.no}')
    y = yn
for cover, code, ko, en, lo, hi in ((p100, '&SIN', '단선도', 'SINGLE LINE DIAGRAM', 101, 109),
                                    (p110, '+MP', '제어반', 'CONTROL PANEL', 111, 199)):
    cover.t(120, 180, code, 14, color=ORANGE, weight='bold')
    cover.t(120, 230, ko, 36, weight='bold')
    cover.t(120, 256, en, 13, color=GREYT)
    cover.line([(120, 276), (760, 276)], 0.5)
    cover.add(f'<rect x="120" y="280" width="90" height="4" fill="{ORANGE}"/>')
    y = 320
    for q in PAGES:
        if lo <= q.no <= hi:
            cover.t(120, y, str(q.no), 10, color=GREEN, link=f'p{q.no}')
            cover.t(170, y, q.title, 10, color=GREEN, link=f'p{q.no}')
            y += 18

book.meta['total'] = len(PAGES)
for i, q in enumerate(PAGES):
    q.prev = f'← {PAGES[i - 1].no}' if i else ''
    q.nxt = f'→ {PAGES[i + 1].no}' if i + 1 < len(PAGES) else ''

# ======================================================================= 마무리
from book_finish import finish
sys.exit(finish(book, sys.argv[1] if len(sys.argv) > 1 else 'out/예제.html', netlinks=True))
