"""공압도면 기호와 그리기 함수 (ISO 1219-1 기호, ISO 1219-2 배치). 엔진 iec_lib의 Book · Sheet 위에 얹어 쓴다.

좌표는 pt, 원점 왼쪽 위. 쪽 전체를 짜 주는 함수(밸브 한 줄 · 밸브 터미널 · 공급 계통 · 목록)는 pbook.py에 있다.
선 종류(chapters/05):
  AS 공급(주배관 · 포트 1)   진청 실선 1.0
  AW 작동(포트 2 · 4)        검정 실선 0.708
  AP 파일럿 · 제어            검정 파선 0.6
  AE 배기(포트 3 · 5)         회색 실선 0.708
  AD 드레인                   회색 점선 0.6
"""
import json, math, re
from pathlib import Path
from iec_lib import F_TAG, F_DET, F_WIRE, GREEN, GREY, text_len, esc

LINE = {'AS': ('#0A2A9C', 1.0, None), 'AW': ('#000000', 0.708, None), 'AP': ('#000000', 0.6, '5 2.5'),
        'AE': ('#6B6B6B', 0.708, None), 'AD': ('#6B6B6B', 0.6, '1.5 1.5')}
SW = 0.6          # 기호 선
BLUE = '#0B2E8A'  # PLC 신호 설명 색
EREF, EPDF = None, ''   # 전장도면 주소표와 전장도면 PDF 상대 경로. load_elec()로 넣는다


def load_elec(json_path, pdf_rel):
    """전장도면 주소표(tools/elec_refs.py 출력)를 읽는다. pdf_rel = 공압도면이 놓일 폴더에서 본 전장도면 PDF 상대 경로('../전장/도면.pdf')."""
    global EREF, EPDF
    EREF, EPDF = json.loads(Path(json_path).read_text(encoding='utf-8')), str(pdf_rel).replace('\\', '/')


# ---------------------------------------------------------------- 선
def air(p, pts, kind='AW', tube=True):
    """공압 선. tube=False는 배관이 아닌 길(밸브 터미널 안 덕트, 포트에 바로 조립한 소음기 · 피팅): 배관 번호 검사에서 빼고 '배관_아님.json'에 적는다."""
    c, w, dash = LINE[kind]
    p.__dict__.setdefault('wires' if tube else 'nottube', []).append((kind, list(pts)))
    d = ' '.join(f'{x:.2f},{y:.2f}' for x, y in pts)
    p.add(f'<polyline points="{d}" fill="none" stroke="{c}" stroke-width="{w}"' + (f' stroke-dasharray="{dash}"' if dash else '') + '/>')


def seg(p, pts, w=SW, color='#000', dash=None, fill='none'):
    d = ' '.join(f'{x:.2f},{y:.2f}' for x, y in pts)
    p.add(f'<polyline points="{d}" fill="{fill}" stroke="{color}" stroke-width="{w}"' + (f' stroke-dasharray="{dash}"' if dash else '') + '/>')


def dot(p, x, y, kind='AW'):
    p.add(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="1.8" fill="{LINE[kind][0]}"/>')


def _mark(p, x, y, no, dia):
    p.__dict__.setdefault('labels', []).append((x, y)); p.__dict__.setdefault('tubes', []).append((no, dia))
    seg(p, [(x - 2.8, y + 2.8), (x + 2.8, y - 2.8)])


def tube(p, x, y, no, dia):
    """세로 배관 번호: 사선 + 왼쪽 세로 글 배관 번호, 오른쪽 튜브 바깥지름 ."""
    _mark(p, x, y, no, dia)
    p.t(x - 4.6, y, no, F_WIRE, 'middle', -90)
    p.t(x + 5, y + 2.5, dia, F_WIRE)


def htube(p, x, y, no, dia):
    """가로 배관 번호: 선 위 가운데 번호 · 지름."""
    _mark(p, x, y, no, dia)
    p.t(x, y - 4, f'{no} · {dia}', F_WIRE, 'middle')


def arrow(p, x1, y1, x2, y2, w=SW, head=3.6):
    seg(p, [(x1, y1), (x2, y2)], w)
    a = math.atan2(y2 - y1, x2 - x1); h = head
    l = (x2 - h * math.cos(a) + h * 0.45 * math.sin(a), y2 - h * math.sin(a) - h * 0.45 * math.cos(a))
    r = (x2 - h * math.cos(a) - h * 0.45 * math.sin(a), y2 - h * math.sin(a) + h * 0.45 * math.cos(a))
    p.add(f'<path d="M{x2:.2f},{y2:.2f} L{l[0]:.2f},{l[1]:.2f} L{r[0]:.2f},{r[1]:.2f} Z" fill="#000"/>')


def tee(p, x, y, inward):
    """막힌 포트(ISO 1219-1 ⊥): 칸 가장자리 y에서 안쪽으로 5 pt 줄기 + 가로 막대."""
    y2 = y + 5 * inward
    seg(p, [(x, y), (x, y2)]); seg(p, [(x - 2.6, y2), (x + 2.6, y2)])


# ---------------------------------------------------------------- 밸브 (칸 하나 = s × s)
PX5 = {'4': 0.28, '2': 0.72, '5': 0.2, '1': 0.5, '3': 0.8}


def _sq(p, x, y, s, kind):
    """5포트 칸 내용. kind: a(코일 14 쪽 · 1→4, 2→3) · b(코일 12 쪽 · 1→2, 4→5) · c(가운데 막힘)."""
    p.add(f'<rect x="{x:.2f}" y="{y:.2f}" width="{s:.2f}" height="{s:.2f}" fill="#fff" stroke="#000" stroke-width="{SW}"/>')
    X = {k: x + v * s for k, v in PX5.items()}; t, b = y + 2, y + s - 2
    if kind == 'a':
        arrow(p, X['1'], b, X['4'], t); arrow(p, X['2'], t, X['3'], b); tee(p, X['5'], y + s, -1)
    elif kind == 'b':
        arrow(p, X['1'], b, X['2'], t); arrow(p, X['4'], t, X['5'], b); tee(p, X['3'], y + s, -1)
    elif kind == 'e':   # 5/3 가운데 배기(P53E): 4 → 5, 2 → 3, 1 막힘
        arrow(p, X['4'], t, X['5'], b); arrow(p, X['2'], t, X['3'], b); tee(p, X['1'], y + s, -1)
    else:
        for k in '42': tee(p, X[k], y, 1)
        for k in '513': tee(p, X[k], y + s, -1)


def _sq3(p, x, y, s, kind):
    """3/2 칸. 위 작동 포트 가운데, 아래 1 왼쪽 · 3 오른쪽. kind: a(작동 1→2) · n(정상 2→3, 1 막힘)."""
    p.add(f'<rect x="{x:.2f}" y="{y:.2f}" width="{s:.2f}" height="{s:.2f}" fill="#fff" stroke="#000" stroke-width="{SW}"/>')
    w_, p1, p3 = x + 0.5 * s, x + 0.25 * s, x + 0.75 * s
    if kind == 'a': arrow(p, p1, y + s - 2, w_, y + 2); tee(p, p3, y + s, -1)
    else: arrow(p, w_, y + 2, p3, y + s - 2); tee(p, p1, y + s, -1)


def solenoid(p, x, y, s, side):
    """전기 조작 + 내부 파일럿: 코일 상자(사선) + 빈 삼각(공압. 채운 삼각은 유압). side -1 왼쪽 · +1 오른쪽. 바깥 끝 x를 돌려준다."""
    h = s * 0.55; yy = y + (s - h) / 2
    px = x if side > 0 else x - 7
    p.add(f'<rect x="{px:.2f}" y="{yy:.2f}" width="7" height="{h:.2f}" fill="#fff" stroke="#000" stroke-width="{SW}"/>')
    tx = px + 3.5; ty = yy + h / 2
    p.add(f'<path d="M{tx - 1.8 * side:.2f},{ty - 2.2:.2f} L{tx - 1.8 * side:.2f},{ty + 2.2:.2f} L{tx + 2.2 * side:.2f},{ty:.2f} Z" fill="#fff" stroke="#000" stroke-width="0.5"/>')
    cx = px + 7 if side > 0 else px - 9
    p.add(f'<rect x="{cx:.2f}" y="{yy:.2f}" width="9" height="{h:.2f}" fill="#fff" stroke="#000" stroke-width="{SW}"/>')
    seg(p, [(cx, yy + h), (cx + 9, yy)])
    return cx + 9 if side > 0 else cx


def spring(p, x, y, s, side, n=14):
    """복귀 스프링(지그재그), 길이 n. 바깥 끝 x를 돌려준다."""
    ym = y + s / 2; pts = [(x, ym)]
    for i in range(1, 6): pts.append((x + side * i * n * 0.171, ym + (4 if i % 2 else -4)))
    pts.append((x + side * n, ym)); seg(p, pts)
    return x + side * n


def air_spring(p, x, y, s, side):
    """공압 스프링(파일럿 복귀): 빈 삼각 + 짧은 선."""
    ym = y + s / 2; x2 = x + side * 8
    seg(p, [(x, ym), (x2, ym)])
    p.add(f'<path d="M{x2:.2f},{ym - 3.2:.2f} L{x2:.2f},{ym + 3.2:.2f} L{x2 - side * 4.5:.2f},{ym:.2f} Z" fill="#fff" stroke="#000" stroke-width="{SW}"/>')
    return x2


HALF = 18         # K의 안 쓰는 반쪽 상자가 공압 스프링 오른쪽으로 차지하는 폭


def valve(p, x, y, code, s=22, ports=True, sp=14, coils=2):
    """밸브 기호. code = 밸브 터미널 형식 코드 J · G · E · M · K · L, 형식 미정은 '?'(coils = 코일 수). x = 이어지는 칸(J · M · K · ? 오른쪽 칸, G · E 가운데 칸)의 왼쪽. sp = 5/3 스프링 길이.
    돌려주는 값: 포트 좌표 {'4','2','1','3','5'} (이어지는 칸 기준), 코일 끝 {'14','12'}, 몸체 좌우 끝."""
    out = {}
    if code == 'L':   # 빈자리 판
        p.add(f'<rect x="{x - s:.2f}" y="{y:.2f}" width="{2 * s:.2f}" height="{s:.2f}" fill="#F4F5F7" stroke="#9AA0A6" stroke-width="0.5" stroke-dasharray="3 2"/>')
        return {'L': x - s, 'R': x + s}
    if code in ('J', 'M', 'G', 'E', '?'):
        if code == '?':          # 형식 미정: 칸 내용을 비우고 노랑 표시. 포트 다섯과 코일만 그린다
            p.add(f'<rect x="{x - s:.2f}" y="{y:.2f}" width="{2 * s:.2f}" height="{s:.2f}" fill="#FFF9DB" stroke="#000" stroke-width="{SW}" stroke-dasharray="3 2"/>')
            p.t(x, y + s / 2 + 3, '형식 🟨', F_DET, 'middle'); L_, R_ = x - s, x + s
        elif code in ('G', 'E'):   # G 5/3 가운데 막힘(P53C) · E 5/3 가운데 배기(P53E)
            _sq(p, x - s, y, s, 'a'); _sq(p, x, y, s, 'c' if code == 'G' else 'e'); _sq(p, x + s, y, s, 'b'); L_, R_ = x - s, x + 2 * s
        else:
            _sq(p, x - s, y, s, 'a'); _sq(p, x, y, s, 'b'); L_, R_ = x - s, x + s
        out.update({k: (x + v * s, y if k in '42' else y + s) for k, v in PX5.items()})
        if code in ('G', 'E'):   # 5/3 스프링 중립: 양쪽 스프링 + 코일
            spring(p, R_, y, s, 1, sp); spring(p, L_, y, s, -1, sp)
            out['14'] = solenoid(p, L_ - sp, y, s, -1); out['12'] = solenoid(p, R_ + sp, y, s, 1)
        elif code == '?':
            out['14'] = solenoid(p, L_, y, s, -1); out['12'] = solenoid(p, R_, y, s, 1) if coils == 2 else R_
        elif code == 'J':
            out['14'] = solenoid(p, L_, y, s, -1); out['12'] = solenoid(p, R_, y, s, 1)
        else:             # M: 5/2 단솔 공압 스프링
            out['14'] = solenoid(p, L_, y, s, -1); out['12'] = air_spring(p, R_, y, s, 1)
        if ports:
            for k in '42': p.t(out[k][0] + 1.5, y - 2.5, k, F_DET)
            for k in '513' if s >= 19 else '': p.t(out[k][0] + (-1.5 if k == '5' else 1.5), y + s + 8, k, F_DET, 'end' if k == '5' else 'start')      # 칸이 작으면 숫자가 옆 선에 닿는다. 터미널은 공통 배관 왼쪽에 1 · 3/5가 있다
    elif code == 'K':   # 2×3/2 상시 닫힘 중 한쪽(코일 14 · 포트 4). 안 쓰는 반쪽(코일 12 · 포트 2)은 빈 상자와 마개로 표시한다
        _sq3(p, x - s, y, s, 'a'); _sq3(p, x, y, s, 'n'); L_, R_ = x - s, x + s
        out['4'] = (x + 0.5 * s, y); out['1'] = (x + 0.25 * s, y + s); out['5'] = (x + 0.75 * s, y + s)      # 출구 4의 배기는 5, 출구 2의 배기는 3
        out['14'] = solenoid(p, L_, y, s, -1); out['12'] = air_spring(p, R_, y, s, 1)
        if ports:
            p.t(out['4'][0] + 1.5, y - 2.5, '4', F_DET)
            for k in '15': p.t(out[k][0] + 1.5, y + s + 8, k, F_DET)
        xh = out['12'] + HALF - 14; xp = xh + 7
        p.add(f'<rect x="{xh:.2f}" y="{y:.2f}" width="14" height="{s:.2f}" fill="#F4F5F7" stroke="#6B6B6B" stroke-width="0.5" stroke-dasharray="3 2"/>')
        p.t(xp, y + s / 2 + 2.5, '12', F_DET, 'middle', color=GREY); seg(p, [(xp, y), (xp, y - 12)], 0.708); plug(p, xp, y - 12)
        if ports: p.t(xp + 2, y - 2.5, '2', F_DET)
    out['L'], out['R'] = L_, R_
    return out


# ---------------------------------------------------------------- 구동기
def cylinder(p, x, y, L=70, h=18, cushion=True, rod=14, magnet=True, single=False):
    """복동 실린더(가로, 로드 오른쪽). 포트: cap(왼쪽 아래) · rod(오른쪽 아래). cushion = 양쪽 조절 쿠션(PPV).
    single = 단동 스프링 복귀: 로드 쪽 방에 스프링, 로드 쪽 포트 없음."""
    p.add(f'<rect x="{x:.2f}" y="{y:.2f}" width="{L:.2f}" height="{h:.2f}" fill="#fff" stroke="#000" stroke-width="{SW}"/>')
    px = x + L * 0.32
    p.add(f'<rect x="{px:.2f}" y="{y:.2f}" width="3" height="{h:.2f}" fill="#000"/>')
    seg(p, [(px + 3, y + h / 2), (x + L + rod, y + h / 2)], 1.6)
    if magnet:   # 자석 피스톤: 피스톤 옆 작은 상자
        p.add(f'<rect x="{px - 4:.2f}" y="{y + 3:.2f}" width="4" height="{h - 6:.2f}" fill="none" stroke="#000" stroke-width="0.5"/>')
    if single:   # 로드 쪽 방 스프링(지그재그)
        x0, x1 = px + 8, x + L - 4; n = 8; dx = (x1 - x0) / n
        pts = [(x0, y + h / 2)] + [(x0 + dx * (k + 0.5), y + 3 if k % 2 == 0 else y + h - 3) for k in range(n)] + [(x1, y + h / 2)]
        p.add('<polyline points="' + ' '.join(f'{a:.2f},{b:.2f}' for a, b in pts) + '" fill="none" stroke="#000" stroke-width="0.5"/>')
    if cushion:
        for cx in (x + 1, x + L - 6):
            p.add(f'<rect x="{cx:.2f}" y="{y + h / 2 - 4:.2f}" width="5" height="8" fill="none" stroke="#000" stroke-width="0.5"/>')
            arrow(p, cx - 1, y + h / 2 + 5.5, cx + 6, y + h / 2 - 5.5, 0.45, 2.4)
    return {'cap': (x + 6, y + h), 'rod': (x + L - 6, y + h), 'top_l': (x + L * 0.18, y), 'top_r': (x + L * 0.82, y)}


def gripper(p, x, y, L=52, h=16, rod=8):
    """공압 그리퍼(복동): 실린더 + 로드 끝 집게."""
    pt = cylinder(p, x, y, L, h, cushion=False, rod=rod)
    ex = x + L + rod; ym = y + h / 2
    seg(p, [(ex, ym - 7), (ex, ym + 7)], 1.2)
    seg(p, [(ex, ym - 7), (ex + 7, ym - 7), (ex + 7, ym - 3)], 1.0)
    seg(p, [(ex, ym + 7), (ex + 7, ym + 7), (ex + 7, ym + 3)], 1.0)
    return pt


def rotary(p, cx, cy, r=14):
    """요동 실린더(도는 각이 정해진 구동기): 반원 몸체 + 두 포트의 빈 삼각(공압) + 축과 양방향 화살 호. 온전한 원은 계속 도는 모터 · 펌프다.
    (cx, cy) = 반원 밑변 가운데에서 6 위. 포트는 밑변 둘(cap 왼쪽 · rod 오른쪽), 센서 자리는 몸체 양옆(top_l · top_r)."""
    yb = cy + 6
    p.add(f'<path d="M{cx - r:.2f},{yb:.2f} A{r},{r} 0 0 1 {cx + r:.2f},{yb:.2f} Z" fill="#fff" stroke="#000" stroke-width="{SW}"/>')
    for sx in (-1, 1):
        px = cx + sx * 8; p.add(f'<path d="M{px - 2.8:.2f},{yb:.2f} L{px + 2.8:.2f},{yb:.2f} L{px:.2f},{yb - 5:.2f} Z" fill="#fff" stroke="#000" stroke-width="0.5"/>')
    ya = yb - r; seg(p, [(cx, ya), (cx, ya - 7)], 1.4)                     # 축
    p.add(f'<path d="M{cx - 7:.2f},{ya - 1.5:.2f} A8.5,8.5 0 0 1 {cx + 7:.2f},{ya - 1.5:.2f}" fill="none" stroke="#000" stroke-width="0.6"/>')
    for sx in (-1, 1):
        p.add(f'<path d="M{cx + sx * 7.8:.2f},{ya + 0.4:.2f} l{-sx * 3.2:.2f},{-2.0:.2f} l{sx * 2.6:.2f},{-1.6:.2f} Z" fill="#000"/>')
    return {'cap': (cx - 8, yb), 'rod': (cx + 8, yb), 'top_l': (cx - r - 7, yb - 5), 'top_r': (cx + r + 7, yb - 5)}


def cyl_sensor(p, x, y_top):
    """실린더 위치 센서(자기 감지 근접 스위치, ISO 1219-1 마름모 표기). 실린더 윗면 y_top에 붙는다."""
    p.add(f'<rect x="{x - 5:.2f}" y="{y_top - 9:.2f}" width="10" height="7" fill="#fff" stroke="#000" stroke-width="0.5"/>')
    p.add(f'<path d="M{x:.2f},{y_top - 8.2:.2f} l2.6,2.7 l-2.6,2.7 l-2.6,-2.7 Z" fill="none" stroke="#000" stroke-width="0.45"/>')
    seg(p, [(x, y_top - 2), (x, y_top)], 0.5, dash='1 1')


def rot_sensor(p, x, y, cx):
    """요동 실린더 위치 센서: rotary()가 돌려준 top_l · top_r 자리에 상자를 놓고 몸체(가운데 cx) 쪽으로 짧은 점선을 잇는다."""
    p.add(f'<rect x="{x - 5:.2f}" y="{y - 3.5:.2f}" width="10" height="7" fill="#fff" stroke="#000" stroke-width="0.5"/>')
    p.add(f'<path d="M{x:.2f},{y - 2.7:.2f} l2.6,2.7 l-2.6,2.7 l-2.6,-2.7 Z" fill="none" stroke="#000" stroke-width="0.45"/>')
    d = 1 if cx > x else -1; seg(p, [(x + d * 5, y), (x + d * 7.6, y)], 0.5, dash='1 1')


def check_pilot(p, x, y, h=34, pilot_side=1, plen=30):
    """파일럿 체크 밸브(세로, 아래 → 위 자유 흐름). 입구 · 출구 · 파일럿 포트(21) 자리를 돌려준다."""
    ym = y + h / 2
    seg(p, [(x, y), (x, ym - 7)], 0.708); seg(p, [(x, ym + 3), (x, y + h)], 0.708)
    seg(p, [(x - 5.5, ym - 5), (x, ym + 3), (x + 5.5, ym - 5)])      # 시트(V, 꼭짓점 아래)
    p.add(f'<circle cx="{x:.2f}" cy="{ym - 3.6:.2f}" r="3.2" fill="#fff" stroke="#000" stroke-width="{SW}"/>')
    bx = x + pilot_side * plen
    seg(p, [(bx, ym + 1), (x + pilot_side * 3.5, ym + 1)], SW, dash='2.5 1.5')   # 파일럿(21): 볼을 시트에서 민다
    seg(p, [(x + pilot_side * 3.5, ym - 2), (x + pilot_side * 3.5, ym + 4)], 0.8)
    return {'in': (x, y + h), 'out': (x, y), 'pilot': (bx, ym + 1)}


def flow_ctrl(p, x, y, h=40, meter='out'):
    """한 방향 속도 조절 밸브: 가변 조리개 + 병렬 체크. 위가 실린더, 아래가 밸브일 때
    meter='out' 배기 조절(아래 → 위 자유, 위 → 아래 조임) · 'in' 급기 조절(위 → 아래 자유, 아래 → 위 조임)."""
    ym = y + h / 2
    seg(p, [(x, y), (x, y + h)], 0.708)
    p.add(f'<path d="M{x - 3.2:.2f},{ym - 7:.2f} Q{x + 0.6:.2f},{ym:.2f} {x - 3.2:.2f},{ym + 7:.2f}" fill="none" stroke="#000" stroke-width="{SW}"/>')
    p.add(f'<path d="M{x + 3.2:.2f},{ym - 7:.2f} Q{x - 0.6:.2f},{ym:.2f} {x + 3.2:.2f},{ym + 7:.2f}" fill="none" stroke="#000" stroke-width="{SW}"/>')
    arrow(p, x - 7, ym + 7, x + 7, ym - 7, 0.5, 2.6)
    bx = x + 13
    d = 1 if meter == 'out' else -1      # 시트 꼭짓점이 자유 흐름이 들어오는 쪽, 볼은 나가는 쪽
    seg(p, [(x, ym - d * (h / 2 - 5)), (bx, ym - d * (h / 2 - 5)), (bx, ym - d * 6)], 0.6); seg(p, [(bx, ym + d * 2), (bx, ym + d * (h / 2 - 5)), (x, ym + d * (h / 2 - 5))], 0.6)
    seg(p, [(bx - 4, ym - d * 4), (bx, ym + d * 2), (bx + 4, ym - d * 4)])
    p.add(f'<circle cx="{bx:.2f}" cy="{ym - d * 3:.2f}" r="2.6" fill="#fff" stroke="#000" stroke-width="{SW}"/>')
    dot(p, x, y + 5); dot(p, x, y + h - 5)
    p.add(f'<rect x="{x - 9:.2f}" y="{y + 1:.2f}" width="28" height="{h - 2:.2f}" fill="none" stroke="#000" stroke-width="0.45" stroke-dasharray="6 1.5 1 1.5"/>')
    return {'in': (x, y + h), 'out': (x, y)}


def silencer(p, x, y, down=True):
    """소음기(ISO 1219-1): 배기선 끝 세로 상자 + 안쪽 가로선 셋."""
    yy = y if down else y - 12
    p.add(f'<rect x="{x - 4:.2f}" y="{yy:.2f}" width="8" height="12" fill="#fff" stroke="#000" stroke-width="{SW}"/>')
    for k in (3, 6, 9): seg(p, [(x - 2.4, yy + k), (x + 2.4, yy + k)], 0.45)


def manifold_box(p, x, y, w, h):
    """구성품 경계(일점쇄선): 밸브 터미널 · 서비스 유닛처럼 한 몸으로 조립된 묶음."""
    p.add(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" fill="none" stroke="#000" stroke-width="0.5" stroke-dasharray="10 2 1.5 2"/>')


def loc_box(p, x, y, w, h, name, sub):
    """위치 경계(전장과 같은 청록 파선 + 왼쪽 위 이름)."""
    p.add(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" fill="none" stroke="#2BA59B" stroke-width="0.8" stroke-dasharray="6 3"/>')
    p.t(x + 6, y + 11, name, F_TAG, color='#13877E', weight='bold', raw=True)
    p.t(x + 6, y + 21, sub, F_DET, color='#13877E')


def regulator(p, x, y, s=26):
    """감압 밸브(ISO 1219-1, 릴리프 붙음 · 조절 스프링): 아래 입구 1 → 위 출구 2. 출구 압력 파일럿(파선)이 왼쪽에서 밀고, 오른쪽은 조절 스프링."""
    p.add(f'<rect x="{x - s / 2:.2f}" y="{y:.2f}" width="{s:.2f}" height="{s:.2f}" fill="#fff" stroke="#000" stroke-width="{SW}"/>')
    arrow(p, x + 3, y + s - 2, x + 3, y + 3)
    seg(p, [(x, y + s), (x, y + s - 4), (x + 3, y + s - 4)], SW)
    seg(p, [(x, y), (x, y + 4), (x + 3, y + 4)], SW)
    # 출구 파일럿: 출구선에서 왼쪽 아래로
    seg(p, [(x, y - 6), (x - s / 2 - 8, y - 6), (x - s / 2 - 8, y + s / 2), (x - s / 2, y + s / 2)], SW, dash='2.5 1.5')
    # 조절 스프링 (오른쪽) + 조절 화살
    ym = y + s / 2; pts = [(x + s / 2, ym)]
    for i in range(1, 5): pts.append((x + s / 2 + i * 2.6, ym + (4 if i % 2 else -4)))
    pts.append((x + s / 2 + 13, ym)); seg(p, pts)
    arrow(p, x + s / 2 + 1, ym + 7, x + s / 2 + 12, ym - 7, 0.45, 2.4)
    return {'in': (x, y + s), 'out': (x, y)}


def filter_h(p, x, y, r=13):
    """필터(ISO 1219-1): 마름모 + 흐름에 수직인 파선(거름 요소). 가로 흐름, (x, y) = 가운데. 돌려주는 값: 입구 · 출구."""
    p.add(f'<path d="M{x - r:.2f},{y:.2f} L{x:.2f},{y - r:.2f} L{x + r:.2f},{y:.2f} L{x:.2f},{y + r:.2f} Z" fill="#fff" stroke="#000" stroke-width="{SW}"/>')
    seg(p, [(x, y - r), (x, y + r)], SW, dash='2 1.5')
    return {'in': (x - r, y), 'out': (x + r, y)}


def regulator_h(p, x, y, s=26):
    """감압 밸브 가로(왼쪽 입구 1 → 오른쪽 출구 2). 출구 압력 파일럿(파선)이 위에서 밀고, 아래는 조절 스프링. x = 왼쪽 끝, y = 흐름선."""
    p.add(f'<rect x="{x:.2f}" y="{y - s / 2:.2f}" width="{s:.2f}" height="{s:.2f}" fill="#fff" stroke="#000" stroke-width="{SW}"/>')
    arrow(p, x + 2, y - 3, x + s - 3, y - 3)
    seg(p, [(x, y), (x + 4, y), (x + 4, y - 3)], SW)
    seg(p, [(x + s, y), (x + s - 4, y), (x + s - 4, y - 3)], SW)
    xp = x + s + 6
    seg(p, [(xp, y), (xp, y - s / 2 - 8), (x + s / 2, y - s / 2 - 8), (x + s / 2, y - s / 2)], SW, dash='2.5 1.5')
    p.add(f'<circle cx="{xp:.2f}" cy="{y:.2f}" r="1.4" fill="#000"/>')
    xm = x + s / 2; pts = [(xm, y + s / 2)]
    for i in range(1, 5): pts.append((xm + (4 if i % 2 else -4), y + s / 2 + i * 2.6))
    pts.append((xm, y + s / 2 + 13)); seg(p, pts)
    arrow(p, xm - 7, y + s / 2 + 12, xm + 7, y + s / 2 + 1, 0.45, 2.4)
    return {'in': (x, y), 'out': (x + s, y)}


def valve32(p, x, y, s=26, op='sol', ports=True):
    """3/2 차단 밸브. x = 포트가 붙는 오른쪽 칸 왼쪽. 포트 1 · 3 아래, 2 위.
    op='sol': 전기 조작 · 스프링 복귀(공급 밸브). op='man': 수동 조작 + 디텐트(수동 차단 · 잠금 밸브)."""
    _sq3(p, x - s, y, s, 'a'); _sq3(p, x, y, s, 'n')
    if op == 'man':
        ym = y + s / 2; xl = x - s
        seg(p, [(xl, ym), (xl - 10, ym)]); seg(p, [(xl - 10, ym - 6), (xl - 10, ym + 6)])          # 일반 수동 조작
        xr = x + s
        seg(p, [(xr, ym), (xr + 12, ym)])
        seg(p, [(xr + 2, ym - 6), (xr + 4.5, ym - 2), (xr + 7, ym - 6), (xr + 9.5, ym - 2), (xr + 12, ym - 6)])   # 디텐트
    else:
        solenoid(p, x - s, y, s, -1); spring(p, x + s, y, s, 1)
    out = {'1': (x + 0.25 * s, y + s), '2': (x + 0.5 * s, y), '3': (x + 0.75 * s, y + s)}
    if ports:
        p.t(out['2'][0] + 1.5, y - 2.5, '2', F_DET)
        for k in '13': p.t(out[k][0] + 1.5, y + s + 8, k, F_DET)
    return out


def regulator_rev(p, x, y, s=22):
    """역류 기능 감압 밸브(세로, 아래 입구 → 위 출구): 감압 밸브 + 반대 방향(위 → 아래) 자유 흐름 체크 우회, 일점쇄선 한 몸.
    호출하는 쪽이 (x, y + s) 아래 · (x, y) 위로 선을 잇는다. 돌려주는 값: 상자 위 · 아래 y."""
    regulator(p, x, y, s)
    ym = y + s / 2; yt, yb = y - 12, y + s + 8; bx = x - s / 2 - 18
    seg(p, [(x, yt), (bx, yt), (bx, ym - 2)], 0.6); seg(p, [(bx, ym + 6), (bx, yb), (x, yb)], 0.6)
    seg(p, [(bx - 4, ym + 4), (bx, ym - 2), (bx + 4, ym + 4)])          # 시트(꼭짓점 위): 위 → 아래 자유 흐름
    p.add(f'<circle cx="{bx:.2f}" cy="{ym + 3:.2f}" r="2.6" fill="#fff" stroke="#000" stroke-width="{SW}"/>')
    dot(p, x, yt); dot(p, x, yb)
    top, bot = y - 16, y + s + 12
    p.add(f'<rect x="{bx - 7:.2f}" y="{top:.2f}" width="{x + s / 2 + 16 - (bx - 7):.2f}" height="{bot - top:.2f}" fill="none" stroke="#000" stroke-width="0.45" stroke-dasharray="6 1.5 1 1.5"/>')
    return {'top': top, 'bot': bot, 'in': (x, y + s), 'out': (x, y)}


def gauge(p, x, y, r=7):
    """압력계(ISO 1219-1): 원 + 바늘 화살. (x, y) = 원 중심."""
    p.add(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r}" fill="#fff" stroke="#000" stroke-width="{SW}"/>')
    arrow(p, x - r * 0.55, y + r * 0.55, x + r * 0.6, y - r * 0.6, 0.45, 2.4)


def pswitch(p, x, y):
    """압력 스위치: 상자 안 압력계 원 + 바늘. (x, y) = 아래 가운데(배관이 닿는 곳)."""
    p.add(f'<rect x="{x - 11:.2f}" y="{y - 22:.2f}" width="22" height="22" fill="#fff" stroke="#000" stroke-width="{SW}"/><circle cx="{x:.2f}" cy="{y - 11:.2f}" r="6" fill="none" stroke="#000" stroke-width="0.5"/>')
    seg(p, [(x - 4, y - 7), (x + 4, y - 15)], 0.5)


def regulator_prop(p, x, y, s=26, ports=True):
    """비례 감압 밸브(전기 신호로 출구 압력을 정함): 감압 밸브의 조절 스프링 자리에 비례 코일(사선 + 화살). 아래 1 → 위 2, 오른쪽 아래 3 배기.
    압력을 만드는 중의 상태로 그린다. 전원이 꺼졌을 때(배기 · 마지막 값 유지)는 제품마다 다르니 데이터시트를 보고 설명 줄에 적는다.
    돌려주는 값: 입구 · 출구 · 배기 · 코일 끝."""
    p.add(f'<rect x="{x - s / 2:.2f}" y="{y:.2f}" width="{s:.2f}" height="{s:.2f}" fill="#fff" stroke="#000" stroke-width="{SW}"/>')
    arrow(p, x + 3, y + s - 2, x + 3, y + 3); seg(p, [(x, y + s), (x, y + s - 4), (x + 3, y + s - 4)]); seg(p, [(x, y), (x, y + 4), (x + 3, y + 4)])
    seg(p, [(x, y - 6), (x - s / 2 - 8, y - 6), (x - s / 2 - 8, y + s / 2), (x - s / 2, y + s / 2)], SW, dash='2.5 1.5')      # 출구 압력 되먹임
    xc, ym = x + s / 2, y + s / 2; h = s * 0.5
    p.add(f'<rect x="{xc:.2f}" y="{ym - h / 2:.2f}" width="14" height="{h:.2f}" fill="#fff" stroke="#000" stroke-width="{SW}"/>'); seg(p, [(xc, ym + h / 2), (xc + 14, ym - h / 2)]); arrow(p, xc + 1, ym + h / 2 + 4, xc + 14, ym - h / 2 - 4, 0.45, 2.4)
    tee(p, x + s / 2 - 5, y + s, -1)
    if ports: p.t(x + 1.5, y - 2.5, '2', F_DET); p.t(x - 6, y + s + 8, '1', F_DET); p.t(x + s / 2 - 3.5, y + s + 8, '3', F_DET)
    return {'1': (x, y + s), '2': (x, y), '3': (x + s / 2 - 5, y + s), 'coil': (xc + 14, ym)}


def ejector(p, x, y, w=44, h=24):
    """진공 이젝터: 상자 안 좁아졌다 넓어지는 노즐. 왼쪽 1 공급 · 오른쪽 3 배기 · 아래 가운데 V 진공. (x, y) = 왼쪽 위."""
    ym, xt = y + h / 2, x + w * 0.45
    p.add(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w}" height="{h}" fill="#fff" stroke="#000" stroke-width="{SW}"/>')
    for d in (-1, 1): seg(p, [(x, ym + d * 7), (xt - 3, ym + d * 1.6)]); seg(p, [(xt + 3, ym + d * 2.2), (x + w, ym + d * 7)])
    seg(p, [(xt, y + h), (xt, ym + 2)], SW)
    return {'1': (x, ym), '3': (x + w, ym), 'V': (xt, y + h)}


def vacuum_cup(p, x, y):
    """흡착 패드. (x, y) = 위 배관이 닿는 곳."""
    seg(p, [(x, y), (x, y + 6)], 0.708); p.add(f'<path d="M{x - 11:.2f},{y + 15:.2f} Q{x - 9:.2f},{y + 6:.2f} {x:.2f},{y + 6:.2f} Q{x + 9:.2f},{y + 6:.2f} {x + 11:.2f},{y + 15:.2f}" fill="none" stroke="#000" stroke-width="1"/>')


def nozzle(p, x, y):
    """분사 노즐. (x, y) = 아래 배관이 닿는 곳. 위로 좁아진다."""
    p.add(f'<path d="M{x - 8:.2f},{y:.2f} L{x - 3:.2f},{y - 22:.2f} L{x + 3:.2f},{y - 22:.2f} L{x + 8:.2f},{y:.2f} Z" fill="#fff" stroke="#000" stroke-width="{SW}"/>')


def plug(p, x, y, horiz=False):
    """막은 포트(마개): 굵은 짧은 막대."""
    if horiz: seg(p, [(x, y - 4), (x, y + 4)], 1.6)
    else: seg(p, [(x - 4, y), (x + 4, y)], 1.6)


# ---------------------------------------------------------------- 전장도면 참조
def eaddr(key, unit=None, prefer=None):
    """전장도면 주소(쪽, 열, 문서 종류, PDF 쪽 순번). 장치 · I/O 쪽 먼저, 목차 · 위치 · I/O 목록 · 요약표는 다른 곳이 없을 때만.
    unit: 쪽 제목에 그 유닛이 있는 것만(같은 태그가 유닛마다 있을 때). prefer: 제목에 이 글이 있는 쪽을 먼저."""
    rs = EREF['refs'].get(key, [])
    if unit: rs = [r for r in rs if re.search(rf'(?<![A-Za-z0-9]){re.escape(unit)}(?![0-9])', r['title'])]
    bad = lambda r: r.get('doc') in ('TOC', 'COVER', 'SPEC') or 'Index' in r['title'] or not r['title']
    good = [r for r in rs if not bad(r) and r.get('doc') not in ('LAY', '') and 'I/O 목록' not in r['title'] and '요약표' not in r['title']]
    if prefer: good = [r for r in good if prefer in r['title']] or good
    rs = good or [r for r in rs if not bad(r)]
    if not rs: return None
    r = rs[0]
    return r['page'], r['col'], r.get('doc', ''), EREF['page_idx'][str(r['page'])]


def eref(p, x, y, ref, doc=None, anchor='start', size=F_DET, prefix='E', unit=None, prefer=None):
    """전장도면 주소를 초록 링크로: 'E&PLC/330.1'. 글 폭을 돌려준다. load_elec()를 부르지 않았으면(전장도면이 아직 없음) 아무것도 그리지 않는다."""
    if EREF is None or '🟨' in ref: return 0      # 채널 미정이면 주소도 없다
    a = eaddr(ref, unit, prefer)
    if not a:
        p.__dict__.setdefault('emiss', []).append(ref)
        p.t(x, y, f'{prefix} 🟨', size, anchor, color=GREY, raw=True); return text_len(f'{prefix} 🟨', size)
    pg, col, dk, idx = a
    s = f'{prefix}&{dk or doc or ""}/{pg}.{col}'
    p.__dict__.setdefault('erefs', []).append(dict(text=s, key=ref, idx=idx, page=pg))
    p.add(f'<a href="{esc(EPDF)}#page={idx + 1}"><text x="{x:.2f}" y="{y:.2f}" font-size="{size}" text-anchor="{anchor}" fill="{GREEN}">{esc(s)}</text></a>')
    return text_len(s, size)


def desc(p, x, y, tag, lines, photo=None, ph_h=46, ph_w=60, anchor='start'):
    """부품 설명 블록: 장치명 굵게 → 정격 → 용도 · 설치 → 형번 → 제조사 → 목적. 사진은 블록 오른쪽."""
    if not isinstance(tag, str) or not tag.strip(): raise TypeError(f'{p.no}쪽 설명 블록의 장치명이 글이 아니다: {tag!r}')
    p.t(x, y, tag, F_TAG, anchor)
    yy = y + 12
    for s in lines:
        if isinstance(s, dict):   # 채널 줄: dict(t=글, key=전장 키, doc=문서 종류) → 파랑 글 + 초록 주소
            w = text_len(s['t'], F_DET); p.t(x, yy, s['t'], F_DET, anchor, color=BLUE)
            if s.get('key'): eref(p, x + w + 5, yy, s['key'], s.get('doc'), unit=s.get('unit'), prefer=s.get('prefer'))
        elif isinstance(s, tuple):   # (글, 전장 키, 문서 종류)
            lab, key, doc, *rest = s
            w = text_len(lab, F_DET); p.t(x, yy, lab, F_DET, anchor)
            eref(p, x + w + 4, yy, key, doc, unit=rest[0] if rest else None, prefer=rest[1] if len(rest) > 1 else None)
        else: p.t(x, yy, s, F_DET, anchor)
        yy += 10
    return yy


def desc_w(tag, lines):
    """설명 블록 폭(주소 링크 몫 48 pt 포함)."""
    w = text_len(tag, F_TAG)
    for s in lines:
        if isinstance(s, dict): w = max(w, text_len(s['t'], F_DET) + (53 if s.get('key') else 0))
        elif isinstance(s, tuple): w = max(w, text_len(s[0], F_DET) + 52)
        else: w = max(w, text_len(s, F_DET))
    return w


def desc_h(lines):
    """장치명 줄 위 끝부터 마지막 줄 아래 끝까지(기준선 기준 y-8 ~ y+12+10(n-1)+2)."""
    return 22 + 10 * (len(lines) - 1)


def blk(p, x, y, tag, lines, side='start', bottom=None):
    """장치 바로 옆 설명 블록. side='end'면 블록 오른쪽 끝이 x. bottom이 있으면 마지막 줄 기준선을 그 y에 맞춘다(위로 쌓음).
    돌려주는 값: (왼쪽 x, 장치명 기준선 y, 폭, 마지막 줄 다음 y)."""
    if not isinstance(tag, str): raise TypeError(f'{p.no}쪽 설명 블록의 장치명이 글이 아니다: {tag!r}')
    w = desc_w(tag, lines)
    if bottom is not None: y = bottom - 12 - 10 * (len(lines) - 1)
    x0 = x - w if side == 'end' else x
    yy = desc(p, x0, y, tag, lines)
    p.__dict__.setdefault('blocks', []).append((round(x0, 1), round(y - 9, 1), round(x0 + w, 1), round(yy - 7, 1), tag))
    return x0, y, w, yy
