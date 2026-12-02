# PDF 解析与核对

Windows 安装后使用绑定的工作区。通过 `AUFE_WORKSPACE` 可显式覆盖。使用 `scripts/run.ps1` 时，解释器优先取 `AUFE_PYTHON`，否则取工作区的 Python 3.12 环境。模型目录默认为工作区的 `runtime/models`，可用 `AUFE_MODELS` 覆盖。引用渲染使用 Pandoc 3.9.0.2。其他宿主可用兼容 Python 直接运行 `scripts/aufe.py`，配置适用的环境和依赖。

`parse JOB PAPER_ID [--pages 1,5-7]` 在已收录论文上运行本地解析。显式指定 `--provider local` 也使用本地模型。PDF 文字层不足时用 OCR。公式模型权重可用时运行公式增强。模型无法还原、结构异常和阅读顺序疑点仍需对照原页。局部解析保留完整的原始 PDF，未处理页面列为待解析。

加 `--allow-cloud` 可将获准传云的选定页面交给智谱 GLM-OCR。也可显式指定 `--provider zhipu-glm-ocr --allow-cloud`。将智谱开放平台的完整标准 API Key 填入工作区 `.env` 的 `ZHIPU_API_KEY`。运行 `setup.ps1 doctor` 查看 `zhipu_ocr_key` 的布尔结果。

```powershell
pwsh -NoProfile -File RUNNER parse JOB PAPER_ID --allow-cloud --pages 5
```

GLM-OCR 将所选 PDF 页逐页渲染为图片，交由智谱的文档解析接口识别。阅读包保留结构化表格、公式、原页定位和逐页回执。只处理有权提交给智谱的材料。收到失败结果时保留断点，遇到超时或结果不明时先核对请求 ID 或用量，再判断是否用 `--retry-failed`。 [智谱 GLM-OCR 文档解析](https://docs.bigmodel.cn/api-reference/模型-api/文档解析) · [标准 API Key](https://docs.bigmodel.cn/cn/coding-plan/notice/api-key-management)

每篇阅读包包含 `document.md`、`source.pdf`、`parse-manifest.json`、逐页检查点和可选 `figures/`。文献标题、段落、表格、公式、脚注与题注可以编辑。带表头的简单表格使用管道表，无独立表头或含合并单元格的表格使用内嵌 HTML。数学使用美元符号定界的 LaTeX。有原页文本层时，可恢复由同一编号关联的相邻公式行。仅原文插图保存为独立图片。使用支持 Markdown 数学和 HTML 表格的阅读器。移动整包后复查相对链接，记录有歧义的公式、缺表或文序错误。只有完成原页核对的内容用于引用或数据提取。

当同一纸质页含几篇文章，或题名、摘要、公式有误，检查 PDF 原页后用 `review-layout JOB PAPER_ID REVIEW.json` 重建阅读文档。复核文件包含 `source_sha256` 与以 PDF 页码为键的 `pages`。每页含现场核对的 `note`、可选的保留区域数组 `keep`、页首材料下边界 `front_until` 或文字更正 `edits`。坐标按全页左上角为原点归一化到 0–1。保留区域按块中心判断，页首材料按从上到下排序。每项文字更正使用 `kind, before, after`，仅当原始块唯一精确匹配时应用。原始解析检查点与 PDF 同时保留。

[Docling 公式增强](https://docling-project.github.io/docling/usage/enrichments/)
