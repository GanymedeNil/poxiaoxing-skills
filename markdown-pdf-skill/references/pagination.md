# Pagination and Cross-Page Layout

## Contents

- Pagination priorities
- Block-specific rules
- Choosing manual breaks
- Fix order
- CJK considerations

## Pagination priorities

Apply these priorities in order:

1. Prevent clipping, overlap, missing glyphs, and unreadably small text.
2. Preserve semantic groups: heading plus opening paragraph, image plus caption, table header plus first row, list marker plus its text.
3. Avoid widows, orphans, isolated headings, and nearly empty pages.
4. Balance whitespace without forcing every page to the same density.
5. Preserve consistent rhythm across the full document.

Never make a large block unbreakable when it can exceed the printable page height. A forced unbreakable block is a common cause of blank pages, overflow, or extreme whitespace.

## Block-specific rules

### Headings

- Keep every heading with the first meaningful block that follows it.
- Move a heading to the next page when fewer than roughly three body lines fit below it.
- Avoid forcing every level-one heading onto a new page unless the document is intentionally chapter-based.

### Table of contents

- Keep a short table of contents together when it fits naturally.
- Allow a long table of contents to span pages; never make the entire TOC unbreakable.
- Keep each individual TOC entry intact and keep the TOC title with its first entry.

### Paragraphs and lists

- Keep at least three lines at the top and bottom of a page where the renderer supports it.
- Keep a short list together only when the whole list fits naturally.
- Allow a long list to split between items; avoid splitting a single compact list item.
- Treat a multi-paragraph list item as normal flow when it is taller than half a page.

### Tables

- Keep a table together when it is short.
- Allow a long table to span pages, repeat `thead`, and prohibit internal row breaks.
- Prefer landscape orientation or restructure columns when there are seven or more meaningful columns.
- Do not scale a table below roughly 7.5pt. Split it into related tables, rotate the document, or move detail to an appendix.
- Avoid a page containing only a repeated header and one tiny row when a nearby manual break can improve balance.

### Code blocks

- Keep code blocks of about 24 lines or fewer together when they fit.
- Allow longer blocks to split between lines and clone border/background decoration on each page fragment.
- Preserve indentation and use wrapping for exceptionally long tokens. If wrapping changes meaning, use landscape or reduce the code font only.

### Images and figures

- Keep an image and its caption together.
- Keep a short figure heading and its introductory paragraph with the following image when the complete unit fits on one page.
- Scale proportionally within both printable width and page height.
- Pre-render SVG, Mermaid, charts, or diagrams when they depend on JavaScript or remote services.
- Split a multi-panel figure into individual figures if it becomes illegible at page width.

### Quotes, callouts, math, and footnotes

- Keep short quotes, callouts, and display equations together.
- Allow a long quotation or callout to split instead of pushing it indefinitely.
- Keep a footnote reference on the same page as its text when the rendering engine supports it; otherwise verify the generated endnotes and backlinks.
- Break a large aligned equation into semantic lines before export.

## Choosing manual breaks

Use `<!-- pagebreak -->` only when at least one is true:

- A new major section should begin on a fresh page.
- A table or figure fits cleanly on the next page and leaves acceptable whitespace before it.
- A deliberate worksheet, handout, or chapter boundary requires a physical page.
- Automated pagination repeatedly produces a visibly worse transition.

Do not insert hard breaks throughout a draft before typography and page geometry stabilize. They become brittle when text changes.

## Fix order

When a page transition looks wrong, fix it in this order:

1. Correct invalid or semantically weak Markdown structure.
2. Remove accidental blank paragraphs and oversized media dimensions.
3. Mark only the affected short unit with `keep-together` or `avoid-break-before`.
4. Adjust local margin or padding in a document-specific stylesheet.
5. Change page orientation or restructure wide content.
6. Add one intentional page break.
7. Reduce type size only as a last resort and recheck the entire document.

## CJK considerations

- Set the correct `lang` in frontmatter, such as `zh-CN`, `zh-TW`, `ja`, or `ko`.
- Use strict line breaking and verify prohibited punctuation does not begin a line.
- Prefer Source Han or Noto CJK families, then platform fonts.
- Inspect bold weights: synthetic bold can become muddy in dense Chinese text.
- Watch mixed Latin/CJK baselines in code, tables, and headings.
- Confirm uncommon characters render as glyphs rather than tofu boxes.
