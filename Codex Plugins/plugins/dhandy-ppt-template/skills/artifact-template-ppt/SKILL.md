---
name: artifact-template-ppt
description: "단디메카 PPT(pptx) 발표 자료를 테마를 골라 만든다. 기존 디자인(템플릿 F_251031), Lumen Light, Lumen Dark 중 하나를 쓰고, Lumen은 dhandy-lumen.potx 기준본의 마스터·레이아웃을 그대로 쓴다. 회장님·임원 보고, 사업계획, 성과 보고, 제안 발표처럼 편집 가능한 PowerPoint 파일이 필요할 때, 또는 사용자가 Lumen, 단디메카 PPT 템플릿, $artifact-template-ppt를 말할 때 쓴다."
---

# 단디메카 PPT 템플릿 (테마 선택: 기존 디자인 · Lumen Light · Lumen Dark)

**Lumen**(루멘, 빛의 단위): 실험실의 빛 번짐 그래픽과 회사의 정밀함을 함께 담은 단디메카 PPT 테마. 기존 디자인을 대체하지 않고 선택지로 더한다.

## 0. 테마부터 정한다 (기본값 없음)

사용자가 테마를 말하지 않았으면 **만들기 전에 묻는다.** 임의로 하나를 골라 적용하지 않는다.

> 어느 테마로 만들까요? ① 기존 디자인(주황 표지·주황 머리 막대, 템플릿 F_251031) ② Lumen Light(밝은 바탕·주황 오라) ③ Lumen Dark(검정 바탕·큰 주황 빛)

| 선택 | 기준본 | 만드는 법 |
|---|---|---|
| 기존 디자인 | 사내 공유 폴더의 `단디메카 프레젠테이션 템플릿_F_251031.pptx`(공개 저장소에 두지 않음) | dhandy-docs `pptx/README.md`의 복제·편집 절차 |
| Lumen Light | `assets/dhandy-lumen.potx` 의 마스터 **Lumen Light** | 아래 1~5 |
| Lumen Dark | 같은 파일의 마스터 **Lumen Dark** | 아래 1~5 |

Lumen은 두 마스터가 한 파일에 있어 한 덱 안에서 장마다 Light/Dark를 섞을 수 있다(섞는 규칙은 `references/lumen-rules.md` 3장).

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

  `--theme`은 필수(기본값 없음). 장마다 `"theme": "dark"`/`"light"`로 바꿀 수 있다. 생성기는 `assets/dhandy-lumen-reference.pptx`에서 견본 장을 지우고 레이아웃으로 새 장을 만들며, 채우지 않은 자리 표시자는 지운다.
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
