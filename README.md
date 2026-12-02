<p align="center">
  <img src="docs/assets/aufe-logo.jpg" alt="安徽财经大学校徽与中英文校名" width="420">
</p>

# 安财学术文献 Skill

面向安徽财经大学学生的独立 Codex Skill。把找到的论文变成可编辑、可回查原页的阅读材料，再用同一批证据完成综述、开题和参考文献。原始 PDF 与读本留在你的本地工作区。

## 核心功能

- **安财 WebVPN 文献获取** · Skill 复用已登录的 Chrome 或 Edge，经安财图书馆在馆藏页面检索、筛选、核对题录和下载授权全文。浏览器下载完成后校验 PDF 页数与哈希。
- **可编辑的 Markdown 阅读包** · 默认在本地解析 PDF，支持扫描页 OCR。公式保留为 LaTeX，带表头的简单表格保留为 Markdown，无独立表头或含合并单元格的表格用内嵌 HTML。只有插图单独存为图片，各资源以相对路径引用。
- **云端解析** · 获准传云的论文可使用智谱开放平台 GLM-OCR。逐页生成阅读包并保留断点和调用回执。
- **综述、开题与标准参考文献** · 主要论点可回查 PDF 原页或公开摘要。支持逐条题录核验、正文引文和文末书目，未指定中文体例时可用 GB/T 7714—2025 顺序编码制。
- **课程与毕业任务** · 从检索课作业、课程设计和课程大论文，到开题、毕业论文文献工作和答辩准备，共用检索记录、原页证据和引文核验结果。

## 第一次安装

需要 Windows x64、Codex 和当前私有仓库的访问权限。先在 Codex 打开从私有仓库获取的版本目录，复制这段话。第一次会下载 Python 环境和模型。

> 请按这个版本的 [安装手册](docs/INSTALL.md) 为我安装安财学术文献 Skill。先诊断，再准备本地环境并从新会话验证 `$aufe-literature`。请使用手册中的开放论文完成本地阅读包测试，并带我配置 Chrome 或 Edge 和安财 WebVPN。智谱开放平台 API Key 由我填写到本机 `.env`，请用开放论文页完成真实 GLM-OCR 测试。告诉我工作区、样例文件和各项通过状态。账号、密码和 Key 留在我的设备。

完整首测包含安财授权下载和智谱 GLM-OCR 的真实转换。本地安装通过后即可先处理公开 PDF。

## 可以从这三个任务开始

1. **我还在选题** ·「帮我围绕农村电商缩小研究问题，列出检索词与入选标准，先核验两篇可取得全文的论文。」
2. **我已有 PDF** ·「把这篇论文转换成 Markdown 阅读包，保留公式和表格，给疑难块加原页定位。」移动阅读包时带上整个论文目录。
3. **我在写报告** ·「用已核验的文献写一份带页码的主题综述和开题初稿，并按我的课程要求生成参考文献。」

## 文档与验证

- [Skill 入口](skill/SKILL.md)
- [安装与首次测试](docs/INSTALL.md)
- [换设备维护交接](docs/HANDOFF.md)
- [首装实测范围](docs/VALIDATION.md)
- [代理维护手册](docs/MAINTENANCE.md)
- [命令与 JSON 输入](skill/references/inputs.md)
- [Chrome WebVPN 工作流](skill/references/databases.md)
- [本地和云端 PDF 后端](skill/references/parsing.md)
- [引文体例及适用范围](skill/references/formats.md)

用上述 Python 环境运行 `python -X utf8 -B tests/check.py` 和 `python -X utf8 -B tests/check_reading.py`。单次院校或数据库实测的工作文件保存在本机 `work/`。

页首标识采用安徽财经大学视觉形象识别系统 A3-01 中英文横式组合。
