# Windows 安装与首次配置

在 Windows x64 上使用 PowerShell 7 运行仓库根目录的 `setup.ps1`，完成独立 Python 3.12 运行时、依赖、Pandoc 3.9.0.2、本地后备模型及 Skill 目录绑定（首次下载约需预留 6 GB 空间）。

## 1. 安装与状态诊断

```powershell
pwsh -NoProfile -File .\setup.ps1 doctor
pwsh -NoProfile -File .\setup.ps1 install
pwsh -NoProfile -File .\setup.ps1 doctor
```

- 默认工作区为 `$env:LOCALAPPDATA\AUFE-Literature`；如需自定义路径，在每条命令中传入相同的 `-Workspace <路径>`。
- 更新已有安装时使用 `pwsh -NoProfile -File .\setup.ps1 update`（原 Skill 自动备份至同盘 `.aufe-skill-backups`）。若同时存在多个同名目录，通过 `-SkillPath` 指定目标加载位置。
- 查看 `doctor` 输出中的 `local_ready` 与 `zhipu_ocr_key` 状态。

## 2. 配置智谱 GLM-OCR API Key

解析链路默认优先使用智谱开放平台 `GLM-OCR`。打开 `doctor` 输出中 `workspace` 路径下的 `.env` 文件，填入完整标准 API Key：

```dotenv
ZHIPU_API_KEY=你的智谱开放平台标准Key
```

重新运行 `pwsh -NoProfile -File .\setup.ps1 doctor` 确认 `zhipu_ocr_key: true`。未配置 `ZHIPU_API_KEY` 时运行解析会收到明确提示，可补充 Key 或确认临时切换 `--provider local`。

## 3. 配置安财 WebVPN 与浏览器下载

连接 Chrome 或 Edge 扩展并登录 [安财 WebVPN](https://vpn.aufe.edu.cn/portal/#!/service)（校园网内可直接通过 HTTPS 访问馆藏）：

- **Edge 浏览器**：实测可直接通过安财 WebVPN 完成馆藏检索与 PDF 下载。
- **Chrome 浏览器**：校外经安财 WebVPN 访问各学术数据库时，链接结尾统一为校园网代理域名加端口，需开启「不安全文件下载」通配符例外：
  1. 在同一 Chrome 配置文件地址栏打开 `chrome://settings/content/insecureContent`。
  2. 在「不安全内容 / 允许显示不安全内容」点击「添加」，填入 `http://[*.]vpn2.aufe.edu.cn:8118`。
  3. 配置一次即可覆盖该端口下的全部馆藏数据库代理下载。详见 [安财馆藏浏览器流程](../skill/references/databases.md#chrome-的-webvpn-通配符下载权限)。

## 4. 首次连通性短测

将 `RUNNER` 替换为已安装 Skill 的 `scripts/run.ps1`，对已收录样例论文验证默认智谱 `GLM-OCR` 解析与显式本地解析：

```powershell
# 默认优先调用智谱 GLM-OCR
pwsh -NoProfile -File RUNNER parse JOB PAPER_ID --pages 5

# 显式指定本地解析后端
pwsh -NoProfile -File RUNNER parse JOB PAPER_ID --provider local --pages 5
```

核对生成的 `papers/<PAPER_ID>/document.md`、`论文原件/` 下按「`来源 - 年份 - 题名 - paper_id.pdf`」命名的文件，以及作业根目录的 `paper-manifest.md` 清单。
