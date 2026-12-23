# 보고용 JSON 형식

`new_report.py`가 읽는 파일이다. 빈 틀은 `report.blank.json`, 채운 예는 `report.example.json`(모두 가상 내용)에 있다. 아래 표의 배열은 화면 표의 열 순서와 같다.

```json
{
  "project": "프로젝트명",
  "footer": "단디메카 · 프로젝트명 · 주간보고 00주차",
  "cover": {"to": "", "project": "", "kind": "주간보고", "week": "", "period": "", "by": "", "next": ""},
  "pages": [{"type": "summary", "title": "20자 안 명사형", "sub": "핵심 한 줄"}]
}
```

- `pages`의 순서가 쪽 순서다. 모든 쪽에 `type`, `title`이 있고 `divider`를 뺀 쪽에는 `sub`가 있다.
- 날짜 계산에 쓰는 값은 `2026-12-21`, 화면에 보이는 글은 `12. 21.`로 적는다. 굵게는 `**글**`, 줄바꿈은 `\n`.
- 상태는 `정상`·`주의`·`지연`·`완료`·`예정` 중 하나.

| `type` | 필드 |
|---|---|
| `summary` | `kpi` [이름, 값] 6개, `areas` [분야, 상태, 공정률, 이번 주, 다음 주, 고객 확인], `decisions` [결정할 일, 이유, 근거, 영향, 기한], `changes` [No, 달라진 점], `next` [날짜, 일정] |
| `work` | `rows` [분야, 한 일, 진척, 상태, 다음 주, 기한, 담당](번호는 자동), `carry_title`, `carry` [No, 분야, 남은 작업, 이유, 근거, 영향, 기한, 담당] |
| `gantt` | `first_week`, `weeks`, `report_week`, `total` {start, end, plan, actual, status}, `events` [{date, mark: ◆ 또는 결정}], `tasks`, `milestones` [이름, 계획, 예상], `reasons` [번호, 이유, 근거, 영향, 만회 조치, 기한]. 상세 간트는 `"detail": true`, `"kind": "상세 간트"`이고 `milestones`를 쓰지 않는다 |
| `gantt_chart` | `start`, `end`, `report_week`, `tasks`, `milestones` [{name, date}] |
| `issues` | `issues` [No, 이슈, 이유, 근거, 영향, 조치, 담당, 기한, 상태], `actions` [No, 할 일, 관련, 지금 상황, 요청일, 담당, 기한, 상태] |
| `material` | `stock` [분류, 전체, 입고, 발주(미입고), 미발주](숫자), `requests` [No, 요청, 이유, 근거, 영향, 받는 곳, 기한, 상태], `late` [품목, 이유, 입고 예정, 조치], `talks` [날짜, 내용, 결과] |
| `divider` | `label`, `text` |
| `case` | `why` [제목, 설명] 3개, `proof` [No, 자료, 값·결과], `chart` {name, x, y, colors}, `evidence` 1개, `effect` [구분, 내용], `actions` [할 일, 근거·관련, 담당, 기한, 상태] |
| `scurve` | `start`, `plan`(주마다 누적 %), `actual`(이번 주까지), `reasons` [작업, 이유, 근거, 영향·조치] |
| `stages` | `flow` [단계, 진행, 기간, 상태], `rows` [단계, 기간, 완료 기준, 지금 상황, 다음 조건, 상태] |
| `calendar2w` | `today`, `off` [날짜], `weeks` [{name, monday, rows: [구분, 월~일]}] |
| `month` | `year`, `month`, `key` [강조할 날], `off` [휴무일], `events` {"날": [일정]} |
| `risk` | `rows` [No, 이슈, 이유, 근거, 영향, 기한, 상태], `map` [No, 영향(대·중·소), 가능성(높음·중간·낮음)], `scale` [등급, 영향, 가능성, 대응] |
| `actions` | `rows`(할 일 표와 같음), `owners` [담당, 열린 일] |
| `stock` | `stock`, `late`, `open` [분류, 이유, 기한, 담당] |
| `inspection` | `items` [항목, 항목 수, 합격, 보완, 미실시](숫자), `fixes` [내용, 이유, 근거, 영향, 조치(담당), 기한, 상태] |
| `changes` | `rows` [개정, 일자, 변경 내용, 이유, 근거, 영향, 요청, 승인], `steps_title`, `steps` [순서, 할 일, 담당, 날짜, 상태] |
| `org` | `left_name`, `left` [역할, 이름], `right_name`, `right`, `contacts` [사안, 고객 담당, 단디메카 담당, 연락 방법], `meetings` [이름, 언제, 참석·받는 곳, 다루는 내용] |
| `before_after` | `evidence` 2개, `rows` [위치, 이유, 조치, 근거, 영향, 확인] |
| `with_evidence` | `kind`, `tables` [{name, cols, widths, rows, bold0}], `evidence` 1~2개 |
| `photos4`, `photos6` | `evidence` 4개, 6개 |
| `test` | `setup` [항목, 내용], `results` [항목, 기준, 측정값, 판정, 증빙], `logic` [구분, 내용], `evidence` 3개 |

`tasks` 한 항목: `name`, `start`, `end`, `actual`(%), `status`. 필요할 때만 `no`(①②③), `key`(주요 공정), `recover` [시작, 끝], `forecast`(완료 예상일), `group`(상위 공정)을 더한다.

`evidence` 한 항목: `no`, `what`, `when`, `where`, `by`, `file`(JSON 파일이 있는 폴더 기준 경로). 사진이 없으면 `file`을 빼고 `what`에 필요한 자료를 적는다. `sample`은 예시 파일의 가상 그림이라 보고에 쓰지 않는다.

`new_report.py`가 막는 것: 긴 제목과 서술형 제목, 이유·근거·영향의 빈칸, 날짜 없는 `확인 중`, 없는 증빙 번호, 간트 번호와 이유 표의 어긋남, 쪽마다 다른 공정률, 한 쪽 한도 초과, 예시 글과 안내 문구.
