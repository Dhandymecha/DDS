# check_pagebreak.py 시험: (1) 실제로 행이 두 쪽으로 갈라진 표는 계속 잡는다. (2) 머리행이 같은 서로 다른 표가 쪽 끝과 다음 쪽 첫머리에 있어도 이어진 표로 보지 않는다.
# 사용: python -I test_pagebreak.py   (Playwright chromium 필요)
import sys, json, pathlib, subprocess, tempfile
sys.stdout.reconfigure(encoding="utf-8")
HERE = pathlib.Path(__file__).resolve().parent
CHK = pathlib.Path(sys.argv[sys.argv.index("--check") + 1]) if "--check" in sys.argv else HERE / "check_pagebreak.py"     # --check: 다른 판의 검사 스크립트로 시험(고치기 전 판이 이 시험에서 실패하는지 볼 때)
CSS = "@page{size:A4;margin:25mm 10mm}body{font:9pt/1.5 sans-serif}table{border-collapse:collapse;width:100%;table-layout:fixed}td,th{border:.6pt solid #444;padding:3pt 6pt;vertical-align:top}thead{display:table-header-group}"
HEAD = "<thead><tr><th>번호</th><th>항목</th><th>하는 일</th></tr></thead>"
def rows(a, b): return "".join(f"<tr><td>{i}</td><td>항목 {i}</td><td>동작 {i}</td></tr>" for i in range(a, b))
filler = "<p>채움 문단입니다.</p>" * 26
filler2 = "<p>채움 문단입니다.</p>" * 29
# 갈라짐: 쪽 끝에서 키 큰 행이 두 쪽으로 갈라지게 한다(break-inside: auto)
split = f"<style>{CSS}tr{{break-inside:auto}}</style><div>{filler}</div><table>{HEAD}<tbody>{rows(1,3)}<tr><td>3</td><td>키 큰 행</td><td>{'긴 설명이 이어진다. ' * 45}</td></tr>{rows(4,8)}</tbody></table>"
# 서로 다른 표: 첫 표가 쪽 끝에서 끝나고 둘째 표(새 제목)가 다음 쪽 첫머리에서 시작. 둘째 표 첫 행의 번호 칸은 비어 있다
FILL = "td,th{border:0;border-bottom:1.4pt solid #fff;background:#F2F2F2}th{background:#E4E4E4}body{background:#fff}"
twin = f"<style>{CSS}{FILL}tr{{break-inside:avoid}}.cap{{font-weight:700;margin:8pt 0 4pt}}</style><div>{filler2}</div><div class='cap'>표 1. 앞 표</div><table>{HEAD}<tbody>{rows(1,6)}</tbody></table><div style='break-before:page'></div><div style='border:.6pt solid #444;height:80pt'></div><div class='cap'>표 2. 뒤 표</div><table>{HEAD}<tbody><tr><td></td><td>번호 없는 행</td><td>그림 설명</td></tr>{rows(2,6)}</tbody></table>"
COVER = "<div style='break-after:page'>표지(검사는 첫 쪽을 표지로 보고 건너뛴다)</div>"
def run(name, html):
    html = html.replace("</style>", "</style>" + COVER, 1)
    from playwright.sync_api import sync_playwright
    tmp = pathlib.Path(tempfile.mkdtemp()); pdf = tmp / f"{name}.pdf"
    with sync_playwright() as pw:
        b = pw.chromium.launch(); pg = b.new_page(); pg.set_content(html); pg.pdf(path=str(pdf), prefer_css_page_size=True, print_background=True); b.close()
    out = tmp / f"{name}.json"
    subprocess.run([sys.executable, "-I", str(CHK), str(pdf), "--json", str(out)], capture_output=True)
    r = json.loads(out.read_text(encoding="utf-8")); return r
def has(r, key): return any(key in f[1] for f in r.get("fail", []))
ok = True
r1 = run("split", split); a = has(r1, "표 행이 두 쪽으로 갈라짐")
r2 = run("twin", twin); b = has(r2, "표 행이 두 쪽으로 갈라짐")
print("갈라진 표를 잡는다:", "통과" if a else "실패", "| 서로 다른 표를 이어진 표로 보지 않는다:", "통과" if not b else "실패")
sys.exit(0 if a and not b else 1)
