# 새 설비 매뉴얼 작업 폴더를 만든다: 뼈대 원고, doc.json, 알람·소모품 목록 틀.
# 사용: python -I new_manual.py <작업 폴더> "<설비 이름>" [--docno DM-MAN-XXX-001]
import sys, json, shutil, pathlib, datetime
sys.stdout.reconfigure(encoding="utf-8")
T = pathlib.Path(__file__).resolve().parents[1] / "templates"
a = [x for x in sys.argv[1:] if not x.startswith("--")]
if len(a) < 2:
    sys.exit(__doc__)
dest = pathlib.Path(a[0])
dest.mkdir(parents=True, exist_ok=True)
docno = sys.argv[sys.argv.index("--docno") + 1] if "--docno" in sys.argv else "DM-MAN-XXX-001"
for src, name in (("manual.template.md", "manual.md"), ("알람.sample.csv", "알람.csv"), ("소모품.sample.csv", "소모품.csv")):
    if (dest / name).exists():
        print("있어서 건너뜀:", name)
    else:
        shutil.copy(T / src, dest / name)
doc = json.loads((T / "doc.template.json").read_text(encoding="utf-8"))
doc["title"] = f"{a[1]} 매뉴얼"
doc["vars"]["설비명"] = a[1]
doc["docno"] = docno
doc["date"] = datetime.date.today().strftime("%Y. %m. %d.").replace(". 0", ". ")
if not (dest / "doc.json").exists():
    (dest / "doc.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
print("만들었다:", dest)
print("다음: 질문 4가지(설비 이름·용도, 특수 위험, 자료 위치, 최종 확인자)를 받아 doc.json과 manual.md를 채운다.")
