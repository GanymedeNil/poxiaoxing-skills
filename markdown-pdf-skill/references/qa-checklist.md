# PDF Visual QA Checklist

## Automated pass

- Confirm both PDF engines agree on page count.
- Confirm every page renders to PNG.
- Review reported blank pages, out-of-bounds blocks, and headings near a page bottom.
- Confirm page dimensions and orientation are consistent with the intended format.
- Confirm extracted text is present and searchable.

## Contact-sheet pass

- Scan page density and whitespace rhythm across the whole document.
- Spot pages with a single stranded line, heading, table row, or caption.
- Check major sections begin consistently.
- Check headers, chapter labels, and page numbers remain aligned.
- Look for sudden font substitutions, black rectangles, missing glyphs, or unexpected blank areas.

## Full-size pass

Inspect at least the first page, last page, all suspicious pages, and both sides of every complex page transition.

- Verify body text, small table text, code, notes, and footnotes remain legible.
- Verify headings stay with following content.
- Verify paragraphs do not leave one line alone at a page edge.
- Verify table headers repeat, rows do not split, and cells do not clip.
- Verify short code blocks stay together and long code blocks split between complete lines.
- Verify figures are sharp, proportional, centered, and attached to captions.
- Verify links and footnote references are visually distinct but print well in grayscale.
- Verify CJK punctuation, bold weights, and Latin/CJK baselines.
- Verify the final page does not look accidentally sparse because a previous block was made unbreakable.

## Content pass

- Compare major headings and tables against the Markdown source.
- Check that a table of contents, if present, matches the visible hierarchy.
- Check that math, diagrams, and raw HTML received their intended static representation.
- Check for debug text, local absolute paths, unresolved placeholders, and duplicated titles.
- Open the final PDF once more after moving or renaming it to confirm relative assets are already embedded.
