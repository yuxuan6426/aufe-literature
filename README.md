<p align="center">
  <img src="docs/assets/aufe-logo.jpg" alt="安徽财经大学校徽与中英文校名" width="420">
</p>

# 安财学术文献 Skill

面向安徽财经大学学生的独立 Codex Skill。从论文检索、授权下载到阅读、综述、开题和参考文献，在同一个本地工作区保留原文与证据。

## 核心功能

- **安财 WebVPN 与公开检索** · 用 ChatGPT Chrome 扩展复用安财登录会话，经图书馆入口查找并下载授权单篇 PDF。也支持从 DOI、出版商和开放仓储查找公开全文。
- **可编辑的 Markdown 阅读包** · 默认在本地解析 PDF，支持扫描页 OCR。公式保留为 LaTeX，普通表格保留为 Markdown，合并单元格用内嵌 HTML。只有插图单独存为图片，各资源以相对路径引用。
- **火山引擎 Agent Plan** · 可对允许传云的整篇论文或指定疑难页调用识图模型，生成同样结构的阅读包，并保留逐页断点和调用回执。
- **综述、开题与标准参考文献** · 主要论点可回查 PDF 原页或公开摘要。支持逐条题录核验、正文引文和文末书目，未指定中文体例时可用 GB/T 7714—2025 顺序编码制。

## 启动

将 `skill/` 以 `aufe-literature` 为目录名安装到 Codex 用户 Skills 目录。Windows 默认工作区为 `D:/SkillWorkspaces/aufe-literature`。在其他位置运行时设置 `AUFE_WORKSPACE`。本机已有兼容的 `paper-research` Python 可直接使用，也可以用 Python 3.12 创建 `runtime/.venv`，按 `requirements.txt` 安装依赖，再设置 `AUFE_PYTHON`。按需从 Docling 官方渠道准备布局、表格与公式模型。格式命令使用 Pandoc 3.9.0.2。

1. 在 Codex 新会话调用 `$aufe-literature`，并连接当前安财用户的 `@Chrome`。
2. 指定题名、DOI 或研究问题。Skill 执行检索，收录通过正常授权下载的 PDF，再运行解析。
3. 需要 Agent Plan 时，将 `.env.example` 复制为工作区的 `.env`，在本地填写专用 Key。对允许传云的论文显式选择云端解析。
4. 使用原页证据生成阅读报告、综述、开题草稿和标准引文。移动阅读包时移动整个论文目录。

```powershell
pwsh -NoProfile -File ./skill/scripts/run.ps1 --help
pwsh -NoProfile -File ./skill/scripts/run.ps1 parse ./work/sample PAPER_ID
pwsh -NoProfile -File ./skill/scripts/run.ps1 parse ./work/sample PAPER_ID --provider volc-agent-plan --allow-cloud --pages 1,5-7
```

## 文档与验证

- [Skill 入口](skill/SKILL.md)
- [命令与 JSON 输入](skill/references/inputs.md)
- [Chrome WebVPN 工作流](skill/references/databases.md)
- [本地和云端 PDF 后端](skill/references/parsing.md)
- [引文体例及适用范围](skill/references/formats.md)

用上述 Python 环境运行 `python -X utf8 -B tests/check.py` 和 `python -X utf8 -B tests/check_reading.py`。单次院校或数据库实测的工作文件保存在本机 `work/`。

页首标识采用安徽财经大学视觉形象识别系统 A3-01 中英文横式组合。
