---
name: dhandy-docs
description: 단디메카 문서 통합 스킬. 모든 문서(보고서·사양서·위험성평가서·SOP·수행계획서·URS·FAT 문서·제안서·내부 문서)는 HTML로 만들고, 제출·배포본은 그 HTML을 PDF로 변환해 낸다. 발표 자료는 16:9 HTML에서 PDF로 뽑는다. Word(docx)·PPT(pptx)는 고객이 편집 파일을 요구할 때만 같은 md에서 만든다. 견적서·WBS·대응표는 Excel. 표지는 A4 전체를 채운다(풀 블리드). "문서 만들어", "제출용으로", "Word로", "PDF로", "HTML 문서", "엑셀로", "견적서", "WBS", "제안서", "PPT", "발표 자료", "단디메카 양식" 요청에 쓴다. 예전 dhandy-doc-style·artifact-template-word·artifact-template-dhandy·dhandy-ppt-builder·artifact-template-excel-wbs를 이 스킬이 묶는다.
---

# 단디메카 문서 통합 스킬

한 곳에서 형식을 고르고, 공통 규칙을 한 번만 지키게 한다. 회사 기준본(Word·Excel·PPT)은 그대로 복사해 쓰고, 이 스킬의 도구가 내용을 채운다.

`SKILL_DIR` = 이 파일이 있는 폴더(`~/.claude/skills/dhandy-docs`, Codex는 `~/.codex/skills/dhandy-docs` 같은 폴더).

## 1. 먼저 형식을 고른다

| 누가 · 어떻게 읽나 | 형식 | 도구 |
|---|---|---|
**기본은 HTML이다.** 문서는 모두 HTML로 만들고, 내보낼 때는 그 HTML을 PDF로 변환한다. 원본은 늘 HTML(과 그 md 원고)이고 PDF는 변환 결과다. PDF를 고칠 일이 생기면 원고를 고쳐 HTML부터 다시 뽑는다.

| 누가 · 어떻게 읽나 | 형식 | 도구 |
|---|---|---|
| 고객에게 제출, 인쇄·결재·보관 | **HTML → PDF** (기본, `"control": true`로 문서 관리 쪽 포함) | `build_html.py`, `print_pdf.py` |
| 사내·고객이 화면에서 찾아 읽음, 문서 묶음 전환·검색 | **웹 HTML** (+ PDF) | `html/scripts/build_html.py`, `print_pdf.py` |
| 제안서·발표·완료 보고 | **16:9 HTML → PDF** | [dhandy-ppt-html](../dhandy-ppt-html/SKILL.md) |
| 고객이 편집 가능한 Word 파일을 요구함 | 같은 md로 Word(docx) 추가 | `word/scripts/build_word.py` |
| 고객이 pptx 파일을 요구함 | PPT(16:9), 형식 선택: 기본형 / 보고용 / 대외 PT용 | 기본형은 `pptx/` (README.md), 보고용과 대외 PT용은 `$artifact-template-ppt` |
| 견적서 | Excel 견적 기준본 + 고객용 PDF | `excel/quote/` (quote-rules.md) |
| 일정·WBS | Excel WBS 기준본 | `excel/wbs/` |
| 여럿이 같이 고치는 표(대응표·확인 목록·BOM 정리) | Excel 표 | `excel/scripts/md_tables_to_xlsx.py` |
| 관리자가 휴대폰으로 고를 결정·시안 | 화이트보드 + 이미지(PNG) | 문서 스킬 대상 아님 |

Word·pptx는 요청이 있을 때만 만든다. 이때도 HTML·PDF가 기준이고 Word는 같은 md에서 뽑은 편집용 사본이다. 견적서·WBS는 수식과 기준본 서식이 있어 Excel로 둔다.

## 2. 서로 보완하는 방식

- **원고는 md 하나**: 같은 md·같은 `doc.json`을 HTML 빌더가 읽고, Word가 필요하면 Word 빌더도 같은 원고를 읽는다. md 꼴은 `references/md-format.md`.
- **HTML이 기준**: 표지 띠(폭 30.9 mm, 회사 Word 기준본과 같은 그라데이션)·문서번호·표 9 pt 규칙·상태 색·ID 열 줄바꿈 금지를 HTML이 갖고, Word 사본은 기준본 값으로 맞춘다.
- **HTML이 주는 것**: 왼쪽 목차·문서 전환·본문 검색, 인포그래픽 SVG, mermaid 흐름을 번호 단계 블록으로.
- **PDF 변환이 주는 것**: 문서 관리 쪽(작성·검토·승인, 개정 이력), 머리말·바닥글, 목차 쪽 번호, 쪽 넘김 자동 맞춤(`print_pdf.py`).
- **표는 Excel로도**: 문서 속 표를 그대로 시트로 뽑아 고객·협력사와 같이 고칠 수 있다.

## 3. 표지는 풀 블리드가 기본

- HTML PDF(기본): `@page cover { margin: 0 }`로 표지 쪽만 여백 없이, 본문 쪽은 위·아래 25 mm, 좌우 10 mm 여백. Chromium(Playwright, 없으면 Edge) 출력(`print_pdf.py`).
- Word 사본을 만들 때: 기준본 표지 도형(왼쪽 띠)이 종이 위·아래·왼쪽 끝까지 닿는다.
- 둘 다 `qa/check_cover.py`가 띠가 세 끝에 닿는지, 폭이 25~40 mm인지, A4인지 확인한다. 통과하지 않으면 배포하지 않는다.

## 4. 공통 규칙(모든 형식)

`references/common-rules.md`를 따른다. 요점:
- 고객 문서에 내부 ID(AP-, OI-, DEC-, E0-, D-11xx, 커밋), 작성자 외 사람 이름, AI·세션 언급을 넣지 않는다. 작성자는 "국형주"(2026-12-10 관리자 결정), 회사는 단디메카.
- 문장은 `dhandy-writing` 스킬 기준으로 쓰고, 다 쓴 뒤 그 스킬의 `check_writing.py`를 돌린다. 대시(—)·"핵심은"·번역투를 쓰지 않는다. '원천'이라는 말은 쓰지 않는다.
- 문서번호 `DM-<종류>-<프로젝트>-<일련>`(예: DM-RA-PRJ-001, DM-SOP-PRJ-001). 버전은 프로젝트 버전 체계(v주.부.패치).
- 실측·사양·계산·추정을 구분해 적는다. 확인 전 사항은 '협의 필요'·'시운전 확인' 같은 상태 낱말로 표시한다.
- 날짜 `2026. 11. 23.`, 수치와 단위 사이 한 칸(`0.3 MPa`).
- 표: ID·번호·코드 열은 줄바꿈 금지, 상태 열은 상태 색.
- 글자·간격·색·들여쓰기·인포그래픽은 `references/typography-and-infographics.md` 하나로 Word·HTML이 같은 값을 쓴다(본문 11 pt·행간 1.14배(CSS 1.5)·뒤 6 pt, 제목 16/14/12 pt, 표 9 pt, 캡션 10 pt, 색 #111111·#6F6F6F·#C9C9C9·#F2F2F2, 장 번호만 주황). 그림 안 글자는 인쇄 크기 8 pt(범례 7 pt) 이상, 그림 높이 150 mm 이하.

## 4-1. 장비 문서는 내용 깊이까지 검수

장비를 설명하는 고객 문서(사양서, 제작 완료 보고서, 검사 성적서, 요구사항 정의서·분석 리포트, 설명자료)는 형식 검사만으로 끝내지 않는다. `references/equipment/README.md`를 먼저 읽고 적용한다.
- 장치별 구조·동작·제어를 고객이 이해할 깊이로 쓴다. 장치 하나를 표 한 행으로 끝내지 않는다(`customer-depth.md`).
- 기구 그림은 실제 STEP에서 뽑은 정지 그림을 쓴다. PDF 캡처 재활용·3D 뷰어·영상·GIF는 넣지 않는다(`static-visual-qa.md`).
- 기구 구조·구동 관계는 도면·BOM·코드·실물 근거와 연결해 쓴다(`mechanical-analysis.md`).
- 글꼴·크기·여백·색은 이 스킬 값이 우선이다. equipment 폴더의 다른 값은 따르지 않는다.

## 5. 절차

### HTML → PDF (기본, 모든 문서)
1. 원고 `본문.md`와 `doc.json`을 만든다(`references/doc-json.md`, 예시 `references/doc.example.json`). 고객 제출본은 `"control": true`로 문서 관리 쪽(기본정보·작성 검토 승인·개정 이력)을 넣는다.
2. `python -I SKILL_DIR/html/scripts/build_html.py 본문.md doc.json 결과.html` (md 여러 개는 `a.md;b.md`).
3. `python -I SKILL_DIR/html/scripts/print_pdf.py 결과.html`로 PDF로 변환한다. 화면 열람용 HTML도 한 번은 뽑아 쪽 넘김을 본다. 홀로 남은 제목 앞 쪽 나눔, 조금 커서 밀린 그림 맞춤, 목차 쪽 번호를 자동으로 넣고 `check_cover.py`·`check_pagebreak.py`를 돌린다(`references/typography-and-infographics.md` 6절). Playwright(chromium)가 있어야 자동 맞춤이 되고, 없으면 Edge로 뽑기만 한다.
4. PDF 전 쪽을 그림으로 훑어 잘림·겹침·빈 쪽을 보고, HTML은 1440·390 폭에서 가로 넘침 0, 검색·목차 이동·콘솔 오류 0을 확인한다.
5. 순서·비교·등급·안전 기능 흐름은 ` ```infographic ` 블록으로 그려 인포그래픽을 최대한 쓴다(`references/md-format.md`, `references/typography-and-infographics.md` 7절).
6. 손으로 HTML을 짤 때는 `html/assets/template.html`과 `dhandy-doc.css`를 쓰고, 로고는 `assets/brand/dhandy_logo.png`(원본, 색 바꾸지 않음).
7. 내보내는 파일은 PDF다. HTML은 원본으로 함께 보관한다.

### Word 사본 (고객이 편집 파일을 요구할 때만)
1. 위와 같은 md·doc.json으로 `python -I SKILL_DIR/word/scripts/build_word.py 본문.md doc.json 결과.docx`.
   - md → docx(기준본 reference-v1.12 복사본에 채움) → Word로 PDF·쪽 번호 → 목차 쪽 번호 채워 다시
   - Word 구조 QA(`qa_word_template.py`), 표지 풀 블리드 검사, 글자 검사를 돌린다.
2. 고객에게 주는 PDF는 HTML에서 변환한 것을 쓴다. Word에서 뽑은 PDF는 확인용이다.
3. Word가 없는 환경이면 `--no-pdf`로 docx만 만든다.
4. 세부 서식 규칙은 `word/assets/style-guide.md`(기준본 v1.12 가이드). 기준본 파일은 고치지 않는다.

### Excel
- 견적서: `excel/quote/quote-rules.md` 절차 그대로(기준본 `reference.xlsx` 복사 → openpyxl로 채움 → Excel로 PDF → `vector_pdf_line_safe.py`). 고객 PDF에 인건비 시트를 넣지 않는다.
  - 검수 3가지: ① 도장(`COMPANY_STAMP`, 표지 오른쪽 위 OFFICIAL QUOTE 옆)이 들어갔는지 ② PDF 표지에 도장이 보이는지 ③ 발행일이 이번 판 날짜인지. 수정 견적서(번호를 올린 판)는 이전 판의 발행일과 도장 누락을 물려받지 않게 기준본에서 새로 시작한다. 세부는 `excel/quote/quote-rules.md` 끝 절.
- WBS: `excel/wbs/reference-wbs.xlsx`를 복사해 표지 정보만 채운다. 수식·조건부 서식·간트를 지우지 않는다.
- 표 묶음: `python -I SKILL_DIR/excel/scripts/md_tables_to_xlsx.py 본문.md doc.json 결과.xlsx` (Pretendard 9 pt, 머리행 회색, 상태 색, ID 열 줄바꿈 금지, A4 인쇄 설정).

### 발표 자료(제안서·발표)
- 기본은 [dhandy-ppt-html](../dhandy-ppt-html/SKILL.md)의 16:9 HTML 셸로 만들고 PDF로 뽑는다.
- pptx를 만들 때는 먼저 형식을 정한다: 기본형(사내 자료·일반 발표) / 보고용(업체 주간보고·정기 보고) / 대외 PT용(고객 발표·제안 발표). 사용자가 정하지 않았으면 `pptx/README.md`의 문구로 묻는다(임의 적용 금지). 대외 PT용일 때만 Lumen Light / Lumen Dark를 이어서 묻는다. "기존 디자인"은 기본형이다. 보고용과 대외 PT용은 `dhandy-ppt-template` 플러그인의 `$artifact-template-ppt`를 쓴다.
- 고객이 pptx 파일을 요구할 때만 `pptx/README.md`를 따른다. 기본형은 기준본 `pptx/assets/dhandy-presentation-template-f-251031.pptx`를 복사해 슬라이드를 복제·편집한다. 새 빈 프레젠테이션에서 다시 그리지 않는다.
- 제안서는 문제 → 제안 → 범위 → 일정 → 기대 효과 → 다음 단계 흐름. 다른 고객용이면 기존 고객의 이름·사양 값·도면·가격을 옮기지 않는다.

## 6. 끝내기 전 확인

- 고객이 검토 항목을 보냈으면 원문의 질문 순서로 제출본과 회신을 다시 읽는다. 첫 쪽에서 항목별 답을 찾을 수 있는지, 회신과 본문의 일정·상태가 일치하는지 확인한다. 예를 들어 장비 반입 목표와 고객이 검사를 시작할 수 있는 날은 따로 적는다. 정해지지 않은 날짜는 '미정'으로 둔다.
- 검사 통과: 표지 검사 통과, 쪽 넘김 검사 실패 0, 글자 검사 0건(또는 남긴 이유), Word 사본을 만들었으면 Word QA failures 0.
- 개정이면 이전 판과 바뀐 곳을 표로 보고. 이전 판 파일은 이력 폴더로 옮기고 덮어쓰지 않는다.
- 결과 파일 경로와 형식, 돌린 검사, 남은 사항을 짧게 보고한다. 고객 제출 파일은 SendUserFile로 보낸다.

## 7. 파일 구성

```
SKILL.md
references/  common-rules.md · typography-and-infographics.md · md-format.md · doc-json.md · doc.example.json
assets/brand/dhandy_logo.png            원본 로고(해시 d9695e6080ea…)
word/assets/  reference-v1.12.docx · style-guide.md · preview.png
word/scripts/ build_word.py · gen.py · render.ps1 · qa_word_template.py · update_table_contract.py
html/assets/  dhandy-doc.css · template.html · dhandy_logo.png
html/scripts/ build_html.py · flow.py · infosvg.py(인포그래픽 SVG) · print_pdf.py · infographic.py(단계 흐름 그림 PNG, 인쇄 pt 기준)
excel/quote/  reference.xlsx · quote-rules.md · finalize_template.ps1 · vector_pdf_line_safe.py · reference.native.pdf
excel/wbs/    reference-wbs.xlsx
excel/scripts/md_tables_to_xlsx.py
pptx/         README.md · template-style-notes.md · assets/dhandy-presentation-template-f-251031.pptx
qa/           check_cover.py · check_pagebreak.py(쪽 넘김) · check_text.py · check_figure.py(그림 해상도·높이)
```

작성: 2026-11-23 · 근거: 관리자 지시("스킬을 통합해주고 Word 뽑는 스킬을 베이스로 Html로 만들던 스킬과 결합", "통합 문서스킬안에 word, 엑셀등 다양한 기능", "WORD PDF로 만들 땐 html처럼 표지가 풀화면으로 나오게 기본", "제안서 스킬이랑 다 통합").
개정: 2026-12-03 · 근거: 사용자 지시("기본적으로 모든문서는 html 기반으로 만들고 변환만 pdf로"). Word·pptx는 요청 때만, 견적·WBS는 Excel 유지.
