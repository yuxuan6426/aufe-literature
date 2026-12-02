# 任务接口和文件

以下 `aufe` 表示通过 `scripts/run.ps1` 或 `python -X utf8 -B <Skill目录>/scripts/aufe.py` 调用命令行入口。所有 JSON 输入输出使用 UTF-8 编码，单次任务的数据与产物保存在同一作业目录 `JOB`。

## 命令一览

| 命令 | 输入与输出 |
|---|---|
| `aufe search-log JOB INPUT` | 记录检索问题、数据库、检索式、带时区时间、范围、结果总数与选中条目（含公开 `source_url`），写入 `searches.json`。 |
| `aufe doi DOI` | 查询 Crossref 公共注册元数据并映射为标准题录字段，供与出版商页面交叉核对。 |
| `aufe public-search QUERY` | 检索 Crossref 公开期刊题录，支持 `--from-year`、`--to-year`、`--limit`。 |
| `aufe verify JOB INPUT` | 逐条比对 `reference` 与多方 `sources`，输出 `reference-verification.json` 与 `reference-verification.md`。 |
| `aufe browser-download JOB ID [OBSERVATION]` | 记录或查询 Chrome / Edge 单篇下载状态（`pending`、`blocked`、`completed`），写入 `browser-downloads/<id>.json`。 |
| `aufe adopt JOB PDF RECORD REVIEW` | 校验 PDF 页数、文本/视觉身份与 SHA-256，写入 `papers/<id>/source.pdf`、`evidence.json`、`pages.json`，并在 `论文原件/` 生成统一命名文件、同步更新 `papers.json` 与 `paper-manifest.md`。支持 `--download-id`、`--keep-original`（默认）与 `--delete-original-after`。 |
| `aufe manifest JOB` | 重新汇总当前作业已收录论文登记表 `papers.json` 与可读清单说明 `paper-manifest.md`。 |
| `aufe parse JOB PAPER_ID` | 默认优先调用智谱 `GLM-OCR` 生成 Markdown 阅读包；显式传 `--provider local` 使用本地解析。支持 `--pages 1,3-5` 与 `--retry-failed`。 |
| `aufe review-layout JOB PAPER_ID REVIEW` | 按区域保留、页首排序或文本/公式精确修订重建 `document.md`。 |
| `aufe purge-originals JOB [PAPER_ID ...] --confirm-delete` | 在用户确认删除原件且论文已完成 Markdown 解析后，清理 `source.pdf` 与 `论文原件/` 下的对应 PDF，更新阅读包与登记清单状态。 |
| `aufe report JOB INPUT` | 生成全文阅读、摘要阅读或文献综述 Markdown 报告，每条论点绑定页码证据或公开题录。 |
| `aufe proposal JOB INPUT` | 生成通用结构或指定学院/届次模板的开题报告草稿。 |
| `aufe style-check JOB ID` | 检查目标引文样式的官方规则来源状态，支持 `--refresh`。 |
| `aufe format JOB ID RECORDS` | 用 Pandoc + CSL 渲染正文引文、文末参考文献与 `references.csl.json`（`ID=auto` 使用 `gb7714-2025-numeric`），支持 `--document`、`--output-name`、`--use-saved`、`--draft`。 |
| `aufe pilot-record / pilot-claim / pilot-finish / pilot-recover / pilot-report` | 记录数据库可用性抽查与供应商访问节流状态。 |

## 收录、统一重命名与原件管理

1. **输入字段**：
   - `RECORD` 必填 `title, authors, year, version, source_url`，可选填 `database`（或 `source`）、`venue`、`doi`、`acquisition`、`downloaded_at`。`source_url` 使用不含 WebVPN 会话参数的稳定公开 HTTPS 链接或 DOI 链接。
   - `REVIEW` 必填当前文件哈希 `sha256`、核对说明 `note`，以及布尔字段 `title_match, authors_match, year_match, version_match, full_text`；扫描件或前两页文字层无法直接匹配题名/作者时补充 `visual_identity_note`。
   - 浏览器馆藏下载通过 `--download-id ID` 关联已完成（`completed`）的下载回执，自动校验 URL 与文件 SHA-256 一致，并提取浏览器类型、完成时间与原始下载文件名。
2. **统一重命名与登记清单**：
   - 收录后自动在 `<JOB>/论文原件/` 生成统一可读命名的 PDF：`来源 - 年份 - 题名 - paper_id.pdf`（来源优先取 `database` / `source` / `venue`，自动清理非法路径字符并按长度上限截断长标题），字节与 `papers/<paper_id>/source.pdf` 完全一致。
   - 每次收录同步写入 `<JOB>/papers.json`（完整结构化元数据与来源登记）与 `<JOB>/paper-manifest.md`（已下载/收录论文清单表格），便于直接向用户说明下载了哪些论文及其来源与原件状态。
3. **原件保留与清理**：
   - 任务开始前询问用户处理完成后是否删除 PDF 原件；未明确要求删除时默认 `keep_original: true` 保留原件。
   - 若用户明确要求处理完删除原件，收录时可标记 `--delete-original-after`，并在 `parse`（及基于阅读包的报告/排版）完成后运行 `aufe purge-originals JOB --confirm-delete` 移除原件 PDF，仅保留体积更轻量的 Markdown 阅读包、插图资源与登记记录。清理后 `report` 与 `proposal` 自动将页级证据链接指向 `papers/<id>/document.md#pXXXX`。

## 报告与开题输入结构

- **`report`**：包含 `title, scope`（`full_text`、`abstract` 或 `literature_review`）。单篇报告提供 `research_question, methods, data, findings, limitations`；综述提供 `research_question, findings, gaps, next_question` 及可选分主题数组 `themes`（每项含 `title, synthesis, evidence`）。全文证据项填写 `paper_id, page, finding`（可选 `citekey`），摘要证据项填写 `source_url, finding`。
- **`proposal`**：包含 `title, background, research_question, methods, data, feasibility, timeline, evidence`。传入自定义 `template` 时需包含 `applicability`、官方 `source_url` 或本地模板 `source_sha256`，以及按顺序排列的 `sections`（`key, heading`）。生成草稿后可用 `aufe format JOB auto reference-verification.json --document proposal.md --output-name proposal` 渲染正式引文与参考文献表。
