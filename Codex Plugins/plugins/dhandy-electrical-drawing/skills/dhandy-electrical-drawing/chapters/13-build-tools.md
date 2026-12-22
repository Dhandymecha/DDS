# 빌드와 도구

필요한 것: Windows, Microsoft Edge(PDF 인쇄), Python 3.11 이상, `pymupdf` · `Pillow`, Pretendard 글꼴 설치. 글꼴이 없으면 글 폭이 달라져 겹침이 생긴다(`run_checks`가 확인한다).

## 작업 폴더

스킬 폴더는 읽기만 한다. 새 작업 폴더에 도면 코드를 두고 엔진은 경로로 부른다. 엔진을 고쳐야 하면 `engine/`을 작업 폴더로 복사한 뒤 고치고 결과 문서에 남긴다.

```
<작업 폴더>/
├─ build.py        examples/mini_sample/build_sample.py를 복사해 시작
├─ 자료/            원본 표
└─ out/            산출물
```

`build_sample.py`는 자기 위치에서 스킬 폴더를 찾는다. 복사한 뒤에는 첫머리의 `REPO`를 스킬 폴더 절대 경로로 바꾸거나 환경 변수 `EDRAW_HOME`을 준다.

## 순서

```powershell
$env:PYTHONIOENCODING = 'utf-8'
python -I build.py out/도면.html                       # 그리기 + 짝 맺기. 짝 없는 행선이 있으면 종료 코드 1
python <스킬>/tools/run_checks.py out/도면.html         # PDF + 검사 전부 + PNG. 하나라도 걸리면 종료 코드 1
```

`run_checks`가 하는 일: 링크가 살아 있는 PDF 만들기, 쪽 수 · 링크 · 글꼴 확인, 도곽 밖 · 글자 겹침 · 선 걸침 · 사진 겹침, 글자 단위 겹침 · 글자를 지나는 선, 번호 없는 단선, PLC 박스 글 넘침, 짝 없는 행선, 글 점검 목록, 쪽마다 PNG. 산출물은 `out/검사/`와 `out/png/`.

**Edge가 들어가는 명령은 PowerShell에서 돌린다.** Git Bash나 폴더 제한이 있는 실행 환경에서는 멈출 수 있다.

## 도구

| 도구 | 쓰임 |
|---|---|
| `run_checks.py <html> [--dpi 110] [--no-png] [--groups n]` | 위 순서의 검사 전부 |
| `book_finish.py` | `finish(book, out_html)`: 짝 맺기 · 설명 블록 링크 점검 · HTML · `미연결_참조.json` · `글_점검.json` |
| `part_pdf.py <html> <pdf> 3,5-7` | 고른 쪽만 빨리. 쪽 사이 링크는 끊긴다(확인용) |
| `fast_pdf.py <html> <pdf> [묶음 수]` | 링크가 살아 있는 전체 PDF. 60쪽이 넘으면 묶음 6 |
| `pagecrop.py <pdf> <폴더> [dpi]` · `cropx.py <pdf> <png> 쪽:x:y …` | 쪽 PNG · 부분 확대 |
| `get_photo.py <형번> <주소 또는 파일> [--dir 사진] [--maker] [--list] [--pick n] [--page n] [--clip x0,y0,x1,y1] [--series 형번]` · `get_photo.py --csv 목록.csv` | 제품 사진을 받아 다듬고 출처를 적는다([05](05-part-notation.md)). 받지 못하면 종료 코드 1 |
| `grepdoc.py <pdf> '정규식' …` | PDF 글 검색 |
| `tdiff.py` · `tdiff2.py <옛> <새> <json>` | 글 차이(쪽 번호로 · 쪽 제목으로 짝) |
| `lostl.py <옛> <새>` | 괄호가 사라지거나 짧아진 줄(값 손실) |
| `regress_check.py <옛> <새> <json> [--expect json]` | 쪽마다 선번 수 감소(실패) · 선 색 변화(경고) |
| `qa_page.py` · `qa_cross.py` · `qa_gfx.py` · `nolabel_geo.py` | 검사기 하나씩 |

- 쪽 번호 인자는 도면 PAGE 칸 번호다(PDF 순번이 아님).
- `qa_cross` · `qa_gfx` · `nolabel_geo`는 문제를 찾아도 종료 코드 0이다. 따로 돌리면 출력 숫자를 읽는다. `run_checks`는 숫자를 읽어 판정한다.
- `nolabel_geo`는 DC · 신호 · PE · N 선만 본다. 검은 AC 선(L · L1~L3)의 선번은 그림으로 본다.
- 도면이 300쪽을 넘으면 HTML 만들기 1~3분, PDF 2~3분, 검사 1~5분이 걸린다. 백그라운드로 돌린다.

## 주의

- 대상 PDF가 뷰어에 열려 있으면 덮어쓰지 못한다. 닫고 다시 한다.
- 파이썬 파일을 스크립트로 고칠 때 줄 끝을 보존하고 BOM을 넣지 않는다.
- 역슬래시가 든 파이썬 글을 셸 heredoc으로 넘기면 `\\1`이 제어 문자로 바뀔 수 있다. 파일로 만들어 돌리고, 고친 뒤 탭 · 줄바꿈 밖의 제어 문자가 없는지 센다.
- `.replace(…, 1)`은 다른 함수의 같은 줄을 바꿀 수 있다. 바꾼 줄을 확인한다.
- 산출 폴더에는 후보 PDF 하나만 둔다. 미리 보기는 하위 폴더로 옮긴다. 다른 검토자가 옛 미리 보기를 열어 틀린 판정을 낸 일이 있다.

## 점검표

- [ ] `run_checks` 통과. 못 돌린 검사는 보고에 적었다.
- [ ] PNG를 모두 봤다.
- [ ] 앞 판이 있으면 `tdiff2` · `regress_check`로 의도한 쪽만 바뀌었는지 봤다.
