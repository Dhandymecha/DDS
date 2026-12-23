# HTML + PDF 빠른 출력 규격

## 목적

Excel을 실행하지 않고 승인된 견적 JSON에서 고객 제출용 HTML과 PDF를 생성한다. HTML은 단일 파일이며 로고, 도장, Pretendard 폰트를 내장한다.

## 출력 규칙

- A4 세로, 무여백 PDF, 배경 그래픽 포함
- 표지 1페이지와 상세 내역 1페이지 이상으로 구성
- 상세 표에는 `코드`, `비용 구분`, `품목`, `규격 및 산출 근거`, `단위`, `수량`, `단가`, `금액`을 표시
- 상세 표 행 높이는 동일하게 유지하고 분류는 색상과 굵기로만 구분
- 재료비, 인건비, 경비를 구분하며 기업이윤과 조정·할인은 별도 표시
- 검토 상태, 승인 해시, 내부 계산 메모, 자동 검증 결과는 고객 문서에 표시하지 않음
- 고객에게 필요한 계약 조건과 승인된 전제만 표시

## 생성

```powershell
python scripts/generate_customer_html.py quote-draft.json --output-dir <output-dir>
node scripts/html_to_pdf.mjs <output-dir>/quotation.html <output-dir>/quotation.pdf --preview-dir <output-dir>/_preview
```

`html_to_pdf.mjs` 실행 시 bundled Node의 `NODE_PATH`를 설정한다. Chromium은 `PLAYWRIGHT_CHROMIUM_EXECUTABLE` 환경 변수, Playwright 설치 경로, Microsoft Edge 순서로 탐색한다.

## 검증

- 승인 해시가 현재 견적 내용과 일치해야 한다.
- HTML과 PDF의 최종 공급가 및 VAT 포함 금액이 검토 요약과 일치해야 한다.
- PDF 텍스트가 선택 가능해야 한다.
- 모든 미리보기 페이지에서 잘림, 겹침, 고아 분류 행, 불균일한 표 높이가 없어야 한다.
- 표지 오른쪽 위 `OFFICIAL QUOTE` 묶음 옆에 도장이 보여야 하고, 발행일이 이번 판 날짜여야 한다. `python scripts/check_stamp.py <pdf> --issue-date <YYYY-MM-DD>`로 확인한다.
- 전달물은 `.html`과 `.pdf` 두 파일이며 Excel은 생성하지 않는다.
