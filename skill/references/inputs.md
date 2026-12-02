# 任务接口和文件

以下的 `aufe` 表示 `python -X utf8 -B <Skill目录>/scripts/aufe.py`。JSON 使用 UTF-8。一个作业目录交付本次记录、报告与相对证据。

| 命令 | 输入与输出 |
|---|---|
| `aufe search-log JOB INPUT` | 对象包含 `question, database, query, observed_at, scope, result_count, results`。时间带时区。每条结果包含公开 `source_url` 和题录。写入 `searches.json`。 |
| `aufe doi DOI` | 查 Crossref 公共注册记录，输出原始题录字段的结构化映射。继续在出版方验证期刊版本、分歧及可能的更正或撤稿。 |
| `aufe public-search QUERY` | 查 Crossref 公开期刊题录。支持 `--from-year`、`--to-year` 和 `--limit`。返回候选，需继续逐条核对。 |
| `aufe verify JOB INPUT` | JSON 数组，每项有 `reference`、`sources` 和 `evidence_complete`，输出 `reference-verification.md` 和可复用的 JSON。 |
| `aufe adopt JOB PDF RECORD REVIEW` | 检查 PDF 并写入 `papers/<id>/source.pdf`、`evidence.json` 和本地逐页 `pages.json`。优先用 Poppler，缺失或失败时用 PDFium。 |
| `aufe browser-download JOB ID [OBSERVATION]` | 记录或读取指定 Chrome 或 Edge 论文下载的状态，写入 `browser-downloads/<id>.json`。 |
| `aufe parse JOB PAPER_ID` | 生成可携带的 Markdown 阅读包。通过 `--pages 1,3-5` 限定原 PDF 页。允许传云的材料可加 `--allow-cloud` 调用智谱 GLM-OCR。|
| `aufe report JOB INPUT` | 生成 Markdown 阅读报告。报告的每条关键内容应在 `evidence` 给出页码或摘要来源。 |
| `aufe proposal JOB INPUT` | 按开题依据、研究问题、方法、数据、可行性、进度和证据生成 Markdown 草稿，可选传入当届模板。 |
| `aufe format JOB ID RECORDS` | 读取核验输出，生成 Markdown 和 CSL JSON。通过 `--document` 提供使用 `[@id]` 的稿件，`--output-name` 为同体例的不同稿件各建子目录。`ID=auto` 选择 GB/T 7714—2025 顺序编码。 |
| `aufe pilot-record JOB INPUT` | 按供应商记录机构入口、检索、题录和单篇下载观测。 |
| `aufe pilot-report JOB` | 输出覆盖率、暂停状态和下轮日期，`--write` 可落盘。 |

## 核验和 PDF

`reference` 可带 `raw` 保存原条目。对 `title, authors, venue, year, volume, issue, pages, article_number, doi, version` 按实际字段核对。中文姓名可作为字符串，按给定顺序保留。西文姓名优先使用 CSL 型 `{"given":"...","family":"..."}`。来源需要题名、作者、公开 `source_url`，和 `source_kind`（`publisher`、`journal-toc`、`registration`、`institutional-index` 或搜索线索 `lead`）。只有在所需题录字段已核对并解释差异后才标 `evidence_complete: true`。结论保留原条目、候选、对照字段和出版状态。预印本用 `version: "preprint"` 或 `type: "article"`，并在来源中保留实际访问的 `url`、`accessed`、已知的 `issued_date` 与 `version_number`。

`adopt` 的 RECORD 必须包含 `title, authors, year, version, source_url`，可带 `doi, acquisition`。REVIEW 包含当前 SHA-256 的 `sha256`、核对过程 `note`、`title_match, authors_match, year_match, version_match, full_text`。文字层缺少题名或作者时补 `visual_identity_note`，指向实际页码和肉眼看到的信息。浏览器下载或用户提供均保存原始字节。

## 浏览器下载回执

使用同一任务目录及小写字母、数字、连字符组成的 ID。`OBSERVATION` 包含 `browser`（`chrome` 或 `edge`）、`title`、稳定公开 `source_url`、`state` 和 `note`。`state` 取 `pending`、`blocked` 或 `completed`。`note` 记录实际浏览器信号的简要文字，URL 使用稳定题录地址或 DOI。下载完成后，增填 `file` 为该条浏览器记录对应的本地 PDF 绝对路径。命令校验 PDF 文件头并计算 SHA-256。省略 `OBSERVATION` 可查看历史和最后一次状态。

机构浏览器原件使用 `aufe adopt JOB PDF RECORD REVIEW --download-id ID`。下载回执的最后状态为 `completed`，且题录地址和 PDF 哈希均与本次收录一致时进入论文身份核验。收录结果的 `named_pdf` 是任务目录内的相对路径，文件保存在 `论文原件/`，命名为「题名 - 第一作者 等 - 年份.pdf」。单作者省略「等」，同名不同文件用论文 ID 区分。Windows 文件名不允许的字符会清理，较长的标题会截短。交付文件与阅读包的 `source.pdf` 保持同一 SHA-256，原页链接继续使用 `source.pdf`。用户直接提供的合法 PDF 仍使用常规 `adopt`。

`report` 的 INPUT 含 `title, scope`。单篇报告填写 `research_question, methods, data, findings, limitations`。全文证据项含 `paper_id, page, finding`。摘要证据项含 `source_url, finding`。综述填写 `findings, gaps, next_question`，同时交代主题、检索范围与主要结论来源。引用正文的 PDF 页码按文件从第一页计数。

综述可填 `themes`，每项含 `title, synthesis, evidence`。开题草稿使用 `title, background, research_question, methods, data, feasibility, timeline, evidence`。可选 `template` 对象包括 `applicability`、官方 `source_url` 或本地模板的 `source_sha256`，以及按模板顺序列出的 `sections`（每项含 `key, heading`）。未知项目填「待补充」。证据项可选 `citekey`，对应 `verify` 输入题录的 `id`。随后对草稿运行 `format --document` 生成正文引文和书目。

## 供应商观察

`pilot-record` 输入包含 `database, round, observed_at, mode, note, stages`。模式包括馆藏详情 `catalog`、人工操作 `manual`、单样本浏览器交互 `browser_sample`、有授权的自动化 `authorized_browser` 和历史记录 `historical`。阶段是 `entry, institution, search, metadata, full_text`。成功检索需要 `sample, sample_source`。下载成功增加相同任务下的 `paper_id`。普通交互记录 `search_submissions` 和 `download_submissions` 的实际次数。允许自动化的成功观测加入相应 `search_lease` 或 `download_lease`。观察到限流、验证码、订阅缺口或验证要求时保留原始页面提示的非敏感摘要。
