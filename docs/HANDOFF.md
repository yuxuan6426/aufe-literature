# 维护交接记录

维护分支为仓库 `main`，运行环境面向 Windows x64（Chrome / Edge + PowerShell 7 + Python 3.12 + Pandoc 3.9.0.2）。

## 当前已对齐的核心机制

1. **智谱 GLM-OCR 默认优先**：`aufe parse` 默认优先调用智谱 `GLM-OCR`；当 `.env` 中未配置 `ZHIPU_API_KEY` 时输出明确提示，由助手询问用户是否临时改用 `--provider local`；仅在用户明确指定本地或确认临时切换时走本地 `Docling + RapidOCR`。
2. **下载清单、规范重命名与原件保留策略**：
   - 任务开始前询问处理完是否删除 PDF 原件，未明确要求删除时默认保留原件；确认删除时在解析与排版完成后通过 `purge-originals --confirm-delete` 清理 PDF 原件，保留轻量 Markdown 阅读包与证据锚点。
   - `adopt` 统一按「`来源 - 年份 - 题名 - paper_id.pdf`」生成 `论文原件/` 文件，并自动维护 `papers.json` 与 `paper-manifest.md` 清单说明。
3. **安财 WebVPN 与浏览器下载**：校园网直连走 HTTPS；校外通过安财 WebVPN 访问时，Edge 正常下载，Chrome 在 `chrome://settings/content/insecureContent` 添加一条 `http://[*.]vpn2.aufe.edu.cn:8118` 通配符即可放行同域端口下的各学术数据库下载。

## 新设备接手步骤

1. 克隆 `main`，在仓库根目录按 [安装手册](INSTALL.md) 运行 `setup.ps1 install` 与 `setup.ps1 doctor`，确认 `local_ready: true`。
2. 在绑定工作区的 `.env` 填入 `ZHIPU_API_KEY`，再次运行 `setup.ps1 doctor` 确认 `zhipu_ocr_key: true`。
3. 连接 Edge 或已配置校园网域名端口通配符的 Chrome，登录安财 WebVPN。
4. 使用 [CVPR 样例来源清单](examples/cvpr-2026-sources.json) 或安财馆藏单篇样本执行 `adopt` → `parse` → `report` / `format` 完整闭环，并按 [维护手册](MAINTENANCE.md) 运行离线测试套件验证通过。

## 既有实测基线与待跟进项

- **已验证基线**：安财 WebVPN 下 Edge 与配置通配符后的 Chrome 均已完成 SpringerLink 单篇下载、页数与 SHA-256 核验；CVPR 2026 多来源 7 篇文献综述（[成稿样例](examples/cvpr-2026-few-shot-anomaly-detection.md)）、FastRef 第 5 页智谱 `GLM-OCR` 表格与双行公式合并、`GB/T 7714—2025`（含 `[PP/OL]` 预印本）、APA 7 与 IEEE 样式渲染均验证通过。历史实测细节见 [实测归档](VALIDATION.md)。
- **后续跟进**：在接收端学生设备复核全新安装与 IEEE Xplore 馆藏跳转；若本机 Python 访问国家标准公开系统出现 TLS 证书错误，结合浏览器核查现行状态后使用 `--use-saved` 渲染。
