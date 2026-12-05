# CLI 命令契约、工具全表、首次配置与 Zotero 协同

## 一、首次配置流程（"请开始配置" / "start setup"）

当用户说“请开始配置”、“配置环境”或 `"start setup"` 时：
1. 若本机尚未安装 `paper-search` 命令，先探测 npm 官方源与 `https://registry.npmmirror.com` 速度（国内环境优先自动使用更快镜像），征得用户同意后执行安装。
2. 在图形桌面环境下询问用户是否启用高校订阅下载扩展（`paper-search school install --yes --skip-school`），随后按用户所在中国大陆高校执行 `paper-search-school setup --institution aufe|swufe|zuel`（或 `--access-mode campus`）。
3. 引导用户在本机设置窗口（`paper-search settings`）、`paper-search config set KEY VALUE` 或工作区 `.env` 中配置所需密钥（推荐配置 `ZHIPU_API_KEY`、`CROSSREF_MAILTO`、`UNPAYWALL_EMAIL`、`EASYSCHOLAR_KEY`、`SEMANTIC_SCHOLAR_API_KEY`），严禁要求用户在聊天窗口直接发送密钥明文。
4. 检查 `paper-search config get DEFAULT_DOWNLOAD_PATH`，未设置时询问用户默认论文下载目录并保存。

## 二、常用一级命令与兼容别名

- 检索与指标：`paper-search search <query>`、`paper-search journal-metrics <journal...>`（`paper-search metrics ...` 为 `journal-metrics` 的兼容别名）
- 下载与失败复盘：`paper-search download <id> --platform <name>`、`paper-search failures [--format text]`
- 全学术生命周期：`paper-search adopt`、`paper-search manifest`、`paper-search purge-originals`、`paper-search parse`、`paper-search review-layout`、`paper-search report`、`paper-search proposal`、`paper-search verify-refs`、`paper-search formats`、`paper-search style-check`、`paper-search format-refs`
- 本地 Zotero：`paper-search zotero [open|allow] [--format text]`
- 环境诊断与管理：`paper-search doctor [--pretty|--format text]`、`paper-search diagnostics`（`paper-search requirements [--pretty]` 为兼容别名）、`paper-search smoke --mock`、`paper-search config ...`、`paper-search skills <status|update|diff>`、`paper-search school <install|status|update|uninstall|login>`

所有命令在标准输出（stdout）只输出单个结构化 JSON（传 `--format text` 时输出可读文本），进度与提示统一写入标准错误（stderr）。

## 三、`paper-search run` 直接调用工具全表

以下工具名称与源码 `src/core/tools.ts` 严格同步，可通过 `paper-search run <tool-name> --json-args '<JSON>'` 调用：

- `check_scihub_mirrors`
- `download_batch`
- `download_paper`
- `download_with_fallback`
- `get_paper_by_doi`
- `get_paper_citations`
- `get_paper_references`
- `get_platform_status`
- `paper_adopt`
- `paper_manifest`
- `paper_parse`
- `paper_proposal`
- `paper_purge_originals`
- `paper_report`
- `paper_review_layout`
- `query_journal_metrics`
- `references_format`
- `references_formats`
- `references_style_check`
- `references_verify`
- `search_acm`
- `search_arxiv`
- `search_biorxiv`
- `search_core`
- `search_crossref`
- `search_dblp`
- `search_europepmc`
- `search_google_scholar`
- `search_iacr`
- `search_ieee`
- `search_medrxiv`
- `search_openaire`
- `search_openalex`
- `search_openreview`
- `search_papers`
- `search_pmc`
- `search_pubmed`
- `search_sciencedirect`
- `search_scihub`
- `search_scopus`
- `search_semantic_scholar`
- `search_semantic_snippets`
- `search_springer`
- `search_springerlink`
- `search_unpaywall`
- `search_usenix`
- `search_webofscience`
- `zotero_duplicates`
- `zotero_edit`
- `zotero_export`
- `zotero_item`
- `zotero_items`
- `zotero_save`

## 四、本地 Zotero 桌面端协同规范

- 通过本机 Zotero 10+ 的本地接口（端口 `23119`）通信，不涉及云端账号或 API Key。首次使用需在 Zotero 设置中勾选允许本机其他程序通信，并在弹窗点击 `Always Allow`。
- 写入题录或补充缺失 PDF（`zotero_save` / `zotero_edit`）前，先用 `"dryRun": true` 列出变更预览并询问目标分类（用户未指定时询问一次并给出一项建议），获用户确认后再执行实际写入；查重后不擅自将条目移入回收站。
