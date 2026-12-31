# 단디메카 문서 md → HTML 한 권(왼쪽 목차·A4 종이·풀 블리드 표지).
# Word 빌더(word/scripts/gen.py)와 같은 md·같은 doc.json을 읽는다. 하나의 원본에서 두 형식이 나온다.
#
# 사용: python -I build_html.py <본문.md> <doc.json> <결과.html>
#   본문.md 대신 md 파일 여러 개를 ;로 이어 주면 차례로 한 권에 묶는다(장 번호는 이어서 매김).
import sys, re, json, html, base64, pathlib
sys.stdout.reconfigure(encoding="utf-8")


def mini_md(txt):
    """문단·글머리표·번호 목록(2단계까지)만 다루는 작은 변환기. 외부 패키지 없이 돈다."""
    out, stack, para = [], [], []
    def close_para():
        if para:
            out.extend("<p>" + inline(x) + "</p>" for x in para); para.clear()   # Word 빌더처럼 한 줄 = 한 문단
    def close_lists(depth=0):
        while len(stack) > depth:
            out.append(f"</li></{stack.pop()}>")
    for ln in txt.split("\n"):
        if not ln.strip():
            close_para(); continue
        m = re.match(r"^(\s*)([-*]|\d+\.)\s+(.*)$", ln)
        if m:
            close_para()
            depth = 1 + min(len(m.group(1).expandtabs(4)) // 2, 1)
            tag = "ol" if m.group(2)[0].isdigit() else "ul"
            if len(stack) < depth:
                out.append(f"<{tag}><li>")
                stack.append(tag)
            else:
                close_lists(depth)
                if stack[-1] != tag:
                    close_lists(depth - 1); out.append(f"<{tag}><li>"); stack.append(tag)
                else:
                    out.append("</li><li>")
            out.append(inline(m.group(3)))
            continue
        if stack and ln.startswith((" ", "\t")):
            out.append(" " + inline(ln.strip())); continue
        close_lists(); para.append(ln.strip())
    close_para(); close_lists()
    return "\n".join(out)

HERE = pathlib.Path(__file__).resolve().parent
SKILL = HERE.parents[1]
sys.path.insert(0, str(HERE))
from flow import render_flow
from infosvg import render as render_info

srcs = [pathlib.Path(p) for p in sys.argv[1].split(";")]
meta = json.loads(pathlib.Path(sys.argv[2]).read_text(encoding="utf-8"))
out = pathlib.Path(sys.argv[3])

font_dir = SKILL / "assets" / "fonts" / "pretendard"
font_license = (font_dir / "OFL.txt").read_text(encoding="utf-8")
CSS = re.sub(r"/\*.*?\*/", "", (SKILL / "html" / "assets" / "dhandy-doc.css").read_text(encoding="utf-8"), flags=re.S)
for font_name in ("Pretendard-Regular.woff2", "Pretendard-Bold.woff2"):
    font_url = "data:font/woff2;base64," + base64.b64encode((font_dir / font_name).read_bytes()).decode()
    CSS = CSS.replace("../../assets/fonts/pretendard/" + font_name, font_url)
CSS = "/* Pretendard v1.3.9\n" + font_license + "\n*/\n" + CSS
def uri(p, mime=None):
    b = pathlib.Path(p).read_bytes()
    q = meta.get("jpeg") if "meta" in globals() else None      # doc.json "jpeg": 90 → 큰 PNG 그림(0.4 MB 넘음)을 JPEG로 넣어 PDF를 가볍게
    if q and b[:4] == b"\x89PNG" and len(b) > 400_000:
        import io
        from PIL import Image
        im = Image.open(io.BytesIO(b)).convert("RGBA")
        bg = Image.new("RGB", im.size, "white"); bg.paste(im, mask=im.getchannel("A"))
        buf = io.BytesIO(); bg.save(buf, "JPEG", quality=int(q), optimize=True, subsampling=0); b = buf.getvalue()
    if mime is None:
        if pathlib.Path(p).suffix.lower() == ".svg":
            mime = "image/svg+xml"
        elif b[:2] == b"\xff\xd8":
            mime = "image/jpeg"
        else:
            mime = "image/png"
    return f"data:{mime};base64," + base64.b64encode(b).decode()
LOGO = uri(SKILL / "assets" / "brand" / "dhandy_logo.png")
FILL = {"ok": ("확정", "충족", "적합", "수용", "완료", "있음"),
        "pending": ("미결", "협의 필요", "시운전 확인", "시험 후 확정", "자료 대기", "고객 협의", "계산 전", "자료 확인 중", "설계 검토 중", "협의", "없음"),
        "warn": ("잠정", "조건부", "시험 중", "남은 위험", "고객 유틸리티")}
def is_id_header(text):
    c = " ".join(text.strip().lower().replace("_", " ").split()).replace(" ", "").replace("**", "")
    return c == "id" or c.endswith("id") or "번호" in c or "코드" in c or c in {"partno", "partno.", "rev", "rev.", "no", "no."}
esc = lambda t: html.escape(t, quote=False)

def inline(t):
    t = esc(t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"(?<![A-Za-z0-9&#-])([A-Z][A-Z0-9]{0,5}-[A-Z0-9]{0,3}[0-9][A-Z0-9]{0,4})(?![A-Za-z0-9-])", r'<span class="nowrap">\1</span>', t)   # ID·형번은 줄바꿈하지 않는다
    return t.replace("&lt;br&gt;", "<br>").replace("&lt;br/&gt;", "<br>")

def status_class(t):
    s = t.strip()
    for cls, keys in (("warn", FILL["warn"]), ("pending", FILL["pending"]), ("ok", FILL["ok"])):
        if any(s.startswith(k) for k in keys):
            return cls
    return None

KEEP_MM = 100         # 이 높이 이하로 짐작되는 표·흐름은 쪽에서 나누지 않는다
def text_mm(t):
    """9 pt 글 폭 짐작(mm): 한글·전각 2.9, 그 밖 1.6"""
    return sum(2.9 if ord(c) > 0x2E7F else 1.6 for c in re.sub(r"\*\*|`", "", t))
def auto_spec(rows, wide):
    """폭 지정(w=)이 없는 표의 열 폭(0.1 mm 단위). Word gen.py auto_spec과 같은 생각: ID류 열은 가장 긴 값에 맞춰 고정하고
    나머지는 글자 수에 비례해 나눈다. 낱말이 칸 안에서 쪼개지지 않을 최소 폭을 지키고, 한 열이 너무 커지지 않게 막는다."""
    total, PAD, n = (186 if wide else 180), 5.0, len(rows[0])
    cells = [[r[i] for r in rows if i < len(r)] for i in range(n)]
    parts = lambda c: re.split(r"<br\s*/?>", c)
    full = [max((text_mm(x) for c in cs for x in parts(c)), default=0) for cs in cells]                       # 가장 긴 한 줄
    body = [[sum(text_mm(x) for x in parts(c)) for c in cs[1:]] or [0] for cs in cells]
    toks = lambda x: [w for k in re.split(r"[\s,/()→]+", x) for w in ([k] if text_mm(k) <= 18 else k.split("·"))]      # 짧은 'U7·U8'은 한 낱말로 본다
    word = [max((text_mm(w) for c in cs for x in parts(c) for w in toks(x)), default=0) for cs in cells]
    isid = [is_id_header(h) for h in rows[0]]
    lo = [full[i] * 1.12 + PAD if isid[i] else min(max(12.0, word[i] * 1.1 + PAD), 34.0) for i in range(n)]
    if sum(lo) > total: lo = [x * total / sum(lo) for x in lo]
    # 원하는 폭: 가장 긴 값과 평균의 가운데(9 pt 한 줄 기준), 최대 110 mm
    want = [lo[i] if isid[i] else max(lo[i], min(110.0, (full[i] + sum(body[i]) / len(body[i])) / 2 * 1.1 + PAD)) for i in range(n)]
    if sum(want) <= total:                       # 다 들어가면 남는 폭을 ID가 아닌 열에 비례로 나눈다
        free = [i for i in range(n) if not isid[i]] or list(range(n))
        rest, s = total - sum(want), sum(want[i] for i in free)
        ws = [w + (rest * w / s if i in free else 0) for i, w in enumerate(want)]
    else:                                        # 모자라면 최소 폭을 준 뒤 나머지를 더 원하는 만큼 비례로 나눈다
        extra = [want[i] - lo[i] for i in range(n)]
        rest, s = total - sum(lo), sum(extra) or 1
        ws = [lo[i] + rest * extra[i] / s for i in range(n)]
    # 표 높이(행마다 가장 긴 칸의 줄 수 합)가 줄어들면 다른 열에서 폭을 옮긴다
    segs = [[[text_mm(x) for x in parts(c)] for c in r[:n]] for r in rows]
    lines = lambda r, i, w: sum(max(1, -(-int(m * 1.08) // max(1, int(w - 4.3)))) for m in r[i]) if i < len(r) else 1
    height = lambda w: sum(max(lines(r, i, w[i]) for i in range(n)) for r in segs)
    best = height(ws)
    for step in (16, 8, 4, 2):
        moved, guard = True, 0
        while moved and guard < 60:
            moved, guard, cand = False, guard + 1, None
            for a in range(n):
                for b in range(n):
                    if a == b or isid[a] or isid[b] or ws[b] - step < lo[b]: continue
                    w = ws[:]; w[a] += step; w[b] -= step
                    h = height(w)
                    if h < best: best, cand = h, w
            if cand: ws, moved = cand, True
    return [f"{'!' if isid[i] else ''}{max(1, round(w * 10))}" for i, w in enumerate(ws)]

def table_mm(rows, spec, wide):
    """표 높이 짐작. 열 폭은 spec 비율, 없으면 같은 폭"""
    total = 186 if wide else 180
    ws = [int(re.match(r"!?(\d+)", s.strip()).group(1)) for s in spec] if spec else [1] * len(rows[0])
    mm = 0
    for r in rows:
        n = 1
        for i, c in enumerate(r[:len(ws)]):
            inner = max(8, total * ws[i] / sum(ws) - 4.3)
            n = max(n, sum(max(1, -(-int(text_mm(x)) // int(inner))) for x in re.split(r"<br\s*/?>", c)))
        mm += n * 3.97 + 3.2
    return mm

def table_html(title, spec, rows, tno, wide=False):
    head = rows[0]
    wide = wide or len(head) >= 7          # Word와 같은 기준: 7열 이상은 대형 표
    if not spec and len(head) > 1: spec = auto_spec(rows, wide)
    flags = []
    for i, h in enumerate(head):
        f = spec[i] if spec and i < len(spec) else ""
        nowrap = f.strip().startswith("!") if spec else is_id_header(h)
        flags.append((nowrap, "c" in f, "s" in f))
    widths = ""
    if spec:
        ws = [int(re.match(r"!?(\d+)", s.strip()).group(1)) for s in spec]
        widths = "<colgroup>" + "".join(f'<col style="width:{w / sum(ws) * 100:.1f}%">' for w in ws) + "</colgroup>"
    # 표 제목은 표 밖에 둔다: 쪽 끝에서 제목과 머리행·첫 행이 갈라지지 않게(dhandy-doc.css 인쇄 규칙)
    cid = f"tb-{tno}"
    cap = f'<div class="cap-t{" wide" if wide else ""}" id="{cid}">표 {tno}. {inline(title)}</div>' if title else ""
    lab = f' aria-labelledby="{cid}"' if title else ""
    th = "".join(f'<th{" class=nowrap" if flags[i][0] else ""}>{inline(c)}</th>' for i, c in enumerate(head))
    body = []
    for r in rows[1:]:
        tds = []
        for i, c in enumerate(r):
            cls = []
            if i < len(flags) and flags[i][0]: cls.append("nowrap")
            if i < len(flags) and flags[i][1]: cls.append("center")
            inner = inline(c)
            if i < len(flags) and flags[i][2] and status_class(c):
                cls.append("s-" + status_class(c))      # Word처럼 칸 전체를 상태 색으로 채운다
            tds.append(f'<td{" class=" + chr(34) + " ".join(cls) + chr(34) if cls else ""}>{inner}</td>')
        body.append("<tr>" + "".join(tds) + "</tr>")
    keep = " keep" if table_mm(rows, spec, wide) <= KEEP_MM else ""
    tbl = f'{cap}<div class="table-wrap{" wide" if wide else ""}{keep}"><table{lab}>{widths}<thead><tr>{th}</tr></thead><tbody>{"".join(body)}</tbody></table></div>'
    return f'<div class="tbl-keep">{tbl}</div>' if keep and cap else tbl

def convert(md_text, base, cno, counters):
    lines = md_text.replace("\r\n", "\n").split("\n")
    blocks, buf, i = [], [], 0
    lv = [1]                 # Word Dhandy Body L1~L3와 같은 들여쓰기 수준
    after_table = [False]
    STRIP = r"^\s*(\d+(\.\d+)*\.?|[A-Z]\.)\s+"
    def flush():
        if buf:
            cls = f"lv{lv[0]}" + (" after-table" if after_table[0] else "")
            blocks.append(f'<div class="{cls}">' + mini_md("\n".join(buf)) + "</div>")
            buf.clear()
        after_table[0] = False
    while i < len(lines):
        ln = lines[i]
        if ln.strip().startswith("<!--"):            # 주석은 버린다. <!-- 쪽나눔 -->은 여기서 새 쪽
            flush()
            if re.fullmatch(r"<!--\s*(쪽나눔|pagebreak)\s*-->", ln.strip()): blocks.append('<div class="page-break"></div>')
            while "-->" not in lines[i] and i < len(lines) - 1: i += 1
            i += 1; continue
        if ln.startswith("```infographic"):          # 벡터 인포그래픽: ```infographic 그림 제목 + JSON + ```
            flush(); j = i + 1
            while j < len(lines) and not lines[j].startswith("```"): j += 1
            ttl = ln[len("```infographic"):].strip(); counters["f"] += 1
            spec = json.loads("\n".join(lines[i + 1:j])); spec.setdefault("label", ttl)
            blocks.append(f'<figure class="info">{render_info(spec)}<figcaption>그림 {counters["f"]}. {inline(ttl)}</figcaption></figure>')
            i = j + 1; continue
        if ln.startswith("```mermaid"):
            flush(); j = i + 1
            while j < len(lines) and not lines[j].startswith("```"): j += 1
            fl = render_flow("\n".join(lines[i + 1:j]), "공정 순서")
            if fl.count('class="flow-step') * 9.5 <= KEEP_MM: fl = fl.replace('class="flow"', 'class="flow keep"', 1)
            blocks.append(fl); i = j + 1; continue
        if ln.startswith("표: ") or ln.lstrip().startswith("|"):
            flush(); title, spec, wide = None, None, False
            if ln.startswith("표: "):
                m = re.match(r"표: (.*?)\s*(\{w=([^}]*)\})?\s*(\{wide\})?\s*$", ln)
                title, spec, wide = m.group(1), (m.group(3).split(",") if m.group(3) else None), bool(m.group(4)); i += 1
            rows = []
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                r = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-+:?", c) for c in r): rows.append(r)
                i += 1
            if title: counters["t"] += 1
            blocks.append(table_html(title, spec, rows, counters["t"], wide)); after_table[0] = True; continue
        m = re.match(r"> \**(주의|중요|완료 기준|경고|위험)\**\s*[:：]\s*(.*)", ln)
        if m or ln.startswith("> "):
            flush()
            lab, txt = (m.group(1), m.group(2)) if m else ("중요", ln[2:])
            blocks.append(f'<div class="note"><strong>{lab}</strong>{inline(txt)}</div>'); i += 1; continue
        m = re.match(r"!\[(.*?)\]\((.*?)\)\s*(\{wide\})?", ln)
        if m:
            flush(); counters["f"] += 1
            from urllib.parse import unquote
            p = pathlib.Path(unquote(m.group(2)))
            root = pathlib.Path(meta["asset_base"]) if meta.get("asset_base") else base
            p = p if p.is_absolute() else (root / p).resolve()
            blocks.append(f'<figure{" class=wide" if m.group(3) else ""}><img src="{uri(p)}" alt="{html.escape(m.group(1))}"><figcaption>그림 {counters["f"]}. {inline(m.group(1))}</figcaption></figure>')
            i += 1; continue
        if ln.startswith("#### "):        # Word: 굵은 본문 줄
            flush(); blocks.append(f'<p class="lv{lv[0]}"><strong>{inline(ln[5:].replace("**", ""))}</strong></p>'); i += 1; continue
        if ln.startswith("### "):         # Word Heading 3 '1.1.1'
            flush(); counters["k"] += 1; lv[0] = 3
            blocks.append(f'<h4 id="ch-{cno:02d}-{counters["s"]}-{counters["k"]}"><span class="h-no">{counters["lab"]}.{counters["s"]}.{counters["k"]}</span>{inline(re.sub(STRIP, "", ln[4:].strip()))}</h4>'); i += 1; continue
        if ln.startswith("## "):          # Word Heading 2 '1.1'
            flush(); counters["s"] += 1; counters["k"] = 0; lv[0] = 2
            sid = f"ch-{cno:02d}-{counters['s']}"
            ht = re.sub(STRIP, "", ln[3:].strip())
            counters["subs"].append((sid, re.sub(r"\*\*", "", ht)))
            blocks.append(f'<h3 id="{sid}"><span class="h-no">{counters["lab"]}.{counters["s"]}</span>{inline(ht)}</h3>'); i += 1; continue
        if re.fullmatch(r"-{3,}", ln.strip()):
            i += 1; continue
        buf.append(ln); i += 1
    flush()
    return "\n".join(blocks)

# 장(# 제목) 단위로 나눈다
chapters, nav, toc = [], [], []
counters = {"t": meta.get("table_start", 1) - 1, "f": 0}
cno = 0
for src in srcs:
    text = src.read_text(encoding="utf-8")
    parts = re.split(r"^# (.+)$", text, flags=re.M)
    for k in range(1, len(parts), 2):
        qg = bool(re.match(r"빠른 안내", parts[k].strip()))         # 빠른 안내(앞 쪽)는 장 번호를 쓰지 않고 장 수에도 넣지 않는다
        if not qg: cno += 1
        title = re.sub(r"^\s*(\d+(\.\d+)*\.?|[A-Z]\.)\s+", "", parts[k].strip())
        ax = re.match(r"부록 ([A-Z])\s+(.+)", title)            # 부록은 장 번호를 달지 않는다(부록 A, A.1)
        lab, no = (ax.group(1), f"부록 {ax.group(1)}") if ax else (str(cno), f"{cno}.")
        if qg: lab, no = "빠른", ""
        if ax: title = ax.group(2)
        counters["s"], counters["k"], counters["subs"], counters["lab"] = 0, 0, [], lab
        body = convert(parts[k + 1], src.parent, cno, counters)
        cid = "ch-00" if qg else f"ch-{cno:02d}"
        chapters.append(f'<section class="chapter" id="{cid}"><div class="chapter-kicker">{esc(meta.get("kicker", meta.get("project", "")))}</div>'
                        f'<h2><span class="h-no">{no}</span>{inline(title)}</h2>{body}</section>')
        sub = "".join(f'<a href="#{s}">{lab}.{n} {esc(t)}</a>' for n, (s, t) in enumerate(counters["subs"], 1))
        nav.append(f'<a href="#{cid}"><span>{no}</span>{esc(title)}</a><div class="topic-subtopics">{sub}</div>')
        toc.append(f'<a href="#{cid}"><span>{no}</span>{esc(title)}<em class="toc-pg" data-for="{cid}"></em></a>')
        toc.extend(f'<a class="toc2" href="#{s}"><span>{lab}.{n}</span>{esc(t)}<em class="toc-pg" data-for="{s}"></em></a>' for n, (s, t) in enumerate(counters["subs"], 1))

basis = "".join(f"<div><dt>{esc(a)}</dt><dd>{inline(b)}</dd></div>" for a, b in meta.get("basis", []))
basis_html = f'<div class="document-basis"><h2>문서 기준</h2><dl>{basis}</dl></div>' if basis else ""
# 문서 관리(제출본): doc.json에 "control": true면 Word 기준본과 같은 세 표(기본정보·작성 검토 승인·개정 이력)를 목차 앞 쪽에 둔다
control_html = ""
if meta.get("control"):
    nums = iter(range(1, 4)) if meta.get("table_start", 1) >= 4 else None
    def cap(t): return f'<div class="cap-t">{f"표 {next(nums)}. " if nums else ""}{t}</div>'
    def tab(cols, rows, hdr=True):
        g = "<colgroup>" + "".join(f'<col style="width:{w}%">' for w in cols) + "</colgroup>"
        body = "".join("<tr>" + "".join(f"<{tg}>{c}</{tg}>" for tg, c in r) + "</tr>" for r in (rows[1:] if hdr else rows))
        head = "<thead><tr>" + "".join(f"<{tg}>{c}</{tg}>" for tg, c in rows[0]) + "</tr></thead>" if hdr else ""
        return f'<div class="table-wrap keep"><table>{g}{head}<tbody>{body}</tbody></table></div>'
    A, V = meta.get("author", "국형주"), meta.get("version", "")
    th, td = (lambda x: ("th", x)), (lambda x: ("td", inline(x)))
    info = tab((12, 32, 18, 38), [[th("문서명"), td(meta["title"]), th("문서번호"), td(meta["docno"])],
                                  [th("작성자") if meta.get("org", A) != A else th("작성부서"), td(f'{A} ({meta["org"]})' if meta.get("org", A) != A else A), th("버전"), td(V)],
                                  [th("작성일"), td(meta.get("date", "")), th("배포구분"), td(meta.get("distribution", ""))]], hdr=False)
    sign = tab((12, 27, 27, 17, 17), [[th(x) for x in ("구분", "성명", "소속", "확인", "일자")],
                                      [td("작성"), td(A), td(meta.get("org", A)), td(""), td(meta.get("date", ""))],
                                      [td("검토")] + [td("")] * 4, [td("승인")] + [td("")] * 4])
    hist = tab((16, 18, 22, 44), [[th(x) for x in ("버전", "일자", "작성", "변경 내용")]] +
               [[td(h[0]), td(h[1]), td(A), td(h[2])] for h in meta.get("history", [])])
    control_html = (f'<section class="document-contents document-control" id="control"><h2>문서 관리</h2>'
                    f'{cap("문서 기본정보")}{info}{cap("작성·검토·승인")}{sign}{cap("개정 이력")}{hist}</section>')
cover_meta = [("작성일", meta.get("date", "")), ("작성", meta.get("author", "국형주")), ("문서번호", meta["docno"]),
              ("버전", meta.get("version", "")), ("배포", meta.get("distribution", ""))]
cover_meta = "".join(f"<div><span>{a}</span><strong>{esc(b)}</strong></div>" for a, b in cover_meta if b)
title = meta.get("cover_title", meta["title"])
# 인쇄 머리말·바닥글: Word 기준본과 같은 자리(왼쪽 축약 문서명 · 가운데 문서번호|버전 · 오른쪽 워드마크 / 배포 · DHANDY MECHA · 쪽)
def css_str(t): return '"' + t.replace("\\", "\\\\").replace('"', '\\"') + '"'
hf = (f'@page {{ @top-left {{ content: {css_str(meta.get("header_title", meta["title"]))}; }}'
      f' @top-center {{ content: {css_str(meta["docno"] + " | " + meta.get("version", ""))}; }}'
      ' @top-right { content: "DHANDY MECHA"; font-weight: 700; }'
      f' @bottom-left {{ content: {css_str(meta.get("distribution", ""))}; }}'
      ' @bottom-center { content: "DHANDY MECHA"; font-weight: 700; }'
      ' @bottom-right { content: counter(page) " / " counter(pages); } }'
      ' @page { @top-left { font: 9pt var(--dd-font); color: #6F6F6F; vertical-align: bottom; padding-bottom: 2.2mm; border-bottom: .5pt solid #111; margin-bottom: 8mm; }'
      ' @top-center { font: 9pt var(--dd-font); color: #6F6F6F; vertical-align: bottom; padding-bottom: 2.2mm; border-bottom: .5pt solid #111; margin-bottom: 8mm; }'
      ' @top-right { font-family: var(--dd-font); font-size: 9pt; color: #111; vertical-align: bottom; padding-bottom: 2.2mm; border-bottom: .5pt solid #111; margin-bottom: 8mm; }'
      ' @bottom-left { font: 9pt var(--dd-font); color: #6F6F6F; vertical-align: top; padding-top: 2.2mm; border-top: .5pt solid #111; margin-top: 9mm; }'
      ' @bottom-center { font-family: var(--dd-font); font-size: 9pt; color: #111; vertical-align: top; padding-top: 2.2mm; border-top: .5pt solid #111; margin-top: 9mm; }'
      ' @bottom-right { font: 9pt var(--dd-font); color: #6F6F6F; vertical-align: top; padding-top: 2.2mm; border-top: .5pt solid #111; margin-top: 9mm; } }')
page = f"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(meta.get("html_title", meta["title"]))}</title><style>{CSS}
{hf}</style></head><body>
<a class="skip-link" href="#document">본문으로</a>
<aside class="navigation" aria-label="문서 목차">
<a class="brand" href="#cover"><img src="{LOGO}" alt="DHANDY MECHA"></a>
<div class="nav-label">{esc(meta.get("nav_label", meta.get("product", "")))}</div>
<nav class="document-nav" aria-label="문서"><a href="#" aria-current="page"><span>01</span><span class="document-name">{esc(meta.get("short_title", meta["title"]))}<small>{esc(meta.get("doc_label", ""))}</small></span></a></nav>
<label class="search-label" for="doc-search">본문 검색</label>
<input id="doc-search" class="doc-search" type="search" placeholder="{esc(meta.get("search_hint", "검색어"))}">
<div class="search-count" id="search-count" aria-live="polite"></div>
<nav class="section-nav" aria-label="장"><div class="topic-group">{"".join(nav)}</div></nav>
</aside>
<main class="document" id="document">
<section class="cover" id="cover"><div class="cover-band word-band" aria-hidden="true"></div><div class="cover-content">
<img class="cover-logo" src="{LOGO}" alt="DHANDY MECHA">
<div class="cover-label">{esc(meta.get("doc_label", meta.get("doc_type", "")))}</div>
{f'<div class="product-name">{esc(meta["product"])}</div>' if meta.get("product") else ""}
<h1>{esc(title)}{f'<span class="document-abbreviation">{esc(meta["subtitle"])}</span>' if meta.get("subtitle") else ""}</h1>
{f'<p class="cover-subtitle">{esc(meta["scope"])}</p>' if meta.get("scope") else ""}
<div class="customer">{esc(meta.get("customer", ""))}</div></div>
<div class="cover-meta">{cover_meta}</div></section>
{control_html}<section class="document-contents" id="contents">{basis_html}<h2>목차</h2><nav>{"".join(toc)}</nav></section>
{"".join(chapters)}
<div class="document-end">{esc(meta.get("short_title", meta["title"]))} · DHANDY MECHA</div></main>
<script>(function(){{const q=document.getElementById('doc-search'),cnt=document.getElementById('search-count');if(!q)return;q.addEventListener('input',()=>{{const v=q.value.trim().toLowerCase();let n=0;document.querySelectorAll('.chapter').forEach(c=>{{const hit=!v||c.textContent.toLowerCase().includes(v);c.classList.toggle('search-hidden',!hit);if(v&&hit)n++}});cnt.textContent=v?`${{n}}개 장에서 찾음`:''}})}})()</script>
</body></html>"""
out.write_text(page, encoding="utf-8", newline="\n")
print("ok", out, "장", cno, "표", counters["t"], "그림", counters["f"])
