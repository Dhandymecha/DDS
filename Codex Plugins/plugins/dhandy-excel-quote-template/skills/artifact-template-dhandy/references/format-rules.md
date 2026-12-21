# 단디메카 견적 포맷 규칙

Read this file only after the user approves the latest quotation review draft.

## Workbook

- Keep three sheets: `1. 견적서`, `2. 상세견적`, `3. 인건비 기준`.
- Export customer PDF from sheets 1 and 2 only. Never expose the labor-rate sheet or the gray internal analysis area.
- Use Pretendard and exactly four integer font levels: `28`, `18`, `10`, and `9 pt`.
- Keep junior, intermediate, and senior rates at `350,000`, `400,000`, and `450,000` KRW/M/D unless the user explicitly changes the standard.
- Preserve formulas, number formats, dimensions, images, shapes, print areas, and orientation from `assets/reference.xlsx`.

## Cover

- Print area: `A1:M50`, A4 portrait, one page wide and tall.
- Keep columns `A` and `M` as equal white safety margins. Customer content stays in `B:L`; gradient and footer may extend through `A:M`.
- Keep row `4` as an `8 pt` white spacer, rows `5:7` at `12 pt`, row `8` at `45 pt`, and row `34` as a `12 pt` separator.
- Position the logo at `Left 30.75 pt / Top 35 pt` after row sizing. The company stamp (`COMPANY_STAMP`, `company-stamp.png`, 34 pt in Excel = 26 pt in the PDF at 76% zoom, transparent) sits at the top right of the cover, right of the `OFFICIAL QUOTE` / quote number / date block (`L5` left + 22 pt, `L5` top + 3.75 pt), without overlapping the text. It is mandatory and must stay inside the print area; `finalize_template.ps1` places it and re-adds it if missing. Do not move shapes by changing row heights.
- Keep the horizontal orange-to-dark gradient, aligned logo, `OFFICIAL QUOTE` block, main `QUOTATION` title, and A4 bottom footer.
- Use `28 pt` for `QUOTATION`, `18 pt` for final amount, `10 pt` for section/table emphasis and Korean amount, and `9 pt` for body and notes.
- Use `별도 협의` as the default payment condition unless the approved draft specifies another condition.

### Cover summary

- Use `B:L`: code `B:C`, item `D:F`, basis `G:I`, amount `J:L`.
- Header labels are `CODE | 항목 | 구성 기준 | 금액`, centered, white bold `9 pt` on black.
- Keep `B:C` unmerged and use Center Across Selection. Numeric codes are numbers formatted `0.00`; `ADJ.` and `NEG.` are text.
- Keep codes centered, item/basis left aligned, and amount right aligned. Apply one indent level to item, basis, and amount body cells.
- Use `10 pt` summary body text, `23 pt` header-row height, and `20 pt` body-row height.
- Clear old top/bottom borders, then apply one continuous light-gray `xlThin` bottom border across `B:L` for rows `25:33`. Do not use line shapes.
- Row `23` supplies the orange header-top rule. Do not add a duplicate top rule to row `24`.
- Fill every physical cell in `B:L` on `ADJ.` and `NEG.` rows with pale orange.
- Keep row `34` blank. Resolve the row `34/35` boundary as one thin orange shared edge without a second line or shape.
- Place `일금 [한글 금액]원정` below the final supply price on white fill with a thin gray top rule, then show VAT.
- Anchor payment terms, delivery, installation, validity, disclaimer, and footer at the bottom. Keep the flexible blank spacer above this block.

## Detail sheet

- Standard one-page print area: `A1:K47`, A4 portrait. For longer approved detail lists, add page blocks (see **A4 page fit and page blocks**); do not use repeated title rows. Keep equal white safety columns `A` and `K`.
- Customer table is `B:J`. Internal analysis starts at `L` and stays outside the print area.
- Repeat the top gradient and bottom light-gray footer frame with orange top rule.
- Use major parent rows such as `10.00`, `20.00`, and `70.00` with pale-orange full-row fill. Reserve strong orange for `FINAL`.
- Use intermediate hardware subcategory rows such as `11.00`, `12.00`, `13.00`, and `14.00` with a warm light-gray full-row fill, bold dark-gray text, and orange codes. Keep them visually quieter than major parent rows.
- Use black as structural emphasis and readable dark gray for body text.
- Keep native `xlThin` borders. Do not add medium/thick exceptions at the VAT boundary.
- In the customer PDF, normalize ordinary rules to `0.50 pt` and emphasis rules to no more than `0.72 pt`.
- Keep the disclaimer immediately below totals and a flexible spacer above the footer.

### Detail content

- Put every hardware component, labor task, and other execution cost in its own row.
- Use parent rows only for category/module subtotals and child rows for priced items.
- Use hierarchical codes such as `10.00`, `11.00`, `11.01`, and `70.01`.
- Give every child row an item-specific specification or calculation basis. Do not repeat a generic sentence across the list.
- Labor item format: `업무단계 - 역할 (등급)`; basis `n명 x n일`; unit `M/D`; quantity equals M/D; rate references the labor sheet.
- When a manufacturer, model, or specification is not fixed, state that an equivalent-or-better product may be used after consultation.
- Avoid orphaned subtotal rows and isolated `FINAL` or `VAT` rows at page breaks.

## Print and PDF

- Set all three sheets to A4 portrait with zero Excel print margins. Preserve readable spacing in the worksheet layout.
- Cover and labor sheet print on one A4 page each. The detail sheet prints one A4 page per page block; keep totals, disclaimer, and footer together on the last block. Scaling is a fixed zoom measured by `scripts/finalize_template.ps1`, never FitToPages (see below).
- Export sheets 1 and 2 only, in that order.
- Use native Excel PDF export. Do not rebuild the delivered PDF from raster images.
- Post-process the native PDF to remove printer hard margins while preserving A4 media box, vector text, search, and selection.
- Confirm gradient reaches the top/left/right edges and footer reaches the bottom edge.
- Compare native and final rule counts and widths. Preserve selectable text on every page.

## A4 page fit and page blocks

Why pages did not fill A4: Excel paginates with the active printer's paper metrics. On a PC whose default printer cannot print A4 (for example `Solid Edge PS Printer`), Excel silently uses Letter, and FitToPages then picks a conservative zoom that leaves white strips on the right and bottom of every A4 page.

`scripts/finalize_template.ps1` therefore:

1. selects `Microsoft Print to PDF` for its own Excel session only (`-Printer` to override; the Windows default printer is not changed) and sets A4 portrait, zero margins, no repeated title rows;
2. finds the largest whole-percent zoom at which the print width fits one page (reference: cover `76`, detail `76`, labor `88`);
3. widens the blank margin columns (`A`/`M` cover, `A`/`K` detail, `A`/`H` labor) to the last pixel that still fits, so the gradient and footer reach the left and right edges, and stretches the gradient strips to the new width;
4. grows each page block's spacer row until one more step would spill, so the footer reaches the bottom edge (a block more than one row short gets an extra spacer row automatically);
5. sets manual page breaks at the first row of every later block and fails if the page count differs from the block count. `-FitReportJson` writes zoom, pages, spacer heights, and print area per sheet.

Detail page-block rule:

- A page block is: rows `1:10` (gradient, titles, table header) on the first page, or 5 rows (gradient rows + table header, no titles) on later pages; then table rows; then one spacer row; then the 3 footer rows. The last block also holds DIRECT through VAT and the disclaimer before its spacer.
- Capacity at zoom 76 with 20 pt rows: first block about 46 table rows, middle blocks about 50, a last block that starts a new page about 38 (DIRECT through VAT plus the disclaimer take about 12 row heights). Taller wrapped rows reduce this; the finalizer is the judge and stops with an error naming the block that does not fit.
- When the list does not fit, split before a major category row (`20.00`, `30.00`, ...) so no subtotal is separated from its children and FINAL/VAT are never isolated:

  ```powershell
  scripts/add_detail_page_block.ps1 -Workbook <work.xlsx> -BreakBeforeRow <category row> -DetailLastRow <last footer row>
  # prints new_block_first_row and detail_last_row; every row at or below the break moves down 9 rows
  scripts/finalize_template.ps1 -Artifact <work.xlsx> -Output <out.xlsx> -NativePdf <out.native.pdf> -DetailLastRow <new last row> -DetailVatRow <VAT row> -DetailPageBreakRows <block first rows, e.g. 67 or 67,133> -FitReportJson <fit.json>
  ```

  Repeat for a third page with the next break. If the finalizer reports a block that does not fit, move that block's break up to the previous major category.

Verification (required after every layout change):

```powershell
python scripts/check_a4_fit.py <out.native.pdf> --expected-pages <1 + detail blocks> --preview-dir <dir>/_preview --report-json <dir>/a4-fit.json
```

It passes only when every page is A4 portrait (595.3 x 841.9 pt), the non-white content box touches all four edges within `1.5 pt`, and no shape crosses a page's bottom edge (the next block's gradient leaking under a footer). Then inspect every preview PNG.

## Final checks

- Compare workbook totals with the approved JSON summary.
- Confirm final supply price, Korean amount, VAT, rates, `ADJ.`, and `NEG.`.
- Scan `#REF!`, `#DIV/0!`, `#VALUE!`, `#NAME?`, and `#N/A`.
- Confirm only sheets 1 and 2 appear in the customer PDF.
- Inspect every retained final preview for clipping, overlap, broken borders, misplaced logo/stamp, and inconsistent margins.
