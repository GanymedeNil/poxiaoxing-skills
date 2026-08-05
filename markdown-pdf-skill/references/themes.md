# Style Themes

## Contents

- Selection rules
- Available themes
- User choice
- Customization boundaries

## Selection rules

Honor a theme named by the user. Otherwise use `--theme auto`. The automatic selector uses document structure and semantic signals, then prints both the selected theme and its reason.

Use these priorities:

1. Choose `monochrome` for contracts, policies, laws, and archival material.
2. Choose `technical` for code-heavy documents, APIs, SDKs, and developer tutorials.
3. Choose `academic` for research, theses, bibliographies, and footnote-heavy content.
4. Choose `study` for courses, exam preparation, lecture notes, and exercises.
5. Choose `report` for annual, financial, operational, and analytical reports.
6. Choose `handbook` for manuals, procedures, checklists, and list-heavy guides.
7. Choose `magazine` for image-rich short or medium stories.
8. Choose `elegant` for literature, essays, culture, and ceremonial content.
9. Choose `modern` for product plans, proposals, launches, and overviews.
10. Choose `compact` for very long or table-dense material without stronger semantic signals.
11. Choose `minimal` for short, simple documents.
12. Fall back to `editorial` for general long-form content.

Do not use theme selection to change the user's content, heading hierarchy, page size, or requested brand colors.

## Available themes

| Theme | Best for | Visual direction | Avoid when |
|---|---|---|---|
| `editorial` | Articles, white papers, general long-form | Serif body, restrained blue hierarchy | A strict corporate identity is required |
| `academic` | Papers, research, citations | Formal serif rhythm, conservative navy | The document is primarily visual marketing |
| `report` | Business and data reports | Sans serif, teal accents, crisp tables | Literary or ceremonial prose |
| `minimal` | Memos, CVs, short notes | High whitespace, almost no decoration | Dense tables or very long manuals |
| `modern` | Product plans and proposals | Purple accent, bold structural markers | Legal or archival documents |
| `elegant` | Essays, culture, literature | Refined serif, burgundy accents | Code-heavy technical content |
| `technical` | APIs, code tutorials, engineering docs | High contrast, code-first styling | Image-led storytelling |
| `handbook` | Manuals, procedures, checklists | Green navigation, strong step hierarchy | Formal academic publishing |
| `magazine` | Travel, brand stories, photo essays | Large titles, strong figure rhythm | Long table-heavy reference material |
| `study` | Courses, exam notes, handouts | Friendly blue, highlighted sections | Contracts or formal policies |
| `compact` | Very long or table-dense documents | Reduced but readable spacing and type | Short documents that benefit from whitespace |
| `monochrome` | Contracts, policies, archives | Pure black and gray, photocopy-safe | Brand-forward or image-rich material |

List themes from the command line:

```bash
python3 scripts/export_markdown_pdf.py --list-themes
```

Select one explicitly:

```bash
python3 scripts/export_markdown_pdf.py report.md -o report.pdf --toc --theme report
```

## User choice

When the user asks to see styles, present a short list tailored to the document rather than dumping all themes. Offer the three best candidates with one-sentence tradeoffs, then mention that more are available. Always honor the final user selection.

Ask about the table of contents separately and before theme selection. A theme recommendation must not imply a TOC choice.

## Customization boundaries

- Add document-specific CSS through `--css` after selecting the nearest base theme.
- Keep overrides narrow: colors, local spacing, one title treatment, or a specific table width.
- Do not duplicate a full theme in a custom stylesheet.
- Preserve minimum readable sizes and all pagination safeguards.
- Re-run page rendering and contact-sheet QA after every theme or override change.
