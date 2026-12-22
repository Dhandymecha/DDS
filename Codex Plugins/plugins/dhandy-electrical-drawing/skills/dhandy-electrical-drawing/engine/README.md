# 도면 엔진 안내

파이썬으로 쪽마다 SVG를 그려 HTML 한 파일로 묶고, Edge 인쇄로 PDF를 만든다.

| 파일 | 하는 일 |
|---|---|
| `iec_lib.py` | 글자 크기 · 선 색 · 기호, `Book`(쪽 묶음 · 짝 맺기), `Sheet`(그리기), 도곽 · 표제란, HTML 쓰기 |
| `book_style.py` | 표준 표 · 제목 |
| `netlink.py` | 링크 없는 전위명 글자를 초록 링크로 |
| `make_pdf.py` | PDF 출력 · 링크 변환 · 품질 검사 함수(`tools/fast_pdf.py`가 쓴다) |
| `logo_dhandy.svg` | 표제란 회사 로고 |

엔진에는 기본 그리기 함수만 있다. 드라이브 · 로봇 · 안전 카드처럼 제품마다 다른 쪽은 장의 규칙과 형번 자료를 보고 이 함수들로 그린다.

## Sheet 그리기 API (iec_lib.Sheet)

좌표는 pt, 원점은 왼쪽 위, A3 가로 1190.55 × 841.89. 열 폭은 (W−3)/10.

| 메서드 | 쓰임 |
|---|---|
| `t(x, y, s, size, anchor, rot, color, weight, link, raw, keep)` | 글. 표기 변환 · 장치명 굵게 · 글 점검을 자동으로 한다. `raw=True`면 그대로 |
| `wire(pts, kind)` | 선. kind = L(단상 상선, 검정) · L1 · L2 · L3 · N · PE · P · M · S. 색 · 점선은 `iec_lib.NET` |
| `line(pts, w, dash)` · `rect(x, y, w, h, sw)` · `junction(x, y, kind)` | 기호용 선 · 상자 · 접속점 |
| `wire_label(x, y, 번호, 색, 단면적)` | 세로 선 선번(사선 + 세로 글 + 색 · 굵기) |
| `hlabel(x, y, 번호)` | 가로 선 선번 |
| `wire_name(x, y, 번호, right)` | 전위 이름만(케이블 줄과 함께) |
| `wire_strand(x, y, 가닥번호, side)` | 아무것도 그리지 않음 |
| `cable(xs, y, 번호, 규격, 심색, side, ext, wrap2)` · `cable_fit(…, lo, hi, wrap, tight)` · `vcable(x, ys, …)` | 다심 케이블 줄. 규격 글은 `iec_lib.cab_spec(행)`, 길이 글은 `len_m(행)` |
| `mouth_tag(x, y, 번호, 반대끝)` | 목태그 2줄 |
| `info(xr, y, 태그, 줄들)` | 장치 정보 블록. 줄은 글 또는 `(글, 색)`. 쪽 링크(`DEV:`)는 맨 아래에 자동 |
| `logo(xr, y, 제조사)` | 제조사 로고. 크게 그린 장치 상자 안에만 |
| `breaker` · `contactor` · `contact` · `coil` · `terminal` · `ground` · `use` | 기호(아래 "기호와 그리는 함수") |
| `photo(key, path, x, y, h, w)` | 사진. `key`는 형번, `path`는 그림 파일. 파일은 작업 폴더에 둔다 |
| `xref(x, y, 방향, 선번, 행선, key, up, wrap)` | 쪽 연결 화살표. 방향 = out_down · in_down · out_right · in_right · up(아래 "쪽 연결의 글자 배치") |
| `xref_inline(x, y, key, plan, target, anchor)` | 글자 옆 주소 |
| `mark(x, y)` | 검사용 표식(번호를 대신하지 않는다) |

### `t()`의 link 값과 앵커

`t(…, link=값)`은 `<a href="#값">` 하나로 글을 감싼다. 값에 `#`를 붙이지 않는다(엔진이 붙인다). 글 색은 자동으로 바뀌지 않으므로 초록은 `color=GREEN`(`iec_lib`)으로 직접 준다. 값이 가리킬 앵커 id는 이 중 하나다.

| 앵커 | id | 비고 |
|---|---|---|
| 쪽 | `p{쪽 번호}` 예 `p2` | 쪽 SVG의 id. 쪽 전체로 간다 |
| 쪽 연결 · 글자 옆 참조 | `p{쪽}-xr-{n}` · `p{쪽}-xi-{n}` | `xref` · `xref_inline`이 만든다. 부른 직후 `book.xrefs[-1]['id']`로 읽는다 |
| 직접 만든 앵커 | 지은 이름 | `p.add('<g id="rc2"/>')` 또는 `p.use(이름, x, y, id='…')`. 책 전체에서 유일해야 한다 |

개별 기호(접점 · 코일)에는 자동 앵커가 없다. 없는 id를 가리키면 PDF에서 링크가 버려진다(`fast_pdf`가 자리표를 넣는 것은 다른 묶음에 있는 id뿐이다). 예: `p.t(x + 4, 306, '13', F_DET, color=GREEN, link='p2')`. 같은 key 짝으로 거는 링크는 `link`를 쓰지 않고 `xref` · `xref_inline`에 맡긴다.

### 기호와 그리는 함수

`use(이름, x, y)`는 기호를 놓고 앵커 좌표 사전을 돌려준다. 기호는 `iec_lib.SYMBOLS`에 있다. 선은 앵커에 맞춰 직접 긋는다.

| 이름 | 크기 · 앵커(놓은 점 기준) | 쓰임 |
|---|---|---|
| `terminal` | 반지름 2.8 원, `c` (0, 0) | 단자 |
| `cb_pole` | 높이 66, `in` (0, 0) · `out` (0, 66) · `link` (−4, 25) | 차단기 한 극(`breaker`가 부른다) |
| `mc_pole` | 높이 66, `in` · `out` | 접촉기 주접점 한 극(`contactor`) |
| `no_v` · `nc_v` | 높이 40, `top` (0, 0) · `bot` (0, 40) · `act` | a · b 접점(`contact`) |
| `coil_v` | 높이 40, 가운데 20 × 14 상자, `top` · `bot` | 코일(`coil`) |
| `pb` · `emo` | 앵커 없음, 접점 왼쪽에 붙는 조작부 | 푸시버튼 · 비상정지(`contact(…, op='pb' 또는 'emo')`) |
| `handle` | 8 × 8 | 차단기 손잡이(`breaker(…, handle=True)`) |
| `rcd2` | 앵커 `c` | 누전 표시(`breaker(…, rcd=True)`) |
| `pe` | 높이 6, 녹색 | 접지(`ground`) |
| `xr_down` · `xr_up` · `xr_right` | 7.8 삼각형 | 쪽 연결 화살표(`xref`가 부른다) |
| `acdc` | 52 × 44 | AC/DC 변환 표시 |
| `sine` · `spd_mark` | 장식 | 교류 표시 · SPD |

| 함수 | 시그니처 | 메모 |
|---|---|---|
| `breaker` | `breaker(xs, y, pins, handle=False, rcd=False)` | `xs` 극 x 목록(극 간격 45.3), `y` 위 단자, `pins` = `[('1','2'), ('3','4')]`. 아래 단자는 y+66. 극 사이 점선 연동 |
| `contactor` | `contactor(xs, y, pins)` | 주접점. 코일은 따로 `coil` |
| `contact` | `contact(x, y, kind='no', op=None, pins=('', ''))` | `kind` 'no' · 'nc', 위 단자 y · 아래 y+40. 릴레이 접점(13-14 등)도 이것으로 그리고 `pins`에 접점 번호 |
| `coil` | `coil(x, y, pins=('A1', 'A2'))` | 릴레이 · 접촉기 · 밸브 코일 |
| `terminal` · `ground` | `terminal(x, y, label)` · `ground(x, y, 태그, ref_key)` | |

엔진에 기호가 없는 부품은 아래처럼 직접 그린다.

- 램프: 반지름 8 원 + 대각선 두 개(⊗). + 쪽 선은 `P`, − 쪽 선은 `S`. 사진 상자 없이 인라인.
- 솔레노이드 밸브: 20 × 14 상자 + 대각선 한 개(코일 상자에 사선). 밸브 본체는 사진이 든 장치 박스(100 × 104).
- 릴레이: 코일은 `coil`, 접점은 `contact`. 상자로 묶지 않는다([05](../chapters/05-part-notation.md)).

처음이면 [examples/mini_sample/build_sample.py](../examples/mini_sample/build_sample.py)부터 돌린다. 아래 내용을 4쪽짜리 실행 예제로 모두 보여 준다.

### 책 만들기와 저장 순서

```python
book = Book(dict(date=…, design=…, project=…, func='EQ01', group='MA', loc='MP', doc='MUL', rev='v0.1.0', total=''))
p = book.page(no, prev, nxt, title)     # prev · nxt는 도곽 왼쪽 · 오른쪽 위 글('← 2' 등)
p.loc = 'MP'; p.doc = 'PLC'             # 표제란 + 칸, & 칸(문서 종류)
… 그리기 …
unres = book.resolve()                  # key 짝 맺기 · 주소 · 링크. 짝 없는 행선 목록을 돌려준다(파일은 쓰지 않는다)
write_html(book, out_path, '')          # 세 번째 인자(logo_b64)는 쓰지 않는다
```

- 표제란 칸 비우기: `p.loc = ''`(+), `p.grp = ' '`(++, 빈칸 한 자). `p.place`를 주면 + 칸 글만 바뀐다.
- meta 키: `date · design · project · func(=) · group(++) · loc(+) · doc(&) · rev · total`. 쪽마다 `p.loc` · `p.doc`를 주지 않으면 meta 값이 쓰인다.
- 따로 만든 책의 끝은 `tools/book_finish.finish(book, out_html)`가 짝 맺기 · 설명 블록 링크 점검 · HTML · 점검 파일을 한 번에 한다(예제 마지막 줄).
- 문서 종류 코드(`p.doc`): `SIN` 단선도 · `MUL` 결선도 · `PLC` I/O · `SAF` 안전 · `LAY` 배치 · 위치 · `NET` 통신 · `SPEC` 표 · 앞부분. 쪽 주소 `&PLC/430.2`의 앞부분이 된다. 새 코드를 지어 쓰지 않는다.
- 링크 대상 우선순위(`resolve` 안 `role`)는 쪽 **제목 글자**로 정한다: 제목에 '요약표'가 있으면 요약표, 'I/O 목록'이 있으면 I/O 목록, 그 밖은 장치 쪽. 쪽 제목을 지을 때 이 낱말을 지킨다.

### 쪽 연결(xref)의 글자 배치

- `xref(x, y, 방향, 선번, 행선, key=…)`: `wire`는 선번(전위명), `target`은 행선 글자(상대 기기 · 단자), `key`는 짝 이름. 짝이 맺어지면 주소가 붙는다.
- **방향 값은 글자 배치만 정한다.** 짝은 key로만 맺고 방향은 검사하지 않는다. `out_down` · `in_down`은 같은 아래쪽 삼각형이고, `in_right` · `out_right`는 글자 자리만 다르다. `up`은 위쪽 삼각형이다. 선이 화살표에서 시작하면 in, 화살표로 끝나면 out으로 쓰면 읽기 쉽다.
- 세로 화살표의 행선 글자는 화살표 위로 글 길이만큼(보통 40~70 pt) 올라간다. `up=True`면 주소 / 선번도 위로 간다. 쪽 맨 위 화살표는 제목 · 부제와 겹치지 않게 y 140 이상에 둔다(아래 "본문 자리").
- 세로 화살표(`out_down` · `in_down`): 행선 글자는 선 왼쪽 세로, 주소 / 선번은 선 오른쪽 세로(+9.5 pt). 위로 도곽(y 30)을 넘으면 행선이 화살표 아래로, 아래로 표제란을 넘으면 주소 / 선번이 화살표 위로 자동으로 간다. `up=True`는 주소 / 선번을 늘 화살표 위로 올린다(화살표 아래 선이 짧거나 다른 글과 겹칠 때).
- 가로 화살표(`in_right`): 주소 / 선번은 화살표 왼쪽, 행선은 위. 도곽 왼쪽을 넘으면 위 줄로, `wrap=True`면 두 줄.
- `xref_inline(x, y, key, plan='?', col_x=None)`: 상대 쪽에 찍히는 열은 글자를 놓은 x로 정한다. 글자를 기호에서 떨어뜨려 놓으면 `col_x=기호 x`를 준다. 빠뜨리면 틀린 열이 찍히고 검사는 잡지 못한다.
- 글자 옆 주소(박스 안 · 표 칸 · 장치 설명). 짝이 없으면 아무것도 그리지 않는다. `plan`은 옛 인자이고 '?'로 둔다. I/O 목록 표의 '쪽' 칸 링크도 이것으로 단다.
- 행선 글자에 `@@PIN@@{key}@@{기본 글}`을 쓰면 상대 쪽이 `book.pinmap[key]`에 남긴 실제 단자 번호로 바뀐다(인입 쪽 도착 단자처럼 상대 행을 글로 보여야 할 때).

### 링크 없는 전위명 · 채널 글자를 초록 링크로(`netlink.py`)

`wire_label` · `hlabel` · `wire_name`에는 link 인자가 없다. `netlink.check`가 빌드 끝에서 한꺼번에 바꾼다. 계약은 다음과 같다.

- 호출: `import netlink; rep = netlink.check(book, apply=True)`. `engine`이 `sys.path`에 있어야 한다(`iec_lib`를 불러온다). `apply=False`면 세기만 하고 글은 안 고친다.
- 입력: `book.resolve()`를 이미 부른 `Book`. `book.xrefs`의 `ok` · `link` · `wire` · `x` · `y` · `col`과 각 쪽의 `netlabels`를 읽는다.
- 실행 위치: `resolve()` 뒤, `write_html()` 앞. HTML을 쓴 뒤에는 소용없다.
- 대상: `Sheet.wire_name`이 `netlabels`에 올린 글자뿐이다. `wire_label` · `hlabel` 글자는 올리지 않아 못 본다. 핀 이름 모양(`A` · `U` · `FG` 등)은 제외한다.
- 규칙: 같은 쪽 가까이(x ±16, y ±150)에 같은 전위명의 짝 있는 화살표가 있으면 '링크됨'으로 세고 그대로 둔다. 없으면 다른 쪽의 짝 있는 화살표(같은 위치 우선) 또는 같은 채널의 `IO:` 끝으로 건다. 그것도 없고 `P24…` · `M00…` 꼴이며 제목에 '전위 요약'이 든 쪽이 있으면 그 쪽(`p{쪽}`)으로 건다. 나머지는 '임시'.
- 바꾸는 것: 해당 `<text>`(검정 `fill="#000"`)를 초록으로 칠하고 `<a href="#id"><title>주소</title>…</a>`로 감싼다. 임시는 회색 + `<title>임시</title>`. 글자가 늘지 않는다.
- 반환: `{'링크됨': n, '링크 추가': n, '핀 이름(대상 아님)': n, '임시': [{'쪽', '전위', 'x', 'y'}, …]}`. 파일은 쓰지 않으므로 필요하면 호출한 쪽이 `링크_점검.json`으로 쓴다.
- `finish(book, out, netlinks=True)`로 부르면 그 자리에서 함께 돌리고 `링크_점검.json`을 쓴다.
- 한계: `wire_label` · `hlabel` 글자에 링크를 달려면 `t(…, color=GREEN, link=…)`를 직접 쓴다.

### 조용히 넘어가는 것(직접 점검)

- **`DEV:` key**: `Sheet.info()`는 장치 설명 블록마다 `DEV:{태그}` key를 만든다. 짝(단선도 상자 ↔ 결선도)이 없으면 `resolve`가 미연결 목록에 올리지 않고 빈 줄로 둔다. 짝이 없을 장치는 링크 줄을 빼고(예제의 `desc(…, dev_key=None)`), 빌드 끝에 key 끝 수를 세어 `DEV:` 한 끝짜리를 점검한다(예제 마지막 부분).
- **글 점검**: 엔진은 글을 지우지 않는다. 결정 경위 · 날짜 · 문서 인용 · 설명 문장으로 보이는 글을 `iec_lib.NOTES`에 모으고 `finish`가 `글_점검.json`으로 쓴다. 맞는 글도 걸리므로 목록을 보고 판단한다. `raw=True`로 쓴 글은 보지 않는다.
- **안전 채널 표기**: 화면에서 `2.02X00`을 `2.02SX00`으로 바꾸는 것은 `iec_lib.SAFE_PREFIX`(안전 카드 슬롯 집합, 처음엔 비어 있음)가 정한다. 책을 만들기 전에 넣는다.

### 표준 치수

| 요소 | 치수 |
|---|---|
| PLC 박스 | 폭 84 × 높이 66, 가로줄 y+13 · y+26, 신호 최대 4줄(줄 간격 8.6), 카드 단자 줄 y+62, 아래 주소 y+76. 예제의 `plc_box`는 넓은 단순판 |
| 출력 기기 박스 | 100 × 104, 램프(인라인)는 높이 34 |
| 장치 쪽 사진 없음 상자 | 110 × 80, 회색 #F4F5F7 · 테두리 #9AA0A6 |
| 위치 쪽 설명 상자 | 150 × 62 |
| `wire_label` | 사선 ±2.8, 번호는 x−4.6 세로, 색은 x+5 · y−2.5, 굵기는 x+5 · y+7.8 |
| 본문 자리 | 제목 기준선 y 40(`page_title`), 부제 y 53. 본문은 y 75 이상, 위로 글이 붙는 쪽 연결 화살표는 y 140 이상. 아래는 표제란 위 y 812까지 |
| 나란한 선 간격 | 14 pt 이상 |
| 단자 기호 | 반지름 2.8 원 |

### 표 함수(book_style)

| 함수 | 쓰임 |
|---|---|
| `page_title(p, x, y, 제목, 부제='', bar=True)` | `y`는 제목 글자 기준선. 부제는 y+13 |
| `section_title(p, x, y, 글)` | 10 pt 굵게 소제목 |
| `table_header(p, x, y, [(폭, 제목), …])` | 표 머리(높이 15). 다음 y를 돌려준다 |
| `table_row(p, x, y, 폭들, 값들, nowrap=(…), numeric=(…), raw=(…), colors={…}, height=, links={열: 링크 id})` | 한 행. `nowrap` 칸은 줄바꿈 없음(ID 칸), `numeric`은 오른쪽 정렬. 줄 수에 맞춰 높이를 15의 배수로 늘리고 다음 y를 돌려준다 |
| `wrap(값, 폭, nowrap=False)` | 칸 폭 줄바꿈 |

### 글꼴 확인

Pretendard가 없으면 대체 글꼴로 그려져 글 폭이 달라지고 겹침 검사 결과가 달라진다.

```powershell
Get-ChildItem C:\Windows\Fonts, "$env:LOCALAPPDATA\Microsoft\Windows\Fonts" -ErrorAction SilentlyContinue | Where-Object Name -like '*Pretendard*'
python -c "import pymupdf,sys; print({f[3] for f in pymupdf.open(sys.argv[1])[0].get_fonts()})" out.pdf   # PDF에 박힌 글꼴 이름
```

## 새 도면을 시작하는 순서

1. 작업 폴더를 만들고 `examples/mini_sample/build_sample.py`를 복사한다([13](../chapters/13-build-tools.md) "작업 폴더").
2. 원본 표를 코드 맨 앞이나 CSV로 모은다([01](../chapters/01-sources-data.md)).
3. `META`의 설비 코드 · 함 · 판 · 날짜를 바꾸고, 안전 카드 슬롯을 `SAFE_PREFIX`에 넣는다.
4. 쪽 목록을 먼저 정하고 쪽 연결 key를 짝으로 적어 둔다([06](../chapters/06-crossref-links.md)). 그다음 전원 → 분배 → I/O → 안전 → 목록 순으로 그린다.
5. 두세 쪽 그릴 때마다 `run_checks.py`를 돌린다. 끝에 몰아서 보면 고칠 것이 겹친다.
6. 원본을 거꾸로 짚어 빠진 것을 찾는다([14](../chapters/14-qa-release.md) "원본 대조").
