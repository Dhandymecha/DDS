---
name: dhandy-pneumatic-drawing
description: 단디메카 공압도면 작성 스킬. 공압도면(공압 회로도 · 공급 계통 · 밸브 터미널 회로와 자리표 · 부품 목록 · 배관 목록)을 새 설비용으로 새로 그리거나, 기존 공압도면을 고치거나, 검사 · 내보내거나, 전장도면 새 판에 링크를 다시 걸거나, 현장 배관 변경을 반영할 때 쓴다. ISO 1219 기호, 배관 번호 규칙, 파이썬 도면 엔진(A3 HTML · PDF, 전장도면으로 가는 링크), 빌드 · 검사 도구, 실행 예제가 들어 있다. "공압도면 그려줘", "공압 회로도", "밸브 터미널 도면", "솔레노이드 밸브 배관", "에어 배관도", "공압 배관 목록" 요청에 적용한다. 전장도면 · 기구도면 · 유압 회로 · 배관 P&ID에는 쓰지 않는다.
---

# 단디메카 공압도면 작성

파이썬 엔진으로 A3 공압도면(HTML · PDF)을 만든다. 이 파일은 길잡이다. 아래에서 할 일을 찾아 해당 장만 읽는다. 경로는 모두 이 파일이 있는 폴더 기준이다.

필요한 것: Windows, Microsoft Edge, Python 3.11 이상, Pretendard 글꼴, 그리고 `python -m pip install pymupdf Pillow`(`--user`로 깔았다면 명령에서 `-I`를 뺀다).

## 할 일별 시작점

| 할 일 | 읽는 순서 |
|---|---|
| **새 설비 도면을 처음부터** | [00](chapters/00-start.md) → [01](chapters/01-sources-data.md) → [02](chapters/02-book-structure.md) → [엔진 안내](engine/README.md) → 예제 실행([4쪽](examples/mini_sample/build_sample.py)은 설치 확인용, [12쪽](examples/small_book/build_book.py)은 뼈대) → 그릴 쪽의 장 → [11](chapters/11-build-tools.md) · [12](chapters/12-qa-release.md) |
| 기존 도면 수정 | [00](chapters/00-start.md) → 고칠 쪽의 장 → [11](chapters/11-build-tools.md) → [12](chapters/12-qa-release.md) |
| 전장도면 새 판에 링크 다시 걸기 | [09](chapters/09-crossref-links.md) → [11](chapters/11-build-tools.md) |
| 현장에서 바뀐 배관 · 자리 · 센서 반영 | [12](chapters/12-qa-release.md)의 "현장 변경" → [04](chapters/04-numbering.md) |
| 제품 사진 받아 넣기 | [10](chapters/10-part-blocks-text.md)의 "사진" |
| 도면 검토 · QA만 | [12](chapters/12-qa-release.md) → [13](chapters/13-lessons.md) |

## 장 목록

| 장 | 다루는 것 |
|---|---|
| [00](chapters/00-start.md) | 원칙 · 흐름 · 용어 |
| [01](chapters/01-sources-data.md) | 값의 출처 · 입력표 · 🟨 · 압력 대조 |
| [02](chapters/02-book-structure.md) | 쪽 순서 · 번호 · 표제란 · 사양표 |
| [03](chapters/03-symbols.md) | ISO 1219 기호 · 형식 코드 |
| [04](chapters/04-numbering.md) | 장치 태그 · 포트 · 배관 번호 |
| [05](chapters/05-lines-tubes.md) | 선 종류 · 튜브 지름 |
| [06](chapters/06-supply.md) | 인입 · 서비스 유닛 · 매니폴드 |
| [07](chapters/07-valve-columns.md) | 밸브 한 줄: 문 · 클램프 · 단동 · 두 실린더 · 파일럿 체크 · 진공 |
| [08](chapters/08-valve-terminal.md) | 밸브 터미널 회로와 자리표 |
| [09](chapters/09-crossref-links.md) | 쪽 연결 · 전장도면 주소와 링크 |
| [10](chapters/10-part-blocks-text.md) | 설명 블록 · 제품 사진 받아 쓰기 · 도면에 쓰지 않는 글 |
| [11](chapters/11-build-tools.md) | 작업 폴더 · 빌드 · 도구 |
| [12](chapters/12-qa-release.md) | 검사 기준 · 정식 반영 · 현장 변경 |
| [13](chapters/13-lessons.md) | 실제로 났던 오류 |

## 꼭 지킬 것

1. 값은 원본 자료에서만 가져온다. 없으면 🟨. 형번 · 포트 크기 · 자리 배정 · 압력을 짐작으로 채우지 않는다.
2. 승인되지 않은 부품 · 기능 · 회로를 넣지 않는다. 5/3 가운데 형식, 파일럿 체크, 잔압 배출처럼 멈춤 동작을 바꾸는 것은 자료대로만 그리고 의심되면 담당자의 판정을 받는다.
3. 전기 신호가 있는 장치(밸브 · 센서 · 구동기)의 태그와 PLC 채널은 전장도면 것을 그대로 쓴다. 새로 짓지 않는다.
4. 스킬 폴더의 `engine/`과 `examples/`를 직접 고치지 않는다. 작업 폴더로 복사해서 쓴다.
5. 현장에서 까는 튜브마다 번호와 바깥지름, 쪽 밖으로 나가는 선마다 짝. 어긋남이 남으면 내보내지 않는다.
6. 검사 도구를 돌리고, 새로 그리거나 바뀐 쪽은 그림으로 본다. 본 쪽과 자동 검사만 한 쪽을 나눠 보고한다.
7. 자동 검사 통과는 회로가 옳다는 뜻이 아니다. 제작용으로 내기 전에 공압 · 기구 담당의 검토를 받는다.

## 규칙이 서로 다를 때

고객 사양과 프로젝트의 규칙 문서 · 최근 결정이 이 스킬보다 앞선다. 장에 나온 장치 이름 · 형번 · 숫자는 예시다. 전장도면은 `dhandy-electrical-drawing`이 다룬다. 두 스킬은 엔진과 도곽이 같아 나란히 제출할 수 있다.
