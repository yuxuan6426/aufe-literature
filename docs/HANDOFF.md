# 安财学术文献 Skill 维护交接

2026 年 12 月 2 日。维护源在私有仓库的 `main`。本轮覆盖 Windows x64 和 Edge。当前版本适用于校内邀测试用，接收端的学生设备验收以实际回执为准。

## 在新设备接手

1. 用有仓库访问权的 GitHub 账号克隆或更新 `main`。从仓库根目录打开 Codex，按 [安装手册](INSTALL.md) 运行 `setup.ps1 install` 或 `setup.ps1 update`，再运行 `setup.ps1 doctor` 核对 `local_ready` 和实际绑定的 `workspace`。
2. 在诊断显示的工作区 `.env` 填写智谱开放平台标准 API Key。用 `zhipu_ocr_key` 确认配置生效。在 Edge 里连接 Codex 扩展并登录安财 WebVPN。会话超时后从原浏览器恢复，验证码或二次验证由账号本人完成。
3. 用 [CVPR 样例来源清单](examples/cvpr-2026-sources.json) 中的 FastRef 公开 PDF 做短测。按 [任务接口](../skill/references/inputs.md) 收录并核对原件，用 `parse JOB PAPER_ID --pages 5` 验证本地解析。获准传云时再运行 `parse JOB PAPER_ID --allow-cloud --pages 5`。核对表 1、式（8）、原页链接和调用回执。
4. 从安财馆藏用 Edge 做一次真实下载并收录。记录实际浏览器、数据库、论文身份、下载完成状态、PDF 页数和文件哈希。然后按 [维护手册](MAINTENANCE.md) 跑测试并完成受影响功能的实测。

换设备时重新安装运行时。实际论文、工作区和凭据按本地授权范围迁移。仓库分发空白 `.env.example`、公开文献链接及可分享的验收结果。

## 本轮通过项

| 环节 | 实测结果 |
| --- | --- |
| Edge 与安财 WebVPN | 经 SpringerLink 成功下载并核对两篇样本，分别为 21 页和 22 页。收录流程按浏览器完成记录绑定身份与 SHA-256。 |
| 多来源综述 | CVF Open Access、arXiv、Crossref、DataCite、SpringerLink、MDPI 分别提供全文、元数据或检索线索。最终收录 7 篇，综述有 32 个原页链接，覆盖 18 个不同的页码位置。 [综述成稿](examples/cvpr-2026-few-shot-anomaly-detection.md) |
| 智谱 GLM-OCR | `--allow-cloud` 只调用 `glm-ocr`，普通 `parse` 走本地。FastRef 第 5 页真实调用通过，核对了表 1 的三项 AUROC、四行表格及式（8）的合并。复跑命中已有检查点。 |
| 国标与学生流程 | GB/T 7714—2025 两种体例用已核验的 arXiv 题录验证了 `[PP/OL]`、版本号和日期。26 项离线测试、APA 7 与 IEEE 官方示例检查以及 PLOS 学生流程回归通过。 |
| 安装与更新 | 最新工作区下的安装更新通过。同机使用缓存运行时验证了隔离安装、空白 Key 模板和命令入口。 |

## 待在接收端复核

- **学生设备首装。** 选择有本机 Edge、安财会话以及自有 Key 的设备，从同一个提交全新安装。按上一节的短测记录依赖、模型、下载及实际云端回执。
- **IEEE Xplore。** Edge 本次可见 IEEE ASPP 馆藏入口，跳转受到连接器的 URL 策略限制。继续按 [馆藏流程](../skill/references/databases.md) 从校方授权入口复测并登记结果。
- **标准自动查新。** 本机 Python 请求出现 TLS 证书校验失败，回执记录该原因。需要继续排版时，先核对 [国家标准现行信息](https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=C6CE52E55AC09B9C79A20AEA77CEDD14)，再按 [格式与版本](../skill/references/formats.md) 选择已验证的版本。

实测范围、历史浏览器现象和恢复步骤见 [验收记录](VALIDATION.md)。
