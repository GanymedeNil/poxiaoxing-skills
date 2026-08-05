# Markdown Input Support

## Contents

- Supported directly
- Frontmatter
- Manual layout controls
- Conditional handling
- Preflight checks

## Supported directly

The bundled exporter enables Python-Markdown support for:

- ATX headings and heading anchors
- paragraphs, emphasis, strong text, links, and horizontal rules
- ordered, unordered, and nested lists
- blockquotes
- fenced code blocks and optional syntax highlighting
- pipe tables
- footnotes and backlinks
- definition lists and abbreviations
- raw HTML
- attribute lists
- Markdown nested inside HTML carrying `markdown="1"`
- a generated table of contents through `[TOC]` or `--toc`
- inline and display TeX rendered to embedded vector SVG through `--math`

Relative image paths resolve from the source Markdown directory. Standalone Markdown images become figures and use their alt text as captions. HTTP and HTTPS images are downloaded and embedded as data URIs by default, including redirected image endpoints.

## Frontmatter

Use a simple scalar YAML subset:

```yaml
---
title: 年度研究报告
subtitle: 方法、发现与建议
author: Research Team
date: 2026-08-05
lang: zh-CN
theme: report
---
```

The parser intentionally reads only `title`, `subtitle`, `author`, `date`, `lang`, and `theme`. Set `theme` to a name returned by `--list-themes`, or omit it to allow automatic selection. Keep values on one line. Complex YAML objects remain source content concerns and should be processed before export.

## Manual layout controls

Force a page boundary:

```markdown
<!-- pagebreak -->
```

Keep a short unit together:

```html
<div class="keep-together" markdown="1">

### Important result

This explanation must stay with the small table below.

| Metric | Value |
|---|---:|
| Accuracy | 94% |

</div>
```

Keep a block near the content immediately before it:

```html
<div class="avoid-break-before" markdown="1">
Short supporting note.
</div>
```

Use these controls only after inspecting the rendered PDF.

## Conditional handling

### Task lists

Python-Markdown does not turn `[ ]` and `[x]` into interactive controls by default. Preserve them as printable text, or replace them with Unicode-safe checkbox images or explicit HTML inputs before export when the visual checkbox is required.

### Math

Pass `--math` to render dollar-delimited TeX as embedded vector SVG with Matplotlib MathText. Avoid ambiguous currency strings such as `$10 ... $20` in math-enabled documents. For LaTeX environments beyond MathText's supported subset, render the equation with a full TeX engine and use descriptive alt text.

### Mermaid, PlantUML, Graphviz, and JavaScript widgets

Pre-render diagrams to local SVG or PNG. WeasyPrint does not execute JavaScript. The exporter warns when it finds common diagram fences.

### Remote images

Use `--remote-images freeze` to download and embed remote assets so both the PDF and saved intermediate HTML remain reproducible and available offline. This is the default. The downloader follows redirects, accepts image MIME types only, limits each asset to 25 MB, and fails clearly on network or content errors.

Use a fixed Picsum seed for a repeatable compatibility check:

```markdown
![Remote image test](https://picsum.photos/seed/markdown-pdf/1200/675.jpg)
```

Use `--remote-images allow` only when the user accepts a network-dependent render; `--strict` treats the live remote dependency as a warning. Use `--remote-images error` for offline-only or security-sensitive workflows. Preserve license and attribution requirements in every mode.

### Raw HTML

Use print-safe semantic HTML. Open `<details>` elements are forced open so their contents appear. Avoid scripts, forms that require interaction, video, audio, canvas, and browser-only custom elements. Replace each with a static print representation.

### Very wide or very tall content

- Use `--orientation landscape` for genuinely wide material.
- Split matrices and comparison tables by related column groups.
- Crop excessive transparent margins from images.
- Break enormous code listings into explained excerpts or appendices.
- Never rely on horizontal scrolling in a PDF.

## Preflight checks

Before rendering, search for:

- missing local image files
- remote URLs and expiring signed URLs
- diagram fences
- raw HTML scripts or hidden details
- tables with seven or more columns
- code blocks over about 24 lines
- very long unbroken strings
- headings that skip levels
- empty headings or placeholder text
- ambiguous inline dollar signs when `--math` is enabled
