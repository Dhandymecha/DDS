"""edraw 최소 예제: 가상 설비 +MP 4쪽(단선도 · DC 분배 · I/O 입력 · I/O 목록). 값은 모두 가상 샘플이다.

실행:  python -I build_sample.py out/샘플.html
검사:  python ../../tools/run_checks.py out/샘플.html      (PowerShell에서. PDF · 검사 · PNG)

이 예제가 보여 주는 것(순서대로 따라 하면 된다)
1. 생성기 바탕 모듈 불러오기: iec_lib는 logo_dhandy.svg를 같은 폴더에서 찾는다.
2. Book(meta) → book.page(no, prev, nxt, title) → p.loc · p.doc 지정.
3. 그리기: wire · wire_label · hlabel · wire_name · cable · vcable · breaker · terminal · xref · xref_inline.
4. 부품 설명 블록과 DEV 링크(짝이 있을 때만), PLC 박스, 안전 입력 짝선(두 가닥 선번), 표준 표.
5. 마무리는 tools/book_finish.finish(book, out): resolve → 짝 없는 행선 목록 + DEV 짝 없음 점검 → write_html → 미연결_참조.json.
"""
import os, sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')   # Windows 콘솔(cp949)에서 한글 · 🟨 출력이 깨지거나 죽지 않게
REPO = Path(os.environ.get('EDRAW_HOME') or Path(__file__).resolve().parents[2])   # 스킬 폴더. 복사해 쓸 때는 절대 경로로 바꾸거나 EDRAW_HOME을 준다
ENGINE = REPO / 'engine'
sys.path.insert(0, str(ENGINE))   # -I(격리 모드)에서는 PYTHONPATH가 무시되므로 경로를 코드에서 넣는다
sys.path.insert(0, str(REPO / 'tools'))   # 마무리 함수 book_finish.finish
import iec_lib as L
from iec_lib import Book, write_html, F_TAG, F_DET
import book_style as S

L.SAFE_PREFIX.add('1.03')   # 안전 카드 슬롯: 이 접두의 채널은 화면에 X → SX로 쓴다 (예 1.03X00 → 1.03SX00)

# 표제란 값: date · design · project · func(=) · group(++) · loc(+) · doc(&) · rev · total
META = dict(date='2026-12-22', design='SAMPLE', project='SAMPLE-MP', func='SAMPLE', group='A', loc='MP', doc='SIN', rev='v0.1.0', total=4)
book = Book(META)
BLUE = '#0B2E8A'   # 신호 설명 색


def new(no, title, doc, prev, nxt):
    """쪽 하나. doc = 문서 종류 코드(SIN · MUL · PLC · SAF · LAY · NET · SPEC). 쪽 주소 '&PLC/3.5'의 앞부분이 된다."""
    p = book.page(no, prev, nxt, title); p.loc = 'MP'; p.doc = doc; return p


def desc(p, x, y, tag, rating, fn, part, dev_key=None):
    """부품 설명 블록: 장치명(굵게, 자동) → 정격(· 예상 부하) → 기능(진한 파랑) → 형번 → 제조사 → 쪽 링크(맨 아래, 짝이 있을 때만).
    rating · part = 줄 목록, fn = 기능 한 줄('' 이면 뺌). Sheet.info()도 같은 순서지만 DEV:{태그} key를 늘 만든다. 짝이 없는 DEV key는
    resolve가 조용히 넘기므로(미연결 목록에 안 나옴) 짝이 되는 쪽이 없으면 dev_key=None으로 링크 줄을 빼야 빈 줄이 남지 않는다."""
    p.t(x, y, tag, F_TAG)
    yy = y + 12
    for s, c in [(s, '#000') for s in rating] + ([(fn, BLUE)] if fn else []) + [(s, '#000') for s in part]: p.t(x, yy, s, F_DET, color=c); yy += 10
    if dev_key: p.xref_inline(x, yy, dev_key, plan='?')


# ============================================================== 1쪽 단선도
p1 = new(1, '단선도', 'SIN', '', '→ 2')
S.page_title(p1, 24, 40, '단선도', 'AC 220 V → 주 차단기 → SMPS 24 V → CP')
for x, lab in ((120, 'L'), (165.3, 'N')):
    p1.terminal(x, 75)
    p1.wire([(x, 75), (x, 110)], 'L' if lab == 'L' else 'N')
    p1.wire_label(x, 93, '101' + lab, 'BK' if lab == 'L' else 'BU', '2.5 mm²')
p1.t(60, 72, 'AC 220 V 인입', F_DET)
p1.breaker([120, 165.3], 110, [('1', '2'), ('3', '4')], handle=True)
for x, lab in ((120, 'L'), (165.3, 'N')):
    p1.wire([(x, 176), (x, 230)], 'L' if lab == 'L' else 'N')
    p1.wire_label(x, 203, '102' + lab, 'BK' if lab == 'L' else 'BU', '2.5 mm²')
desc(p1, 215, 118, '+MP-MCCB1', ['20 A'], '주 전원 차단', ['SAMPLE-MCB20', '샘플전기'])
p1.rect(100, 230, 150, 60)   # SMPS = 블랙박스 부품
p1.t(175, 262, '-SMPS1', F_TAG, 'middle'); p1.t(175, 274, 'AC/DC 24 V 10 A', F_DET, 'middle')
p1.t(124, 241, 'L', F_DET, 'middle'); p1.t(169, 241, 'N', F_DET, 'middle')
p1.t(125, 286, '0V', F_DET, 'middle'); p1.t(215, 286, '+V', F_DET, 'middle')
desc(p1, 270, 238, '+MP-SMPS1', ['AC 220 V → DC 24 V · 10 A'], '제어 전원', ['SAMPLE-PS240', '샘플전기'])
p1.wire([(215, 290), (215, 345), (410, 345)], 'P')
p1.wire_label(215, 320, 'P24E00', 'DBU', '0.75 mm²')
p1.hlabel(325, 345, 'P24E00')
p1.junction(260, 345, 'P'); p1.junction(410, 345, 'P')
for x, n, a, ld, fn in ((260, '1', '4 A', '1.8 A', '입구 센서 전원'), (410, '2', '4 A', '1.1 A', '출구 센서 전원')):
    p1.wire([(x, 345), (x, 355)], 'P')
    p1.use('cb_pole', x, 355)
    p1.t(x + 3, 361, '1', F_DET); p1.t(x + 3, 419, '2', F_DET)
    p1.wire([(x, 421), (x, 512)], 'P')
    p1.wire_label(x, 445, f'P24E0{n}', 'DBU', '0.75 mm²')
    p1.xref(x, 520, 'out_down', f'P24E0{n}', f'XTB1 CP{n}', key=f'CPOUT:CP{n}')   # target = 행선 글자, key = 짝 이름
    desc(p1, x + 14, 358, f'+MP-CP{n}', [a, f'예상 부하 {ld}'], fn, ['SAMPLE-DCB4', '샘플전기'])
p1.wire([(125, 290), (125, 560)], 'M')
p1.wire_label(125, 330, 'M00E00', 'DBU', '0.75 mm²')
p1.wire_label(125, 500, 'M00E00', 'DBU', '0.75 mm²')
p1.xref(125, 570, 'out_down', 'M00E00', 'XTB1 0V', key='CPOUT:0V')

# ============================================================== 2쪽 DC 분배
p2 = new(2, 'DC 분배', 'MUL', '← 1', '→ 3')
S.page_title(p2, 24, 40, 'DC 분배', 'CP 출력 → 단자대 -XTB1 → 센서 전원')
X = {'P1': 180, 'M1': 250, 'M2': 330, 'P2': 400}
for k, key, nm, tg in (('P1', 'CPOUT:CP1', 'P24E01', 'CP1'), ('P2', 'CPOUT:CP2', 'P24E02', 'CP2')):
    x = X[k]
    p2.xref(x, 120, 'in_down', nm, tg, key=key, up=True)   # up=True: 주소 · 선번을 화살표 위(선 오른쪽)로, 아래 글과 안 겹치게
    p2.wire([(x, 120), (x, 225)], 'P')
    p2.wire_label(x, 170, nm, 'DBU', '0.75 mm²')
p2.xref(290, 120, 'in_down', 'M00E00', '0V', key='CPOUT:0V', up=True)
p2.wire([(290, 120), (290, 160)], 'M'); p2.wire_label(290, 142, 'M00E00', 'DBU', '0.75 mm²')
p2.wire([(250, 160), (330, 160)], 'M'); p2.junction(290, 160, 'M')
p2.hlabel(264, 160, 'M00E00'); p2.hlabel(316, 160, 'M00E00')
p2.wire([(250, 160), (250, 225)], 'M'); p2.wire([(330, 160), (330, 225)], 'M')
p2.wire_label(250, 195, 'M00E01', 'DBU', '0.75 mm²'); p2.wire_label(330, 195, 'M00E02', 'DBU', '0.75 mm²')
p2.rect(160, 225, 260, 50)
for k, lab in (('P1', 'P01'), ('M1', 'N01'), ('M2', 'N02'), ('P2', 'P02')):
    p2.terminal(X[k], 225); p2.terminal(X[k], 275)
    p2.t(X[k], 255, lab, F_DET, 'middle')
desc(p2, 450, 232, '+MP-XTB1', ['DC 24 V'], 'DC 분배', ['SAMPLE-TB4', '샘플단자'])
for k, nm, kind, dev, pm in (('P1', 'P24E01', 'P', 'SQ1', 'P'), ('M1', 'M00E01', 'M', 'SQ1', 'M'), ('M2', 'M00E02', 'M', 'SQ2', 'M'), ('P2', 'P24E02', 'P', 'SQ2', 'P')):
    x = X[k]
    p2.wire([(x, 275), (x, 480)], kind)
    p2.wire_name(x, 305, nm)   # 케이블 줄과 함께 쓰므로 전위 이름만
    p2.xref(x, 490, 'out_down', nm, f'{dev} {"L+" if pm == "P" else "0V"}', key=f'UXTB:MP:XTB1:{dev}:{pm}')
p2.cable([180, 250], 380, 'W-SQ1', '3C 0.34 mm² · 5 m', ('BN', 'BU'), 'left')
p2.cable([330, 400], 380, 'W-SQ2', '3C 0.34 mm² · 5 m', ('BU', 'BN'), 'right')
desc(p2, 560, 300, '+MP-SQ1', ['DC 24 V · 근접 센서'], '시료 통과 감지(입구)', ['SAMPLE-PX1', '샘플센서'], 'DEV:SQ1')
desc(p2, 560, 380, '+MP-SQ2', ['DC 24 V · 근접 센서'], '시료 통과 감지(출구)', ['SAMPLE-PX1', '샘플센서'], 'DEV:SQ2')

# ============================================================== 3쪽 I/O 입력
p3 = new(3, 'I/O 입력', 'PLC', '← 2', '→ 4')
S.page_title(p3, 24, 40, 'I/O 입력', '센서 2개 · 비상정지 1개')


def plc_box(p, x, y, h, card, ch, sig, strip, key):
    """PLC 박스: 카드 · 채널 · 신호(파랑) · I/O 목록 주소, 맨 아래 회색 줄에 카드 단자.
    빽빽한 쪽의 표준 치수는 폭 84 × 높이 66(engine/README.md 표준 치수). 여기서는 넓게 단순화했다."""
    p.rect(x, y, 170, h)
    p.t(x + 4, y + 11, card, F_TAG)
    p.t(x + 80, y + 11, ch, F_DET)
    p.t(x + 4, y + 22, sig, F_DET, color=BLUE)
    p.xref_inline(x + 4, y + 33, key, plan='?')   # 표 칸 · 박스 안 주소는 xref_inline. plan은 옛 인자(짝이 없을 때의 계획 주소), '?'로 둔다
    p.add(f'<rect x="{x}" y="{y + h - 12}" width="170" height="12" fill="#E8E8E8" stroke="#000" stroke-width="0.68"/>')
    p.t(x + 4, y + h - 3, strip, F_DET)


def sensor(p, y, dev, pw, ch, sig, strip, purpose):
    xb = 330
    for dy, pm, nm, lab in ((0, 'P', pw[0], 'L+'), (30, 'M', pw[1], '0V')):
        yy = y + dy
        p.xref(130, yy, 'in_right', nm, f'XTB1 {lab}', key=f'UXTB:MP:XTB1:{dev}:{pm}')
        p.wire([(130, yy), (xb, yy)], pm)
        p.hlabel(215, yy, nm)   # 가로 선 선번
    p.vcable(250, [y, y + 30], f'W-{dev}', '3C 0.34 mm² · 5 m', ('BN', 'BU'))   # 가로 심선을 세로 케이블 줄로 묶음
    p.rect(xb, y - 20, 140, 80)   # 장치 박스
    p.t(xb + 70, y - 8, f'-{dev}', F_TAG, 'middle')
    p.t(xb + 70, y + 3, 'SAMPLE-PX1', F_DET, 'middle')
    p.t(xb + 4, y + 4, 'L+', F_DET); p.t(xb + 4, y + 34, '0V', F_DET)
    p.t(xb + 136, y + 19, 'OUT PNP', F_DET, 'end')
    # 사진이 있으면 p.photo(형번, 파일 경로, x, y, h=, w=). 없으면 회색 자리 상자
    p.add(f'<rect x="{xb + 50}" y="{y + 12}" width="40" height="30" fill="#F4F5F7" stroke="#9AA0A6" stroke-width="0.5"/>')
    p.t(xb + 70, y + 31, '사진 없음', F_DET, 'middle', color='#505050')
    desc(p, xb + 160, y + 25, f'+MP-{dev}', ['DC 24 V · 근접 센서', '컨베이어 위'], purpose, ['SAMPLE-PX1', '샘플센서'], f'DEV:{dev}')
    p.wire([(xb + 140, y + 15), (650, y + 15)], 'S')
    p.hlabel(560, y + 15, ch)
    plc_box(p, 650, y - 9, 56, '-PLC1.2', ch, sig, strip, f'IO:{ch}')


sensor(p3, 140, 'SQ1', ('P24E01', 'M00E01'), '1.02X00', '입구 감지', 'A1 I00', '시료 통과 감지(입구)')
sensor(p3, 260, 'SQ2', ('P24E02', 'M00E02'), '1.02X01', '출구 감지', 'A2 I01', '시료 통과 감지(출구)')

# 안전 입력: 테스트 출력 T0 → NC 접점 → Si0. 두 가닥 모두 선번(T 가닥 'T0', Si 가닥 채널)
yT, yS = 450, 490
p3.line([(340, 432), (460, 432), (460, 515), (340, 515), (340, 432)], dash='3 2')
# 그리는 법을 보이려고 비상정지를 1채널로 단순화했다. 실제 채널 수 · 접점 수는 승인된 안전 회로 자료를 따른다.
p3.t(344, 442, '-SB1', F_TAG)
p3.use('nc_v', 400, yT); p3.use('emo', 396, yT + 20)
p3.t(403, yT + 6, '11', 4.6); p3.t(403, yT + 38, '12', 4.6)
p3.wire([(400, yT), (400, yT - 12), (650, yT - 12)], 'S')
p3.wire([(400, yT + 40), (400, yS + 8), (650, yS + 8)], 'S')
p3.hlabel(560, yT - 12, 'T0')
p3.hlabel(560, yS + 8, '1.03X00')   # SAFE_PREFIX 덕분에 화면에는 1.03SX00
desc(p3, 240, 450, '+MP-SB1', ['비상정지 버튼 · 1NC', '설비 앞면'], '설비 비상정지', ['SAMPLE-EMS1', '샘플스위치'])   # 짝이 되는 쪽(단선도 등)이 없으므로 DEV 링크 없음
plc_box(p3, 650, yT - 30, 96, '-PLC1.3', '1.03X00', '비상정지', 'A1 Si0 · A2 T0', 'IO:1.03X00')

# ============================================================== 4쪽 I/O 목록 (쪽 제목에 'I/O 목록'이 있으면 링크 우선순위에서 목록 쪽으로 친다)
p4 = new(4, 'I/O 목록', 'PLC', '← 3', '')
S.page_title(p4, 24, 40, 'I/O 목록', '-PLC1 입력 카드')
cols = [(70, '채널'), (50, '방향'), (90, '장치'), (140, '신호'), (110, '카드 단자'), (80, '쪽')]
y = S.table_header(p4, 24, 70, cols)          # 표 머리(높이 15), 다음 y를 돌려준다
widths = [w for w, _ in cols]
for ch, d, dev, sig, term, key in (('1.02X00', '입력', '-SQ1', '입구 감지', '-PLC1.2 A1 I00', 'IO:1.02X00'),
                                   ('1.02X01', '입력', '-SQ2', '출구 감지', '-PLC1.2 A2 I01', 'IO:1.02X01'),
                                   ('1.02X02', '입력', '', '예비', '-PLC1.2 A3 I02', None),
                                   ('1.02X03', '입력', '', '예비', '-PLC1.2 A4 I03', None),
                                   ('1.03X00', '안전 입력', '-SB1', '비상정지', '-PLC1.3 A1 Si0 · A2 T0', 'IO:1.03X00')):
    yn = S.table_row(p4, 24, y, widths, [ch, d, dev, sig, term, ''], nowrap=(0, 2))   # nowrap = ID 칸(줄바꿈 없음). 다음 y를 돌려준다
    if key: p4.xref_inline(24 + sum(widths[:5]) + 4, y + 10, key, plan='?')
    y = yn

# ============================================================== 마무리: 짝 맺기 → 점검 → 쓰기
from book_finish import finish   # resolve → DEV 한 끝 점검 → write_html → 미연결_참조.json (tools/book_finish.py)
sys.exit(finish(book, sys.argv[1] if len(sys.argv) > 1 else 'out/샘플_4쪽.html'))
