# 알람·부품·소모품 목록 파일(csv·xlsx)을 원고용 md 표로 바꾼다. 빈 칸은 「입력 필요」가 된다.
# 사용: python -I make_table.py <목록.csv|xlsx> "<표 제목>" [--cols 코드,이름,원인,조치] [--where 모듈=이송] [--w !1000,2000,3000,4000] [--wide] [--sheet 시트명]
# 원고에서 바로 쓰려면 같은 일을 하는 지시문 `@표 목록.csv | 제목 | cols=… | where=열=값 | w=…`가 있다(build_manual.py가 풀어 준다).
import sys, pathlib
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from manualkit import table_md

a = sys.argv[1:]
if len(a) < 2:
    sys.exit(__doc__)
opt = lambda n: a[a.index(n) + 1] if n in a else None
where = tuple(opt("--where").split("=", 1)) if opt("--where") else None
print(table_md(a[0], a[1], cols=opt("--cols").split(",") if opt("--cols") else None, where=where,
               widths=opt("--w"), wide="--wide" in a, sheet=opt("--sheet")))
