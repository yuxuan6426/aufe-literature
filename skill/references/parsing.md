# PDF 解析与核对

Windows 安装后默认使用绑定工作区（可通过 `AUFE_WORKSPACE` 覆盖）。`scripts/run.ps1` 优先调用 `AUFE_PYTHON` 或工作区 `runtime/.venv` 中的 Python 3.12 环境，引用渲染使用 Pandoc 3.9.0.2。

## 默认智谱 GLM-OCR 优先链路

`parse` 默认优先调用智谱开放平台文档解析接口 `GLM-OCR`（`--provider zhipu-glm-ocr`）：

```powershell
pwsh -NoProfile -File RUNNER parse JOB PAPER_ID
pwsh -NoProfile -File RUNNER parse JOB PAPER_ID --pages 1,5-7
```

1. **API Key 读取与缺 Key 询问**：解析器从工作区 `.env`（或环境变量）读取标准 API Key `ZHIPU_API_KEY`（可用 `setup.ps1 doctor` 检查 `zhipu_ocr_key`）。当缺少 `ZHIPU_API_KEY` 或云端接口不可用时，命令会输出明确提示；此时向用户说明原因，并询问是否补充 Key 或临时切换至本地解析（`--provider local`），不静默降级。
2. **逐页检查点与断点续跑**：`GLM-OCR` 将选定 PDF 页渲染为图像提交解析，自动裁剪原页插图保存到 `figures/`，合并共用同一印刷编号的相邻公式行，并在 `parse-checkpoints/` 保存包含 `request_id`、`task_id` 与 `usage` 的逐页回执。复跑已完成页面会直接命中本地检查点；遇到超时或状态 `uncertain` 时先核对回执与用量，确认需重跑时加 `--retry-failed`。 [智谱 GLM-OCR 文档解析](https://docs.bigmodel.cn/api-reference/模型-api/文档解析)

## 显式切换本地解析

仅在用户明确指定走本地解析，或在缺少 `ZHIPU_API_KEY` 后确认临时切换本地时，传入 `--provider local`：

```powershell
pwsh -NoProfile -File RUNNER parse JOB PAPER_ID --provider local --pages 1,5-7
```

本地后端使用 `Docling` 版面分析、表格结构识别、可选 `CodeFormulaV2` 公式增强及 `RapidOCR`（文字层不足或乱码页自动启用整页 OCR），模型目录默认位于工作区 `runtime/models`（可用 `AUFE_MODELS` 覆盖）。

## 阅读包结构与版面复核

- **阅读包组成**：每篇论文在 `papers/<paper_id>/` 下生成可编辑的 `document.md`、`parse-manifest.json`、`parse-checkpoints/` 和可选 `figures/`。简单带表头表格转为 Markdown 管道表，无表头或含合并单元格的复杂表格转为内嵌 HTML `<table>`，数学公式使用 `$$...$$` LaTeX 块。
- **版面人工复核**：当同一页存在多篇文章混排、页首阅读顺序错位或个别公式/文字需精确修正时，核对原页后编写 `REVIEW.json`（包含 `source_sha256` 及按页配置的 `note`、`keep` 归一化保留框、`front_until` 页首分界或 `edits` 精确替换），运行 `review-layout JOB PAPER_ID REVIEW.json` 重建 `document.md`。
- **原件保留与清理配合**：默认保留 `source.pdf` 供随时点击原页链接回查；若用户在任务前明确要求处理完成后删除原件，待解析与格式化校验完成后调用 `purge-originals JOB --confirm-delete`，阅读包会自动更新为无原件归档说明并保留全部解析正文、插图与页级锚点。
