"""가장 짧은 공압도면 4쪽: 공급 계통 · 실린더 한 개 회로 · 부품 목록 · 배관 목록. 설치가 되었는지 처음 돌려 볼 때 쓴다. 새 설비의 뼈대는 small_book이다.

실행:  python -I -B build_sample.py out/샘플.html
검사:  python ../../tools/run_checks.py out/샘플.html      (PowerShell에서)
값 · 형번은 모두 지어낸 예시다.
"""
import os, sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
sys.dont_write_bytecode = True
REPO = Path(os.environ.get('PDRAW_HOME') or Path(__file__).resolve().parents[2])   # 스킬 폴더. 복사해 쓸 때는 절대 경로로 바꾸거나 PDRAW_HOME을 준다
sys.path[:0] = [str(REPO / 'engine')]
from pbook import *

b = PBook('DEMO', 'DEMO', 'v0.1.0', '2026-12-20', {'MA': '메인 공급', 'A1': 'A1 클램프'})

# 101쪽 공급: 인입 → 서비스 유닛 → 매니폴드 → 유닛
supply(b, 101, 'MA', inlet=['건물 압축 공기', '0.7 MPa'],
       service=dict(tag='-Y1', modules=['cut', 'filter', 'reg', 'gauge'], lines=['서비스 유닛 · 0.5 MPa', 'DEMO-FR-800', 'DEMO']),
       manifold=dict(tag='-Z1', lines=['공급 매니폴드 3구', 'DEMO-DIST-3', 'DEMO']),
       outlets=[(1, 'ø6', '++A1+LOC-Y1 포트 1'), (2, None, '예비'), (3, None, '예비')])
b.P('MA', '-Y1', '서비스 유닛(수동 차단 · 필터 · 감압)', 'DEMO-FR-800', 'DEMO', 101); b.P('MA', '-Z1', '공급 매니폴드 3구', 'DEMO-DIST-3', 'DEMO', 101)

# 201쪽 회로: 5/2 쌍안정 밸브 하나 + 복동 실린더 하나 + 속도 조절
p = b.new(201, 'DEMO A1 클램프 공압 회로', 'A1'); unit_box(p)
column(p, 560, sup=dict(supply_ref(b, 1, 'ø6'), x0=330), dia='ø4', flow=['한 방향 속도 조절 · 배기 조절', 'DEMO-FC-M5-4', 'DEMO'],
       valve=dict(tag='-Y1', code='J', coils=[('-Y1A', '1.11Y00', '잠금'), ('-Y1B', '1.11Y01', '풀림')], lines=['5/2 쌍안정 · DC 24 V', '꺼짐: 마지막 자리 유지', 'DEMO-V52J-M5', 'DEMO']),
       cyl=dict(tag='-MA1', lines=['복동 실린더 · ø16 × 30', '클램프 잠금 · 풀림', 'DEMO-CYL-16-30', 'DEMO']),
       sens=[dict(tag='-B1', ch='1.01X00', label='잠금', end='rod', lines=['DEMO-SW-P', 'DEMO']), dict(tag='-B2', ch='1.01X01', label='풀림', end='cap', lines=['DEMO-SW-P', 'DEMO'])])
b.P('A1', '-MA1', '복동 실린더 ø16 × 30', 'DEMO-CYL-16-30', 'DEMO', 201); b.P('A1', '-Y1', '솔레노이드 밸브 5/2 쌍안정', 'DEMO-V52J-M5', 'DEMO', 201)
b.P('A1', ['-MA1-VA1', '-MA1-VB1'], '한 방향 속도 조절 밸브', 'DEMO-FC-M5-4', 'DEMO', 201); b.P('A1', ['-B1', '-B2'], '실린더 위치 센서 PNP', 'DEMO-SW-P', 'DEMO', 201)

# 901 · 911쪽 목록은 회로를 다 그린 뒤 등록된 것으로 만든다
lists(b, 901, 911)
sys.exit(finish(b, sys.argv[1] if len(sys.argv) > 1 else 'out/샘플.html'))
