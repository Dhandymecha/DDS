# DDS 저장소 작업 지침

## 저장소 목적

이 저장소는 단디메카 공용 스킬 꾸러미(플러그인)와 문서·견적 템플릿을 배포·관리하기 위한 팀 마켓플레이스이다. 꾸러미는 `packages/`에 두고 Codex와 Claude Code가 같은 꾸러미를 읽는다.

현재 등록된 플러그인은 다음과 같다.

- `dhandy-word-template`: `artifact-template-word` 스킬을 제공한다. URS, 기술보고서, 설계 사양서, 수행계획서 및 검증·인수 문서를 단디메카 Word 표준 포맷으로 작성한다.
- `dhandy-excel-quote-template`: `artifact-template-dhandy` 스킬을 제공한다. 견적서와 상세 견적을 단디메카 Excel 견적서 표준 포맷으로 작성하고 고객 제출용 PDF를 함께 만든다.
- `dhandy-docs`: `dhandy-docs` 스킬을 제공한다. 하나의 md 원고로 Word·PDF와 웹 HTML을 같은 글자·간격·색·인포그래픽 규칙으로 만들고, Excel 표·견적·WBS와 PPT 작성 규칙을 함께 묶는다. Word 기준본은 `dhandy-word-template`과 같은 reference-v1.12.docx다. `dhandy-ppt-html`은 PPT 양식을 이어받은 16:9 브라우저 발표 자료를 만든다. `dhandy-equipment-manual`은 설비 매뉴얼(기구 구성, 기본 안전지침, UI/HMI 운전, 유지보수, 알람 조치)을 같은 빌더로 만들고 전용 검사를 더한다.
- `dhandy-ppt-template`: `artifact-template-ppt` 스킬을 제공한다. PowerPoint 파일을 세 가지 형식 중 골라 만든다: 기본형(템플릿 F_251031) / 보고용(업체 주간보고·정기 보고) / 대외 PT용(Lumen Light·Lumen Dark).
- `dhandy-electrical-drawing`: 같은 이름의 스킬을 제공한다. 전장도면(단선도·결선도·PLC I/O·안전 회로·배치도)을 파이썬 엔진으로 A3 HTML·PDF로 만들고 검사한다. 작도 규칙 17장과 실행 예제 2개가 들어 있다.
- `dhandy-pneumatic-drawing`: 같은 이름의 스킬을 제공한다. 공압도면(회로도·공급 계통·밸브 터미널·부품 목록·배관 목록)을 ISO 1219 기호로 A3 HTML·PDF로 만들고 검사한다. 전장도면 스킬과 엔진·도곽이 같고, PLC 채널에서 전장도면으로 가는 링크를 단다. 작도 규칙 14장과 실행 예제 2개가 들어 있다.

## 작업 시작 시 확인할 파일

1. `README.md`: 설치, 공유 및 업데이트 절차
2. `.agents/plugins/marketplace.json`(Codex), `.claude-plugin/marketplace.json`(Claude Code): 팀 마켓플레이스 목록
3. 각 플러그인의 `.codex-plugin/plugin.json`, `.claude-plugin/plugin.json`: 플러그인 이름과 버전
4. 각 플러그인의 `skills/*/SKILL.md`: 산출물 생성 절차
5. 각 스킬의 `assets/`: 기준 원본, 미리보기 및 관련 규격

## 기준 파일

### Word 표준 포맷

- 기준본: `packages/dhandy-word-template/skills/artifact-template-word/assets/reference-v1.12.docx`
- 템플릿 미리보기: `packages/dhandy-word-template/assets/template-preview.png`
- 스킬 미리보기: `packages/dhandy-word-template/skills/artifact-template-word/assets/preview.png`
- 스타일 가이드: `packages/dhandy-word-template/skills/artifact-template-word/assets/style-guide.md`

기준 DOCX에는 외부 전달 시 글꼴 문제가 발생하지 않도록 글꼴이 포함되어 있다. 템플릿을 수정할 때 글꼴 포함 상태를 유지한다.

Word의 의미 기반 데이터 표는 머리행과 본문 모두 9 pt로 유지한다. ID·코드·문서번호·개정번호 열은 가장 긴 값이 한 줄에 들어오도록 고정 폭을 확보하고 줄바꿈 금지 속성을 적용한다. `URS-01-001`·`OI-001` 같은 추적 ID 열은 최소 1800 DXA를 사용한다.

일반 본문, 수준별 본문, 글머리표 목록과 번호 목록은 모두 1.14배 행간, 문단 앞 0 pt, 문단 뒤 6 pt로 유지한다. 목록만 별도의 좁은 문단 간격을 사용하지 않는다.

Word 기준본이나 산출물을 수정한 뒤 다음 검사를 반드시 통과시킨다.

`python "packages/dhandy-word-template/skills/artifact-template-word/scripts/qa_word_template.py" "<검사할 DOCX>" --require-id-column`

ID 열이 없는 일반 문서는 `--require-id-column`만 제외한다. 구조 검사 통과 후 전 페이지를 렌더링해 표의 잘림, ID 줄바꿈, 겹침과 비정상 페이지 나눔을 시각적으로 확인한다.

### PPT 템플릿 (형식 선택)

- 기본형: 사내 공유 폴더의 `단디메카 프레젠테이션 템플릿_F_251031.pptx`(공개 저장소에 올리지 않음). 작성 규칙은 `packages/dhandy-docs/skills/dhandy-docs/pptx/README.md`.
- 보고용: `packages/dhandy-ppt-template/skills/artifact-template-ppt/assets/report/` (작성 틀 `dhandy-report.potx`, 예시 `dhandy-report-example.pptx`, `preview.png`). 규칙은 `references/report-rules.md`
- 대외 PT용 Lumen 템플릿: `packages/dhandy-ppt-template/skills/artifact-template-ppt/assets/dhandy-lumen.potx` (마스터 2개 Lumen Light·Lumen Dark, 레이아웃 11종씩)
- Lumen 견본 덱: 같은 폴더 `dhandy-lumen-reference.pptx`, 미리보기 `preview.png`·`layouts/`
- Lumen 사용 규칙: `packages/dhandy-ppt-template/skills/artifact-template-ppt/references/lumen-rules.md`

형식은 사용자가 고른다. 지정이 없으면 기본형 / 보고용 / 대외 PT용 중 무엇으로 할지 묻고, 대외 PT용일 때만 Lumen Light / Lumen Dark를 이어서 묻는다. 임의로 하나를 적용하지 않는다. 보고용 틀을 바꾼 뒤에는 예시와 작성 틀을 `new_report.py`로 다시 만들어 `scripts/qa_report.py`를 통과시키고 전 쪽 그림을 본다. 예시에는 지어낸 이름과 값만 쓰고 고객사 이름·실제 금액·현장 사진을 넣지 않는다. Lumen 템플릿을 바꾼 뒤에는 `scripts/qa_lumen.ps1 -Path <reference.pptx>`가 통과해야 한다(마스터·레이아웃 이름, 글자 넘침 0건, Pretendard 외 글꼴 없음, 로고 5 mm 이상). 템플릿은 `build_lumen.py` → `assemble_lumen.ps1`로 다시 만들고 `.potx`를 손으로 고치지 않는다.

### 전장도면

- 스킬: `packages/dhandy-electrical-drawing/skills/dhandy-electrical-drawing/` (`chapters/` 규칙, `engine/` 도면 엔진, `tools/` 검사, `examples/` 예제)
- 고친 뒤에는 예제 두 개를 빌드해 `tools/run_checks.py`를 통과시키고 쪽 그림을 본다. `qa/check_skill.py`로 링크와 개인 경로를 점검한다.
- 고객 이름·설비 코드·고객 사양·제조사 로고와 제품 사진은 넣지 않는다. 예제의 값과 회로는 지어낸 것만 쓴다.

### 공압도면

- 스킬: `packages/dhandy-pneumatic-drawing/skills/dhandy-pneumatic-drawing/` (폴더 구성은 전장도면 스킬과 같다)
- 고친 뒤의 검사와 넣지 않는 것은 전장도면과 같다. 회로 검사에서 막힌 것을 `accept`로 넘길 때는 까닭을 적는다.
- `engine/iec_lib.py`·`engine/book_style.py`·`engine/make_pdf.py`와 `tools/get_photo.py`는 전장도면 스킬과 함께 쓴다. 한쪽을 고치면 다른 쪽에도 넣고 두 스킬의 예제를 모두 검사한다.

### 설비 매뉴얼

- 스킬: `packages/dhandy-docs/skills/dhandy-equipment-manual/` (`scripts/` 빌드·검사, `templates/` 뼈대·기본 안전 문구, `examples/sample-feeder/` 지어낸 설비 예제)
- 빌더·서식·표지·쪽 넘김 검사는 `dhandy-docs`의 것을 그대로 쓴다. 이 스킬이 `dhandy-docs` 쪽 파일을 고치지 않는 것이 원칙이다. `build_html.py`나 CSS를 바꾸면 예제 매뉴얼도 다시 빌드한다.
- 고친 뒤에는 예제를 빌드해 `scripts/check_manual.py`가 통과하는지, 쪽 그림(`scripts/render_pages.py`)에서 잘림과 겹침이 없는지 본다.
- 기본 안전 문구(`templates/safety-basic.md`)에는 법령·표준 번호를 넣지 않는다. 번호를 넣으려면 공식 원문을 확인한 뒤 출처를 함께 남긴다.
- 고객명, 과제 코드, 실제 사양·금액·사진, 사내 서버 경로, 사람 이름은 스킬·예제·커밋 메시지에 넣지 않는다. 예제의 설비와 값은 지어낸 것만 쓴다. 실제 설비 매뉴얼은 이 저장소에 올리지 않는다.

### Excel 견적서 표준 포맷

- 기준본: `packages/dhandy-excel-quote-template/skills/artifact-template-dhandy/assets/reference.xlsx`
- 기준 PDF: `packages/dhandy-excel-quote-template/skills/artifact-template-dhandy/assets/reference.native.pdf`
- 템플릿 미리보기: `packages/dhandy-excel-quote-template/assets/template-preview.png`
- 스킬 미리보기: `packages/dhandy-excel-quote-template/skills/artifact-template-dhandy/assets/preview.png`

기준 XLSX의 수식, 인쇄 영역, 시트 구조, 도형, 이미지 및 내부 분석 영역 제외 규칙을 유지한다. Excel 파일은 글꼴 파일을 내장하지 않으므로 편집 컴퓨터에 Pretendard 설치를 권장한다.

## 다른 사용자에게 배포되는 방식

GitHub 저장소 초대와 GitHub 계정 연결만으로 플러그인이 자동 설치되지는 않는다. 사용자는 다음 절차를 완료해야 한다.

1. `Dhandymecha/DDS` 저장소 초대를 수락한다.
2. 저장소를 로컬 컴퓨터에 복제한다.
3. 저장소의 맨 위 폴더를 마켓플레이스로 등록한다.
   - Codex: `codex plugin marketplace add "<DDS 저장소 경로>"`
   - Claude Code: `claude plugin marketplace add "<DDS 저장소 경로>"`
4. 필요한 플러그인을 설치한다.
   - Codex: 데스크톱 앱을 재시작하고 Plugins에서 `단디메카 표준 도구`를 선택해 설치·활성화한다.
   - Claude Code: `claude plugin install <플러그인>@dhandy-tools`
5. 새 작업에서 Word는 `$artifact-template-word`, Excel 견적서는 `$artifact-template-dhandy`, PowerPoint는 `$artifact-template-ppt`, 전장도면은 `$dhandy-electrical-drawing`, 공압도면은 `$dhandy-pneumatic-drawing`을 사용한다.

## 업데이트 흐름

관리자가 템플릿을 변경할 때:

1. 기준 원본과 필요한 미리보기·스타일 가이드·스킬 지침을 함께 수정한다.
2. 해당 `.codex-plugin/plugin.json`과 `.claude-plugin/plugin.json`의 버전을 똑같이 올린다.
3. `README.md`의 현재 버전을 동일하게 맞춘다.
4. 산출물 렌더링, 플러그인 구조와 마켓플레이스 경로를 검증한다.
5. 변경 사유가 분명한 커밋으로 GitHub에 반영한다.

사용자가 최신 버전을 받을 때:

1. 로컬 DDS 저장소에서 `git pull`을 실행한다.
2. Codex는 데스크톱 앱을 재시작하고 Plugins에서 업데이트한다. 반영되지 않으면 플러그인을 재설치한다.
3. Claude Code는 저장소 폴더를 등록했다면 새 세션부터 바로 반영된다.
4. 이미 열려 있던 작업이 아니라 새 작업에서 스킬을 사용한다.

## 변경 원칙

- 사용자가 명시하지 않은 기존 플러그인이나 템플릿을 삭제하지 않는다.
- 두 `marketplace.json`의 플러그인 경로(`source.path`, `source`)는 `./packages/<plugin-name>` 형식을 유지한다.
- 플러그인 폴더명, 두 매니페스트의 `name`, 두 마켓플레이스 목록의 플러그인 `name`을 서로 일치시킨다. 버전과 설명도 `.codex-plugin`과 `.claude-plugin`을 같게 둔다.
- 마켓플레이스 식별자(`dhandy-codex-plugins`, `dhandy-tools`)는 바꾸지 않는다. 사용자 설정에 `플러그인@식별자`로 저장되어, 바꾸면 기존 설치와 연결이 끊긴다.
- 사람이 보는 폴더 이름과 설명에는 특정 도구 이름을 쓰지 않는다. `.agents`, `.codex-plugin`, `.claude-plugin`은 도구가 정한 이름이라 그대로 둔다.
- Word 원본의 표지, 스타일, 문단 계층, 표·그림, 강조박스 및 상태 색상 규칙을 임의로 단순화하지 않는다.
- Word 데이터 표 글꼴을 9 pt가 아닌 크기로 바꾸거나 ID류 열에 줄바꿈을 허용하지 않는다.
- Excel 원본의 수식, 숫자 형식, 도형, 시트 구성, 인쇄 범위 및 고객용 PDF 제외 규칙을 임의로 변경하지 않는다.
- Excel 고객용 PDF는 네이티브 Excel PDF와 최종 PDF의 선 개수와 물리 두께를 페이지별로 비교한다. 전체 화면 확대 과정에서 선이 굵어지지 않도록 보정하며 대응 선의 오차는 `0.02 pt` 이내로 유지한다.
- 템플릿 변경 후 미리보기와 스킬 지침이 실제 기준본과 일치하는지 확인한다.
- 문서 작성 요청에서는 최신 기준 원본을 복제해 사용하며 기준본 자체를 결과 문서로 덮어쓰지 않는다.
- 삭제, 구조 변경 또는 호환성에 영향을 주는 작업은 사용자 요청 범위인지 먼저 확인한다.

## 완료 기준

- JSON 파일이 정상적으로 파싱된다.
- 두 마켓플레이스 목록의 경로에서 등록된 플러그인 폴더를 모두 찾을 수 있고, `claude plugin validate .`를 통과한다.
- 각 플러그인에서 대응하는 스킬을 발견할 수 있다.
- Word 기준본은 열리고 내장 글꼴과 Word 스타일이 유지되며, 본문·목록 간격 일치, 데이터 표 9 pt와 ID류 한 줄 표시 자동 QA 및 전 페이지 렌더 검사를 통과한다.
- Excel 기준본은 열리고 수식 오류가 없으며 시트 1·2만 고객용 PDF에 포함된다. 최종 PDF의 선 두께 검증도 통과해야 한다.
- 작업 트리가 의도한 파일만 변경한 상태이며 원격 저장소에 반영된다.
