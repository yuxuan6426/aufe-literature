# 安财馆藏浏览器流程

校内网络访问学术数据库直接走 HTTPS；校外访问从 [安财 WebVPN](https://vpn.aufe.edu.cn/portal/#!/service) 打开「图书馆数字资源」，以当前会话显示的订购与访问入口为准（目录参考 `../assets/databases.json`）。检索与单篇下载在用户选定的 Chrome 或 Edge 连接器内沿馆藏页面控件完成。

## 浏览器与 WebVPN 下载配置

### Chrome 的 WebVPN 通配符下载权限

通过安财 WebVPN 访问各学术数据库时，前端入口域名不同，但代理地址统一以校园网域名加端口结尾（如 `.vpn2.aufe.edu.cn:8118`）。Edge 浏览器在实测中可直接下载；Chrome 浏览器默认会因站点未开启「不安全文件下载」权限而拦截 HTTP 代理下载（表现为「已阻止不安全的下载」或停留在 `.crdownload`）。

在连接同一会话的 Chrome 中打开 `chrome://settings/content/insecureContent`，在「不安全内容 / 允许显示不安全内容」点击「添加」，填入通配符规则：

```text
http://[*.]vpn2.aufe.edu.cn:8118
```

该通配符一次配置即可覆盖同域 8118 端口下的各个数据库代理站点。配置完成后回到馆藏题录页点击下载，核对本机落盘的新 PDF 页数与 SHA-256。需要恢复默认策略时直接移除该条规则。 [Chromium 规则格式](https://chromium.googlesource.com/chromium/src/+/refs/heads/main/components/content_settings/core/common/content_settings_pattern.h)

### SpringerLink 的 Cookie 提示与页面拦截

- **Cookie 浮层**：打开 SpringerLink 等题录页后，先检查底部 Cookie 横幅或遮罩是否盖住 `Download PDF`。可见时优先点击拒绝可选 Cookie（或按用户偏好选择），确认遮罩消失且 `Download PDF` 可接收点击后再发起下载。
- **广告过滤与普通弹窗**：若扩展拦截馆藏搜索框或弹窗拦截阻止打开论文窗口，向用户说明目标站点与拟调整的站点级开关，获确认后仅为当前馆藏域名放行并复验原操作。

## 会话恢复

安财 WebVPN 闲置约 5 分钟可能超时退回登录页。每批操作前确认门户会话有效：

1. 会话过期时切回原 Chrome 或 Edge 窗口，在 `vpn.aufe.edu.cn` 恢复登录；验证码或二次验证由本人完成。
2. 门户重新显示「图书馆数字资源」后，从门户重新进入目标数据库（避免直接复用带过期参数的旧标签页链接），结合本地下载目录与台账断点继续。

## 下载状态与续跑

根据论文 DOI 或稳定题录地址生成小写字母、数字与连字符组成的 `download_id`，用 `browser-download` 跟踪状态：

| 浏览器状态 | 处理方式 |
| --- | --- |
| 退回 WebVPN 登录页或提示需机构授权 | 在原浏览器恢复安财 WebVPN 登录，从图书馆入口重新打开目标题录。 |
| Cookie 横幅或弹窗拦截遮挡下载控件 | 关闭页面 Cookie 浮层，或在用户确认后放行当前站点的弹窗权限并重试。 |
| 下载进行中或尚未落盘 | 记录 `pending`，检查同一浏览器的下载列表与下载目录（部分数据库如 SpringerLink 可能需数分钟完成传输），状态明确后再决定是否重提。 |
| Chrome 提示「已阻止不安全的下载」 | 记录 `blocked`。校外 WebVPN 场景按上文配置 `http://[*.]vpn2.aufe.edu.cn:8118` 通配符后重试；校园网环境优先走校内直连 HTTPS 入口。 |
| 原浏览器显示下载完成 | 记录 `completed` 及本地 PDF 绝对路径，调用 `adopt --download-id` 校验哈希、生成按规范重命名的原件并更新下载清单。 |

即使后续 WebVPN 会话超时，已完成下载并通过文件头与哈希校验的本地 PDF 仍可直接收录。仅存在 `.crdownload` 临时文件时保持未完成状态。

## 馆藏可用性抽查与节流

使用 `pilot-record`、`pilot-claim`、`pilot-finish` 与 `pilot-report` 维护多数据库抽查与并发节流：

1. 依次核对入口跳转、检索提交、题录详情与单篇 PDF 下载，按实际完成阶段记录结果。
2. 自动化或批量抽查默认最多 2 个供应商并发、同供应商串行且操作间隔不少于 60 秒（同平台子库如 EBSCO 与 EconLit、超星发现与超星期刊共享配额）。遇到验证码、限流或会话过期时自动暂停对应通道，恢复并登记 `pilot-recover` 后继续。
