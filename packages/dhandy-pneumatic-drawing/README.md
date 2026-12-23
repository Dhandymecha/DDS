# dhandy-pneumatic-drawing (단디메카 공압도면)

새 설비의 공압도면을 A3 HTML · PDF로 그리고, 기존 도면을 고치고, 검사하는 스킬이다. 사용법은 `skills/dhandy-pneumatic-drawing/SKILL.md`.

![예제 도면](assets/drawing-sample.png)

## 들어 있는 것

| 폴더 | 내용 |
|---|---|
| `chapters/` | 작도 규칙 14장: 자료 · 쪽 구성 · ISO 1219 기호 · 태그와 배관 번호 · 선과 튜브 · 공급 계통 · 밸브 회로 · 밸브 터미널 · 전장도면 링크 · 검사 · 현장 변경 |
| `engine/` | 파이썬 도면 엔진과 API 안내. 도곽과 글자 규칙은 전장도면 스킬과 같다 |
| `tools/` | PDF 만들기, 검사(`run_checks.py`), 전장도면 주소 뽑기(`elec_refs.py`), 앞 판과 비교, 제품 사진 받기(`get_photo.py`) |
| `examples/` | 4쪽 최소 예제(`mini_sample`), 공급 계통부터 밸브 터미널 · 배관 목록까지 12쪽 예제(`small_book`). 값과 회로는 지어낸 것 |
| `qa/` | 스킬 자체 점검(`check_skill.py`) |

## 필요한 것

- Windows, Microsoft Edge, Python 3.11 이상, `pymupdf`, `Pillow`
- Pretendard 글꼴

## 한계

- 자동 검사는 글과 선의 모양, 번호와 목록이 맞는지를 본다. 회로가 맞는지는 공압 · 기구 담당자가 확인한다.
- 전장도면 링크는 `dhandy-electrical-drawing`으로 만든 PDF를 기준으로 건다. 다른 프로그램으로 그린 전장도면은 주소표를 따로 만들어 준다(09장).
- 유압 회로와 배관 P&ID에는 쓰지 않는다.
- 제조사 로고와 제품 사진은 넣지 않았다. 사진은 `tools/get_photo.py`로 그때그때 받는다(10장).

## 버전

- 1.0.0 (2026-12-22): 첫 등록.
