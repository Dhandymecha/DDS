# 단디메카 Word 표준(reference-v1.12) 기준본에 md 본문을 얹어 docx를 만든다.
# 위험성평가서 빌드 도구를 일반화했다. 같은 md를 html/scripts/build_html.py도 읽는다.
#
# 사용: python -I gen.py <본문.md> <doc.json> <결과.docx> [쪽번호.tsv]
#   쪽번호.tsv는 render.ps1이 만든다. 두 번째 실행 때 넣으면 목차 쪽 번호가 채워진다.
#
# md 꼴(references/md-format.md 참고):
#   # / ## / ### 제목,  일반 줄 = 현재 수준 본문,  "- " 불릿,  "1. " 번호,  #### = 굵은 본문
#   "표: 제목 {w=!1300c,4000,1200cs} {wide}" 다음 줄부터 | 표 |   (w 생략 가능 = 자동 폭)
#     w: 열 폭 DXA, ! = 줄바꿈 금지(ID), c = 가운데, s = 상태 색
#   캡션 없이 바로 | 표 | 를 써도 된다(자동 폭, 머리글에 ID·번호·코드가 들어간 열은 줄바꿈 금지)
#   "> 주의: 내용" / "> 중요: 내용" / "> 완료 기준: 내용" 강조박스
#   "![그림 제목](경로){wide}" 그림(png),  **굵게**
#   ```mermaid flowchart``` 는 Word에서 번호 붙은 단계 목록으로 바꾼다(HTML은 흐름 블록)
import sys, re, json, zipfile, shutil, pathlib, struct, html, tempfile
sys.stdout.reconfigure(encoding="utf-8")

src, metaf, out = sys.argv[1], sys.argv[2], sys.argv[3]
SKILL = pathlib.Path(__file__).resolve().parents[1]   # word/
REFDOCX = SKILL / "assets" / "reference-v1.12.docx"
WORK = pathlib.Path(tempfile.mkdtemp(prefix="dhandy_word_"))
REF = WORK / "ref"
zipfile.ZipFile(REFDOCX).extractall(REF)
meta = json.loads(pathlib.Path(metaf).read_text(encoding="utf-8"))
doc = (REF / "word/document.xml").read_text(encoding="utf-8")
rels = (REF / "word/_rels/document.xml.rels").read_text(encoding="utf-8")

# ---------- 표지·문서 관리 자리 채우기 ----------
def title_rpr(t):
    # 글자 크기는 기준본 스타일에 맡긴다(직접 크기 지정은 QA가 막는다). 31자를 넘으면 표지용 축약 제목을 받는다.
    if len(t) > 31:
        raise SystemExit(f"표지 제목이 {len(t)}자다. 31자 이하 cover_title을 doc.json에 넣는다(style-guide 4.2).")
    return ""

def build_replace(m):
    if "replace" in m:                      # 예전 meta.json(위험성평가서) 그대로 지원
        return m["replace"]
    ver, author = m.get("version", "v1.0.0"), m.get("author", "단디메카")
    cover_title = m.get("cover_title", m["title"])
    hist = (m.get("history") or [[ver, m.get("date", ""), "최초 작성"]])[0]
    return [
        ["WORD FORMAT SYSTEM / SAMPLE", m.get("doc_type", "TECHNICAL DOCUMENT")],
        ["프로젝트 장비 개발 사용자 요구사항 사양서", cover_title, title_rpr(cover_title)],
        ["공정 자동화 및 설비 개발 범위 예시", m.get("subtitle", ""), ""],
        ["고객사 – 예시 고객사 / 담당부서", m.get("customer", ""), ""],
        ["단디메카 국형주 이사", author],
        ["DM-URS-EXAMPLE-001", m["docno"]],
        ["Rev.0", ver],
        ["2026. 7. 22.", m.get("date", "")],
        ["단디메카 자동화개발본부", m.get("org", author)],
        ["작성: 국형주 / 검토: 담당자", m.get("review", "작성·검토: " + author)],
        ["단디메카 Word 표준 포맷 최초 작성", hist[2]],
        ["0", hist[0]],
    ]

def build_hf(m):
    if "hf" in m:
        return m["hf"]
    return [
        ['<w:t>프로젝트</w:t></w:r><w:r><w:t xml:space="preserve"> </w:t></w:r><w:r><w:t>장비</w:t></w:r><w:r><w:t xml:space="preserve"> </w:t></w:r><w:r><w:t>개발</w:t></w:r><w:r><w:t xml:space="preserve"> URS</w:t>',
         f'<w:t>{html.escape(m.get("header_title", m["title"]), quote=False)}</w:t>'],
        ["DM-URS-EXAMPLE-001 | Rev.0", f'{m["docno"]} | {m.get("version", "v1.0.0")}'],
    ]

def esc(t): return html.escape(t, quote=False)

def runs(text, rpr=""):
    out = []
    for i, part in enumerate(re.split(r"\*\*", text)):
        if not part: continue
        part = re.sub(r"`([^`]*)`", r"\1", part)
        b = "<w:b /><w:bCs />" if i % 2 else ""
        pr = rpr + b
        out.append(f'<w:r>{"<w:rPr>"+pr+"</w:rPr>" if pr else ""}<w:t xml:space="preserve">{esc(part)}</w:t></w:r>')
    return "".join(out)

def para(style, text, extra_ppr="", rpr=""):
    return f'<w:p><w:pPr><w:pStyle w:val="{style}" />{extra_ppr}</w:pPr>{runs(text, rpr)}</w:p>'

PB = '<w:p><w:r><w:br w:type="page" /></w:r></w:p>'
bm = [100]
heads = []
num = [0, 0, 0]
STRIP_NO = re.compile(r"^\s*(\d+(\.\d+)*\.?|[A-Z]\.)\s+")    # 원고에 손으로 붙인 '1.' '2.3' 'A.' 번호는 떼고 Word 자동 번호만 쓴다
def heading(level, text):
    text = STRIP_NO.sub("", text)
    bm[0] += 1
    num[level - 1] += 1
    for k in range(level, 3): num[k] = 0
    no = ".".join(str(n) for n in num[:level]) + ("." if level == 1 else "")
    heads.append((level, no, text.replace("**", ""), f"_Toc9{bm[0]+1:05d}"))
    return (f'<w:p><w:pPr><w:pStyle w:val="{level}" /><w:keepNext /></w:pPr><w:bookmarkStart w:id="{bm[0]}" w:name="_Toc9{bm[0]+1:05d}" />'
            f'{runs(text)}<w:bookmarkEnd w:id="{bm[0]}" /></w:p>')

FILL = {"확정": "E2F0D9", "충족": "E2F0D9", "적합": "E2F0D9", "수용": "E2F0D9", "완료": "E2F0D9", "있음": "E2F0D9",
        "잠정": "FFF2CC", "조건부": "FFF2CC", "시험 중": "FFF2CC", "남은 위험": "FFF2CC", "조건부 수용": "FFF2CC",
        "미결": "FFF2EC", "협의 필요": "FFF2EC", "시운전 확인": "FFF2EC", "시험 후 확정": "FFF2EC", "자료 대기": "FFF2EC",
        "고객 협의": "FFF2EC", "계산 전": "FFF2EC", "자료 확인 중": "FFF2EC", "설계 검토 중": "FFF2EC", "협의": "FFF2EC", "없음": "FFF2EC"}
BORD = ('<w:tblBorders><w:top w:val="single" w:sz="6" w:space="0" w:color="C9C9C9" /><w:left w:val="single" w:sz="6" w:space="0" w:color="C9C9C9" />'
        '<w:bottom w:val="single" w:sz="6" w:space="0" w:color="C9C9C9" /><w:right w:val="single" w:sz="6" w:space="0" w:color="C9C9C9" />'
        '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="C9C9C9" /><w:insideV w:val="single" w:sz="4" w:space="0" w:color="C9C9C9" /></w:tblBorders>')
MAR = '<w:tcMar><w:top w:w="90" w:type="dxa" /><w:left w:w="120" w:type="dxa" /><w:bottom w:w="90" w:type="dxa" /><w:right w:w="120" w:type="dxa" /></w:tcMar>'
SZ = '<w:sz w:val="18" /><w:szCs w:val="18" />'
NARROW_W, WIDE_W = 10316, 10650          # 일반 표(8 mm 들여씀)·대형 표 폭(DXA)
def is_id_header(text):
    """qa_word_template.py와 같은 기준: 'ID'로 끝나거나 번호·코드·Part No·Rev·No."""
    c = " ".join(text.strip().lower().replace("_", " ").split()).replace(" ", "").replace("**", "")
    return c == "id" or c.endswith("id") or "번호" in c or "코드" in c or c in {"partno", "partno.", "rev", "rev.", "no", "no."}

def cell(w, text, header, nowrap, center, status):
    fill = "F2F2F2" if header else None
    if status and not header:
        for k, v in FILL.items():
            if text.strip().startswith(k): fill = v; break
    shd = f'<w:shd w:val="clear" w:color="auto" w:fill="{fill}" />' if fill else ""
    nw = '<w:noWrap w:val="1" />' if nowrap else ""
    st = "DhandyTableHeader" if header else "DhandyTableBody"
    jc = '<w:jc w:val="center" />' if center else ""
    lines = re.split(r"<br\s*/?>", text)
    ps = "".join(f'<w:p><w:pPr><w:pStyle w:val="{st}" />{jc}</w:pPr>{runs(l.strip(), SZ)}</w:p>' for l in lines)
    return f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa" />{shd}{nw}{MAR}<w:vAlign w:val="center" /></w:tcPr>{ps}</w:tc>'

def auto_spec(rows, wide):
    """폭 지정이 없는 표: ID류 열은 가장 긴 값에 맞춘 고정 폭(줄바꿈 금지), 나머지는 글자 수 비례."""
    total = WIDE_W if wide else NARROW_W
    head = rows[0]
    ln = [max(len(re.sub(r"\*\*|`", "", r[i])) for r in rows if i < len(r)) for i in range(len(head))]
    spec, fixed = [], 0
    for i, h in enumerate(head):
        if is_id_header(h):
            w = max(1800, 500 + ln[i] * 110); fixed += w; spec.append(("!", w))
        else:
            spec.append(("", None))
    free = [i for i, s in enumerate(spec) if s[1] is None]
    weight = {i: max(4, min(ln[i], 60)) for i in free}
    rest = total - fixed
    out = []
    for i, (flag, w) in enumerate(spec):
        if w is None:
            w = max(900, int(rest * weight[i] / sum(weight.values())))
        out.append(f"{flag}{w}{'c' if flag else ''}")
    return out

def table(spec, rows, wide):
    if not spec:
        spec = auto_spec(rows, wide)
    cols = []
    for c in spec:
        m = re.match(r"(!?)(\d+)([cs]*)", c.strip())
        cols.append((int(m.group(2)), bool(m.group(1)), "c" in m.group(3), "s" in m.group(3)))
    total = sum(c[0] for c in cols)
    ind = 120 if wide else 454
    grid = "".join(f'<w:gridCol w:w="{c[0]}" />' for c in cols)
    x = [f'<w:tbl><w:tblPr><w:tblW w:w="{total}" w:type="dxa" /><w:tblInd w:w="{ind}" w:type="dxa" />{BORD}<w:tblLayout w:type="fixed" />'
         f'<w:tblLook w:val="04A0" w:firstRow="1" w:lastRow="0" w:firstColumn="1" w:lastColumn="0" w:noHBand="0" w:noVBand="1" /></w:tblPr><w:tblGrid>{grid}</w:tblGrid>']
    for ri, r in enumerate(rows):
        hdr = ri == 0
        if len(r) != len(cols): raise SystemExit(f"열 수 불일치 {len(r)}≠{len(cols)}: {r[:2]}")
        trpr = "<w:trPr><w:tblHeader /><w:cantSplit /></w:trPr>" if hdr else "<w:trPr><w:cantSplit /></w:trPr>"
        x.append("<w:tr>" + trpr + "".join(cell(c[0], t, hdr, c[1], c[2], c[3]) for c, t in zip(cols, r)) + "</w:tr>")
    x.append("</w:tbl>")
    return "".join(x)

def callout(label, text):
    return ('<w:tbl><w:tblPr><w:tblW w:w="10770" w:type="dxa" /><w:tblBorders><w:top w:val="nil" /><w:left w:val="nil" /><w:bottom w:val="nil" /><w:right w:val="nil" /><w:insideH w:val="nil" /><w:insideV w:val="nil" /></w:tblBorders>'
            '<w:tblLayout w:type="fixed" /><w:tblLook w:val="04A0" w:firstRow="1" w:lastRow="0" w:firstColumn="1" w:lastColumn="0" w:noHBand="0" w:noVBand="1" /></w:tblPr><w:tblGrid><w:gridCol w:w="10770" /></w:tblGrid>'
            '<w:tr><w:tc><w:tcPr><w:tcW w:w="10770" w:type="dxa" /><w:tcBorders><w:top w:val="single" w:sz="4" w:space="0" w:color="FFF2EC" /><w:left w:val="single" w:sz="18" w:space="0" w:color="F04A17" /><w:bottom w:val="single" w:sz="4" w:space="0" w:color="FFF2EC" /><w:right w:val="single" w:sz="4" w:space="0" w:color="FFF2EC" /></w:tcBorders>'
            '<w:shd w:val="clear" w:color="auto" w:fill="FFF2EC" /><w:tcMar><w:top w:w="110" w:type="dxa" /><w:left w:w="160" w:type="dxa" /><w:bottom w:w="110" w:type="dxa" /><w:right w:w="160" w:type="dxa" /></w:tcMar><w:vAlign w:val="center" /></w:tcPr>'
            f'<w:p><w:pPr><w:pStyle w:val="DhandyCallout" /></w:pPr><w:r><w:rPr><w:b /><w:color w:val="F04A17" /></w:rPr><w:t xml:space="preserve">{esc(label)}  </w:t></w:r>{runs(text)}</w:p></w:tc></w:tr></w:tbl>')

imgs = []
def resolve(p):
    from urllib.parse import unquote
    q = pathlib.Path(unquote(p))
    base = pathlib.Path(meta["asset_base"]) if meta.get("asset_base") else pathlib.Path(src).resolve().parent
    return q if q.is_absolute() else (base / q).resolve()
def png_size(p):
    b = resolve(p).read_bytes()
    if b[:8] != b"\x89PNG\r\n\x1a\n": raise SystemExit("그림은 PNG만 받는다: " + str(p))
    return struct.unpack(">II", b[16:24])

def image(path, title, wide):
    n = len(imgs) + 1
    rid = f"rIdImg{n}"
    imgs.append((rid, path, f"doc_img{n}.png"))
    w, h = png_size(path)
    cx = 6840000 if wide else 6480000
    cy = int(cx * h / w)
    if cy > 5400000: cx, cy = int(cx * 5400000 / cy), 5400000     # 그림 높이 150 mm 이하(typography-and-infographics.md 4.1)
    style = "DhandyObjectWide" if wide else "DhandyObject"
    did = 3000 + n
    return (f'<w:p><w:pPr><w:pStyle w:val="{style}" /><w:keepNext /></w:pPr><w:r><w:rPr><w:noProof /></w:rPr><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0">'
            f'<wp:extent cx="{cx}" cy="{cy}" /><wp:effectExtent l="0" t="0" r="0" b="0" /><wp:docPr id="{did}" name="그림 {n}" descr="{html.escape(title)}" />'
            '<wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1" /></wp:cNvGraphicFramePr><a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
            f'<pic:pic><pic:nvPicPr><pic:cNvPr id="0" name="doc_img{n}.png" /><pic:cNvPicPr /></pic:nvPicPr><pic:blipFill><a:blip r:embed="{rid}" /><a:stretch><a:fillRect /></a:stretch></pic:blipFill>'
            f'<pic:spPr><a:xfrm><a:off x="0" y="0" /><a:ext cx="{cx}" cy="{cy}" /></a:xfrm><a:prstGeom prst="rect"><a:avLst /></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>')

def mermaid_steps(block):
    """flowchart를 '1. 단계 → 다음' 꼴 번호 목록으로. HTML 쪽 흐름 블록과 같은 번호를 쓴다."""
    sys.path.insert(0, str(SKILL.parent / "html" / "scripts"))
    from flow import parse_mermaid, plain
    nodes, order, edges = parse_mermaid(block)
    num = {nid: i + 1 for i, nid in enumerate(order)}
    out = []
    for nid in order:
        shape, text = nodes[nid]
        outs = edges.get(nid, [])
        tail = ""
        if shape == "dec" or len(outs) > 1 or (outs and outs[0][1]):
            tail = " (판단: " + ", ".join(f"{l + ' → ' if l else ''}{num[t]}" for t, l in outs) + ")"
        elif outs and num[outs[0][0]] != num[nid] + 1:
            tail = f" (→ {num[outs[0][0]]})"
        out.append(f"{num[nid]}. {plain(text)}{tail}")
    return out

# ---------- 본문 만들기 ----------
lines = pathlib.Path(src).read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
body, level, i = [], 1, 0
tno, fno = meta.get("table_start", 1), 1
prev_table = False
def take_table(i):
    rows = []
    while i < len(lines) and lines[i].lstrip().startswith("|"):
        r = [c.strip() for c in lines[i].strip().strip("|").split("|")]
        if not all(re.fullmatch(r":?-+:?", c) for c in r): rows.append(r)
        i += 1
    return rows, i
while i < len(lines):
    ln = lines[i].rstrip()
    if not ln.strip() or ln.startswith("<!--") or re.fullmatch(r"-{3,}", ln.strip()):
        i += 1; continue
    if ln.startswith("```mermaid"):
        j = i + 1
        while j < len(lines) and not lines[j].startswith("```"): j += 1
        for s in mermaid_steps("\n".join(lines[i + 1:j])):
            body.append(para(f"DhandyBodyL{level}", s))
        i = j + 1; prev_table = False; continue
    if ln.startswith("#### "):
        body.append(para(f"DhandyBodyL{level}", "**" + ln[5:].strip().replace("**", "") + "**")); prev_table = False
    elif ln.startswith("### "):
        body.append(heading(3, ln[4:].strip())); level = 3; prev_table = False
    elif ln.startswith("## "):
        body.append(heading(2, ln[3:].strip())); level = 2; prev_table = False
    elif ln.startswith("# "):
        body.append(PB)
        body.append(heading(1, ln[2:].strip())); level = 1; prev_table = False
    elif ln.startswith("표: ") or ln.lstrip().startswith("|"):
        title, spec, wide = None, None, False
        if ln.startswith("표: "):
            m = re.match(r"표: (.*?)\s*(\{w=([^}]*)\})?\s*(\{wide\})?\s*$", ln)
            title, spec, wide = m.group(1), (m.group(3).split(",") if m.group(3) else None), bool(m.group(4))
            i += 1
        rows, i = take_table(i)
        if not rows: raise SystemExit("표 머리 뒤에 표가 없다: " + ln)
        if len(rows[0]) >= 7: wide = True
        if title:
            cap = "DhandyTableCaptionWide" if wide else "DhandyTableCaption"
            body.append(para(cap, f"표 {tno}. {title}", "<w:keepNext />")); tno += 1
        body.append(table(spec, rows, wide)); prev_table = True
        continue
    elif ln.startswith("> "):
        m = re.match(r"> \**(주의|중요|완료 기준)\**\s*[:：]\s*(.*)", ln)
        if prev_table: body.append('<w:p><w:pPr><w:pStyle w:val="DhandyCalloutSpacer" /></w:pPr></w:p>')
        if m: body.append(callout(m.group(1), m.group(2)))
        else: body.append(callout("중요", ln[2:].strip()))
        prev_table = False
    elif ln.startswith("!["):
        m = re.match(r"!\[(.*?)\]\((.*?)\)(\{wide\})?", ln)
        body.append(image(m.group(2), m.group(1), bool(m.group(3))))
        cap = "DhandyCaptionWide" if m.group(3) else "DhandyCaptionL2"
        body.append(para(cap, f"그림 {fno}. {m.group(1)}")); fno += 1; prev_table = False
    elif re.match(r"\s*[-*] ", ln):
        body.append(para(f"DhandyBulletL{level}", re.sub(r"^\s*[-*] ", "", ln).strip())); prev_table = False
    elif re.match(r"\s*\d+\. ", ln):
        body.append(para(f"DhandyNumberedL{level}", re.sub(r"^\s*\d+\. ", "", ln).strip())); prev_table = False
    else:
        gap = '<w:spacing w:before="120" />' if prev_table else ""      # 표 바로 뒤 본문은 6 pt 띄운다
        body.append(para(f"DhandyBodyL{level}", ln.strip(), gap)); prev_table = False
    i += 1

# ---------- 앞부분(표지·문서 관리·목차) 바꾸기 ----------
h1pos = doc.find('<w:pStyle w:val="1" />')
cut = doc.rfind("<w:p ", 0, h1pos)
cut = doc.rfind("<w:p ", 0, cut)          # 첫 장 앞 페이지 나누기 문단까지 버린다
sect = doc[doc.rfind("<w:sectPr"):]
head = doc[:cut]
def ptext(p): return "".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", p))
for key in meta.get("drop_rows_containing", ["YYYY. M. D."]):
    head = re.sub(r"<w:tr[ >](?:(?!</w:tr>).)*" + re.escape(key) + r"(?:(?!</w:tr>).)*</w:tr>", "", head, flags=re.S)
for item in build_replace(meta):
    a, b = item[0], item[1]
    force = item[2] if len(item) > 2 else None
    hit = [0]
    def rep(m):
        p = m.group(0)
        if ptext(p) != a: return p
        hit[0] += 1
        ppr = re.search(r"<w:pPr>.*?</w:pPr>", p, re.S)
        rpr = re.search(r"<w:r>(?:<w:rPr>(.*?)</w:rPr>)?", p, re.S)
        r0 = rpr.group(1) if rpr and rpr.group(1) else ""
        if force is not None: r0 = force
        start = re.match(r"<w:p[^>]*>", p).group(0)
        return start + (ppr.group(0) if ppr else "") + runs(b, r0) + "</w:p>"
    head = re.sub(r"<w:p(?: [^>]*)?(?<!/)>(?:(?!</w:p>).)*</w:p>", rep, head, flags=re.S)
    if not hit[0]: raise SystemExit("기준본에서 못 찾음: " + a)
t0 = head.find('<w:pStyle w:val="10" />'); p0 = head.rfind("<w:p ", 0, t0)
p1 = head.find("<w:p ", head.rfind('PAGEREF'))
pages = {}
if len(sys.argv) > 4 and pathlib.Path(sys.argv[4]).exists():
    pl = [l.split("\t", 2) for l in pathlib.Path(sys.argv[4]).read_text(encoding="utf-8-sig").splitlines() if l.strip()]
    pl = [x for x in pl if len(x) == 3]
    j = 0
    for k, (lv, no, t, b) in enumerate(heads):
        while j < len(pl) and pl[j][2].strip() != t.strip(): j += 1
        if j < len(pl): pages[k] = pl[j][1]; j += 1
def tocp(k, first):
    lv, no, t, b = heads[k]
    sty = {1: "10", 2: "21", 3: "30"}[lv]
    ind = {1: "", 2: '<w:ind w:left="440" />', 3: '<w:ind w:left="880" />'}[lv]
    beg = ('<w:r><w:fldChar w:fldCharType="begin" /></w:r><w:r><w:instrText xml:space="preserve">TOC \\o "1-3" \\h \\z \\u</w:instrText></w:r>'
           '<w:r><w:fldChar w:fldCharType="separate" /></w:r>') if first else ""
    pg = pages.get(k, "0")
    return (f'<w:p><w:pPr><w:pStyle w:val="{sty}" /><w:tabs><w:tab w:val="right" w:leader="dot" w:pos="10762" /></w:tabs>{ind}</w:pPr>{beg}'
            f'<w:hyperlink w:anchor="{b}" w:history="1"><w:r><w:rPr><w:rStyle w:val="ad" /><w:noProof /></w:rPr><w:t xml:space="preserve">{esc(no + " " + t)}</w:t></w:r>'
            '<w:r><w:rPr><w:noProof /><w:webHidden /></w:rPr><w:tab /></w:r><w:r><w:rPr><w:noProof /><w:webHidden /></w:rPr><w:fldChar w:fldCharType="begin" /></w:r>'
            f'<w:r><w:rPr><w:noProof /><w:webHidden /></w:rPr><w:instrText xml:space="preserve"> PAGEREF {b} \\h </w:instrText></w:r>'
            '<w:r><w:rPr><w:noProof /><w:webHidden /></w:rPr><w:fldChar w:fldCharType="separate" /></w:r>'
            f'<w:r><w:rPr><w:noProof /><w:webHidden /></w:rPr><w:t>{pg}</w:t></w:r><w:r><w:rPr><w:noProof /><w:webHidden /></w:rPr><w:fldChar w:fldCharType="end" /></w:r></w:hyperlink></w:p>')
if not heads: raise SystemExit("제목(#)이 하나도 없다")
toc = "".join(tocp(k, k == 0) for k in range(len(heads)))
print("toc pages matched", len(pages), "/", len(heads))
head = head[:p0] + toc + head[p1:]
newdoc = head + "".join(body) + sect

# ---------- 묶기 ----------
outdir = WORK / "build"
shutil.copytree(REF, outdir)
(outdir / "word/document.xml").write_text(newdoc, encoding="utf-8", newline="\n")
for f in ("header1.xml", "footer1.xml"):
    x = (outdir / "word" / f).read_text(encoding="utf-8")
    for a, b in build_hf(meta):
        x = x.replace(a, b)
    (outdir / "word" / f).write_text(x, encoding="utf-8", newline="\n")
# 장 번호(1단계 자동 번호 '1.')만 단디 주황. HTML 장 번호와 같은 색이다
nf = outdir / "word/numbering.xml"
nx = nf.read_text(encoding="utf-8")
an = re.search(r'<w:num w:numId="5"[^>]*>.*?<w:abstractNumId w:val="(\d+)"', nx, re.S).group(1)
def _orange(m):
    blk = m.group(0)
    return re.sub(r'(<w:lvl w:ilvl="0"[^>]*>.*?)(</w:lvl>)',
                  lambda k: (k.group(1).replace("<w:rPr>", '<w:rPr><w:color w:val="F04A17" />', 1) if "<w:rPr>" in k.group(1)
                             else k.group(1) + '<w:rPr><w:color w:val="F04A17" /></w:rPr>') + k.group(2), blk, count=1, flags=re.S)
nx = re.sub(r'<w:abstractNum [^>]*w:abstractNumId="' + an + r'".*?</w:abstractNum>', _orange, nx, count=1, flags=re.S)
nf.write_text(nx, encoding="utf-8", newline="\n")
add = "".join(f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/{name}"/>' for rid, p, name in imgs)
(outdir / "word/_rels/document.xml.rels").write_text(rels.replace("</Relationships>", add + "</Relationships>"), encoding="utf-8", newline="\n")
for rid, p, name in imgs:
    shutil.copy(resolve(p), outdir / "word/media" / name)
ct = (outdir / "[Content_Types].xml").read_text(encoding="utf-8")
if 'Extension="png"' not in ct:
    ct = ct.replace("</Types>", '<Default Extension="png" ContentType="image/png"/></Types>')
    (outdir / "[Content_Types].xml").write_text(ct, encoding="utf-8", newline="\n")
core = (outdir / "docProps/core.xml").read_text(encoding="utf-8")
core = re.sub(r"<dc:title>.*?</dc:title>", f"<dc:title>{esc(meta['title'])}</dc:title>", core)
core = re.sub(r"<dc:subject>.*?</dc:subject>", f"<dc:subject>{esc(meta.get('subject', meta.get('subtitle', '')))}</dc:subject>", core)
core = re.sub(r"<dc:description>.*?</dc:description>", "<dc:description>Pretendard is embedded under the SIL Open Font License 1.1.</dc:description>", core)
core = re.sub(r"<dc:creator>.*?</dc:creator>", "<dc:creator>단디메카</dc:creator>", core)
core = re.sub(r"<cp:lastModifiedBy>.*?</cp:lastModifiedBy>", "<cp:lastModifiedBy>단디메카</cp:lastModifiedBy>", core)
(outdir / "docProps/core.xml").write_text(core, encoding="utf-8", newline="\n")
pathlib.Path(out).unlink(missing_ok=True)
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for p in sorted(outdir.rglob("*")):
        if p.is_file():
            z.write(p, p.relative_to(outdir).as_posix())
shutil.rmtree(WORK, ignore_errors=True)
print("ok", out, "표", tno - 1, "그림", fno - 1)
