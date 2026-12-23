# dhandy-electrical-drawing (단디메카 전장도면)

새 설비의 전장도면을 A3 HTML · PDF로 그리고, 기존 도면을 고치고, 검사하는 스킬이다. 사용법은 `skills/dhandy-electrical-drawing/SKILL.md`.

![예제 도면](assets/drawing-sample.png)

## 들어 있는 것

| 폴더 | 내용 |
|---|---|
| `chapters/` | 작도 규칙 17장: 자료 · 쪽 구성 · 글자와 표 · 선번 · 부품 표기 · 링크 · 전원 · I/O와 안전 · 드라이브와 로봇 · 배치도 · 검사 · 현장 변경 |
| `engine/` | 파이썬 도면 엔진과 API 안내 |
| `tools/` | PDF 만들기, 검사(`run_checks.py`), 앞 판과 비교, 제품 사진 받기(`get_photo.py`) |
| `examples/` | 4쪽 최소 예제(`mini_sample`), 표지부터 안전 회로 · PLC까지 18쪽 예제(`small_book`). 값과 회로는 지어낸 것 |
| `qa/` | 스킬 자체 점검(`check_skill.py`) |

## 필요한 것

- Windows, Microsoft Edge, Python 3.11 이상, `pymupdf`, `Pillow`
- Pretendard 글꼴

## 한계

- 자동 검사는 글과 선의 모양을 본다. 회로가 맞는지는 전장 담당자가 확인한다.
- 드라이브 · 로봇 · 안전 카드의 결선은 제품 자료를 보고 그린다. 제품별 완성 쪽은 들어 있지 않다.
- 제조사 로고와 제품 사진은 넣지 않았다. 사진은 `tools/get_photo.py`로 그때그때 받는다(05장). 로고는 작업 폴더의 엔진 사본에 `logos/{제조사}.svg`로 둔다.

## 버전

- 1.1.0 (2026-12-22): 제품 사진을 받아 다듬고 출처를 적는 `tools/get_photo.py`와 절차(05장) 추가. Microsoft Edge가 기본 위치에 없을 때 찾는 순서와 나눠 만들기(`fast_pdf.py`)의 묶음 수 자동 결정 추가. 글자 사이로 지나가는 선도 잡도록 `qa_cross.py` 보강.
- 1.0.0 (2026-12-22): 첫 등록.
