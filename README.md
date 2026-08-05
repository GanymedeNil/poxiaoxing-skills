# poxiaoxing-skills

这个仓库用于存放个人 Codex skills。每个技能都是自包含的目录，详细用法见各自目录下的文档。

## 技能列表

| 技能 | 功能简介 | 文档 |
| --- | --- | --- |
| `douyin-blogger-analysis` | 抖音博主分析工具。采集博主作品列表与视频评论、下载视频与图集、抽取视频截图，并可选用 AuralWise 转写字幕，输出到 `data/<频道名>/`。 | [README](douyin-blogger-analysis/README.md) · [SKILL.md](douyin-blogger-analysis/SKILL.md) |
| `markdown-pdf-skill` | Markdown 转 PDF 排版工具。内置 12 套风格模板与自动选型，支持中文字体、目录、页眉页脚、远程图片内嵌，并带有 PDF 逐页视觉检查脚本。 | [README](markdown-pdf-skill/README.md) · [SKILL.md](markdown-pdf-skill/SKILL.md) |

## 目录结构

```text
.
├── README.md
├── LICENSE
├── douyin-blogger-analysis/
└── markdown-pdf-skill/
```

## 安装到 Codex

把需要的技能目录复制或链接到 Codex 的 skills 目录即可，例如：

```bash
mkdir -p ~/.codex/skills
ln -s "$(pwd)/douyin-blogger-analysis" ~/.codex/skills/douyin-blogger-analysis
```

## 许可证

本仓库使用 Apache License 2.0，详见 `LICENSE`。
