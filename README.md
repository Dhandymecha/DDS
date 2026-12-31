# 단디메카 표준 도구 (DDS)

단디메카에서 공용으로 쓰는 문서·견적·발표·도면 스킬과 템플릿을 한곳에서 관리합니다. 같은 꾸러미를 Codex와 Claude Code에서 설치해 쓸 수 있습니다.

예전에 `Codex Plugins` 폴더를 등록해 쓰던 분은 [이전 안내](#이전-안내-2026-12-23-폴더-이름-변경)를 먼저 봅니다.

## 꾸러미 목록

| 꾸러미(플러그인 이름) | 용도 | 호출 스킬 | 현재 버전 |
|---|---|---|---|
| `dhandy-word-template` | 단디메카 Word 표준 포맷 기반 문서 생성 | `$artifact-template-word` | `1.0.0+codex.20260723080508` |
| `dhandy-excel-quote-template` | 단디메카 Excel 견적서 표준 포맷 기반 견적서·PDF 생성 | `$artifact-template-dhandy` | `1.0.7+codex.20261221` |
| `dhandy-docs` | HTML·PDF 제출 문서, Excel 표·견적·WBS, 16:9 HTML 발표, 설비 매뉴얼 | `$dhandy-docs`, `$dhandy-writing`, `$dhandy-ppt-html`, `$dhandy-equipment-manual` | `1.4.0` |
| `dhandy-ppt-template` | PowerPoint: 형식 선택(기본형 / 보고용 / 대외 PT용) | `$artifact-template-ppt` | `1.1.0` |
| `dhandy-electrical-drawing` | 전장도면 작성·수정·검사(A3 HTML·PDF, 단선도·결선도·I/O·안전 회로) | `$dhandy-electrical-drawing` | `1.1.0` |
| `dhandy-pneumatic-drawing` | 공압도면 작성·수정·검사(A3 HTML·PDF, 회로도·공급 계통·밸브 터미널·배관 목록) | `$dhandy-pneumatic-drawing` | `1.0.0` |

스킬 이름 앞의 `$`는 Codex에서 부르는 방식입니다. Claude Code에서는 `/꾸러미:스킬`(예: `/dhandy-docs:dhandy-docs`)로 부르거나 할 일을 문장으로 요청합니다.

## 폴더 구조

```text
DDS/
├─ README.md
├─ AGENTS.md                          저장소를 고칠 때 지키는 기준
├─ packages/                          꾸러미 6개
│  ├─ dhandy-word-template/
│  ├─ dhandy-excel-quote-template/
│  ├─ dhandy-docs/
│  ├─ dhandy-ppt-template/
│  ├─ dhandy-electrical-drawing/
│  └─ dhandy-pneumatic-drawing/
├─ tools/
│  └─ sync-dds-skills.ps1             최신 내용을 받고 스킬 경로를 보여 주는 스크립트
├─ .agents/plugins/marketplace.json   Codex가 읽는 꾸러미 목록
└─ .claude-plugin/marketplace.json    Claude Code가 읽는 꾸러미 목록
```

꾸러미 안의 구성은 모두 같습니다.

```text
packages/<꾸러미>/
├─ README.md
├─ .codex-plugin/plugin.json          Codex용 이름·버전·설명
├─ .claude-plugin/plugin.json         Claude Code용(이름·버전·설명은 위와 같음)
├─ assets/                            미리보기
└─ skills/<스킬>/SKILL.md             스킬 지침과 기준 파일
```

점으로 시작하는 폴더 이름은 각 도구가 정해 둔 것이라 바꾸지 않습니다.

## 설치

저장소를 내려받아 맨 위 폴더를 등록하는 방법을 기본으로 안내합니다. 내려받지 않고 쓰려면 아래 명령의 `"<DDS 저장소 경로>"` 자리에 `Dhandymecha/DDS`를 넣습니다.

### Codex

1. 저장소 폴더를 마켓플레이스로 등록합니다.
   - `codex plugin marketplace add "<DDS 저장소 경로>"`
2. ChatGPT/Codex 데스크톱 앱을 재시작합니다.
3. Plugins에서 `단디메카 표준 도구`를 선택하고 필요한 플러그인을 설치·활성화합니다.
   - 명령으로 설치할 때: `codex plugin add dhandy-docs@dhandy-codex-plugins`
4. 새 작업에서 위 표의 스킬을 부릅니다.

`dhandy-codex-plugins`는 Codex 설정에 저장되는 식별자입니다. 바꾸면 이미 설치한 플러그인과 연결이 끊기므로 예전 이름을 그대로 씁니다.

### Claude Code

1. 저장소 폴더를 마켓플레이스로 등록합니다.
   - `claude plugin marketplace add "<DDS 저장소 경로>"`
2. 필요한 꾸러미를 설치합니다.
   - `claude plugin install dhandy-docs@dhandy-tools`
3. 새 세션에서 스킬을 부릅니다.

> 저장소 접근 권한이나 GitHub 계정 연결만으로 플러그인이 자동 설치되지는 않습니다. 마켓플레이스 등록과 플러그인 설치를 각각 완료해야 합니다.

## 최신 버전 받기

1. 로컬 DDS의 깨끗한 `main`에서 `git pull --ff-only`를 실행합니다. Windows에서는 `tools/sync-dds-skills.ps1`로 동기화하고 최신 스킬 경로를 확인할 수 있습니다.
2. 도구에 반영합니다.
   - Codex: 데스크톱 앱을 재시작하고 Plugins에서 플러그인을 업데이트합니다. 반영되지 않으면 플러그인을 제거한 뒤 다시 설치합니다.
   - Claude Code: 저장소 폴더를 등록했다면 새 세션부터 바로 반영됩니다.
   - `Dhandymecha/DDS`로 등록했다면 1번 대신 목록을 새로 받습니다. Codex는 `codex plugin marketplace upgrade dhandy-codex-plugins`, Claude Code는 `claude plugin marketplace update dhandy-tools`를 실행한 뒤 플러그인을 업데이트합니다.
3. 새 작업에서 해당 스킬을 사용합니다.

## 이전 안내 (2026-12-23 폴더 이름 변경)

`Codex Plugins/plugins/`가 `packages/`로, `Codex Plugins/sync-dds-skills.ps1`이 `tools/`로 옮겨졌습니다. 플러그인과 스킬의 이름, 버전, 내용은 그대로입니다.

**Codex에 `Codex Plugins` 폴더를 등록해 둔 경우**에는 최신 내용을 받은 뒤 플러그인 목록과 업데이트가 끊깁니다. 이미 설치한 스킬은 계속 쓸 수 있습니다. 아래 명령을 한 번 실행하고 앱을 재시작합니다. 식별자가 같아서 이미 설치한 플러그인은 다시 설치하지 않아도 됩니다.

```text
codex plugin marketplace add "<DDS 저장소 경로>"
```

그 밖에 확인할 것은 다음과 같습니다.

- 개인 스크립트나 메모에 `Codex Plugins/plugins/...` 경로를 적어 두었다면 `packages/...`로 바꿉니다.
- 예전 위치의 동기화 스크립트로 이번 변경을 받으면 받은 직후 목록 파일을 찾지 못해 오류가 납니다. 다음부터 `tools/sync-dds-skills.ps1`을 실행합니다.
- 내려받은 뒤 `Codex Plugins` 폴더가 남아 있으면 임시 파일만 남은 것인지 확인하고 지웁니다.
- 스킬 폴더를 `~/.codex/skills`나 `~/.claude/skills`에 복사해 쓰던 경우에는 끊기는 것이 없습니다. 플러그인으로 바꿔 설치할 때는 같은 스킬이 두 번 보이지 않게 복사본을 정리합니다.

## 업데이트 관리 규칙

1. Word 기준본은 `packages/dhandy-word-template/skills/artifact-template-word/assets/reference-v1.12.docx`에서 관리합니다.
2. Excel 견적서 기준본은 `packages/dhandy-excel-quote-template/skills/artifact-template-dhandy/assets/reference.xlsx`에서 관리합니다.
3. PPT는 형식을 골라 씁니다. 기본형(템플릿 F_251031)은 사내 공유 폴더에서, 보고용(업체 주간보고·정기 보고)은 `packages/dhandy-ppt-template/skills/artifact-template-ppt/assets/report/`에서, 대외 PT용 **Lumen**(마스터 Lumen Light·Lumen Dark)은 같은 스킬의 `assets/dhandy-lumen.potx`에서 관리합니다. 형식을 정하지 않은 요청은 먼저 어느 형식으로 할지 묻습니다. 보고용 예시에는 지어낸 이름과 값만 씁니다.
4. 전장도면 스킬은 `packages/dhandy-electrical-drawing/skills/dhandy-electrical-drawing/`에서 관리합니다. 규칙은 `chapters/`, 도면 엔진은 `engine/`에 있습니다. 고치면 예제 두 개를 스킬 폴더 안의 `tools/run_checks.py`로 검사하고 `qa/check_skill.py`를 통과시킵니다. 공개 저장소이므로 고객 이름·설비 코드·고객 사양·제조사 로고와 사진은 넣지 않습니다.
5. 공압도면 스킬은 `packages/dhandy-pneumatic-drawing/skills/dhandy-pneumatic-drawing/`에서 전장도면 스킬과 같은 방법으로 관리합니다. 두 스킬이 함께 쓰는 `engine/iec_lib.py`·`engine/book_style.py`·`engine/make_pdf.py`와 `tools/get_photo.py`를 고치면 다른 쪽에도 같은 수정을 넣고 두 스킬의 예제를 모두 검사합니다.
6. 템플릿을 바꾸면 미리보기, 관련 기준 파일 및 스킬 지침도 함께 점검합니다. Word는 본문·목록 간격 일치, 데이터 표 9 pt와 ID류 한 줄 표시 자동 QA를 통과해야 합니다. Excel PDF는 네이티브 출력본과 최종 출력본의 선 개수를 대조하고, 일반선은 `0.50 pt`, 강조선은 최대 `0.72 pt`로 검증합니다.
7. 해당 꾸러미의 `.codex-plugin/plugin.json`과 `.claude-plugin/plugin.json`에서 버전을 똑같이 올리고, 위 표의 현재 버전도 동일하게 맞춥니다. 이름과 설명을 고칠 때도 두 파일과 `.claude-plugin/marketplace.json`을 함께 고칩니다.
8. 원본을 덮어쓰기 전에 문서·스프레드시트 렌더링과 플러그인 검증을 완료합니다.
9. 변경 사유가 드러나는 커밋 메시지로 `main` 브랜치에 반영합니다.

파일명은 기존 산출물과의 연결을 위해 유지하되, 큰 규격 변경 시 기준 파일명과 버전을 함께 올립니다.

AI 도구로 이 저장소를 수정할 때는 저장소 루트의 `AGENTS.md`를 기준으로 작업합니다.
