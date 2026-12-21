---
name: artifact-template-dhandy
description: "Create quotations in the 단디메카 standard format. Use for quotation drafts, reviews, approvals, editable Excel + PDF delivery, or fast self-contained HTML + PDF delivery. Always prepare a review draft, let the user select the delivery format, and require explicit approval before producing customer files."
---

# 단디메카 견적서 표준 포맷

Prepare a validated draft first, then issue either an editable Excel package or a fast HTML package. Keep the approved JSON as the single source of truth.

## Phase 1: draft, output choice, approval

1. Analyze the supplied plan, prior quotation, and user instructions.
2. Create `quote-draft.json` using [references/quote-draft.schema.json](references/quote-draft.schema.json).
3. Set `workflow.delivery_format` when the user has already chosen:
   - `html_pdf`: self-contained HTML + PDF. Recommend this for speed and customer review; Excel is never started.
   - `excel_pdf`: editable Excel + PDF. Use when spreadsheet editing, formulas, or the retained workbook layout is required.
4. If no format was specified, ask one short question before approval: `HTML + PDF (빠른 출력)` or `Excel + PDF (편집 가능)`.
5. Generate the review:

   ```powershell
   python scripts/generate_review.py quote-draft.json --output-dir <review-dir>
   ```

6. Present category totals, detailed rows, cost types, commercial calculations, assumptions, warnings, and the selected output format. Link `quote-review.html`.
7. Stop and request explicit approval. Do not create customer HTML, Excel, or PDF before approval.

Any change to an item, cost type, quantity, unit price, M/D, rate, wording, condition, or total invalidates approval. Regenerate the review and request approval again. Changing only `workflow.delivery_format` does not change the quotation content hash, but record the choice before building.

### Record and enforce approval

```powershell
python scripts/generate_review.py quote-draft.json --output-dir <review-dir> --approve --approved-by user
python scripts/generate_review.py quote-draft.json --output-dir <review-dir> --require-approved
```

## Phase 2A: HTML + PDF fast path

Use only when `workflow.delivery_format` is `html_pdf`. Read [references/html-output-rules.md](references/html-output-rules.md).

1. Generate the self-contained customer HTML:

   ```powershell
   python scripts/generate_customer_html.py quote-draft.json --output-dir <output-dir>
   ```

2. Load bundled workspace dependencies, set `NODE_PATH` to bundled Node packages, and print the HTML with Chromium:

   ```powershell
   node scripts/html_to_pdf.mjs <quotation.html> <quotation.pdf> --preview-dir <output-dir>/_preview
   ```

3. Inspect every retained preview page. Verify the stamp is visible on the cover, the issue date is this edition's date (`scripts/check_stamp.py`), page count, uniform detail-row heights, no clipping or overlap, selectable PDF text, and totals matching `quote-review.summary.json`.
4. Deliver the matching `.html` and `.pdf`. Do not create or open Excel in this path.

## Phase 2B: Excel + PDF path

Use only when `workflow.delivery_format` is `excel_pdf`.

1. Read [references/format-rules.md](references/format-rules.md) and [references/template-map.json](references/template-map.json).
2. Load the spreadsheet capability and import `assets/reference.xlsx`.
3. Preserve the three-sheet structure, formulas, shapes, print layout, and internal-analysis exclusion.
4. Write approved data and formulas in batches. Avoid intermediate workbook rendering.
5. If the detail list is longer than one A4 page, add page blocks with `scripts/add_detail_page_block.ps1`, splitting only before major category rows (rule and capacities: **A4 page fit and page blocks** in format-rules.md).
6. Run `scripts/finalize_template.ps1` once with `-DetailLastRow`, `-DetailVatRow`, `-DetailPageBreakRows` (later block first rows) and `-FitReportJson`. It selects `Microsoft Print to PDF`, measures a fixed zoom, fills every page to the A4 edges, recalculates, and exports the native PDF. If it stops on a block that does not fit, move that break up to the previous major category and rerun.
7. Run `python scripts/check_a4_fit.py <native.pdf> --expected-pages <n> --preview-dir <dir>` and fix any failure before continuing.
8. Run `scripts/vector_pdf_line_safe.py` once with `--preview-dir` and `--report-json`.
9. Run `python scripts/check_stamp.py <pdf> --issue-date <date> --xlsx <xlsx>`. Verify totals against `quote-review.summary.json`, scan formula errors, inspect every customer-facing preview page, and deliver the matching `.xlsx` and `.pdf`.

## Stamp, issue date, and revised editions

Every customer quotation carries the company stamp (`assets/company-stamp.png`, transparent PNG) on the cover at the top right beside the `OFFICIAL QUOTE` / quote number / date block, inside the print area, and shows the issue date of this edition. Quotations DM-QT-TASS-003 and -004 shipped without the stamp; these checks exist so that cannot recur.

Delivery checklist (all three must pass before the files go out):

1. **도장 포함**: the stamp is on the cover. HTML path: `generate_customer_html.py` embeds it. Excel path: `finalize_template.ps1` places the shape `COMPANY_STAMP` (34 pt, top right beside the OFFICIAL QUOTE block) and re-adds it from `assets/company-stamp.png` if the workbook lost it.
2. **PDF 표지에 도장이 보임**: open page 1 of the final PDF preview and look at it; then run

   ```powershell
   python scripts/check_stamp.py <quotation.pdf> --issue-date <YYYY-MM-DD> [--xlsx <quotation.xlsx>]
   ```

   It fails when the stamp image is missing, outside the page, or not at the top right beside `OFFICIAL QUOTE`.
3. **발행일 = 이번 판 날짜**: `quote.quote_date` in the draft (HTML) or the cover date cell (Excel) equals the date this edition is issued, and the same `--issue-date` passes the check above.

Revised editions (번호를 올린 판, e.g. `-003` to `-004`):

- Start from `assets/reference.xlsx` or the approved JSON, not from the previous edition's PDF/XLSX. Copy only the changed content from the earlier edition.
- Never inherit the earlier edition's issue date. Set `quote_no` and `quote_date` for the new edition, and ask the user for the date if it is unclear.
- Never assume the earlier edition had its stamp. If you do reuse an earlier XLSX, run the finalizer (it restores a missing stamp) and the checklist above anyway.
- Loading and saving a workbook with `openpyxl` drops shapes, and drops pictures when Pillow is missing. Rebuild through the finalizer and verify with `check_stamp.py`; do not trust the file just because it opened.

## Shared calculation rules

- Use integer KRW values and formulas for subtotals, management cost, profit, adjustment, negotiation, final supply price, and VAT.
- Classify detailed rows as `재료비`, `인건비`, or `경비`; keep enterprise profit and adjustment/discount separate.
- Link labor prices to `3. 인건비 기준` in Excel mode; never hardcode them in the workbook.
- Keep `견적 단위 조정` non-positive and within won-level rounding needed for a `000` ending.
- Put substantive reductions in the separate non-positive `협의 할인` row.
- Reject positive adjustment or negotiation values and any mismatch with the approved review summary.

## Performance rules

- Keep review generation independent of Excel, PDF, and the retained workbook.
- Prefer `html_pdf` when the user prioritizes speed and does not need spreadsheet editing.
- Do not run both output branches unless the user explicitly requests both.
- Reuse the approved JSON; do not repeat source-document analysis during build.
- Generate one final PDF path and retain its previews for QA.

## Resources

- Draft schema: [references/quote-draft.schema.json](references/quote-draft.schema.json)
- Excel rules: [references/format-rules.md](references/format-rules.md)
- HTML rules: [references/html-output-rules.md](references/html-output-rules.md)
- Workbook map: [references/template-map.json](references/template-map.json)
- Review generator: `scripts/generate_review.py`
- Customer HTML generator: `scripts/generate_customer_html.py`
- HTML PDF exporter: `scripts/html_to_pdf.mjs`
- Excel finalizer: `scripts/finalize_template.ps1`
- Excel PDF normalizer: `scripts/vector_pdf_line_safe.py`
- Detail page-block adder: `scripts/add_detail_page_block.ps1`
- Stamp / issue-date checker: `scripts/check_stamp.py` (needs `pymupdf`)
- Company stamp: `assets/company-stamp.png`
- A4 fit checker: `scripts/check_a4_fit.py` (needs `pymupdf` and `Pillow`)
- Retained workbook: `assets/reference.xlsx`
