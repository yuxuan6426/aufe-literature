# PDF 解析与核对

Windows 默认工作区为 `D:/SkillWorkspaces/aufe-literature`，可用 `AUFE_WORKSPACE` 指向实际目录。运行 `scripts/run.ps1`，它优先使用 `AUFE_PYTHON`，其次用工作区的 Python 3.12 环境，最后尝试本机 `paper-research` 环境。其他宿主可用 Python 直接运行 `scripts/aufe.py`。解析环境需要 Docling、RapidOCR、PDFium 和 Pillow。参考环境为 Docling 2.144.0、RapidOCR 3.10.0 和 pypdfium2 5.14.0。引用渲染使用 Pandoc 3.9.0.2。Docling 的布局和表格模型及公式权重通过其官方模型渠道准备。

`parse JOB PAPER_ID [--pages 1,5-7]` 在已收录论文上运行本地解析。PDF 文字层不足时用 OCR。公式模型权重可用时运行公式增强。模型无法还原、结构异常和阅读顺序疑点仍需对照原页。局部解析保留完整的原始 PDF，未处理页面列为待解析。

`parse JOB PAPER_ID --provider volc-agent-plan --allow-cloud [--pages 5-7]` 用火山方舟 Agent Plan 专用 Responses 接口。工作区 `.env` 配置 `VOLC_AGENT_API_KEY`，可选 `VOLC_AGENT_MODEL`。默认使用 `doubao-seed-2.1-pro`，实际以套餐支持的视觉模型为准。仅提交所选页的渲染图；发送行为属于第三方 API 处理。先确认材料授权与服务条款。许可不明确的机构订阅材料使用本地。请求设置 `store: false`，可用时记录响应 ID 与用量。批处理中遇到服务失败保存断点；对于 `submitted` 或 `uncertain`，先核对回执或用量，再视情况用 `--retry-failed` 处理相应页。

每篇阅读包包含 `document.md`、`source.pdf`、`parse-manifest.json`、逐页检查点和可选 `figures/`。文献标题、段落、表格、公式、脚注与题注可以编辑。普通表格使用管道表，复杂合并单元格使用内嵌 HTML。数学使用美元符号定界的 LaTeX。仅原文插图保存为独立图片。使用支持 Markdown 数学和 HTML 表格的阅读器。移动整包后复查相对链接，记录有歧义的公式、缺表或文序错误。只有完成原页核对的内容用于引用或数据提取。

当同一纸质页含几篇文章，或题名、摘要、公式有误，检查 PDF 原页后用 `review-layout JOB PAPER_ID REVIEW.json` 重建阅读文档。复核文件包含 `source_sha256` 与以 PDF 页码为键的 `pages`。每页含现场核对的 `note`、可选的保留区域数组 `keep`、页首材料下边界 `front_until` 或文字更正 `edits`。坐标按全页左上角为原点归一化到 0–1。保留区域按块中心判断，页首材料按从上到下排序。每项文字更正使用 `kind, before, after`，仅当原始块唯一精确匹配时应用。原始解析检查点与 PDF 同时保留。

[Docling 公式增强](https://docling-project.github.io/docling/usage/enrichments/) · [Agent Plan](https://docs.volcengine.com/docs/ark/agent-plan-personal-practice-education?lang=zh) · [Responses API](https://docs.volcengine.com/docs/ark/create-model-responses-api?lang=zh)
