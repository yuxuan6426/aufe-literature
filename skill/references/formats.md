# 引文格式与版本核对

根据任务目标确定参考文献体例：课程作业按任课教师要求，毕业论文对照安财校级与学院当届规范，期刊或会议投稿对照目标刊物作者指南；未指定体例的中文写作默认使用 `GB/T 7714—2025` 顺序编码制（`gb7714-2025-numeric`，或在 `format` 中传 `auto`）。

## 样式选择与渲染流程

1. **查看内置样式库**：运行 `aufe formats` 查看已固定样式列表、官方规则来源、版本号及已验证文献类型/语种（包含 `GB/T 7714` 2005/2015/2025 顺序编码与著者-出版年、APA 7、IEEE、Chicago 18、MLA 9、Nature、Journal of Finance、Econometrica、Accounting Review 等）。
2. **检查上游规则状态**：运行 `aufe style-check JOB ID` 检查官方指南页是否有变更。若网络或证书原因无法联网查新，向用户说明回执状态，确认后使用 `--use-saved` 沿用本地已验收的固定样式版本。尚未完成全量验收的候选样式可加 `--draft` 生成审阅草稿。
3. **渲染引文与书目**：以 `verify` 输出的 `reference-verification.json` 作为输入运行 `aufe format JOB ID RECORDS`，调用 Pandoc 3.9.0.2 与固定哈希的 CSL 样式生成 `citations.md`、`references.csl.json` 与 `receipt.json`。同一体例渲染多份文稿（如综述与开题）时，用 `--output-name review` 和 `--output-name proposal` 分别输出到独立子目录，脚本会自动重算文稿内指向作业证据的相对路径。

## 核对要点

成稿核对正文引文序号/著者年与文末书目一一对应、多作者省略规则、同作者同年区分、中英文混排标点、期刊卷期页码或文章号（`article_number`），以及预印本 `[PP/OL]` 的版本号、发布日期与访问日期。

常用官方参考：[国家标准全文公开系统（GB/T 7714）](https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=C6CE52E55AC09B9C79A20AEA77CEDD14) · [APA Style Examples](https://apastyle.apa.org/style-grammar-guidelines/references/examples/) · [Chicago Citation Guide](https://www.chicagomanualofstyle.org/tools_citationguide.html) · [MLA Works Cited](https://style.mla.org/works-cited/works-cited-a-quick-guide/) · [CSL Styles Repository](https://github.com/citation-style-language/styles)
