#!/usr/bin/env python3
"""Render UTF-8 Markdown to a pagination-aware PDF with WeasyPrint."""

from __future__ import annotations

import argparse
import base64
import html
import io
import re
import sys
from pathlib import Path
from typing import Match
from urllib.parse import unquote, urlsplit
from urllib.request import Request, urlopen


FRONTMATTER_RE = re.compile(r"\A---[ \t]*\n(?P<body>.*?)\n---[ \t]*(?:\n|\Z)", re.DOTALL)
HEADING_RE = re.compile(r"^#\s+(.+?)\s*#*\s*$", re.MULTILINE)
PAGEBREAK_RE = re.compile(r"<!--[ \t]*(?:pagebreak|page-break)[ \t]*-->", re.IGNORECASE)
MERMAID_RE = re.compile(r"^```(?:mermaid|plantuml|graphviz)\b", re.MULTILINE | re.IGNORECASE)
REMOTE_IMAGE_RE = re.compile(r"!\[[^]]*]\((?:https?:)?//", re.IGNORECASE)
MARKDOWN_IMAGE_RE = re.compile(r"!\[[^]]*]\((?P<target><[^>]+>|[^\s)]+)", re.IGNORECASE)
HTML_IMAGE_RE = re.compile(r'<img\b[^>]*\bsrc=["\'](?P<target>.*?)["\']', re.IGNORECASE)
MAX_REMOTE_IMAGE_BYTES = 25 * 1024 * 1024

THEMES = {
    "editorial": "通用长文与文章；衬线正文、克制的蓝色层级",
    "academic": "论文、研究、注释密集内容；稳重且强调阅读连续性",
    "report": "年度报告、商业与数据报告；无衬线、清晰、企业感",
    "minimal": "短文、备忘录与简历；高留白、低装饰",
    "modern": "产品方案、提案与概览；鲜明色块和现代层级",
    "elegant": "散文、文化与文学内容；精致衬线与酒红色点缀",
    "technical": "开发文档、API 与代码教程；代码优先、高对比",
    "handbook": "手册、操作指南与清单；绿色导航与强步骤感",
    "magazine": "图片丰富的故事、旅行与品牌内容；大标题、图文节奏",
    "study": "讲义、复习资料与课程笔记；友好高亮、便于扫读",
    "compact": "超长或表格密集资料；在可读前提下提高信息密度",
    "monochrome": "合同、政策与正式材料；纯黑灰、适合复印归档",
}


def fail(message: str) -> "NoReturn":
    raise SystemExit(f"error: {message}")


def parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    """Parse the small scalar frontmatter subset used by this renderer."""
    match = FRONTMATTER_RE.match(text)
    if not match:
        return {}, text
    metadata: dict[str, str] = {}
    for raw_line in match.group("body").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        key, value = line.split(":", 1)
        key = key.strip().lower()
        value = value.strip()
        if value[:1] in {'"', "'"} and value[-1:] == value[:1]:
            value = value[1:-1]
        if key in {"title", "subtitle", "author", "date", "lang", "theme"}:
            metadata[key] = value
    return metadata, text[match.end() :]


def image_targets(body: str) -> list[str]:
    targets = [match.group("target") for match in MARKDOWN_IMAGE_RE.finditer(body)]
    targets.extend(match.group("target") for match in HTML_IMAGE_RE.finditer(body))
    return targets


def is_remote_image(target: str) -> bool:
    cleaned = html.unescape(target.strip("<>"))
    return cleaned.startswith("//") or urlsplit(cleaned).scheme in {"http", "https"}


def freeze_remote_images(body: str) -> tuple[str, list[str]]:
    """Download remote images and replace their URLs with self-contained data URIs."""
    replacements: dict[str, str] = {}
    notes: list[str] = []
    for raw_target in dict.fromkeys(image_targets(body)):
        target = html.unescape(raw_target.strip("<>"))
        if not is_remote_image(target):
            continue
        if target.startswith("//"):
            target = "https:" + target
        request = Request(target, headers={"User-Agent": "markdown-pdf-skill/1.0"})
        try:
            with urlopen(request, timeout=30) as response:
                mime = response.headers.get_content_type().lower()
                declared = response.headers.get("Content-Length")
                if declared and int(declared) > MAX_REMOTE_IMAGE_BYTES:
                    fail(f"remote image exceeds 25 MB limit: {target}")
                payload = response.read(MAX_REMOTE_IMAGE_BYTES + 1)
                final_url = response.geturl()
        except Exception as exc:
            fail(f"cannot download remote image {target!r}: {exc}")
        if len(payload) > MAX_REMOTE_IMAGE_BYTES:
            fail(f"remote image exceeds 25 MB limit: {target}")
        if not mime.startswith("image/"):
            fail(f"remote resource is not an image ({mime}): {target}")
        encoded = base64.b64encode(payload).decode("ascii")
        replacements[raw_target] = f"data:{mime};base64,{encoded}"
        redirect_note = f" -> {final_url}" if final_url != target else ""
        notes.append(f"embedded {target}{redirect_note} ({len(payload)} bytes, {mime})")

    def replace_target(match: Match[str]) -> str:
        raw_target = match.group("target")
        replacement = replacements.get(raw_target)
        if not replacement:
            return match.group(0)
        if raw_target.startswith("<") and raw_target.endswith(">"):
            replacement = f"<{replacement}>"
        start, end = match.span("target")
        full_start = match.start()
        relative_start = start - full_start
        relative_end = end - full_start
        whole = match.group(0)
        return whole[:relative_start] + replacement + whole[relative_end:]

    body = MARKDOWN_IMAGE_RE.sub(replace_target, body)
    body = HTML_IMAGE_RE.sub(replace_target, body)
    return body, notes


def choose_theme(body: str, metadata: dict[str, str], requested: str) -> tuple[str, str]:
    if requested != "auto":
        return requested, "用户显式指定"
    frontmatter_theme = metadata.get("theme", "").lower()
    if frontmatter_theme and frontmatter_theme != "auto":
        if frontmatter_theme not in THEMES:
            fail(f"unknown frontmatter theme {frontmatter_theme!r}; use --list-themes")
        return frontmatter_theme, "Markdown frontmatter 指定"

    lowered = body.lower()
    title = metadata.get("title", "").lower()
    signal = f"{title}\n{lowered[:8000]}"
    characters = len(re.sub(r"\s+", "", body))
    code_blocks = len(re.findall(r"^```", body, re.MULTILINE)) // 2
    table_rows = len(re.findall(r"^\|.*\|\s*$", body, re.MULTILINE))
    image_count = len(image_targets(body))
    list_items = len(re.findall(r"^\s*(?:[-+*]|\d+[.)])\s+", body, re.MULTILINE))
    heading_count = len(re.findall(r"^#{1,6}\s+", body, re.MULTILINE))

    def contains(*terms: str) -> bool:
        return any(term in signal for term in terms)

    if contains("合同", "协议", "法律", "法规", "政策", "contract", "agreement", "legal"):
        return "monochrome", "检测到合同、政策或法律语义"
    if contains("api", "sdk", "开发文档", "programming", "developer documentation"):
        return "technical", "检测到较多代码或技术文档语义"
    if contains("论文", "研究", "摘要", "参考文献", "thesis", "research", "bibliography") or "[^" in body:
        return "academic", "检测到研究、论文或脚注结构"
    if contains("复习", "考点", "课程", "讲义", "练习", "学习", "study", "lesson"):
        return "study", "检测到教学或学习资料语义"
    if code_blocks >= 3:
        return "technical", "检测到较多代码块且没有更强的内容语义"
    if contains("年度报告", "分析报告", "财务", "经营", "report", "quarterly", "annual"):
        return "report", "检测到报告或数据分析语义"
    if contains("手册", "指南", "步骤", "操作", "教程", "handbook", "guide", "manual") or list_items >= 35:
        return "handbook", "检测到手册、教程或高密度列表"
    if (image_count >= 3 or (image_count >= 2 and contains("图片", "照片", "摄影", "photo", "gallery"))) and characters < 18000:
        return "magazine", "检测到图片丰富的中短内容"
    if contains("散文", "诗歌", "文学", "文化", "essay", "poetry", "literature"):
        return "elegant", "检测到文学或文化内容"
    if contains("产品", "提案", "方案", "发布", "product", "proposal", "launch"):
        return "modern", "检测到产品方案或提案语义"
    if characters >= 24000 or table_rows >= 100:
        return "compact", "检测到超长或表格密集内容"
    if characters <= 3500 and heading_count <= 5:
        return "minimal", "检测到短篇且结构简洁"
    return "editorial", "通用长文回退"


def convert_math(text: str) -> str:
    try:
        import matplotlib
        from matplotlib.mathtext import math_to_image
    except ImportError:
        fail("--math requires matplotlib; install scripts/requirements.txt")

    matplotlib.rcParams["svg.fonttype"] = "path"

    def image(source: str, class_name: str) -> str:
        buffer = io.BytesIO()
        try:
            math_to_image(
                f"${source}$",
                buffer,
                format="svg",
                dpi=180,
                color="#172033",
            )
        except Exception as exc:
            fail(f"cannot render math {source!r}: {exc}")
        encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
        alt = html.escape(source, quote=True)
        return (
            f'<img class="{class_name}" '
            f'src="data:image/svg+xml;base64,{encoded}" alt="{alt}">'
        )

    def block(match: Match[str]) -> str:
        source = match.group(1).strip()
        return f'\n<div class="math-block">{image(source, "math-display-image")}</div>\n'

    text = re.sub(r"(?ms)^\$\$[ \t]*\n?(.*?)\n?[ \t]*\$\$[ \t]*$", block, text)

    def inline(match: Match[str]) -> str:
        return image(match.group(1), "math-inline-image")

    return re.sub(r"(?<!\\)\$(?!\s|\$)([^\n$]+?)(?<!\s)\$(?!\$)", inline, text)


def add_class(opening_tag: str, class_name: str) -> str:
    class_match = re.search(r'\bclass=(?P<quote>["\'])(?P<value>.*?)(?P=quote)', opening_tag)
    if class_match:
        value = f"{class_match.group('value')} {class_name}"
        start, end = class_match.span("value")
        return opening_tag[:start] + value + opening_tag[end:]
    return opening_tag[:-1] + f' class="{class_name}">'


def preflight_warnings(body: str, source_dir: Path, warn_remote: bool = True) -> list[str]:
    warnings: list[str] = []
    if MERMAID_RE.search(body):
        warnings.append("diagram fence detected; pre-render Mermaid/PlantUML/Graphviz to SVG or PNG")
    if warn_remote and (REMOTE_IMAGE_RE.search(body) or re.search(
        r'<img\b[^>]*\bsrc=["\'](?:https?:)?//', body, re.IGNORECASE
    )):
        warnings.append("remote image left live; rendering depends on network availability")
    if re.search(r"<script\b", body, re.IGNORECASE):
        warnings.append("script element detected; replace JavaScript output with a static print asset")

    targets = image_targets(body)
    missing: set[str] = set()
    for raw_target in targets:
        target = html.unescape(raw_target.strip("<>"))
        parsed = urlsplit(target)
        if parsed.scheme or target.startswith(("//", "#")):
            continue
        local = Path(unquote(parsed.path))
        candidate = local if local.is_absolute() else source_dir / local
        if not candidate.is_file():
            missing.add(target)
    for target in sorted(missing):
        warnings.append(f"local image does not exist: {target}")

    previous_level = 0
    for match in re.finditer(r"^(?P<marks>#{1,6})\s+\S", body, re.MULTILINE):
        level = len(match.group("marks"))
        if previous_level and level > previous_level + 1:
            warnings.append(f"heading level jumps from H{previous_level} to H{level}")
        previous_level = level
    return warnings


def annotate_blocks(rendered: str) -> str:
    """Classify generated blocks so CSS can avoid or permit page splitting."""
    def classify_pre(match: Match[str]) -> str:
        opening, content = match.group(1), match.group(2)
        plain = re.sub(r"<[^>]+>", "", content)
        lines = html.unescape(plain).count("\n") + 1
        kind = "split-block" if lines > 24 else "keep-block"
        return f"{add_class(opening, kind)}{content}</pre>"

    rendered = re.sub(r"(<pre(?:\s[^>]*)?>)(.*?)</pre>", classify_pre, rendered, flags=re.DOTALL)

    def classify_table(match: Match[str]) -> str:
        opening, content = match.group(1), match.group(2)
        rows = len(re.findall(r"<tr\b", content))
        first_row = re.search(r"<tr\b.*?</tr>", content, flags=re.DOTALL)
        columns = len(re.findall(r"<(?:th|td)\b", first_row.group(0))) if first_row else 0
        classes = ["long-table" if rows > 12 else "short-table"]
        if columns >= 7:
            classes.append("ultra-wide-table")
        elif columns >= 5:
            classes.append("wide-table")
        return f"{add_class(opening, ' '.join(classes))}{content}</table>"

    rendered = re.sub(r"(<table(?:\s[^>]*)?>)(.*?)</table>", classify_table, rendered, flags=re.DOTALL)

    def make_figure(match: Match[str]) -> str:
        image_tag = match.group(1)
        alt_match = re.search(r'\balt=(?P<quote>["\'])(?P<alt>.*?)(?P=quote)', image_tag)
        alt = html.unescape(alt_match.group("alt")) if alt_match else ""
        caption = f"<figcaption>{html.escape(alt)}</figcaption>" if alt else ""
        return f"<figure>{image_tag}{caption}</figure>"

    rendered = re.sub(r"<p>\s*(<img\b[^>]*>)\s*</p>", make_figure, rendered, flags=re.DOTALL)
    rendered = re.sub(
        r"(<(?P<figure_heading>h[2-4])(?:\s[^>]*)?>.*?</(?P=figure_heading)>"
        r"\s*(?:<p>.*?</p>\s*)?<figure>.*?</figure>)",
        r'<section class="figure-section">\1</section>',
        rendered,
        flags=re.DOTALL,
    )
    rendered = re.sub(r"<details(?![^>]*\bopen\b)", "<details open", rendered)
    return rendered


def build_cover(metadata: dict[str, str]) -> str:
    if not any(metadata.get(key) for key in ("subtitle", "author", "date")):
        return ""
    title = html.escape(metadata.get("title", ""))
    subtitle = html.escape(metadata.get("subtitle", ""))
    author = html.escape(metadata.get("author", ""))
    date = html.escape(metadata.get("date", ""))
    parts = ['<section class="title-block">']
    if title:
        parts.append(f'<div class="document-title">{title}</div>')
    if subtitle:
        parts.append(f'<div class="document-subtitle">{subtitle}</div>')
    if author:
        parts.append(f'<div class="document-author">{author}</div>')
    if date:
        parts.append(f'<div class="document-date">{date}</div>')
    parts.append("</section>")
    return "\n".join(parts)


def insert_toc(body: str) -> str:
    """Place an automatic TOC after the document title instead of before it."""
    heading = HEADING_RE.search(body)
    if not heading:
        return "[TOC]\n\n" + body
    return body[: heading.end()] + "\n\n[TOC]" + body[heading.end() :]


def render(args: argparse.Namespace) -> None:
    if args.list_themes:
        print("auto: 根据 Markdown 内容自动选择")
        for name, description in THEMES.items():
            print(f"{name}: {description}")
        return
    if args.input is None:
        fail("input is required unless --list-themes is used")
    if args.toc is None:
        fail("choose --toc or --no-toc after asking the user whether a table of contents is needed")
    try:
        import markdown
        from weasyprint import CSS, HTML
    except ImportError as exc:
        fail(f"missing Python dependency {exc.name!r}; install scripts/requirements.txt")

    source = args.input.resolve()
    if not source.is_file():
        fail(f"input does not exist: {source}")
    output = args.output.resolve() if args.output else source.with_suffix(".pdf")
    if output == source:
        fail("output must differ from input")

    text = source.read_text(encoding="utf-8-sig")
    metadata, body = parse_frontmatter(text)
    heading = HEADING_RE.search(body)
    title = metadata.get("title") or (heading.group(1) if heading else source.stem)
    lang = metadata.get("lang") or args.lang
    cover = build_cover(metadata)
    theme, theme_reason = choose_theme(body, metadata, args.theme)

    # A frontmatter cover already prints the title. Remove an identical first H1
    # so long-form sources do not show the same title twice.
    if cover and heading and html.unescape(heading.group(1)).strip() == title.strip():
        body = body[: heading.start()] + body[heading.end() :].lstrip("\n")

    remote_notes: list[str] = []
    remote_targets = [target for target in image_targets(body) if is_remote_image(target)]
    if remote_targets and args.remote_images == "error":
        fail("remote image detected while --remote-images=error")
    if remote_targets and args.remote_images == "freeze":
        body, remote_notes = freeze_remote_images(body)
    warnings = preflight_warnings(
        body,
        source.parent,
        warn_remote=args.remote_images == "allow",
    )

    body = PAGEBREAK_RE.sub('\n<div class="page-break" aria-hidden="true"></div>\n', body)
    if args.math:
        body = convert_math(body)
    if args.toc and "[TOC]" not in body:
        body = "[TOC]\n\n" + body if cover else insert_toc(body)
    elif not args.toc:
        body = re.sub(r"(?mi)^\s*\[TOC\]\s*$", "", body)

    extensions = [
        "abbr",
        "attr_list",
        "def_list",
        "fenced_code",
        "footnotes",
        "md_in_html",
        "sane_lists",
        "tables",
        "toc",
    ]
    extension_configs = {
        "toc": {"permalink": False, "toc_depth": "1-3", "title": args.toc_title},
        "footnotes": {"UNIQUE_IDS": True},
    }
    if not args.no_highlight:
        extensions.append("codehilite")
        extension_configs["codehilite"] = {
            "css_class": "codehilite",
            "guess_lang": False,
            "linenums": False,
            "use_pygments": True,
        }

    converter = markdown.Markdown(
        extensions=extensions,
        extension_configs=extension_configs,
        output_format="html5",
    )
    rendered = annotate_blocks(converter.convert(body))
    running_title = html.escape(title)
    document = f"""<!doctype html>
<html lang="{html.escape(lang)}">
<head>
  <meta charset="utf-8">
  <meta name="generator" content="markdown-pdf-skill">
  <title>{running_title}</title>
</head>
<body class="theme-{theme}">
  <div class="running-title" aria-hidden="true">{running_title}</div>
  {cover}
  <main>{rendered}</main>
</body>
</html>
"""

    skill_dir = Path(__file__).resolve().parent.parent
    stylesheet_path = skill_dir / "assets" / "print.css"
    css_text = stylesheet_path.read_text(encoding="utf-8")
    css_text = css_text.replace("__PAGE_SIZE__", args.page_size)
    css_text = css_text.replace("__ORIENTATION__", args.orientation)
    if args.no_header:
        css_text += "\n@page { @top-left { content: none } @top-right { content: none } }\n"
    if args.no_footer:
        css_text += "\n@page { @bottom-center { content: none } }\n"
    for custom_css in args.css:
        css_text += "\n" + custom_css.resolve().read_text(encoding="utf-8")

    output.parent.mkdir(parents=True, exist_ok=True)
    if args.html_output:
        args.html_output.resolve().parent.mkdir(parents=True, exist_ok=True)
        args.html_output.resolve().write_text(document, encoding="utf-8")

    HTML(string=document, base_url=str(source.parent)).write_pdf(
        str(output),
        stylesheets=[CSS(string=css_text, base_url=str(skill_dir))],
        presentational_hints=True,
    )
    if not output.exists() or output.stat().st_size < 1000:
        fail(f"renderer did not create a valid-looking PDF: {output}")

    print(f"PDF: {output}")
    print(f"Theme: {theme} ({theme_reason})")
    for note in remote_notes:
        print(f"Image: {note}")
    for warning in warnings:
        print(f"warning: {warning}", file=sys.stderr)
    if warnings and args.strict:
        raise SystemExit(2)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="?", type=Path, help="UTF-8 Markdown source")
    parser.add_argument("-o", "--output", type=Path, help="output PDF (default: beside source)")
    parser.add_argument("--page-size", choices=("A4", "A5", "Letter", "Legal"), default="A4")
    parser.add_argument("--orientation", choices=("portrait", "landscape"), default="portrait")
    parser.add_argument("--theme", choices=("auto", *THEMES), default="auto")
    parser.add_argument("--list-themes", action="store_true", help="list theme names and exit")
    parser.add_argument("--lang", default="zh-CN", help="HTML language when frontmatter omits lang")
    toc_group = parser.add_mutually_exclusive_group()
    toc_group.add_argument("--toc", dest="toc", action="store_true", help="confirm inclusion of a TOC")
    toc_group.add_argument("--no-toc", dest="toc", action="store_false", help="confirm omission of a TOC")
    parser.set_defaults(toc=None)
    parser.add_argument("--toc-title", default="目录")
    parser.add_argument("--math", action="store_true", help="render dollar-delimited TeX as vector SVG")
    parser.add_argument("--no-highlight", action="store_true", help="disable Pygments highlighting")
    parser.add_argument("--no-header", action="store_true")
    parser.add_argument("--no-footer", action="store_true")
    parser.add_argument("--css", action="append", default=[], type=Path, help="append a CSS override")
    parser.add_argument("--html-output", type=Path, help="save intermediate HTML for diagnosis")
    parser.add_argument("--strict", action="store_true", help="return status 2 for portability warnings")
    parser.add_argument(
        "--remote-images",
        choices=("freeze", "allow", "error"),
        default="freeze",
        help="embed remote images, leave them live, or reject them",
    )
    return parser


if __name__ == "__main__":
    render(build_parser().parse_args())
