# paper-search-school（中国大陆高校访问与学术生命周期后端）

`paper-search` 的本地 Python 扩展包，承担两项核心职责：

1. **中国大陆高校馆藏订阅下载（MCP stdio 服务 `paper-search-school`）**：
   - **校园网免认证直连（`campus_direct`）**：直接打开目标文献原生 HTTPS 地址，不做前置网络探测、不检查 HTTP 反代下载拦截、不轮询门户超时。
   - **高校 WebVPN 认证链路（`webvpn`）**：首发内置安徽财经大学（`aufe`）、西南财经大学（`swufe`）、中南财经政法大学（`zuel`），支持子域名端口反代（`host_suffix`）与 `wrdvpn` 路径加密反代 URL 转换、CDP 复用已登录 Chrome/Edge 会话、门户闲置超时恢复以及 Chrome HTTP 下载拦截通配符诊断。
2. **学生全学术生命周期内核（`paper_search_school.lifecycle`）**：
   - 规范化 PDF 收录重命名（`adopt` / `manifest` / `purge-originals`）；
   - 智谱开放平台 `GLM-OCR` 优先版面解析与本地 `Docling + RapidOCR` 备选解析（`parse` / `review-layout`）；
   - 带页码证据的文献综述与开题报告（`report` / `proposal`）；
   - 一手题录核验与 28 种固定 CSL 参考文献渲染（`verify` / `style-check` / `format`，中文默认 `GB/T 7714—2025`）。

本目录采用 `AGPL-3.0-only` 许可证发布，完整版权与衍生修改声明见 [LICENSE](LICENSE)、[NOTICE](NOTICE) 与 [LICENSE-scansci-pdf](LICENSE-scansci-pdf)。
