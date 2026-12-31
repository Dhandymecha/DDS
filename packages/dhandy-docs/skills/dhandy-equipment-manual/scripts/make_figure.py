# 기구 그림·HMI 캡처에 번호 표시(●)를 얹어 SVG로 저장한다. 그림 파일이 없으면 노란 「입력 필요」 자리를 만든다. 그림을 새로 그리지 않는다.
# 사용: python -I make_figure.py <그림.png|jpg|-> "<캡션>" <결과.svg> [--marks 1:0.40:0.20,2:0.70:0.50:0.90:0.10] [--color #D9630B]
#   marks: 번호:x:y(그림 크기에 대한 비율 0~1). 뒤에 표시 위치 x:y를 더 적으면 그 자리에 번호를 달고 선을 긋는다.
# 원고에서는 같은 일을 하는 지시문 `@그림 파일 | 캡션 | marks=…`을 쓴다.
import sys, pathlib
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from manualkit import figure_svg, parse_marks

a = sys.argv[1:]
if len(a) < 3:
    sys.exit(__doc__)
opt = lambda n: a[a.index(n) + 1] if n in a else None
src = None if a[0] == "-" else a[0]
pathlib.Path(a[2]).write_text(figure_svg(src, a[1], parse_marks(opt("--marks")), opt("--color") or "#111111"), encoding="utf-8")
print("ok", a[2])
