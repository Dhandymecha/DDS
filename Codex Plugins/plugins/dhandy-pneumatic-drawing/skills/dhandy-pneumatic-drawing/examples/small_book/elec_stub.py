"""small_book의 전장도면 링크를 시험할 때 쓰는 가짜 전장도면 3쪽(I/O 카드 두 쪽 + 통신 마스터 한 쪽).   python -I -B elec_stub.py out/전장.pdf

실제 일에서는 전장도면 스킬로 만든 PDF를 그대로 넣는다.
"""
import os, subprocess, sys
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8'); sys.dont_write_bytecode = True
REPO = Path(os.environ.get('PDRAW_HOME') or Path(__file__).resolve().parents[2]); sys.path[:0] = [str(REPO / 'engine')]
import iec_lib as L
from iec_lib import Book, F_TAG, F_DET

out = Path(sys.argv[1] if len(sys.argv) > 1 else 'out/전장.pdf').resolve(); out.parent.mkdir(parents=True, exist_ok=True)
b = Book(dict(date='2026-12-20', design='', project='DEMO', func='DEMO', group='MA', loc='MP', doc='PLC', rev='v0.1.0', total=3, kind='전장도면(시험용)'))
IN = {0: '++MA+LOC-B1', 1: '++A1+LOC-B1', 2: '++A1+LOC-B2', 3: '++A2+LOC-B1', 4: '++A2+LOC-B2', 5: '++A2+LOC-B3', 6: '++A2+LOC-B4', 7: '++A2+LOC-B5', 8: '++A2+LOC-B6', 9: '++A2+LOC-B7', 10: '++A2+LOC-B8',
      11: '++A3+LOC-B1', 12: '++A3+LOC-B2', 13: '++A4+LOC-B1', 14: '++A4+LOC-B2'}
OUT = {0: '++MA+LOC-Y1', 1: '++A1+LOC-Y1A', 2: '++A1+LOC-Y1B', 3: '++A3+LOC-Y1A', 4: '++A3+LOC-Y1B', 5: '++A4+LOC-Y1', 6: '++A4+LOC-Y2A', 7: '++A4+LOC-Y2B', 8: '++A4+LOC-Y3'}
for no, title, pre, m in ((330, 'PLC 디지털 입력 1.01', '1.01X', IN), (340, 'PLC 디지털 출력 1.11 · 아날로그 출력 1.21', '1.11Y', OUT)):
    p = b.page(no, '', '', title); p.doc = 'PLC'
    for n, dev in m.items():
        x, y = 50 + (n % 8) * 138, 120 + (n // 8) * 200; p.t(x, y, f'{pre}{n:02d}', F_TAG); p.t(x, y + 12, dev, F_DET); p.wire([(x + 10, y + 20), (x + 10, y + 90)]); p.wire_label(x + 10, y + 60, '1', 'BU', '0.5')
    if no == 340: p.t(50, 600, '1.21Y00', F_TAG); p.t(50, 612, '++A4+LOC-Y4', F_DET)
p = b.page(350, '', '', 'IO-Link 마스터 2.05'); p.doc = 'MUL'; p.t(400, 200, '2.05Q1', F_TAG); p.t(400, 212, '++A2+LOC-Y1', F_DET)
b.resolve(); L.write_html(b, out.with_suffix('.html'), '')
sys.exit(subprocess.run([sys.executable, '-B', str(REPO / 'tools/fast_pdf.py'), str(out.with_suffix('.html')), str(out), '1'], cwd=REPO / 'engine').returncode)
