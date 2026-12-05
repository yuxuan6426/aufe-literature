<p align="center">
  <img src="docs/assets/aufe-logo.jpg" alt="安徽财经大学首发示例标识" width="420">
</p>

# 高校学术文献 Skill（中国大陆高校全学术生命周期版）

基于开源项目 [PaperSearch](https://github.com/dr-dumpling/PaperSearch)（`v0.8.4`，`AGPL-3.0-only`）衍生优化的学术文献命令行与 AI 技能工作流。面向中国大陆高校学生（首发适配**安徽财经大学 `aufe`**、**西南财经大学 `swufe`**、**中南财经政法大学 `zuel`**），贯通从多源检索、期刊分区查询、开放获取与校园网/WebVPN 全文下载、规范化重命名与原件管理、智谱 `GLM-OCR` 优先解析，到带页码证据的文献综述、开题报告、`GB/T 7714—2025` 标准参考文献排版及本地 Zotero 协同的完整学术生命周期。

## 核心能力

- **24 源学术检索、引文扩展与期刊指标**：统一命令行 `paper-search` 并发检索 Crossref、OpenAlex、PubMed、PMC、Semantic Scholar、arXiv、Web of Science、ScienceDirect、SpringerLink、IEEE、Scopus 等 24 个数据源并自动去重；对接 EasyScholar 查询影响因子、JCR 分区与中科院分区。
- **开放获取 + 中国大陆高校双链路获取**：
  - **公开与 OA 漏斗**：依次尝试源站直链、PMC/Europe PMC、Unpaywall、出版商 API 与 Sci-Hub（2021 年及以前，可关闭），每篇 PDF 自动核验首页 DOI 与标题。
  - **校园网免认证直连（`campus_direct`）**：直接访问目标文献原生 HTTPS 页面，**不做前置网络探测、不挂载 HTTP 反代下载拦截检查、不执行门户超时轮询**，校内网络或系统级校园 VPN 下最短路径获取全文。
  - **高校 WebVPN 认证链路（`webvpn`）**：首发内置安财（`vpn.aufe.edu.cn` / `*.vpn2.aufe.edu.cn:8118`）、西财（`webvpn.swufe.edu.cn`）、中南大（`vpn.zuel.edu.cn` / `webvpn.zuel.edu.cn`）配置；默认优先通过 CDP 复用已登录的 Chrome 或 Microsoft Edge 会话，可选独立浏览器窗口单次登录多窗口并行下载；内置 Chrome `http://[*.]...` 不安全下载通配符诊断、门户闲置超时恢复与 SpringerLink Cookie 浮层自动关闭。
- **规范重命名、清单登记与原件保留控制**：`adopt` 收录后统一输出 `论文原件/来源 - 年份 - 题名 - paper_id.pdf`、`papers.json` 与 `paper-manifest.md`；默认保留 PDF 原件，亦支持经用户确认后在解析完成时通过 `purge-originals --confirm-delete` 清理二进制原件并保留页锚点证据。
- **智谱 GLM-OCR 优先解析（支持显式切换本地离线解析）**：`parse` 默认优先调用智谱开放平台 `GLM-OCR`（`ZHIPU_API_KEY`），生成保留 LaTeX 数学公式（含跨行编号对齐合并）、Markdown/HTML 表格、高清裁切插图与页码锚点的可编辑阅读包；缺 Key 时明确提示并支持经确认切换至本地 `Docling + RapidOCR`（`--provider local`）。
- **综述、开题、引文一手核验与国标排版**：`report` 与 `proposal` 将核心论点强制绑定至已核验 PDF 页码（或阅读包 `#pXXXX` 锚点），支持学院/专业/届次开题模板；`verify-refs` 逐条对照注册机构与出版商记录核验题录；`format-refs` 基于 Pandoc `3.9.0.2` 与 28 种 SHA-256 锁定 CSL 样式（中文默认 `GB/T 7714—2025` 顺序编码制）输出正文引文与文末书目。
- **本地 Zotero 桌面端直连**：通过本机 `23119` 端口与 Zotero 10+ 通信，无需云端账号或 API Key，支持去重入库、补齐缺失 PDF 与写入期刊分区指标。

## 快速安装与配置

需要 Node.js `>=22.0.0` 与 Python `>=3.11`（推荐 Windows x64 + PowerShell 7 + Miniconda Python，macOS / Linux 兼容）。

```bash
# 1. 安装依赖并编译 CLI
npm install
npm run build

# 2. 环境自检与同步 AI 工具 Skill
node dist/cli.js doctor --pretty
node dist/cli.js skills update --targets agents,codex,claude

# 3. 配置智谱 GLM-OCR 与当前高校（aufe | swufe | zuel）
node dist/cli.js config set ZHIPU_API_KEY <你的智谱标准Key>
node dist/cli.js config set PAPER_SEARCH_UNIVERSITY aufe
```

Windows 本地完整离线解析模型与 Pandoc 一键引导亦可执行：

```powershell
pwsh -NoProfile -File .\setup.ps1 doctor
pwsh -NoProfile -File .\setup.ps1 install
```

完整浏览器配置与三校 WebVPN 说明见 [安装手册](docs/INSTALL.md) 与 [高校 WebVPN 指南](skills/china-uni-literature/references/schools-webvpn.md)。

## 回归测试

```bash
# TypeScript CLI、多源检索、Zotero 与 Skill 契约测试
npm test -- --runInBand

# Python 高校校园网/WebVPN 路由与浏览器后端测试
python -m pytest school/tests -q

# 智谱 GLM-OCR 阅读包、综述开题与 GB/T 7714-2025 排版测试
python -X utf8 -B tests/lifecycle/check.py
python -X utf8 -B tests/lifecycle/check_reading.py
python -X utf8 -B tests/lifecycle/official_examples.py
```

## 文档导航与开源协议

- [Skill 工作流入口](skills/china-uni-literature/SKILL.md)
- [中国大陆高校校园网与三校 WebVPN 指南](skills/china-uni-literature/references/schools-webvpn.md)
- [PDF 收录与智谱 GLM-OCR 解析说明](skills/china-uni-literature/references/parsing-ocr.md)
- [文献综述、开题报告与国标引文排版](skills/china-uni-literature/references/writing-citations.md)
- [CLI 命令全表与 Zotero 协同](skills/china-uni-literature/references/zotero-and-cli.md)
- [安装手册](docs/INSTALL.md) · [系统架构](docs/ARCHITECTURE.md) · [维护手册](docs/MAINTENANCE.md)

本项目遵循 [GNU Affero General Public License v3.0 only (`AGPL-3.0-only`)](LICENSE)，保留上游 PaperSearch 与 scansci-pdf 版权及许可声明，衍生修改记录详见 [NOTICE](NOTICE)。
