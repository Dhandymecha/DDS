"""전위명 링크 점검: 모든 상호참조에는 링크가 있어야 한다. 링크 없는 전위명 · 채널 글자는 같은 전위의 연결 화살표(또는 I/O 목록 쪽)로
링크를 걸고 주소를 옆에 쓴다. 갈 곳이 없으면 '임시'로 표시하고 링크_점검.json에 올린다. 핀 이름(A · B · U · V · W · FG …)은 참조가 아니므로 대상이 아니다."""
import re
from iec_lib import F_DET, F_WIRE, GREEN, GREY, text_len

NEAR_X, NEAR_Y = 16, 150
PIN_LIKE = re.compile(r"^(?:[A-Z]{1,2}/?|[A-Z]\d|CN\d|Br[+−]|FG|IN\d|STA-C\d|X\d|\d|[+−]|V\d?|G)$")   # 핀 · 단자 이름: 상호참조 아님
DEV_TERM = re.compile(r'^\+\w+-[A-Z]+\d+(?:\.\d+)?-[A-Z]?\d+$')   # 장치 + 단자 선번(+MP-R4-12 · +U1-PLC3.1-A8 · +U35-R1-9): 한 쪽 안 구간 이름이라 상호참조 대상 아님 (규칙 3절 '장치명 + 단자명')
POT_LIKE = re.compile(r'^(?:[PM]\d{2}E\d+|P24\w*|M00\w*|\d{2,3}[LN]\d?|DBU|P24R\d*)$')


def check(book, apply=False):
    by, by_io = {}, {}
    for x in book.xrefs:
        if x['inline']:
            if x['key'].startswith('IO:') and x.get('ok'): by_io.setdefault(x['key'][3:], []).append(x)
        elif x.get('wire'): by.setdefault(x['wire'], []).append(x)
    pot_pg = next((p for p in book.pages if '전위 요약' in p.title), None)
    out = {'링크됨': 0, '링크 추가': 0, '핀 이름(대상 아님)': 0, '장치 단자 선번(대상 아님)': 0, '임시': []}
    for p in book.pages:
        for (x, y, net, right) in getattr(p, 'netlabels', []):
            if PIN_LIKE.match(net): out['핀 이름(대상 아님)'] += 1; continue
            if DEV_TERM.match(net) and not any(m.get('ok') for m in by.get(net, [])): out['장치 단자 선번(대상 아님)'] += 1; continue   # 같은 이름 화살표가 있으면 아래에서 링크
            near = [m for m in by.get(net, []) if m['page'] is p and abs(m['x'] - x) <= NEAR_X and abs(m['y'] - y) <= NEAR_Y]
            if any(m.get('ok') for m in near): out['링크됨'] += 1; continue
            cand = [m for m in by.get(net, []) if m['page'] is not p and m.get('ok') and m.get('link')] or [m for m in by_io.get(net, []) if m['page'] is not p]
            loc = getattr(p, 'grp', None) or getattr(p, 'loc', '')
            cand.sort(key=lambda m: (getattr(m['page'], 'grp', None) or getattr(m['page'], 'loc', '')) != loc)
            tx = x + (9.2 if right else -4.6)
            if cand:
                m = cand[0]; dk, own = m['page'].doc_kind(), p.doc_kind()
                addr = (f"&{dk}/" if dk and dk != own else '') + f"{m['page'].no}.{m['col']}"; link = m['id']
            elif POT_LIKE.match(net) and pot_pg is not None:
                addr = f"&{pot_pg.doc_kind()}/{pot_pg.no}"; link = 'p' + str(pot_pg.no)
            else:
                out['임시'].append({'쪽': p.no, '전위': net, 'x': round(x), 'y': round(y)})
                if apply: _recolor(p, tx, y, net, GREY, None, '임시')
                continue
            out['링크 추가'] += 1
            if apply: _recolor(p, tx, y, net, GREEN, link, addr)
    return out


def _recolor(p, tx, y, net, color, link, title):
    """전위명 글자를 링크 색(초록)으로 바꾸고 링크를 건다. 글자를 더하지 않아 다른 글 · 선과 겹치지 않는다(주소는 HTML에서 마우스를 올리면 보임)."""
    key = f'x="{tx:.2f}" y="{y:.2f}"'
    for i, el in enumerate(p.e):
        if el.startswith('<text') and key in el and f'>{net}</text>' in el and 'fill="#000"' in el:
            el = el.replace('fill="#000"', f'fill="{color}"', 1)
            p.e[i] = (f'<a href="#{link}"><title>{title}</title>{el}</a>' if link else f'<g><title>{title}</title>{el}</g>')
            return True
    return False
