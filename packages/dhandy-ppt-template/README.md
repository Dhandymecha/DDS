# 단디메카 PPT 템플릿 플러그인 (기본형 · 보고용 · 대외 PT용)

PPT를 만들 때 세 가지 형식 중 하나를 고른다. 정하지 않았으면 스킬이 먼저 묻는다.

| 형식 | 쓰는 때 | 디자인 |
|---|---|---|
| 기본형 | 사내 자료, 일반 발표 | 주황 표지와 주황 머리 막대(템플릿 F_251031) |
| 보고용 | 업체 주간보고, 정기 보고 | 흰 바탕, 표·간트·증빙 중심 |
| 대외 PT용 | 고객 발표, 제안 발표 | Lumen Light(밝은 바탕) 또는 Lumen Dark(검정 바탕) |

**Lumen**(루멘, 빛의 단위)은 실험실의 빛 번짐 그래픽과 회사의 정밀함을 함께 담은 테마다.

## 포함 항목

| 경로 | 내용 |
|---|---|
| `skills/artifact-template-ppt/assets/dhandy-lumen.potx` | 템플릿(마스터 2개: Lumen Light · Lumen Dark, 레이아웃 11종씩, 테마 이름 Lumen) |
| `skills/artifact-template-ppt/assets/dhandy-lumen-reference.pptx` | 레이아웃 22종 견본 덱(생성기 기준본) |
| `skills/artifact-template-ppt/assets/preview.png`, `assets/layouts/` | 레이아웃 미리보기 |
| `skills/artifact-template-ppt/assets/brand/` | CI 원본에서 자른 가로형 워드마크(기본·반전) |
| `skills/artifact-template-ppt/assets/report/dhandy-report.potx` | 보고용 작성 틀(본문 5쪽, 인포그래픽·증빙 18쪽, 숨긴 작성 안내) |
| `skills/artifact-template-ppt/assets/report/dhandy-report-example.pptx`, `preview.png` | 보고용 예시(모두 가상 내용)와 전체 미리보기 |
| `skills/artifact-template-ppt/references/report-rules.md`, `report-spec.md` | 보고용 쓰는 법과 JSON 필드(+ `report.blank.json`, `report.example.json`) |
| `skills/artifact-template-ppt/scripts/new_report.py`, `report_*.py` | 보고용 생성기와 내용 검사 |
| `skills/artifact-template-ppt/scripts/qa_report.py`, `qa_report.ps1` | 보고용 결과물 검사와 전 쪽 PNG 뽑기 |
| `skills/artifact-template-ppt/references/lumen-rules.md` | 레이아웃 고르는 법, Light/Dark 섞기, 보고 톤, 금지 사항, CI |
| `skills/artifact-template-ppt/references/deck-spec.md` | 생성기 내용 JSON 형식(+ `deck.example.json`) |
| `skills/artifact-template-ppt/scripts/new_deck.py` | 생성기 `--theme legacy|lumen-light|lumen-dark`(필수) |
| `skills/artifact-template-ppt/scripts/qa_lumen.ps1` | 검사: 마스터·레이아웃 이름, 글자 넘침, 글꼴, 로고 최소 크기 |
| `skills/artifact-template-ppt/scripts/build_lumen.py`, `assemble_lumen.ps1`, `make_contact_sheet.py` | 템플릿 재생성(관리자용) |

## 사용

`$artifact-template-ppt 이 자료로 업체 주간보고 PPT를 보고용으로 만들어줘.`

`$artifact-template-ppt 임원 보고용 2026 성과 PPT를 Lumen Dark로 만들어줘.`

## 템플릿을 고칠 때(관리자)

```text
python scripts/build_lumen.py --theme light --out lumen-light.pptx
python scripts/build_lumen.py --theme dark  --out lumen-dark.pptx
powershell -File scripts/assemble_lumen.ps1 -Light lumen-light.pptx -Dark lumen-dark.pptx -OutDir ../assets -PreviewDir ../assets/layouts -EmbedFonts
powershell -File scripts/qa_lumen.ps1 -Path ../assets/dhandy-lumen-reference.pptx
python scripts/make_contact_sheet.py ../assets/layouts ../assets/preview.png
```

보고용 틀은 `scripts/report_lib.py`(레이아웃·표·간트), `report_pages.py`(쪽 종류), `report_guide.py`(작성 안내)를 고친 뒤 다시 만든다. `.potx`를 손으로 고치지 않는다.

```text
python scripts/new_report.py --data references/report.example.json --out assets/report/dhandy-report-example.pptx --sample
python scripts/new_report.py --data references/report.blank.json   --out assets/report/dhandy-report.potx --blank
python scripts/qa_report.py assets/report/dhandy-report-example.pptx --out png --sheet assets/report/preview.png
```

Windows PowerPoint, Python 3.10 이상(`python-pptx`, `lxml`, `Pillow`, `XlsxWriter`), Pretendard 글꼴이 필요하다.

## 버전

- 1.1.0 (2026-12-23) · 보고용(업체 주간보고·정기 보고) 추가: 작성 틀, 예시, 생성기, 내용 검사, 작성 안내. PPT 형식을 기본형·보고용·대외 PT용 세 가지로 정리(기본형은 이전의 "기존 디자인", 대외 PT용은 Lumen Light/Dark). 기본형과 Lumen 파일은 그대로.
- 1.0.0 (2026-12-14) · 첫 등록. Lumen Light/Dark 마스터 2개 템플릿, 레이아웃 11종, 생성기(테마 선택 필수)와 검사 도구.