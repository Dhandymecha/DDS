# PDF 쪽 넘김 검사: 제목·표 캡션·그림 캡션이 쪽 끝이나 쪽 첫머리에 홀로 남는지, 표 머리행만 남는지, 빈 쪽·거의 빈 쪽,
# 본문이 여백·머리말·바닥글을 침범하거나 종이 밖으로 잘리는지 본다. HTML에서 뽑은 PDF와 Word PDF 둘 다 쓸 수 있다.
# 사용: python -I check_pagebreak.py <문서.pdf> [--json 결과.json] [--shots 폴더]   (PyMuPDF 필요)
# 종료 코드: 실패가 있으면 1. '주의'는 눈으로 볼 쪽을 알려 주는 것이라 실패로 세지 않는다.
import sys, re, json, pathlib
import pymupdf
try: pymupdf.no_recommend_layout()      # 버전에 따라 없을 수 있다
except AttributeError: pass

sys.stdout.reconfigure(encoding="utf-8")
args = sys.argv[1:]
def opt(n): return args[args.index(n) + 1] if n in args else None
with open(args[0], "rb") as f:
    d = pymupdf.open(stream=f.read(), filetype="pdf")
MM = 72 / 25.4
TOP, BOT, SIDE = 25 * MM, 25 * MM, 10 * MM      # 본문 영역(Word 기준본·@page와 같은 쪽 여백)
CAP_T, CAP_F = re.compile(r"^표 \d+\. "), re.compile(r"^그림 \d+\. ")
HEAD = (11.8, 13.6, 15.6)                        # 소제목 12 · 절 14 · 장 16 pt Bold

def lines_of(p):
    out = []
    for b in p.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            t = "".join(s["text"] for s in l["spans"]).strip()
            if not t: continue
            s = max(l["spans"], key=lambda s: len(s["text"]))
            bold = "bold" in s["font"].lower() or bool(s["flags"] & 16)
            out.append({"t": t, "y0": l["bbox"][1], "y1": l["bbox"][3], "x0": l["bbox"][0], "x1": l["bbox"][2], "size": s["size"], "bold": bold})
    return out

def is_heading(l): return l["bold"] and l["size"] >= HEAD[0] and not CAP_T.match(l["t"]) and not CAP_F.match(l["t"])

def tail_text(ls, last):
    """두 줄로 접힌 제목도 한 덩어리로(같은 크기 굵은 줄이 이어진 만큼)"""
    s = [l for l in ls if l["bold"] and abs(l["size"] - last["size"]) < .2 and last["y1"] - l["y0"] < 3.2 * last["size"]]
    return " ".join(l["t"] for l in sorted(s, key=lambda l: (round(l["y0"]), l["x0"])))

fails, warns = [], []
pages = []
for n, p in enumerate(d, 1):
    h, w = p.rect.height, p.rect.width
    ls = [l for l in lines_of(p) if TOP - 3 <= l["y0"] and l["y1"] <= h - BOT + 6]      # 머리말·바닥글 제외
    ls.sort(key=lambda l: (round(l["y0"]), l["x0"]))
    imgs = [i["bbox"] for i in p.get_image_info()]
    imgs = [b for b in imgs if b[3] > TOP and b[1] < h - BOT and (b[2] - b[0]) > 20]
    draws = [q["rect"] for q in p.get_drawings()]
    tabs = [t for t in p.find_tables().tables] if n > 1 else []
    tx = [t.extract() for t in tabs]                 # 표 글은 이 쪽을 읽는 동안 바로 뽑아 둔다(나중에 뽑으면 다른 쪽의 글이 섞여 나오는 때가 있다)
    ylow = max([l["y1"] for l in ls] + [b[3] for b in imgs if b[3] < h - BOT + 6] + [0])
    pages.append({"n": n, "ls": ls, "imgs": imgs, "tabs": tabs, "tx": tx, "ylow": ylow, "h": h, "w": w, "draws": draws})

body = [q for q in pages if q["n"] > 1]
for i, q in enumerate(body):
    n, ls, imgs, h, w = q["n"], q["ls"], q["imgs"], q["h"], q["w"]
    limit = h - BOT
    nxt = body[i + 1] if i + 1 < len(body) else None
    if not ls and not imgs:
        fails.append((n, "빈 쪽")); continue
    last = max(ls, key=lambda l: (l["y1"], l["x0"])) if ls else None
    first = min(ls, key=lambda l: (l["y0"], l["x0"])) if ls else None
    below_img = last and any(b[1] > last["y0"] for b in imgs)
    if last and not below_img and nxt:
        if is_heading(last): fails.append((n, f"제목이 쪽 끝에 홀로 남음: {last['t'][:40]}", tail_text(ls, last)))
        if CAP_T.match(last["t"]): fails.append((n, f"표 제목이 쪽 끝에 홀로 남음: {last['t'][:40]}", last["t"]))
    if first and CAP_F.match(first["t"]) and not any(b[3] <= first["y0"] + 4 for b in imgs):
        fails.append((n, f"그림과 캡션이 다른 쪽으로 갈라짐: {first['t'][:40]}"))
    # 표: 쪽 끝에 머리행만 있거나, 다음 쪽 첫머리에 한 행만 넘어간 경우
    for t in q["tabs"]:
        y1 = t.bbox[3]
        if nxt and y1 > limit - 60 and len(t.rows) == 1 and t.bbox[3] - t.bbox[1] < 40 and all(l["y1"] <= y1 + 6 for l in ls):
            fails.append((n, "표 머리행만 쪽 끝에 남음"))
    # 다음 쪽으로 이어진 표: 행이 갈라졌거나, 머리행 + 한 행뿐
    if nxt and q["tabs"] and nxt["tabs"]:
        a, b = q["tabs"][-1], nxt["tabs"][0]
        ea, eb = q["tx"][-1], nxt["tx"][0]
        # 표 바깥선 때문에 쪽 글 전체가 든 가짜 열이 앞에 잡히는 때가 있어 짧은 머리글 열만 본다
        hk = lambda row: {i: c for i, c in enumerate(row) if c and c.strip() and len(c) <= 40}
        ha, hb = hk(ea[0]), hk(eb[0])
        same = bool(ha) and ha == hb
        # 다음 쪽 첫 표 위나 안에 새 표 제목(「표 N.」)이 있으면 서로 다른 표다. 머리행이 같아도 이어진 표로 보지 않는다
        if any(CAP_T.match(l["t"]) and b.bbox[1] - 14 <= l["y0"] <= b.bbox[3] for l in nxt["ls"]):
            same = False
        if b.bbox[1] < TOP + 12 and len(eb) > 1 and same:
            # 거의 늘 채워진 앞쪽 열(ID 열 따위)이 이음매 행에서만 비면 행이 갈라진 것이다
            cell = lambda row, k: (row[k] or "").strip() if k < len(row) else ""
            rest = ea[1:-1] + eb[2:]
            for k in list(ha)[:3]:
                if len(rest) < 2 or sum(bool(cell(r, k)) for r in rest) < .8 * len(rest): continue
                for row, pg_ in ((eb[1], nxt["n"]), (ea[-1], n)):
                    if len(ea) > 1 and not cell(row, k) and any(cell(row, x) for x in range(len(row))):
                        key = " ".join((cell(ea[-1], k) or cell(eb[1], k)).split())       # 갈라진 행의 ID(print_pdf.py가 그 행이나 표를 넘긴다)
                        fails.append((pg_, f"표 행이 두 쪽으로 갈라짐: {" ".join(next(c for c in row if c and c.strip()).split())[:30]}", None, {"row": key})); break
                else: continue
                break
        if a.bbox[3] > limit - 45 and b.bbox[1] < TOP + 12 and len(b.rows) == 2 and same:
            warns.append((nxt["n"], "이어진 표가 머리행과 한 행뿐"))
    # 본문이 여백 밖으로 나가거나 겹침
    for l in ls:
        if l["x0"] < SIDE - 3 or l["x1"] > w - SIDE + 3:
            fails.append((n, f"글이 좌우 여백 밖으로 나감: {l['t'][:30]}")); break
    for b in imgs:
        if b[0] < SIDE - 3 or b[2] > w - SIDE + 3 or b[3] > h - BOT + 8:
            fails.append((n, "그림이 본문 영역 밖으로 나가 잘리거나 겹침")); break
    raw = lines_of(d[n - 1])
    for l in raw:
        if l["x1"] > w + 1 or l["y1"] > h + 1:
            fails.append((n, f"글이 종이 밖으로 나감: {l['t'][:30]}")); break
    # 쪽 아래가 많이 빈 쪽: 다음 쪽이 새 장(16 pt 제목)으로 시작하면 정상
    if nxt and nxt["ls"]:
        f2 = min(nxt["ls"], key=lambda l: (l["y0"], l["x0"]))
        new_ch = is_heading(f2) and f2["size"] >= HEAD[2] and f2["y0"] < TOP + 40
        blank = (limit - q["ylow"]) / (limit - TOP)
        if blank > .45 and not new_ch:
            fig = f2["t"] if CAP_F.match(f2["t"]) else None      # 그림이 밀린 쪽이면 남은 높이(mm)를 함께 준다(print_pdf.py가 그림을 맞춘다)
            warns.append((n, f"쪽 아래 {blank * 100:.0f} % 빔(다음 쪽 첫 줄: {f2['t'][:30]})", None, [fig, round((limit - q["ylow"]) / MM, 1)] if fig else None))
    # 마지막 쪽이 아닌데 한두 줄만 있는 쪽
    if ls and len(ls) <= 2 and not imgs and nxt:
        warns.append((n, f"줄 {len(ls)}개만 있는 쪽: {ls[0]['t'][:40]}", ls[0]["t"]))
    # 쪽 첫머리에 문단 마지막 한 줄(홀로 남은 줄)은 글꼴·간격으로 확실히 가를 수 없어 여기서는 보지 않는다(CSS orphans·widows로 막는다)

if opt("--shots"):
    out = pathlib.Path(opt("--shots")); out.mkdir(parents=True, exist_ok=True)
    for n in sorted({x[0] for x in fails + warns}):
        d[n - 1].get_pixmap(dpi=60).save(str(out / f"p{n:03d}.png"))
if opt("--json"):
    pathlib.Path(opt("--json")).write_text(json.dumps({"pages": len(d), "fail": fails, "warn": warns}, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"쪽 넘김 검사 {args[0]}: {len(d)}쪽, 실패 {len(fails)}, 주의 {len(warns)}")
for n, m, *_ in fails: print(f"  실패 {n}쪽 {m}")
for n, m, *_ in warns: print(f"  주의 {n}쪽 {m}")
sys.exit(1 if fails else 0)
