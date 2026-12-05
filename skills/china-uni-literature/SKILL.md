---
name: china-uni-literature
description: |
  中国大陆高校学生全学术生命周期文献工作流（首发支持安财 aufe、西财 swufe、中南大 zuel）：多源检索、期刊分区、OA/校园网免探测直连/高校 WebVPN 下载、规范重命名与原件管理、智谱 GLM-OCR 优先解析、带页码证据综述开题、GB/T 7714—2025 引文核验与本地 Zotero 协同。支持“请开始配置” ("start setup")。
metadata:
  version: "0.8.4"
---

# 高校学术文献工作流 (china-uni-literature)

接收中文或英文研究问题、题名、DOI、参考文献列表、本地论文 PDF 或目标期刊体例，通过 `paper-search` 命令执行检索、全文获取、规范化收录、智谱 `GLM-OCR` 版面解析、文献综述与开题报告草稿生成、参考文献逐条核验排版以及本地 Zotero 同步，并使用用户的语言交付。任务数据保存在绑定工作区的 `work/<任务ID>` 目录，贯穿文献检索课作业、课程设计、课程大论文、开题报告与毕业论文写作全周期。

## 任务前确认与环境检查

1. **快速自检**：首次运行或环境不明时执行：
   ```bash
   paper-search --version
   paper-search doctor --pretty
   ```
   当 `paper-search --version` 低于本文件顶部 `metadata.version` 时，先告知用户并在获得同意后更新命令行程序。用户说“请开始配置”或 `"start setup"` 时，按 `references/zotero-and-cli.md` 中的配置流程引导设置密钥、高校代码与下载目录，不在对话中直接索取账号密码或 API Key 明文。
2. **原件保留偏好确认**：收录论文前确认处理完成后是否保留 PDF 原件。默认保留原件（`--keep-original`）；仅当用户明确要求处理后清理原件时记录 `--delete-original-after`，并在 Markdown 阅读包与排版产物全部生成后执行 `paper-search purge-originals <job> --confirm-delete`。
3. **高校访问链路边界（仅限中国大陆高校）**：
   - **校园网免认证直连（`campus` / `auto` 首轮）**：直接请求目标学术站点 HTTPS 地址，不做网络预探测、不挂载 HTTP 反代下载拦截检查、不执行门户超时轮询；出口 IP 具备校园网权限时直接捕获全文。
   - **高校 WebVPN 认证链路（`webvpn`）**：首发内置**安徽财经大学（`aufe`）**、**西南财经大学（`swufe`）**、**中南财经政法大学（`zuel`）**，默认优先通过 CDP 复用已登录的 Chrome 或 Microsoft Edge 会话，可选独立浏览器窗口批量并行下载。详见 `references/schools-webvpn.md`。

## 全生命周期核心环节

| 用户任务意图 | 推荐命令 / 工具入口 | 关键机制与参考文档 |
|---|---|---|
| 多源文献检索、DOI 核实、引文追踪、期刊分区与 IF | `paper-search search` / `paper-search journal-metrics` / `run get_paper_citations` | 24 个学术检索源并发去重；EasyScholar 查中科院/JCR 分区；见 `references/zotero-and-cli.md` |
| 单篇或批量全文与补充材料下载 | `paper-search download` / `run download_with_fallback` / `run download_batch` | 按序执行：公开与 OA 渠道 → Sci-Hub（2021 年及以前，可设 `useSciHub=false`）→ 校园网免探测直连 → 高校 WebVPN → arXiv 预印本兜底；首页核验 DOI 与标题；见 `references/schools-webvpn.md` |
| 规范重命名、清单登记与原件生命周期管理 | `paper-search adopt` / `paper-search manifest` / `paper-search purge-originals` | 输出 `论文原件/来源 - 年份 - 题名 - paper_id.pdf`、`papers.json` 与 `paper-manifest.md`；见 `references/parsing-ocr.md` |
| 智谱 GLM-OCR 优先 PDF 版面解析与人工版面微调 | `paper-search parse` / `paper-search review-layout` | 默认调用智谱 `GLM-OCR`（`ZHIPU_API_KEY`）保留 LaTeX 公式、跨行表格、原图裁切与 `#pXXXX` 页锚点；缺 Key 时提示并经用户确认后可切 `--provider local`（`Docling + RapidOCR`）；见 `references/parsing-ocr.md` |
| 带页码证据的精读报告、文献综述与开题报告 | `paper-search report` / `paper-search proposal` | 核心论点强制绑定已核验 PDF 页码（或原件清理后的阅读包 `#pXXXX` 锚点）；支持学院/专业/届次开题模板；见 `references/writing-citations.md` |
| 参考文献逐条核验与国标/国际体例排版 | `paper-search verify-refs` / `paper-search style-check` / `paper-search format-refs` | 对照 Crossref 与出版商一手记录核查字段差异；内置 28 种固定 CSL 样式（中文默认 `gb7714-2025-numeric`）；见 `references/writing-citations.md` |
| 本地 Zotero 桌面端读写同步 | `paper-search zotero` / `run zotero_save` / `run zotero_items` | 通过本机 23119 端口直连 Zotero 10+，无需云端账号或 API Key；写入前先 `dryRun` 预览；见 `references/zotero-and-cli.md` |

## 参考文档导航

- 中国大陆高校校园网直连与首发三校 WebVPN 配置：`references/schools-webvpn.md`
- PDF 收录重命名、智谱 GLM-OCR 与本地解析核对：`references/parsing-ocr.md`
- 文献综述、开题报告与 GB/T 7714—2025 引文排版：`references/writing-citations.md`
- CLI 命令契约、工具全表、首次配置与 Zotero 协同：`references/zotero-and-cli.md`

## 核心准则

- 严禁凭模型记忆编造 DOI、PMID、作者、期刊、年份、卷期页码或原文引述；所有交付文献须经检索源或 DOI 注册记录核实。
- 高校统一身份认证账号密码、图形验证码与二次验证由用户在本地浏览器窗口本人完成，从不索取、读取或保存账号密码与验证码，也不在回复或文档中打印 API Key 明文。
- 交付下载与收录结果时，明确告知每篇文献的实际获取渠道（公开 OA、Sci-Hub、校园网直连、高校 WebVPN 或预印本）及本地保存路径。
