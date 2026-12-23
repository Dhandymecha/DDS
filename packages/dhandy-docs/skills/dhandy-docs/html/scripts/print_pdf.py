# HTML → A4 PDF. 표지는 CSS @page cover(margin 0)로 풀 블리드, 본문 쪽은 위·아래 25 mm, 좌우 10 mm 여백.
#   1) 한 번 뽑아 쪽 끝에 홀로 남은 제목·표 제목이 있으면 그 앞에 쪽 나눔(class pb)을 넣는다
#   2) 장·절이 몇 쪽인지 읽어 목차 쪽 번호를 채우고, 번호가 안 바뀔 때까지 다시 뽑는다(쪽 나눔·쪽 번호는 HTML 파일에도 저장)
#   3) 표지 풀 블리드 검사 + 쪽 넘김 검사(qa/check_cover.py, qa/check_pagebreak.py)
# 사용: python -I print_pdf.py <문서.html> [결과.pdf] [--no-check]
# 크롬 계열이 필요하다: Playwright(python -m playwright install chromium)가 있으면 그것을, 없으면 Edge 헤드리스를 쓴다.
import sys, os, re, json, subprocess, tempfile, shutil, pathlib

sys.stdout.reconfigure(encoding="utf-8")
args = [a for a in sys.argv[1:] if not a.startswith("--")]
html = pathlib.Path(args[0]).resolve()
pdf = pathlib.Path(args[1]).resolve() if len(args) > 1 else html.with_suffix(".pdf")
ROOT = pathlib.Path(__file__).resolve().parents[2]

def by_edge():
    cands = [os.path.expandvars(r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"),
             os.path.expandvars(r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"),
             os.path.expandvars(r"%ProgramFiles%\Google\Chrome\Application\chrome.exe")]
    edge = next((c for c in cands if os.path.exists(c)), None)
    if not edge: sys.exit("Playwright도 Edge·Chrome도 없다")
    tmp = tempfile.mkdtemp(prefix="edge_pdf_")
    try:
        subprocess.run([edge, "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={tmp}",
                        "--no-pdf-header-footer", f"--print-to-pdf={pdf}", html.as_uri()],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180)
    except subprocess.TimeoutExpired:
        pass
    shutil.rmtree(tmp, ignore_errors=True)
    if not pdf.exists(): sys.exit(f"PDF가 만들어지지 않았다(Playwright 설치 권장): {pdf}")
    print("주의: Edge 명령줄로 뽑아 목차 쪽 번호와 넘침 검사를 건너뜀")

def targets():
    """PDF 안 이름표(id → 쪽). 크롬은 내부 링크가 가리키는 id를 이름표로 남긴다."""
    import pymupdf
    d = pymupdf.open(stream=pdf.read_bytes(), filetype="pdf")
    return {k: v["page"] + 1 for k, v in d.resolve_names().items()}, len(d)

pdf.unlink(missing_ok=True)
try:
    from playwright.sync_api import sync_playwright
    pw = True
except ImportError:
    pw = False
if not pw:
    by_edge()
else:
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1000, "height": 1400})
        pg.goto(html.as_uri(), wait_until="load", timeout=120000)
        broken = pg.evaluate("""async () => {
            await document.fonts.ready;
            const images = [...document.images];
            await Promise.allSettled(images.map(img => img.decode()));
            return images.filter(img => !img.naturalWidth).map(img => img.alt || '(설명 없음)');
        }""")
        if broken:
            sys.exit("그림을 열 수 없습니다: " + ", ".join(broken))
        # 종이 폭(190 mm)에서 넘치는 표·글이 있는지
        pg.emulate_media(media="print"); pg.set_viewport_size({"width": 718, "height": 1000})
        over = pg.evaluate(r"""() => [...document.querySelectorAll('.chapter table, .chapter pre, .chapter img, .chapter .flow-step')]
            .filter(e => e.getBoundingClientRect().right > document.querySelector('.document').getBoundingClientRect().right + 1 || [...e.querySelectorAll('td.nowrap, th.nowrap')].some(c => c.scrollWidth > c.clientWidth + 1))
            .map(e => (e.closest('.chapter').id + ' ' + e.tagName + ' ' + (e.innerText || e.alt || '').slice(0, 30).replace(/\s+/g, ' ')))""")
        for o in over: print("  넘침", o)
        def out():
            pg.pdf(path=str(pdf), prefer_css_page_size=True, print_background=True, outline=True, tagged=True)
        out()
        # 홀로 남은 제목 앞에 쪽 나눔. 한 번에 앞쪽 것 하나씩(뒤는 앞이 밀리면 달라진다)
        breaks = []          # 장 안 제목·표 제목의 순번
        tmpj = pathlib.Path(tempfile.mkdtemp(prefix="pb_")) / "r.json"
        def check():
            subprocess.run([sys.executable, "-I", str(ROOT / "qa" / "check_pagebreak.py"), str(pdf), "--json", str(tmpj)],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return json.loads(tmpj.read_text(encoding="utf-8"))
        # 갈라진 표 행: 첫 행이면 표 제목(과 앞 제목)째, 아니면 그 행을 다음 쪽으로 넘긴다
        row_pb = []
        for _ in range(20):
            rows = [f[3]["row"] for f in check()["fail"] if len(f) > 3 and f[3] and f[3].get("row")]
            if not rows: break
            got = pg.evaluate(r"""key => { const n = s => s.replace(/\s+/g, ''), k = n(key);
                const tr = [...document.querySelectorAll('.chapter tbody tr')].find(r => r.cells.length && n(r.cells[0].textContent) === k && !r.classList.contains('pb'));
                if (!tr) return null;
                const first = tr === tr.parentElement.querySelector('tr');
                if (first) { let e = tr.closest('.table-wrap'); const cap = e.previousElementSibling; if (cap && cap.classList.contains('cap-t')) e = cap;
                    while (e.previousElementSibling && /^H[34]$/.test(e.previousElementSibling.tagName)) e = e.previousElementSibling;
                    if (e.classList.contains('table-wrap')) return null;
                    e.classList.add('pb');
                    return ['head', [...document.querySelectorAll('.chapter h3, .chapter h4, .chapter .cap-t')].indexOf(e), e.textContent]; }
                tr.classList.add('pb'); return ['row', [...document.querySelectorAll('.chapter tbody tr')].indexOf(tr), tr.textContent]; }""", rows[0])
            if not got: break
            if got[0] == 'head': breaks.append(got[1])
            else: row_pb.append(got[1])
            print("  행 갈라짐 보정:", got[2].strip()[:40]); out()
        for _ in range(30):
            alone = [f[2] for f in check()["fail"] if len(f) > 2 and f[2]]
            if not alone: break
            got = pg.evaluate(r"""txt => {
                const n = s => s.replace(/\s+/g, ''), all = [...document.querySelectorAll('.chapter h3, .chapter h4, .chapter .cap-t')];
                let i = all.findIndex(e => !e.classList.contains('pb') && n(e.textContent) === n(txt));
                if (i < 0) return null;
                let e = all[i];      // 바로 앞도 제목이면 함께 넘긴다
                while (e.previousElementSibling && /^H[34]$/.test(e.previousElementSibling.tagName)) e = e.previousElementSibling;
                e.classList.add('pb');
                return [all.indexOf(e), e.textContent]; }""", alone[0])
            if not got: break
            breaks.append(got[0]); print("  쪽 나눔 넣음:", got[1][:50]); out()
        # 그림이 남은 자리보다 조금 커서 밀린 쪽: 원래 높이의 80 % 이상으로 들어가면 줄여 넣는다(그보다 작으면 글자가 작아져 그대로 둔다)
        fits, tried = {}, set()
        r0 = check()
        for _ in range(6):
            cand = [w[3] for w in r0["warn"] if len(w) > 3 and w[3] and w[3][0] not in tried]
            if not cand: break
            got = pg.evaluate(r"""cs => { const n = s => s.replace(/\s+/g, ''), done = [], ch = new Set();
                for (const [cap, free] of cs) {
                    const f = [...document.querySelectorAll('.chapter figure')].find(f => n(f.querySelector('figcaption').textContent).startsWith(n(cap)));
                    if (!f) continue;
                    const c = f.closest('.chapter'); if (ch.has(c)) continue;      // 한 장에서 한 번에 하나씩
                    ch.add(c);
                    const img = f.querySelector('img'), now = img.getBoundingClientRect().height / 96 * 25.4, want = free - 13;
                    const all = [...document.querySelectorAll('.chapter figure img')];
                    if (want < now && want >= now * .8) { img.style.maxHeight = want.toFixed(1) + 'mm'; done.push([cap, all.indexOf(img), want]); }
                    else done.push([cap, -1, 0]);
                } return done; }""", cand)
            if not got: break
            tried |= {g[0] for g in got}
            if not any(g[1] >= 0 for g in got): continue
            out(); r1 = check()
            left = [w[3][0] for w in r1["warn"] if len(w) > 3 and w[3]]
            for cap, i, mm in got:
                if i < 0: continue
                if cap in left or len(r1["fail"]) > len(r0["fail"]):
                    pg.evaluate("i => [...document.querySelectorAll('.chapter figure img')][i].style.maxHeight = ''", i)
                else:
                    fits[i] = mm; print(f"  그림 맞춤: {cap[:40]} 높이 {mm:.0f} mm")
            out(); r0 = check()
        # 한두 줄만 넘어간 쪽: 그 장을 조금 당긴다(tight). 그래도 남으면 되돌린다
        def few():
            r = check()
            return len(r["fail"]), [w[2] for w in r["warn"] if len(w) > 2 and w[2]]
        nf, fw = few(); tight, seen = [], set()
        for txt in list(fw):
            cid = pg.evaluate(r"""t => { const n = s => s.replace(/\s+/g, '');
                const c = [...document.querySelectorAll('.chapter')].find(c => n(c.textContent).includes(n(t))); if (!c) return null;
                c.classList.add('tight'); return c.id; }""", txt)
            if not cid or cid in seen: continue
            seen.add(cid); out()
            f2, w2 = few()
            if f2 <= nf and txt not in w2: tight.append(cid); print("  장 당김(tight):", cid)
            else: pg.evaluate("id => document.getElementById(id).classList.remove('tight')", cid); out()
        shutil.rmtree(tmpj.parent, ignore_errors=True)
        prev, rounds = None, 0
        while rounds < 4:
            names, n = targets()
            if names == prev: break
            pg.evaluate("m => document.querySelectorAll('.toc-pg').forEach(e => { e.textContent = m[e.dataset.for] || '' })", names)
            out(); prev, rounds = names, rounds + 1
        names, n = targets()
        missing = pg.evaluate("() => [...document.querySelectorAll('.toc-pg')].filter(e => !e.textContent).map(e => e.dataset.for)")
        if names != prev: print("주의: 쪽 번호가 안정되지 않았다")
        if missing: print("주의: 목차 쪽 번호 없음", missing[:5])
        b.close()
    # 채운 쪽 번호를 HTML에도 남긴다(브라우저에서 직접 인쇄해도 보이게)
    src = html.read_text(encoding="utf-8")
    new = re.sub(r'(<em class="toc-pg" data-for="([^"]+)">)[^<]*(</em>)', lambda m: m.group(1) + str(names.get(m.group(2), "")) + m.group(3), src)
    cut = new.find('<section class="chapter"')
    k = iter(range(10 ** 6))
    def add_pb(m):
        if next(k) not in breaks: return m.group(0)
        return m.group(0).replace('class="', 'class="pb ', 1) if 'class="' in m.group(0) else m.group(0).replace(m.group(1), m.group(1) + ' class="pb"', 1)
    new = new[:cut] + re.sub(r'(<h3|<h4|<div(?= class="cap-t))\b[^>]*>', add_pb, new[cut:])
    gi = iter(range(10 ** 6))
    def add_fit(m):
        i = next(gi)
        return m.group(0) + (f' style="max-height:{fits[i]:.1f}mm"' if i in fits else "")
    cut = new.find('<section class="chapter"')
    new = new[:cut] + re.sub(r'<figure[^>]*><img', add_fit, new[cut:])
    rc_ = iter(range(10 ** 6))
    def add_row(m):
        return re.sub(r'<tr>', lambda x: '<tr class="pb">' if next(rc_) in row_pb else x.group(0), m.group(0))
    cut = new.find('<section class="chapter"')
    new = new[:cut] + re.sub(r'<tbody>.*?</tbody>', add_row, new[cut:], flags=re.S)
    for cid in tight: new = new.replace(f'<section class="chapter" id="{cid}"', f'<section class="chapter tight" id="{cid}"', 1)
    if new != src: html.write_text(new, encoding="utf-8", newline="\n")
print("pdf:", pdf)
if "--no-check" in sys.argv: sys.exit(0)
rc = 0
for chk in ("check_cover.py", "check_pagebreak.py"):
    rc |= subprocess.run([sys.executable, "-I", str(ROOT / "qa" / chk), str(pdf)]).returncode
sys.exit(rc)
