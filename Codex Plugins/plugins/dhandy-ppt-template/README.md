# 단디메카 PPT 템플릿 플러그인 (기존 디자인 · Lumen)

**Lumen**(루멘, 빛의 단위): 실험실의 빛 번짐 그래픽과 회사의 정밀함을 함께 담은 단디메카 PPT 테마.
기존 디자인(템플릿 F_251031)을 대체하지 않고 선택지로 더한다. PPT를 만들 때 **기존 디자인 / Lumen Light / Lumen Dark** 중 하나를 고르고, 정하지 않았으면 스킬이 먼저 묻는다.

## 포함 항목

| 경로 | 내용 |
|---|---|
| `skills/artifact-template-ppt/assets/dhandy-lumen.potx` | 템플릿(마스터 2개: Lumen Light · Lumen Dark, 레이아웃 11종씩, 테마 이름 Lumen) |
| `skills/artifact-template-ppt/assets/dhandy-lumen-reference.pptx` | 레이아웃 22종 견본 덱(생성기 기준본) |
| `skills/artifact-template-ppt/assets/preview.png`, `assets/layouts/` | 레이아웃 미리보기 |
| `skills/artifact-template-ppt/assets/brand/` | CI 원본에서 자른 가로형 워드마크(기본·반전) |
| `skills/artifact-template-ppt/references/lumen-rules.md` | 레이아웃 고르는 법, Light/Dark 섞기, 보고 톤, 금지 사항, CI |
| `skills/artifact-template-ppt/references/deck-spec.md` | 생성기 내용 JSON 형식(+ `deck.example.json`) |
| `skills/artifact-template-ppt/scripts/new_deck.py` | 생성기 `--theme legacy|lumen-light|lumen-dark`(필수) |
| `skills/artifact-template-ppt/scripts/qa_lumen.ps1` | 검사: 마스터·레이아웃 이름, 글자 넘침, 글꼴, 로고 최소 크기 |
| `skills/artifact-template-ppt/scripts/build_lumen.py`, `assemble_lumen.ps1`, `make_contact_sheet.py` | 템플릿 재생성(관리자용) |

## 사용

`$artifact-template-ppt 씨젠 회장님 보고용 2026 성과 PPT를 Lumen Dark로 만들어줘.`

## 템플릿을 고칠 때(관리자)

```text
python scripts/build_lumen.py --theme light --out lumen-light.pptx
python scripts/build_lumen.py --theme dark  --out lumen-dark.pptx
powershell -File scripts/assemble_lumen.ps1 -Light lumen-light.pptx -Dark lumen-dark.pptx -OutDir ../assets -PreviewDir ../assets/layouts -EmbedFonts
powershell -File scripts/qa_lumen.ps1 -Path ../assets/dhandy-lumen-reference.pptx
python scripts/make_contact_sheet.py ../assets/layouts ../assets/preview.png
```

Windows PowerPoint, Python 3.10 이상(`python-pptx`, `lxml`, `Pillow`), Pretendard 글꼴이 필요하다.

## 버전

- 1.0.0 (2026-12-14) · 첫 등록. Lumen Light/Dark 마스터 2개 템플릿, 레이아웃 11종, 생성기(테마 선택 필수)와 검사 도구.