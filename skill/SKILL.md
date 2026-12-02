---
name: aufe-literature
description: 安徽财经大学学生学术文献工作流。通过 Chrome 或 Edge 在已登录的安财 WebVPN 或校园网内检索、下载、规范重命名并登记文献，优先调用智谱 GLM-OCR 生成带原页定位的 Markdown 阅读包，完成文献综述、开题报告与标准参考文献交付。
---

# 安财学术文献工作流

接收中英文题名、DOI、选题问题、参考文献列表、本地论文 PDF 或投稿目标，使用用户的语言交付。Windows 下调用 `scripts/run.ps1`（其他环境调用 `scripts/aufe.py`），任务文件保存在绑定工作区的 `work/<任务ID>`。执行前按任务读取对应的接口与参考说明。

## 任务前确认与浏览器准备

1. **原件保留确认**：任务开始前询问用户论文处理完成后是否需要删除 PDF 原件。用户未明确要求删除时默认保留原件（`--keep-original`）；用户确认处理完删除原件时，在收录时记录 `--delete-original-after`，待解析与格式化产物全部生成后执行 `purge-originals --confirm-delete`，保留更轻量的解析后文档与登记回执。
2. **浏览器与安财 WebVPN 连接**：校园网直连直接走 HTTPS；校外通过已登录的 [安财 WebVPN](references/databases.md) 进入「图书馆数字资源」。
   - **Chrome 下载权限**：Chrome 经安财 WebVPN 代理下载论文时，需在站点权限 `chrome://settings/content/insecureContent` 开启「不安全文件下载 / 允许显示不安全内容」，并添加校园网域名加端口通配符（如 `http://[*.]vpn2.aufe.edu.cn:8118`），配置一次即可覆盖同域端口下的各学术数据库。Edge 在实测中直接支持正常下载；若出现拦截提示，同样按 [下载状态与续跑](references/databases.md#下载状态与续跑) 记录并恢复。
   - **页面浮层与权限**：SpringerLink 等页面出现 [Cookie 提示](references/databases.md#springerlink-的-cookie-提示) 遮挡下载按钮时，先关闭浮层并确认 `Download PDF` 可点击。普通弹窗或跳转拦截在告知目标站点与范围并获用户确认后代办复验。

## 核心环节

- **检索、下载与清单登记**：提取关键词、时间范围、语种与纳入条件，在馆藏页面检索并点击单篇下载。浏览器显示下载完成后，用 `browser-download` 记录完成路径与哈希，再用 `adopt --download-id` 核验题录、页数与完整性。每批收录完成后，结合 `paper-manifest.md` 与 `papers.json` 向用户说明已下载论文清单；`论文原件/` 下的文件统一按「`来源 - 年份 - 题名 - paper_id.pdf`」重命名，完整登记来源库、公开链接/DOI、下载时间与原文件名。详见 [任务接口](references/inputs.md)。
- **智谱 GLM-OCR 优先解析**：运行 `parse JOB PAPER_ID` 默认优先调用智谱 `GLM-OCR`（读取工作区 `.env` 中的 `ZHIPU_API_KEY`），生成带公式、表格、插图相对路径与页码锚点的可编辑 Markdown 阅读包。当缺少 `ZHIPU_API_KEY` 或云端接口不可用时，明确提示原因并询问用户是否临时切换至本地解析（`--provider local`）；仅在用户明确要求走本地或确认临时切换时使用本地 `Docling + RapidOCR` 后端。详见 [PDF 解析与核对](references/parsing.md)。
- **综述与开题**：按 [任务接口](references/inputs.md) 用 `report` 和 `proposal` 将核心论点关联到原页位置（或原件清理后的阅读包页锚点）与公开题录。开题报告支持对照学院、专业与届次模板生成。
- **参考文献核验与排版**：用 `verify` 对照出版商、注册机构与期刊目录核查题名、作者、年份、卷期页码与版本状态；按 [格式与版本](references/formats.md) 选择目标样式（中文默认 `GB/T 7714—2025` 顺序编码制），运行 `format` 输出正文引文、文末参考文献与 CSL JSON。
- **课程与毕业衔接**：按 [学生任务验收](references/student-workflows.md) 在同一作业目录内串联文献检索课作业、课程设计、课程大论文、开题报告与毕业论文修改证据。

会话过期时在原浏览器恢复安财 WebVPN 登录，验证码与多因素验证由账号本人完成，随后从已保存的检索与下载记录断点继续。
