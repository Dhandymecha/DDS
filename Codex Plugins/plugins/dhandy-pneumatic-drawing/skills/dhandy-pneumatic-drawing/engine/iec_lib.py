"""단디메카 도면 HTML/SVG 그리기 라이브러리(전장도면 스킬과 같은 엔진). 공압 기호는 pdraw.py, 쪽 짜기는 pbook.py.

- IEC 60617 기준 기호를 <symbol>로 한 번 정의하고 <use>로 재사용한다.
- 기호마다 단자(앵커) 위치를 둔다. 배치 함수는 실제 단자 좌표를 돌려준다.
- 쪽 연결(상호참조)은 Book이 모아 두었다가 양 끝이 모두 있으면 녹색 주소 + 클릭 링크로 묶는다.
  상대가 없으면 회색 계획 주소로 남기고 미연결 목록에 올린다.
- 형식 기준: EPLAN 출력 도면을 A3로 환산한 값. 좌표 단위는 pt (A3 = 1190.55 × 841.89).
"""
import base64, html, mimetypes, re
from pathlib import Path

W, H = 1190.55, 841.89
F_TAG, F_DET, F_WIRE, F_COL = 8, 7, 7, 7   # 태그·상세·선번·열 번호
DISPLAY_ID = None   # 쪽 글자의 기기 태그 표시 변환
_DEVICE_NAME = re.compile(r'^(?:\+\+[A-Z0-9]+)?(?:\+[A-Z0-9]+)?[-+][A-Z][A-Za-z0-9.~·+\-]*(?: ?[·~] ?[-+]?[A-Z][A-Za-z0-9.\-]*)*(?: 투광기| 수광기)?$')
F_MIN = 7                                   # 최소 글자 (A3 출력 가독성). keep=True인 고정 칸 글자만 예외
LW, LW_SYM = 0.708, 0.6                                 # 도체, 기호 선
GREEN, GREY, RED = '#7CA552', '#505050', '#E30613'   # 보조 글자는 진한 회색
SAFE_PREFIX = set()   # 안전 카드 채널 접두(예 '9.01') → X·Y 대신 SX·SY
TOP_SHIFT, CONTENT_SCALE = 14, 0.985   # 위 여백: 도곽 안 내용을 내려 그린다
# 그래픽 색. 실제 피복색은 선 옆 글자로 따로 적는다.
# 선 색: AC 상별 실제 선색(흰 바탕 대비 조정), DC P 빨강·N 진청
NET = {'L': ('#000000', None), 'L1': ('#9C4A00', None), 'L2': ('#000000', None), 'L3': ('#6B6B6B', None),
       'N': ('#008080', '5.6 5.6'), 'PE': ('#00B000', '8.48 1.02 0.68 1.02'),
       'P': ('#E00000', None), 'M': ('#0A2A9C', None), 'S': ('#A000A0', None)}
COL_W = (W - 3) / 10


def text_len(s, size):
    """글자 폭 어림값(pt): 한글·전각 1 em, 그 밖 0.6 em."""
    return sum(size * (1.0 if ord(c) > 0x2E80 else 0.6) for c in (s or ''))
TITLE_Y = 811.0


LOGO_DIR = Path(__file__).resolve().parent / 'logos'   # 제조사 로고 자리(상표라 이 스킬에는 넣지 않았다). '제조사 이름.svg'로 두면 logo()가 쓴다
_MAKER_LOGO = {}


def logo_of(maker):
    """제조사 이름 → (data URI, 가로/세로 비). logos/{이름}.svg가 없으면 None(글자로 쓴다)."""
    f = LOGO_DIR / f'{str(maker).strip()}.svg'
    if not f.is_file(): return None
    if maker not in _MAKER_LOGO:
        src = f.read_text(encoding='utf-8'); m = re.search(r'viewBox="\s*([-\d.]+)[\s,]+([-\d.]+)[\s,]+([\d.]+)[\s,]+([\d.]+)', src)
        if m: ar = float(m.group(3)) / float(m.group(4))
        else:
            w_, h_ = (float(re.search(rf'<svg[^>]*?\s{k}="([\d.]+)', src, re.S).group(1)) for k in ('width', 'height')); ar = w_ / h_
        _MAKER_LOGO[maker] = ('data:image/svg+xml;base64,' + base64.b64encode(src.encode('utf-8')).decode('ascii'), ar)
    return _MAKER_LOGO[maker]


NOTES = []   # 도면에 쓰지 않을 글 후보 (쪽, 까닭, 글). 엔진은 글을 지우거나 고치지 않고 적어만 둔다. finish()가 글_점검.json으로 쓴다
_NOTE_RULES = (
    ('결정 경위 · 사람', re.compile(r'관리자|담당자 확인|사용자 (?:결정|지시|요청)|에서 변경|로 변경|결정:')),
    ('날짜', re.compile(r'(?<![\w/.\-])(?!(?:5/[23]|4/[23]|3/[25]|2/2)(?!\d))(?:20\d\d[-.]\d{1,2}[-.]\d{1,2}|(?:1[0-2]|0?[1-9])/(?:3[01]|[12]\d|0?[1-9]))(?![\w/])')),
    ('문서 · 파일 인용', re.compile(r'근거\s*:|출처\s*:|\.(?:md|xlsx|json|pdf|dwg)\b|매뉴얼 .*쪽|데이터시트')),
    ('옛 설계', re.compile(r'\(옛 |삭제\)|삭제$')),
    ('설명 문장', re.compile(r'(?:다|요|음)\.$|한다$|이다$|된다$|범례|축척')))


def note_check(no, s):
    for why, r in _NOTE_RULES:
        if r.search(s): NOTES.append((no, why, s)); return


def esc(s):
    return html.escape(str(s))


_ALIAS = re.compile(r'^((?:P24E|P48E|M00E)\d{2,3}|\d{3}[LN]\d?)\.\d+$')


def pot(s):
    """전위명 뒤 구멍 별칭(.n)을 뗀다: 선번은 전위명만 쓰고 단자 위치는 단자 번호 칸에만 둔다 (한 선은 양 끝이 같은 선번)."""
    m = _ALIAS.match((s or '').strip()); return m.group(1) if m else s


# ---------------------------------------------------------------- IEC 기호 정의
# 각 기호: (SVG 내용, {단자 이름: (dx, dy)}). 원점은 기호의 기준점.
SYMBOLS = {
    # 03-02-02 단자(접속점)
    'terminal': ('<circle r="2.8" fill="#fff" stroke="#000" stroke-width="0.6"/>', {'c': (0, 0)}),
    # 07-13-05 차단기 한 극 (위 단자 0,0 → 아래 단자 0,66). 가동 접점 + 차단 표시(×)
    'cb_pole': ('<path d="M0,0 V19 M0,32 L-7,20 M0,32 V66" fill="none" stroke="#000" stroke-width="0.6"/>'
                '<path d="M-2.2,16.8 l4.4,4.4 M2.2,16.8 l-4.4,4.4" stroke="#000" stroke-width="0.6"/>'
                '<rect x="-7" y="38" width="14" height="9" fill="#fff" stroke="#000" stroke-width="0.6"/>'
                '<text x="0" y="44.6" font-size="4.6" text-anchor="middle">I&gt;</text>',
                {'in': (0, 0), 'out': (0, 66), 'link': (-4, 25)}),
    # 07-13-02 접촉기 주접점 한 극 (위 0,0 → 아래 0,66). 고정 접점 쪽 반원
    'mc_pole': ('<path d="M0,0 V19 M0,32 L-7,20 M0,32 V66" fill="none" stroke="#000" stroke-width="0.6"/>'
                '<path d="M-2.6,19 a2.6,2.6 0 0 0 5.2,0" fill="none" stroke="#000" stroke-width="0.6"/>',
                {'in': (0, 0), 'out': (0, 66)}),
    # 07-02-01 메이크 접점(세로, 위 0,0 → 아래 0,40)
    'no_v': ('<path d="M0,0 V12 M0,28 V40 M0,28 L-7,13" fill="none" stroke="#000" stroke-width="0.6"/>', {'top': (0, 0), 'bot': (0, 40), 'act': (-4, 20)}),
    # 07-02-03 브레이크 접점(세로)
    'nc_v': ('<path d="M0,0 V12 H7 M0,28 V40 M0,28 L8,10" fill="none" stroke="#000" stroke-width="0.6"/>', {'top': (0, 0), 'bot': (0, 40), 'act': (4, 19)}),
    # 07-15-01 코일(세로)
    'coil_v': ('<path d="M0,0 V13 M0,27 V40" stroke="#000" stroke-width="0.6"/><rect x="-10" y="13" width="20" height="14" fill="#fff" stroke="#000" stroke-width="0.6"/>', {'top': (0, 0), 'bot': (0, 40)}),
    # 02-13-05 누름 조작(접점 왼쪽에 붙임)
    'pb': ('<path d="M0,0 H-14" stroke="#000" stroke-width="0.5" stroke-dasharray="2 1.5"/><path d="M-14,-5 V5 M-14,-5 h-3 M-14,5 h-3" fill="none" stroke="#000" stroke-width="0.6"/>', {}),
    # 02-13-07 버섯형 누름(비상정지)
    'emo': ('<path d="M0,0 H-14" stroke="#000" stroke-width="0.5" stroke-dasharray="2 1.5"/><path d="M-14,-7 a7,7 0 0 0 0,14 Z" fill="none" stroke="#000" stroke-width="0.6"/>', {}),
    # 02-12 계열 기계적 연동(점선) — 길이는 배치 때 정함
    # 02-13-xx 수동 조작(회전 핸들, 직부)
    'handle': ('<rect x="-4" y="-4" width="8" height="8" fill="#fff" stroke="#000" stroke-width="0.6"/>'
               '<path d="M-4,0 H4 M0,-4 V4" stroke="#000" stroke-width="0.6"/>', {'c': (0, 0)}),
    # 07-20 영상 변류기 기반 누전 검출 (2극 폭 45.3 기준)
    'rcd2': ('<ellipse cx="22.65" cy="0" rx="32" ry="4" fill="none" stroke="#000" stroke-width="0.6"/>'
             '<text x="58" y="2" font-size="4.6">I&#916;n</text>', {'c': (0, 0)}),
    # 02-15-03 보호 접지
    'pe': ('<path d="M0,0 V6" stroke="#00B000" stroke-width="0.708"/>'
           '<circle cx="0" cy="12" r="6" fill="none" stroke="#000" stroke-width="0.6"/>'
           '<path d="M-3.5,10 H3.5 M-2.3,11.8 H2.3 M-1.1,13.6 H1.1" stroke="#000" stroke-width="0.6"/>', {'c': (0, 0)}),
    # 쪽 연결 화살표. 끝점이 앵커
    'xr_down': ('<path d="M-2.8,-7.8 L2.8,-7.8 L0,0 Z"/>', {'tip': (0, 0)}),
    # 위로 향한 쪽 연결. xr_down과 같은 칸(-7.8~0)을 쓴다
    'xr_up': ('<path d="M-2.8,0 L2.8,0 L0,-7.8 Z"/>', {'tip': (0, -7.8)}),
    'xr_right': ('<path d="M-7.8,-2.8 L-7.8,2.8 L0,0 Z"/>', {'tip': (0, 0)}),
    # 06-14 교류 → 직류 변환기 내부 표시
    'acdc': ('<rect x="0" y="0" width="52" height="44" fill="none" stroke="#000" stroke-width="0.6"/>'
             '<path d="M0,44 L52,0" stroke="#000" stroke-width="0.5"/>'
             '<path d="M6,12 q4,-6 8,0 t8,0" fill="none" stroke="#000" stroke-width="0.6"/>'
             '<path d="M32,34 H46" stroke="#000" stroke-width="0.6"/>'
             '<path d="M32,37 H46" stroke="#000" stroke-width="0.6" stroke-dasharray="2 1.5"/>', {}),
    # 필터 내부 표시(~)
    'sine': ('<path d="M-12,0 q6,-8 12,0 t12,0" fill="none" stroke="#000" stroke-width="0.7"/>', {}),
    # 07-22 서지 보호(전압 의존 저항) 내부 표시
    'spd_mark': ('<path d="M-30,0 h12 l4,-6 l4,12 l4,-12 l4,12 l4,-6 h12" fill="none" stroke="#000" stroke-width="0.6"/>', {}),
}


def defs():
    return '<defs>' + ''.join(f'<symbol id="sym-{k}" overflow="visible">{v[0]}</symbol>' for k, v in SYMBOLS.items()) + '</defs>'


class Book:
    """여러 쪽과 쪽 연결을 관리한다."""
    def __init__(self, meta):
        self.meta, self.pages, self.xrefs, self.photos = meta, [], [], {}

    def photo_def(self, key, path):
        """제품 사진을 문서에 한 번만 넣는다(쪽마다 <use>로 재사용)."""
        if key not in self.photos:
            from PIL import Image
            w, h = Image.open(path).size
            mime = mimetypes.guess_type(str(path))[0] or 'image/png'
            self.photos[key] = (base64.b64encode(Path(path).read_bytes()).decode(), w, h, mime)
        return self.photos[key]

    def page(self, no, prev, nxt, title):
        p = Sheet(self, no, prev, nxt, title); self.pages.append(p); return p

    def resolve(self):
        """같은 key 쌍이 모두 그려졌으면 서로의 주소를 쓰고 링크를 건다."""
        by = {}
        for x in self.xrefs: by.setdefault(x['key'], []).append(x)
        unresolved = []
        def role(pg):   # 0 장치 쪽 · 1 I/O 목록 · 2 요약표
            t = pg.title
            return 2 if '요약표' in t else 1 if 'I/O 목록' in t else 0
        pinmap = getattr(self, 'pinmap', {})
        for x in self.xrefs:
            if '@@PIN@@' in (x['target'] or ''):   # 인입 쪽 도착 단자: 단자대 쪽에서 실제로 그려진 행
                x['target'] = re.sub(r'@@PIN@@(.+?)@@(.*)', lambda m_: pinmap.get(m_.group(1), m_.group(2)), x['target'])
            mates = [m for m in by[x['key']] if m is not x]
            # 링크 대상 우선순위: 장치 쪽 → I/O 목록 → 요약표, 다른 쪽 먼저, 같은 위치(+MP·+Ux) 먼저
            mates.sort(key=lambda m: (role(m['page']), m['page'] is x['page'], getattr(m['page'], 'loc', '') != getattr(x['page'], 'loc', '')))
            if x['key'].startswith('DEV:'):   # 단선도 박스 → 결선도, 결선도 → 단선도를 먼저
                sin = x['page'].doc_kind() == 'SIN'
                mates = [m for m in mates if (m['page'].doc_kind() == 'SIN') != sin] or mates
            if mates:
                m = mates[0]
                dk, own = m['page'].doc_kind(), x['page'].doc_kind()   # 주소: 쪽 종류가 다르면 '&MUL/230.1', 같으면 '230.1'
                x['addr'], x['link'], x['ok'] = (f"&{dk}/" if dk and dk != own else '') + f"{m['page'].no}.{m['col']}", m['id'], True
            else:
                # 짝 없는 행선: '?' 주소 대신 글자 행선만 남긴다 (도면 밖 기기 · 미작성 쪽). 목록은 참조_점검.json
                x['addr'], x['link'], x['ok'] = '', None, False
                if x['key'].startswith(('DEV:', 'LOCF:')): x['page'].render_xref(x); continue   # 위치 쪽이 없는 장치의 링크 자리는 비워 둠
                unresolved.append({'쪽': x['page'].no, '키': x['key'], '선번': x['wire'], '상대': x['target'], '계획 주소': x['addr']})
            x['page'].render_xref(x)
        return unresolved


_RANGE = re.compile(r'(?<![\w/])(-?(?:[A-Z]+-)?)([A-Z]{1,4})([1-9]\d?)~-?([A-Z]{1,4})?([1-9]\d?)(?!\d)')

_RANGE_PLC = re.compile(r'(PLC(?:\d+)[.])(\d+)~(?:\d+[.])?(\d+)(?![.\d])')


def strip_notes(s):
    """앞뒤 빈칸만 정리한다. 값이 말없이 사라지지 않게 글을 지우지 않는다(걸리는 글은 NOTES)."""
    return (s or '').strip()


def text_units(s):
    """글자 폭 어림: 한글 · 기호 1, 영숫자 · 공백 0.55."""
    return sum(1 if ord(c) > 0x2FFF else 0.55 for c in s)


def brief(s, width=20, lines=2, cut_arrow=True):
    """장치 설명을 글자 수로 자르지 않고 요약해 줄로 나눈다.
    1) 경위 괄호 · (화살표 뒤 행선) 빼기 2) 태그 범위는 그릴 때처럼 풀어서 잰다 3) 줄바꿈 (괄호 묶음은 한 덩어리, '+'는 다음 줄 앞)
    4) 줄이 모자라면 괄호 보충을 빼고 다시 5) 그래도 넘칠 때만 '…'."""
    s = strip_notes(s or '').strip()   # 경위 괄호 먼저 (괄호 안 '200 → 100 W' 같은 글에서 끊기지 않게)
    if cut_arrow:   # 화살표 뒤 행선은 괄호 밖에서만 끊는다
        depth = 0
        for i, c in enumerate(s):
            depth += (c == '(') - (c == ')')
            if c in '←→' and depth <= 0: s = s[:i].strip(); break
    s = split_tag_ranges(s)

    def wrap(t):
        words = []
        for w in re.findall(r'\([^()]*\)|[^\s()]+', t):
            if words and words[-1] in ('+', '·'): words[-1] += ' ' + w
            elif text_units(w) > width and w.startswith('('): words += w.split()
            else: words.append(w)
        out, cur = [], ''
        for w in words:
            cand = (cur + ('' if w[:1] in '.,;:)' else ' ') + w).strip() if cur else w   # '(주) .' 같은 띄어쓰기 없앰
            if text_units(cand) <= width or not cur: cur = cand; continue
            out.append(cur); cur = w
        return out + ([cur] if cur else [])

    out = wrap(s)
    if len(out) > lines or any(text_units(x) > width for x in out):
        out2 = wrap(re.sub(r'\s*\([^()]*\)', '', s).strip())
        if len(out2) <= lines: return out2
        out = out2
    if len(out) > lines:
        out = out[:lines]; out[-1] = out[-1].rstrip(' ,·+') + ' …'
    return out


def _cw(colors, n):
    """케이블 줄 오른쪽 끝 최소 길이: 마지막 심 색 글자(7 pt) + 여백."""
    c = colors[n - 1] if len(colors) >= n else ''
    return text_len(c, F_MIN) + 8 if c else 0


def cable_spec(spec):
    """케이블 줄 끝 규격 글자: 괄호 보충 · 결정 대기 표시는 빼고 심수 · 단면적 · 길이만 ('3C 2.5 mm² (L·N·PE) · 6 m' → '3C 2.5 mm² · 6 m').
    길이 끝의 🟨('· 3 m 🟨', len_m이 붙인 원본 근거 🟨)은 남긴다."""
    s = re.sub(r'\s*\([^()]*\)', '', spec or '').strip()
    keep = bool(re.search(r'\d m\s*🟨$', s))
    return re.sub(r'\s*🟨', '', s).strip() + (' 🟨' if keep else '')


def len_tbd(r):
    """케이블 길이의 원본 근거가 🟨인가: '길이 근거'에 🟨이 있고 기성품 끝선(길이가 정해진 구매품)이 아닐 때."""
    b = (r or {}).get('길이 근거') or ''
    return '🟨' in b and not re.match(r'\s*(센서\s*)?기성', b)


def len_m(r):
    """케이블 길이 글자 '3 m' · 원본 근거가 🟨이면 '3 m 🟨'."""
    v = (r or {}).get('길이 m', '')
    return f"{v} m" + (' 🟨' if str(v or '').strip() and len_tbd(r) else '')


def _tl_tight(s, size):
    """text_len보다 덜 넉넉한 어림값(띄어쓰기 0.3 em): cable_fit의 마지막 한 줄 후보에만 쓴다."""
    return sum(size * (1.0 if ord(c) > 0x2E80 else 0.3 if c == ' ' else 0.6) for c in (s or ''))


def _spec2(sp):
    """긴 케이블 규격을 두 줄로 나눈다: 'mm²' 뒤 또는 마지막 '·' 앞 중 긴 줄이 더 짧은 쪽. 나눌 곳이 없으면 None."""
    cut = []
    i = sp.find('mm²')
    if i >= 0: cut.append((sp[:i + 3].strip(), sp[i + 3:].strip(' ·')))
    if '·' in sp: a_, b_ = sp.rsplit('·', 1); cut.append((a_.strip(' ·'), b_.strip()))
    cut = [c for c in cut if c[0] and c[1]]
    return list(min(cut, key=lambda c: max(text_len(c[0], F_MIN), text_len(c[1], F_MIN)))) if cut else None


def cab_spec(r):
    """입력표 케이블 행 → 케이블 줄 규격 글자 (심수 · 단면적 · 길이)."""
    return cable_spec(f"{r['심수·단면적']} · {len_m(r)}" if r.get('길이 m') else r['심수·단면적'])


def fit(s, n):
    """글자 수 n 안으로 줄인다:
    괄호 보충 빼기 → 그래도 길면 낱말 경계에서 끊고 '…'. 줄인 글은 NOTES에 원문을 남긴다. 결정 대기 🟨는 남긴다."""
    s = strip_notes(str(s or '')).strip()
    if len(s) <= n: return s
    NOTES.append(('-', 'fit()이 줄인 글(값이 빠졌는지 확인)', s))
    y = ' 🟨' if '🟨' in s else ''
    s = s.replace(' 🟨', '').replace('🟨', '').strip()
    t = s
    while '(' in t and len(t) + len(y) > n:   # 괄호 보충을 뒤에서부터 하나씩 뺀다 (앞쪽 '(위 배기)' 같은 짧은 보충은 남게)
        ps = list(re.finditer(r'\s*\([^()]*\)', t))
        if not ps or len(ps[-1].group(0)) > len(t) / 2: break   # 괄호가 글의 절반을 넘으면 본문이므로 빼지 않고 아래에서 '…'
        t = (t[:ps[-1].start()] + t[ps[-1].end():]).strip()
    if t and len(t) + len(y) <= n: return t + y
    t = t or s; k = max(1, n - len(y) - 1)
    cut = t[:k]
    sp = max(cut.rfind(' '), cut.rfind('·'), cut.rfind(','))
    if sp >= k * 0.6: cut = cut[:sp]
    return cut.rstrip(' ,·+(/;:-→←') + '…' + y


_SAFE_RE = re.compile(r'(?<![\d.])(\d+\.\d\d)([XY])(\d\d)')


def safe_ch(s):
    """안전 카드 채널 9.01X00 → 9.01SX00, 9.02Y01 → 9.02SY01."""
    if not SAFE_PREFIX or not any(c in s for c in 'XY'): return s
    return _SAFE_RE.sub(lambda m: m.group(1) + ('S' + m.group(2) if m.group(1) in SAFE_PREFIX else m.group(2)) + m.group(3), s)


def split_tag_ranges(s):
    """장치 태그 범위(B2~B3, -SD1~SD3, -TB-PS1~3)를 하나씩 쓴다. 0으로 시작하는 채널 번호(I00~I22)·케이블(W-AB01~05)은 그대로."""
    def rep(m):
        pre, let, a, b = m.group(1), m.group(2), int(m.group(3)), int(m.group(5))
        if m.group(4) not in (None, let) or not a < b <= a + 7: return m.group(0)
        return '·'.join(f'{pre if k == a else ""}{let}{k}' for k in range(a, b + 1))
    def rep_plc(m):
        a, b = int(m.group(2)), int(m.group(3))
        return m.group(0) if not a < b <= a + 12 else '·'.join(f'{m.group(1) if k == a else m.group(1)[3:]}{k}' for k in range(a, b + 1))
    return _RANGE_PLC.sub(rep_plc, _RANGE.sub(rep, s))


class Sheet:
    def __init__(self, book, no, prev, nxt, title):
        self.book, self.no, self.prev, self.nxt, self.title, self.e = book, no, prev, nxt, title, []
        self.n = 0

    # ---- 기본 그리기
    def add(self, s): self.e.append(s)
    def t(self, x, y, s, size=F_DET, anchor='start', rot=0, color='#000', weight='normal', link=None, raw=False, keep=False):
        if not keep: size = max(size, F_MIN)
        if not raw: s = safe_ch(strip_notes(split_tag_ranges(str(s))))
        s = str(s)
        if not s: return
        if not raw and s != self.book.meta.get('date'): note_check(getattr(self, 'no', '?'), s)
        tr = f' transform="rotate({rot} {x:.2f} {y:.2f})"' if rot else ''
        body = s if raw else esc(s)
        if weight == 'normal' and size == F_TAG and not raw and _DEVICE_NAME.match(s): weight = 'bold'   # 장치명(+MP-MCCB1 · -SMPS1 · +LOC-B3)은 굵게
        el = f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" text-anchor="{anchor}" fill="{color}" font-weight="{weight}"{tr}>{body}</text>'
        self.add(f'<a href="#{link}">{el}</a>' if link else el)
    def wire(self, pts, kind='L'):
        color, dash = NET[kind]
        self.__dict__.setdefault('wires', []).append((kind, list(pts)))
        d = ' '.join(f'{x:.2f},{y:.2f}' for x, y in pts)
        self.add(f'<polyline points="{d}" fill="none" stroke="{color}" stroke-width="{LW}"' + (f' stroke-dasharray="{dash}"' if dash else '') + '/>')
    def line(self, pts, w=LW_SYM, dash=None):
        d = ' '.join(f'{x:.2f},{y:.2f}' for x, y in pts)
        self.add(f'<polyline points="{d}" fill="none" stroke="#000" stroke-width="{w}"' + (f' stroke-dasharray="{dash}"' if dash else '') + '/>')
    def rect(self, x, y, w, h, sw=0.68):
        self.add(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" fill="none" stroke="#000" stroke-width="{sw}"/>')
    def junction(self, x, y, kind='L'):
        self.add(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="1.6" fill="{NET[kind][0]}"/>')
    def use(self, name, x, y, id=None):
        i = f' id="{id}"' if id else ''
        self.add(f'<use href="#sym-{name}" x="{x:.2f}" y="{y:.2f}"{i}/>')
        return {k: (x + dx, y + dy) for k, (dx, dy) in SYMBOLS[name][1].items()}
    def photo(self, key, path, x, y, h=None, w=None):
        """제품 사진(기호 옆 소형 또는 장치 박스 안 슬롯). 종횡비 유지, 흰 바탕 없이 원본 픽셀 그대로."""
        b64, pw, ph, mime = self.book.photo_def(key, path)
        if h is None: h = w * ph / pw
        if w is None: w = h * pw / ph
        # <use>로 부른 사진은 Chrome 인쇄에서 빠지므로 배치마다 직접 넣는다(데이터는 Book에서 한 번만 읽음)
        self.add(f'<image href="data:{mime};base64,{b64}" x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" preserveAspectRatio="xMidYMid meet"/>')
        return (x, y, w, h)

    def unlabeled_wires(self, strict=False):
        """선 번호(wire_label)도 쪽 연결 끝점도 닿지 않는 선 (길이 30 pt 넘는 것).
        strict: 케이블 심 교차 사선(cable · vcable)은 선번으로 치지 않는다."""
        # 선번 표시(2 pt 안) · 쪽 연결 화살표(선번을 함께 적음, 화살표 몸체 길이 10 pt 안)
        cm_ = list(getattr(self, 'cmarks', [])) if strict else []
        lb_ = list(getattr(self, 'labels', []))
        for q_ in cm_:
            if q_ in lb_: lb_.remove(q_)
        marks = [(x, y, 2) for x, y in lb_] + [(x['x'], x['y'], 10) for x in self.book.xrefs if x['page'] is self and not x['inline']]
        def on(pts, q):
            for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
                if min(x1, x2) - q[2] <= q[0] <= max(x1, x2) + q[2] and min(y1, y2) - q[2] <= q[1] <= max(y1, y2) + q[2]: return True
            return False
        out = []
        for kind, pts in getattr(self, 'wires', []):
            ln = sum(abs(x2 - x1) + abs(y2 - y1) for (x1, y1), (x2, y2) in zip(pts, pts[1:]))
            if ln > 30 and not any(on(pts, q) for q in marks): out.append((kind, [tuple(round(v) for v in pt) for pt in (pts[0], pts[-1])]))
        return out

    def doc_kind(self): return getattr(self, 'doc', None) or self.book.meta['doc']

    def col(self, x): return max(0, min(9, int((x - 1.5) // COL_W)))
    def uid(self, s): self.n += 1; return f'p{self.no}-{s}-{self.n}'

    # ---- 주석
    def mark(self, x, y):
        """선 위에 글자로 선번을 쓴 곳(검사용 표시만)."""
        self.__dict__.setdefault('labels', []).append((x, y))
    def hlabel(self, x, y, num):
        """가로 선 위 선번: 사선 + 글자를 선 바로 위 가운데에."""
        self.__dict__.setdefault('labels', []).append((x, y))
        self.line([(x - 2.8, y + 2.8), (x + 2.8, y - 2.8)])
        self.t(x, y - 4, pot(num), F_WIRE, 'middle')
    def wire_label(self, x, y, num, color, sq, rx=None):
        rx = x if rx is None else rx
        self.__dict__.setdefault('labels', []).append((x, y))
        self.line([(x - 2.8, y + 2.8), (x + 2.8, y - 2.8)])
        self.t(x - 4.6, y, pot(num), F_WIRE, 'middle', -90)
        self.t(rx + 5, y - 2.5, color, F_WIRE); self.t(rx + 5, y + 7.8, sq, F_WIRE)
    def wire_strand(self, x, y, num, side='left'):
        """단선(단심) 가닥: 케이블 · 가닥 번호는 도면에 쓰지 않는다 (선번 · 색 · 굵기만).
        케이블 번호는 다심 케이블(함↔함 · 현장↔함 · 모터 · 통신)에만. 호출 자리는 남겨 둔다."""
        return
    def wire_name(self, x, y, num, right=False, link=True):
        """선 이름(전위)만 선 왼쪽에 세로로 (right면 오른쪽: 왼쪽에 다른 글이 있을 때). 색 · 굵기는 cable()이 케이블 줄에 쓴다."""
        self.__dict__.setdefault('labels', []).append((x, y))
        if link: self.__dict__.setdefault('netlabels', []).append((x, y, pot(num), right))   # 링크 점검용(전장도면 스킬의 netlink.py). link=False: 공급처 미정 선 ('현장 확인 🟨') = 쪽 연결 없음
        self.line([(x - 2.8, y + 2.8), (x + 2.8, y - 2.8)])   # 선번 사선
        self.t(x + 9.2 if right else x - 4.6, y, pot(num), F_WIRE, 'middle', -90)
    def cable(self, xs, y, no, spec, colors=(), side='left', ext=None, wrap2=False, lines=None):
        """다심 케이블 표기:
        같은 케이블의 심선을 가로지르는 선 하나, 교차점마다 사선 + 심 색, 선 끝에 케이블 번호(크게) · 규격(작게).
        ext: 글자 쪽 끝을 심선 밖으로 얼마나 뺄지 (좁은 쪽은 8). 생략하면 글자 쪽 22 · 반대쪽은 왼쪽 글자일 때 22, 오른쪽 글자일 때 8."""
        xs = sorted(xs)
        if ext is None: x0, x1 = xs[0] - (22 if side == 'left' else 8), xs[-1] + 22   # 글자가 오른쪽이면 왼쪽 끝은 짧게 (옆 글자 안 가로지르게)
        elif side == 'left': x0, x1 = xs[0] - ext, xs[-1] + 8
        else: x0, x1 = xs[0] - 8, xs[-1] + max(ext, _cw(colors, len(xs)))   # 마지막 심 색 글자와 번호가 붙지 않게
        self.line([(x0, y), (x1, y)], 0.5)
        for i, x in enumerate(xs):
            self.__dict__.setdefault('labels', []).append((x, y)); self.__dict__.setdefault('cmarks', []).append((x, y))   # 케이블 심 교차 사선: 선번이 아님
            self.line([(x - 2.8, y + 2.8), (x + 2.8, y - 2.8)])
            if i < len(colors) and colors[i]: self.t(x + 3, y - 1.8, colors[i], 4.4)
        spec = cable_spec(spec)
        if side == 'left':
            self.t(x0 - 3, y - 1.5, no, F_DET, 'end')
            for k_, s_ in enumerate(lines or [spec]): self.t(x0 - 3, y + 7 + 7.5 * k_, s_, 4.6, 'end')   # lines: cable_fit이 나눈 두 줄 규격
            spec = max(lines or [spec], key=lambda z: text_len(z, F_MIN))
        else:
            sl_ = list(lines) if lines else [s_.strip() for s_ in spec.rsplit('·', 1)] if wrap2 and '·' in spec and text_len(spec, F_MIN) > 52 else [spec]   # 긴 규격은 두 줄 (옆 케이블 사선에 글자 끝이 안 닿게)
            self.t(x1 + 3, y - 1.5, no, F_DET)
            for k_, s_ in enumerate(sl_): self.t(x1 + 3, y + 7 + 7.5 * k_, s_, 4.6)
            spec = max(sl_, key=lambda z: text_len(z, F_MIN))
        return x1 + 3 + max(text_len(no, F_DET), text_len(spec, F_MIN)) if side != 'left' else x0 - 3 - max(text_len(no, F_DET), text_len(spec, F_MIN))
    def cable_fit(self, xs, y, no, spec, colors=(), lo=None, hi=None, pad=4, wrap=False, tight=False):
        """cable()을 옆 그림과 안 겹치게 긋는다: 케이블 번호 · 규격 글자가 lo(왼쪽 한계 x) ~ hi(오른쪽 한계 x) 안에 드는 쪽을 고른다.
        왼쪽 → 오른쪽 → 끝을 짧게 → (wrap이면 규격을 두 줄로) → 규격에서 길이를 빼고 → 그래도 안 되면 번호만 (규격은 장치 정보 · 케이블 표에 있음).
        wrap: 심수가 많아 긴 케이블 줄.
        tight: 두 줄도 안 되면 한 줄 전체를 덜 넉넉한 어림값(_tl_tight)으로 한 번 더 본다.
        길이 끝 🟨(원본 근거 🟨) 때문에 안 들어가면 길이를 빼기 전에 🟨만 뺀 규격을 먼저 본다."""
        xs = sorted(xs); sp = cable_spec(spec); sp0 = re.sub(r'\s*🟨$', '', sp)
        def _full(s_): return [(s_, None, False)] + ([(s_, None, True)] if tight else []) + ([(s_, _spec2(s_), False)] if wrap and _spec2(s_) else [])   # tight를 두 줄보다 먼저
        cands = _full(sp) + (_full(sp0) if sp0 != sp else []) + ([(re.sub(r'\s*·\s*[\d.~]+ m$', '', sp0), None, False)] if re.search(r'·\s*[\d.~]+ m$', sp0) else []) + [('', None, False)]
        for s, ln, tt in cands:
            w = max([text_len(no, F_DET)] + [(_tl_tight if tt else text_len)(z, F_MIN) for z in (ln or [s])])
            for side, ext in (('left', 22), ('right', 22), ('left', 10), ('right', 10)):
                if side == 'left' and (lo is None or xs[0] - ext - 3 - w >= lo + pad + (8 if tt else 0)): return self.cable(xs, y, no, s, colors, side, ext, lines=ln)   # tight 왼쪽은 8 pt 더 띄운다: lo 바로 옆 앞 묶음 '−' 표시와 붙지 않게
                if side == 'right' and (hi is None or xs[-1] + max(ext, _cw(colors, len(xs))) + 3 + w <= hi - pad): return self.cable(xs, y, no, s, colors, side, ext, lines=ln)
        return self.cable(xs, y, no, '', colors, 'left' if (xs[0] - (lo or 0)) >= ((hi or W) - xs[-1]) else 'right', 10)
    def vcable(self, x, ys, no, spec, colors=(), ext=30):
        """세로 케이블 표기: 가로로 나란히 그린 같은 케이블 심선을 세로선 하나로 가로지른다 (cable()의 세로판).
        교차점마다 사선 + 심 색(선 위 오른쪽), 위 끝 오른쪽에 케이블 번호 · 규격."""
        ys = sorted(ys); y0, y1 = ys[0] - ext, ys[-1] + 8
        self.line([(x, y0), (x, y1)], 0.5)
        for i, y in enumerate(ys):
            self.__dict__.setdefault('labels', []).append((x, y)); self.__dict__.setdefault('cmarks', []).append((x, y))
            self.line([(x - 2.8, y + 2.8), (x + 2.8, y - 2.8)])
            if i < len(colors) and colors[i]: self.t(x + 3, y - 1.8, colors[i], 4.4)
        self.t(x + 4, y0 + 6, no, F_DET); self.t(x + 4, y0 + 15, cable_spec(spec), 4.6)
    def mouth_tag(self, x, y, no, low, anchor='end'):
        r'''목태그(번호 튜브) 2줄, 세로: 윗줄(왼쪽) 케이블 번호 전체(양 끝 같음), 아랫줄(오른쪽) 반대쪽 끝 기기-단자.
        (x, y) = 윗줄 기준선 x · 글자 한 끝 y. anchor 'end'면 y에서 아래로, 'start'면 y에서 위로 쓴다. 두 줄 중 긴 쪽 글자 폭(pt)을 돌려 호출한 쪽이 칸을 넘는지 본다.'''
        self.t(x, y, no, F_DET, anchor, -90); self.t(x + 8.5, y, low, F_DET, anchor, -90)
        return max(text_len(no, F_DET), text_len(low, F_DET))
    def logo(self, xr, y, maker, anchor='end', h=7.0, wmax=38.0):
        """제조사 로고(logos/)를 글자 줄 자리에 그린다. 기준선 y, 높이 h. 로고가 없으면 False."""
        lg = logo_of(maker)
        if not lg: return False
        uri, ar = lg; w = h * ar
        if w > wmax: w = wmax; h = w / ar
        x = xr - w if anchor == 'end' else xr - w / 2 if anchor == 'middle' else xr
        self.add(f'<image href="{uri}" x="{x:.2f}" y="{y - h + 1:.2f}" width="{w:.2f}" height="{h:.2f}" preserveAspectRatio="xMidYMid meet"><title>{esc(maker)}</title></image>')
        return True

    def info(self, xr, y, tag, lines, sld=None, anchor='end'):
        """장치 정보: 태그 → 정격 → (예상 부하) → 기능 → 형번 → 제조사 → 참조 링크. 태그 다음 13, 상세 10 pt."""
        self.t(xr, y, tag, F_TAG, anchor)
        yy = y + 13
        dev = tag.split('-', 1)[-1] if '-' in tag else None
        if tag.startswith('+') and not tag.startswith('+MP'): dev = tag   # 유닛 기기(+LOC-Q1 등)는 위치까지 key에 (다른 유닛 같은 태그와 링크 금지)
        for s in lines:   # (글, 색) 튜플이면 그 색
            if isinstance(s, tuple): self.t(xr, yy, s[0], F_DET, anchor, color=s[1])
            else: self.t(xr, yy, s, F_DET, anchor)   # 설명 블록 제조사는 글자
            yy += 10
        if dev and not tag.startswith('-PE'):
            self.xref_inline(xr, yy, f'DEV:{dev}', plan=None, anchor=anchor)   # 참조 링크는 제조사 아래 맨 끝

    # ---- 장치
    def breaker(self, xs, y, pins, handle=False, rcd=False):
        """다극 차단기. xs: 극 x 좌표, y: 위 단자 높이. 극 간격 45.3 pt."""
        outs = []
        for x, (a, b) in zip(xs, pins):
            pt = self.use('cb_pole', x, y)
            self.t(x + 3, y + 6, a, F_DET); self.t(x + 3, y + 64, b, F_DET); outs.append(pt)
        ly = y + 25
        if len(xs) > 1 or handle:
            x0 = xs[0] - (20 if handle else 4)
            self.line([(x0, ly), (xs[-1] - 4, ly)], dash='3 2')
        if handle: self.use('handle', xs[0] - 24, ly)
        if rcd: self.use('rcd2', xs[0], y + 52)
        return outs
    def contactor(self, xs, y, pins):
        for x, (a, b) in zip(xs, pins):
            self.use('mc_pole', x, y); self.t(x + 3, y + 6, a, F_DET); self.t(x + 3, y + 64, b, F_DET)
        if len(xs) > 1: self.line([(xs[0] - 4, y + 25), (xs[-1] - 4, y + 25)], dash='3 2')
    def contact(self, x, y, kind='no', op=None, pins=('', '')):
        """세로 접점. op: 'pb'|'emo'|None. 위 단자 y, 아래 y+40."""
        pt = self.use('no_v' if kind == 'no' else 'nc_v', x, y)
        if op: self.use(op, x - 4, y + 20)
        if pins[0]: self.t(x + 3, y + 6, pins[0], 4.6)
        if pins[1]: self.t(x + 3, y + 38, pins[1], 4.6)
        return pt
    def coil(self, x, y, pins=('A1', 'A2')):
        self.use('coil_v', x, y); self.t(x + 3, y + 8, pins[0], 4.6); self.t(x + 3, y + 37, pins[1], 4.6)
    def contact_mirror(self, x, y, tag, contacts, per_row=99, coil_x=None):
        """코일 쪽 접점 링크.
        쓰는 접점마다 한 줄: 접점 번호 + 그 접점이 그려진 쪽.열. 안 쓰는 접점은 쓰지 않는다. key RC:{tag}:{kid}, 접점 쪽은 coil_ref().
        contacts: [(a, b, kind, used)] 또는 [(a, b, kind, used, kid)]. per_row는 옛 호출 호환용. 반환: 쓴 줄 수."""
        n = 0
        for c in contacts:
            a, b, kind, used = c[:4]; kid = c[4] if len(c) > 4 else f'{a}-{b}'
            if not used: continue
            yy = y + 8 + n * 10
            lb = kid if '🟨' in a else f'{a}-{b}'
            self.t(x, yy, lb, F_DET)
            self.xref_inline(x + text_len(lb, F_DET) + 3, yy, f'RC:{tag}:{kid}', plan='?', col_x=coil_x)
            n += 1
        return n
    def coil_ref(self, x, y, tag, kid, anchor='start', rot=0):
        """접점 옆 코일 위치: 접점은 실제로 끊는 회로에 그리고, 같은 키 RC:{tag}:{kid}로 코일 쪽 줄과 서로 링크."""
        self.xref_inline(x, y, f'RC:{tag}:{kid}', plan='?', anchor=anchor, rot=rot)
    def terminal(self, x, y, label=None):
        self.use('terminal', x, y)
        if label: self.t(x + 3.5, y - 3, label, F_DET)
    def ground(self, x, y, tag, ref_key=None, plan=None, target=''):
        self.use('pe', x, y); self.t(x + 8, y + 12, tag, F_TAG)
        if ref_key: self.xref_inline(x + 8, y + 24, ref_key, plan or '?', target)

    # ---- 쪽 연결(상호참조)
    def xref(self, x, y, direction, wire, target, key=None, plan='—', up=False, wrap=False):
        key = key or f'{wire}@{target}@{self.no}.{self.col(x)}'
        wire = pot(wire)   # 선번은 전위명만
        """쪽 연결 화살표. direction: 'out_down' | 'in_down' | 'out_right' | 'in_right'.
        up: 세로 화살표의 주소 · 선번 글자를 화살표 위(전선 오른쪽)에 쓴다. 화살표 아래 전선이 짧아 글자가 단자 · 케이블 줄에 걸칠 때.
        wrap: 왼쪽 화살표(in_right) 글자가 도곽 왼쪽을 넘어 위 줄로 올라갈 때 주소와 행선을 두 줄로 나눠 쓴다 (긴 행선이 옆 상자 선을 지나지 않게)."""
        xid = self.uid('xr')
        self.book.xrefs.append(dict(page=self, x=x, y=y, dir=direction, wire=wire, target=target, key=key,
                                    plan=plan, col=self.col(x), id=xid, inline=False, up=up, wrap=wrap))
    def xref_inline(self, x, y, key, plan, target='', anchor='start', rot=0, col_x=None):
        """기호 옆 글자 참조(예: 접지 바 단자, 장치 ↔ 단선도). rot=-90: 세로 글."""
        xid = self.uid('xi')
        self.book.xrefs.append(dict(page=self, x=x, y=y, dir='inline', wire='', target=target, key=key,
                                    plan=plan, col=self.col(x if col_x is None else col_x), id=xid, inline=True, anchor=anchor, rot=rot))
    def render_xref(self, x):
        if x.get('anchor_only'):
            self.add(f'<g id="{x["id"]}"/>'); return
        color = GREEN if x['ok'] else GREY
        a = f'<tspan fill="{color}" font-size="{F_DET}">{esc(x["addr"])}</tspan>'
        lk = x['link']
        x = dict(x, wire=safe_ch(x['wire']))   # 화살표 선번도 안전 채널 SX · SY
        if not x['ok'] and not x['inline']:   # 글자 행선: 주소 · 사선 없이 선번만
            x = dict(x, addr=''); a = ''
        if x['inline']:
            if not x['ok']: return
            pre = '' if x['addr'].startswith('&') else '/'   # 주소에 &종류/가 붙었으면 앞 '/' 없음
            self.add(f'<g id="{x["id"]}">')
            self.t(x['x'], x['y'], f'{pre}{a}', F_DET, x.get('anchor', 'start'), x.get('rot', 0), raw=True, link=lk); self.add('</g>'); return
        px, py, d = x['x'], x['y'], x['dir']
        self.add(f'<g id="{x["id"]}">')
        if d in ('out_down', 'in_down', 'up'):
            self.use('xr_up' if d == 'up' else 'xr_down', px, py)
            # 세로 글자는 기준선 왼쪽으로 쓰인다: 행선은 전선 왼쪽, 선번·주소는 전선 오른쪽(+9.5)에 두어 선과 겹치지 않게
            sl = f' <tspan fill="{color}" font-size="{F_DET}">/</tspan> ' if a else ''
            lt, lw = text_len(x['target'], F_TAG), text_len(x['addr'], F_DET) + text_len(' / ' + x['wire'], F_WIRE)
            if py - 11 - lt < 30: self.t(px - 3.2, py + 4, x['target'], F_TAG, 'end', -90)    # 위로 넘치면 화살표 아래로
            else: self.t(px - 3.2, py - 11, x['target'], F_TAG, 'start', -90)
            if x.get('up') or py + 4 + lw > 812:   # 표제란을 넘거나 up이면 화살표 위 오른쪽으로
                self.t(px + 9.5, py - 11, f'{a}{sl}{esc(x["wire"])}', F_WIRE, 'start', -90, raw=True, link=lk)
            else: self.t(px + 9.5, py + 4, f'{a}{sl}{esc(x["wire"])}', F_WIRE, 'end', -90, raw=True, link=lk)
        else:
            self.use('xr_right', px, py)
            sl = f' <tspan fill="{color}" font-size="{F_DET}">/</tspan> ' if a else ''
            if d == 'in_right':
                body = f'{a}{sl}{esc(x["wire"])}'
                wlen = F_DET * 0.6 * len(x['addr']) + F_TAG * 0.62 * (len(x['wire']) + 3)
                if px - 10 - wlen < 8 and x.get('wrap') and a:   # 위 두 줄: 주소 / · 행선
                    self.t(8, py - 13, f'{a}{sl}<tspan x="8" dy="9">{esc(x["wire"])}</tspan>', F_TAG, raw=True, link=lk)   # 두 줄을 글자 요소 하나로 (주소 · 선번이 한 화살표로 읽히게)
                    self.t(px + 4, py + 9, x['target'], F_DET)
                elif px - 10 - wlen < 8:   # 도곽 왼쪽 밖으로 나가면 화살표 위 줄로 올린다
                    self.t(8, py - 4, body, F_TAG, raw=True, link=lk)
                    self.t(px + 4, py + 9, x['target'], F_DET)
                else:
                    self.t(px - 10, py + 2.2, body, F_TAG, 'end', raw=True, link=lk)
                    self.t(px, py - 4, x['target'], F_TAG)
            else:
                self.t(px + 4, py + 2.2, f'{esc(x["wire"])}{sl}{a}', F_TAG, raw=True, link=lk)
                self.t(px - 8, py - 4, x['target'], F_TAG, 'end')
        self.add('</g>')

    # ---- 도곽
    def frame(self, logo_b64):
        m = self.book.meta
        self._fi = len(self.e)
        self.rect(1.5, 1.5, W - 3, H - 3, 1.018); self.line([(1.5, 15.4), (W - 1.5, 15.4)], 0.679)
        for i in range(10):
            x = 1.5 + i * COL_W
            if i: self.line([(x, 1.5), (x, 15.4)], 0.679)
            self.t(x + COL_W / 2, 11.8, str(i), F_COL, 'middle')
        self.t(5, 26, self.prev, F_WIRE); self.t(W - 5, 26, self.nxt, F_WIRE, 'end')
        yt = TITLE_Y
        self.line([(1.5, yt), (W - 1.5, yt)], 1.018)
        cols = [1.5, 171, 523, 583, 694, 749, 865, 920, 976, 1027, 1078, 1133, W - 1.5]
        for x in cols[1:-1]: self.line([(x, yt), (x, H - 1.5)], 0.679)
        self.line([(cols[2], yt + 15.2), (W - 1.5, yt + 15.2)], 0.679)
        self.add(logo_svg(22, yt + 5, 82, 20))
        self.t(cols[1] + 6, yt + 18.5, self.title, F_TAG, weight='bold')
        lab = [('DATE', m['date'], 'DESIGN', m['design']), ('REV.', m.get('rev', ''), 'PROJECT', m['project']),
               ('=', m['func'], '++', getattr(self, 'grp', None) or m['group']), ('+', getattr(self, 'place', None) or (m['loc'] if getattr(self, 'loc', None) is None else self.loc), '&', m['doc'] if getattr(self, 'doc', None) is None else self.doc), ('PAGE', self.no, 'TOTAL PAGES', m['total'])]
        for k, (a, av, b, bv) in enumerate(lab):
            x0, x1, x2 = cols[2 + 2 * k], cols[3 + 2 * k], cols[4 + 2 * k]
            for yy, l, v in ((yt + 10.8, a, av), (yt + 26, b, bv)):
                self.t((x0 + x1) / 2, yy, l, F_WIRE, 'middle', color=RED)
                self.t((x1 + x2) / 2, yy, v, F_WIRE, 'middle')

    def svg(self):
        fi = getattr(self, '_fi', len(self.e)); dx = W * (1 - CONTENT_SCALE) / 2
        content, frame = ''.join(self.e[:fi]), ''.join(self.e[fi:])
        if DISPLAY_ID: content, frame = DISPLAY_ID(self, content), DISPLAY_ID(self, frame)   # 기기 태그 자리 표기
        body = f'<g transform="translate({dx:.2f},{TOP_SHIFT}) scale({CONTENT_SCALE})">' + content + '</g>'
        return (f'<svg id="p{self.no}" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="420mm" height="297mm" '
                f'font-family="Pretendard, Malgun Gothic, sans-serif">' + body + frame + '</svg>')


def photo_defs(book):
    return '<defs>' + ''.join(f'<symbol id="ph-{k}" viewBox="0 0 {w} {h}"><image href="data:{m};base64,{b}" width="{w}" height="{h}"/></symbol>'
                              for k, (b, w, h, m) in book.photos.items()) + '</defs>'


_LOGO = None


def logo_svg(x, y, w, h):
    """회사 로고. (x, y) 왼쪽 위, w×h 안에 비율 유지."""
    global _LOGO
    if _LOGO is None:
        s = (Path(__file__).resolve().parent / 'logo_dhandy.svg').read_text(encoding='utf-8')
        s = s[s.index('<svg'):]
        m_ = re.search(r'viewBox="([^"]+)"', s); body = s[s.index(chr(62)) + 1:]
        _LOGO = '<svg viewBox="' + m_.group(1) + '" preserveAspectRatio="xMinYMid meet">' + body
    return _LOGO.replace('<svg ', f'<svg x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" ', 1)


def write_html(book, path, logo_b64):
    for p in book.pages: p.frame(logo_b64)
    body = '\n'.join(f'<section class="pg">{p.svg()}</section>' for p in book.pages)
    path.write_text(f'''<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>{esc(book.meta['project'])} {esc(book.meta.get('kind', '공압도면'))}</title>
<style>@page {{ size: 420mm 297mm; margin: 0 }} html,body {{ margin:0; background:#fff }}
.pg {{ width:420mm; height:297mm; page-break-after:always; overflow:hidden }} svg text {{ white-space: pre }}
@media screen {{ body {{ background:#e8e8e8 }} .pg {{ margin:12px auto; background:#fff; box-shadow:0 1px 4px #0003 }}
:target {{ outline: 2px solid #E30613 }} }}</style></head><body><svg width="0" height="0" style="position:absolute">{defs()}</svg>{body}</body></html>''', encoding='utf-8')
