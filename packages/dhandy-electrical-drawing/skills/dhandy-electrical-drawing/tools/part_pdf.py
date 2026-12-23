r"""고친 쪽만 PDF로 뽑아 검사한다. 전체 HTML에서 고른 쪽과 그 쪽이 쓰는 사진만 남겨 Edge에 넘긴다.
python part_pdf.py <도면.html> <출력.pdf> 325,326,1025 또는 325-327,334
쪽 번호는 도면 PAGE 칸 번호. 쪽 사이 링크는 끊긴다. 정식 판정에는 쓰지 않고 수정 확인용으로만 쓴다."""
import re, subprocess, sys, tempfile, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'engine'))
import make_pdf


def wait_pdf(p, limit=600):
    """Edge 157부터 헤드리스 인쇄가 파일을 다 쓰기 전에 돌아올 수 있다. 파일이 생기고 크기가 1.5초 동안 그대로이며 끝이 %%EOF일 때까지 기다린다."""
    import time
    p = Path(p); t0 = time.time(); last = -1; still = 0
    while time.time() - t0 < limit:
        n = p.stat().st_size if p.exists() else -1
        if n > 0 and n == last:
            still += 1
            if still >= 3:
                with open(p, 'rb') as f:
                    f.seek(max(0, n - 1024)); tail = f.read()
                if b'%%EOF' in tail: return p
        else: still = 0
        last = n; time.sleep(0.5)
    raise FileNotFoundError(f'Edge PDF 출력이 {limit}초 안에 끝나지 않음: {p}')


def want(arg):
    out = set()
    for a in arg.split(','):
        lo, _, hi = a.partition('-')
        out |= set(range(int(lo), int(hi or lo) + 1))
    return out


def main(html, pdf, arg):
    t0 = time.time(); ws = want(arg); s = Path(html).read_text(encoding='utf-8')
    i = s.index('<section class="pg">'); head = s[:i]; body = s[i:]
    secs = re.findall(r'<section class="pg">.*?</section>', body, re.S); keep = []
    for x in secs:
        m = re.search(r'>PAGE</text>.*?>(\d+)</text>', x, re.S)
        if m and int(m.group(1)) in ws: keep.append(x)
    used = set(re.findall(r'#(ph-[^"\s]+)"', ''.join(keep)))
    head = re.sub(r'<symbol id="(ph-[^"]+)".*?</symbol>', lambda m: m.group(0) if m.group(1) in used else '', head, flags=re.S)
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / 'part.html'; f.write_text(head + '\n'.join(keep) + '</body></html>', encoding='utf-8')
        subprocess.run([str(make_pdf.find_edge()), '--headless=new', '--disable-gpu', f'--user-data-dir={Path(d) / "edge"}', '--no-pdf-header-footer', f'--print-to-pdf={Path(pdf).resolve()}', f.as_uri()],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=300)
        wait_pdf(Path(pdf).resolve())
    print(f'쪽 {len(keep)} / 찾는 쪽 {len(ws)} · 사진 {len(used)} · {time.time() - t0:.0f} s')


if __name__ == '__main__': main(*sys.argv[1:4])
