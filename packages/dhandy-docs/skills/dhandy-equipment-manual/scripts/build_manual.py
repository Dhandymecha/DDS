# 설비 매뉴얼 원고(md) → 지시문 풀기 → HTML → 「입력 필요」 노란 칸·초안 표시 → PDF → 검사.
# dhandy-docs의 build_html.py·print_pdf.py·qa를 그대로 쓴다. 이 스킬은 앞뒤에서 원고를 풀고 검사만 더한다.
# 사용: python -I build_manual.py <원고.md> <doc.json> <빌드 폴더> [--no-pdf] [--no-check]
# 결과(빌드 폴더): 원고_확정.md · 매뉴얼.html · 매뉴얼.pdf · 입력필요목록.md · fig/
import sys, re, json, subprocess, pathlib
sys.stdout.reconfigure(encoding="utf-8")
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from manualkit import expand
import manualkit
import manualhtml

DOCS = HERE.parents[1] / "dhandy-docs"
args = [a for a in sys.argv[1:] if not a.startswith("--")]
if len(args) < 3:
    sys.exit(__doc__)
src, jpath, out = pathlib.Path(args[0]).resolve(), pathlib.Path(args[1]).resolve(), pathlib.Path(args[2]).resolve()
out.mkdir(parents=True, exist_ok=True)
meta = json.loads(jpath.read_text(encoding="utf-8"))

# 기본값: 설비 매뉴얼 표지·문서 관리 쪽
meta.setdefault("doc_type", "EQUIPMENT MANUAL")
meta.setdefault("doc_label", "설비 매뉴얼 · 사용과 유지보수")
meta.setdefault("control", True)
meta.setdefault("kicker", meta.get("vars", {}).get("설비명", meta["title"]))
meta.setdefault("author", "단디메카")          # 표지 「작성」 칸. 공통 기본값(개인 이름)을 쓰지 않는다
meta.setdefault("nav_label", "설비 매뉴얼")
meta.setdefault("search_hint", "예: 비상정지, 알람 코드")
draft = bool(meta.get("draft"))
if draft:
    meta["distribution"] = meta.get("distribution") or "초안 · 사내 검토용"
    meta.setdefault("basis", [])  # 초안 상태는 표지 배지와 배포 구분에 이미 있다. 문서 기준 칸을 두면 목차 쪽이 비어 보인다
    meta.setdefault("history", [[meta.get("version", "v0.1.0"), meta.get("date", ""), "초안 작성"]])
(out / "doc_확정.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")

md = expand(src.read_text(encoding="utf-8"), src.parent, meta, out)
_ld = [(c, n, run, fr) for (c, n), (run, fr) in manualkit.LEADER_DIAG.items() if run >= 4]       # 4칸(약 12/1000 높이) 이상 이어서 글자 자리를 지나는 선
print(f"지시선이 글자 자리를 지나는 번호 {len(_ld)}개" + ("" if not _ld else ": " + ", ".join(f"{c[:16]} {n}번" for c, n, _r, _f in _ld[:12])))
(out / "지시선_점검.txt").write_text("\n".join(f"{c}\t{n}\t{r}\t{f}" for c, n, r, f in _ld), encoding="utf-8")
(out / "원고_확정.md").write_text(md, encoding="utf-8", newline="\n")

html_path = out / "매뉴얼.html"
r = subprocess.run([sys.executable, "-I", str(DOCS / "html" / "scripts" / "build_html.py"), str(out / "원고_확정.md"), str(out / "doc_확정.json"), str(html_path)],
                   capture_output=True, text=True, encoding="utf-8")
print(r.stdout.strip() or r.stderr.strip())
if r.returncode:
    sys.exit(r.returncode)

CSS = """
.need{background:#FFEF9E;color:#111;padding:0 2px;border-radius:1px;-webkit-print-color-adjust:exact;print-color-adjust:exact}
.pend{background:#FFD8B0;color:#111;padding:0 2px;border-radius:1px;-webkit-print-color-adjust:exact;print-color-adjust:exact}
.document-contents nav a{padding:1.4pt 0 !important;font-size:10pt !important;line-height:1.25 !important}
.document-contents nav a.toc2{font-size:9.5pt !important}
"""
# 설비 매뉴얼 전용 CSS(좌우 기준선, 표 모양, 안전 상자). 공통 dhandy-doc.css는 그대로 둔다.
CSS += (HERE / "manual.css").read_text(encoding="utf-8")
CSS += ":root{--band-img:url(" + manualhtml.band_data_uri() + ")}\n.symc{height:9mm;width:9mm;vertical-align:middle}\n"

# 머리말·바닥글의 「DHANDY MECHA」 글자를 영문 한 줄 로고(벡터 SVG)로 바꾼다. 공통 build_html.py는 그대로 두고 이 스킬의 CSS만 덧붙인다.
# 끄려면 doc.json에 "header_logo": false. 높이 6.9 pt는 머리말 글자(9 pt)의 대문자 높이에 맞춘 값이다.
LOGO_SVG = (HERE.parent / "assets" / "wordmark-en.svg").read_text(encoding="utf-8")
if meta.get("header_logo", True):
    import urllib.parse
    _H = 6.9
    _svg = LOGO_SVG.replace('viewBox="0 0 100000 7258"', f'viewBox="0 0 100000 7258" width="{_H * 100000 / 7258:.2f}pt" height="{_H}pt"', 1)
    _uri = "data:image/svg+xml;charset=utf-8," + urllib.parse.quote(_svg, safe="/:=,;'()!~*-._ ").replace(" ", "%20")
    CSS += ('@page { @top-right { content: url("%s"); padding-bottom: calc(2.2mm - .24pt); }'
            ' @bottom-center { content: url("%s"); padding-top: calc(2.2mm + .26pt); } }\n' % (_uri, _uri))
page = html_path.read_text(encoding="utf-8")
page = page.replace("</style></head>", CSS + "</style></head>", 1)

if meta.get("header_logo", True):                 # 화면(HTML) 맨 끝 「문서 이름 · DHANDY MECHA」 줄의 글자도 같은 로고로
    _inl = LOGO_SVG.replace("<svg ", '<svg role="img" aria-label="DHANDY MECHA" style="height:.72em;width:auto;vertical-align:-.04em" ', 1)
    page = re.sub(r'(<div class="document-end">[^<]*? · )DHANDY MECHA(</div>)', lambda m: m.group(1) + _inl + m.group(2), page, count=1)
page = manualhtml.inlinefx(page)
page = manualhtml.notefx(page)
page = manualhtml.tablefx(page)
page = manualhtml.figkeep(page)
page = manualhtml.tokfx(page)
parts = re.split(r"(<[^>]+>)", page)           # 글자 부분만 바꾼다(속성 안은 건드리지 않는다)
for k in range(0, len(parts), 2):
    parts[k] = re.sub(r"「입력 필요[^」]*」", lambda m: '<span class="need' + (" nw" if len(m.group(0)) <= 16 else "") + '">' + m.group(0).replace(" ", "\u00a0", 1) + '</span>', parts[k])
    parts[k] = re.sub(r"「확정 전[^」]*」", lambda m: '<span class="pend' + (" nw" if len(m.group(0)) <= 16 else "") + '">' + m.group(0).replace(" ", "\u00a0", 1) + '</span>', parts[k])
page = "".join(parts)
html_path.write_text(page, encoding="utf-8", newline="\n")

if "--no-pdf" not in sys.argv:
    r = subprocess.run([sys.executable, "-I", str(DOCS / "html" / "scripts" / "print_pdf.py"), str(html_path), str(out / "매뉴얼.pdf")],
                       capture_output=True, text=True, encoding="utf-8")
    print((r.stdout + r.stderr).strip()[-1500:])
    if r.returncode:
        print("PDF 단계 실패(쪽 넘김 검사 포함). 아래 검사에서 이어 본다.")
import make_blanks                      # 빈칸 목록 HTML: 매뉴얼을 뽑을 때마다 함께 나온다
_bd = make_blanks.build(out, src.parent / "빈칸안내.json", src.parent / "빈칸규칙.json")
if "--draft-guide" in sys.argv or not (src.parent / "빈칸안내.json").exists():     # 안내 문구가 없는 줄을 초안 파일로 뽑는다(채워서 빈칸안내.json에 넣는다)
    _miss = [i for i in _bd["items"] if not i["has_guide"]]
    if _miss:
        (out / "빈칸안내_초안.tsv").write_text("id\t안전\t항목\t적을 것\t역할\t쪽\t지금 적힌 내용\n" + "\n".join(f"{i['id']}\t{'S' if i['safe'] else '-'}\t{i['name']}\t\t{i['role']}\t{','.join(map(str,i['pages']))}\t{i['ctx']}" for i in _miss), encoding="utf-8")
(out / "blanks.json").write_text(json.dumps(_bd, ensure_ascii=False, indent=1), encoding="utf-8")
(out / "빈칸목록.html").write_text(make_blanks.render(_bd, meta), encoding="utf-8", newline="\n")
print(f"안내 문구 없는 줄 {sum(1 for i in _bd['items'] if not i['has_guide'])}개")
print(f"빈칸 목록: 표시 {_bd['total']}곳(입력 필요 {_bd['need']}, 확정 전 {_bd['pend']}) → {_bd['groups']}줄, 안전 값 {sum(1 for i in _bd['items'] if i['safe'])}줄")
if "--no-check" not in sys.argv:
    cmd = [sys.executable, "-I", str(HERE / "check_manual.py"), str(out), str(jpath)] + (["--no-pdf"] if "--no-pdf" in sys.argv else [])
    rc = subprocess.run(cmd).returncode
    if "--no-layout" not in sys.argv:                                    # 좌우 기준선 검사(쪽마다 PDF, 화면 폭 1440·900·390 HTML)
        lay = [sys.executable, "-I", str(HERE / "check_layout.py"), str(out)] + (["--no-pdf"] if "--no-pdf" in sys.argv else [])
        rc = subprocess.run(lay).returncode or rc
    sys.exit(rc)
