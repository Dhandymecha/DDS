# Dhandy Presentation Template Style Notes

Use these notes as a compact guide. The PPTX template itself remains authoritative.

## Source Template

- Asset: `assets/dhandy-presentation-template-f-251031.pptx`
- Original filename: `단디메카 프레젠테이션 템플릿_F_251031.pptx`
- Format: 16:9 widescreen PowerPoint
- Template structure observed: 5 slides, 1 master, 5 layouts, 8 bundled media assets
- Preserve the template as a real PowerPoint template structure. Final decks must retain at least one `ppt/slideMasters/slideMaster*.xml`, the related `ppt/slideLayouts/slideLayout*.xml` files, theme files, relationships, and media assets.
- Do not rebuild the deck from a blank presentation just because the rendered slides look similar. A visually similar rebuild can still lose the master slide, layouts, placeholders, and PowerPoint-native template behavior.

## Theme Signals

- Primary fonts observed in the main theme: `Pretendard SemiBold` and `Pretendard`
- Primary palette observed in the main theme:
  - Near black: `#0F0D0D`
  - White: `#FFFFFF`
  - Dark gray: `#424242`
  - Light gray: `#D5D5D5`
  - Orange accents: `#E94E19`, `#9F3300`, `#FFAD59`, `#FF7300`
  - Blue accents: `#182882`, `#5861B3`

## Source Slide Usage

- Default cover: slide 1, the orange cover with gear image.
- Alternate cover: slide 2, the black cover, only when explicitly requested or strongly appropriate.
- Primary body slide: slide 4, white body area with orange top bar and Dhandy logo.
- Closing slide: slide 5, only when a formal end page is useful.
- Preserve the default cover's gear/photo image area exactly: source crop, position, edge alignment, and relationship to the footer area.
- Preserve cover footer label/value alignment. `Presented By:` and `Date of writing:` should keep the source baseline and column rhythm.

## Source Typography To Preserve

- Orange cover title: 30 pt, `Pretendard SemiBold`
- Orange cover subtitle: 18 pt, `Pretendard`
- Cover presenter/date fields: 12 pt and 11 pt
- Body slide top header: 17 pt
- Do not enlarge or shrink inherited title/header boxes unless the user explicitly asks for a different style. Shorten copy to fit the original box.
- Body slide top header text should be white on the orange bar and vertically centered within the bar.

## Tone And Manner

- Keep the visual tone corporate, technical, and clean.
- Favor crisp hierarchy, strong section labels, restrained accent color, and generous alignment discipline.
- Use orange as the main emphasis color and navy/blue as secondary technical emphasis.
- Keep white, black, and gray surfaces dominant; avoid importing a new color theme.
- Preserve branded headers, footers, page markers, and closing/contact treatment from the template.
- Keep Korean wording concise and unsentimental. Avoid repetitive visible endings like `~합니다`, `~하겠습니다`, and `~입니다` when a noun phrase or short label is cleaner.
- Prefer `전문 파트 중심 운영으로 전환`, `파트장 중심 업무 리딩`, and `역할 기준 명확화` over full polite sentences.

## Content Adaptation Rules

- Build the body content fresh for each user request; do not reuse placeholder text from the template.
- Choose the slide count and storyline that best fit the topic unless the user specifies a fixed count.
- For customer proposals, emphasize problem framing, proposed solution, implementation scope, timeline, expected value, and next action.
- For technical reports, emphasize objective, current state, analysis, findings, countermeasures, verification, and conclusion.
- For automation or equipment decks, include process flow, equipment role, integration points, schedule, risk items, and customer-facing benefits when relevant.

## Visual QA Checklist

- Confirm the final PPTX package still contains `ppt/slideMasters/`, `ppt/slideLayouts/`, `ppt/theme/`, and their relationship files.
- Confirm the final PPTX did not collapse the template into only slide XML plus images.
- Confirm the final file preserves the original master/layout text and does not show garbled template content.
- Confirm the orange cover is used unless a different cover was requested.
- Confirm the cover image/photo area is aligned to the original template and has not been shifted, stretched, recropped, or covered.
- Confirm cover footer label/value text lines up on the source baseline and value column.
- Confirm inherited title and header font sizes remain visually consistent with the source template.
- Confirm body slide header titles are white and vertically centered in the orange bar.
- Confirm Korean text uses appropriate business wording and does not wrap awkwardly.
- Confirm visible Korean copy avoids awkward repetitive `~합니다` phrasing where short phrase style reads better.
- Confirm titles intended as one line remain one line or are rewritten.
- Confirm tables and diagrams align to the template margins.
- Confirm no unresolved placeholders remain.
- Confirm page numbers, dates, footers, and contact elements follow the source template.
