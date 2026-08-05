#!/usr/bin/env python3
"""Render a PDF to page PNGs, build a contact sheet, and report pagination risks."""

from __future__ import annotations

import argparse
import json
import statistics
from pathlib import Path


def analyze_page(page, page_number: int) -> dict:
    rect = page.rect
    blocks = page.get_text("dict").get("blocks", [])
    text_blocks = []
    image_blocks = 0
    font_sizes = []
    out_of_bounds = []

    for block in blocks:
        bbox = block.get("bbox", (0, 0, 0, 0))
        if bbox[0] < -1 or bbox[1] < -1 or bbox[2] > rect.width + 1 or bbox[3] > rect.height + 1:
            out_of_bounds.append([round(value, 2) for value in bbox])
        if block.get("type") == 1:
            image_blocks += 1
            continue
        lines = block.get("lines", [])
        block_text = "".join(
            span.get("text", "")
            for line in lines
            for span in line.get("spans", [])
        ).strip()
        if block_text:
            text_blocks.append({"text": block_text, "bbox": bbox, "lines": lines})
        for line in lines:
            for span in line.get("spans", []):
                if span.get("text", "").strip():
                    font_sizes.append(float(span.get("size", 0)))

    text = page.get_text("text").strip()
    median_size = statistics.median(font_sizes) if font_sizes else 0
    stranded_heading = False
    if text_blocks and median_size:
        last = max(text_blocks, key=lambda item: item["bbox"][3])
        last_sizes = [
            float(span.get("size", 0))
            for line in last["lines"]
            for span in line.get("spans", [])
            if span.get("text", "").strip()
        ]
        last_bottom = last["bbox"][3]
        stranded_heading = bool(
            last_sizes
            and max(last_sizes) >= median_size * 1.22
            and len(last["text"]) <= 100
            and last_bottom >= rect.height * 0.78
        )

    warnings = []
    if len(text) < 12 and image_blocks == 0:
        warnings.append("page appears blank")
    if out_of_bounds:
        warnings.append("content block extends outside page bounds")
    if stranded_heading:
        warnings.append("possible heading stranded near page bottom")

    return {
        "page": page_number,
        "width_pt": round(rect.width, 2),
        "height_pt": round(rect.height, 2),
        "characters": len(text),
        "image_blocks": image_blocks,
        "out_of_bounds": out_of_bounds,
        "warnings": warnings,
    }


def build_contact_sheet(images: list[Path], destination: Path, columns: int, thumb_width: int) -> None:
    from PIL import Image, ImageDraw

    opened = [Image.open(path).convert("RGB") for path in images]
    thumbs = []
    label_height = 34
    for index, source in enumerate(opened, start=1):
        height = max(1, round(source.height * thumb_width / source.width))
        thumb = source.resize((thumb_width, height), Image.Resampling.LANCZOS)
        tile = Image.new("RGB", (thumb_width + 20, height + label_height + 10), "#d9dde3")
        tile.paste(thumb, (10, label_height))
        ImageDraw.Draw(tile).text((10, 9), f"Page {index}", fill="#111827")
        thumbs.append(tile)
    rows = (len(thumbs) + columns - 1) // columns
    cell_width = max(tile.width for tile in thumbs)
    cell_height = max(tile.height for tile in thumbs)
    sheet = Image.new("RGB", (cell_width * columns, cell_height * rows), "#b8bec8")
    for index, tile in enumerate(thumbs):
        x = (index % columns) * cell_width
        y = (index // columns) * cell_height
        sheet.paste(tile, (x, y))
    destination.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(destination, quality=92)


def inspect(args: argparse.Namespace) -> None:
    try:
        import fitz
        from pypdf import PdfReader
    except ImportError as exc:
        raise SystemExit(f"error: missing dependency {exc.name!r}; install scripts/requirements.txt")

    source = args.input.resolve()
    if not source.is_file():
        raise SystemExit(f"error: PDF does not exist: {source}")
    output_dir = args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    document = fitz.open(source)
    if document.page_count == 0:
        raise SystemExit("error: PDF has no pages")
    reports = []
    image_paths = []
    scale = args.dpi / 72
    matrix = fitz.Matrix(scale, scale)
    for index, page in enumerate(document, start=1):
        reports.append(analyze_page(page, index))
        pixmap = page.get_pixmap(matrix=matrix, alpha=False)
        image_path = output_dir / f"page-{index:03d}.png"
        pixmap.save(image_path)
        image_paths.append(image_path)

    # Parse once with a second engine to catch malformed cross-reference tables.
    reader = PdfReader(str(source))
    if len(reader.pages) != document.page_count:
        raise SystemExit("error: PDF engines disagree about page count")

    contact_sheet = output_dir / "contact-sheet.png"
    build_contact_sheet(image_paths, contact_sheet, args.columns, args.thumb_width)
    warnings = [
        {"page": report["page"], "message": warning}
        for report in reports
        for warning in report["warnings"]
    ]
    payload = {
        "pdf": str(source),
        "page_count": document.page_count,
        "contact_sheet": str(contact_sheet),
        "pages": reports,
        "warnings": warnings,
    }
    report_path = output_dir / "report.json"
    report_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Pages: {document.page_count}")
    print(f"Contact sheet: {contact_sheet}")
    print(f"Report: {report_path}")
    if warnings:
        for warning in warnings:
            print(f"warning: page {warning['page']}: {warning['message']}")
        if args.fail_on_warning:
            raise SystemExit(2)
    else:
        print("Automated pagination checks: clean")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--output-dir", type=Path, default=Path("tmp/pdfs/review"))
    parser.add_argument("--dpi", type=int, default=144)
    parser.add_argument("--columns", type=int, default=4)
    parser.add_argument("--thumb-width", type=int, default=320)
    parser.add_argument("--fail-on-warning", action="store_true")
    return parser


if __name__ == "__main__":
    inspect(build_parser().parse_args())
