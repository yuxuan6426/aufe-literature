# 维护手册

## 一、工程结构与模块边界

- `src/`：`paper-search` TypeScript CLI 主程序（检索平台注册表、开放获取下载漏斗、Zotero 本地客户端、`src/capabilities/lifecycle/` 全学术生命周期工具封装、Skill 自动同步与健康检查）。
- `school/paper_search_school/`：Python 高校访问与文档生命周期后端：
  - `schools/`：中国大陆高校注册表（`builtin_mainland.json`：首发 `aufe`、`swufe`、`zuel`）与保存切换逻辑，严格限定 `*.edu.cn` 大陆高校域名。
  - `webvpn/`：子域名端口反代（`host_suffix`）与 `wrdvpn` AES-128-CFB 双向 URL 转换（`rewriter.py`）、门户会话闲置超时跟踪（`session.py`）、Chrome HTTP 反代不安全下载拦截诊断（`insecure_download.py`）。以上检查仅挂载于 `webvpn` 认证链路，`campus_direct` 校园网免认证直连链路保持零预探测、零拦截轮询。
  - `browser/`：支持 Google Chrome、Microsoft Edge（`find_edge` / `BACKEND_EDGE`）独立 Profile 启动，以及通过 CDP 附着用户已登录 Chrome/Edge 会话（`BACKEND_ATTACH`）。
  - `lifecycle/`：PDF 收录与统一命名（`papers.py`）、智谱 `GLM-OCR` 优先解析与本地 `Docling + RapidOCR` 备选解析（`zhipu.py`、`parse_pdf.py`）、带页码证据的综述与开题（`papers.py`）、一手题录核验与 28 种固定 CSL 渲染（`citations.py`、`formats.py`、`assets/csl/`）。
- `skills/china-uni-literature/`：随包发布的中文 Skill 与四份专题参考指南。
- `upstream/`：本地只读克隆的上游参考仓库（已列入 `.gitignore`，不提交至版本库）。

## 二、许可证与合规要求

全仓遵循 `AGPL-3.0-only`。修改、分发或发布新版本时：
1. 保留根目录 [LICENSE](../LICENSE)、[NOTICE](../NOTICE) 以及 `school/` 下的 `LICENSE`、`NOTICE`、`LICENSE-scansci-pdf`；
2. 在 `NOTICE` 中如实更新衍生修改摘要与日期；
3. 严禁将 `.env`、真实 API Key、浏览器会话 Cookie、`work/` 个人论文原件或 `upstream/` 目录提交进 Git 历史。

## 三、修改与发布前全量回归检查

```bash
# 1. 重新编译 TypeScript CLI 并检查 Skill 工具列表同步
npm run build

# 2. 运行 TypeScript 单元测试与契约检查
npm test -- --runInBand

# 3. 运行 Python 高校校园网/WebVPN 与浏览器后端测试
python -m pytest school/tests -q

# 4. 运行智谱 GLM-OCR 阅读包、综述开题与 GB/T 7714-2025 引文回归测试
python -X utf8 -B tests/lifecycle/check.py
python -X utf8 -B tests/lifecycle/check_reading.py
python -X utf8 -B tests/lifecycle/official_examples.py
```

检查 `git status` 与 `git diff`，确认工作区干净且提交作者身份符合规范后再执行提交或发布。
