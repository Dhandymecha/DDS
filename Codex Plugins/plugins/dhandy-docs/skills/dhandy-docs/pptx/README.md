# PPT(제안서·발표·완료 보고)

## 형식 선택(먼저 정한다)

| 형식 | 쓰는 때 | 기준본 | 쓰는 법 |
|---|---|---|---|
| 기본형 | 사내 자료, 일반 발표 | `assets/dhandy-presentation-template-f-251031.pptx`(사내 공유 폴더에서 복사) | 아래 '만드는 법' |
| 보고용 | 업체 주간보고, 정기 보고 | `dhandy-ppt-template` 플러그인 `assets/report/dhandy-report.potx` | `$artifact-template-ppt`, `new_report.py` |
| 대외 PT용 | 고객 발표, 제안 발표 | 같은 플러그인 `assets/dhandy-lumen.potx`(마스터 Lumen Light·Lumen Dark) | `$artifact-template-ppt`, `new_deck.py --theme lumen-light` 또는 `lumen-dark` |

사용자가 형식을 말하지 않았으면 이렇게 묻는다(기본값을 임의로 적용하지 않는다).

> 어떤 PPT로 만들까요?
> ① **기본형**: 사내 자료와 일반 발표. 주황 표지와 주황 머리 막대를 쓰는 회사 기본 양식
> ② **보고용**: 업체 주간보고와 정기 보고. 흰 바탕에 표·간트·증빙 중심
> ③ **대외 PT용**: 고객 발표와 제안 발표. Lumen 시리즈

③을 고른 때만 밝은 바탕의 Lumen Light와 검정 바탕의 Lumen Dark 중 하나를 이어서 묻는다. 주간보고·정기 보고 요청이면 ②에, 고객 발표·제안 발표 요청이면 ③에 `(추천)`을 붙인다. "루멘 다크로"처럼 이미 말했으면 다시 묻지 않는다. "기존 디자인"은 기본형이다.

## 기본형

기준본: `assets/dhandy-presentation-template-f-251031.pptx` (16:9, 마스터 1·레이아웃 5·슬라이드 5). 스타일 요약은 `template-style-notes.md`.

## 만드는 법
1. 기준본을 작업 폴더에 복사한다. 기준본 파일은 고치지 않는다.
2. 슬라이드 역할을 정한다: 1번 주황 표지(기본), 2번 검정 표지(요청 때만), 4번 본문, 5번 마무리.
3. 복사본에서 슬라이드를 복제·편집한다. 새 빈 프레젠테이션에서 다시 그리지 않는다(마스터·레이아웃·로고가 빠진다).
   - Windows + PowerPoint: PowerShell COM으로 `Slides(n).Duplicate()` 후 글 상자 내용을 바꾸고 `SaveAs`, `ExportAsFixedFormat`으로 PDF.
   - python-pptx: 복사본을 열어 기존 슬라이드 XML을 복제하고 글만 바꾼다. 상자 크기·글자 크기는 그대로, 넘치면 문구를 줄인다.
   - Codex는 Presentations 스킬의 import → duplicate → export 경로를 쓴다.
4. 본문 머리 글은 주황 막대 안 흰 글자, 세로 가운데. 표지 사진 영역·`Presented By:`/`Date of writing:` 정렬은 손대지 않는다.
5. 내보낸 뒤 확인: zip 안에 `ppt/slideMasters/`, `ppt/slideLayouts/`, `ppt/theme/`이 남았는지, 전 슬라이드를 렌더해 넘침·겹침·자리표시 글이 없는지.

## 내용
- 제안서: 배경·필요 → 제안 방식 → 공정·기술 세부 → 범위 → 일정 → 기대 효과 → 다음 단계.
- 완료·기술 보고: 목적 → 현재 상태 → 분석 → 결과 → 대책 → 검증 → 결론.
- 화면 글은 명사형(`역할 기준 명확화`). `~합니다` 반복 금지. 숫자·일정·가격이 없으면 정성적으로 두거나 '확인 필요'로 표시.
- 다른 고객용 제안서에는 기존 고객 이름·사양 값·도면·가격을 넣지 않는다(공통 규칙 1장).
- 공통 규칙(`../references/common-rules.md`)의 넣지 않는 것·문체를 그대로 적용한다.
