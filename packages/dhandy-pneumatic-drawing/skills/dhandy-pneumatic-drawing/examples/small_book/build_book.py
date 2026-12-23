"""가상 설비 공압도면 12쪽 예제: 표지 · 사양표 · 목차 · 공급 계통 · 문 실린더 · 밸브 터미널(회로 + 자리표) · 실린더 두 개를 한 밸브로 · 단동 · 진공과 비례 감압 · 부품 목록 · 배관 목록.

실행:  python -I -B build_book.py out/예제.html [전장도면.pdf]
검사:  python ../../tools/run_checks.py out/예제.html      (PowerShell에서)

전장도면 PDF를 주면 PLC 채널 옆에 초록 주소와 링크가 붙는다. 시험용 전장도면은 elec_stub.py가 만든다.
값 · 형번 · 회로는 모두 지어낸 예시다. 그리는 법과 배치만 가져다 쓰고 값은 자기 설비의 승인된 자료로 바꾼다.
"""
import os, subprocess, sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
sys.dont_write_bytecode = True
REPO = Path(os.environ.get('PDRAW_HOME') or Path(__file__).resolve().parents[2])   # 스킬 폴더. 복사해 쓸 때는 절대 경로로 바꾸거나 PDRAW_HOME을 준다
sys.path[:0] = [str(REPO / 'engine'), str(REPO / 'tools')]
import pdraw as D
from pbook import *

REV, DATE = 'v0.1.0', '2026-12-20'      # 표지 · 개정 표 · 표제란이 모두 이 값을 쓴다
MAKER = 'DEMO'
out = Path(sys.argv[1] if len(sys.argv) > 1 else 'out/예제.html').resolve(); out.parent.mkdir(parents=True, exist_ok=True)
if len(sys.argv) > 2:      # 전장도면이 있으면 주소표를 뽑아 읽는다. 링크는 공압도면 PDF가 놓일 자리에서 본 상대 경로
    elec, ref = Path(sys.argv[2]).resolve(), out.parent / 'elec_refs.json'
    subprocess.run([sys.executable, '-B', str(REPO / 'tools/elec_refs.py'), str(elec), str(ref)], check=True)
    D.load_elec(ref, os.path.relpath(elec, out.parent))

b = PBook('DEMO', 'DEMO', REV, DATE, {'MA': '메인 공급', 'A1': 'A1 투입 문', 'A2': 'A2 이송 · 조립', 'A3': 'A3 배출 문', 'A4': 'A4 스토퍼 · 흡착'})

# ---------------------------------------------------------------- 앞부분
cover(b, 'DEMO 소형 조립 설비 공압도면', 'Small assembly machine, pneumatic drawings',
      info=[('설비 코드', '=DEMO'), ('공급 압력', '0.6 MPa (서비스 유닛 출구)'), ('판', REV)], info2=[('설치 위치', '+LOC 유닛 옆'), ('공기 품질', 'ISO 8573-1 [7:4:4]'), ('날짜', DATE)],
      revs=[(REV, DATE, '첫 판')])
spec(b); toc(b)

# ---------------------------------------------------------------- 공급 계통
supply(b, 101, 'MA', inlet=['건물 압축 공기', '0.7 MPa'],
       service=dict(tag='-Y1', modules=['cut', 'filter', 'reg', 'gauge', 'valve'], coil=('1.11Y00', '주관 공급'),
                    lines=['서비스 유닛 · 무급유', '0.6 MPa · 1200 L/min · 5 µm', 'DEMO-FRU-1200', MAKER], photo='DEMO-FRU-1200'),
       manifold=dict(tag='-Z1', lines=['공급 매니폴드 6구', 'DEMO-DIST-6', MAKER], photo='DEMO-DIST-6'),
       switch=dict(tag='-B1', ch='1.01X00', label='주관 압력 정상', lines=['압력 스위치 · 0.45 MPa', 'DEMO-PSW-10', MAKER]),
       outlets=[(1, 'ø8', '++A1+LOC-Y1 포트 1'), (2, 'ø8', '++A2+LOC-Y1 포트 1'), (3, 'ø8', '++A3+LOC-Y1 포트 1'), (4, 'ø6', '++A4+LOC 밸브 공급'), (5, 'ø6', '++A4+LOC 흡착 · 분사'), (6, None, '예비')])
b.P('MA', '-Y1', '서비스 유닛(수동 차단 · 필터 · 감압 · 공급 밸브)', 'DEMO-FRU-1200', MAKER, 101)
b.P('MA', '-Z1', '공급 매니폴드 6구', 'DEMO-DIST-6', MAKER, 101)
b.P('MA', '-B1', '압력 스위치', 'DEMO-PSW-10', MAKER, 101)

# ---------------------------------------------------------------- 문 실린더: 5/3 가운데 배기 + 속도 조절 + 닫힘 쪽 역류 감압
p = b.new(201, 'DEMO A1 투입 문 공압 회로', 'A1'); unit_box(p)
FLOW = ['한 방향 속도 조절 · 배기 조절', 'DEMO-FC-18-6', MAKER]
LRS_MPA = {'A1': 0.3, 'A3': 0.3}      # 감압 설정값은 유닛마다 여기 한 곳. 회로 설명과 부품 목록이 같이 읽는다
LRS = lambda u: ['감압 밸브(역류) · %.2g MPa' % LRS_MPA[u], '닫힘 힘 제한', 'DEMO-RR-14', MAKER]
column(p, 560, sup=dict(supply_ref(b, 1, 'ø8'), x0=330), lrs=dict(port='2', lines=LRS('A1')), flow=FLOW,
       valve=dict(tag='-Y1', code='E', coils=[('-Y1A', '1.11Y01', '열림'), ('-Y1B', '1.11Y02', '닫힘')], lines=['5/3 가운데 배기 · DC 24 V', '꺼짐: 2 · 4 배기, 손으로 열림', 'DEMO-V53E-14', MAKER], photo='DEMO-V53E-14'),
       cyl=dict(tag='-MA1', lines=['복동 실린더 · ø32 × 300', '투입 문 열림 · 닫힘', 'DEMO-CYL-32-300', MAKER], photo='DEMO-CYL-32-300'),
       sens=[dict(tag='-B1', ch='1.01X01', label='열림', end='rod', lines=['DEMO-SW-P', MAKER]), dict(tag='-B2', ch='1.01X02', label='닫힘', end='cap', lines=['DEMO-SW-P', MAKER])])
b.P('A1', '-MA1', '복동 실린더 ø32 × 300', 'DEMO-CYL-32-300', MAKER, 201)
b.P('A1', '-Y1', '솔레노이드 밸브 5/3 가운데 배기', 'DEMO-V53E-14', MAKER, 201)
b.P('A1', ['-MA1-VA1', '-MA1-VB1'], '한 방향 속도 조절 밸브', 'DEMO-FC-18-6', MAKER, 201, note='실린더 포트 직결')
b.P('A1', '-MA1-VB2', f"감압 밸브(역류) {LRS_MPA['A1']:.2g} MPa", 'DEMO-RR-14', MAKER, 201)
b.P('A1', ['-B1', '-B2'], '실린더 위치 센서 PNP', 'DEMO-SW-P', MAKER, 201)

# ---------------------------------------------------------------- 밸브 터미널
SLOTS = [dict(n=1, code='J', tag='-MA1', model='DEMO-CYL-16-50', use='이송 전 · 후진', kind='cyl', sens=[('-B1', '1.01X03', '전진'), ('-B2', '1.01X04', '후진')], dia='ø4'),
         dict(n=2, code='E', tag='-MA2', model='DEMO-CYL-20-80', use='Z 하강 · 상승', kind='cyl', sens=[('-B3', '1.01X05', '하강'), ('-B4', '1.01X06', '상승')], dia='ø4', check='DEMO-PC-18'),
         dict(n=3, code='J', tag='-MA3', model='DEMO-GRP-20', use='잡음 · 풀음', kind='grip', sens=[('-B5', '1.01X07', '잡음'), ('-B6', '1.01X08', '풀음')], dia='ø4'),
         dict(n=4, code='J', tag='-MA4', model='DEMO-ROT-90', use='90° · 0° 회전', kind='rot', sens=[('-B7', '1.01X09', '90°'), ('-B8', '1.01X10', '0°')], dia='ø4'),
         dict(n=5, code='K', tag='-Z1', model='🟨', use='공기 분사 노즐', kind='dev', dia='ø4', air=['0.6 MPa 이하'], tbd=True),
         dict(n=6, code='J', kind='spare')]
terminal(b, 301, 'A2', '-Y1', slots=SLOTS, npos=8, sup=supply_ref(b, 2, 'ø8'), photo='DEMO-VT-8-IOL',
         iface=dict(name='IO-Link', port='X1 M12', ch='2.05Q1', doc='MUL', cable='W-A2-01', type='DEMO-VT-8-IOL', bits=True),
         lines=['DEMO-VT-8-IOL · 밸브 폭 10 mm · M5', '부하 전원: Class B 포트', MAKER])
b.P('A2', '-Y1', '밸브 터미널 8자리 IO-Link', 'DEMO-VT-8-IOL', MAKER, 301)
b.P('A2', '-MA1', '복동 실린더 ø16 × 50', 'DEMO-CYL-16-50', MAKER, 301); b.P('A2', '-MA2', '복동 실린더 ø20 × 80', 'DEMO-CYL-20-80', MAKER, 301)
b.P('A2', ['-MA2-VA1', '-MA2-VB1'], '파일럿 체크 밸브', 'DEMO-PC-18', MAKER, 301, note='실린더 포트 직결')
b.P('A2', '-MA3', '평행 그리퍼', 'DEMO-GRP-20', MAKER, 301); b.P('A2', '-MA4', '요동 실린더 90°', 'DEMO-ROT-90', MAKER, 301); b.P('A2', '-Z1', '공기 분사 노즐', '🟨', MAKER, 301)
b.P('A2', [f'-B{i}' for i in range(1, 9)], '실린더 위치 센서 PNP', 'DEMO-SW-P', MAKER, 301)
b.Y('++A2+LOC-Z1', '노즐 형번 · 자리', '노즐 사양서', '설계'); b.Y('++A2+LOC-Y1', '코일 비트와 마스터 바이트 순서', '인터페이스 설명서 · 실물 출력 시험', '제어')
b.Y('++A2+LOC-MA2', '체크와 실린더 사이 갇힌 압력을 빼는 방법', '설비 안전 검토', '설계')
for u in ('A1', 'A3'): b.Y(f'++{u}+LOC-MA1', '가운데 배기 뒤 첫 동작이 빨라지는 것의 대책', '설비 안전 검토', '설계')

# ---------------------------------------------------------------- 밸브 하나로 실린더 두 개: 속도 조절은 T 앞에서 같이
p = b.new(401, 'DEMO A3 배출 문 공압 회로 (실린더 두 개 · 밸브 하나)', 'A3'); unit_box(p)
column(p, 420, sup=dict(supply_ref(b, 3, 'ø8'), x0=250), vflow=['인라인 속도 조절 · 배기 조절', 'DEMO-FCI-8', MAKER], lrs=dict(port='2', lines=LRS('A3')), dia='ø8', CL=300, ccx=340,
       valve=dict(tag='-Y1', code='E', coils=[('-Y1A', '1.11Y03', '열림'), ('-Y1B', '1.11Y04', '닫힘')], lines=['5/3 가운데 배기 · DC 24 V', '꺼짐: 2 · 4 배기, 손으로 열림', 'DEMO-V53E-14', MAKER], photo='DEMO-V53E-14'),
       cyl=dict(tag='-MA1', lines=['복동 실린더 · ø32 × 400', '배출 문 왼쪽', 'DEMO-CYL-32-400', MAKER], photo='DEMO-CYL-32-400'),
       sync=dict(tag='-MA2', x=690, lines=['복동 실린더 · ø32 × 400', '배출 문 오른쪽 · 문판으로 -MA1과 묶임', 'DEMO-CYL-32-400', MAKER], photo='DEMO-CYL-32-400'),
       sens=[dict(tag='-B1', ch='1.01X11', label='열림', end='rod', lines=['DEMO-SW-P', MAKER]), dict(tag='-B2', ch='1.01X12', label='닫힘', end='cap', lines=['DEMO-SW-P', MAKER])])
b.P('A3', ['-MA1', '-MA2'], '복동 실린더 ø32 × 400', 'DEMO-CYL-32-400', MAKER, 401); b.P('A3', '-Y1', '솔레노이드 밸브 5/3 가운데 배기', 'DEMO-V53E-14', MAKER, 401)
b.P('A3', ['-Y1-V41', '-Y1-V22'], '인라인 속도 조절 밸브', 'DEMO-FCI-8', MAKER, 401); b.P('A3', '-Y1-V21', f"감압 밸브(역류) {LRS_MPA['A3']:.2g} MPa", 'DEMO-RR-14', MAKER, 401)
b.P('A3', ['-B1', '-B2'], '실린더 위치 센서 PNP', 'DEMO-SW-P', MAKER, 401)

# ---------------------------------------------------------------- 단동 스토퍼(5/2 단솔) + 예비 밸브: 공급을 유닛 안에서 가른다
p = b.new(501, 'DEMO A4 스토퍼 · 예비 밸브 공압 회로', 'A4'); unit_box(p)
v1 = column(p, 420, dia='ø4', meter='in', flow=['한 방향 속도 조절 · 급기 조절', 'DEMO-FC-M5-4', MAKER], CL=250,
            valve=dict(tag='-Y1', code='M', coils=[('-Y1', '1.11Y05', '스토퍼 내림')], lines=['5/2 단솔 · 공압 스프링 · DC 24 V', '꺼짐: 스프링으로 스토퍼 올라감', 'DEMO-V52M-M5', MAKER], photo='DEMO-V52M-M5'),
            cyl=dict(tag='-MA1', single=True, cushion=False, lines=['단동 실린더 · ø20 × 30 · 스프링 복귀', '스토퍼 내림', 'DEMO-CYS-20-30', MAKER], photo='DEMO-CYS-20-30'),
            sens=[dict(tag='-B1', ch='1.01X13', label='내림', end='rod', lines=['DEMO-SW-P', MAKER])])
v2 = column(p, 860, valve=dict(tag='-Y2', code='J', coils=[('-Y2A', '1.11Y06', '예비'), ('-Y2B', '1.11Y07', '예비')], lines=['5/2 쌍안정 · DC 24 V', '예비', 'DEMO-V52J-M5', MAKER], photo='DEMO-V52J-M5'))
supply_branch(p, supply_ref(b, 4, 'ø6'), [(v1['sup'], 'A4.Y1:1', 'ø4', '++A4+LOC-Y1 포트 1'), (v2['sup'], 'A4.Y2:1', 'ø4', '++A4+LOC-Y2 포트 1')], x0=230)
b.P('A4', '-MA1', '단동 실린더 ø20 × 30 스프링 복귀', 'DEMO-CYS-20-30', MAKER, 501); b.P('A4', '-Y1', '솔레노이드 밸브 5/2 단솔', 'DEMO-V52M-M5', MAKER, 501); b.P('A4', '-Y2', '솔레노이드 밸브 5/2 쌍안정', 'DEMO-V52J-M5', MAKER, 501, note='예비')
b.P('A4', '-MA1-VA1', '한 방향 속도 조절 밸브(급기 조절)', 'DEMO-FC-M5-4', MAKER, 501); b.P('A4', '-B1', '실린더 위치 센서 PNP', 'DEMO-SW-P', MAKER, 501)

# ---------------------------------------------------------------- 직접 그리는 쪽: 진공 이젝터 + 비례 감압. 표준 배치 함수가 없는 회로는 pdraw 기호와 등록 함수(T · dev · ch)로 그린다
p = b.new(502, 'DEMO A4 흡착 · 공기 분사 공압 회로', 'A4'); unit_box(p); F = lambda t: b.full('A4', t)
X, Y = 330, 470
q = D.valve32(p, X, Y, 30, ports=False); D.manifold_box(p, X - 66, Y - 118, 250, 188); e = D.ejector(p, X + 60, Y - 92); b.dev('A4', '-Y3', 502)
air(p, [q['2'], (q['2'][0], e['1'][1]), e['1']], 'AS', tube=False); xs = e['3'][0] + 40; air(p, [e['3'], (xs, e['3'][1]), (xs, e['3'][1] + 10)], 'AE', tube=False); D.silencer(p, xs, e['3'][1] + 10)
air(p, [q['3'], (q['3'][0], Y + 46)], 'AE', tube=False); D.silencer(p, q['3'][0], Y + 46)
xv, yv = e['V']; xc = xv + 150      # 진공 배관: 이젝터 V → 패드. 현장에서 까는 튜브라 번호를 붙인다. 조립체 바깥 포트 이름(1 공급 · V 진공)은 테두리 옆에 적고 안쪽 밸브의 포트 번호는 적지 않는다
p.t(q['1'][0] - 3, Y + 78, '1', F_DET, 'end'); p.t(X + 188, Y - 43, 'V', F_DET)
air(p, [(xv, yv), (xv, Y - 40), (xc, Y - 40), (xc, 300)], 'AW'); tube(p, xc, 345, 'A4.Y3:V', 'ø6'); b.T('A4.Y3:V', 'ø6', f"{F('-Y3')} 포트 V(진공)", f"{F('-Z1')} 흡착 패드", 502)
seg(p, [(xc, 300), (xc, 262)], 0.708); p.add(f'<g transform="rotate(180 {xc} 262)">'); D.vacuum_cup(p, xc, 262); p.add('</g>'); b.dev('A4', '-Z1', 502)
blk(p, xc + 20, 240, '+LOC-Z1', ['흡착 패드 · ø20', 'DEMO-CUP-20', MAKER])
xw = xc + 84; dot(p, xc, 385); air(p, [(xc, 385), (xw, 385), (xw, 372)], 'AW'); htube(p, xc + 42, 385, 'A4.Y3:V.2', 'ø4'); b.T('A4.Y3:V.2', 'ø4', 'A4.Y3:V 따옴', f"{F('-B2')} 포트", 502); D.pswitch(p, xw, 372); b.dev('A4', '-B2', 502); b.ch('1.01X14', F('-B2'), 502)
blk(p, xw + 18, 352, '+LOC-B2', [dict(t='1.01X14 흡착 확인', key='1.01X14', doc='PLC'), '진공 스위치 · -60 kPa', 'DEMO-VSW-1', MAKER])
xl = q['2'][0] - 45 - 16; b.ch('1.11Y08', F('-Y3'), 502)
blk(p, X - 76, Y - 70, '+LOC-Y3', [dict(t='1.11Y08 흡착', key='1.11Y08', doc='PLC'), '진공 이젝터 · 솔레노이드 밸브 내장', '꺼짐: 흡착 풀림', 'DEMO-EJ-10', MAKER], side='end')
# 비례 감압 → 분사 노즐
XP = 820; r = D.regulator_prop(p, XP, Y, 30); b.dev('A4', '-Y4', 502); b.dev('A4', '-Z2', 502); b.ch('1.21Y00', F('-Y4'), 502)
air(p, [r['3'], (r['3'][0], Y + 46), (XP + 40, Y + 46), (XP + 40, Y + 54)], 'AE', tube=False); D.silencer(p, XP + 40, Y + 54)
air(p, [r['2'], (XP, 300)], 'AW'); tube(p, XP, 380, 'A4.Y4:2', 'ø6'); b.T('A4.Y4:2', 'ø6', f"{F('-Y4')} 포트 2", f"{F('-Z2')} 에어 입구", 502)
D.nozzle(p, XP, 300)
blk(p, XP + 20, 282, '+LOC-Z2', ['분사 노즐 · 0.5 MPa 이하', 'DEMO-NZ-2', MAKER])
blk(p, XP + 60, Y - 20, '+LOC-Y4', [dict(t='1.21Y00 압력 설정 0~10 V', key='1.21Y00', doc='PLC'), '비례 감압 밸브 · 0.05~0.5 MPa', '꺼짐: 2 → 3 배기', 'DEMO-PR-05', MAKER])
supply_branch(p, supply_ref(b, 5, 'ø6'), [(q['1'], 'A4.Y3:1', 'ø6', F('-Y3') + ' 포트 1'), (r['1'], 'A4.Y4:1', 'ø6', F('-Y4') + ' 포트 1')], x0=230)
b.P('A4', '-Y3', '진공 이젝터(솔레노이드 밸브 내장)', 'DEMO-EJ-10', MAKER, 502); b.P('A4', '-Z1', '흡착 패드 ø20', 'DEMO-CUP-20', MAKER, 502); b.P('A4', '-B2', '진공 스위치', 'DEMO-VSW-1', MAKER, 502)
b.P('A4', '-Y4', '비례 감압 밸브', 'DEMO-PR-05', MAKER, 502); b.P('A4', '-Z2', '분사 노즐', 'DEMO-NZ-2', MAKER, 502)

# ---------------------------------------------------------------- 목록 · 마무리
lists(b, 901, 911)
sys.exit(finish(b, out))
