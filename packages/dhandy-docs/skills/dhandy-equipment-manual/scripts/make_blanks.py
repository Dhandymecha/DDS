# 빈칸 목록 HTML: 원고의 「입력 필요」·「확정 전」 표시를 뽑아 독립 HTML 한 개로 만든다(외부 글꼴·스크립트·전송 없음).
# 사용: python -I make_blanks.py <빌드 폴더> [doc.json] [--rules 빈칸규칙.json]
#   입력: <빌드 폴더>/원고_확정.md (+ 매뉴얼.pdf가 있으면 쪽 번호)
#   출력: <빌드 폴더>/빈칸목록.html · blanks.json(검사와 반영 절차가 읽는다)
# 같은 표시가 여러 곳에 나오면 한 줄로 묶고 쪽을 모두 적는다.
import sys, re, json, pathlib, hashlib, html, datetime

MARK = re.compile(r"「(입력 필요|확정 전)(?::\s*([^」]*))?」")
LEGEND = re.compile(r"\((노란|주황) 칸\)")       # 표시 뜻을 설명하는 줄의 보기 표시는 빈칸이 아니다

DEFAULT_RULES = {
    "safety_chapter_keys": ["안전"],
    "safety_words": ["비상정지", "EMS", "EMO", "차단", "잠금", "인터록", "공압", "감전", "누액", "누출", "보호구", "방사선", "X선", "고온", "위험", "경고", "잔압", "접지", "안전 PLC", "안전문", "안전 리셋", "안전 라벨", "표지"],
    "roles": [["안전", "안전 담당자"], ["기구", "기구 설계 담당"], ["사양", "설계 담당(전기·공압·기구)"], ["운반", "시운전 담당"], ["설치", "시운전 담당"], ["UI", "소프트웨어 담당"], ["운전", "운영 담당"],
              ["알람", "소프트웨어 담당"], ["유지보수", "서비스 담당"], ["장기", "서비스 담당"], ["부록", "문서 담당"], ["빠른", "서비스 책임자"], ["매뉴얼 안내", "문서 담당"]],
    "units": [["온도", "°C"], ["압력", "MPa"], ["시간", "분·초"], ["주기", "일·주·개월"], ["무게", "kg"], ["크기", "mm"], ["길이", "mm"], ["전류", "A"], ["전압", "V"], ["전력", "kW"],
              ["회전", "rpm"], ["소음", "dB(A)"], ["토크", "N·m"], ["개수", "개"], ["수량", "개"], ["유량", "L/min"], ["연락처", "(연락처 형식)"]],
    "diff_words": ["다르", "달라", "자료마다", "서로 다른", "대비", "또는"],
}


def plain(t):
    t = re.sub(r"⟦[^⟧]*⟧", "", t)
    t = re.sub(r"\*\*|`", "", t).replace("<br>", " ").replace("|", " ")
    return re.sub(r"\s+", " ", t).strip()


def _cells(ln):
    """표 줄을 칸으로 나눈다. [(글, 줄 안 시작 위치)]"""
    out, pos = [], 0
    raw = ln.strip()
    if raw.startswith("|"):
        raw = raw[1:]
    for part in raw.split("|"):
        out.append(part.strip())
    return out


def _clean(t):
    return plain(t).replace("　", " ").strip()


def extract(md_text):
    """원고_확정.md → 표시 위치 목록. 표 안의 표시는 줄 이름·열 이름을, 글 속 표시는 앞뒤 글을 함께 잡는다."""
    occ, ch_no, ch, sec = [], 0, "", ""
    lines = md_text.replace("\r\n", "\n").split("\n")
    tcap, hdr, in_tbl = "", [], False
    for idx, ln in enumerate(lines):
        m = re.match(r"^# (.+)$", ln)
        if m:
            ch = re.sub(r"^\s*(\d+(\.\d+)*\.?)\s+", "", m.group(1).strip())
            if not ch.startswith("빠른 안내"):
                ch_no += 1
            sec = ""
            continue
        m = re.match(r"^#{2,3} (.+)$", ln)
        if m:
            sec = re.sub(r"^\s*(\d+(\.\d+)*\.?)\s+", "", m.group(1).strip()); continue
        mt = re.match(r"^표: (.*?)\s*(\{[^}]*\}\s*)*$", ln)
        if mt:
            tcap, hdr, in_tbl = mt.group(1).strip(), [], False
            continue
        is_row = ln.lstrip().startswith("|")
        if is_row and not in_tbl:
            hdr, in_tbl = [_clean(c) for c in _cells(ln)], True
        elif not is_row:
            in_tbl = False
            if ln.strip():
                tcap = "" if not ln.startswith("표:") else tcap
        if not MARK.search(ln) or LEGEND.search(ln):
            continue
        if is_row and re.fullmatch(r"[\s|:\-]+", ln):
            continue
        box = bool(re.match(r"^> (위험|경고)", ln))
        ords = {}
        cells = _cells(ln) if is_row else None
        for mm in MARK.finditer(ln):
            mk = mm.group(0)
            ords[mk] = ords.get(mk, -1) + 1
            o = dict(kind=mm.group(1), label=(mm.group(2) or "").strip(), marker=mk, line=plain(ln), ch_no=ch_no if not ch.startswith("빠른") else 0,
                     ch=ch, sec=sec, box=box, ordinal=ords[mk], table=bool(is_row), tcap=tcap if is_row else "")
            if is_row:
                head = ln[: mm.start()]
                ci = head.lstrip().lstrip("|").count("|") if head.strip() else 0
                ci = min(ci, len(cells) - 1)
                o["col"] = hdr[ci] if ci < len(hdr) else ""
                first = next((_clean(MARK.sub("", c)) for k, c in enumerate(cells) if k != ci and _clean(MARK.sub("", c)) and not re.fullmatch(r"[\d\s]+", _clean(MARK.sub("", c)))), "")
                o["row"] = first
                parts = []
                for k, c in enumerate(cells):
                    t = _clean(c)
                    if not t:
                        continue
                    if k == ci:
                        t = MARK.sub(lambda x: "⟦" + (x.group(1) + (": " + x.group(2).strip() if x.group(2) else "")) + "⟧" if x is not None else "", t, count=1) if mk in c else t
                        # 같은 칸에 표시가 여럿이면 이 순서의 것만 강조
                    else:
                        t = MARK.sub("▢", t)
                    h = hdr[k] if k < len(hdr) else ""
                    parts.append((k == ci, (h + " " if h else ""), t))
                long = sum(len(b) + len(c) for _, b, c in parts) > 300
                def cut(isme, t):
                    if isme:
                        j = t.find("⟦")
                        return t if len(t) <= 150 else ("… " + t[max(0, j - 50): j + 90] if j > 50 else t[:150])
                    return t[: (26 if long else 60)] + ("…" if len(t) > (26 if long else 60) else "")
                o["show"] = " / ".join(b + cut(a, c) for a, b, c in parts)
            else:
                body = re.sub(r"^\s*(?:>\s*|[-*]\s+|\d+\.\s+)", "", ln)
                body = re.sub(r"^(?:위험|경고|주의|중요|알림)(?:\[[^\]]*\])?:\s*", "", body)
                body = re.sub(r"⟦[^⟧]*⟧", "", body)
                body = re.sub(r"\*\*|`", "", body)
                seen = {}
                def sub(x):
                    k = x.group(0); seen[k] = seen.get(k, -1) + 1
                    if k == mk and seen[k] == ords[mk]:
                        return "⟦" + x.group(1) + (": " + x.group(2).strip() if x.group(2) else "") + "⟧"
                    return "▢"
                body = MARK.sub(sub, body)
                body = re.sub(r"\s+", " ", body).strip()
                j = body.find("⟦")
                lo = max(0, j - 110); hi = min(len(body), j + 120)
                if lo > 0:
                    lo = body.find(" ", lo) + 1 or lo
                if hi < len(body):
                    hi = body.rfind(" ", j, hi) if body.rfind(" ", j, hi) > j else hi
                o["show"] = ("… " if lo > 0 else "") + body[lo:hi].strip() + (" …" if hi < len(body) else "")
                o["before"] = re.sub(r"[\s.:,()]+$", "", MARK.sub("▢", body[:j].replace("⟦", "")))[-30:] if j >= 0 else ""
            occ.append(o)
    return occ


def page_map(pdf_path, occ):
    """표시마다 PDF에서 쪽 번호를 찾는다(글자 이어 붙여 비교). 못 찾으면 0."""
    try:
        import fitz
    except ImportError:
        return [0] * len(occ)
    if not pdf_path.exists():
        return [0] * len(occ)
    doc = fitz.open(pdf_path)
    norm = lambda s: re.sub(r"[\s\u00a0\u200b]+", "", s)
    pages = [norm(p.get_text()) for p in doc]
    out, cur = [], 3
    for o in occ:
        needles = []
        tail = norm(o["marker"].replace("「", "").replace("」", ""))
        ctx = norm(MARK.sub("", o["line"]))
        needles.append(norm(o["marker"]))
        needles.append(tail)
        found = 0
        for nd in needles:
            if not nd:
                continue
            order = list(range(cur, len(pages))) + list(range(0, cur))
            for i in order:
                if nd in pages[i]:
                    found = i + 1; break
            if found:
                break
        if found:
            cur = found - 1
        out.append(found)
    return out


def classify(o, rules):
    key_ch = o["ch"]
    safe = any(k in key_ch for k in rules["safety_chapter_keys"]) or o["box"] or any(w in (o["label"] + " " + o["line"]) for w in rules["safety_words"])
    nums = re.findall(r"\d[\d,.]*\s*(?:°C|℃|mm|kg|V|A|Hz|MPa|kPa|rpm|분|초|개월|개|N·m|dB|%|rpm|kW|W|L)", o["label"])
    if o["kind"] == "입력 필요":
        cls = "빈칸"
    elif len(nums) >= 2 or ("또는" in o["label"] and re.search(r"\d", o["label"])) or any(w in o["label"] for w in ("다르", "달라", "자료마다", "대비")):
        cls = "자료끼리 다름"
    else:
        cls = "현장 확인"
    role = next((r for k, r in rules["roles"] if k in key_ch or k in o["sec"]), "서비스 책임자")
    unit = next((u for k, u in rules["units"] if k in o["label"] or k in o["line"][:80]), "")
    m = re.findall(r"(?:°C|℃|mm|kg|MPa|kPa|rpm|Hz|V|A|분|초|개월|N·m|dB\(A\)|kW|L/min)", o["label"] + " " + o["line"])
    if not unit and m:
        unit = m[0]
    return safe, cls, role, unit, nums


def load_guide(path):
    """원고 옆 빈칸안내.json: {"items": {id: {"항목","적을 것","안전","역할","구분"}}}"""
    if path and pathlib.Path(path).exists():
        j = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
        return j.get("items", {})
    return {}


def _name_auto(o):
    if o["label"] and len(o["label"]) >= 6:
        return o["label"]
    if o["table"]:
        return " · ".join(x for x in (o.get("row", ""), o.get("col", "")) if x) or o["sec"]
    return (o.get("before", "") or o["sec"]).strip() or o["sec"]


def item_key(o):
    """같은 표시를 한 줄로 묶는 기준: 이름이 긴 표시는 표시 글자만, 나머지는 줄과 순서까지."""
    if o["label"] and len(o["label"]) >= 8:
        return o["marker"], True
    return o["marker"] + "\0" + o["ch"] + "\0" + o["line"] + "\0" + str(o["ordinal"]), False


def build(build_dir, guide_path=None, rules_path=None):
    build_dir = pathlib.Path(build_dir)
    rules = dict(DEFAULT_RULES)
    if rules_path and pathlib.Path(rules_path).exists():
        rules.update(json.loads(pathlib.Path(rules_path).read_text(encoding="utf-8")))
    guide = load_guide(guide_path)
    md = (build_dir / "원고_확정.md").read_text(encoding="utf-8")
    occ = extract(md)
    pages = page_map(build_dir / "매뉴얼.pdf", occ)
    groups = {}
    for o, pg in zip(occ, pages):
        k, merged = item_key(o)
        g = groups.setdefault(k, dict(key=k, merged=merged, marker=o["marker"], kind=o["kind"], label=o["label"], where=[], first=o, items=[]))
        g["where"].append((o["ch_no"], o["ch"], o["sec"], pg))
        g["items"].append(o)
    items = []
    for k, g in groups.items():
        first = g["first"]
        id_ = hashlib.sha1(g["key"].encode("utf-8")).hexdigest()[:8]
        gd = guide.get(id_, {})
        d_safe, cls, d_role, _unit, nums = classify(first, rules)
        pg = sorted({w[3] for w in g["where"] if w[3]})
        chs = []
        for w in g["where"]:
            lab = f"{w[0]}장 {w[1]}" if w[0] else w[1]
            if lab not in chs:
                chs.append(lab)
        if gd.get("구분"):
            cls = gd["구분"]
        items.append(dict(id=id_, marker=g["marker"], kind=g["kind"], label=g["label"], name=gd.get("항목") or _name_auto(first), need=gd.get("적을 것", ""),
                          has_guide=bool(gd and gd.get("적을 것") and gd.get("항목")), cls=cls, safe=bool(gd["안전"]) if "안전" in gd else d_safe,
                          role=gd.get("역할") or d_role, chapters=chs, ch_no=first["ch_no"], sec=first["sec"], pages=pg, count=len(g["where"]), ctx=first["show"],
                          at=[dict(line=x["line"], n=x["ordinal"]) for x in g["items"]] if not g["merged"] else [],
                          values=nums if cls == "자료끼리 다름" else []))
    items.sort(key=lambda x: (not x["safe"], x["ch_no"] if x["ch_no"] else 99, x["kind"] != "입력 필요", x["pages"][0] if x["pages"] else 999))
    return dict(total=len(occ), groups=len(items), need=sum(1 for o in occ if o["kind"] == "입력 필요"), pend=sum(1 for o in occ if o["kind"] == "확정 전"), guide_file=bool(guide), items=items)


PAGE = r"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__ 빈칸 목록</title>
<style>
__FONT__
:root{--ink:#111;--mute:#6F6F6F;--rule:#CFCFCF;--soft:#F3F3F3;--orange:#F04A17;--sf-warn:#F58220;--yellow:#FFEF9E;--peach:#FFD8B0;--font:'DDS Pretendard','Malgun Gothic','Apple SD Gothic Neo','Noto Sans KR',sans-serif}
*{box-sizing:border-box}body{margin:0;font:13px/1.55 var(--font);color:var(--ink);background:#fff}
header.top{padding:18px 24px 10px;border-bottom:2px solid var(--ink)}
h1{font-size:20px;margin:0 0 2px}.sub{color:var(--mute);font-size:12px}
.bar{display:flex;flex-wrap:wrap;gap:8px 14px;align-items:center;padding:10px 24px;background:var(--soft);border-bottom:1px solid var(--rule);position:sticky;top:0;z-index:5}
.bar label{font-size:12px;color:var(--mute)}.bar select,.bar button{font:inherit;padding:4px 8px;border:1px solid #888;background:#fff;border-radius:0}
.bar button{cursor:pointer;font-weight:700}.bar button.pri{background:var(--ink);color:#fff}
#fname{font-size:12px;color:var(--mute)}
.cnt{margin-left:auto;font-weight:700}.cnt span{font-variant-numeric:tabular-nums}
main{padding:14px 24px 40px}h2{font-size:15px;margin:22px 0 6px;padding-bottom:4px;border-bottom:1px solid var(--ink)}
.note{color:var(--mute);font-size:12px;margin:2px 0 8px}
table{border-collapse:collapse;width:100%;font-size:12px;table-layout:fixed}
th{background:var(--ink);color:#fff;text-align:left;padding:5px 6px;position:sticky;top:46px}
td{border-bottom:1px solid var(--rule);padding:6px;vertical-align:top;overflow-wrap:anywhere;word-break:keep-all}
tr.done td{background:#F6F6F6;color:#555}
.tag{display:inline-block;padding:0 6px;border:1px solid var(--ink);font-size:11px;white-space:nowrap}
.tag.k1{background:var(--yellow)}.tag.k2{background:var(--peach)}.tag.k3{background:#fff;border-style:dashed}
.safe{display:inline-block;margin-top:3px;font-size:11px;font-weight:700}.safe::before{content:"";display:inline-block;width:8px;height:8px;background:var(--ink);margin-right:4px}
.ctx{color:#444}mark{background:var(--yellow);color:var(--ink);padding:0 2px}tr[data-cl="현장 확인"] mark{background:var(--peach)}
.need{font-weight:600}.pg{white-space:nowrap;color:var(--mute)}
input[type=text],textarea{width:100%;font:inherit;padding:4px;border:1px solid #888;border-radius:0;min-height:28px}
.fld{display:grid;gap:4px}.fld select,.fld input{font:inherit;padding:3px;border:1px solid #888}
.warnreq{color:#a00;font-size:11px}
.vals{display:flex;gap:8px;flex-wrap:wrap;margin-top:4px}.vals .v{border:1px solid var(--ink);padding:3px 8px}.vals button{font:inherit;font-size:11px;margin-left:6px;padding:1px 6px;border:1px solid #888;background:#fff;cursor:pointer}
.hidden{display:none}
@media (max-width:900px){table,thead,tbody,tr,td,th,colgroup{display:block}thead,colgroup{display:none}td{border:0;padding:2px 0}tr{border-bottom:1px solid var(--ink);padding:8px 0}td::before{content:attr(data-h) " ";color:var(--mute);font-size:11px}}
@media print{.bar,.nopr{display:none!important}th{position:static}body{font-size:11px}tr{break-inside:avoid}h2{break-after:avoid}input[type=text],textarea{border:0;border-bottom:1px solid #888}.hidden{display:none!important}}
</style></head><body>
<header class="top"><h1>__TITLE__ 빈칸 목록</h1><div class="sub">__SUB__ · 매뉴얼 본문의 「입력 필요」·「확정 전」 표시 __TOTAL__곳을 __GROUPS__줄로 묶었다. 같은 값은 한 줄에 쪽을 모두 적었다. 이 파일은 이 컴퓨터 안에서만 쓰며 어디로도 보내지 않는다.</div></header>
<div class="bar nopr">
<label>장 <select id="fch"><option value="">전체</option>__CHOPTS__</select></label>
<label>구분 <select id="fcl"><option value="">전체</option><option>빈칸</option><option>자료끼리 다름</option><option>현장 확인</option></select></label>
<label>상태 <select id="fst"><option value="">전체</option><option value="open">남은 것만</option><option value="done">입력한 것만</option></select></label>
<label><input type="checkbox" id="fsafe"> 안전 값만</label>
<button id="save" class="pri" type="button">입력 내용 저장(파일)</button>
<button id="loadb" type="button">불러오기(파일 고르기)</button><input type="file" id="load" accept=".json,application/json" hidden><span id="fname"></span>
<button id="prt" type="button">인쇄</button>
<div class="cnt">남은 것 <span id="left">0</span> / <span id="all">0</span> · 안전 값 남은 것 <span id="sleft">0</span> / <span id="sall">0</span></div>
</div>
<main id="main"></main>
<script id="data" type="application/json">__DATA__</script>
<script>
(function(){
const D=JSON.parse(document.getElementById('data').textContent), items=D.items, st={};
const $=s=>document.querySelector(s), main=$('#main');
const esc=t=>String(t).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const mk=t=>esc(t).replace(/⟦(.*?)⟧/g,'<mark>$1</mark>');
const ROLES=D.roles, DATE=/^\d{4}-\d{2}-\d{2}$/;
function row(it,n){
  const k=it.cls==='빈칸'?'k1':(it.cls==='현장 확인'?'k2':'k3');
  let now='<div class="ctx">'+mk(it.ctx)+'</div>';
  if(it.cls==='자료끼리 다름'&&it.values.length>=2){now+='<div class="vals">'+it.values.slice(0,3).map((v,i)=>'<span class="v">'+'자료 '+'ABC'[i]+' '+esc(v)+'<button type="button" class="nopr" data-id="'+it.id+'" data-v="'+esc(v)+'">이 값으로</button></span>').join('')+'</div>';}
  const sf=it.safe?'<div class="fld nopr"><label>확인한 사람의 역할 <select data-r="'+it.id+'"><option value="">고르기</option>'+ROLES.map(r=>'<option>'+esc(r)+'</option>').join('')+'</select></label><label>확인한 날짜 <input type="text" data-d="'+it.id+'" placeholder="2026-12-30" maxlength="10" inputmode="numeric"></label><span class="warnreq" data-w="'+it.id+'">안전 값은 확인한 사람의 역할과 날짜가 있어야 원고에 반영한다</span></div>':'';
  return '<tr data-id="'+it.id+'" data-ch="'+it.ch_no+'" data-cl="'+esc(it.cls)+'" data-safe="'+(it.safe?1:0)+'"><td data-h="번호">'+n+'</td><td data-h="장·쪽">'+esc(it.chapters.join(', '))+'<div class="pg">'+(it.pages.length?'쪽 '+it.pages.join(', '):'쪽 확인 안 됨')+(it.count>1?' · '+it.count+'곳':'')+'</div></td><td data-h="항목"><b>'+esc(it.name)+'</b>'+(it.safe?'<div><span class="safe">안전 값</span></div>':'')+'</td><td data-h="지금 적힌 내용">'+now+'</td><td data-h="적을 것" class="need">'+esc(it.need||'(안내 문구 없음)')+'</td><td data-h="구분"><span class="tag '+k+'">'+esc(it.cls)+'</span></td><td data-h="확인할 사람">'+esc(it.role)+'</td><td data-h="입력"><div class="fld"><input type="text" data-v="'+it.id+'" placeholder="확인한 값">'+sf+'</div></td></tr>';
}
function table(list,start){return '<table><colgroup><col style="width:4%"><col style="width:12%"><col style="width:13%"><col style="width:27%"><col style="width:13%"><col style="width:7%"><col style="width:7%"><col style="width:17%"></colgroup><thead><tr><th>번호</th><th>장·쪽</th><th>항목</th><th>지금 적힌 내용</th><th>적을 것</th><th>구분</th><th>확인할 사람</th><th>입력</th></tr></thead><tbody>'+list.map((it,i)=>row(it,start+i)).join('')+'</tbody></table>';}
const safe=items.filter(i=>i.safe), rest=items.filter(i=>!i.safe);
main.innerHTML='<h2 id="s-safe">안전 값 ('+safe.length+'줄), 먼저 확인</h2><p class="note">틀리면 사람이 다칠 수 있는 값이다. 확인한 사람의 역할과 날짜를 함께 적어야 원고에 반영한다. 애매한 값은 안전 값으로 두었다.</p>'+table(safe,1)+'<h2>그 밖의 빈칸 ('+rest.length+'줄)</h2>'+table(rest,safe.length+1);
$('#sall').textContent=safe.length; $('#all').textContent=items.length;
function isDone(id){const s=st[id]||{};if(!s.v)return false;const it=items.find(x=>x.id===id);if(it.safe)return !!(s.r&&DATE.test(s.d||''));return true;}
function refresh(){
  let left=0,sl=0;
  document.querySelectorAll('tr[data-id]').forEach(tr=>{
    const id=tr.dataset.id,it=items.find(x=>x.id===id),d=isDone(id);
    tr.classList.toggle('done',d); if(!d){left++; if(it.safe)sl++;}
    const w=tr.querySelector('[data-w]'); if(w){const s=st[id]||{};w.classList.toggle('hidden',!(s.v&&!(s.r&&DATE.test(s.d||''))));}
    let show=true;
    if($('#fch').value&&tr.dataset.ch!==$('#fch').value)show=false;
    if($('#fcl').value&&tr.dataset.cl!==$('#fcl').value)show=false;
    if($('#fst').value==='open'&&d)show=false; if($('#fst').value==='done'&&!d)show=false;
    if($('#fsafe').checked&&tr.dataset.safe!=='1')show=false;
    tr.classList.toggle('hidden',!show);
  });
  $('#left').textContent=left; $('#sleft').textContent=sl;
}
function set(id,k,v){(st[id]=st[id]||{})[k]=v;refresh();}
main.addEventListener('input',e=>{const t=e.target;if(t.dataset.v)set(t.dataset.v,'v',t.value);if(t.dataset.d)set(t.dataset.d,'d',t.value.trim());});
main.addEventListener('change',e=>{const t=e.target;if(t.dataset.r)set(t.dataset.r,'r',t.value);});
main.addEventListener('click',e=>{const b=e.target.closest('button[data-v]');if(b){const id=b.dataset.id;const inp=document.querySelector('input[data-v="'+id+'"]');inp.value=b.dataset.v;set(id,'v',b.dataset.v);}});
['fch','fcl','fst','fsafe'].forEach(i=>$('#'+i).addEventListener('change',refresh));
$('#prt').onclick=()=>window.print();
$('#save').onclick=()=>{const out={format:'dhandy-blanks-1',docno:D.docno,version:D.version,saved:new Date().toISOString().slice(0,10),items:{}};
  for(const it of items){const s=st[it.id];if(s&&(s.v||s.r||s.d))out.items[it.id]={marker:it.marker,name:it.name,value:s.v||'',checker_role:s.r||'',checked_date:s.d||''};}
  const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(out,null,1)],{type:'application/json'}));a.download='빈칸_입력_'+(D.version||'')+'_'+out.saved+'.json';a.click();};
$('#loadb').onclick=()=>$('#load').click();
$('#load').onchange=e=>{const f=e.target.files[0];if(!f)return;$('#fname').textContent='고른 파일: '+f.name;const r=new FileReader();r.onload=()=>{try{const j=JSON.parse(r.result);if(j.format!=='dhandy-blanks-1')throw 0;
  for(const [id,s] of Object.entries(j.items||{})){if(!items.find(x=>x.id===id))continue;st[id]={v:s.value,r:s.checker_role,d:s.checked_date};
    const a=document.querySelector('input[data-v="'+id+'"]');if(a)a.value=s.value||'';const b=document.querySelector('select[data-r="'+id+'"]');if(b)b.value=s.checker_role||'';const c=document.querySelector('input[data-d="'+id+'"]');if(c)c.value=s.checked_date||'';}
  refresh();}catch(x){alert('이 목록에서 저장한 파일이 아닙니다.');}};r.readAsText(f);};
refresh();
})();
</script></body></html>
"""


def _font_css():
    """매뉴얼과 같은 글꼴(Pretendard, OFL)을 파일 안에 넣는다. 글꼴 파일이 없으면 시스템 글꼴을 쓴다."""
    import base64
    fd = pathlib.Path(__file__).resolve().parents[2] / "dhandy-docs" / "assets" / "fonts" / "pretendard"
    css = ""
    for nm, w in (("Pretendard-Regular.woff2", "400"), ("Pretendard-Bold.woff2", "600 900")):
        f = fd / nm
        if f.exists():
            css += "@font-face{font-family:'DDS Pretendard';src:url(data:font/woff2;base64," + base64.b64encode(f.read_bytes()).decode() + ") format('woff2');font-weight:" + w + ";font-style:normal}"
    return css


def render(data, meta):
    chs = {}
    for it in data["items"]:
        if it["ch_no"] not in chs:
            chs[it["ch_no"]] = it["chapters"][0]
    opts = "".join(f'<option value="{k}">{html.escape(v)}</option>' for k, v in sorted(chs.items()))
    roles = sorted({i["role"] for i in data["items"]} | {"안전 담당자", "서비스 책임자"})
    payload = dict(data, docno=meta.get("docno", ""), version=meta.get("version", ""), roles=roles)
    s = PAGE.replace("__FONT__", _font_css()).replace("__TITLE__", html.escape(meta.get("title", "")))
    s = s.replace("__SUB__", html.escape(f'{meta.get("docno","")} {meta.get("version","")} · {meta.get("date","")}'))
    s = s.replace("__TOTAL__", str(data["total"])).replace("__GROUPS__", str(data["groups"])).replace("__CHOPTS__", opts)
    s = s.replace("__DATA__", json.dumps(payload, ensure_ascii=False).replace("</", "<\\/"))
    return s


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    bd = pathlib.Path(args[0])
    meta = json.loads(pathlib.Path(args[1]).read_text(encoding="utf-8")) if len(args) > 1 else json.loads((bd / "doc_확정.json").read_text(encoding="utf-8"))
    rules = sys.argv[sys.argv.index("--rules") + 1] if "--rules" in sys.argv else None
    guide = sys.argv[sys.argv.index("--guide") + 1] if "--guide" in sys.argv else None
    data = build(bd, guide, rules)
    (bd / "blanks.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    (bd / "빈칸목록.html").write_text(render(data, meta), encoding="utf-8", newline="\n")
    print(f"빈칸 목록: 표시 {data['total']}곳(입력 필요 {data['need']}, 확정 전 {data['pend']}) → {data['groups']}줄, 안전 값 {sum(1 for i in data['items'] if i['safe'])}줄 → 빈칸목록.html")
