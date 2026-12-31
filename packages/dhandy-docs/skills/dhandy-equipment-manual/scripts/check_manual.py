# 설비 매뉴얼 검사. build_manual.py가 풀어 놓은 원고(원고_확정.md)와 PDF를 읽는다.
#   1 빈칸 목록   「입력 필요」가 어느 장·절에 몇 개 있는지 입력필요목록.md로 낸다(개수는 실패가 아니다)
#   2 알람 누락·중복  doc.json "alarm_file"(csv·xlsx, '코드' 열)과 원고 알람 표의 코드를 맞춘다
#   3 점검 주기 불일치  같은 대상·할 일이 표마다 다른 주기로 적혔는지 본다
#   4 금지어    사실을 짐작으로 쓰는 낱말, 내부 ID, 경로, 금액 낱말, 프로젝트별 금지어.txt
#   5 쪽 넘김   PDF 쪽수 상한(doc.json에 max_pages가 있을 때만), 한 쪽 단위(<!-- 한쪽 -->) 넘침, qa/check_pagebreak.py
#   6 필수 장·항목  11장 구성과 장마다 꼭 있어야 하는 항목(chapter_spec.json), 빠른 안내, 빈 절
# 사용: python -I check_manual.py <빌드 폴더> <doc.json> [--pdf 결과.pdf] [--no-pdf]
# 종료 코드: 실패가 있으면 1
import sys, re, json, pathlib, subprocess
sys.stdout.reconfigure(encoding="utf-8")
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from manualkit import read_rows, NEED

DOCS = HERE.parents[1] / "dhandy-docs"          # skills/dhandy-docs
args = sys.argv[1:]
build = pathlib.Path(args[0])
meta = json.loads(pathlib.Path(args[1]).read_text(encoding="utf-8"))
base = pathlib.Path(args[1]).resolve().parent
pdf = pathlib.Path(args[args.index("--pdf") + 1]) if "--pdf" in args else next(iter(sorted(build.glob("*.pdf"))), None)
md = (build / "원고_확정.md").read_text(encoding="utf-8")
lines = md.split("\n")

fails, notes = [], []
FIND = lambda title, items: [fails.append(f"[{title}] {x}") for x in items]

# ---- 장·절 위치 ----
cno, sno, kno, where_ = 0, 0, 0, []
sections = []                      # (장 번호, 절 번호, 제목, 줄 번호, 한쪽 표시, 소절 번호)
for i, ln in enumerate(lines):
    if re.match(r"^# ", ln):
        if re.match(r"^# 빠른 안내", ln):
            sections.append((0, 0, ln[2:].strip(), i, False, 0))
            sno = kno = 0
            continue
        cno, sno, kno = cno + 1, 0, 0
        sections.append((cno, 0, ln[2:].strip(), i, False, 0))
    elif re.match(r"^## ", ln):
        sno, kno = sno + 1, 0
        sections.append((cno, sno, re.sub(r"^\s*(\d+(\.\d+)*\.?)\s+", "", ln[3:].strip()), i, False, 0))
    elif re.match(r"^### ", ln):
        kno += 1
        sections.append((cno, sno, re.sub(r"^\s*(\d+(\.\d+)*\.?)\s+", "", ln[4:].strip()), i, False, kno))
    elif re.match(r"^<!--\s*한쪽\s*-->", ln) and sections:
        s = sections[-1]
        sections[-1] = s[:4] + (True,) + s[5:]
def locate(i):
    cur = None
    for s in sections:
        if s[3] <= i:
            cur = s
    if cur and cur[0] == 0:
        return "빠른 안내"
    if cur and cur[5]:
        return f"{cur[0]}.{cur[1]}.{cur[5]} {cur[2]}"
    return f"{cur[0]}.{cur[1]} {cur[2]}" if cur and cur[1] else (f"{cur[0]}장 {cur[2]}" if cur else "표지·머리")

# ---- 1 빈칸 목록 ----
needs = []
for i, ln in enumerate(lines):
    for m in re.finditer(r"「입력 필요(?::\s*([^」]*))?」", ln):
        label = (m.group(1) or "").strip()
        ctx = re.sub(r"「입력 필요[^」]*」", "▢", re.sub(r"\*\*|\||`|<br>", " ", ln)).strip()
        needs.append((locate(i), label, re.sub(r"\s+", " ", ctx)[:70]))
for i, ln in enumerate(lines):                 # 파일이 없어 노란 자리로 나온 그림도 빈칸이다
    m = re.match(r"!\[([^\]]*)\]\((.+?\.svg)\)", ln.strip())
    if m and pathlib.Path(m.group(2)).exists() and "입력 필요: 그림" in pathlib.Path(m.group(2)).read_text(encoding="utf-8", errors="ignore"):
        needs.append((locate(i), "그림: " + m.group(1), "그림 파일이 없어 노란 자리로 나왔다"))
out = ["# 입력 필요 목록", "", f"총 {len(needs)}개. 자료를 받아 채우거나 「해당 없음」으로 바꾼 뒤 다시 만든다.", "",
       "| 위치 | 항목 | 그 줄 |", "|---|---|---|"] + [f"| {a} | {b or '-'} | {c} |" for a, b, c in needs]
pend = []
for i, ln in enumerate(lines):
    for m in re.finditer(r"「확정 전(?::\s*([^」]*))?」", ln):
        ctx = re.sub(r"「확정 전[^」]*」", "▢", re.sub(r"\*\*|\||`|<br>", " ", ln)).strip()
        pend.append((locate(i), (m.group(1) or "").strip(), re.sub(r"\s+", " ", ctx)[:70]))
if pend:
    out += ["", f"# 확정 전 목록", "", f"총 {len(pend)}개. 설비나 소프트웨어 쪽 결정이 나면 내용을 확인해 「확정 전」을 지운다.", "",
            "| 위치 | 항목 | 그 줄 |", "|---|---|---|"] + [f"| {a} | {b or '-'} | {c} |" for a, b, c in pend]
(build / "입력필요목록.md").write_text("\n".join(out) + "\n", encoding="utf-8")
notes.append(f"빈칸 목록: 「입력 필요」 {len(needs)}개" + (f", 「확정 전」 {len(pend)}개" if pend else "") + " → 입력필요목록.md")
hz = [n for n in re.findall(r"「입력 필요[^」]*」", md)]

# ---- 표 읽기 ----
tables = []                        # (줄 번호, 머리, 행들)
i = 0
while i < len(lines):
    if lines[i].lstrip().startswith("|"):
        j, rows = i, []
        while j < len(lines) and lines[j].lstrip().startswith("|"):
            r = [c.strip() for c in lines[j].strip().strip("|").split("|")]
            if not all(re.fullmatch(r":?-+:?", c) for c in r):
                rows.append(r)
            j += 1
        tables.append((i, rows[0], rows[1:]))
        i = j
    else:
        i += 1


# ---- 표와 그림 번호 맞춤: 「번호」 열 표의 번호는 바로 앞 그림들에 그려진 번호와 같아야 한다 ----
try:
    drawn = json.loads((build / "fig" / "marks.json").read_text(encoding="utf-8"))
except Exception:
    drawn = {}
mism = []
n_pairs = 0
for ti, head, rows in tables:
    if not head or head[0] != "번호":
        continue
    figs_ = []
    k = ti - 1
    while k >= 0 and (not lines[k].strip() or lines[k].startswith("표:")):         # 표 제목 줄은 건너뛴다
        k -= 1
    while k >= 0 and (not lines[k].strip() or lines[k].lstrip().startswith("![")):     # 표 바로 위에 이어진 그림들
        m_ = re.search(r"/(fig\d+)\.svg", lines[k])
        if m_ and lines[k].lstrip().startswith("!["):
            figs_.append(m_.group(1))
        k -= 1
    fnums = set()
    for f_ in figs_:
        fnums |= set(drawn.get(f_, []))
    after = set()                      # 표 뒤에 이어지는 확대 그림의 번호도 표에 있어야 한다
    k = ti
    while k < len(lines) and lines[k].lstrip().startswith("|"):
        k += 1
    while k < len(lines) and (not lines[k].strip() or lines[k].lstrip().startswith("![")):
        m_ = re.search(r"/(fig\d+)\.svg", lines[k])
        if m_ and lines[k].lstrip().startswith("!["):
            after |= set(drawn.get(m_.group(1), []))
        k += 1
    if not fnums:
        continue
    n_pairs += 1
    tnums = set()                      # 「3, 4」처럼 묶은 칸은 나누고, 「없음」처럼 번호가 아닌 칸은 건너뛴다
    for r in rows:
        if r and re.fullmatch(r"\d+(\s*[,~]\s*\d+)*", r[0]):
            tnums |= set(re.findall(r"\d+", r[0]))
    a, b = sorted(tnums - fnums, key=lambda x: (len(x), x)), sorted((fnums | after) - tnums, key=lambda x: (len(x), x))
    if a or b:
        mism.append(f"{locate(ti)}: " + (f"표에만 있는 번호 {', '.join(a)} " if a else "") + (f"그림에만 있는 번호 {', '.join(b)}" if b else ""))
FIND("표·그림 번호", mism)
notes.append(f"표·그림 번호 맞춤: 번호 표 {n_pairs}개 중 어긋난 표 {len(mism)}개")

# ---- ISO 7010 기호 그림의 사용 조건(저작자 표시) ----
try:
    _man = json.loads((HERE.parent / "assets" / "iso7010" / "iso7010.json").read_text(encoding="utf-8"))
    import manualkit as _mk
    _used = sorted(c for c in _mk.used_symbols(md) if c in _man)
    _cond = [c for c in _used if not _man[c].get("license", "").lower().startswith("public domain")]
    _lack = [c for c in _cond if not re.search(r"\|\s*" + c + r"\s*\|[^\n]*" + re.escape(_man[c]["license"]), md)]
    FIND("기호 사용 조건", [f"{c} 기호는 {_man[c]['license']}(저작자 {_man[c].get('author', '')}) 조건인데 저작자와 조건을 적은 표가 없다. 부록에 `@기호출처`를 넣는다" for c in _lack])
    notes.append(f"기호 사용 조건: 기호 {len(_used)}종 중 저작자 표시 필요 {len(_cond)}종" + (f"({', '.join(_cond)}) 표시 확인" if _cond else ""))
except FileNotFoundError:
    pass

# ---- 표 안 단위 글자: 장·절·쪽·번·줄은 가리키는 말이라 옅은 단위 글자로 나누면 안 된다(「7 장」) ----
_ph = (build / "매뉴얼.html").read_text(encoding="utf-8") if (build / "매뉴얼.html").exists() else ""
_bad = re.findall(r'(\d[^<>]{0,6})<span class="unit">(장|절|쪽|번|줄)</span>', _ph)
if _bad:
    FIND("표 단위", [f"단위가 아닌 말이 단위 글자로 나왔다: {n.strip()}{u} … 외 {len(_bad)-1}곳" for n, u in _bad[:1]])
else:
    notes.append("표 단위 글자: 장·절·쪽·번·줄이 단위로 처리된 칸 0개")

# ---- 빈칸 목록 HTML과 매뉴얼의 표시 개수 ----
try:
    import make_blanks
    page_html = (build / "매뉴얼.html").read_text(encoding="utf-8") if (build / "매뉴얼.html").exists() else ""
    html_marks = len(re.findall(r'<span class="(?:need|pend)(?: nw)?">', page_html))
    legend = sum(len(make_blanks.MARK.findall(ln)) for ln in md.split("\n") if make_blanks.LEGEND.search(ln))
    bl = build / "빈칸목록.html"
    if bl.exists():
        blob = re.search(r'<script id="data" type="application/json">(.*?)</script>', bl.read_text(encoding="utf-8"), re.S)
        listed = json.loads(blob.group(1).replace("<\\/", "</"))
        n_items = sum(i["count"] for i in listed["items"])
        if n_items != listed["total"]:
            FIND("빈칸 목록", [f"목록 줄의 합계 {n_items}과 표시 개수 {listed['total']}이 다르다"])
        if html_marks and listed["total"] + legend != html_marks:
            FIND("빈칸 목록", [f"매뉴얼 표시 {html_marks}개(표시 설명 줄 {legend}개 포함)와 빈칸 목록 {listed['total']}개가 다르다. 빌드를 다시 한다"])
        if listed["total"] != len(make_blanks.extract(md)):
            FIND("빈칸 목록", ["원고와 빈칸 목록이 달라졌다(목록이 오래됨). 빌드를 다시 한다"])
        nog = [i for i in listed["items"] if not i.get("has_guide")]
        if listed.get("guide_file"):
            if nog:
                FIND("빈칸 안내 문구", [f"빈칸안내.json에 항목 이름과 「적을 것」이 없는 줄이 {len(nog)}개 있다(id {', '.join(i['id'] for i in nog[:8])}{' …' if len(nog) > 8 else ''}). 빌드 폴더의 빈칸안내_초안.tsv를 채워 넣는다"])
        elif nog:
            notes.append(f"빈칸 안내 문구: 원고 폴더에 빈칸안내.json이 없어 {len(nog)}줄은 자동 이름으로 나온다(빈칸안내_초안.tsv를 채워 빈칸안내.json으로 둔다)")
        notes.append(f"빈칸 목록 HTML: 표시 {listed['total']}곳 = 목록 {n_items}곳 일치({listed['groups']}줄)")
    else:
        FIND("빈칸 목록", ["빈칸목록.html이 없다"])
except ImportError:
    pass

# ---- 6 필수 장·항목 ----
spec = json.loads((HERE / "chapter_spec.json").read_text(encoding="utf-8"))
if meta.get("chapter_check", True):
    feats = set(meta.get("features", []))
    bad_f = sorted(feats - set(spec["features"]))
    FIND("구성", [f"doc.json features에 알 수 없는 이름 '{x}'(가능: {', '.join(spec['features'])})" for x in bad_f])
    chs = [x for x in sections if x[1] == 0]
    fr = [x for x in chs if x[0] == 0]
    body_of = lambda a, b: "\n".join(lines[a + 1:b])
    ends = lambda k: next((y[3] for y in sections[k + 1:] if y[1] == 0), len(lines))   # 다음 장의 첫 줄
    # 빠른 안내
    if not fr:
        fails.append("[구성] 맨 앞에 '# 빠른 안내'가 없다(켜기, 끄기, 비상정지, 알람, 연락처)")
    else:
        k = sections.index(fr[0])
        qb = body_of(fr[0][3], ends(k))
        for it in spec["front"]["items"]:
            if not re.search(r"^####\s*" + re.escape(it), qb, flags=re.M) and not re.search(r"^\*\*" + re.escape(it), qb, flags=re.M):
                fails.append(f"[구성] 빠른 안내에 '{it}'가 없다(#### {it} 제목)")
    nums = [x for x in chs if x[0] > 0]
    if len(nums) != len(spec["chapters"]):
        fails.append(f"[구성] 장이 {len(nums)}개이다. 11장 구성이어야 한다: " + ", ".join(c["title"] for c in spec["chapters"]))
    n_items = n_off = 0
    for c in spec["chapters"]:
        ch = next((x for x in nums if x[0] == c["no"]), None)
        if ch is None:
            fails.append(f"[구성] {c['no']}장 '{c['title']}'이 없다")
            continue
        if not any(w in ch[2] for w in c["kw"]):
            fails.append(f"[구성] {c['no']}장 제목 '{ch[2]}'이 구성과 다르다(기대: {c['title']})")
        k = sections.index(ch)
        cend = ends(k)
        heads = [(i, re.sub(r"^\s*(\d+(\.\d+)*\.?)\s+", "", lines[i].lstrip("#").strip())) for i in range(ch[3] + 1, cend) if re.match(r"^###? ", lines[i])]
        for it in c["items"]:
            if it.get("when") and it["when"] not in feats:
                n_off += 1
                continue
            n_items += 1
            hit = next(((i, t) for i, t in heads if any(w in t for w in it["kw"])), None)
            if hit is None:
                fails.append(f"[필수 항목] {c['no']}장 '{c['title']}'에 '{it['name']}' 절이 없다(해당 없는 설비면 doc.json features에서 빼거나 절을 두고 이유를 적는다)")
                continue
            lvl = len(re.match(r"^(#+)", lines[hit[0]]).group(1))
            nxt = next((i for i in range(hit[0] + 1, cend) if re.match(r"^#{1,%d} " % lvl, lines[i])), cend)
            seg = [x for x in lines[hit[0] + 1:nxt] if x.strip() and not re.match(r"^<!--.*-->$", x.strip())]
            if not seg:
                fails.append(f"[빈 절] {c['no']}장 '{hit[1]}': 내용이 없다(값이 없으면 「입력 필요」를 적는다)")
    notes.append(f"구성: 11장, 필수 항목 {n_items}개 확인" + (f", 해당 없는 항목 {n_off}개 제외(features)" if n_off else ""))
else:
    notes.append("구성: doc.json chapter_check=false라 건너뜀")

# ---- 2 알람 누락·중복 ----
af = meta.get("alarm_file")
if af:
    src = read_rows(base / af)
    hk = src[0].index("코드")
    src_codes = [r[hk].strip() for r in src[1:] if len(r) > hk and r[hk].strip()]
    dup_src = sorted({c for c in src_codes if src_codes.count(c) > 1})
    FIND("알람 중복", [f"알람 목록 파일에 코드 {c}가 {src_codes.count(c)}번 나온다" for c in dup_src])
    man = []
    for ln_no, head, rows in tables:
        if "코드" in head and any("조치" in h for h in head):
            k = head.index("코드")
            man += [(r[k].strip(), ln_no) for r in rows if len(r) > k and NEED[:5] not in r[k]]
    man_codes = [c for c, _ in man]
    FIND("알람 누락", [f"코드 {c}가 원고 알람 표에 없다" for c in src_codes if c not in man_codes])
    FIND("알람 중복", [f"원고 알람 표에 코드 {c}가 {man_codes.count(c)}번 나온다" for c in sorted({c for c in man_codes if man_codes.count(c) > 1})])
    FIND("알람 불일치", [f"원고 알람 표의 코드 {c}가 목록 파일에 없다" for c in sorted(set(man_codes) - set(src_codes))])
    notes.append(f"알람: 파일 {len(src_codes)}개, 원고 {len(man_codes)}개")
else:
    notes.append("알람: doc.json에 alarm_file이 없어 건너뜀")

# ---- 3 점검 주기 불일치 ----
SYN = [(r"^(매일|일일|1일|하루)$", "1일"), (r"^(매주|주간|1주|주\s*1회)$", "1주"), (r"^(매월|월간|1개월|월\s*1회|한달)$", "1개월"),
       (r"^(분기|분기별|3개월|분기\s*1회)$", "3개월"), (r"^(반기|6개월|반기별)$", "6개월"), (r"^(매년|연간|1년|연\s*1회|년\s*1회)$", "1년")]
def norm(c):
    c = re.sub(r"\s+", "", re.sub(r"\*\*|`", "", c))
    for p, v in SYN:
        if re.match(p, c):
            return v
    return c
ITEM_H = ("대상", "소모품", "윤활 부위", "모듈", "부위", "부품")
TASK_H = ("할 일", "점검 항목", "작업", "내용")
squash = lambda t: re.sub(r"\s+", "", re.sub(r"\*\*|`", "", t))
ents = []                           # (대상, 할 일, 정규화 주기, 적힌 주기, 위치)
for ln_no, head, rows in tables:
    ck = next((k for k, h in enumerate(head) if "주기" in h), None)
    if ck is None:
        continue
    ik = next((k for k, h in enumerate(head) if h in ITEM_H), None)
    tk = next((k for k, h in enumerate(head) if h in TASK_H), None)
    sec = re.sub(r"점검$", "", locate(ln_no).split(" ", 1)[-1]).strip()      # 대상 열이 없으면 절 제목(예: 이송 모듈)을 대상으로
    for r in rows:
        if len(r) <= ck or NEED[:5] in r[ck] or not r[ck].strip():
            continue
        tgt = squash(r[ik]) if ik is not None and ik < len(r) and r[ik].strip() and NEED[:5] not in r[ik] else squash(sec)
        task = squash(r[tk]) if tk is not None and tk < len(r) else ""
        if ik is not None and tk is None:                    # 소모품·윤활 표처럼 대상 하나가 곧 항목
            task = ""
        ents.append((tgt, task, norm(r[ck]), r[ck].strip(), locate(ln_no)))
seen = set()
for a in range(len(ents)):
    for b in range(a + 1, len(ents)):
        x, y = ents[a], ents[b]
        if x[1] != y[1] or x[2] == y[2] or not (x[0] in y[0] or y[0] in x[0]):
            continue
        if x[4] == y[4] and x[0] == y[0] and x[1] == y[1]:
            continue
        k = (x[0], x[1], x[2], y[2])
        if k in seen:
            continue
        seen.add(k)
        FIND("점검 주기 불일치", [f"「{x[0]} {x[1]}」: {x[3]}({x[4]}) ↔ {y[3]}({y[4]})"])
notes.append(f"점검 주기: {len(ents)}개 항목 비교")

# ---- 4 금지어 ----
BAN = [("추측 낱말", r"아마|어쩌면|대략|짐작|추정"), ("내부 ID", r"\b(AP|OI|DEC|E0|D|FAT|RQ|CR)-\d{1,4}\b"),
       ("경로", r"\\\\[A-Za-z0-9_.가-힣-]+\\|\b[A-Z]:\\|NAS"), ("금액 낱말", r"단가|마진|견적가|납품가"),
       ("AI 언급", r"\b(AI|Claude|Codex|GPT|LLM)\b|인공지능|생성형"), ("금지 낱말", r"원천|핵심은|주목할 점|결론적으로|요약하면"), ("대시", r" [—–] |—"),
       ("깨진 문장(서술어 뒤에 서술어·조사가 붙음)", r"다이다|다입니다|(?<=[한된쓴둔있없는넣낸린든른])다(?:에 |을 |를 |은 |와 |과 |로 |에$)")]
extra = base / "금지어.txt"
if extra.exists():
    words = [w.strip() for w in extra.read_text(encoding="utf-8").splitlines() if w.strip() and not w.startswith("#")]
    if words:
        BAN.append(("프로젝트 금지어", "|".join(re.escape(w) for w in words)))
text = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", md)
nban = 0
for no, ln in enumerate(text.split("\n"), 1):
    for name, pat in BAN:
        for m in re.finditer(pat, ln):
            nban += 1
            fails.append(f"[금지어] {name} '{m.group(0)}' ({locate(no - 1)}): {ln.strip()[:60]}")
notes.append(f"금지어: {nban}건")
hdr = " ".join(str(meta.get(k, "")) for k in ("title", "subtitle", "scope", "customer", "product"))
for m in re.finditer(r"|".join(p for _, p in BAN[:4]), hdr):
    fails.append(f"[금지어] 표지·머리 정보에 '{m.group(0)}'")

# ---- 5 쪽 넘김 ----
if "--no-pdf" not in args and pdf and pdf.exists():
    import pymupdf
    d = pymupdf.open(stream=pdf.read_bytes(), filetype="pdf")
    npg, mx = len(d), meta.get("max_pages")
    notes.append(f"쪽수: {npg}쪽" + (f"(상한 {mx})" if mx else "(상한 없음)"))
    if mx and npg > int(mx):
        fails.append(f"[쪽수] {npg}쪽이 상한 {mx}쪽을 넘는다")
    ids = {k: v["page"] + 1 for k, v in d.resolve_names().items()}
    for s in sections:                      # 소절(###)은 쪽 이름표가 없어 제목 글자로 쪽을 찾는다
        if s[5] and s[0] > 0:
            key = f"ch-{s[0]:02d}-{s[1]}-{s[5]}"
            lab = f"{s[0]}.{s[1]}.{s[5]}"
            for pg in range(len(d)):
                if any(lab in ln_ and s[2][:8] in ln_ for ln_ in d[pg].get_text().split("\n")) or d[pg].search_for(f"{lab} {s[2]}"[:30]):
                    ids[key] = pg + 1
                    break
    sid_of = lambda s: f"ch-{s[0]:02d}" if s[1] == 0 else (f"ch-{s[0]:02d}-{s[1]}-{s[5]}" if s[5] else f"ch-{s[0]:02d}-{s[1]}")
    for k, s in enumerate(sections):
        if not s[4] or s[0] == 0:
            continue
        sid = sid_of(s)
        lab = f"{s[0]}.{s[1]}" + (f".{s[5]}" if s[5] else "")
        if sid not in ids:
            fails.append(f"[한 쪽] {lab} {s[2]}: 쪽을 찾지 못했다")
            continue
        nxt = next((x for x in sections[k + 1:]), None)
        end = npg if nxt is None else ids.get(sid_of(nxt), npg + 1) - 1
        if nxt is not None and ids.get(sid_of(nxt)) == ids[sid]:
            fails.append(f"[한 쪽] {lab} {s[2]}: 다음 절과 같은 쪽을 쓴다(쪽 나눔 빠짐)")
            continue
        span = end - ids[sid] + 1
        if span > 1:
            fails.append(f"[한 쪽] {lab} {s[2]}: {span}쪽에 걸친다(p.{ids[sid]}~{end})")
    # 짧은 표(12행 이하)가 쪽 사이에서 갈라졌는지: 표 제목이 있는 쪽에 마지막 행의 첫 칸이 같이 있어야 한다
    pages_txt = [re.sub(r"\s+", "", p.get_text()) for p in d]
    nsplit, ntab = 0, 0
    for i, ln in enumerate(lines):
        mt = re.match(r"^표: (.*?)\s*(\{[^}]*\}\s*)*$", ln)
        if not mt:
            continue
        j, rows = i + 1, []
        while j < len(lines) and lines[j].lstrip().startswith("|"):
            r_ = [x.strip() for x in lines[j].strip().strip("|").split("|")]
            if not all(re.fullmatch(r":?-+:?", x) for x in r_):
                rows.append(r_)
            j += 1
        if len(rows) < 3 or len(rows) > 13:
            continue
        ntab += 1
        cap = re.sub(r"\s+", "", re.sub(r"\*\*|`", "", mt.group(1)))
        last = re.sub(r"\s+", "", re.sub(r"\*\*|`|「|」", "", next((x for x in rows[-1] if x and "⟦" not in x), "")))[:6]    # 기호 그림 칸은 글자가 없어 건너뛴다
        cp = [k for k, t in enumerate(pages_txt) if re.search(r"표\d+\." + re.escape(cap), t)]
        if cp and last and not any(last in pages_txt[k] for k in cp):
            nsplit += 1
            fails.append(f"[표 갈라짐] '{mt.group(1)[:30]}'({locate(i)}): 짧은 표가 쪽 사이에서 갈라졌다(p.{cp[0] + 1}). 앞에 <!-- 쪽나눔 -->을 넣는다")
    notes.append(f"표 갈라짐: 짧은 표 {ntab}개 확인, {nsplit}건")
    r = subprocess.run([sys.executable, "-I", str(DOCS / "qa" / "check_pagebreak.py"), str(pdf)], capture_output=True, text=True, encoding="utf-8")
    tail = [x for x in r.stdout.splitlines() if x.strip()]
    if r.returncode:
        fails += ["[쪽 넘김] " + x for x in tail[:12]]
    notes.append("쪽 넘김 검사: " + (tail[-1] if tail else "출력 없음"))
else:
    notes.append("쪽 검사: PDF가 없어 건너뜀")

print("\n".join("· " + n for n in notes))
if fails:
    print(f"\n실패 {len(fails)}건")
    print("\n".join("  - " + f for f in fails))
    sys.exit(1)
print("\n설비 매뉴얼 검사 통과")
