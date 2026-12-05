# 文献综述、开题报告与 GB/T 7714—2025 引文核验排版

同一 `work/<任务ID>` 工作区支持从本科文献检索课作业、课程论文、学年设计一路延续到硕士/本科开题报告与毕业论文终稿排版。

## 一、带页码证据的阅读报告与文献综述（`report`）

调用 `paper-search report <job> <input.json>`（或 `paper-search run paper_report`）生成结构化报告：

- **三种范围（`scope`）**：
  1. `full_text`（单篇全文精读）：包含 `research_question`、`methods`、`data`、`findings`、`limitations`，至少绑定一条已核验 PDF 的具体页码证据（`paper_id` + `page`）。
  2. `abstract`（摘要与公开题录初筛）：仅使用公开题录链接 `source_url`，不混入未核验全文的页码断言。
  3. `literature_review`（多篇主题文献综述）：包含 `research_question`、`findings`、`gaps`（分歧与证据缺口）、`next_question`（可收敛的研究问题）以及按主题组织的 `themes[]`（每个主题均须挂载具体文献页码或公开题录证据，并可附带 `citekey` 供 Pandoc 直接渲染正文中引文）。

## 二、通用与学院模板开题报告（`proposal`）

调用 `paper-search proposal <job> <input.json>`（或 `paper-search run paper_proposal`）生成开题报告草稿：

- **通用结构**：默认输出选题依据与文献基础、研究问题与目标、拟采用的方法、数据来源与可得性、可行性与局限、拟定进度及选题来源证据。
- **学院/专业/届次模板绑定**：在 `template` 字段提供 `applicability`（如“安徽财经大学金融学院 2026 届本科毕业论文开题报告”）、模板公开链接 `source_url` 或本地模板文件 `source_sha256` 以及自定义章节列表 `sections: [{ "key": "...", "heading": "..." }]`，自动按校院规范标题组织正文并附模板溯源说明。

## 三、参考文献一手核验与标准体例排版（`verify-refs` / `format-refs`）

### 1. 逐条题录核验（`verify-refs`）
将待核对参考文献及独立检索到的注册机构/出版商记录（`source_kind` 为 `registration`、`publisher`、`journal-toc` 或 `institutional-index`）传入：
```bash
paper-search verify-refs work/rural-credit ./verify-bundle.json
```
输出 `reference-verification.json` 与 `reference-verification.md`，逐条判定：`已核实 (verified)`、`字段有误 (incorrect_fields)`、`版本冲突 (version_conflict)`、`来源冲突 (source_conflict)`、`多个候选 (multiple_candidates)`、`DOI 指向其他作品 (doi_points_elsewhere)` 或 `证据不足 (insufficient_evidence)`。仅用二手搜索引擎命中（`lead`）不会冒充已核实记录。

### 2. 28 种固定 CSL 样式与 `GB/T 7714—2025` 渲染（`format-refs`）
运行 `paper-search formats` 查看全部经过 SHA-256 锁定的 28 种样式，涵盖：
- 中国国家标准：`gb7714-2025-numeric`（中文默认，顺序编码制）、`gb7714-2025-author-date`（著者-出版年制），以及 2015 / 2005 版国标；
- 经管法与理工核心期刊：`apa7`、`journal-of-finance`、`econometrica`、`accounting-review`、`bluebook`、`oscola4`、`ieee`、`acm`、`nature`、`chicago18-author-date` 等。

使用固定版本 Pandoc（`3.9.0.2`）渲染正文引文与文末参考文献：
```bash
paper-search format-refs work/rural-credit gb7714-2025-numeric ./verified-records.json --document ./work/rural-credit/reading-report.md --output-name review --use-saved
```
- 针对 `GB/T 7714—2025` 自动补齐网络期刊/预印本所需的 `[J/OL]` / `[EB/OL]` 载体标识、DOI 公开访问路径与引用日期校验；
- 同一任务下可通过 `--output-name review`、`--output-name proposal` 分别输出多份文稿并自动重算相对证据链接，互不覆盖。
