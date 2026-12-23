# -*- coding: utf-8 -*-
"""보고용 PPTX 검사(Windows PowerPoint 필요).

  python qa_report.py 결과.pptx --out png                 전 쪽 PNG(가로 1920)와 검사
  python qa_report.py 결과.pptx --out png --only 4,9      고친 쪽만
  python qa_report.py 결과.pptx --out png --sheet 모음.png  전 쪽을 한 장에 모은 그림도 만든다

막는 것: 표가 글에 밀려 늘어남, 겹침, 바닥글 침범, 글 넘침, Pretendard 외 글꼴. 끝줄에 한두 낱말만 남은 칸은 알림으로 보여 준다.
"""
import argparse
import io
import subprocess
import sys
import zipfile
from pathlib import Path

from PIL import Image
from pptx import Presentation


def read(path):
    """python-pptx는 .potx를 열지 못하므로 종류 표시만 바꿔 읽는다. 원본은 그대로다."""
    buf = io.BytesIO()
    with zipfile.ZipFile(path) as a, zipfile.ZipFile(buf, 'w') as b:
        for it in a.infolist():
            v = a.read(it.filename)
            b.writestr(it, v.replace(b'template.main+xml', b'presentation.main+xml') if it.filename == '[Content_Types].xml' else v)
    buf.seek(0)
    return Presentation(buf)


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser()
    ap.add_argument('pptx')
    ap.add_argument('--out', required=True, help='PNG를 넣을 폴더')
    ap.add_argument('--only', default='', help='검사할 쪽 번호(쉼표로 구분)')
    ap.add_argument('--sheet', help='전 쪽 모음 그림 경로')
    a = ap.parse_args()
    ps = Path(__file__).resolve().parent / 'qa_report.ps1'
    r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(ps), '-Pptx', a.pptx, '-OutDir', a.out] + (['-Only', a.only] if a.only else []), capture_output=True)
    if r.returncode:
        sys.exit('PowerPoint 검사를 돌리지 못했다:\n' + r.stderr.decode('cp949', 'ignore')[:1500])
    want = {}
    for i, s in enumerate(read(a.pptx).slides, 1):
        for sh in s.shapes:
            if sh.has_table:
                want.setdefault((i, sh.name), []).append(sum(x.height for x in sh.table.rows) / 12700)
    bad, note = [], []
    for ln in (Path(a.out) / 'qa.txt').read_text(encoding='utf-8').splitlines():
        if ln.startswith('TBL|'):
            _, i, nm, h = ln.split('|')
            w = want[(int(i), nm)].pop(0)
            if float(h) - w > 1.5:
                bad.append(f'[{i}] 표가 늘어남: {nm} {w:.0f} → {float(h):.0f} pt')
        elif ln.startswith('INFO|'):
            print(ln[5:])
            for f in ln.split('글꼴 ')[1].split(' / ')[0].split(','):
                if not f.startswith('Pretendard'):
                    bad.append(f'Pretendard 외 글꼴: {f}')
        else:
            (note if '끝줄 외톨이' in ln else bad).append(ln)
    if a.sheet:
        fs = sorted(Path(a.out).glob('[0-9][0-9].png'))
        w, h, c, g = 640, 360, 4, 16
        im = Image.new('RGB', (c * (w + g) + g, -(-len(fs) // c) * (h + g) + g), (214, 214, 214))
        for i, f in enumerate(fs):
            im.paste(Image.open(f).convert('RGB').resize((w, h), Image.LANCZOS), (g + i % c * (w + g), g + i // c * (h + g)))
        im.save(a.sheet, optimize=True)
    for n in note:
        print('알림:', n)
    for b in bad:
        print('고칠 것:', b)
    print('QA 실패' if bad else 'QA 통과')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
