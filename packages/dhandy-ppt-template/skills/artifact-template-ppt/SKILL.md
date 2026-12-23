---
name: artifact-template-ppt
description: "단디메카 PPT(pptx)를 세 가지 형식 중 골라 만든다. 기본형(템플릿 F_251031), 보고용(업체 주간보고·정기 보고: 간트, 이슈, 자재, 사진 증빙), 대외 PT용(Lumen Light / Lumen Dark). 주간보고, 공정 보고, 회장님·임원 보고, 사업계획, 성과 보고, 제안 발표처럼 편집 가능한 PowerPoint 파일이 필요할 때, 또는 사용자가 보고용 PPT, Lumen(루멘), 단디메카 PPT 템플릿, $artifact-template-ppt를 말할 때 쓴다."
---

# 단디메카 PPT 템플릿 (기본형 · 보고용 · 대외 PT용)

## 0. 형식부터 정한다 (기본값 없음)

사용자가 형식을 말하지 않았으면 **만들기 전에 묻는다.** 임의로 하나를 골라 적용하지 않는다.

> 어떤 PPT로 만들까요?
> ① **기본형**: 사내 자료와 일반 발표. 주황 표지와 주황 머리 막대를 쓰는 회사 기본 양식
> ② **보고용**: 업체 주간보고와 정기 보고. 흰 바탕에 표·간트·증빙 중심
> ③ **대외 PT용**: 고객 발표와 제안 발표. Lumen 시리즈

③을 고르면 이어서 묻는다.

> 밝은 바탕의 **Lumen Light**와 검정 바탕의 **Lumen Dark** 중 어느 쪽으로 할까요?

- 업체 주간보고·정기 보고 요청이면 ② 옆에, 고객 발표·제안 발표 요청이면 ③ 옆에 `(추천)`을 붙여 묻는다. 추천은 표시일 뿐이고 고르는 것은 사용자다.
- 이미 말한 것은 다시 묻지 않는다. "보고용으로", "루멘 다크로"처럼 말했으면 바로 만든다. "루멘으로"까지만 말했으면 Light/Dark만 묻는다.
- "기존 디자인", "기존 템플릿", "F_251031"은 기본형으로 알아듣는다.

| 형식 | 쓰는 때 | 기준본 | 만드는 법 |
|---|---|---|---|
| 기본형 | 사내 자료, 일반 발표 | 사내 공유 폴더의 `단디메카 프레젠테이션 템플릿_F_251031.pptx`(공개 저장소에 두지 않음) | dhandy-docs `pptx/README.md`의 복제·편집 절차 |
| 보고용 | 업체 주간보고, 정기 보고 | `assets/report/dhandy-report.potx`, 예시 `dhandy-report-example.pptx` | 아래 **보고용 만들기** |
| 대외 PT용 · Lumen Light | 고객 발표, 제안 발표(밝은 바탕) | `assets/dhandy-lumen.potx`의 마스터 **Lumen Light** | 아래 1~5 |
| 대외 PT용 · Lumen Dark | 고객 발표, 제안 발표(검정 바탕) | 같은 파일의 마스터 **Lumen Dark** | 아래 1~5 |

**Lumen**(루멘, 빛의 단위)은 실험실의 빛 번짐 그래픽과 회사의 정밀함을 함께 담은 테마다. 두 마스터가 한 파일에 있어 한 덱 안에서 장마다 Light/Dark를 섞을 수 있다(섞는 규칙은 `references/lumen-rules.md` 3장).

## 보고용 만들기

먼저 `references/report-rules.md`를 전부 읽는다. 쪽별 내용, 이유 → 근거 → 영향 쓰는 법, 행 한도, 상태 색, 간트, 증빙 규칙이 있다. JSON 필드는 `references/report-spec.md`에 있다.

1. 받은 자료에서 기준 주, 공정률, 금주 실적, 이슈, 자재, 고객 결정 사항, 증빙 사진을 뽑는다. 비어 있는 값은 지어내지 않고 사용자에게 한 번에 묻는다. 답이 없으면 `확인 중(날짜)`로 적는다.
2. `references/report.blank.json`을 작업 폴더에 복사해 필요한 쪽만 남기고 채운다. 채운 모습은 `references/report.example.json`에서 본다. 예시의 글과 숫자는 보고에 옮기지 않는다.
3. 검사하고 만든다. `고칠 것`이 나오면 파일이 만들어지지 않으므로 JSON을 고쳐 다시 돌린다. `알림`에 나온 빈 증빙은 어떤 자료가 필요한지 사용자에게 알린다.

```text
python scripts/new_report.py --data report.json --check
python scripts/new_report.py --data report.json --out "주간보고_52주차.pptx"
python scripts/qa_report.py "주간보고_52주차.pptx" --out png
```

4. `qa_report.py`가 뽑은 전 쪽 PNG를 눈으로 본다. 고객에게 보내기 전에는 `report-rules.md`의 증빙 확인 항목을 확인한다.

사람이 PowerPoint에서 직접 쓸 때는 `assets/report/dhandy-report.potx`로 새 파일을 만들고, 끝에 있는 숨긴 작성 안내 장을 보며 채운 뒤 그 장들을 지운다.

아래 1~5는 대외 PT용(Lumen)에 쓴다.

## 1. 읽을 것

1. `artifact-template.json` — 기준본·미리보기 경로(이 스킬 폴더 기준).
2. `references/lumen-rules.md` — 레이아웃 고르는 법, Light/Dark 섞기, 보고 톤, 금지 사항, CI 규칙. **전부 읽고 지킨다.**
3. `assets/preview.png`, `assets/layouts/*.png` — 레이아웃 22종(11종 × Light/Dark) 미리보기.

## 2. 만들기

- 가장 빠른 길: 내용을 `references/deck-spec.md` 형식의 JSON으로 쓰고 생성기를 돌린다.

```text
python scripts/new_deck.py --theme lumen-light --spec deck.json --out "결과.pptx"
python scripts/new_deck.py --theme lumen-dark  --spec deck.json --out "결과.pptx"
python scripts/new_deck.py --theme legacy --legacy-template "<사내 공유 폴더>\단디메카 프레젠테이션 템플릿_F_251031.pptx" --out "결과.pptx"
```

  `--theme`은 필수(기본값 없음). `legacy`는 기본형이다. 장마다 `"theme": "dark"`/`"light"`로 바꿀 수 있다. 생성기는 `assets/dhandy-lumen-reference.pptx`에서 견본 장을 지우고 레이아웃으로 새 장을 만들며, 채우지 않은 자리 표시자는 지운다.
- PowerPoint에서 직접: `dhandy-lumen.potx`로 새 프레젠테이션을 만들고 **새 슬라이드 → 레이아웃**에서 `Lumen Light · 본문` 같은 이름을 고른다. 빈 프레젠테이션에 다시 그리지 않는다(마스터·빛·로고가 빠진다).
- 기준본(`.potx`, reference `.pptx`)은 고치지 않는다. 템플릿 자체를 바꿀 때만 `scripts/build_lumen.py` → `scripts/assemble_lumen.ps1`로 다시 만든다(README 참고).

## 3. 내용 원칙(요약)

- 결론 먼저: 모든 본문 장의 맨 위 `결론` 자리에 한 문장 결론. 그 아래 `보조 문장`, 그 아래 근거.
- 한 장에 메시지 하나. 문구가 자리를 넘치면 글자를 줄이지 말고 문장을 줄이거나 장을 나눈다.
- 한국어 라벨, 본문 15 pt 이상(레이아웃에 고정된 크기 그대로). 숫자는 단위·기준일을 함께 적는다.
- 사실이 없는 자리를 채우려고 지어내지 않는다. 모르면 `확인 필요`로 둔다.

## 4. 검사(납품 전 필수)

```text
powershell -File scripts/qa_lumen.ps1 -Path "결과.pptx" -DeckOnly
```

글자 넘침 0건, Pretendard 외 글꼴 없음이어야 한다. 그다음 전 장을 PNG로 내보내(또는 슬라이드 쇼로) 겹침·어색한 줄바꿈·빈 자리 표시 글을 눈으로 확인한다.

## 5. 글꼴

- 모든 글자는 **Pretendard**(테마 글꼴에도 등록). 편집하는 PC에 Pretendard를 설치한다. 기준본에는 쓰인 글자만 포함(부분 포함)돼 있어, 설치하지 않은 PC에서 새 글자를 치면 다른 글꼴로 바뀐다.
- 숫자 대체 규칙: 시안 HTML의 큰 숫자 글꼴(Space Grotesk Light)은 PPT에서 쓰지 않는다. 숫자도 Pretendard(Regular)로 쓴다. 다른 글꼴로 바꾸지 않는다.
