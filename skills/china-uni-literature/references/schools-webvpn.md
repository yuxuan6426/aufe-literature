# 中国大陆高校校园网直连与 WebVPN 访问指南

本项目仅适配中国大陆地区（`*.edu.cn`）高校的机构订阅获取，保留两条最短有效链路：**校园网免认证直连（`campus_direct`）**与**基于 WebVPN 的认证链路（`webvpn`）**。

## 一、两条机构获取链路的职责与顺序

在 `access_mode = "auto"`（默认）下，公开与开放获取（OA）渠道未命中全文时按以下顺序执行：

1. **校园网免认证直连链路（`campus_direct`）**：
   - 浏览器直接打开出版商或数据库原生 HTTPS 页面。
   - **零预探测**：不进行前置网络/IP 探测，不挂载 HTTP 反代不安全下载拦截检测，也不轮询门户登录超时。
   - 当本机处于校园有线/无线网，或已运行学校系统级 VPN 客户端（出口 IP 已获授权）时，站点直接放行全文并完成首页身份核验（来源记为 `institutional:campus_direct:<publisher>`）。
   - 若仅在校内使用，可固定设为 `paper-search-school setup --access-mode campus`。
2. **基于 WebVPN 的认证链路（`webvpn`）**：
   - 当校外直连遇到付费墙且已配置中国大陆高校代码时自动启用（亦可设为 `--access-mode webvpn`）。
   - 自动维护门户会话活跃时间、重写目标学术网址（支持子域名端口反代 `host_suffix` 与瑞达/深信服路径加密反代 `wrdvpn`）、清理遮挡下载按钮的 Cookie 浮层，并监控 HTTP 反代下载拦截。

## 二、首发适配三所高校配置说明

通过 `paper-search-school setup --institution <代码或校名>`（或在配置中设置 `PAPER_SEARCH_UNIVERSITY`）切换当前高校：

| 高校名称 | 代码 | WebVPN 门户与认证入口 | 反代机制与浏览器注意事项 |
|---|---|---|---|
| 安徽财经大学 | `aufe` | `https://vpn.aufe.edu.cn/portal/#!/service`（`ids.aufe.edu.cn`） | 校园网子域名端口反代（`*.vpn2.aufe.edu.cn:8118`）；闲置约 5 分钟超时；Chrome 需一次性放行 `http://[*.]vpn2.aufe.edu.cn:8118`，Microsoft Edge 可直接下载 |
| 西南财经大学 | `swufe` | `https://webvpn.swufe.edu.cn`（兼容 `http://webvpn.swufe.edu.cn`） | 统一身份认证登录后由「BS应用」进入图书馆在线数字资源；支持 `wrdvpn` 路径重写与门户导航；若遇 Chrome 拦截可放行 `http://[*.]webvpn.swufe.edu.cn` |
| 中南财经政法大学 | `zuel` | 主入口 `https://vpn.zuel.edu.cn`，网页 WebVPN 候选 `https://webvpn.zuel.edu.cn` / `https://webvpn.zuel.edu.cn:4430`（`ids.zuel.edu.cn`） | 若已启动学校 VPN 客户端接入 `vpn.zuel.edu.cn`，出口 IP 直接命中 `campus_direct` 免认证直连；纯浏览器门户会话走 `webvpn` 链路 |

如需为其他中国大陆 `*.edu.cn` 高校自定义 WebVPN 入口，可在 `paper-search-school` 的 `config.json` 中填写 `custom_mainland_schools`；非中国大陆高校域名不予支持。

## 三、浏览器驱动方式（CDP 附着优先 + 独立窗口并行）

1. **默认推荐：CDP 附着用户已登录的 Chrome / Microsoft Edge（`attach`）**
   - 配置 `PAPER_SEARCH_BROWSER_ATTACH_URL=http://127.0.0.1:9222`（或在浏览器 `edge://inspect/#remote-debugging` / `chrome://inspect/#remote-debugging` 开启远程调试并启用自动发现）。
   - 程序仅操作自己新建的标签页，不触碰也不关闭用户原有标签页，直接复用已登录的学校 WebVPN 会话。
2. **可选批量模式：Patchright 独立浏览器窗口（`chrome` / `edge`）**
   - 使用独立 Profile 目录启动本机 Chrome 或 Edge（设置 `browser_prefer_edge=true` 可优先用 Edge），支持单次登录多窗口并行批量下载。

## 四、WebVPN 专属异常处理

### 1. Chrome 的 HTTP 反代「不安全文件下载」拦截
部分高校 WebVPN 反代（如安财 `:8118` 端口）通过 `http://` 传输 PDF。当 CDP 响应流已直接捕获 `%PDF-` 字节时程序会自动落盘，不受下载栏影响；若站点仅触发浏览器附件下载且被 Chrome 拦截（停留在 `.crdownload` 或报 `webvpn_http_download_blocked`）：
- 在同一 Chrome 打开 `chrome://settings/content/insecureContent`；
- 在「允许显示不安全内容」中添加诊断提示给出的学校通配符（如 `http://[*.]vpn2.aufe.edu.cn:8118`），配置一次即覆盖同域端口下所有数据库；
- 或切换至 Microsoft Edge 执行 WebVPN 下载。

### 2. SpringerLink 等站点的 Cookie 浮层遮挡
进入题录页后程序会自动调用 `_dismiss_cookie_banners` 关闭底部遮挡 `Download PDF` 的 Cookie 提示框；在人工辅助浏览时，同样先确认浮层消失且下载按钮可点击后再触发下载。

### 3. 门户闲置超时与断点恢复
当 WebVPN 会话超过学校闲置阈值或跳转回统一身份认证页时，批次队列自动暂停并提示用户在原浏览器窗口重新登录。登录恢复后程序总是从 `portal_url` 重新生成新鲜代理链接进入目标库，避免直接刷新带过期票据的旧标签页地址。

### 4. 中文数据库馆藏浏览器下载登记
对于中国知网（CNKI）、万方、维普、北大法宝等中文馆藏库，在已登录 WebVPN 或校园网浏览器中检索并下载 PDF 后，使用生命周期回执登记并接入 `paper-search adopt` 完成哈希校验、统一重命名与阅读包解析。
