# markdown-pdf-skill

把 Markdown 排版成可直接付印的 PDF。内置 12 套风格模板、自动选型、中文字体回退、目录与页眉页脚，并附带一个逐页视觉检查脚本——把分页当成设计的一部分，而不是导出后的附属品。

## 目录结构

```text
markdown-pdf-skill/
├── SKILL.md                          # Codex skill 入口说明
├── agents/openai.yaml                # 技能在 Codex 中的展示信息
├── assets/print.css                  # 基础打印样式与全部主题
├── scripts/export_markdown_pdf.py    # Markdown → PDF 渲染器
├── scripts/inspect_pdf.py            # PDF 逐页检查与联系表
├── scripts/requirements.txt          # 固定依赖版本
├── references/                       # 主题、分页、Markdown 支持、QA 清单
└── theme-demo/                       # 12 套主题的样张
```

## 技能能力

1. 渲染 UTF-8 Markdown 为 PDF，支持标题、表格、代码块、列表、引用、脚注、数学公式与原始 HTML。
2. 按文档结构与语义信号自动选择风格模板，并打印所选主题与理由；也可显式指定。
3. 图片处理：相对路径从 Markdown 所在目录解析；远程图片默认下载并内嵌，保证输出可复现。
4. 分页控制：标题不落单、表头跨页重复、表格行不断裂、图注跟随图片、孤行寡行控制。
5. 导出后用 `inspect_pdf.py` 渲染每一页为图片、生成联系表并输出检查报告，确认没有裁切、空白页与越界内容。

## 环境要求

- Python 3.12+
- WeasyPrint 的原生依赖（macOS 可用 `brew install pango libffi`）

建议用独立虚拟环境安装固定版本依赖：

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r scripts/requirements.txt
```

渲染器使用 Python-Markdown、WeasyPrint 与 Matplotlib 的矢量公式渲染；检查器使用 PyMuPDF、pypdf 与 Pillow。如果 WeasyPrint 因缺少原生库安装失败，按它打印的平台说明修复，不要换渲染引擎——不同引擎的分页结果不一致。

## 安装到 Codex

```bash
mkdir -p ~/.codex/skills
ln -s "$(pwd)/markdown-pdf-skill" ~/.codex/skills/markdown-pdf-skill
```

安装后在 Codex 中可以直接要求：

```text
使用 $markdown-pdf-skill 排版这份 Markdown；先询问我是否需要目录，再自动选择合适风格并逐页检查 PDF。
```

## 命令行使用

### 导出 PDF

```bash
python3 scripts/export_markdown_pdf.py INPUT.md -o OUTPUT.pdf --toc --theme auto
```

`--toc` / `--no-toc` 必须显式二选一，渲染器不接受省略。

常用参数：

| 参数 | 说明 |
| --- | --- |
| `--page-size A4\|A5\|Letter\|Legal` | 页面尺寸，默认 `A4` |
| `--orientation portrait\|landscape` | 纸张方向，默认 `portrait`；仅在确实很宽的表格时用横向 |
| `--theme auto\|<主题名>` | 风格模板，默认 `auto` |
| `--list-themes` | 列出全部主题后退出 |
| `--toc` / `--no-toc` | 是否生成目录（必选其一） |
| `--toc-title 目录` | 目录标题文案 |
| `--lang zh-CN` | frontmatter 未声明 `lang` 时的 HTML 语言 |
| `--math` | 把 `$...$` 的 TeX 渲染为矢量 SVG |
| `--no-highlight` | 关闭 Pygments 代码高亮 |
| `--no-header` / `--no-footer` | 去掉页眉 / 页脚 |
| `--remote-images freeze\|allow\|error` | 远程图片内嵌 / 保留在线 / 直接报错，默认 `freeze` |
| `--css custom.css` | 追加自定义样式，可重复传入 |
| `--html-output PATH` | 保存中间 HTML 用于排查选择器或资源问题 |
| `--strict` | 存在可移植性警告时以状态码 2 退出 |

支持的 YAML frontmatter 字段：`title`、`subtitle`、`author`、`date`、`lang`。

### 检查 PDF

```bash
python3 scripts/inspect_pdf.py OUTPUT.pdf --output-dir tmp/pdfs/review
```

输出目录中会生成：

- `page-001.png` … 每一页的位图
- `contact-sheet.png` 全部页面的联系表
- `report.json` 页面尺寸、空白页、越界文本/图片块等检查结果

常用参数：`--dpi 144`、`--columns 4`、`--thumb-width 320`、`--fail-on-warning`。

先看联系表，再对可疑页面看全分辨率图，逐页确认没有裁切、尴尬留白、标题落单、末行孤立、表格断行、表头未重复、图注分离、图片比例失真、代码折行、页码错误与中文字形缺失。

### 手动排版控制

- `<!-- pagebreak -->`：强制分页。
- `<div class="keep-together" markdown="1">...</div>`：禁止内部断页，只用于短块。
- `<div class="avoid-break-before" markdown="1">...</div>`：与上一块保持相邻。

## 风格模板

12 套模板，`--theme auto` 会按文档结构与语义信号自动挑选并打印理由。

| 主题 | 适合 | 视觉方向 | 不适合 |
| --- | --- | --- | --- |
| `editorial` | 文章、白皮书、通用长文 | 衬线正文，克制的蓝色层级 | 需要严格企业识别时 |
| `academic` | 论文、研究、引用 | 正式衬线节奏，保守的藏青 | 以视觉营销为主的文档 |
| `report` | 商业与数据报告 | 无衬线，青色点缀，清爽表格 | 文学或礼仪性文稿 |
| `minimal` | 备忘、简历、短笔记 | 大量留白，近乎无装饰 | 密集表格或超长手册 |
| `modern` | 产品规划与提案 | 紫色点缀，醒目的结构标记 | 法律或存档文档 |
| `elegant` | 随笔、文化、文学 | 精致衬线，酒红点缀 | 代码密集的技术内容 |
| `technical` | API、代码教程、工程文档 | 高对比，代码优先排版 | 图片主导的叙事 |
| `handbook` | 手册、流程、检查清单 | 绿色导航，强步骤层级 | 正式学术出版 |
| `magazine` | 游记、品牌故事、图片专题 | 大标题，强图文节奏 | 长表格参考资料 |
| `study` | 课程、考试笔记、讲义 | 友好的蓝色，高亮区块 | 合同或正式政策 |
| `compact` | 超长或表格密集的文档 | 收紧但仍可读的间距与字号 | 受益于留白的短文档 |
| `monochrome` | 合同、政策、档案 | 纯黑灰，复印安全 | 品牌导向或图片丰富的材料 |

自动选型优先级、自定义边界见 [references/themes.md](references/themes.md)。

### 样张

`theme-demo/` 下是每套主题的首页样张：

| | | |
|:--:|:--:|:--:|
| <img src="theme-demo/editorial.webp" width="240"><br>`editorial` | <img src="theme-demo/academic.webp" width="240"><br>`academic` | <img src="theme-demo/report.webp" width="240"><br>`report` |
| <img src="theme-demo/minimal.webp" width="240"><br>`minimal` | <img src="theme-demo/modern.webp" width="240"><br>`modern` | <img src="theme-demo/elegant.webp" width="240"><br>`elegant` |
| <img src="theme-demo/technical.webp" width="240"><br>`technical` | <img src="theme-demo/handbook.webp" width="240"><br>`handbook` | <img src="theme-demo/magazine.webp" width="240"><br>`magazine` |
| <img src="theme-demo/study.webp" width="240"><br>`study` | <img src="theme-demo/compact.webp" width="240"><br>`compact` | <img src="theme-demo/monochrome.webp" width="240"><br>`monochrome` |

## 交付标准

交付前需要全部满足：

- 导出过程没有缺失资源或不支持特性的警告。
- 检查报告显示页面尺寸符合预期，无空白页、无越界文本或图片块、无页底落单标题。
- 联系表覆盖全部页面；全分辨率复核覆盖首页、末页、每处表格或代码块的跨页位置，以及所有被标记为可疑的页面。
- 提取文本非空，主要标题顺序正确。
- 成品中没有占位符、调试路径、工具标记或误留的中间内容。

逐项清单见 [references/qa-checklist.md](references/qa-checklist.md)。

## 注意事项

- 目录是必须先问清楚的选项，不要根据文档长度替用户决定。
- 先改文档结构，再改 CSS；优先用局部类或分页标记，而不是全局缩小字号。
- 表格过宽时先考虑换横向或重构表格，不要靠压缩正文字号救场。
- 自定义样式通过 `--css` 追加，保持窄范围覆盖，不要在自定义样式表里重写整套主题。
- 每次改动主题或样式后都要重新导出并重新检查。
- 中间产物放在 `tmp/pdfs/` 下，定稿后清理。
- 更多细节：[Markdown 支持](references/markdown-support.md)、[分页调优](references/pagination.md)。
