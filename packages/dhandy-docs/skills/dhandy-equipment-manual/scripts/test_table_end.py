# 표 끝 선 검사 시험: 쪽을 넘는 목록표를 manual.css로 뽑아 check_layout.py가 떨어진 선·머리행 조각을 잡는지 본다.
#  1) 지금 manual.css: 통과해야 한다   2) 옛 머리행 칠(위로 1 pt 번지는 그림자): 실패해야 한다(검사가 살아 있다는 증거)
# 사용: python -I test_table_end.py
import sys, pathlib, subprocess, tempfile, re
sys.stdout.reconfigure(encoding="utf-8")
here = pathlib.Path(__file__).resolve().parent
css = (here / "manual.css").read_text(encoding="utf-8")
OLD = (".t-list th, .t-kv th { background: var(--t-fillimg) left top / 100% calc(100% - 1pt) no-repeat; border: 0; "
       "box-shadow: .3pt -1pt 0 0 var(--t-head), -.3pt -1pt 0 0 var(--t-head); }")
cur = re.search(r"\.t-list th, \.t-kv th \{[^}]*\}", css).group(0)
def doc(rows):
    body = "".join(f"<tr><td>행 {i}</td><td>{'긴 설명 ' * (3 + i % 5)}</td><td>값 {i}</td></tr>" for i in range(rows))
    return ("<html><head><meta charset='utf-8'><style>@page{size:A4;margin:25mm 10mm}body{margin:0;font-family:sans-serif}"
            ":root{--ink:#111}" + css + "</style></head><body><div style='page-break-after:always'>표지</div>"
            "<div class='table-wrap'><table class='t-list'><thead><tr><th>코드</th><th>이름</th><th>조치</th></tr></thead><tbody>" + body + "</tbody></table></div></body></html>")
def run(style, rows):
    from playwright.sync_api import sync_playwright
    out = pathlib.Path(tempfile.mkdtemp(prefix="te_"))
    h = doc(rows).replace(cur, style) if style else doc(rows)
    (out / "t.html").write_text(h, encoding="utf-8")
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(); pg.goto((out / "t.html").as_uri(), wait_until="load"); pg.emulate_media(media="print")
        pg.pdf(path=str(out / "매뉴얼.pdf"), prefer_css_page_size=True, print_background=True); b.close()
    r = subprocess.run([sys.executable, "-I", str(here / "check_layout.py"), str(out), "--no-html"], capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout
ok_hits = []
for rows in (40, 41, 42, 43, 44, 45, 46):               # 표가 쪽 끝에서 끊기는 위치를 바꿔 본다
    code, out = run(None, rows)
    if code != 0 and "[표 끝 선]" in out: ok_hits.append(rows)
bad_hits = []
for rows in (40, 41, 42, 43, 44, 45, 46):
    code, out = run(OLD, rows)
    if code != 0 and "[표 끝 선]" in out: bad_hits.append(rows)
print("지금 칠: 표 끝 선 실패", ok_hits or "없음", "| 옛 칠: 표 끝 선 실패", bad_hits or "없음")
if ok_hits or not bad_hits:
    print("시험 실패" + (": 지금 칠에서 실패가 나왔다" if ok_hits else "") + ("" if bad_hits else ": 옛 칠의 떨어진 선을 검사가 잡지 못했다"))
    sys.exit(1)
print("표 끝 선 시험 통과")
