# doc.json (표지·머리말·문서 정보)

Word·HTML·Excel 빌더가 함께 읽는다. 예시는 `doc.example.json`.

| 키 | 필수 | 쓰는 곳 | 설명 |
|---|---|---|---|
| `title` | 예 | 모두 | 문서 제목(31자 이하, 길면 `cover_title`) |
| `cover_title` |  | 표지 | 표지용 축약 제목 |
| `doc_type` |  | Word 표지 | 영문 문서 종류 라벨(예: `RISK ASSESSMENT`, `STANDARD OPERATING PROCEDURE`) |
| `doc_label` |  | HTML 표지·목차 | 국문 라벨(예: `표준 작업 절차 · SOP`) |
| `subtitle` |  | 표지 | 부제 한 줄 |
| `customer` |  | 표지 | 고객사 |
| `product` |  | HTML 표지 | 제품·장비 이름(제목과 겹치면 빼기) |
| `scope` |  | HTML 표지 | 다루는 범위 한 줄 |
| `docno` | 예 | 모두 | `DM-<종류>-<프로젝트>-<일련>` |
| `version` |  | 모두 | v주.부.패치 |
| `date` |  | 모두 | `2026. 11. 23.` |
| `author` |  | 모두 | 기본 `단디메카` |
| `distribution` |  | HTML 표지 | `고객 제출용` / `검토용` |
| `header_title` |  | Word 머리말·Excel | 머리말용 짧은 문서명 |
| `short_title` |  | HTML 목차·끝줄 | 짧은 이름 |
| `kicker` |  | HTML 장 머리 | `PRJ · 모듈별 SOP` 꼴 |
| `nav_label`, `search_hint` |  | HTML | 왼쪽 목차 라벨, 검색 예시 |
| `basis` |  | HTML 문서 기준 | `[["기준","…"],["상태","…"]]` |
| `history` |  | Word 개정 이력 첫 행, HTML 문서 관리 표(모든 행) | `[["v1.51.0","2026. 11. 23.","최초 작성"]]` |
| `control` |  | HTML | `true`면 문서 관리 쪽(기본정보·작성 검토 승인·개정 이력 표)을 목차 앞에 둔다. HTML로 뽑은 PDF를 제출할 때 쓴다 |
| `jpeg` |  | HTML | `90`처럼 품질을 적으면 0.4 MB 넘는 PNG 그림을 JPEG로 바꿔 넣는다(Pillow 필요). 그림 많은 문서의 PDF가 크게 줄어든다 |
| `table_start` |  | 모두 | 표 번호 시작값(기본 1) |
| `asset_base` |  | 그림 | 그림 상대 경로의 기준 폴더 |
| `replace`, `hf` |  | Word | 기준본 자리 글자를 직접 바꿀 때(예전 위험성평가 meta.json 호환) |
