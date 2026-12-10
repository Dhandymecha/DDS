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
- Position logo at `Left 30.75 pt / Top 35 pt` and stamp at `Left 680.5 pt / Top 36 pt` after row sizing. Do not move shapes by changing row heights.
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

- Standard one-page print area: `A1:K47`, A4 portrait. For longer approved detail lists, extend the last row, repeat rows `3:10`, and place page breaks only at major category boundaries. Keep equal white safety columns `A` and `K`.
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
- Fit cover and labor sheet to one page wide and tall. Fit detail to one page wide; use as many portrait pages as needed for legible `9 pt` body text, and keep totals, disclaimer, and footer together on the last page.
- Export sheets 1 and 2 only, in that order.
- Use native Excel PDF export. Do not rebuild the delivered PDF from raster images.
- Post-process the native PDF to remove printer hard margins while preserving A4 media box, vector text, search, and selection.
- Confirm gradient reaches the top/left/right edges and footer reaches the bottom edge.
- Compare native and final rule counts and widths. Preserve selectable text on every page.

## Final checks

- Compare workbook totals with the approved JSON summary.
- Confirm final supply price, Korean amount, VAT, rates, `ADJ.`, and `NEG.`.
- Scan `#REF!`, `#DIV/0!`, `#VALUE!`, `#NAME?`, and `#N/A`.
- Confirm only sheets 1 and 2 appear in the customer PDF.
- Inspect every retained final preview for clipping, overlap, broken borders, misplaced logo/stamp, and inconsistent margins.
