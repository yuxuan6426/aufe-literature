"""WebVPN HTTP 代理不安全文件下载拦截检测与 Chrome 通配符规则生成（仅限 WebVPN 链路）。

校园网免认证直连走原生 HTTPS，不触发此类拦截，也不调用本模块。
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

CHROMIUM_SETTINGS_URL = "chrome://settings/content/insecureContent"


def chrome_wildcard_for_url(proxy_url: str, webvpn_cfg: dict[str, Any] | None = None) -> str:
    """Return the Chromium insecureContent wildcard pattern for a WebVPN HTTP proxy origin."""
    configured = str((webvpn_cfg or {}).get("chrome_insecure_download_pattern") or "").strip()
    parts = urlsplit(str(proxy_url or "").strip())
    host = (parts.hostname or "").lower()
    port_suffix = f":{parts.port}" if parts.port else ""

    if webvpn_cfg:
        suffix = str(webvpn_cfg.get("proxy_host_suffix") or "").strip().lower().lstrip(".")
        cfg_port = webvpn_cfg.get("proxy_port")
        if suffix and (not host or host == suffix or host.endswith("." + suffix)):
            p_str = port_suffix or (f":{int(cfg_port)}" if cfg_port else "")
            return f"http://[*.]{suffix}{p_str}"

    if host:
        m = re.search(r"((?:vpn\d*|webvpn)\.[a-z0-9-]+\.edu\.cn)$", host)
        if m:
            return f"http://[*.]{m.group(1)}{port_suffix}"
        if parts.scheme == "http":
            return f"http://{host}{port_suffix}"

    return configured or "http://[*.]vpn2.aufe.edu.cn:8118"


def detect_blocked_crdownload(download_dir: str | Path | None) -> list[str]:
    """List pending/blocked Chromium temporary download files (.crdownload / unconfirmed) in ``download_dir``."""
    if not download_dir:
        return []
    folder = Path(download_dir)
    if not folder.is_dir():
        return []
    found: list[str] = []
    for item in folder.iterdir():
        name_lower = item.name.lower()
        if name_lower.endswith(".crdownload") or re.match(r"^未确认\s*\d+\.crdownload$", item.name):
            found.append(str(item))
    return sorted(found)


def insecure_download_diagnosis(
    proxy_url: str,
    webvpn_cfg: dict[str, Any] | None = None,
    *,
    browser_name: str = "chrome",
    pending_files: list[str] | None = None,
) -> dict[str, Any]:
    """Structured diagnostic and user recovery instruction when Chrome blocks HTTP WebVPN PDF downloads."""
    pattern = chrome_wildcard_for_url(proxy_url, webvpn_cfg)
    is_edge = "edge" in (browser_name or "").lower()
    hint = (
        f"当前 WebVPN 代理通过 HTTP 传输文件，Chrome 默认拦截了不安全文件下载。"
        f"请在当前浏览器的 {CHROMIUM_SETTINGS_URL}「允许显示不安全内容」中添加通配符规则 `{pattern}` 后重试，"
        f"或改用 Microsoft Edge 浏览器连接。"
    )
    if is_edge:
        hint = f"检测到 WebVPN 下载未完成，请检查浏览器下载栏是否被拦截，必要时在站点权限中放行 `{pattern}`。"
    return {
        "error_type": "webvpn_http_download_blocked",
        "reason": "webvpn_http_download_blocked",
        "action": "allow_insecure_download",
        "settings_url": CHROMIUM_SETTINGS_URL,
        "wildcard_pattern": pattern,
        "browser": browser_name,
        "pending_crdownloads": list(pending_files or ()),
        "agent_hint": hint,
    }
