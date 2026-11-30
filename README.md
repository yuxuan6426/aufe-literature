# 安财学术文献 Skill

从安财 WebVPN 或公开来源获取论文，生成可编辑的 Markdown 阅读包，再整理综述、开题报告和可核验的引文。Chrome 扩展负责机构页面，本地 CLI 负责文件与证据。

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
