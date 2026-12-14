# PPT(제안서·발표·완료 보고)

## 테마 선택(먼저 정한다)

| 테마 | 기준본 | 쓰는 법 |
|---|---|---|
| 기존 디자인 | `assets/dhandy-presentation-template-f-251031.pptx`(사내 공유 폴더에서 복사) | 아래 '만드는 법' |
| Lumen Light | `dhandy-ppt-template` 플러그인 `assets/dhandy-lumen.potx`의 마스터 Lumen Light | `$artifact-template-ppt`, `new_deck.py --theme lumen-light` |
| Lumen Dark | 같은 파일의 마스터 Lumen Dark | `$artifact-template-ppt`, `new_deck.py --theme lumen-dark` |

**Lumen**(루멘, 빛의 단위): 실험실의 빛 번짐 그래픽과 회사의 정밀함을 함께 담은 새 테마. 기존 디자인을 대체하지 않는다. 사용자가 테마를 말하지 않았으면 세 가지 중 무엇으로 할지 묻는다(기본값을 임의로 적용하지 않는다). Lumen 규칙은 그 플러그인의 `references/lumen-rules.md`.

## 기존 디자인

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
