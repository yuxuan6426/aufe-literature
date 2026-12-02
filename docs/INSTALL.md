# Windows 首次安装

使用 Windows x64 上的 Codex 打开已获授权的私有仓库版本。可在 GitHub 下载所给版本的源文件并解压后打开目录，也可用自己的 GitHub 凭据检出该版本。首次联网准备需要下载 Python、依赖及模型，建议预留 6 GB。

## 安装

```powershell
pwsh -NoProfile -File .\setup.ps1 doctor
pwsh -NoProfile -File .\setup.ps1 install
pwsh -NoProfile -File .\setup.ps1 doctor
```

使用 Codex 提供的 PowerShell 7 或系统已有的 PowerShell 7。默认工作区是用户 `LocalAppData` 下的 `AUFE-Literature`。换目录时每条命令使用相同的 `-Workspace`。查看诊断中的 `local_ready`。已有旧安装时使用 `update`。若已有两个同名 Skill，用 `-SkillPath` 选定实际加载目录。安装完成后在新 Codex 会话输入 `$aufe-literature`。如果技能列表未刷新，重新启动 Codex。从已核验的 Skill 路径调用 `scripts/run.ps1 --help`。

## 三项首次验收

1. **安财**。按 [官方扩展指引](https://learn.chatgpt.com/docs/chrome-extension) 连接 Chrome 或 Edge，复用已经登录的 [安财 WebVPN](https://vpn.aufe.edu.cn/portal/#!/service) 会话。Skill 从图书馆馆藏进入数据库，通过页面控件提交检索、打开题录并下载允许代理取得的单篇 PDF。复核机构身份、题录、页数和哈希，再交付按题录命名的原件。身份验证需要本人操作时，在原标签页完成后由 Skill 继续。
2. **本地**。用上一步收录的 PDF 先解析一页版面较丰富的原文，核对公式、表格、页码链接和 PDF 哈希。独立解析诊断可使用本机已有、已授权的样例 PDF。未识别块保留待核标记。
3. **智谱 GLM-OCR**。在安装诊断显示的 `workspace` 目录内，将智谱开放平台的标准 API Key 填入 `.env` 的 `ZHIPU_API_KEY`。选一页可提交给第三方的样例，运行 `--allow-cloud --pages 5`，其中 `5` 是样例的原 PDF 页码。核对原页、模型回执和输出文件。状态不明的调用先查回执或用量。

代理可运行这些命令复验。将 `RUNNER` 换成已安装 Skill 的 `scripts/run.ps1`，将 `JOB`、`PAPER_ID` 换成实际任务路径和 `adopt` 返回的标识。

```powershell
pwsh -NoProfile -File RUNNER parse JOB PAPER_ID --pages 5
pwsh -NoProfile -File RUNNER parse JOB PAPER_ID --allow-cloud --pages 5
```

本地功能可以先使用。完整首测同时检查安财与 [GLM-OCR](../skill/references/parsing.md)。出版物 PDF 与真实回执保存在个人任务目录。

## Edge 的馆藏验收范围

Edge 已通过安财 WebVPN 的 SpringerLink 单篇下载验收。IEEE ASPP 的跳转在测试设备上被浏览器连接器拦截。遇到同类提示时，按 [馆藏下载状态](../skill/references/databases.md#下载状态与续跑) 记录当前库的入口和断点。用户可在原 Edge 窗口沿校方授权入口继续，文件完成后由 Skill 复核和收录。馆藏覆盖以各库实际下载结果为准。 [新设备实测](VALIDATION.md#edge-与智谱-glm-ocr-实测)

## Chrome 的安财代理下载设置

安财馆藏通过 HTTP 代理下载时，Chrome 可能要求额外确认。如果确认使用这条校园线路，可在连接 Codex 的同一个 Chrome 配置文件中进入 `chrome://settings/content/insecureContent`，在「允许显示不安全内容」下[添加一条安财代理通配符](../skill/references/databases.md#chrome-的校园-http-下载例外)。这项设置可以从同一页面撤回。

设置完成后，由 Skill 用 Chrome 连接器在 WebVPN 的馆藏题录页点击一次下载，并核对新保存的 PDF。以 [真实馆藏复测记录](VALIDATION.md#通配符覆盖与重启后复测) 判断当前可用范围。

## 恢复与重试

- SpringerLink 题录页出现 Cookie 提示时，由 Skill 先处理提示，确认 `Download PDF` 可以点击，再提交下载。见 [SpringerLink 的 Cookie 提示](../skill/references/databases.md#springerlink-的-cookie-提示)。
- 广告或弹窗拦截影响馆藏操作时，Skill 说明本站的具体调整，并在用户确认后代办和复验。浏览器下载警告和断点恢复按 [馆藏下载状态](../skill/references/databases.md#下载状态与续跑) 操作。
- 安装依赖或模型的下载中断时，在同一工作区重跑原安装命令。优先诊断官方来源可达性、文件校验和磁盘空间，保留失败步骤与错误。
- 工作区放错位置时先找到已安装 Skill 的绑定目录。保留论文和 `.env`，按明确的新目标重建运行时。凭据和浏览器会话由本人配置。
- 学校入口、套餐或站点许可需要本人处理时，继续其他可验环节，并把尚待验证的环节留在验收单。
