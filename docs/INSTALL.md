# 安装与高校环境配置手册

## 一、运行环境要求

- **操作系统**：Windows 10/11 x64（主支持平台），macOS / Linux 兼容
- **Node.js**：`>= 22.0.0`（用于编译与运行 `paper-search` 核心 CLI）
- **Python**：`>= 3.11`（推荐 Python 3.12 / Miniconda 环境，运行高校访问后端与智谱 `GLM-OCR` 生命周期模块）
- **Pandoc**：`3.9.0.2`（用于 `format-refs` 渲染 `GB/T 7714—2025` 等 28 种固定 CSL 引文样式）
- **浏览器**：Google Chrome 或 Microsoft Edge（推荐校外 WebVPN 下载优先使用 Edge，或在 Chrome 配置一次校园网端口通配符）

## 二、标准安装步骤

1. 在检出仓库根目录安装依赖并构建 CLI：
   ```bash
   npm install
   npm run build
   ```
2. 将内置的 `china-uni-literature` Skill 同步到本机 AI 编程助手目录：
   ```bash
   node dist/cli.js skills update --targets agents,codex,claude
   ```
3. 配置智谱开放平台标准 API Key 与常用检索邮箱：
   ```bash
   node dist/cli.js config set ZHIPU_API_KEY <你的智谱API_KEY>
   node dist/cli.js config set CROSSREF_MAILTO <你的邮箱>
   node dist/cli.js config set UNPAYWALL_EMAIL <你的邮箱>
   ```
   也可在任务工作区 `.env` 文件中填入 `ZHIPU_API_KEY=...`。
4. 如需在 Windows 一键部署隔离的本地离线解析运行时（含 Pandoc `3.9.0.2` 与 `Docling + RapidOCR` 权重），运行：
   ```powershell
   pwsh -NoProfile -File .\setup.ps1 doctor
   pwsh -NoProfile -File .\setup.ps1 install
   ```

## 三、中国大陆高校校园网与首发三校 WebVPN 配置

本工具仅适配中国大陆地区（`*.edu.cn`）高校，支持 `auto`（默认，先走校园网免探测直连，未获授权时自动转 WebVPN）、`campus`（仅校园网免认证直连）与 `webvpn` 三种模式。

### 1. 选择当前高校
```bash
# 安徽财经大学
python -m paper_search_school.cli setup --institution aufe

# 西南财经大学
python -m paper_search_school.cli setup --institution swufe

# 中南财经政法大学
python -m paper_search_school.cli setup --institution zuel
```

### 2. 浏览器连接与 Chrome 下载放行规则
- **复用已登录的 Chrome / Edge（推荐）**：以远程调试端口启动浏览器（如 `--remote-debugging-port=9222` 并指定专用 `--user-data-dir`）登录学校 WebVPN，设置：
  ```bash
  node dist/cli.js config set PAPER_SEARCH_BROWSER_ATTACH_URL http://127.0.0.1:9222
  ```
- **Chrome 不安全文件下载通配符**：当学校 WebVPN 通过 HTTP 端口代理数据库（如安财 `.vpn2.aufe.edu.cn:8118`）时，在 Chrome 地址栏打开 `chrome://settings/content/insecureContent`，在「允许显示不安全内容」添加对应通配符：
  - 安徽财经大学：`http://[*.]vpn2.aufe.edu.cn:8118`
  - 西南财经大学：`http://[*.]webvpn.swufe.edu.cn`
  - 中南财经政法大学：`http://[*.]vpn.zuel.edu.cn`
  Microsoft Edge 在实测中可直接下载，无需额外配置。

## 四、首次连通性自检

```bash
node dist/cli.js doctor --pretty
node dist/cli.js smoke --mock --pretty
```
确认 `lifecycle.scriptAvailable`、`lifecycle.pandocAvailable` 与 `zhipuKeyConfigured` 状态正常即可开始执行文献检索、下载、解析与写作任务。
