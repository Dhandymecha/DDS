"""공압도면 쪽 짜기: 표지 · 사양표 · 목차 · 공급 계통 · 밸브 한 줄 · 밸브 터미널(회로 + 자리표) · 부품 목록 · 배관 목록.

기호는 pdraw.py, 도곽 · 링크는 iec_lib.py. 여기 함수는 회로를 표준 배치로 그리면서 배관 번호 · 장치 · PLC 채널을 book에 등록하고,
finish()가 등록한 것끼리 어긋남이 없는지(번호 겹침 · 지름 다름 · 목록에 빠진 장치 · 겹친 채널) 본다.

    from pbook import PBook, column, terminal, supply, supply_branch, lists, finish
"""
import collections, json, math, re, sys
from pathlib import Path
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8')      # 한글 윈도 콘솔(cp949)에서 🟨를 찍다가 멈추지 않게
import iec_lib as L
import book_style as S
import pdraw as D
from iec_lib import Book, F_TAG, F_DET, F_WIRE, GREY, text_len
from pdraw import air, seg, dot, tube, htube, valve, desc, eref, blk

BOTTOM = 790                       # 표가 넘지 않아야 할 y (표제란 위)
ORANGE, TEAL, INK = '#E85A1E', '#2BA59B', '#2E3238'
COILS = {'J': 2, 'G': 2, 'E': 2, 'M': 1, 'K': 1}      # 형식별 그리는 코일 수. 형식 미정 '?'는 준 만큼
TERM_PITCH = (112, 78)             # 밸브 터미널 자리 간격(처음 값, 줄일 수 있는 끝). 자리가 넘치면 작업 스크립트에서 import pbook 뒤 아래 두 값을 같이 줄인다
TERM_SYMBOL = (22, 20)             # 밸브 터미널 밸브 칸 크기(큰 것부터 해 본다). 14자리 예: pbook.TERM_SYMBOL, pbook.TERM_PITCH = (22, 20, 16), (112, 66)
VNAME = {'J': '5/2 쌍안정', 'M': '5/2 단솔', 'G': '5/3 가운데 막힘', 'E': '5/3 가운데 배기', 'K': '2×3/2 상시 닫힘', 'L': '빈자리 판', '?': '형식 🟨'}


class PBook(Book):
    """공압도면 한 권. units = {'A1': 'A1 투입 문'}(쪽 이름 · 위치 상자에 쓴다), photos = 제품 사진 폴더(없는 사진은 회색 상자, 받는 도구는 tools/get_photo.py)."""

    def __init__(self, project, func, rev, date, units, design='', main='MA', loc='LOC', photos=None):
        super().__init__(dict(date=date, design=design, project=project, func=func, group=main, loc=loc, doc='PNE', rev=rev, total=0, kind='공압도면'))
        self.units, self.loc, self.main, self.photo_dir = units, loc, main, Path(photos) if photos else None
        self.tubes, self.parts, self.todo, self.channels, self.devices, self.issues, self.toc, self.nophoto, self.judged = {}, [], [], {}, {}, [], None, {}, {}

    def new(self, no, title, grp=None, doc='PNE', loc=None):
        """새 쪽. grp = ++ 칸(유닛), loc = + 칸('' 이면 비움), doc = & 칸(COVER · SPEC · TOC · PNE · LAY)."""
        p = self.page(no, '', '', title); p.grp = grp or self.main; p.loc = self.loc if loc is None else loc; p.doc = doc; return p

    def front(self, no, title, doc='PNE', grp=None):
        """장소가 없는 쪽(표지 · 목록 · 중간 표지)."""
        return self.new(no, title, grp, doc, '')

    def bad(self, kind, what, page=''): self.issues.append({'종류': kind, '내용': what, '쪽': str(page)})

    def accept(self, tag, why):
        """'회로 확인' 지적 하나를 판정했을 때 적는다. tag = 지적 글에서 쌍점 앞의 이름('++A1+LOC-Y1', 터미널은 '++A2+LOC-Y1 자리 02'), why = 누가 무엇을 보고 그대로 두기로 했는지.
        번호 겹침 · 빠진 장치 같은 다른 지적에는 적용되지 않는다. 판정은 회로_판정.json에 남고 검사 때마다 다시 찍힌다."""
        if len(str(why).strip()) < 10: raise ValueError('판정에는 누가 무엇을 근거로 정했는지 적는다')
        self.judged[tag] = why

    def T(self, no, dia, frm, to, page):
        """배관 하나를 목록에 올린다. 같은 번호를 다른 구간이나 다른 지름으로 다시 올리면 어긋남으로 적는다."""
        o = self.tubes.setdefault(no, dict(no=no, dia=dia, frm=frm, to=to, pages=set()))
        if (o['dia'], o['frm'], o['to']) != (dia, frm, to): self.bad('배관 번호 겹침', f"{no}: {o['frm']} → {o['to']} {o['dia']} / {frm} → {to} {dia}", page)
        o['pages'].add(page)

    def P(self, unit, tags, name, model, maker, page, qty=None, note=''):
        """부품 목록 한 줄. tags = '-MA1' 또는 ['-B1', '-B2'](앞의 +위치 없이). qty를 비우면 태그 수."""
        tags = [tags] if isinstance(tags, str) else list(tags)
        self.parts.append(dict(unit=unit, tags=tags, name=name, model=model, maker=maker, qty=qty or len(tags), page=page, note=note))

    def Y(self, where, what, src='', owner=''):
        """🟨 목록 한 줄: 위치 · 미정 내용 · 볼 자료 · 담당."""
        self.todo.append({'위치': where, '내용': what, '볼 자료': src, '담당': owner})

    def dev(self, unit, tag, page): self.devices.setdefault((unit, tag), page)

    def ch(self, channel, device, page):
        """PLC 채널 하나에 장치 하나. 다른 장치가 같은 채널을 쓰면 어긋남으로 적는다. 채널을 아직 모르면 '🟨'로 준다: 겹침은 보지 않고 🟨 목록에 올린다."""
        if '🟨' in channel:
            if not any(t['위치'] == device and t['내용'] == 'PLC 채널' for t in self.todo): self.Y(device, 'PLC 채널', '전장도면 · I/O 목록', '전장')
            return
        o = self.channels.setdefault(channel, device)
        if o != device: self.bad('PLC 채널 겹침', f'{channel}: {o} / {device}', page)

    def full(self, unit, tag): return f'++{unit}+{self.loc}{tag}'


# ---------------------------------------------------------------- 작은 도구
def photo_name(model):
    """형번 → 사진 파일 이름(확장자 앞). tools/get_photo.py의 safe()와 같은 규칙."""
    return re.sub(r'[\\/:*?"<>|\s]+', '_', str(model).strip()).strip('_.')


def pic(p, file, x, y, w=70, h=44):
    """제품 사진. file = 형번 또는 파일 이름. None이면 그리지 않고, 사진 폴더에 없으면 회색 상자 '사진 🟨'를 두고 사진_없음.json에 적는다."""
    if file is None: return
    d = p.book.photo_dir; f = next((q for q in ([d / file] if Path(file).suffix.lower() in ('.png', '.jpg', '.jpeg') else []) + [d / (photo_name(file) + e) for e in ('.png', '.jpg')] if q.is_file()), None) if d and file else None
    if f: p.photo(f.name, f, x, y, h=h, w=w); return
    p.book.nophoto.setdefault(file or '(형번 없음)', set()).add(p.no)
    p.add(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w}" height="{h}" fill="#F4F5F7" stroke="#9AA0A6" stroke-width="0.5"/>')
    p.t(x + w / 2, y + h / 2 + 3, '사진 🟨', F_DET, 'middle', color=GREY)


def unit_box(p, x=30, y=52, w=1120, h=733, unit=None, sub=None):
    """위치 상자 ++유닛+위치."""
    b = p.book; u = unit or p.grp
    D.loc_box(p, x, y, w, h, f'++{u}+{b.loc}', sub or b.units.get(u, ''))


def supply_in(p, x0, y0, pts, no, dia, target, key):
    """쪽 밖 공급이 왼쪽에서 가로로 들어온다(행선 글이 세로 배관 · 기호를 지나지 않게). (x0, y0) = 화살표 자리, pts = 이어질 점들. 위로 꺾는 x는 행선 글 끝보다 오른쪽에 둔다(x0 + 150이면 넉넉하다).
    밸브를 거치지 않고 공급을 바로 받는 장치(이오나이저 · 상시 분사)에도 쓴다: 마지막 점을 장치 입구에 두고 b.dev · blk로 장치를 적는다. 배관은 supply()가 이미 올렸으니 b.T는 부르지 않는다."""
    p.xref(x0, y0, 'in_right', f'{no} · {dia}', target, key=key)
    air(p, [(x0, y0)] + list(pts), 'AS')


def supply_branch(p, src, taps, x0=120, y=744):
    """유닛 안 공급 가르기. src = dict(no, dia, target, key), taps = [((x1, y1), 배관 번호, 지름, 받는 곳)] 왼쪽부터.
    마지막 가지는 선 끝에서 꺾어 올라가고, 앞 가지마다 접속점을 찍는다."""
    b = p.book; xs = [t[0][0] for t in taps]
    assert xs == sorted(xs) and len(taps) > 1, '가지는 왼쪽부터 두 개 이상'
    supply_in(p, x0, y, [(xs[-2], y)], src['no'], src['dia'], src['target'], src['key'])
    for (x1, y1), no, dia, to in taps[:-1]:
        dot(p, x1, y, 'AS'); air(p, [(x1, y), (x1, y1)], 'AS'); tube(p, x1, (y1 + y) / 2 + 4, no, dia); b.T(no, dia, f"{src['no']} 가지", to, p.no)
    (x1, y1), no, dia, to = taps[-1]
    air(p, [(xs[-2], y), (x1, y), (x1, y1)], 'AS'); htube(p, (xs[-2] + x1) / 2, y, no, dia); b.T(no, dia, f"{src['no']} 가지", to, p.no)


def coil_label(p, x, y, key, tag, ch, lab, an):
    """코일 표기: 코일 끝 바깥쪽으로(14 왼쪽 · 12 오른쪽). an은 코일 끝에서 본 14 · 12 글 자리."""
    p.t(x + (4.5 if an == 'start' else -4.5), y - 6, key, F_DET, 'middle')
    an2 = 'end' if key == '14' else 'start'; xx = x + (6 if key == '14' else -6)
    p.t(xx, y - 46, tag, F_TAG, an2); p.t(xx, y - 36, f'{ch} {lab}', F_DET, an2, color=D.BLUE); eref(p, xx, y - 26, ch, 'PLC', an2)


# ---------------------------------------------------------------- 밸브 한 줄: 구동기(위) → 부속 → 작동 배관 → 밸브 → 공급 · 배기(아래)
def column(p, X, *, valve, cyl=None, sens=(), check=None, flow=None, lrs=None, vflow=None, meter='out', sync=None, sup=None, dia='ø6', pilot='ø4',
           CL=300, rod=40, cy=206, vy=None, ccx=None, vfx=None, ytube=440):
    """밸브 하나와 구동기 하나를 세로 한 줄로 그린다. X = 밸브 가운데. 유닛은 p.grp에서 읽는다.

    valve = dict(tag='-Y1', code='E', coils=[(코일 태그, 채널, 뜻)] 14 먼저, lines=[설명 줄], photo=None)   형식을 모르면 code='?'
    cyl   = dict(tag='-MA1', lines=[…], photo=None, cushion=True, single=False)   None이면 예비 밸브(작동 포트 막음)
    sens  = [dict(tag='-B1', ch='1.01X00', label='열림', end='rod' | 'cap', lines=[…], photo=None)]
    check = 파일럿 체크 설명 줄(실린더 두 포트에 단다. 복동만)   → -MA1-VA1 · -MA1-VB1. pilot = 파일럿 튜브 지름
    flow  = 속도 조절 설명 줄(실린더 포트마다 단다)              → -MA1-VA{n} · -MA1-VB{n}
    lrs   = dict(port='2' | '4', lines=[…]) 작동 배관 역류 감압  → -MA1-V{A|B}{n}, vflow가 있으면 -Y1-V{포트}1
    vflow = T 분기 앞 인라인 속도 조절 설명 줄(여러 실린더가 같이 씀) → -Y1-V4{n} · -Y1-V2{n}
    meter = 'out' 배기 조절(복동 기본) · 'in' 급기 조절(단동 전진 등). flow · vflow 기호의 체크 방향
    sync  = dict(tag='-MA2', lines=[…], photo=None, x=실린더 왼쪽) 같은 배관에서 T로 가른 둘째 실린더. flow는 두 실린더에 모두 단다
    sup   = dict(no, dia, target, key, x0) 쪽 밖 공급. 유닛 안에서 가르면 비우고 돌려받은 v['sup']을 supply_branch에 넘긴다
    lines에는 글 또는 (글, 전장 키, 문서 종류)를 넣는다. 돌려주는 값: 포트 좌표와 'sup'."""
    b, unit, s, no = p.book, p.grp, 34, p.no
    vtag, code, coils = valve['tag'], valve['code'], valve['coils']; vt = vtag.lstrip('-'); single = bool(cyl and cyl.get('single'))
    err = lambda t: ValueError(f'{unit}{vtag}: {t}')
    if code == '?':
        if len(coils) not in (1, 2): raise err('코일은 1개나 2개')
        b.Y(b.full(unit, vtag), '밸브 형식', '주문 코드 · 명판 · 회로 요구', '설계')
    elif len(coils) != COILS.get(code, -1): raise err(f'형식 {code}는 코일 {COILS.get(code)}개인데 {len(coils)}개를 줬다')
    if not cyl and (sens or check or flow or lrs or vflow or sync): raise err('구동기(cyl) 없이 센서나 부속을 줬다')
    if single and check: raise err('단동 실린더에는 파일럿을 딸 반대쪽 배관이 없어 파일럿 체크를 그리지 않는다')
    if lrs and lrs['port'] not in ('4',) + (() if single or code == 'K' else ('2',)): raise err(f"감압을 달 포트 {lrs['port']}에 배관이 없다")
    if code == 'K' and cyl and not single: raise err('K(2×3/2)는 한쪽만 그리므로 단동 실린더(single=True)에만 쓴다')
    if sync and check: raise err('sync와 check를 함께 그리지 못한다. 실린더마다 붙는 체크는 pdraw 함수로 직접 그린다')
    if sync and lrs and not vflow: raise err('sync에서 감압은 T 앞에 둔다. vflow와 함께 준다')
    if check and code == 'G': b.bad('회로 확인', f'{b.full(unit, vtag)}: 5/3 가운데 막힘(G)과 파일럿 체크를 함께 썼다. 중립에서 체크 앞 압력이 빠지지 않는다', no)
    F = lambda t: b.full(unit, t)
    vy = vy or (665 if vflow else 590); b.dev(unit, vtag, no)
    v = D.valve(p, X - s / 2 if code in ('G', 'E') else X, vy, code, s, coils=len(coils))
    if cyl:
        ct = cyl['tag']; b.dev(unit, ct, no); cu = cyl.get('cushion', True)
        cx0 = (ccx if ccx is not None else X) - CL / 2
        cp = D.cylinder(p, cx0, cy, CL, 32, cushion=cu, rod=rod, single=single)
        bx, by, bw, _ = blk(p, cx0 + 30, 0, f'+{b.loc}{ct}', cyl['lines'], bottom=cy - 14)
        if any(q['end'] == 'rod' for q in sens) and bx + bw >= cx0 + CL - 24:
            raise ValueError(f'{unit}{ct}: 실린더 설명이 로드 쪽 센서 설명과 겹친다. 줄을 나누거나 CL을 {math.ceil(bx + bw - cx0 + 26)} 이상으로 늘린다')
        pic(p, cyl.get('photo'), bx, by - 58)
        for k, q in enumerate(sens):
            rodside = q['end'] == 'rod'; sx = cx0 + CL - 22 if rodside else cx0 + 22; an = 'start' if rodside else 'end'
            D.cyl_sensor(p, sx, cy); b.dev(unit, q['tag'], no); b.ch(q['ch'], F(q['tag']), no)
            sb = blk(p, sx + 8 if rodside else sx - 8, 0, f"+{b.loc}{q['tag']}", [dict(t=f"{q['ch']} {q['label']}", key=q['ch'], doc='PLC')] + list(q.get('lines', ())), side=an, bottom=cy - 14)
            if q.get('photo') is not None: pic(p, q['photo'], sb[0] + sb[2] - 70 if an == 'end' else sb[0], sb[1] - 58)
        yC = cp['cap'][1]; SD = [('A', '4', 1)] + ([] if single else [('B', '2', -1)])      # (실린더 포트, 밸브 포트, 바깥 방향)
        C = [(ct, {'A': cp['cap'][0], 'B': cp['rod'][0]})]
        if sync:
            t2 = sync['tag']; b.dev(unit, t2, no); c2 = D.cylinder(p, sync['x'], cy, CL, 32, cushion=cu, rod=rod, single=single)
            bx, by, _, _ = blk(p, sync['x'] + 30, 0, f'+{b.loc}{t2}', sync['lines'], bottom=cy - 14); pic(p, sync.get('photo'), bx, by - 58); C.append((t2, {'A': c2['cap'][0], 'B': c2['rod'][0]}))
        ends, dst, cnt, chk = {}, {}, 0, {}
        for i, (tg, xs) in enumerate(C):
            for a, _, d in SD: p.t(xs[a] + 4 * d, yC - 4, a, F_DET, 'start' if d > 0 else 'end'); ends[i, a] = (xs[a], yC); dst[i, a] = f'{F(tg)} 포트 {a}'      # dst = 튜브가 꽂히는 곳. 포트에 부속이 붙으면 그 부속
        if check:
            cnt += 1
            for a, _, d in SD:
                x = C[0][1][a]; seg(p, [(x, yC), (x, yC + 12)], 0.708); chk[a] = D.check_pilot(p, x, yC + 12, 44, pilot_side=d)
                t = f'{ct}-V{a}1'; b.dev(unit, t, no); blk(p, x - 14 * d, yC + 24, t, check, side='end' if d > 0 else 'start')
                p.t(chk[a]['pilot'][0] + 3 * d, chk[a]['pilot'][1] - 4, '21', F_DET, 'start' if d > 0 else 'end'); ends[0, a] = (x, yC + 56); dst[0, a] = F(t)
        if flow:
            cnt += 1
            for i, (tg, xs) in enumerate(C):
                for a, _, d in SD:
                    x, y0 = ends[i, a]; seg(p, [(x, y0), (x, y0 + 14)], 0.708); D.flow_ctrl(p, x, y0 + 14, 50, meter)
                    t = f'{tg}-V{a}{cnt}'; b.dev(unit, t, no); blk(p, x - 14 if d > 0 else x + 26, y0 + 28, t, flow, side='end' if d > 0 else 'start'); ends[i, a] = (x, y0 + 64); dst[i, a] = F(t)
        # 밸브 쪽 끝: (좌표, 배관 번호, 보내는 곳). T 분기 앞 부속이 있으면 그 출구로 바뀐다
        out = {k: (v[k], f'{unit}.{vt}:{k}', f'{F(vtag)} 포트 {k}') for _, k, _ in SD}
        if vflow:      # 속도 조절은 코일 글(vy-54 ~ vy-24) 위에 놓는다. 감압이 있는 포트만 코일 글 바깥쪽으로 돌아 올라간다
            lp = lrs['port'] if lrs else None; wc = max(max(text_len(tg, F_TAG), text_len(f'{c} {lab}', F_DET), 46) for tg, c, lab in coils)
            gt = vy - 160 if lrs else min(vy - 118, vy - 80 - 10 * len(vflow)); gb = gt + 40 if lrs else gt + 44; far = lambda k: abs(v['14' if k == '4' else '12'] - v[k][0]) - 6 + wc + 90      # 90 = 배관 번호 글 + 감압 상자 왼쪽 절반
            off = dict(zip('42', vfx)) if vfx else {k: max(190, far(k)) if k == lp else 60 for k in '42'}
            for _, k, d in SD:
                xf = v[k][0] - d * off[k]; (_, nv, fv) = out[k]; t = f"{vtag}-V{k}{2 if k == lp else 1}"; b.dev(unit, t, no)
                if k == lp:
                    yh = vy - 14; yr = yh - 44; lt = f'{vtag}-V{k}1'; b.dev(unit, lt, no); nm = f'{unit}.{lt[1:]}:2'
                    air(p, [v[k], (v[k][0], yh), (xf, yh), (xf, yr + 22)], 'AW'); D.regulator_rev(p, xf, yr, 22)
                    blk(p, xf + 34 if d < 0 else xf - 40, yr + 8, lt, lrs['lines'], side='start' if d < 0 else 'end'); b.T(nv, dia, fv, f'{F(lt)} 포트 1', no)
                    air(p, [(xf, yr), (xf, gb)], 'AW'); tube(p, xf, (yr - 12 + gb) / 2, nm, dia); b.T(nm, dia, f'{F(lt)} 포트 2', f'{F(t)} 포트 1', no)
                else:
                    yh = vy - 60; air(p, [v[k], (v[k][0], yh), (xf, yh), (xf, gb)], 'AW'); b.T(nv, dia, fv, f'{F(t)} 포트 1', no)
                htube(p, xf + d * 63 if k == lp else (v[k][0] + xf) / 2, yh, nv, dia); D.flow_ctrl(p, xf, gt, gb - gt, meter)
                blk(p, xf - 14 if d > 0 else xf + 26, gt + 8, t, vflow, side='end' if d > 0 else 'start')
                out[k] = ((xf, gt), f'{unit}.{t[1:]}:2', f'{F(t)} 포트 2')
        yl = {'A': 470, 'B': 486} if vflow else {'A': 498, 'B': 514}
        if lrs and not vflow and lrs['port'] == '4': yl = {'A': 514, 'B': 498}
        num = {}
        for a, k, d in SD:
            (px, py), n, frm = out[k]; x = C[0][1][a]
            if lrs and not vflow and lrs['port'] == k:      # 밸브 → 감압(역류) → 속도 조절 · 체크 → 실린더
                yr = 448; lt = f'{ct}-V{a}{cnt + 1}'; b.dev(unit, lt, no); nm = f'{unit}.{lt[1:]}:2'
                air(p, [ends[0, a], (x, yr)], 'AW'); D.regulator_rev(p, x, yr, 22); air(p, [(x, yr + 22), (x, yl[a]), (px, yl[a]), (px, py)], 'AW')
                tube(p, x, 498, n, dia); b.T(n, dia, frm, f'{F(lt)} 포트 1', no); blk(p, x + 31 if d < 0 else x - 40, yr + 8, lt, lrs['lines'], side='start' if d < 0 else 'end')
                n, frm = nm, f'{F(lt)} 포트 2'; tube(p, x, 405, n, dia)
            else:
                air(p, [ends[0, a], (x, yl[a]), (px, yl[a]), (px, py)], 'AW'); tube(p, x, ytube, n, dia)
            b.T(n, dia, frm, dst[0, a] + (' · T 앞 구간 포함' if sync else ''), no); num[a] = n
            if sync:      # 둘째 실린더 가지. 점은 세 선이 실제로 만나는 곳(밸브 · 첫째 · 둘째 가운데 값)에 찍는다
                x2 = C[1][1][a]; m = sorted((px, x, x2))[1]; air(p, [ends[1, a], (x2, yl[a])] + ([(m, yl[a])] if m != x2 else []), 'AW'); dot(p, m, yl[a])
                tube(p, x2, ytube, n + '.2', dia); b.T(n + '.2', dia, f'{n} T 가지', dst[1, a], no)
                if py - max(yl.values()) > 56 and vflow: tube(p, px, (max(yl.values()) + py) / 2, n, dia)      # T 앞 구간. 글이 들어갈 길이일 때만
        if single and '2' in v: seg(p, [v['2'], (v['2'][0], v['2'][1] - 16)], 0.708); D.plug(p, v['2'][0], v['2'][1] - 16)
        if check:      # 파일럿: A 체크 ← B 배관, B 체크 ← A 배관. 접속점은 따온 곳에만
            for a, o, yy, sh in (('A', 'B', 366, 30), ('B', 'A', 384, -30)):
                (xp, yp), xo = chk[a]['pilot'], ends[0, o][0]; n = f'{unit}.{ct[1:]}-V{a}1:21'
                air(p, [(xp, yp), (xp, yy), (xo, yy)], 'AP'); dot(p, xo, yy); htube(p, (xp + xo) / 2 + sh, yy, n, pilot); b.T(n, pilot, f'{num[o]} 따옴', f"{F(f'{ct}-V{a}1')} 포트 21", no)
    else:      # 예비 밸브
        for k in '42':
            if k in v: seg(p, [v[k], (v[k][0], v[k][1] - 16)], 0.708); D.plug(p, v[k][0], v[k][1] - 16)
        p.t(X, vy - 70, '작동 포트 막음', F_DET, 'middle', color=GREY)
    x1, y1 = v['1']; v['sup'] = (x1, y1)
    if sup: supply_in(p, sup.get('x0', x1 - 200), 744, [(x1, 744), (x1, y1)], sup['no'], sup['dia'], sup['target'], sup['key'])
    for k, d in (('5', 1 if code == 'K' else -1), ('3', 1)):      # K는 배기 5가 공급 1의 오른쪽에 있다
        if k in v: xp = v[k][0]; xs = xp + d * 34; air(p, [(xp, y1), (xp, y1 + 16), (xs, y1 + 16), (xs, y1 + 24)], 'AE', tube=False); D.silencer(p, xs, y1 + 24)
    for key, (tag, c, lab) in zip(('14', '12'), coils):
        coil_label(p, v[key], vy, key, tag, c, lab, 'start' if key == '14' else 'end'); b.ch(c, F(tag), no)
    bx, by, _, _ = blk(p, v['14'] - 10, vy + s / 2 + 3, f'+{b.loc}{vtag}', valve['lines'], side='end'); pic(p, valve.get('photo'), bx - 78, by - 8)
    return v


# ---------------------------------------------------------------- 공급 계통
def supply(book, no, unit, *, inlet, service, manifold, outlets, switch=None, title=None, dia='ø10'):
    """메인 인입 → 서비스 유닛(모듈 순서대로 기호) → 공급 매니폴드 → 유닛.
    inlet = [인입 설명 줄], service = dict(tag, modules=['cut' 수동 차단 · 'filter' · 'reg' 감압 · 'gauge' · 'valve' 공급 밸브], coil=(채널, 뜻), lines, photo)
    manifold = dict(tag, lines, photo), outlets = [(출구 번호, 지름, 행선)] 또는 (출구 번호, None, '예비'). 쪽 연결 key는 SUP:P1n
    switch = dict(tag, ch, label, lines, photo) 주관 압력 스위치."""
    p = book.new(no, title or f'{book.meta["func"]} 공압 공급 계통 · 메인 인입 → 서비스 유닛 → 공급 매니폴드 → 유닛', unit)
    unit_box(p, 170, 52, 990, 430); yM, F = 236, lambda t: book.full(unit, t)
    st, mt = service['tag'], manifold['tag']; book.supply_at = F(mt); book.dev(unit, st, no); book.dev(unit, mt, no)
    BX0, s = 190, 26; x = BX0
    p.t(54, yM - 24 - 10 * len(inlet), '메인 인입', F_TAG)
    for i, t in enumerate(inlet): p.t(54, yM - 14 - 10 * (len(inlet) - i), t, F_DET)
    air(p, [(54, yM), (BX0, yM)], 'AS'); htube(p, 110, yM, 'P00', dia); book.T('P00', dia, '메인 인입', f'{F(st)} 포트 1', no)
    p.t(BX0 + 4, yM - 3, '1', F_DET)
    for m in service['modules']:
        if m in ('cut', 'valve'):      # 3/2: 아래 1로 들어가 위 2로 나온다. 다음 모듈은 출구가 내려온 점에서 잇는다(배기 3을 지나지 않게)
            vx = x + 58; q = D.valve32(p, vx, yM - s - 12, s, op='man' if m == 'cut' else 'sol'); xo = vx + s + 26
            air(p, [(x, yM), (q['1'][0], yM), q['1']], 'AS', tube=False); air(p, [q['3'], (q['3'][0], yM + 16)], 'AE', tube=False); D.silencer(p, q['3'][0], yM + 16)
            air(p, [q['2'], (q['2'][0], yM - 54), (xo, yM - 54), (xo, yM)], 'AS', tube=False); x = xo
        elif m == 'filter': q = D.filter_h(p, x + 30, yM); air(p, [(x, yM), q['in']], 'AS', tube=False); x = q['out'][0]
        elif m == 'reg': q = D.regulator_h(p, x + 14, yM, s); air(p, [(x, yM), q['in']], 'AS', tube=False); x = q['out'][0]; air(p, [(x, yM), (x + 10, yM)], 'AS', tube=False); x += 10
        elif m == 'gauge': xg = x + 10; air(p, [(x, yM), (xg + 6, yM)], 'AS', tube=False); dot(p, xg, yM, 'AS'); seg(p, [(xg, yM), (xg, yM + 17)], 0.708); D.gauge(p, xg, yM + 24); x = xg + 6
        else: raise ValueError(f'모르는 모듈 {m}')
    BX1 = x + 20; air(p, [(x, yM), (BX1, yM)], 'AS', tube=False); D.manifold_box(p, BX0, yM - 66, BX1 - BX0, 116); p.t(BX1 - 4, yM - 3, '2', F_DET, 'end')
    MX0, MX1 = 660, 1120
    if BX1 > MX0 - 70: raise ValueError('서비스 유닛 모듈이 많아 매니폴드 자리를 넘는다')
    air(p, [(BX1, yM), (MX0, yM)], 'AS'); htube(p, BX1 + 34, yM, 'P01', dia); book.T('P01', dia, f'{F(st)} 포트 2', f'{F(mt)} 입구', no)
    if switch:
        xb = 634; dot(p, xb, yM, 'AS'); air(p, [(xb, yM), (xb, yM - 46)], 'AS', tube=False); book.dev(unit, switch['tag'], no); book.ch(switch['ch'], F(switch['tag']), no); D.pswitch(p, xb, yM - 46)
        bx, by, bw, _ = blk(p, xb + 16, 0, f"+{book.loc}{switch['tag']}", [dict(t=f"{switch['ch']} {switch['label']}", key=switch['ch'], doc='PLC')] + switch['lines'], bottom=yM - 44); pic(p, switch.get('photo'), bx, by - 58)
    p.add(f'<rect x="{MX0}" y="{yM - 16}" width="{MX1 - MX0}" height="32" fill="#EEF0F2" stroke="#000" stroke-width="0.7"/>'); air(p, [(MX0, yM), (MX1 - 10, yM)], 'AS', tube=False)
    bx, by, bw, _ = blk(p, 900, 0, f'+{book.loc}{mt}', manifold['lines'], bottom=yM - 24); pic(p, manifold.get('photo'), bx + bw + 10, yM - 24 - 52, 74, 52)
    pit = (MX1 - MX0 - 48) / max(1, len(outlets) - 1)
    for i, (k, d, tgt) in enumerate(outlets):
        x = MX0 + 24 + i * pit; p.t(x + 4, yM + 12, str(k), F_DET); dot(p, x, yM, 'AS')
        if d: air(p, [(x, yM), (x, 662)], 'AS'); p.xref(x, 670, 'out_down', f'P1{k} · {d}', tgt, key=f'SUP:P1{k}', up=True); book.T(f'P1{k}', d, f'{F(mt)} 출구 {k}', tgt, no)
        else: air(p, [(x, yM), (x, yM + 24)], 'AS', tube=False); D.plug(p, x, yM + 24); p.t(x, yM + 40, tgt, F_DET, 'middle')
    c = service.get('coil'); head = [dict(t=f'{c[0]} {c[1]}', key=c[0], doc='PLC')] if c else []
    if c: book.ch(c[0], F(st), no)
    bx, by, bw, _ = blk(p, BX0, yM + 66, f'+{book.loc}{st}', head + service['lines']); pic(p, service.get('photo'), bx + bw + 12, by - 8, 64, 62)
    return p


def supply_ref(book, k, dia):
    """유닛 쪽 공급 화살표에 쓸 dict: supply()가 만든 P1k와 짝이 맞는다. supply()를 먼저 부른다."""
    return dict(no=f'P1{k}', dia=dia, target=f'{book.supply_at} 출구 {k}', key=f'SUP:P1{k}')


# ---------------------------------------------------------------- 밸브 터미널: 회로 쪽 + 실물 배치 · 자리표 쪽
def terminal(book, no, unit, vtag, *, slots, npos, sup, iface, lines, title=None, photo=None, groups=None):
    """밸브 터미널 한 대를 쪽 두 장(no 회로 PNE · no+1 실물 배치와 자리표 LAY)으로 그린다.

    slots = [dict(n=자리, code='J', unit='A2', tag='-MA1', model='형번', use='용도', kind='cyl' | 'grip' | 'rot' | 'dev' | 'spare',
                  sens=[(태그, 채널, 뜻)] 14 쪽 먼저, dia='ø4', check='파일럿 체크 형번' 또는 없음, pilot_dia='ø4', single=True면 단동(포트 4만),
                  addr=('1.11Y00', '1.11Y01') 멀티핀일 때 코일 14 · 12 출력 채널, tbd=True면 자리 🟨)]
             kind 'dev' = 포트 4 하나로 공기를 받는 장치(노즐 · 이오나이저), 'spare' = 밸브만 있고 작동 포트 막음. 적지 않은 자리는 빈자리 판 L
             형식을 모르는 밸브는 code='?', coils=1 또는 2. K는 한쪽(포트 4)만 쓰므로 단동 · dev에만 준다
    npos = 레일 자리 수, sup = dict(no, dia, target, key), lines = 터미널 설명 줄, title = 쪽 제목에 덧붙일 말
    iface = dict(name='IO-Link', port='X1 M12', ch='2.05Q1', doc='MUL', cable='W-A2-01', type='형번', bits=True, bit_tbd=True)
            멀티핀은 bits=False: ch는 '1.11Y00~Y15'처럼 표시만 하고, 자리마다 addr로 준 채널을 자리표에 적는다(없으면 🟨)
    groups = [(유닛, 첫 자리, 끝 자리)] 구동기 위치 상자. 비우면 slots의 unit이 바뀌는 곳에서 나눈다."""
    F = lambda t: book.full(unit, t); rows = {r['n']: r for r in slots}; act = {'cyl', 'grip', 'rot', 'dev'}
    code = {n: rows[n]['code'] if n in rows else 'L' for n in range(1, npos + 1)}
    if max(rows) > npos: raise ValueError(f'자리 {max(rows)}가 레일 {npos}자리를 넘는다')
    X1, LW, SP = 168, 26, 8; ncoil = lambda n: rows[n].get('coils', 2) if code[n] == '?' else COILS[code[n]]
    one = lambda r: r['kind'] == 'dev' or r['code'] == 'K' or bool(r.get('single'))      # 포트 4 하나만 쓰는 자리
    for n, r in rows.items():
        if r['kind'] not in act | {'spare'}: raise ValueError(f"자리 {n}: 모르는 kind {r['kind']}")
        if r['kind'] in ('rot', 'grip') and one(r) and not r.get('single'): raise ValueError(f'자리 {n}: 2×3/2(K) 한쪽으로는 복동 구동기를 움직이지 못한다')
        if r['kind'] == 'rot' and r.get('single'): raise ValueError(f'자리 {n}: 단동 요동 실린더는 그리지 못한다')
        if r.get('check') and (r['kind'] in ('dev', 'spare') or one(r)): raise ValueError(f'자리 {n}: 파일럿 체크는 포트 4 · 2를 모두 쓰는 구동기에만 단다')
        if r['code'] == '?': book.Y(f'{F(vtag)} 자리 {n:02d}', '밸브 형식', '주문 코드 · 명판 · 회로 요구', '설계')

    def ext(cd, s, d):      # 밸브 기호가 자리 기준점에서 왼쪽(-1) · 오른쪽(1)으로 차지하는 폭
        if cd == 'L': return 10
        if cd in 'GE': return (2 if d > 0 else 1) * s + SP + 16
        return s + (16 if d < 0 or cd in 'J?' else 8 + D.HALF if cd == 'K' else 8)

    def place(base, s):
        cx, x = {}, X1
        for n in range(1, npos + 1):
            if n > 1:
                a, z = code[n - 1], code[n]; need = ext(a, s, 1) + ext(z, s, -1) + 7
                if all(rows.get(q, {}).get('check') for q in (n - 1, n)): need = max(need, 85)      # 파일럿 배관 번호 자리
                if n in rows and n - 1 in rows and rows[n].get('unit', unit) != rows[n - 1].get('unit', unit): need = max(need, 98)      # 유닛 상자 사이
                x += LW if a == z == 'L' else max(need, 46) if a == 'L' else max(need, 56) if z == 'L' else max(base, need)
            cx[n] = x
        return cx
    # 자리 간격을 줄여 보고, 그래도 넘치면 밸브 기호를 조금 줄인다
    cx, VS, PIT = next(((c, s, w) for s in TERM_SYMBOL for w in range(TERM_PITCH[0], TERM_PITCH[1] - 1, -1) for c in [place(w, s)] if c[npos] + ext(code[npos], s, 1) <= 1126), (None, 0, 0))
    if not cx: raise ValueError(f'{vtag}: {npos}자리가 한 쪽 폭을 넘는다(5/3 밸브 · 파일럿 체크 · 2×3/2는 자리를 더 쓴다). 자리 순서는 바꾸지 말고 pbook.TERM_SYMBOL = (22, 20, 16)과 pbook.TERM_PITCH = (112, 66)을 같이 준다. 그래도 넘치면 이 함수로는 그리지 못한다')
    p = book.new(no, f'{book.meta["func"]} {book.units.get(unit, unit)} · +{book.loc}{vtag} 밸브 터미널 공압 회로' + (f' ({title})' if title else ''), unit)
    if groups is None:
        groups = []
        for n in sorted(rows):
            u = rows[n].get('unit', unit)
            if groups and groups[-1][0] == u: groups[-1][2] = n
            else: groups.append([u, n, n])
    xR = min(1146, cx[npos] + ext(code[npos], VS, 1) + 22); occ = sorted(rows); nxt = {n: next((m for m in occ if m > n), None) for n in occ}

    def twidth(r):      # 자리 위 글 묶음 폭
        if r['kind'] not in act: return text_len('예비', F_DET)
        w = [text_len(f'+{book.loc}{r["tag"]}', F_TAG)] + [text_len(t, F_DET) for t in (r.get('model', ''), r.get('use', ''), *r.get('air', ()))] + [text_len(f'{t} {lab}', F_TAG) for t, _, lab in r.get('sens', ())]
        return max(w + ([text_len(f"{r['tag']}-VA1 · -VB1", F_TAG)] if r.get('check') else []))
    same = {g[0] for g in groups} == {unit}; edge = {z for _, _, z in groups}
    for n in occ:      # 글은 다음 밸브 자리 앞까지 쓸 수 있다(빈자리 판 위는 비어 있다)
        room = (cx[nxt[n]] - cx[n] - (18 if not same and n in edge else 4)) if nxt[n] else (xR + 36 if same else 1146) - cx[n] + 42
        if twidth(rows[n]) > room: raise ValueError(f'{vtag} 자리 {n}: 글이 칸 폭 {room:.0f} pt를 넘는다({twidth(rows[n]):.0f}). 용도 · 센서 뜻을 줄이거나 형번을 두 칸(model · air)으로 나눈다')
    if same: D.loc_box(p, 30, 36, xR + 10, 594, f'++{unit}+{book.loc}', book.units.get(unit, ''))      # 구동기와 터미널이 같은 곳: 상자 하나
    else:
        for i, (u, a, z) in enumerate(groups): D.loc_box(p, cx[a] - 50, 36, (min(max(cx[z] + 60, cx[z] - 38 + twidth(rows[z])), cx[groups[i + 1][1]] - 56) if i + 1 < len(groups) else max(cx[z] + 42, cx[z] - 38 + twidth(rows[z]))) - cx[a] + 50, 392, f'++{u}+{book.loc}', book.units.get(u, ''))
        D.loc_box(p, 30, 438, xR + 10, 192, f'++{unit}+{book.loc}', book.units.get(unit, ''))
    VY, YA, Y1, Y3 = 520, 214, 578, 594; tn = lambda n, k: f'{unit}.{vtag[1:]}.{n:02d}:{k}'
    book.dev(unit, vtag, no)

    def fit(t, w, what):
        if text_len(t, F_DET) > w: raise ValueError(f'자리 {what}: "{t}"가 칸 폭 {w:.0f} pt를 넘는다. 줄인다')

    for n in range(1, npos + 1):
        c = cx[n]
        if code[n] == 'L':
            p.add(f'<rect x="{c - 10:.2f}" y="{VY}" width="20" height="{VS}" fill="#F4F5F7" stroke="#9AA0A6" stroke-width="0.5" stroke-dasharray="3 2"/>')
            p.t(c, VY + 14, 'L', F_DET, 'middle', color=GREY); p.t(c, VY - 12, f'{n:02d}', F_DET, 'middle', color=GREY); continue
        r = rows[n]; cd, kind, u, tag, dia = r['code'], r['kind'], r.get('unit', unit), r.get('tag', ''), r.get('dia', ''); G = lambda t: book.full(u, t)
        ft = f'+{book.loc}{tag}'
        if kind in act:
            book.dev(u, tag, no); p.t(c - 42, 80, ft, F_TAG)
            for i, k in enumerate(('model', 'use')): p.t(c - 42, 90 + 10 * i, r.get(k, ''), F_DET)
        else: p.t(c - 42, 80, '예비', F_DET)
        ck = r.get('check')
        if ck:
            if cd == 'G': book.bad('회로 확인', f'{F(vtag)} 자리 {n:02d}: 5/3 가운데 막힘과 파일럿 체크를 함께 썼다', no)
            p.t(c - 42, 110, f'{tag}-VA1 · -VB1', F_TAG); book.dev(u, f'{tag}-VA1', no); book.dev(u, f'{tag}-VB1', no)
        ap = None
        if kind == 'cyl': ap = D.cylinder(p, c - 42, YA, 70 if ck else 64, 16, cushion=False, rod=6 if ck else 8, single=one(r))
        elif kind == 'grip': ap = D.gripper(p, c - 42, YA, 62, 16, rod=5)
        elif kind == 'rot': ap = D.rotary(p, c + 5, YA + 8, 14)
        elif kind == 'dev':
            p.add(f'<rect x="{c - 42:.2f}" y="{YA - 34}" width="72" height="50" fill="none" stroke="#000" stroke-width="0.6"/>'); p.t(c - 6, YA + 10, '에어 입구', F_DET, 'middle'); ap = {'cap': (c, YA + 16)}
            for i, t in enumerate(r.get('air', ())): p.t(c - 42, 122 + 10 * i, t, F_DET)
        if kind in ('cyl', 'grip', 'rot'):      # 구동기 포트 이름. 파일럿 체크가 붙으면 그 이름도
            for a, side, d in (('1' if kind == 'rot' else 'A', 'cap', 1),) + (() if one(r) else (('2' if kind == 'rot' else 'B', 'rod', -1),)):
                p.t(ap[side][0] + 3 * d, YA + 24, a, F_DET, 'start' if d > 0 else 'end')
                if ck: p.t(ap[side][0] + 3 * d, YA + 34, f'V{a}1', F_DET, 'start' if d > 0 else 'end')
        for i, (st, ch, lab) in enumerate(r.get('sens', ())):
            if kind in ('cyl', 'grip', 'rot') and i < 2:      # 첫 센서(14 쪽)는 로드 쪽, 둘째는 헤드 쪽. 상자 위에 센서 이름
                sx, sy = ap['top_r' if i == 0 else 'top_l']
                if kind == 'rot': D.rot_sensor(p, sx, sy, c + 5)
                else: D.cyl_sensor(p, sx, YA)
                p.t(sx, sy - 6 if kind == 'rot' else YA - 12, st.lstrip('-'), F_DET, 'middle')
            if st != tag: book.dev(u, st, no)
            book.ch(ch, G(st), no); yy = 122 + i * 34
            p.t(c - 42, yy, f'{st} {lab}', F_TAG); p.t(c - 42, yy + 10, ch, F_DET, color=D.BLUE); eref(p, c - 42, yy + 20, ch, 'PLC')
        v = D.valve(p, c, VY, cd, VS, sp=SP, coils=ncoil(n))
        p.t(c - 44, VY - 10, f'{n:02d}' + (' 🟨' if r.get('tbd') else ''), F_TAG, weight='bold', raw=True); p.xref_inline(c - 44, VY - 24, f'SLOT:{unit}{vtag}:{n}', plan='?', col_x=c)
        p.t(v['14'] + 4.5, VY + VS + 10, '14', F_DET, 'middle')
        if ncoil(n) == 2: p.t(v['12'] - 4.5, VY + VS + 10, '12', F_DET, 'middle')
        if cd == 'K' or one(r): p.t(c - 42, 110, '포트 2 막음', F_DET)
        if kind == 'spare':
            for k in '42':
                if k in v: seg(p, [v[k], (v[k][0], v[k][1] - 16)], 0.708); D.plug(p, v[k][0], v[k][1] - 16)
        elif one(r):
            if '2' in v: seg(p, [v['2'], (v['2'][0], VY - 16)], 0.708); D.plug(p, v['2'][0], VY - 16)
            xa, ya = ap['cap']; air(p, [v['4'], (v['4'][0], VY - 70), (xa, VY - 70), (xa, ya)], 'AW'); tube(p, xa, 330, tn(n, 4), dia)
            book.T(tn(n, 4), dia, f'{F(vtag)} 자리 {n:02d} 포트 4', f"{G(tag)} {'에어 입구' if kind == 'dev' else '포트 A'}", no)
        else:
            ya, yb = VY - 70, VY - 52; capx, rodx = ap['cap'][0], ap['rod'][0]; pA, pB, ytA, ytB = ap['cap'], ap['rod'], 330, 390
            if ck:      # 실린더 두 포트에 파일럿 체크(A 체크 파일럿 ← B 배관, B 체크 파일럿 ← A 배관)
                y0 = YA + 36; ca, cb = (D.check_pilot(p, q, y0, 34, pilot_side=d, plen=18) for q, d in ((capx, 1), (rodx, -1)))
                for q, e in ((capx, ap['cap']), (rodx, ap['rod'])): seg(p, [e, (q, y0)], 0.708)
                p.t(ca['pilot'][0] + 2, ca['pilot'][1] - 4, '21', F_DET); p.t(cb['pilot'][0] - 2, cb['pilot'][1] - 4, '21', F_DET, 'end')
                for q, xo, yy, yt, side, k in ((ca, rodx, 372, 300, 'A', 2), (cb, capx, 384, 336, 'B', 4)):
                    air(p, [q['pilot'], (q['pilot'][0], yy), (xo, yy)], 'AP'); dot(p, xo, yy); m = f'{u}.{tag[1:]}-V{side}1:21'
                    pd = r.get('pilot_dia', 'ø4'); tube(p, q['pilot'][0], yt, m, pd); book.T(m, pd, f'{tn(n, k)} 따옴', f"{G(f'{tag}-V{side}1')} 포트 21", no)
                pA, pB, ytA, ytB = (capx, y0 + 34), (rodx, y0 + 34), 400, 400
            names = ('1', '2') if kind == 'rot' else ('A', 'B')
            for k, q, yy, yt, nm in (('4', pA, ya, ytA, names[0]), ('2', pB, yb, ytB, names[1])):
                air(p, [q, (q[0], yy), (v[k][0], yy), v[k]], 'AW'); tube(p, q[0], yt, tn(n, k), dia); book.T(tn(n, k), dia, f'{F(vtag)} 자리 {n:02d} 포트 {k}', G(f'{tag}-V{nm}1') if ck else f'{G(tag)} 포트 {nm}', no)
        air(p, [v['1'], (v['1'][0], Y1)], 'AS', tube=False); dot(p, v['1'][0], Y1, 'AS')
        for k in '53':
            if k in v: air(p, [v[k], (v[k][0], Y3)], 'AE', tube=False); dot(p, v[k][0], Y3, 'AE')
    D.manifold_box(p, 42, 474, xR - 28, 150); air(p, [(128, Y1), (xR, Y1)], 'AS', tube=False); air(p, [(128, Y3), (xR, Y3)], 'AE', tube=False)
    p.t(132, Y1 - 3, '1', F_DET); p.t(132, Y3 - 3, '3/5', F_DET); xS = xR - 16
    dot(p, xS, Y1, 'AS'); air(p, [(xS, Y1), (xS, 732)], 'AS'); p.xref(xS, 740, 'up', f"{sup['no']} · {sup['dia']}", sup['target'], key=sup['key'])      # 공급은 아래에서 올라온다: ▲
    air(p, [(xR, Y3), (xR, Y3 + 6)], 'AE', tube=False); D.silencer(p, xR, Y3 + 6)
    # 전기 인터페이스
    p.add(f'<rect x="54" y="{VY - 30}" width="64" height="98" fill="#fff" stroke="#000" stroke-width="0.6"/>'); p.t(86, VY - 14, iface['name'], F_DET, 'middle')
    if '🟨' in iface['port']: pass      # 접속 방식 미정: 커넥터 모양을 그리지 않는다
    elif 'M12' not in iface['port']: p.add(f'<path d="M68,{VY + 5} L104,{VY + 5} L100,{VY + 19} L72,{VY + 19} Z" fill="#fff" stroke="#000" stroke-width="0.6"/>')      # 멀티핀 · 필드버스 커넥터
    else: p.add(f'<circle cx="86" cy="{VY + 12}" r="9" fill="#fff" stroke="#000" stroke-width="0.6"/>' + ''.join(f'<circle cx="{86 + 5 * math.cos(q):.2f}" cy="{VY + 12 - 5 * math.sin(q):.2f}" r="1" fill="#000"/>' for q in (math.radians(135 + 90 * i) for i in range(4))) + f'<circle cx="86" cy="{VY + 12}" r="1" fill="#000"/>')
    bits = iface.get('bits', True); p.t(86, VY + 34, iface['port'], F_DET, 'middle'); p.t(60, VY + 50, iface['ch'], F_DET, color=D.BLUE)
    if bits: eref(p, 60, VY + 60, iface['ch'], iface.get('doc', 'MUL')); book.ch(iface['ch'], F(vtag), no)
    ln = collections.Counter(code.values()); comp = '구성 ' + ' · '.join(f'{k} × {ln[k]} {VNAME[k]}' for k in 'JMGEK?L' if ln[k])
    ls = [f"밸브 터미널 · {iface['name']} · 레일 {npos}자리", comp] + list(lines)
    bx, by, bw, _ = blk(p, 54, 652, f'+{book.loc}{vtag}', ls); p.xref_inline(54 + text_len(f'+{book.loc}{vtag}', F_TAG) + 6, 652, f'DEV:{unit}{vtag}', plan='?'); pic(p, photo, bx + bw + 24, 646, 100, 76)

    # ---- 실물 배치 · 자리표
    q = book.new(no + 1, f'{book.meta["func"]} {book.units.get(unit, unit)} · +{book.loc}{vtag} 밸브 터미널 실물 배치 · 자리표', unit, 'LAY'); unit_box(q, 30, 36, 1130, 760)
    q.t(54, 74, f'+{book.loc}{vtag}', F_TAG); q.xref_inline(54 + text_len(f'+{book.loc}{vtag}', F_TAG) + 6, 74, f'DEV:{unit}{vtag}', plan='?'); q.t(54, 86, f"{iface['type']} · 위에서 본 배치", F_DET)
    W, GX, GY, GH = min(60, 608 / npos), 150, 110, 170; FILL = {'J': '#DCE6F2', 'M': '#E6E0F0', 'G': '#F6E7D8', 'E': '#F6E7D8', 'K': '#DDEFE0', 'L': '#EEEEEE', '?': '#FFF9DB'}
    q.add(f'<rect x="{GX - 96}" y="{GY}" width="92" height="{GH + 44}" rx="5" fill="#EEF0F2" stroke="#555" stroke-width="0.8"/>' + (f'<circle cx="{GX - 50}" cy="{GY + 48}" r="15" fill="#C9CDD2" stroke="#555" stroke-width="0.8"/><circle cx="{GX - 50}" cy="{GY + 48}" r="9" fill="{INK}"/>'
          if 'M12' in iface['port'] else '' if '🟨' in iface['port'] else f'<rect x="{GX - 78}" y="{GY + 36}" width="56" height="24" rx="4" fill="#C9CDD2" stroke="#555" stroke-width="0.8"/>'))
    q.t(GX - 50, GY + 76, iface['port'], F_TAG, 'middle'); q.t(GX - 50, GY + 86, iface['name'], F_DET, 'middle'); q.t(GX - 50, GY + 120, iface['ch'], F_DET, 'middle', color=D.BLUE)
    if bits: eref(q, GX - 50, GY + 130, iface['ch'], iface.get('doc', 'MUL'), 'middle')
    q.t(GX - 50, GY + 146, iface.get('cable', ''), F_DET, 'middle'); RY = GY + GH
    for n in range(1, npos + 1):
        x = GX + (n - 1) * W; cd = code[n]
        q.add(f'<rect x="{x:.2f}" y="{GY}" width="{W - 2:.2f}" height="{GH}" rx="3" fill="{FILL[cd]}" stroke="#555" stroke-width="0.7"/>'); q.t(x + W / 2 - 1, GY + 14, f'{n:02d}', F_TAG, 'middle', weight='bold'); q.t(x + W / 2 - 1, GY + 26, cd, F_DET, 'middle')
        if cd == 'L':
            for k in range(6): seg(q, [(x + 3, GY + 40 + k * 16), (x + W - 5, GY + 30 + k * 16)], 0.4, '#9AA0A6')
            continue
        for k, yy in list(zip(('14', '12'), (GY + 44, GY + 60)))[:ncoil(n)]: q.add(f'<circle cx="{x + 9:.2f}" cy="{yy}" r="3" fill="#F2C200" stroke="#7A6300" stroke-width="0.4"/>'); q.t(x + 15, yy + 3, k, F_DET)
        for yy in (GY + 76, GY + 92)[:ncoil(n)]: q.add(f'<rect x="{x + 6:.2f}" y="{yy}" width="{W - 14:.2f}" height="10" rx="2" fill="#fff" stroke="#555" stroke-width="0.5"/>')
    q.add(f'<rect x="{GX - 2}" y="{RY}" width="{npos * W + 2:.2f}" height="44" fill="#D5D9DE" stroke="#555" stroke-width="0.7"/>'); q.t(GX - 8, RY + 16, '4', F_TAG, 'end'); q.t(GX - 8, RY + 36, '2', F_TAG, 'end')
    R = {'ø4': 5, 'ø6': 6.5, 'ø8': 8, 'ø10': 9}
    for n, r in rows.items():
        x = GX + (n - 1) * W + W / 2 - 1; on = r['kind'] in act; two = on and not one(r)
        for k, yy, used in (('4', RY + 13, on), ('2', RY + 33, two)):
            q.add(f'<circle cx="{x:.2f}" cy="{yy}" r="{R.get(r["dia"], 5)}" fill="#2F7FD0" stroke="#164C82" stroke-width="0.5"/><circle cx="{x:.2f}" cy="{yy}" r="{R.get(r["dia"], 5) * 0.45:.2f}" fill="#fff"/>' if used else f'<circle cx="{x:.2f}" cy="{yy}" r="3" fill="#888"/>')
        if not on: q.t(x + 3, RY + 50, '예비', F_DET, 'end', -90); continue
        q.t(x - 3 if two else x + 3, RY + 50, tn(n, 4), F_DET, 'end', -90); q.t(x, GY + GH - 8, r['dia'], F_DET, 'middle')
        if two: q.t(x + 9, RY + 50, tn(n, 2), F_DET, 'end', -90)
    EX = GX + npos * W + 2
    q.add(f'<rect x="{EX:.2f}" y="{GY}" width="40" height="{GH + 44}" rx="4" fill="#EEF0F2" stroke="#555" stroke-width="0.8"/><circle cx="{EX + 20:.2f}" cy="{GY + 60}" r="9" fill="#2F7FD0" stroke="#164C82" stroke-width="0.5"/><circle cx="{EX + 20:.2f}" cy="{GY + 60}" r="4" fill="#fff"/><rect x="{EX + 12:.2f}" y="{GY + 118}" width="16" height="26" rx="3" fill="#fff" stroke="#555" stroke-width="0.6"/>')
    for yy, t in ((80, '1'), (156, '3/5')): q.t(EX + 20, GY + yy, t, F_TAG, 'middle')
    q.t(EX + 20, GY + 90, sup['dia'], F_DET, 'middle'); q.t(EX + 46, GY + 64, f"{sup['no']} · {sup['dia']}", F_DET); q.t(EX + 46, GY + 74, sup['target'], F_DET); q.t(EX + 46, GY + 134, '소음기', F_DET); pic(q, photo, max(EX + 150, 900), 90, 170, 130)
    cols = [(34, '자리'), (30, '형식'), (92, '밸브'), (40, '코일 14'), (40, '코일 12'), (30, '유닛'), (56, '구동기'), (84, '형번'), (80, '용도'), (66, '배관 4'), (66, '배관 2'), (30, '튜브'), (140, '센서 14 쪽'), (140, '센서 12 쪽'), (60, '회로 쪽')]
    wid = [w for w, _ in cols]; TX, TY = 44, 452 if npos > 12 else 462
    if bits: q.t(TX, TY - 10, f"코일 비트: {iface['name']} {iface['ch']} 출력 데이터" + (' 🟨' if iface.get('bit_tbd', True) else ''), F_DET, color=GREY)
    yy = S.table_header(q, TX, TY, cols)
    for n in range(1, npos + 1):
        cd = code[n]; r = rows.get(n); on = bool(r) and r['kind'] in act; two = on and not one(r)
        ad = list(r.get('addr', ())) if r else []; coil = [f'b{2 * n - 2:02d}', f'b{2 * n - 1:02d}' + ('' if ncoil(n) == 2 else ' 예비')] if r and bits else [(ad[i] if i < len(ad) else '🟨') if i < ncoil(n) else '' for i in (0, 1)] if r else ['', '']
        for i, c_ in enumerate(ad if not bits else ()): book.ch(c_, f'{F(vtag)} 자리 {n:02d} 코일 {(14, 12)[i]}', no + 1)
        cells = [f'{n:02d}' + (' 🟨' if r and r.get('tbd') else ''), cd, VNAME[cd]] + coil + \
                ([r.get('unit', unit), r['tag'], r.get('model', ''), r.get('use', ''), tn(n, 4), tn(n, 2) if two else '', r['dia'], '', '', ''] if on else ['', '', '', '예비', '', '', '', '', '', ''])
        yn = S.table_row(q, TX, yy, wid, cells, nowrap=(0, 3, 4, 6, 9, 10))
        if r:
            for k, (st, ch, lab) in enumerate(r.get('sens', ())):
                x0 = TX + sum(wid[:12 + k]) + 4; t = f'{st} {ch} {lab}'; fit(t, 138 - (48 if D.EREF else 0), n); q.t(x0, yy + 10, t, F_DET, color=D.BLUE); eref(q, x0 + text_len(t, F_DET) + 4, yy + 10, ch, 'PLC')
            q.xref_inline(TX + sum(wid[:14]) + 4, yy + 10, f'SLOT:{unit}{vtag}:{n}', plan='?')
        yy = yn
    q.table_end = yy
    return p, q


# ---------------------------------------------------------------- 앞부분 · 중간 표지 · 목록
def cover(book, title, sub='', info=(), info2=(), revs=()):
    """표지. info · info2 = [(항목, 값)] 왼쪽 · 오른쪽 칸, revs = [(판, 날짜, 내용)]."""
    p = book.front(1, 'COVER', 'COVER'); p.add(L.logo_svg(50, 40, 170, 44)); p.add(f'<rect x="50" y="98" width="115" height="3" fill="{ORANGE}"/>'); seg(p, [(165, 99.5), (1110, 99.5)], 0.6, '#555')
    p.t(50, 160, 'PNEUMATIC DRAWINGS', 11, color=ORANGE, weight='bold', raw=True); p.t(50, 196, title, 26, weight='bold', raw=True); p.t(50, 222, sub, 10, color=GREY, raw=True); seg(p, [(50, 282), (1110, 282)], 0.5, '#999')
    for x, lst in ((50, info), (588, info2)):
        for i, (a, v) in enumerate(lst): p.t(x, 302 + i * 32, a, F_DET, color=GREY, raw=True); p.t(x, 316 + i * 32, v, F_TAG, raw=True)
    cols = [(95, 'REV.'), (135, 'DATE'), (830, 'DESCRIPTION')]; yy = S.table_header(p, 50, 492, cols)
    for r in revs:
        S.table_row(p, 50, yy, [w for w, _ in cols], ['', '', ''])
        for x, t in zip((54, 149, 284), r): p.t(x, yy + 10, t, F_DET, raw=True)
        yy += 15
    return p


def spec(book, no=2):
    """공압 사양표: 이 도면을 읽는 일반 규칙만(프로젝트 값은 넣지 않는다). No · Division · Content 한 장 표. 범례에는 이 엔진이 그리는 기호가 모두 들어간다."""
    p = book.front(no, '공압 사양표 (Pneumatic Specification)', 'SPEC'); S.page_title(p, 38, 46, '공압 사양표', 'PNEUMATIC SPECIFICATION')
    X0, WN, WD, WC = 38, 50, 150, 913; XD, XC = X0 + WN, X0 + WN + WD; K4 = (147, 325, 137, 304)

    def cell(x, y, w, h, text='', align='middle', fill='#fff', bold=False):
        S.table_cell(p, x, y, w, h, '', lines=[])
        if fill != '#fff': p.add(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="{fill}" stroke="{S.RULE}" stroke-width="{S.RULE_WIDTH}"/>')
        ls = [q for part in str(text).split('\n') if part for q in S.wrap(part, w - 8)]; y0 = y + h / 2 - (len(ls) - 1) * S.LINE_HEIGHT / 2 + 3
        for j, t in enumerate(ls): p.t(x + w / 2 if align == 'middle' else x + 4, y0 + j * S.LINE_HEIGHT, t, S.F_BODY, align, color='#fff' if fill == S.HEADER else S.INK, weight='bold' if bold or fill == S.HEADER else 'normal', raw=False)

    def left(y, h, a, b): cell(X0, y, WN, h, a, fill=S.FIRST, bold=True); cell(XD, y, WD, h, b, fill=S.FIRST, bold=True)

    def kv(y, rows):
        for r in rows:
            x = XC
            for i, (w, t) in enumerate(zip(K4, r)): cell(x, y, w, 15, t, 'middle' if i % 2 == 0 else 'start'); x += w
            y += 15
        return y

    y = 69
    for x, w, t in ((X0, WN, 'No'), (XD, WD, 'Division'), (XC, WC, 'Content')): cell(x, y, w, 15, t, fill=S.HEADER)
    y += 15; left(y, 15, '01', 'Standards'); cell(XC, y, WC, 15, 'ISO 1219-1 기호 · ISO 1219-2 회로도 배치 · ISO 11727 포트 번호 · IEC 81346-1 참조 지정 구조(+ · -) · ISO 8573-1 압축 공기 품질', 'start'); y += 15
    LWD, RH = (200, 180, 533), 15; LN = [('Supply', 'AS', '1', '공급 · 주배관'), ('Working', 'AW', '2 · 4', '구동기로 가는 배관'), ('Pilot', 'AP', '12 · 14 · 21', '파일럿 체크 · 감압 밸브 제어'), ('Exhaust', 'AE', '3 · 5', '배기 · 소음기'),
          ('Assembly', 'BOX', '', '밸브 터미널 · 서비스 유닛처럼 한 몸으로 조립된 묶음'), ('Location', 'LOC', '', '같은 장소 · 위치에 놓인 장치 경계')]
    cell(X0, y, WN, 15 + RH * len(LN), '02', fill=S.FIRST, bold=True); cell(XD, y, WD, 15, 'Line form', fill=S.HEADER); x = XC
    for w, t in zip(LWD, ('Symbol 표기', 'Port 포트 번호', 'Meaning 뜻')): cell(x, y, w, 15, t, fill=S.HEADER); x += w
    y += 15
    for nm, k, port, mean in LN:
        cell(XD, y, WD, RH, nm, fill=S.FIRST, bold=True); cell(XC, y, LWD[0], RH); cell(XC + LWD[0], y, LWD[1], RH, port); cell(XC + LWD[0] + LWD[1], y, LWD[2], RH, mean, 'start'); x0, x1, ym = XC + 40, XC + LWD[0] - 40, y + RH / 2
        if k == 'BOX': D.manifold_box(p, x0, ym - 5, x1 - x0, 10)
        elif k == 'LOC': p.add(f'<rect x="{x0}" y="{ym - 5}" width="{x1 - x0}" height="10" fill="none" stroke="{TEAL}" stroke-width="0.8" stroke-dasharray="6 3"/>')
        else: seg(p, [(x0, ym), (x1, ym)], D.LINE[k][1], D.LINE[k][0], D.LINE[k][2])
        y += RH
    # 기호 범례: 세 칸씩 아홉 줄. (영문 · 한글, 기호, 뜻)
    SY = [(24, [('Double-acting cylinder · 복동 실린더', 'cyl', 'A 헤드 쪽 · B 로드 쪽'), ('Single-acting cylinder · 단동 실린더', 'cys', '공기를 빼면 스프링이 되돌림'), ('Gripper · 그리퍼', 'grip', '복동 · 로드 끝 집게')]),
          (24, [('Position sensor · 위치 센서', 'sens', '피스톤 자석 감지'), ('Junction · 접속점', 'dot', '점이 있는 곳만 이어짐'), ('Blank plate · 빈자리 판', 'L', '밸브 터미널에서 밸브가 없는 자리')]),
          (24, [('5/2 bistable · 5/2 쌍안정', 'J', '전기가 끊겨도 자리 유지'), ('5/2 monostable · 5/2 단솔', 'M', '코일을 끄면 공압 스프링이 복귀시킴'), ('5/3 exhaust centre · 5/3 가운데 배기', 'E', '코일이 모두 꺼지면 2 · 4 배기')]),
          (32, [('5/3 closed centre · 5/3 가운데 막힘', 'G', '코일이 모두 꺼지면 모든 포트 막힘'), ('2×3/2 NC · 2×3/2 상시 닫힘', 'K', '한쪽만 그림. 회색 상자는 안 쓰는 반쪽'), ('3/2 NC solenoid · 3/2 상시 닫힘', '32', '켜면 1 → 2, 끄면 2 → 3')]),
          (24, [('Manual shut-off · 수동 차단', 'man', '손으로 열고 닫음. 닫으면 2 → 3 배기'), ('Filter · 필터', 'fil', '압축 공기 이물 거름'), ('Gauge · 압력계', 'gau', '압력 표시')]),
          (44, [('Flow control · 한 방향 속도 조절', 'flow', '한쪽 조리개 · 반대쪽 자유'), ('Regulator, reverse flow · 역류 감압', 'regr', '감압 + 반대 방향 자유 흐름'), ('Pilot check · 파일럿 체크', 'chk', '파일럿 압력이 있을 때 거꾸로 열림')]),
          (42, [('Proportional regulator · 비례 감압', 'prop', '전기 신호로 출구 압력을 정함'), ('Pressure regulator · 감압 밸브', 'reg', '출구 압력을 낮춰 일정하게'), ('Semi-rotary actuator · 요동 실린더', 'rot', '정해진 각 안에서 양쪽으로 돎')]),
          (28, [('Vacuum ejector · 진공 이젝터', 'ej', '1 공급 · 3 배기 · V 진공'), ('Suction cup · 흡착 패드', 'cup', '진공으로 집음'), ('Air nozzle · 분사 노즐', 'noz', '공기를 불어 냄')]),
          (28, [('Pressure switch · 압력 스위치', 'psw', '압력 · 진공을 PLC에 알림'), ('Silencer · 소음기', 'sil', '배기 소음 저감'), ('Plug · 마개', 'plug', '쓰지 않는 포트 막음')])]

    def sym(k, x, y):
        if k in ('cyl', 'cys', 'sens'):
            yy = y - 6 + (4 if k == 'sens' else 0); D.cylinder(p, x - 40, yy, 70, 12, cushion=False, rod=12, single=k == 'cys')
            if k == 'sens': D.cyl_sensor(p, x - 15, yy)
        elif k == 'grip': D.gripper(p, x - 32, y - 6, 50, 12)
        elif k == 'dot': seg(p, [(x - 24, y), (x + 24, y)], 0.708); seg(p, [(x, y), (x, y + 9)], 0.708); dot(p, x, y)
        elif k == 'L': D.valve(p, x, y - 7, 'L', 14)
        elif k in ('J', 'M'): D.valve(p, x, y - 7, k, 14, ports=False)
        elif k in ('G', 'E'): D.valve(p, x - 7, y - 7, k, 14, ports=False, sp=8)
        elif k == 'K': D.valve(p, x - 8, y - 2, k, 14, ports=False)
        elif k == '32': D._sq3(p, x - 14, y - 7, 14, 'a'); D._sq3(p, x, y - 7, 14, 'n'); D.solenoid(p, x - 14, y - 7, 14, -1); D.spring(p, x + 14, y - 7, 14, 1)
        elif k == 'man': D.valve32(p, x, y - 7, 14, op='man', ports=False)
        elif k == 'chk': seg(p, [(x, y - 20), (x, y - 16)], 0.708); D.check_pilot(p, x, y - 16, 32, plen=18); seg(p, [(x, y + 16), (x, y + 20)], 0.708)
        elif k == 'flow': D.flow_ctrl(p, x - 5, y - 20, 40)
        elif k == 'reg': seg(p, [(x - 22, y - 1), (x - 7, y - 1)], 0.708); D.regulator_h(p, x - 7, y - 1, 14); seg(p, [(x + 7, y - 1), (x + 24, y - 1)], 0.708)
        elif k == 'prop': seg(p, [(x, y - 16), (x, y - 3)], 0.708); D.regulator_prop(p, x, y - 7, 16, ports=False); seg(p, [(x, y + 9), (x, y + 17)], 0.708)
        elif k == 'regr': seg(p, [(x + 8, y - 21), (x + 8, y + 21)], 0.708); D.regulator_rev(p, x + 8, y - 4, 12)
        elif k == 'rot': D.rotary(p, x, y + 5)
        elif k == 'ej': D.ejector(p, x - 20, y - 11, 44, 18); seg(p, [(x - 0.2, y + 7), (x - 0.2, y + 12)], 0.708)
        elif k == 'cup': D.vacuum_cup(p, x, y - 8)
        elif k == 'noz': D.nozzle(p, x, y + 11)
        elif k == 'fil': seg(p, [(x - 24, y), (x - 10, y)], 0.708); D.filter_h(p, x, y, 10); seg(p, [(x + 10, y), (x + 24, y)], 0.708)
        elif k == 'gau': D.gauge(p, x, y)
        elif k == 'psw': D.pswitch(p, x, y + 9); seg(p, [(x, y + 9), (x, y + 13)], 0.708)
        elif k == 'sil': seg(p, [(x, y - 12), (x, y - 6)], 0.708); D.silencer(p, x, y - 6)
        elif k == 'plug': seg(p, [(x, y - 8), (x, y + 4)], 0.708); D.plug(p, x, y + 4)
    left(y, sum(h for h, _ in SY), '03', 'Symbols\nISO 1219-1'); ws = (98, 206.33)
    for h, r in SY:
        x = XC
        for nm, k, mean in r: cell(x, y, ws[0], h); sym(k, x + ws[0] / 2, y + h / 2); cell(x + ws[0], y, ws[1], h, nm + '\n' + mean, 'start'); x += sum(ws)
        y += h
    left(y, 45, '04', 'Port · coil\nISO 11727'); y = kv(y, [('1', '공급', '2 · 4', '작동(구동기로)'), ('3 · 5', '배기', '21', '파일럿 체크 밸브의 파일럿 포트'), ('14', '켜면 1 → 4 (배관 원칙: 4 → A 헤드 쪽)', '12', '켜면 1 → 2 (배관 원칙: 2 → B 로드 쪽)')])
    left(y, 60, '05', 'Identification\n설비 태그 규칙'); y = kv(y, [('++', '설치 장소(유닛)', '+', '설치 위치(로컬 · 함)'), ('-MA', '구동기: 실린더 · 그리퍼 · 요동', '-Y', '솔레노이드 밸브 · 밸브 터미널 · 서비스 유닛'), ('-B', '센서', '-V', '체크 · 속도 조절 · 감압 밸브'), ('-Z', '공급 매니폴드 같은 공압 장치', 'Sub tag', '붙은 장치 아래 태그: -MA1-VA1 · -Y1-V21')])
    TB = [('A1.Y1:4', '유닛 A1 밸브 -Y1 포트 4에서 나가는 배관'), ('A2.Y3.01:2', '밸브 터미널 -Y3 자리 01 포트 2에서 나가는 배관'), ('A3.Y1:4.2', '같은 배관의 두 번째 T 가지'), ('A2.MA3-VA1:21', '파일럿 배관: 받는 쪽 포트로 번호'), ('P00 · P01 · P1n', '인입 · 주관 · 공급 매니폴드 출구 n'), ('ø6', '튜브 바깥지름 mm')]
    hT, WV = 15 * len(TB), K4[1] + K4[2]; left(y, hT, '06', 'Tube number')
    for i, (a, t) in enumerate(TB): cell(XC, y + 15 * i, K4[0], 15, a); cell(XC + K4[0], y + 15 * i, WV, 15, t, 'start')
    xg = XC + K4[0] + WV; cell(xg, y, K4[3], hT); CH = [('A2', ORANGE, '유닛'), ('Y3', D.BLUE, '밸브'), ('01', TEAL, '자리'), ('2', INK, '포트')]; w, gap = 44, 14; x = xg + (K4[3] - len(CH) * w - 3 * gap) / 2
    for i, (t, col, lab) in enumerate(CH):
        p.add(f'<rect x="{x:.2f}" y="{y + 22:.2f}" width="{w}" height="20" rx="2" fill="{col}"/>'); p.t(x + w / 2, y + 36, t, F_TAG, 'middle', color='#fff', weight='bold', raw=True); p.t(x + w / 2, y + 56, lab, F_DET, 'middle', color=GREY)
        if i < 3: p.t(x + w + gap / 2, y + 36, '..:'[i], F_TAG, 'middle', weight='bold', raw=True)
        x += w + gap
    p.t(xg + K4[3] / 2, y + hT - 12, '내보내는 밸브 포트 기준', F_DET, 'middle', color=GREY); y += hT
    left(y, 30, '07', 'Reference'); y = kv(y, [('E&PLC/330.1', '전장도면 &PLC 문서 330쪽 1열(누르면 이동)', '&LAY/302.8', '이 도면 배치 쪽 302쪽 8열'), ('101.5 / P1n · ø6', '쪽 연결: 이어지는 쪽 . 열 / 배관 번호 · 지름', '← 1 · → 3', '이전 · 다음 쪽')])
    NT = ('공압 일반 기준', '1. 원터치 피팅 · 소음기는 일반 품목. 포트 나사와 튜브 지름에 맞추고 형번은 적지 않음', '2. 🟨는 아직 정해지지 않은 값', '3. 쪽 밖에서 오는 공급은 왼쪽에서 가로로, 밸브 터미널 공급은 끝판 아래에서 들어옴',
          '4. 장치 문자(-MA · -Y · -B · -V · -Z)는 설비 태그 규칙이며 IEC 81346-2 분류 코드와 다름', '5. 4 → A · 2 → B와 다르게 이은 곳은 그 장치 설명에 적음'); left(y, 12 + 13 * len(NT), '08', 'Other'); cell(XC, y, WC, 12 + 13 * len(NT))
    for j, t in enumerate(NT): p.t(XC + 14, y + 16 + j * 13, t, S.F_BODY, weight='bold' if j == 0 else 'normal')
    p.table_end = y + 12 + 13 * len(NT); return p


def divider(book, no, title, grp):
    """유닛 묶음 앞 중간 표지."""
    p = book.front(no, title, 'PNE', grp); p.add(f'<rect x="80" y="300" width="6" height="60" fill="{ORANGE}"/>'); p.t(100, 330, title, 20, weight='bold', raw=True); p.t(100, 350, f'++{grp}', 10, color=GREY, raw=True); return p


def table_pages(book, no, title, cols, rows, nowrap=(), doc='PNE'):
    """긴 표를 쪽 끝(y 790)에서 나눠 no부터 이어 그린다."""
    out, i = [], 0
    while i < len(rows) or not out:
        p = book.front(no + len(out), title + (' (계속)' if out else ''), doc); S.page_title(p, 30, 42, p.title); yy = S.table_header(p, 30, 62, cols)
        while i < len(rows):
            h, _ = S.row_height([S.prepare(p, v) for v in rows[i]], [w for w, _ in cols], nowrap)
            if yy + h > BOTTOM: break
            yy = S.table_row(p, 30, yy, [w for w, _ in cols], rows[i], nowrap=nowrap); i += 1
        p.table_end = yy; out.append(p)
    return out


def drawn_tubes(book):
    """그림에 적힌 배관 번호 → {(지름, 쪽)}. 배관 사선 옆 번호와 쪽 연결 화살표 글을 모두 센다."""
    out = collections.defaultdict(set)
    for p in book.pages:
        for no, dia in getattr(p, 'tubes', []): out[no].add((dia, p.no))
    for x in book.xrefs:
        m = re.match(r'(\S+) · (ø.*)$', x['wire'] or '')
        if m: out[m[1]].add((m[2], x['page'].no))
    return out


def lists(book, parts_no, tubes_no):
    """부품 목록 · 배관 목록. 회로 쪽을 다 그린 뒤에 부른다."""
    for no, s in drawn_tubes(book).items():
        if no in book.tubes: book.tubes[no]['pages'] |= {q for _, q in s}
    rows = [[r['unit'], f"+{book.loc}" + ' · '.join(r['tags']), r['name'], r['model'], r['maker'], str(r['qty']), str(r['page']), r['note']] for r in book.parts]
    a = table_pages(book, parts_no, '공압 부품 목록', [(36, '유닛'), (170, '태그'), (230, '품명'), (330, '형번'), (80, '제조사'), (36, '수량'), (40, '쪽'), (208, '비고')], rows, (0, 1, 5, 6))

    def key(t):
        m = re.match(r'P(\d+)$', t['no']); return (0, int(m[1]), '') if m else (1, 0, t['no'])
    rows = [[t['no'], t['dia'], t['frm'], t['to'], ' · '.join(map(str, sorted(t['pages']))), t.get('len', '🟨')] for t in sorted(book.tubes.values(), key=key)]
    return a + table_pages(book, tubes_no, '공압 배관 목록', [(150, '배관 번호'), (50, '지름'), (360, '출발'), (360, '도착'), (90, '쪽'), (120, '길이 m')], rows, (0, 1, 4))


def toc(book, no=3):
    """목차 자리. 내용은 finish()가 채운다. 한 쪽(47줄)을 넘으면 no+1, no+2에 이어 그리므로 그 번호를 비워 둔다."""
    book.toc = book.front(no, 'Drawing Index', 'TOC'); return book.toc


# ---------------------------------------------------------------- 마무리와 점검
def _audit(book):
    """그린 배관 번호 ↔ 배관 목록, 그린 장치 ↔ 부품 목록, 표 넘침, 번호 없는 배관, 전장 주소."""
    drawn = drawn_tubes(book)
    for no, s in drawn.items():
        if no not in book.tubes: book.bad('목록에 없는 배관', no, ' · '.join(str(q) for _, q in s)); continue
        for dia, q in s:
            if dia != book.tubes[no]['dia']: book.bad('배관 지름 다름', f"{no}: 그림 {dia} · 목록 {book.tubes[no]['dia']}", q)
            book.tubes[no]['pages'].add(q)
    for no in book.tubes:
        if no not in drawn: book.bad('그리지 않은 배관', no)
    listed = collections.Counter((r['unit'], t) for r in book.parts for t in r['tags'])
    for (u, t), q in book.devices.items():
        if not listed[u, t]: book.bad('부품 목록에 없는 장치', f'++{u}{t}', q)
    for (u, t), n in listed.items():
        if n > 1: book.bad('부품 목록에 두 번', f'++{u}{t}')
        if (u, t) not in book.devices: book.bad('그리지 않은 장치', f'++{u}{t}')
    for p in book.pages:
        if getattr(p, 'table_end', 0) > BOTTOM: book.bad('표 넘침', f'끝 y {p.table_end:.0f}', p.no)
        for kind, e in p.unlabeled_wires(): book.bad('번호 없는 배관', f'{kind} {e}', p.no)
        for k in getattr(p, 'emiss', []): book.bad('전장도면에 없는 주소', k, p.no)


def finish(book, out_html):
    """쪽 순서 · 앞뒤 쪽 · 목차 → 짝 맺기 → 점검 → HTML과 json. 문제가 있으면 1을 돌려준다."""
    out = Path(out_html); out.parent.mkdir(parents=True, exist_ok=True)
    save = lambda n, v: (out.parent / n).write_text(json.dumps(v, ensure_ascii=False, indent=1), encoding='utf-8')
    if book.toc:      # 목차가 한 쪽을 넘으면 바로 뒤 번호에 이어 그린다
        per = int((BOTTOM - 77) // 15); need = lambda: -(-len(book.pages) // per); tp = [book.toc]
        while len(tp) < need(): tp.append(book.front(book.toc.no + len(tp), 'Drawing Index (계속)', 'TOC'))
    book.pages.sort(key=lambda p: p.no); dup = [k for k, n in collections.Counter(p.no for p in book.pages).items() if n > 1]
    if dup: raise ValueError(f'쪽 번호가 겹친다: {dup}')
    for i, p in enumerate(book.pages): p.prev = f'← {book.pages[i - 1].no}' if i else ''; p.nxt = f'→ {book.pages[i + 1].no}' if i + 1 < len(book.pages) else ''
    if book.toc:
        cols = [(50, 'PAGE'), (50, '++'), (50, '&'), (900, 'TITLE')]
        for i, t in enumerate(tp):
            S.page_title(t, 30, 42, t.title, '공압도면 목차'); yy = S.table_header(t, 30, 62, cols)
            for p in book.pages[i * per:(i + 1) * per]: yy = S.table_row(t, 30, yy, [w for w, _ in cols], [str(p.no), p.grp, p.doc, p.title], nowrap=(0, 1, 2), links={0: f'p{p.no}'}, colors={0: L.GREEN})
            t.table_end = yy
    book.meta['total'] = len(book.pages); unres = book.resolve(); ends = collections.Counter(x['key'] for x in book.xrefs)
    unres += [{'쪽': '?', '키': k, '사유': '설명 블록 링크 짝 없음'} for k, n in ends.items() if k.startswith('DEV:') and n < 2]
    _audit(book); L.write_html(book, out, '')
    done = [dict(i, 판정=book.judged[t]) for i in book.issues for t in [i['내용'].split(':')[0]] if i['종류'] == '회로 확인' and t in book.judged]; seen = {d['내용'] for d in done}
    book.issues = [i for i in book.issues if not (i['종류'] == '회로 확인' and i['내용'] in seen)]
    for t in set(book.judged) - {d['내용'].split(':')[0] for d in done}: book.bad('쓰이지 않은 판정', f'{t}: 맞는 회로 확인 지적이 없다. accept 줄을 지운다')
    save('회로_판정.json', done)
    notes = [{'쪽': str(a), '까닭': b, '글': c} for a, b, c in dict.fromkeys(L.NOTES)]
    nt = [{'쪽': p.no, '선': k, '시작': [round(q) for q in e[0]], '끝': [round(q) for q in e[-1]]} for p in book.pages for k, e in getattr(p, 'nottube', []) if k != 'AE' and sum(abs(a[0] - c[0]) + abs(a[1] - c[1]) for a, c in zip(e, e[1:])) > 60]
    save('미연결_참조.json', unres); save('번호_점검.json', book.issues); save('글_점검.json', notes); save('노랑_목록.json', book.todo); save('배관_아님.json', nt)
    save('사진_없음.json', [{'형번': k, '쪽': sorted(v)} for k, v in book.nophoto.items()])
    save('배관_목록.json', [dict(t, pages=sorted(t['pages'])) for t in book.tubes.values()]); save('전장_참조.json', [dict(쪽=p.no, **e) for p in book.pages for e in getattr(p, 'erefs', [])])
    print('쪽', len(book.pages), '· 배관', len(book.tubes), '· 장치', len(book.devices), '· 부품 행', len(book.parts), '· 채널', len(book.channels), '· 🟨', len(book.todo), '· 전장 참조', sum(len(getattr(p, 'erefs', [])) for p in book.pages))
    print('짝 없는 행선', len(unres), '· 번호 점검', len(book.issues), '· 글 점검', len(notes), '· 번호 없이 그린 긴 길', len(nt), '· 받을 사진', len(book.nophoto))
    for u in unres + book.issues: print('  ', u)
    for d in done: print('   판정한 회로:', d['내용'], '→', d['판정'])
    return 1 if unres or book.issues else 0
