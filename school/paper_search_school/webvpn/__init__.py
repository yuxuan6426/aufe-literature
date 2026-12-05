"""中国大陆高校 WebVPN 路由子系统：URL 双向改写、门户会话超时恢复与 HTTP 不安全下载拦截诊断。

注意：本模块中的所有检查仅在 ``webvpn`` 认证链路上生效；
校园网免认证直连链路（``campus_direct``）不执行任何网络预探测、HTTP 下载拦截检查或门户超时轮询。
"""
from .insecure_download import (
    chrome_wildcard_for_url,
    detect_blocked_crdownload,
    insecure_download_diagnosis,
)
from .rewriter import (
    from_webvpn_url,
    is_webvpn_proxy_url,
    to_webvpn_candidates,
    to_webvpn_url,
    wrdvpn_decode_host,
    wrdvpn_encode_host,
)
from .session import WebVpnSessionTracker, is_portal_login_url, session_tracker

__all__ = [
    "WebVpnSessionTracker",
    "chrome_wildcard_for_url",
    "detect_blocked_crdownload",
    "from_webvpn_url",
    "insecure_download_diagnosis",
    "is_portal_login_url",
    "is_webvpn_proxy_url",
    "session_tracker",
    "to_webvpn_candidates",
    "to_webvpn_url",
    "wrdvpn_decode_host",
    "wrdvpn_encode_host",
]
