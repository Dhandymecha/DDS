# 설비 매뉴얼 HTML 후처리: 표 숫자·단위·번호 표시, 안전 상자(신호어·기호), 표지 띠 그림, 표 안 표시 글자(확인란·등급·다름).
# dhandy-docs의 build_html.py가 만든 HTML 글자열을 받아 바꾼다. 공통 build_html.py·CSS는 건드리지 않는다.
import re, io, json, base64, pathlib, html

HERE = pathlib.Path(__file__).resolve().parent
SKILL = HERE.parent
SYM_DIR = SKILL / "assets" / "iso7010"


def band_data_uri():
    """표지 띠 그라데이션을 가는 PNG로 만든다(흰 바탕 위 값으로 미리 섞음). CSS 그라데이션과 같은 색 멈춤점."""
    from PIL import Image
    stops = [(0.0, (249.8, 244.0, 242.4)), (0.20, (0xDF, 0xAF, 0x9F)), (0.62, (0xE9, 0x4E, 0x19)), (0.78, (0x62, 0x2B, 0x17)), (0.90, (0, 0, 0)), (1.0, (0, 0, 0))]
    H = 1485
    im = Image.new("RGB", (8, H))
    for y in range(H):
        t = y / (H - 1)
        for a, b in zip(stops, stops[1:]):
            if a[0] <= t <= b[0]:
                k = (t - a[0]) / ((b[0] - a[0]) or 1)
                c = tuple(round(a[1][i] + (b[1][i] - a[1][i]) * k) for i in range(3))
                break
        for x in range(8):
            im.putpixel((x, y), c)
    buf = io.BytesIO(); im.save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


# ---------- 안전 기호 ----------
_man = None
def manifest():
    global _man
    if _man is None:
        f = SYM_DIR / "iso7010.json"
        _man = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    return _man


def sym_img(code, size_cls="symc"):
    m = manifest().get(code)
    f = SYM_DIR / f"{code}.svg"
    if not m or not f.exists():
        return f'<span class="need">「입력 필요: 기호 {html.escape(code)}」</span>'
    data = base64.b64encode(f.read_bytes()).decode()
    alt = f'ISO 7010 {code} {m["ko"]}'
    return f'<img class="{size_cls}" src="data:image/svg+xml;base64,{data}" alt="{alt}">'


SYMTOK = re.compile(r"⟦sym:([A-Z]\d{3}(?:\s*,\s*[A-Z]\d{3})*)⟧")


def _codes(s):
    return [c.strip() for c in s.split(",")]


# ---------- 안전 상자 ----------
LABEL = {"위험": ("n-danger", "위험"), "경고": ("n-warn", "경고"), "주의": ("n-caution", "주의"),
         "중요": ("n-notice", "알림"), "완료 기준": ("n-notice", "알림"), "알림": ("n-notice", "알림")}
NOTE = re.compile(r'<div class="note"><strong>([^<]*)</strong>(.*?)</div>', re.S)


def notefx(page):
    def rep(m):
        lab, body = m.group(1), m.group(2)
        cls, shown = LABEL.get(lab.strip(), ("n-notice", lab.strip()))
        syms = []
        def grab(t):
            syms.extend(_codes(t.group(1))); return ""
        body = SYMTOK.sub(grab, body).strip()
        sy = '<span class="syms">' + "".join(sym_img(c, "symn") for c in syms) + "</span>" if syms else ""
        return f'<div class="note {cls}"><strong>{shown}</strong>{sy}<div class="nb2">{body}</div></div>'
    return NOTE.sub(rep, page)


# ---------- 표 ----------
TBL = re.compile(r"<table\b[^>]*>.*?</table>", re.S)
ROW = re.compile(r"<tr>(.*?)</tr>", re.S)
CELL = re.compile(r"<(th|td)((?: [^>]*)?)>(.*?)</\1>", re.S)
NUMP = r"[+\-]?\d{1,3}(?:,\d{3})*(?:\.\d+)?"
# 장·쪽·번·줄은 「7장」「27쪽」처럼 가리키는 말이라 단위로 처리하지 않는다
UNITS = r"(?:[A-Za-zµ°%Ω][A-Za-z0-9µ°%Ω/·²³]{0,9}|분|초|개|회|시간|일|주|개월|년|단|칸|대|곳|명|병|g|℃)"
NUM = re.compile(rf"^(약\s*|~\s*|≈\s*|±\s*)?({NUMP}(?:\s*[~–\-]\s*{NUMP})?)(?:\s*(×\s*{NUMP}))?\s*({UNITS}(?:\s*(?:/|·)\s*{UNITS})?)?$")
NUMONLY = re.compile(r"^\d+(?:\s*[,~]\s*\d+)*$")


def _plain(h):
    return html.unescape(re.sub(r"<[^>]+>", "", h)).strip()


def _is_idcol(h):
    h = h.replace(" ", "").lower()
    return h.endswith("id") or "번호" in h or "코드" in h or h in {"partno", "partno.", "rev", "no", "no.", "형번", "쪽", "순서", "단계"}



# ---------- 표 성격(항목표 / 목록표) ----------
# 항목표: 한 행이 「항목 하나 = 값」인 표(사양, 설치 조건, 설정값, 기본 정보, 기록 양식). 왼쪽 열을 칠한다.
# 목록표: 같은 성격의 행이 쌓이는 표(점검 주기, 알람과 조치, 부품, 화면 버튼 설명, 개정 이력). 머리행을 둔다.
# 원고에서는 표 제목 뒤에 {항목표} 또는 {목록표}를 적어 직접 정한다. 적지 않으면 첫 열 머리글과 열 수로 고른다(표성격 함수).
KV_HEADS = {"항목", "용어", "표시", "표시해야 하는 값", "때", "유닛", "계층"}
PERIOD = re.compile(r"^(매일|매주|매월|매분기|분기|반기|매년|연\s*\d+회|\d+\s*개월|\d+\s*년|\d+\s*주|수시|필요 시)$")
CODEH = {"코드", "동작 번호", "번호 예", "장치 번호", "도면 번호"}
CODEV = re.compile(r"^(?:[A-Z][A-Za-z0-9_]*(?:[\-~ ,]+[A-Za-z0-9_]+)*|\d{4,8})$")
# 항목표 값 중 숫자와 단위만으로 된 값(굵게 한다). 설명 문장은 길이와 관계없이 보통 굵기
NUMVAL = re.compile(r"^[±~≤≥<>]?\s*\d[\d.,~\-–/ ]*(?:\s*[A-Za-zµΩ°%/·²³]{1,10}){0,2}$")


def _wunits(s):
    """글자 폭(한글 2, 그 밖 1)"""
    return sum(2.0 if ord(c) >= 0x2E80 else 1.0 for c in s)


def table_kind(head, ncol, forced=None):
    if forced in ("kv", "list"):
        return forced
    if head and 2 <= ncol <= 3 and _plain(head[0]) in KV_HEADS:
        return "kv"
    return "list"


GENERIC_HEADS = {("항목", "값"), ("항목", "내용"), ("구분", "내용"), ("구분", "값")}


def tablefx(page):
    def tagkind(m):                                   # 표 제목 뒤 {항목표} {목록표} 표시를 지우고 표에 data-kind를 단다
        cap, wrap = m.group(1), m.group(2)
        k = "kv" if "{항목표}" in cap else "list" if "{목록표}" in cap else None
        cap = re.sub(r"\s*\{(?:항목표|목록표)\}", "", cap)
        wrap = re.sub(r"<table\b", f'<table data-kind="{k}"', wrap, 1) if k else wrap
        return cap + wrap
    page = re.sub(r'(<div class="cap-t[^"]*"[^>]*>.*?</div>\s*)(<div class="table-wrap[^"]*">\s*<table\b[^>]*>)', tagkind, page, flags=re.S)

    def one(tm):
        t = tm.group(0)
        rows = ROW.findall(t)
        if not rows:
            return t
        grid = [CELL.findall(r) for r in rows]
        head = [c[2] for c in grid[0]] if grid and grid[0] and grid[0][0][0] == "th" else []
        ncol = max(len(g) for g in grid)
        body = [g for g in grid if g and g[0][0] == "td"]
        numcol = [False] * ncol
        for j in range(ncol):
            vals = [_plain(g[j][2]) for g in body if j < len(g) and "<" not in g[j][2] and _plain(g[j][2])]
            hj = _plain(head[j]) if j < len(head) else ""
            if hj and _is_idcol(hj):
                continue
            hit = sum(1 for v in vals if NUM.match(v))
            numcol[j] = len(vals) >= 2 and hit >= 0.7 * len(vals) and hit >= 2
        fk = re.search(r'data-kind="(kv|list)"', t[:200])
        pairs = bool(grid) and len(grid[0]) >= 2 and grid[0][0][0] == "th" and any(c[0] == "td" for c in grid[0])      # 머리글과 값이 한 행에 나란한 표(문서 기본정보)
        kind = "kv2" if pairs else table_kind(head, ncol, fk.group(1) if fk else None)
        hnames = [_plain(h) for h in head]
        grade = [j < len(head) and _plain(head[j]) in ("등급", "위험 등급") for j in range(ncol)]
        stat = [j < len(head) and _plain(head[j]) in ("상태", "확정 상태") for j in range(ncol)]
        badge = [j < len(head) and _plain(head[j]) == "번호" for j in range(ncol)]

        def cellrep(mm, j):
            tag, attrs, inner = mm.group(1), mm.group(2), mm.group(3)
            add = []
            if tag == "th":
                if j < ncol and numcol[j]:
                    add.append("num")
            else:
                pl = _plain(inner)
                if kind == "kv":
                    add.append("lab" if j == 0 else ("val" + ("" if NUMVAL.match(pl.strip()) else " long")) if j == 1 else "nt")
                hj = hnames[j] if j < len(hnames) else ""
                if hj.endswith("주기") and PERIOD.match(pl) and "<" not in inner:
                    inner = f'<span class="per">{html.escape(pl, quote=False)}</span>'
                elif hj in CODEH and CODEV.match(pl) and "<" not in inner:
                    inner = f'<span class="cd">{html.escape(pl, quote=False)}</span>'
                if grade[j] and pl in GR:
                    inner = f"[등급:{pl}]"
                if stat[j] and "<" not in inner:
                    for cl, keys in STATUS:
                        if any(pl.startswith(k) for k in keys):
                            add.append("s-" + cl); break
                if badge[j] and NUMONLY.match(pl) and "<" not in inner:
                    inner = "".join(f'<span class="nb">{n}</span>' for n in re.findall(r"\d+", pl))
                elif "<" not in inner and NUM.match(pl):
                    m2 = NUM.match(pl)
                    unit = m2.group(4)
                    if unit and numcol[j] or unit and not re.search(r"[가-힣]", pl.replace(unit, "")):
                        core = pl[: pl.rfind(unit)].rstrip()
                        inner = f'{html.escape(core, quote=False)}<span class="unit">{html.escape(unit, quote=False)}</span>'
                    if numcol[j]:
                        add.append("num")
            if add:
                if 'class="' in attrs:
                    attrs = attrs.replace('class="', 'class="' + " ".join(add) + " ", 1)
                elif "class=" in attrs:
                    attrs = re.sub(r"class=(\S+)", lambda x: 'class="' + x.group(1) + " " + " ".join(add) + '"', attrs, 1)
                else:
                    attrs += f' class="{" ".join(add)}"'
            return f"<{tag}{attrs}>{inner}</{tag}>"

        def rowrep(rm):
            j = [0]
            def cr(mm):
                out = cellrep(mm, j[0]); j[0] += 1; return out
            tds = [c for c in CELL.findall(rm.group(1)) if c[0] == "td"]
            if len(tds) >= 2 and _plain(tds[0][2]).startswith("## ") and all(not _plain(c[2]) for c in tds[1:]):    # 소제목 행: 첫 칸이 「## 이름」이고 나머지가 비면 한 줄로 합친다
                return f'<tr class="grp"><td colspan="{len(tds)}">{html.escape(_plain(tds[0][2])[3:].strip(), quote=False)}</td></tr>'
            blank = bool(tds) and all(not re.sub(r"[\s\u3000\u00a0]+", "", _plain(c[2])) and "<" not in c[2] for c in tds)
            return ('<tr class="blank">' if blank else "<tr>") + CELL.sub(cr, rm.group(1)) + "</tr>"
        out = ROW.sub(rowrep, t)
        out = re.sub(r'<table\b( data-kind="[a-z]+")?', f'<table class="t-{kind}"', out, 1)
        if kind == "kv":                                       # 항목표: 항목 옆에 값이 바로 읽히게 열 너비를 내용에 맞춘다. 이어진 항목표는 왼쪽 열 너비를 같게 한다(아래 다시 채운다)
            rowsb = [g for g in grid if g and g[0][0] == "td"]
            def mw(j):
                return max([_wunits(_plain(g[j][2])) for g in rowsb if j < len(g)] + [_wunits(hnames[j]) if j < len(hnames) else 0])
            idx = len(info)
            b = None if ncol == 2 else min(46.0, max(16.0, mw(1) * 0.95 + 8))
            info.append((tm.start(), mw(0) * 0.95 + 9, ncol, b))
            out = re.sub(r"<colgroup>.*?</colgroup>", f"@@CG{idx}@@", out, 1, flags=re.S)
            if ncol == 2 and len(rowsb) <= 14 and tuple(hnames[:2]) in GENERIC_HEADS:         # 「항목 | 값」처럼 뜻이 뻔한 두 열 머리행은 보이지 않게 하고(글은 남긴다), 맨 위에 선만 둔다
                out = out.replace('class="t-kv"', 'class="t-kv nohead"', 1)
        return out
    info = []
    page = TBL.sub(one, page)
    if info:                                                   # 같은 장에서 이어지는 항목표는 왼쪽 열 너비를 맞춘다
        chap = [m.start() for m in re.finditer(r"<h2\b", page)]
        seq = []                                                # (장 번호, 항목표면 info 번호, 아니면 None)
        for m in re.finditer(r'<table class="t-([a-z0-9]+)[^"]*"[^>]*>(?:(?!</table>).)*?(?:@@CG(\d+)@@)?', page, flags=re.S):
            c = sum(1 for x in chap if x < m.start())
            seg = page[m.start():page.find("</table>", m.start())]
            tok = re.search(r"@@CG(\d+)@@", seg)
            seq.append((c, int(tok.group(1)) if tok else None))
        runs = []
        for c, i in seq:
            if i is None:
                runs.append(None)
            elif runs and runs[-1] is not None and runs[-1][0] == c:
                runs[-1][1].append(i)
            else:
                runs.append([c, [i]])
        for run in runs:
            if run is None:
                continue
            ids = run[1]
            a = min(30.0, max(15.0, max(info[i][1] for i in ids)))
            for i in ids:
                _, _, ncol, b = info[i]
                if ncol == 2:
                    ws = [a, 100 - a]
                else:
                    ws = [a, b, 100 - a - b]
                    if ws[2] < 22:
                        ws[1] -= 22 - ws[2]; ws[2] = 22
                page = page.replace(f"@@CG{i}@@", "<colgroup>" + "".join(f'<col style="width:{w:.1f}%">' for w in ws) + "</colgroup>")

    def keep(m):                                    # 짧은 표(3~13줄)는 제목과 한 덩어리로 묶어 쪽 사이에서 갈라지지 않게 한다
        n = m.group(0).count("<tr")
        return f'<div class="tbl-keep">{m.group(0)}</div>' if 3 <= n <= 13 else m.group(0)
    return re.sub(r'(?<!<div class="tbl-keep">)<div class="cap-t[^"]*"[^>]*>.*?</div>\s*<div class="table-wrap[^"]*">\s*<table.*?</table>\s*</div>', keep, page, flags=re.S)


def figkeep(page):
    """소제목과 설명 글은 바로 뒤따르는 그림과 같은 쪽에 두도록 한 덩어리(.fig-keep)로 묶는다(제목·설명만 쪽 끝에 남고 그림이 다음 쪽으로 가지 않게)."""
    head = r'<h[34] id="[^"]*">(?:(?!</h[34]>).)*</h[34]>\s*'
    intro = r'<div class="lv[123]">(?:(?!</div>).)*</div>\s*'
    fig = r'<figure(?: [^>]*)?>(?:(?!</figure>).)*</figure>'
    return re.sub(rf'(?:(?:{head})(?:{intro})?|{intro})' + fig, lambda m: '<div class="fig-keep">' + m.group(0) + '</div>', page, flags=re.S)


STATUS = (("warn", ("잠정", "조건부", "시험 중", "남은 위험", "고객 유틸리티")),
          ("pending", ("미결", "협의", "시운전 확인", "시험 후 확정", "자료 대기", "고객 협의", "계산 전", "자료 확인 중", "설계 검토 중", "없음", "확정 전")),
          ("ok", ("확정", "충족", "적합", "수용", "완료", "있음")))
GR = {"높음": 3, "중간": 2, "낮음": 1}


def tokfx(page):
    """표·본문의 표시 글자: [확인란] [등급:높음] [다름] ⟦sym:W012⟧"""
    parts = re.split(r"(<[^>]+>)", page)
    for k in range(0, len(parts), 2):
        s = parts[k]
        if "[" not in s and "⟦" not in s:
            continue
        s = s.replace("[확인란]", '<span class="cb" role="img" aria-label="확인란"></span>')
        s = s.replace("[다름]", '<span class="dfb">다름</span>')
        s = re.sub(r"\[등급:(높음|중간|낮음)\]", lambda m: '<span class="gr">' + "".join(f'<i class="{"on" if i < GR[m.group(1)] else ""}"></i>' for i in range(3)) + f"<span>{m.group(1)}</span></span>", s)
        s = SYMTOK.sub(lambda m: "".join(sym_img(c) for c in _codes(m.group(1))), s)
        parts[k] = s
    return "".join(parts)


IMG = re.compile(r'<figure>(<img src="data:image/svg\+xml;base64,([A-Za-z0-9+/=]+)" alt="[^"]*">)(<figcaption>)')


def inlinefx(page):
    """data-inline 표시가 있는 SVG 그림은 <img> 대신 본문에 직접 넣어 쪽의 글꼴(Pretendard)을 쓰게 한다."""
    def rep(m):
        raw = base64.b64decode(m.group(2)).decode("utf-8", "ignore")
        mh = re.match(r'<svg data-maxh="(\d+)"', raw)
        if mh:                                      # 높이 상한을 키운 그림(h=130 등): 이 그림만 상한을 올린다
            return f'<figure style="--fh:{mh.group(1)}mm">' + m.group(1) + m.group(3)
        if not raw.startswith("<svg data-inline"):
            return m.group(0)
        return '<figure class="info full">' + raw + m.group(3)
    return IMG.sub(rep, page)
