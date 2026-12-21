---
name: artifact-template-dhandy
description: "Create a quotation spreadsheet using the 단디메카 Excel 견적서 표준 포맷 and its retained reference workbook. Use when the user selects this template, names 단디메카 견적서 or 단디메카 Excel 견적서 표준 포맷, asks for a 단디메카 장비 개발 견적서·상세견적·고객 제출용 견적 PDF, or invokes artifact-template-dhandy."
---

# 단디메카 Excel 견적서 표준 포맷

Create a quotation workbook from the retained company template. Preserve its formulas, print structure, and visual system while replacing the requested quotation data.

`SKILL_DIR` below means this skill's own directory: `${CLAUDE_PLUGIN_ROOT}/skills/artifact-template-dhandy`. Resolve every relative path in this file against it.

## Latest locked standard

The retained reference workbook is the source of truth for the current reusable format. Apply these rules unless the user explicitly requests a project-specific exception:

- Cover sheet: keep row `4` as a white `8 pt` spacer above the `OFFICIAL QUOTE` block and row `8` at `45 pt` to retain breathing room above the main `QUOTATION` title. Keep rows `5:7` at `12 pt` row height. Typography uses integer levels only: `28`, `18`, `10`, and `9 pt`.
- Cover objects: position the logo at `Left 30.75 pt / Top 35 pt` after all row sizing is complete. The company stamp (`COMPANY_STAMP`, `company-stamp.png`, 40 pt, transparent) is mandatory and sits beside `SUPPLIER INFORMATION`, inside the print area: right edge at the right edge of `L20` minus 4 pt, top at `G20` top plus 5 pt. `finalize_template.ps1` places it and re-adds it from `company-stamp.png` (next to the script) if the workbook lost it. Do not move either object by changing row heights.
- Cover summary: use `B:L` with `Code B:C`, `Item D:F`, `Basis G:I`, and `Amount J:L`. Apply one indent level to left-aligned item/basis cells and right-aligned amount cells in body rows.
  - Keep all four summary-header labels centered. Use the English label `CODE` in the first header cell; the Korean `코드` glyph creates a false underline/stair-step artifact in Excel PDF rendering at this size. In body rows, keep code centered, item/basis left aligned, and amount right aligned.
  - Keep `B:C` unmerged in summary rows and use `Center Across Selection` for the code label. Numbered codes must be numeric values with `0.00` number format; reserve text values for `ADJ.` and `NEG.` only.
  - Apply the pale-orange adjustment fill to every physical cell in `B:L` for rows `32:33`. In particular, do not leave column `C` white merely because `B:C` uses `Center Across Selection`.
  - Use one continuous light-gray `xlThin` cell bottom border across `B:L` for every summary body row `25:33`. Clear all old top/bottom borders first, then recreate all nine bottom borders in a second pass so Excel's shared-edge behavior cannot delete the preceding row line. Do not overlay vector line shapes.
  - Keep the header top rule single: row `23` supplies the orange rule and row `24` must not duplicate it.
  - Cover Korean amount: place it below the final supply price, use a white fill, and add a thin gray top rule matching the surrounding design.
  - Keep row `34` as a `12 pt` white separator above the final quotation amount block. Compensate its height in the flexible spacer so the bottom information block and footer remain anchored.
  - Keep row `34` visually blank and resolve its shared boundary with row `35` as one thin orange border. Excel may report the same shared edge as row `34` bottom and row `35` top; do not add a separate line shape or a second medium/thick rule.
  - Anchor payment terms, delivery, installation location, quotation validity, and the disclaimer as a bottom-stacked information block immediately above the company footer. Keep the large flexible blank spacer between VAT and this block, not below the disclaimer.
- Detail sheet: customer-facing print area is `A:K`, with equal blank side-margin columns `A` and `K`. The customer table is `B:J`. Internal analysis begins at `L` and is excluded from customer print output.
- Detail styling: repeat the top orange-to-dark gradient and the light-gray footer frame with orange top rule. Keep the footer inside the customer content area.
- Detail table rules: retain the native `xlThin` cell borders in the workbook and avoid medium/thick exceptions at the VAT boundary. In the customer PDF, normalize ordinary horizontal and vertical rules to `0.50 pt` and intentional emphasis rules to no more than `0.72 pt`.
- Customer PDF: include sheets `1` and `2` only. Never include the internal labor-rate sheet.

When updating this skill, change only the reusable instructions and `assets/reference.xlsx`; do not modify previously delivered quotation workbooks or PDFs.

## Workflow

1. Read `SKILL_DIR/artifact-template.json` and resolve paths relative to this skill directory.
2. Read the bundled `xlsx` skill's `SKILL.md` and follow its recalculation and formula-integrity workflow.
3. Copy `SKILL_DIR/assets/reference.xlsx` to the working directory and edit the copy with `openpyxl`. Never modify the file inside the skill directory, and never rebuild the workbook from a blank file with generic styling.
4. Replace the requested quotation data and formulas while preserving the three-sheet structure.
5. Restore native page setup, summary alignment, and standard cell borders before PDF export — see **Environment** for which finalizer to run.
6. Run `python3 SKILL_DIR/scripts/vector_pdf_line_safe.py` on the exported PDF to create the full-bleed customer PDF with normalized rule widths.
7. Recalculate, verify formulas and key totals, and visually inspect every customer-facing PDF page.
8. Deliver both the editable `.xlsx` workbook and a customer print `.pdf` containing only sheets 1 and 2 with `SendUserFile`.

## Environment

Two execution paths. Pick by what the session actually has, and tell the user which one ran.

**Windows + native Excel** (task running on the user's computer): run `scripts/finalize_template.ps1` for step 5 and export the PDF from Excel. This is the reference-fidelity path — use it whenever it is available.

**Linux sandbox / no Excel** (typical cloud task): `finalize_template.ps1` cannot run — it drives Excel through COM. Instead:

- Apply page setup, print areas, borders, and alignment directly with `openpyxl`, following the Cover/Detail/Print rules in this file as the specification.
- Export with `soffice --headless --convert-to pdf` after deleting `3. 인건비 기준` from an export-only copy of the workbook, so the internal labor-rate sheet can never reach the customer PDF.
- LibreOffice does not evaluate every Excel formula identically. Verify each key total (subtotals, management cost, profit, final supply price, VAT) against an independent Python calculation before delivery.
- `vector_pdf_line_safe.py` requires `pypdf`, `Pillow`, and Poppler's `pdftoppm`. Install what is missing (`pip install pypdf Pillow --break-system-packages`, `apt-get install -y poppler-utils libreoffice`).
- State plainly in the handoff that the PDF was produced without native Excel and that print fidelity should be confirmed with one Excel pass before the quotation goes to the customer. Do not present it as Excel-native output.

## Workbook Structure

- `1. 견적서`: A4 portrait cover and quotation summary.
- `2. 상세견적`: A4 portrait customer cost breakdown. The customer print area is `A:K`, the customer table is `B:J`, and equal blank safety columns are kept at `A` and `K`. The gray internal analysis area starts at `L` and stays outside the print area.
- `3. 인건비 기준`: A4 portrait internal labor-rate standard with junior `350,000`, intermediate `400,000`, and senior `450,000` KRW per M/D. Keep it in the workbook but exclude it from the customer PDF.

## Cover Rules

- Keep column `A` blank through the quotation-summary block to provide a visible left inset; build the summary table from `B:L`.
- Keep column `M` blank at the same width as column `A` so the main cover content has equal left and right white margins. The full-bleed gradient and footer may extend across `A:M`, but customer content remains within `B:L`.
- Keep the code and item areas separate from the amount area, and preserve the aligned final-price block.
- Center `NEG.` consistently with the other summary codes.
- Keep the company information and quotation-contact information visually separated.
- Preserve the top horizontal orange-to-dark gradient, aligned logo, and A4 bottom company bar.
- Keep a modest white gap between the top gradient and the logo/OFFICIAL QUOTE block; do not crowd those elements against the gradient.
- Keep row `4` as a white `8` pt spacer above the OFFICIAL QUOTE block, row `8` at `45` pt above the main QUOTATION title, and rows `5:7` at the same `12` pt height.
- Position the logo and stamp as shapes with explicit coordinates after row sizing; never create their spacing by changing an unrelated cell height. In the retained reference, the logo is at `Left 30.75 / Top 35` pt and the stamp is beside the supplier block as described above.
- Use `별도 협의` as the default payment condition unless the user supplies project-specific terms.
- Set the cover cost-summary header and rows to `10` pt, with the black header row at `23` pt height and summary rows at `20` pt height.
- Build the cover summary as `코드 | 항목 | 구성 기준 | 금액` using `B:C | D:F | G:I | J:L`. Use short customer-readable basis text rather than leaving the center of the table empty.
- Apply one Excel indent level to every left-aligned item/basis cell and every right-aligned amount cell in the cover summary.
- Add a Korean amount row directly below the final supply price and before VAT, using the form `일금 [한글 금액]원정`. Always update this text to match the final supply price.
- Keep the Korean amount row white and separate it from the final-price block with a thin gray top rule.
- Keep `ADJ.` and `NEG.` rows as one continuous pale-orange band across `B:L`, including all otherwise empty cells used for center-across-selection or merged display.
- Keep the final-price top accent as one thin orange shared-edge rule. Do not overlay a separate line shape or retain a medium/thick boundary.

## Detail Rules

- Put every hardware component, labor task, and other execution-cost item in its own row.
- Use parent rows only for category or module subtotals.
- Show hierarchical codes with two decimals, such as `10.00`, `11.00`, `11.01`, and `70.01`.
- Give every child item its own item-specific specification or calculation basis. Do not reuse one generic sentence across the list.
- For labor child rows, use `업무단계 - 역할 (등급)` in the item column, `n명 x n일` in the calculation-basis column, `M/D` as the unit, and the matching quantity and rate.
- Labor rates must reference the cells on `3. 인건비 기준`; do not hardcode them.
- When manufacturer, model, or specification is not fixed, include a note that an equivalent-or-better product may be applied after consultation.
- Keep a visible spacer between the customer quotation table and the gray internal analysis panel.
- Avoid orphaned subtotal rows and isolated final/VAT rows when setting page breaks.
- Extend the same orange-to-dark gradient across the full detail print width at the top of every customer-facing detail page.
- Add the same light-gray company footer frame and orange top rule at the bottom of every customer-facing detail page. Keep footer text within the inner `B:J` content area.
- Keep the detail-sheet disclaimer immediately below VAT/totals and use a flexible spacer before the footer so the footer reaches the A4 bottom edge.

## Visual Rules

- Use Pretendard throughout.
- Use exactly four integer typography levels: `28`, `18`, `10`, and `9` pt. Never use a fractional font size.
- Use `28` pt for the cover title, `18` pt for the final amount, `10` pt for section/table emphasis and Korean amount wording, and `9` pt for body, metadata, and notes.
- Major rows such as `10.00`, `20.00`, and `70.00` use a pale-orange full-row fill.
- Reserve strong orange fill for the final supply-price row.
- Black table headers use bold white type at the same `9` pt level as the body.
- Use black as a structural accent while keeping body text readable in dark gray.

## Print And Delivery Rules

- Set all three worksheets to A4 portrait.
- Set top, bottom, left, right, header, and footer print margins to `0` for edge-filling PDF output. Keep readable spacing through the worksheet layout itself rather than printer margins.
- Keep the cover print range at `A1:M50` so the company footer reaches the physical bottom edge. Row `39` is the flexible spacer; `finalize_template.ps1` sizes it.
- Cover and labor sheet print on one A4 page each; the detail sheet prints one A4 page per page block, with VAT, the disclaimer, and the final footer together on the last block.
- Scaling is a fixed zoom measured by `finalize_template.ps1`, never FitToPages, and there are no repeated title rows.

### A4 page fit and page blocks

Why pages did not fill A4: Excel paginates with the active printer's paper metrics. On a PC whose default printer cannot print A4 (for example `Solid Edge PS Printer`), Excel silently uses Letter, and FitToPages then picks a conservative zoom that leaves white strips on the right and bottom of every A4 page.

`finalize_template.ps1` therefore:

1. selects `Microsoft Print to PDF` for its own Excel session only (`-Printer` to override; the Windows default printer is not changed) and sets A4 portrait and zero margins;
2. finds the largest whole-percent zoom at which the print width fits one page (reference: cover `76`, detail `76`, labor `88`);
3. widens the blank margin columns (`A`/`M` cover, `A`/`K` detail, `A`/`H` labor) to the last pixel that still fits and stretches the top gradient to the new width;
4. grows each page block's spacer row until one more step would spill, so the footer reaches the bottom edge;
5. sets manual page breaks at the first row of every later block and fails if the page count differs from the block count (`-FitReportJson` records zoom, pages, and spacer heights).

Detail page-block rule:

- A page block is rows `1:10` on the first page, or 5 rows (gradient + table header) on later pages; then table rows; one spacer row; the 3 footer rows. The last block also holds DIRECT through VAT and the disclaimer.
- Capacity at zoom 76 with 20 pt rows: first block about 46 table rows, middle blocks about 50, a last block that starts a new page about 38. Wrapped rows reduce this; the finalizer stops with an error naming the block that does not fit.
- Split only before a major category row (`20.00`, `30.00`, ...):

  ```powershell
  add_detail_page_block.ps1 -Workbook <work.xlsx> -BreakBeforeRow <category row> -DetailLastRow <last footer row>
  finalize_template.ps1 -Artifact <work.xlsx> -Output <out.xlsx> -NativePdf <out.native.pdf> -DetailLastRow <new last row> -DetailVatRow <VAT row> -DetailPageBreakRows <block first rows, e.g. 67> -FitReportJson <fit.json>
  ```

- Verify after every layout change: `python check_a4_fit.py <out.native.pdf> --expected-pages <1 + detail blocks> --preview-dir <dir>`. Every page must be A4 portrait with content touching all four edges within `1.5 pt` and no shape crossing a page's bottom edge; then inspect every preview PNG.
- Export the customer PDF from sheets `1. 견적서` and `2. 상세견적` only, in that order. Never include `3. 인건비 기준` in the external PDF.
- Native Excel PDF export can retain printer-driver hard margins even when every margin is zero. Post-process the exported PDF to remove those hard margins while preserving the A4 media box; do not describe a file as borderless until the rendered cover gradient touches the top/left/right edges and the company footer reaches the bottom edge.
- Measure each native PDF page's non-white pixel bounds after every layout change and map that bounding box back to PDF points.
- Use the raster render only to measure bounds and visually review the result. Never rebuild the delivered PDF from PNG/JPEG pages.
- Apply the measured translation and scale directly to the native PDF content stream so fonts, text selection, search, lines, and vector shapes remain intact while the A4 media box is preserved.
- When the full-bleed transformation scales page content, normalize Excel-exported horizontal and vertical rule rectangles before applying the page transform: ordinary `0.72 pt` rules become `0.50 pt`, and `1.44-1.56 pt` emphasis rules become `0.72 pt`. Counter-scale any remaining explicit strokes. This keeps the PDF visually consistent with Excel at practical viewing and print sizes.
- Compare the native Excel PDF and final full-bleed PDF on every customer page. The counts of explicit line strokes and thin rule rectangles must match, and final rule widths must match the normalized targets within `0.02 pt`.
- Verify the delivered PDF still exposes extractable text on every page and is not an image-only PDF.
- Whenever a completed quotation is delivered, provide the `.xlsx` file and the matching print-ready `.pdf` together.

## Calculation Rules

- Use formulas for subtotals, management cost, profit, final supply price, and VAT.
- Child rows show unit, quantity, unit price, and amount; parent amounts sum their child rows.
- `견적 단위 조정` is only a small negative won-level adjustment used to align the final amount to a `000` ending.
- Put substantive commercial reductions in a separate negative `협의 할인` row.
- Recalculate in Excel and verify that no formula error exists before delivery.

## Fidelity

Preserve formulas, number formats, merged cells, dimensions, images, print areas, page orientation, and the internal-analysis exclusion. User instructions control explicit deviations; otherwise the retained reference controls layout and formatting.

## Stamp, issue date, revised editions

Checklist before delivery (quotations DM-QT-TASS-003 and -004 went out without the stamp):

1. 도장이 들어갔는지: cover has `COMPANY_STAMP` beside `SUPPLIER INFORMATION`.
2. PDF 표지에 도장이 보이는지: look at page 1 of the final PDF, then run `python check_stamp.py <pdf> --issue-date <YYYY-MM-DD> --xlsx <xlsx>` (the checker lives in the `artifact-template-dhandy` plugin skill; with only this skill, check page 1 by eye).
3. 발행일이 이번 판 날짜인지: the cover date cell is this edition's issue date.

Revised editions (번호를 올린 판): start from `reference.xlsx`, copy only changed content from the earlier edition, set a new quote number and issue date, and never assume the earlier edition had its stamp. `openpyxl` save drops shapes and, without Pillow, pictures; always finish with `finalize_template.ps1` and the checklist above.
