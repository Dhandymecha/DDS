# 단디메카 Codex Plugins

단디메카에서 공용으로 사용하는 Codex 플러그인과 문서·견적 템플릿을 한곳에서 관리합니다.

## 등록된 플러그인

| 플러그인 | 용도 | 호출 스킬 | 현재 버전 |
|---|---|---|---|
| `dhandy-word-template` | 단디메카 Word 표준 포맷 기반 문서 생성 | `$artifact-template-word` | `1.0.0+codex.20260723080508` |
| `dhandy-excel-quote-template` | 단디메카 Excel 견적서 표준 포맷 기반 견적서·PDF 생성 | `$artifact-template-dhandy` | `1.0.7+codex.20261221` |
| `dhandy-docs` | HTML·PDF 제출 문서, Excel 표·견적·WBS, 16:9 HTML 발표 | `$dhandy-docs`, `$dhandy-writing`, `$dhandy-ppt-html` | `1.3.8` |
| `dhandy-ppt-template` | PowerPoint: 형식 선택(기본형 / 보고용 / 대외 PT용) | `$artifact-template-ppt` | `1.1.0` |
| `dhandy-electrical-drawing` | 전장도면 작성·수정·검사(A3 HTML·PDF, 단선도·결선도·I/O·안전 회로) | `$dhandy-electrical-drawing` | `1.1.0` |
| `dhandy-pneumatic-drawing` | 공압도면 작성·수정·검사(A3 HTML·PDF, 회로도·공급 계통·밸브 터미널·배관 목록) | `$dhandy-pneumatic-drawing` | `1.0.0` |

## 디렉터리 구조

```text
DDS/
└─ Codex Plugins/
   ├─ .agents/plugins/marketplace.json
   ├─ sync-dds-skills.ps1
   └─ plugins/
      ├─ dhandy-word-template/
      │  ├─ .codex-plugin/plugin.json
      │  ├─ README.md
      │  └─ skills/artifact-template-word/
      ├─ dhandy-excel-quote-template/
      │  ├─ .codex-plugin/plugin.json
      │  ├─ README.md
      │  └─ skills/artifact-template-dhandy/
      ├─ dhandy-docs/
      │  └─ skills/
      │     ├─ dhandy-docs/
      │     └─ dhandy-ppt-html/
      ├─ dhandy-ppt-template/
      │  ├─ .codex-plugin/plugin.json
      │  ├─ README.md
      │  └─ skills/artifact-template-ppt/
      ├─ dhandy-electrical-drawing/
      │  ├─ .codex-plugin/plugin.json
      │  ├─ README.md
      │  └─ skills/dhandy-electrical-drawing/
      └─ dhandy-pneumatic-drawing/
         ├─ .codex-plugin/plugin.json
         ├─ README.md
         └─ skills/dhandy-pneumatic-drawing/
```

## 사용자별 최초 설치

1. GitHub에서 `Dhandymecha/DDS` 저장소 초대를 수락합니다.
2. 이 저장소를 내려받거나 복제합니다.
3. Codex에서 `Codex Plugins` 폴더를 팀 마켓플레이스로 등록합니다.
   - 명령 예시: `codex plugin marketplace add "<DDS 저장소 경로>/Codex Plugins"`
   - 마켓플레이스 파일: `Codex Plugins/.agents/plugins/marketplace.json`
4. ChatGPT/Codex 데스크톱 앱을 재시작합니다.
5. Plugins에서 `단디메카 Codex Plugins`를 선택하고 필요한 플러그인을 설치·활성화합니다.
6. 새 작업에서 Word는 `$artifact-template-word`, Excel 견적서는 `$artifact-template-dhandy`, 브라우저 발표는 `$dhandy-ppt-html`, PowerPoint 파일은 `$artifact-template-ppt`, 전장도면은 `$dhandy-electrical-drawing`, 공압도면은 `$dhandy-pneumatic-drawing`을 사용합니다.

> GitHub 저장소 접근 권한이나 Codex의 GitHub 계정 연결만으로 플러그인이 자동 설치되는 것은 아닙니다. 마켓플레이스 등록과 플러그인 설치를 각각 완료해야 합니다.

## 사용자가 최신 버전을 받는 방법

1. 로컬 DDS의 깨끗한 `main`에서 `git pull --ff-only`를 실행합니다. Windows에서는 `Codex Plugins/sync-dds-skills.ps1`로 동기화하고 최신 스킬 경로를 확인할 수 있습니다.
2. ChatGPT/Codex 데스크톱 앱을 재시작합니다.
3. Plugins에서 플러그인을 업데이트합니다.
4. 변경 내용이 반영되지 않으면 플러그인을 제거한 뒤 다시 설치합니다.
5. 새 Codex 작업에서 해당 스킬을 사용합니다.

## 업데이트 관리 규칙

1. Word 기준본은 `plugins/dhandy-word-template/skills/artifact-template-word/assets/reference-v1.12.docx`에서 관리합니다.
2. Excel 견적서 기준본은 `plugins/dhandy-excel-quote-template/skills/artifact-template-dhandy/assets/reference.xlsx`에서 관리합니다.
3. PPT는 형식을 골라 씁니다. 기본형(템플릿 F_251031)은 사내 공유 폴더에서, 보고용(업체 주간보고·정기 보고)은 `plugins/dhandy-ppt-template/skills/artifact-template-ppt/assets/report/`에서, 대외 PT용 **Lumen**(마스터 Lumen Light·Lumen Dark)은 같은 스킬의 `assets/dhandy-lumen.potx`에서 관리합니다. 형식을 정하지 않은 요청은 먼저 어느 형식으로 할지 묻습니다. 보고용 예시에는 지어낸 이름과 값만 씁니다.
4. 전장도면 스킬은 `plugins/dhandy-electrical-drawing/skills/dhandy-electrical-drawing/`에서 관리합니다. 규칙은 `chapters/`, 도면 엔진은 `engine/`에 있습니다. 고치면 예제 두 개를 `tools/run_checks.py`로 검사하고 `qa/check_skill.py`를 통과시킵니다. 공개 저장소이므로 고객 이름·설비 코드·고객 사양·제조사 로고와 사진은 넣지 않습니다.
5. 공압도면 스킬은 `plugins/dhandy-pneumatic-drawing/skills/dhandy-pneumatic-drawing/`에서 전장도면 스킬과 같은 방법으로 관리합니다. 두 스킬이 함께 쓰는 `engine/iec_lib.py`·`engine/book_style.py`·`engine/make_pdf.py`와 `tools/get_photo.py`를 고치면 다른 쪽에도 같은 수정을 넣고 두 스킬의 예제를 모두 검사합니다.
6. 템플릿을 바꾸면 미리보기, 관련 기준 파일 및 스킬 지침도 함께 점검합니다. Word는 본문·목록 간격 일치, 데이터 표 9 pt와 ID류 한 줄 표시 자동 QA를 통과해야 합니다. Excel PDF는 네이티브 출력본과 최종 출력본의 선 개수를 대조하고, 일반선은 `0.50 pt`, 강조선은 최대 `0.72 pt`로 검증합니다.
7. 해당 `.codex-plugin/plugin.json`의 버전을 올리고, 위 표의 현재 버전도 동일하게 맞춥니다.
8. 원본을 덮어쓰기 전에 문서·스프레드시트 렌더링과 플러그인 검증을 완료합니다.
9. 변경 사유가 드러나는 커밋 메시지로 `main` 브랜치에 반영합니다.

파일명은 기존 산출물과의 연결을 위해 유지하되, 큰 규격 변경 시 기준 파일명과 버전을 함께 올립니다.

Codex 에이전트가 이 저장소를 수정할 때는 저장소 루트의 `AGENTS.md`를 기준으로 작업합니다.
