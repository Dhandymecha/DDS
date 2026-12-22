---
name: dhandy-electrical-drawing
description: 단디메카 전장도면 작성 스킬. 전장도면(단선도 · 결선도 · PLC I/O · 안전 회로 · 배전함 배치도 · 장치 위치 쪽)을 새 설비용으로 새로 그리거나, 기존 전장도면을 고치거나, 검사 · 내보내거나, 현장 배선 변경을 반영할 때 쓴다. 작도 규칙, 파이썬 도면 엔진(A3 HTML · PDF, 쪽 사이 링크), 빌드 · 검사 도구, 실행 예제가 들어 있다. "전장도면 그려줘", "전기도면", "결선도", "단선도", "배전함 도면", "도면 QA", "현장 배선 반영" 요청에 적용한다. 공압도면 · 기구도면 · PCB 회로도에는 쓰지 않는다.
---

# 단디메카 전장도면 작성

파이썬 엔진으로 A3 전장도면(HTML · PDF)을 만든다. 이 파일은 길잡이다. 아래에서 할 일을 찾아 해당 장만 읽는다. 경로는 모두 이 파일이 있는 폴더 기준이다.

## 할 일별 시작점

| 할 일 | 읽는 순서 |
|---|---|
| **새 설비 도면을 처음부터** | [00](chapters/00-start.md) → [01](chapters/01-sources-data.md) → [02](chapters/02-book-structure.md) → [엔진 안내](engine/README.md) → 예제 실행([4쪽](examples/mini_sample/build_sample.py) · [18쪽](examples/small_book/build_book.py)) → 그릴 쪽의 장 → [13](chapters/13-build-tools.md) · [14](chapters/14-qa-release.md) |
| 기존 도면 수정 | [00](chapters/00-start.md) → 고칠 쪽의 장 → [13](chapters/13-build-tools.md) → [14](chapters/14-qa-release.md) |
| 현장 변경 기록 · 반영, 회로 추적 | [16](chapters/16-field-changes.md) |
| 도면 검토 · QA만 | [14](chapters/14-qa-release.md) → [15](chapters/15-lessons.md) |

## 장 목록

| 장 | 다루는 것 |
|---|---|
| [00](chapters/00-start.md) | 원칙 · 흐름 · 용어 |
| [01](chapters/01-sources-data.md) | 값의 출처 · 입력표 · 판 번호 · 🟨 |
| [02](chapters/02-book-structure.md) | 쪽 순서 · 번호 · 식별 코드 · 도곽 |
| [03](chapters/03-typography-tables.md) | 글자 · 표 · 도면에 쓰지 않는 글 |
| [04](chapters/04-wires-cables.md) | 선 색 · 선번 · 케이블 · 기호 |
| [05](chapters/05-part-notation.md) | 부품 표기 · 설명 블록 · 제품 사진 받아 쓰기 |
| [06](chapters/06-crossref-links.md) | 쪽 연결 · 링크 |
| [07](chapters/07-power-distribution.md) | 단선도 · 분기 · SMPS · 단자대 · 접지 |
| [08](chapters/08-plc-io-safety.md) | PLC I/O · 안전 회로 |
| [09](chapters/09-drives-robots-devices.md) | 드라이브 · 로봇 · 장치 · 통신 |
| [10](chapters/10-layout-3d.md) | 배치도 · 부품표 · 3D |
| [11](chapters/11-device-location.md) | 장치 위치 쪽 |
| [12](chapters/12-page-macros.md) | 반복 쪽을 함수로 |
| [13](chapters/13-build-tools.md) | 작업 폴더 · 빌드 · 도구 |
| [14](chapters/14-qa-release.md) | 검사 기준 · 정식 반영 |
| [15](chapters/15-lessons.md) | 실제로 났던 오류 |
| [16](chapters/16-field-changes.md) | 현장 변경 · 회로 추적 |

## 꼭 지킬 것

1. 값은 원본 자료에서만 가져온다. 없으면 🟨. 형번 · 핀 · 단면적 · 차단기 정격을 짐작으로 채우지 않는다.
2. 승인되지 않은 부품 · 기능 · 회로를 넣지 않는다. 안전 회로는 자료대로만 그리고 의심되면 담당자의 판정을 받는다.
3. 스킬 폴더의 `engine/`과 `examples/`를 직접 고치지 않는다. 작업 폴더로 복사해서 쓴다.
4. 도면에 설명 문장 · 결정 경위 · 판 이력을 쓰지 않는다.
5. 모든 선에 선번, 모든 참조에 링크. 짝 없는 참조가 남으면 내보내지 않는다.
6. 검사 도구를 돌리고, 새로 그리거나 바뀐 쪽은 그림으로 본다. 본 쪽과 자동 검사만 한 쪽을 나눠 보고한다.
7. 자동 검사 통과는 회로가 옳다는 뜻이 아니다. 제작용으로 내기 전에 전장 담당의 검토를 받는다.

## 규칙이 서로 다를 때

고객 사양과 프로젝트의 규칙 문서 · 최근 결정이 이 스킬보다 앞선다. 장에 나온 장치 이름 · 단자 이름 · 숫자는 예시다.
