# dhandy-docs (단디메카 문서 통합)

모든 문서는 md 원고와 `doc.json`에서 HTML로 만들고, 제출본은 그 HTML을 PDF로 변환한다. Word는 고객이 편집 파일을 요구할 때만 같은 원고에서 뽑는다. Excel 표·견적서·WBS와 PPT 작성 규칙과 16:9 HTML 발표 양식도 함께 들어 있다. 사용법은 `skills/dhandy-docs/SKILL.md`.

## 들어 있는 것

| 폴더 | 내용 |
|---|---|
| `references/` | 공통 규칙, 글자·간격·인포그래픽 기준(`typography-and-infographics.md`), 원고 md 꼴, `doc.json` 항목 |
| `word/` | 기준본 `reference-v1.12.docx`, 스타일 가이드, 빌드(`build_word.py`)·Word 구조 QA |
| `html/` | CSS·템플릿, 빌드(`build_html.py`), PDF 인쇄(`print_pdf.py`), 인포그래픽 도구(`infographic.py`, `infosvg.py`) |
| `excel/` | 견적서 기준본·규칙, WBS 기준본, md 표 → xlsx |
| `pptx/` | PPT 작성 규칙과 형식 선택(기본형 / 보고용 / 대외 PT용). 기본형 템플릿 파일은 공개 저장소에 올리지 않으므로 사내 공유 폴더에서 `pptx/assets/`에 넣어 쓴다. 보고용과 대외 PT용(Lumen)은 `dhandy-ppt-template` 플러그인 |
| `qa/` | 표지 풀 블리드 검사, HTML PDF 쪽 넘김 검사, 고객 문서 글자 검사, 그림 해상도·높이 검사 |
| `skills/dhandy-ppt-html/` | PPT 디자인 기반 16:9 HTML 셸·빌더·장표 검수 지침 |
| `skills/dhandy-equipment-manual/` | 설비 매뉴얼(기구 구성·기본 안전지침·UI/HMI 운전·유지보수·알람 조치, A4 25쪽 안팎). 쪽 틀 3종, 목록 파일에서 표 만들기, 입력 필요 빈칸 목록, 알람·점검 주기·금지어·쪽 넘김 검사, 지어낸 설비 예제 |
| `skills/dhandy-writing/` | 한국어 문체 기준(AI 문체·번역투 걷어내기)과 원고 검사 `check_writing.py` |

## 필요한 것

- Python 3.11 이상, `pymupdf`, `matplotlib`(인포그래픽), Pretendard 글꼴
- Word PDF는 Windows Word 데스크톱, HTML PDF는 Playwright(chromium) 권장, 없으면 Microsoft Edge

## 버전

- 1.4.0 (2026-12-29) · 설비 매뉴얼 스킬 `dhandy-equipment-manual` 추가. 기본 안전지침 문구, 쪽 틀 3종(기구 구성·UI/HMI·유지보수), csv·xlsx 알람·소모품 표 만들기, 「입력 필요」 노란 칸과 빈칸 목록, 알람 누락·중복·점검 주기 불일치·금지어·쪽 넘김 검사, 지어낸 설비 예제. 기존 빌더·서식·검사는 그대로 쓴다.
- 1.3.8 (2026-12-23) · PPT 형식 이름을 기본형 / 보고용 / 대외 PT용으로 정리. 업체 주간보고·정기 보고용 "보고용"은 `dhandy-ppt-template` 1.1.0에 있다.
- 1.3.7 (2026-12-21) · 견적서 도장 위치를 표지 오른쪽 위 OFFICIAL QUOTE 묶음 옆(26pt)으로 되돌림.
- 1.3.6 (2026-12-21) · 견적서 표지에 회사 도장 기본 포함(공급자 정보 옆), 도장·발행일 검수 항목과 수정 견적서 인계 주의 추가.
- 1.3.5 (2026-12-14) · PPT 테마 선택 추가: 기존 디자인 / Lumen Light / Lumen Dark. Lumen 템플릿은 `dhandy-ppt-template` 플러그인(`$artifact-template-ppt`). 기존 기준본은 그대로.
- 1.3.0 (2026-12-03) · 기본 형식을 HTML → PDF로 변경. 발표 자료도 16:9 HTML → PDF. Word·pptx는 요청 때만, 견적·WBS는 Excel 유지.
- 1.2.0 (2026-12-03) · 문체 기준 스킬 dhandy-writing 추가. HTML→PDF 쪽 넘김 자동 맞춤과 검사(`check_pagebreak.py`), 인포그래픽 SVG 블록(`infosvg.py`), 문서 관리 쪽(`control`), 행간 조정.
- 1.1.0 (2026-11-24) · PPT(HTML) 스킬 추가. 브라우저 장표 탐색 및 16:9 인쇄를 지원합니다.
- 1.0.0 (2026-11-24): 첫 등록. Word·HTML 글자·간격·색 통일, 인쇄 머리말·바닥글, 인포그래픽 규칙과 도구, 제목 쪽 끝 홀로 남음 방지, 그림 높이 150 mm 제한, 장 번호 주황.