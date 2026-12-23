# 공압도면 엔진 안내

파이썬으로 쪽마다 SVG를 그려 HTML 한 파일로 묶고, Edge 인쇄로 PDF를 만든다. 전장도면 스킬과 도곽 · 글자 · 링크 방식이 같다.

| 파일 | 하는 일 |
|---|---|
| `pbook.py` | 쪽 짜기: 표지 · 사양표 · 목차 · 공급 계통 · 밸브 한 줄 · 밸브 터미널 · 목록 · 마무리 점검. **대부분은 이것만 쓴다** |
| `pdraw.py` | 공압 기호 · 선 · 배관 번호 · 설명 블록 · 전장도면 주소 |
| `iec_lib.py` | `Book`(쪽 묶음 · 짝 맺기) · `Sheet`(그리기) · 도곽 · 표제란 · HTML 쓰기 |
| `book_style.py` | 표준 표 · 제목 |
| `make_pdf.py` | PDF 품질 검사 함수(`tools/fast_pdf.py`가 쓴다) |
| `logo_dhandy.svg` | 표제란 · 표지 로고 |

좌표는 pt, 원점은 왼쪽 위, A3 가로 1190.55 × 841.89. 본문은 y 36~790.

## 책 만들기 (`pbook`)

```python
from pbook import *
b = PBook('프로젝트', 'EQ01', 'v0.1.0', '2026-01-15', {'MA': '메인 공급', 'A1': 'A1 투입 문'}, design='', main='MA', loc='LOC', photos=None)
```

순서: 표지 `cover` → 사양표 `spec` → 목차 자리 `toc` → 공급 `supply` → 회로 쪽 → 목록 `lists` → `finish`. `supply_ref`는 `supply` 뒤에, `lists`는 회로를 다 그린 뒤에 부른다.

| 함수 | 쓰임 |
|---|---|
| `b.new(no, 제목, 유닛, doc='PNE', loc=None)` | 새 쪽. 쪽 객체 `p`를 돌려준다 |
| `cover(b, 제목, sub, info, info2, revs)` | 표지(1쪽). `info` = [(항목, 값)], `revs` = [(판, 날짜, 내용)] |
| `spec(b, no=2)` · `toc(b, no=3)` · `divider(b, no, 제목, 유닛)` | 사양표 · 목차 · 중간 표지. 목차는 47줄을 넘으면 다음 번호(4, 5 …)에 이어 그린다 |
| `supply(b, no, 유닛, inlet=, service=, manifold=, outlets=, switch=None, dia='ø10')` | 공급 계통 한 쪽([06](../chapters/06-supply.md)) |
| `supply_ref(b, 출구, 지름)` | 유닛 쪽 공급 화살표용 dict |
| `unit_box(p)` | 위치 상자 `++유닛+LOC` |
| `supply_in(p, x0, y0, [(x, y), …], 번호, 지름, 행선, key)` | 쪽 밖 공급 화살표와 선. 밸브 없이 공급을 바로 받는 장치에 쓴다([06](../chapters/06-supply.md)). 뒤 네 값은 `supply_ref()`의 `no` · `dia` · `target` · `key` |
| `column(p, X, valve=, cyl=, …)` | 밸브 한 줄([07](../chapters/07-valve-columns.md)). 아래 표 |
| `supply_branch(p, supply_ref(…), [((x, y), 번호, 지름, 받는 곳), …], x0=, y=744)` | 유닛 안 공급 가르기. 왼쪽부터 둘 이상 |
| `terminal(b, no, 유닛, 태그, slots=, npos=, sup=, iface=, lines=, title=, photo=, groups=)` | 밸브 터미널 두 쪽(no, no+1)([08](../chapters/08-valve-terminal.md)) |
| `table_pages(b, no, 제목, [(폭, 제목)], 행들, nowrap)` | 자유 표. 넘치면 다음 쪽 번호로 이어진다 |
| `lists(b, 부품 쪽, 배관 쪽)` | 부품 · 배관 목록. 길면 이어지므로 두 번호 사이를 넉넉히 둔다 |
| `finish(b, out_html)` | 정렬 · 앞뒤 쪽 · 목차 · 짝 맺기 · 점검 · HTML · json. 문제가 있으면 1 |
| `pic(p, 형번 또는 파일, x, y, w, h)` | `photos` 폴더의 사진. `None`이면 그리지 않는다. 없으면 '사진 🟨'를 그리고 `사진_없음.json`에 적는다. 받는 법은 [10](../chapters/10-part-blocks-text.md) |

### 등록

| 함수 | 쓰임 |
|---|---|
| `b.P(유닛, 태그 또는 [태그들], 품명, 형번, 제조사, 쪽, qty=None, note='')` | 부품 목록 한 줄. 태그는 `-MA1`처럼 위치를 빼고 |
| `b.Y(위치, 내용, 볼 자료, 담당)` | 🟨 목록 |
| `b.T(번호, 지름, 출발, 도착, 쪽)` · `b.dev(유닛, 태그, 쪽)` · `b.ch(채널, 전체 이름, 쪽)` | 배관 · 장치 · 채널. `supply` · `column` · `terminal`은 알아서 부른다. 직접 그린 쪽에서만 부른다 |
| `b.accept('++A1+LOC-Y1', '누가 무엇을 보고 정했는지')` | '회로 확인' 지적의 판정. `회로_판정.json`에 남는다 |
| `b.full(유닛, 태그)` | `++A1+LOC-Y1` |

`P()`는 자동이 아니다. 그린 장치마다 직접 부른다. 빠뜨리면 '부품 목록에 없는 장치'로 걸린다.

### `column()` 인자

| 인자 | 값 |
|---|---|
| `X` | 밸브 가운데 x. 한 줄이면 560, 두 줄이면 420 · 860 안팎 |
| `valve` | `dict(tag, code, coils=[(코일 태그, 채널, 뜻)], lines, photo)`. 코일은 14 먼저. 형식을 모르면 `code='?'` |
| `cyl` | `dict(tag, lines, photo, cushion=True, single=False)`. 비우면 예비 밸브 |
| `sens` | `[dict(tag, ch, label, end='rod' 또는 'cap', lines, photo)]` |
| `check` · `flow` · `vflow` | 파일럿 체크 · 포트 속도 조절 · T 앞 인라인 속도 조절의 설명 줄. `check`는 복동 하나일 때만 |
| `pilot` | 파일럿 튜브 지름. 기본 ø4 |
| `meter` | `'out'` 배기 조절 · `'in'` 급기 조절 |
| `lrs` | `dict(port='2' 또는 '4', lines)` 작동 배관 역류 감압. `sync`와 쓸 때는 `vflow`도 있어야 한다(T 앞) |
| `sync` | `dict(tag, lines, photo, x)` 같은 배관의 둘째 실린더. `x`는 왼쪽 끝. 첫째가 단동이면 둘째도 단동으로 그린다 |
| `sup` | `dict(supply_ref(…), x0=화살표 x)`. 비우면 돌려받은 `v['sup']`을 `supply_branch`에 |
| `dia` | 작동 배관 지름 |
| `CL` · `ccx` · `cy` · `vy` · `rod` · `vfx` · `ytube` | 실린더 길이 · 실린더 가운데 x · 실린더 y · 밸브 y · 로드 길이 · T 앞 부속의 벌림 · 배관 번호 y. 겹칠 때만 만진다 |

만드는 태그: 포트 부속은 실린더에서 가까운 순서로 `-MA1-VA1`, `-VA2` …. T 앞 부속은 밸브에서 가까운 순서로 `-Y1-V41`, `-V21` ….

2×3/2(`K`) 밸브는 출구가 포트 4 하나뿐이라 단동 실린더(`single=True`)에만 쓴다.

## 기호 (`pdraw`)

기호는 놓은 점과 포트 좌표 사전을 돌려준다. 선은 그 좌표에 `air()`로 잇는다.

| 함수 | 놓는 점 · 돌려주는 값 |
|---|---|
| `valve(p, x, y, code, s=22, ports=True, sp=14, coils=2)` | x = 이어지는 칸의 왼쪽, y = 위. `'4' '2' '1' '3' '5'` 좌표, `'14' '12'` 코일 끝 x, `'L' 'R'` 몸체 끝 x |
| `valve32(p, x, y, s=26, op='sol' · 'man', ports=True)` | x = 오른쪽 칸 왼쪽. `'1' '2' '3'`. 조립체 안쪽 밸브면 `ports=False`로 번호를 뺀다 |
| `cylinder(p, x, y, L, h, cushion, rod, magnet, single)` · `gripper(p, x, y, L, h, rod)` | 왼쪽 위. `cap` · `rod` 포트(아래), `top_l` · `top_r` 센서 자리 |
| `rotary(p, cx, cy, r)` | 반원 밑변 가운데에서 6 위. `cap` · `rod`(포트 1 · 2), `top_l` · `top_r` 센서 자리 |
| `cyl_sensor(p, x, y_top)` · `rot_sensor(p, x, y, cx)` | 실린더 윗면 · 요동 실린더 옆 |
| `check_pilot(p, x, y, h, pilot_side, plen)` | 위 가운데. `in` 아래 · `out` 위 · `pilot` |
| `flow_ctrl(p, x, y, h, meter)` | 위 가운데. `in` 아래 · `out` 위 |
| `regulator(p, x, y, s)` · `regulator_rev(p, x, y, s)` | 위 가운데. `in` 아래 · `out` 위 |
| `regulator_h(p, x, y, s)` · `filter_h(p, x, y, r)` | 가로. 감압은 왼쪽 끝, 필터는 가운데. `in` · `out` |
| `regulator_prop(p, x, y, s, ports=True)` | 위 가운데. `'1'` 아래 · `'2'` 위 · `'3'` 배기 · `coil` |
| `ejector(p, x, y, w, h)` | 왼쪽 위. `'1'` 왼쪽 · `'V'` 아래(진공) · `'3'` 오른쪽 |
| `vacuum_cup(p, x, y)` · `nozzle(p, x, y)` · `pswitch(p, x, y)` · `gauge(p, x, y)` · `silencer(p, x, y, down)` · `plug(p, x, y, horiz)` | 배관이 닿는 점(압력계는 원 중심). 돌려주는 값 없음 |
| `manifold_box(p, x, y, w, h)` · `loc_box(p, x, y, w, h, 이름, 설명)` | 일점쇄선 · 청록 파선 상자 |

| 선 · 글 | 쓰임 |
|---|---|
| `air(p, [(x, y), …], 'AS' · 'AW' · 'AP' · 'AE' · 'AD', tube=True)` | 공압 선. `tube=False`는 배관이 아닌 길. `tube=True`인 선은 30 pt를 넘으면 그 위에 번호나 쪽 연결 화살표가 있어야 한다(한 번에 그은 꺾은선마다) |
| `dot(p, x, y, 종류)` · `seg(p, 점들, 굵기)` | 접속점 · 기호용 선 |
| `tube(p, x, y, 번호, 지름)` · `htube(…)` | 세로 · 가로 배관 번호 |
| `blk(p, x, y, 태그, 줄들, side='start' · 'end', bottom=None)` | 설명 블록. (왼쪽 x, 태그 y, 폭, 다음 y)를 돌려준다 |
| `eref(p, x, y, 채널, 문서 종류, anchor)` | 전장도면 주소. `load_elec(json, 상대 경로)`를 부른 뒤에만 찍힌다 |

## 쪽에 직접 쓰기 (`iec_lib.Sheet`)

| 메서드 | 쓰임 |
|---|---|
| `p.t(x, y, 글, 크기, anchor, rot, color, weight=, link=, raw=)` | 글. 크기는 `F_TAG` · `F_DET` · `F_WIRE`. `weight`부터는 이름을 붙여 준다. `raw=True`는 글 점검에서 뺀다 |
| `p.add(svg)` | SVG 조각 |
| `p.xref(x, y, 방향, '번호 · 지름', 행선, key=)` | 쪽 연결. 방향 = `out_down` · `in_down` · `up` · `out_right` · `in_right` |
| `p.xref_inline(x, y, key, plan, col_x=)` | 글자 옆 주소. `plan`은 짝이 아직 없을 때 찍을 글로, 보통 `'?'` |
| `p.photo(key, 파일, x, y, h, w)` | 사진 |

표는 `book_style`의 `page_title` · `table_header` · `table_row`를 쓰거나 `table_pages`에 맡긴다. 직접 그린 표는 끝 y를 `p.table_end`에 넣으면 '표 넘침' 검사가 적용된다.

## 새 도면을 시작하는 순서

1. 작업 폴더를 만들고 12쪽 예제를 복사한다([11](../chapters/11-build-tools.md)). `REPO`를 고친다.
2. 원본 표를 코드 맨 앞이나 CSV로 모은다([01](../chapters/01-sources-data.md)). 예제의 값은 모두 지운다.
3. 유닛 이름 · 쪽 번호대 · 매니폴드 출구 배정을 먼저 정한다.
4. 공급 → 유닛 회로 → 목록 순으로 그린다. 쪽을 하나 그릴 때마다 `P()`를 함께 적는다.
5. 두세 쪽마다 `run_checks.py`를 돌린다. 끝에 몰아서 보면 고칠 것이 겹친다.
6. 원본을 거꾸로 짚어 빠진 것을 찾는다([12](../chapters/12-qa-release.md) "원본 대조").
