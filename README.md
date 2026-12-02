<p align="center">
  <img src="docs/assets/aufe-logo.jpg" alt="安徽财经大学校徽与中英文校名" width="420">
</p>

# 安财学术文献 Skill

面向安徽财经大学学生的学术文献工作流 Skill。连接已登录的 Chrome 或 Edge 在安财 WebVPN（或校园网 HTTPS）馆藏数据库检索与下载论文，按规范统一重命名并生成来源清单，默认优先调用智谱开放平台 `GLM-OCR` 生成可编辑、可回查页码的 Markdown 阅读包，串联文献综述、开题报告与标准参考文献排版。

## 核心能力

- **安财 WebVPN 与馆藏下载**：复用已登录的 Chrome 或 Edge 从图书馆进入馆藏数据库检索、筛选并下载单篇 PDF。内置 Chrome 经 WebVPN 下载时的「不安全文件下载」校园网域名端口通配符指引（`http://[*.]vpn2.aufe.edu.cn:8118`），自动校验 PDF 页数与 SHA-256。
- **规范重命名、来源登记与原件管理**：下载收录后自动按「`来源 - 年份 - 题名 - paper_id.pdf`」重命名原件，输出 `papers.json` 与 `paper-manifest.md` 清单说明；任务开始前确认原件保留偏好（默认保留原件，也可按用户要求在解析完成后清理原件、仅保留轻量级格式化文档）。
- **智谱 GLM-OCR 优先解析（支持显式切本地）**：默认优先使用智谱 `GLM-OCR` 将 PDF 转为保留 LaTeX 公式、Markdown/HTML 表格与相对插图的阅读包；缺少 `ZHIPU_API_KEY` 时明确提示并询问是否临时切换至本地 `Docling + RapidOCR` 解析，也可直接指定 `--provider local`。
- **综述、开题与参考文献核验**：主要论点绑定原页页码或阅读包锚点；支持 Crossref / 出版商逐条题录核验，默认按 `GB/T 7714—2025` 顺序编码制（及 APA 7、IEEE 等 25+ 固定样式）生成正文引文与文末书目。
- **课程与毕业全周期复用**：同一作业目录贯穿文献检索课作业、课程设计、课程大论文、开题报告与毕业论文写作。

## 快速安装

需要 Windows x64 环境与 PowerShell 7。在检出仓库目录后运行：

```powershell
pwsh -NoProfile -File .\setup.ps1 doctor
pwsh -NoProfile -File .\setup.ps1 install
pwsh -NoProfile -File .\setup.ps1 doctor
```

安装完成后，在诊断显示的 `workspace` 目录 `.env` 中填入智谱开放平台标准 API Key（`ZHIPU_API_KEY=...`）。完整步骤与浏览器配置见 [安装手册](docs/INSTALL.md)。

## 常用任务示例

1. **围绕选题检索与下载**：「帮我围绕农村电商与农户信贷检索近五年核心论文，说明下载清单并按规范重命名登记，处理完保留 PDF 原件。」
2. **PDF 转可编辑阅读包**：「把这篇论文用智谱 GLM-OCR 转成 Markdown 阅读包，保留公式、表格和插图定位。」（如需离线解析可说明「使用本地解析」。）
3. **综述、开题与国标引文**：「基于当前任务已收录的文献生成带页码证据的文献综述与开题草稿，并按 GB/T 7714—2025 生成参考文献。」

## 文档导航与回归测试

- [Skill 工作流入口](skill/SKILL.md)
- [Windows 安装与首次配置](docs/INSTALL.md)
- [命令与 JSON 接口说明](skill/references/inputs.md)
- [安财 WebVPN 与浏览器下载配置](skill/references/databases.md)
- [智谱 GLM-OCR 与本地 PDF 解析](skill/references/parsing.md)
- [引文体例与版本核对](skill/references/formats.md)
- [学生课程与毕业任务验收](skill/references/student-workflows.md)
- [维护手册](docs/MAINTENANCE.md) · [交接记录](docs/HANDOFF.md) · [实测归档](docs/VALIDATION.md)

使用配置好的 Python 环境运行回归检查：

```bash
python -X utf8 -B tests/check.py
python -X utf8 -B tests/check_reading.py
python -X utf8 -B tests/official_examples.py
```

页首标识采用安徽财经大学视觉形象识别系统 A3-01 中英文横式组合。
