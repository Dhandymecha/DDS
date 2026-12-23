# 그림 PNG가 인쇄 폭에서 300 dpi 이상인지, 높이가 150 mm 이하로 들어가는지 본다.
# 사용: python -I check_figure.py <그림.png 또는 폴더> [--print-mm 180]
import sys, struct, pathlib
sys.stdout.reconfigure(encoding="utf-8")
args = sys.argv[1:]
mm = float(args[args.index("--print-mm") + 1]) if "--print-mm" in args else 180.0
target = pathlib.Path(args[0])
files = sorted(target.glob("*.png")) if target.is_dir() else [target]
bad = 0
for p in files:
    b = p.read_bytes()[:24]
    if b[:8] != b"\x89PNG\r\n\x1a\n":
        print(f"PNG 아님\t{p.name}"); bad += 1; continue
    w, h = struct.unpack(">II", b[16:24])
    dpi = w / (mm / 25.4)
    hmm = mm * h / w
    note = []
    if dpi < 295: note.append(f"해상도 {dpi:.0f} dpi(300 미만)")
    if hmm > 150: note.append(f"높이 {hmm:.0f} mm(150 넘음, 문서에서 줄어듦)")
    print(f"{'확인' if note else '통과'}\t{p.name}\t{w}×{h}px\t{dpi:.0f} dpi\t높이 {hmm:.0f} mm\t{' · '.join(note)}")
    bad += bool(note)
print(f"그림 검사: {len(files)}개 중 {bad}개 확인 필요")
sys.exit(1 if bad else 0)
