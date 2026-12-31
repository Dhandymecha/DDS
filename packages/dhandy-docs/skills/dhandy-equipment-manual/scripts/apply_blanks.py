# 빈칸 목록 HTML에서 저장한 파일(빈칸_입력_*.json)을 원고에 반영한다.
# 사용: python -I apply_blanks.py <저장한 json> <원고 폴더> <빌드 폴더> [--dry]
#   빌드 폴더의 blanks.json(같은 빌드에서 나온 것)과 id를 맞춰 「…」 표시를 입력한 값으로 바꾼다.
#   - 안전 값은 확인자 역할과 확인 날짜(YYYY-MM-DD)가 둘 다 없으면 반영하지 않고 목록에 남긴다.
#   - 표 파일(csv)의 빈 칸이나 변수({{이름}})에서 나온 표시는 원고 글에서 찾을 수 없으므로 doc.json vars는 갱신하고 csv는 안내만 한다.
#   - 반영한 내용은 반영기록.md에 남긴다(어느 표시를 무엇으로, 확인자 역할, 날짜). 원고는 바꾸기 전 .bak로 한 부 둔다.
import sys, json, pathlib, re, shutil
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import make_blanks
sys.stdout.reconfigure(encoding="utf-8")
args = [a for a in sys.argv[1:] if not a.startswith("--")]
if len(args) < 3:
    sys.exit(__doc__)
saved = json.loads(pathlib.Path(args[0]).read_text(encoding="utf-8"))
src_dir, build = pathlib.Path(args[1]), pathlib.Path(args[2])
dry = "--dry" in sys.argv
blanks = json.loads((build / "blanks.json").read_text(encoding="utf-8"))
byid = {i["id"]: i for i in blanks["items"]}
if saved.get("format") != "dhandy-blanks-1":
    sys.exit("이 목록에서 저장한 파일이 아니다")
files = [p for p in src_dir.glob("*.md")]
texts = {p: p.read_text(encoding="utf-8") for p in files}
doc = json.loads((src_dir / "doc.json").read_text(encoding="utf-8")) if (src_dir / "doc.json").exists() else {}
done, skipped, notfound = [], [], []
for id_, s in saved["items"].items():
    it = byid.get(id_)
    val = (s.get("value") or "").strip()
    if not it or not val:
        continue
    if it["safe"] and not (s.get("checker_role") and s.get("checked_date")):
        skipped.append((it["marker"], "안전 값인데 확인자 역할이나 확인 날짜가 없다"))
        continue
    mk = it["marker"]
    alt = mk.replace("「입력 필요", "「입력\u00a0필요").replace("「확정 전", "「확정\u00a0전")
    n = 0
    for p, t in texts.items():
        if it.get("at"):                          # 같은 이름이 여러 줄에 있는 표시는 줄과 순서로 찾아 바꾼다
            out = []
            for ln in t.split("\n"):
                pl = make_blanks.plain(ln)
                ords = sorted({a["n"] for a in it["at"] if a["line"] == pl}, reverse=True)
                for k in ords:
                    pos = -1
                    for _ in range(k + 1):
                        pos = ln.find(mk, pos + 1)
                    if pos >= 0:
                        ln = ln[:pos] + val + ln[pos + len(mk):]; n += 1
                out.append(ln)
            texts[p] = "\n".join(out)
            continue
        for m in (mk, alt):
            c = t.count(m)
            if c:
                t = t.replace(m, val); n += c
        texts[p] = t
    if not n and it["kind"] == "입력 필요" and it["label"] and "vars" in doc and re.search(r"\{\{\s*" + re.escape(it["label"]) + r"\s*\}\}", "".join(texts.values())):
        doc["vars"][it["label"]] = val; n = 1
    (done if n else notfound).append((mk, val, s.get("checker_role", ""), s.get("checked_date", ""), n))
log = ["# 빈칸 반영 기록", "", f"입력 파일: {pathlib.Path(args[0]).name} · 저장일 {saved.get('saved','')}", "", "| 표시 | 반영한 값 | 확인자 역할 | 확인 날짜 | 바꾼 곳 |", "|---|---|---|---|---|"]
log += [f"| {a} | {b} | {c or '-'} | {d or '-'} | {n}곳 |" for a, b, c, d, n in done]
if skipped:
    log += ["", "## 반영하지 않은 것(안전 값)", ""] + [f"- {a}: {b}" for a, b in skipped]
if notfound:
    log += ["", "## 원고 글에서 찾지 못한 것(표 파일의 빈 칸 등. 그 파일에서 직접 고친다)", ""] + [f"- {a} → {b}" for a, b, *_ in notfound]
if not dry:
    for p, t in texts.items():
        if t != p.read_text(encoding="utf-8"):
            shutil.copy2(p, p.with_suffix(".md.bak"))
            p.write_text(t, encoding="utf-8", newline="\n")
    (src_dir / "doc.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8") if doc else None
    (src_dir / "반영기록.md").write_text("\n".join(log) + "\n", encoding="utf-8")
print("\n".join(log))
print(f"\n반영 {len(done)}줄, 안전 값 보류 {len(skipped)}줄, 못 찾음 {len(notfound)}줄" + (" (시험 실행, 파일을 바꾸지 않았다)" if dry else ""))
