r"""제품 사진을 그때그때 받아 도면용 PNG로 만들고 출처를 적는다. 주소는 사람이나 작업 세션이 찾아서 준다(형번만으로 알아서 찾지 않는다).

    python -I get_photo.py <형번> <주소 또는 파일> [--dir 사진] [--maker 제조사] [--list] [--pick n] [--page 1] [--clip x0,y0,x1,y1] [--series '사진의 형번']
    python -I get_photo.py --csv 사진목록.csv [--dir 사진]        열 이름: 형번,주소,제조사,쪽,번호,시리즈 (형번 · 주소만 필수)

- 주소 · 파일은 그림(png · jpg · webp · gif), 데이터시트 PDF, 제품 페이지(html)를 받는다. PDF는 --page 쪽의 그림, 제품 페이지는 대표 그림을 후보로 뽑는다.
- --list는 저장하지 않고 후보만 <dir>/후보/에 놓는다. 눈으로 보고 --pick 번호로 고른다. 주지 않으면 1번(대표 그림 · 가장 큰 그림).
- PDF 그림이 선으로 그려져 뽑히지 않으면 --clip에 쪽 좌표(pt, 왼쪽 위가 0,0)를 준다. 그 자리를 300 dpi로 찍는다.
- 흰 여백을 잘라 <dir>/<형번>.png로 저장하고 <dir>/사진_출처.json에 형번 · 제조사 · 주소 · 받은 날 · 해시를 적는다.
- --series: 길이만 다른 같은 계열 사진을 대신 쓸 때 사진에 나온 형번을 적는다. 모양이 다른 제품에는 쓰지 않는다.
- 로그인하거나 자동 접속을 막는 사이트는 우회하지 않는다. 브라우저로 열어 저장한 파일을 넘긴다.
"""
import csv, datetime, hashlib, html, io, json, re, sys, urllib.parse, urllib.request
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
import pymupdf
from PIL import Image, ImageChops
MAX_MB, LONG, SMALL = 40, 900, 200      # 받는 크기 한도 · 저장 긴 변 px · 이보다 작으면 흐릴 수 있음
Image.MAX_IMAGE_PIXELS = 80_000_000


def safe(model):
    """형번 → 파일 이름(엔진 pbook.photo_name과 같은 규칙)."""
    return re.sub(r'[\\/:*?"<>|\s]+', '_', str(model).strip()).strip('_.')


def fetch(src):
    """주소나 파일을 읽는다. 돌려주는 값: (내용, 마지막 주소)."""
    if not re.match(r'https?://', src, re.I):
        p = Path(src)
        if not p.is_file(): raise ValueError(f'파일이 없다: {src}')
        return p.read_bytes(), p.name
    u = urllib.parse.urlsplit(src); url = urllib.parse.urlunsplit((u.scheme, u.netloc, urllib.parse.quote(u.path, safe="/%:@!$&'()*+,;=~-._"), urllib.parse.quote(u.query, safe="/%:@!$&'()*+,;=?~-._"), ''))
    q = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (compatible; get_photo)', 'Accept': 'image/png,image/jpeg,application/pdf,text/html,*/*'})
    with urllib.request.urlopen(q, timeout=30) as r:
        b = r.read(MAX_MB * 1_000_000 + 1); end = r.geturl()
    if len(b) > MAX_MB * 1_000_000: raise ValueError(f'{MAX_MB} MB를 넘는다')
    return b, end


def flat(im):
    """투명 바탕을 흰색으로."""
    im = im.convert('RGBA'); w = Image.new('RGBA', im.size, 'white'); w.alpha_composite(im); return w.convert('RGB')


def usable(im):
    """장식 · 가로로 긴 로고 · 빈 그림(투명 마스크)을 뺀다."""
    if min(im.size) < 60 or max(im.size) / min(im.size) > 4.5: return False
    lo, hi = im.convert('L').getextrema(); return hi - lo > 40


def score(im):
    """후보 순위: 크고 네모에 가까운 것, 선 그림보다 사진(중간 밝기가 많음), 흰 바탕이 있는 제품 사진 먼저."""
    g = im.convert('L'); g.thumbnail((200, 200)); h = g.histogram(); n = sum(h); mid, white = sum(h[40:226]) / n, sum(h[245:]) / n
    return min(im.size) ** 2 * (max(im.size) / min(im.size)) ** 0.5 * (0.05 + min(mid, 0.4)) * (1 if 0.05 < white < 0.97 else 0.2)


def from_pdf(b, page, clip):
    d = pymupdf.open(stream=b, filetype='pdf')
    if not 1 <= page <= len(d): raise ValueError(f'PDF는 {len(d)}쪽인데 {page}쪽을 달라고 했다')
    p = d[page - 1]
    if clip:
        x = p.get_pixmap(dpi=300, clip=pymupdf.Rect(*clip), alpha=False); return [(Image.open(io.BytesIO(x.tobytes('png'))), f'{page}쪽 {clip}')]
    out = []
    for x in {i[0]: i for i in p.get_images(full=True)}.values():
        try:
            px = pymupdf.Pixmap(d, x[0])
            if px.colorspace is None: continue      # 마스크만 있는 그림
            if px.colorspace.name not in ('DeviceRGB', 'DeviceGray'): px = pymupdf.Pixmap(pymupdf.csRGB, px)
            if x[1] and not px.alpha:
                m = pymupdf.Pixmap(d, x[1])
                if (m.width, m.height) == (px.width, px.height): px = pymupdf.Pixmap(px, m)      # 투명 마스크
            im = Image.open(io.BytesIO(px.tobytes('png'))); im.load(); im = flat(im)
        except Exception: continue
        if usable(im): out.append((im, f'{page}쪽 xref {x[0]}'))
    return sorted(out, key=lambda a: -score(a[0]))


def from_html(b, base):
    t = b.decode('utf-8', 'replace'); urls = []
    for m in re.finditer(r'<meta[^>]+>', t, re.I):
        if re.search(r'(?:property|name)\s*=\s*["\'](?:og:image|twitter:image)', m[0], re.I):
            c = re.search(r'content\s*=\s*["\']([^"\']+)', m[0], re.I); urls += [c[1]] if c else []
    urls += re.findall(r'<img[^>]+?(?:data-src|src)\s*=\s*["\']([^"\']+\.(?:png|jpe?g|webp)[^"\']*)', t, re.I)
    out = []
    for u in list(dict.fromkeys(urllib.parse.urljoin(base, html.unescape(u)) for u in urls))[:12]:
        try: im = Image.open(io.BytesIO(fetch(u)[0])); im.load()
        except Exception: continue
        if usable(im): out.append((im, u))
    return out


def candidates(src, page=1, clip=None):
    b, end = fetch(src)
    if b[:1024].lstrip().startswith(b'%PDF'): return from_pdf(b, page, clip), b
    try: im = Image.open(io.BytesIO(b)); im.load(); return [(im, end)], b
    except Exception: pass
    if b'<html' in b[:4000].lower() or b'<!doctype' in b[:200].lower():
        if not re.match(r'https?://', src, re.I): raise ValueError('저장한 웹 페이지 파일은 읽지 않는다. 그림을 따로 저장해 준다')
        return from_html(b, end), b
    raise ValueError('그림 · PDF · 웹 페이지가 아니다')


def tidy(im):
    """투명 바탕 → 흰색, 흰 여백 자르기, 긴 변 LONG px 이하."""
    im = flat(im)
    box = ImageChops.difference(im, Image.new('RGB', im.size, 'white')).convert('L').point(lambda v: 255 if v > 12 else 0).getbbox()
    if not box: raise ValueError('빈 그림(모두 흰색)')
    m = max(2, max(im.size) // 100); im = im.crop((max(0, box[0] - m), max(0, box[1] - m), min(im.width, box[2] + m), min(im.height, box[3] + m)))
    if max(im.size) > LONG: im.thumbnail((LONG, LONG), Image.LANCZOS)
    return im


def get(model, src, folder='사진', maker='', page=1, pick=1, clip=None, series='', only_list=False):
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=True); cs, raw = candidates(src, page, clip)
    if not cs: raise ValueError('쓸 만한 그림이 없다. PDF면 --page나 --clip, 웹 페이지면 그림 주소를 직접 준다')
    if only_list:
        (folder / '후보').mkdir(exist_ok=True)
        for i, (im, w) in enumerate(cs, 1): f = folder / '후보' / f'{safe(model)}_{i}.png'; tidy(im).save(f); print(f'{i}: {im.size[0]} × {im.size[1]} px · {w} → {f}')
        return 0
    if not 1 <= pick <= len(cs): raise ValueError(f'후보는 {len(cs)}개다')
    im, where = cs[pick - 1]; im = tidy(im); f = folder / f'{safe(model)}.png'; im.save(f, optimize=True)
    log = folder / '사진_출처.json'; L = json.loads(log.read_text(encoding='utf-8')) if log.is_file() else []
    L = [r for r in L if r['파일'] != f.name] + [{'파일': f.name, '형번': model, '제조사': maker, '구분': f'같은 계열({series})' if series else '형번 일치', '출처': src if re.match('https?://', src, re.I) else f'받은 파일 {Path(src).name}', '위치': where if where != src else '', 'px': list(im.size), '받은 날': datetime.date.today().isoformat(), '원본 sha256': hashlib.sha256(raw).hexdigest(), 'sha256': hashlib.sha256(f.read_bytes()).hexdigest()}]
    log.write_text(json.dumps(L, ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'{model} → {f} · {im.size[0]} × {im.size[1]} px · 후보 {len(cs)}개 중 {pick}번' + (' · 작아서 흐릴 수 있다' if max(im.size) < SMALL else '')); return 0


def main(a):
    o = {k: a[a.index(k) + 1] for k in ('--dir', '--maker', '--pick', '--page', '--clip', '--series', '--csv') if k in a}
    folder = o.get('--dir', '사진')
    if '--csv' in o:
        bad = 0
        if not Path(o['--csv']).is_file(): print(f"목록 파일이 없다: {o['--csv']}"); return 1
        for r in csv.DictReader(io.StringIO(Path(o['--csv']).read_text(encoding='utf-8-sig'))):
            if not (r.get('형번') and r.get('주소')): continue
            try: get(r['형번'], r['주소'], folder, r.get('제조사') or '', int(r.get('쪽') or 1), int(r.get('번호') or 1), None, r.get('시리즈') or '')
            except Exception as e: bad += 1; print(f"못 받음 {r['형번']}: {e}")
        return 1 if bad else 0
    pos = [v for i, v in enumerate(a) if not v.startswith('--') and (i == 0 or a[i - 1] not in o)]
    if len(pos) != 2: sys.exit(__doc__)
    try: return get(pos[0], pos[1], folder, o.get('--maker', ''), int(o.get('--page', 1)), int(o.get('--pick', 1)), [float(v) for v in o['--clip'].split(',')] if '--clip' in o else None, o.get('--series', ''), '--list' in a)
    except Exception as e: print(f'못 받음 {pos[0]}: {e}'); return 1


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
