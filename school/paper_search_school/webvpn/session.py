"""WebVPN 门户登录识别与闲置会话超时管理（仅在 WebVPN 链路上调用，校园网直连不启用）。"""
from __future__ import annotations

import re
import threading
import time
from typing import Any
from urllib.parse import urlsplit

_PORTAL_LOGIN_PATH_RE = re.compile(
    r"(?:/authserver/login|/cas/login|/sso/login|/por/login|/users/sign_in|/login(?:/|$|\?)|#!/login)",
    re.I,
)


def is_portal_login_url(url: str, school_webvpn: dict[str, Any] | None = None, login_hosts: tuple[str, ...] = ()) -> bool:
    """Return True if ``url`` is a university WebVPN or unified-authentication login page."""
    raw = str(url or "").strip()
    if not raw:
        return False
    parts = urlsplit(raw)
    host = (parts.hostname or "").lower()
    if not host:
        return False
    configured_hosts = {h.lower() for h in login_hosts if h}
    if school_webvpn:
        for key in ("portal_url", "fallback_portal_url"):
            val = str(school_webvpn.get(key) or "").strip()
            if val:
                ph = (urlsplit(val).hostname or "").lower()
                if ph:
                    configured_hosts.add(ph)
        for h in school_webvpn.get("login_hosts") or ():
            if str(h).strip():
                configured_hosts.add(str(h).strip().lower())

    full_path = f"{parts.path}?{parts.query}#{parts.fragment}"
    if host in configured_hosts:
        if _PORTAL_LOGIN_PATH_RE.search(full_path):
            return True
        if host.startswith(("ids.", "auth.", "cas.", "sso.", "passport.")):
            return True
    if host.endswith(".edu.cn") and _PORTAL_LOGIN_PATH_RE.search(full_path):
        return True
    return False


class WebVpnSessionTracker:
    """Thread-safe tracker of per-school WebVPN portal activity to detect idle expiration."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._last_active: dict[str, float] = {}

    def mark_active(self, school_code: str, timestamp: float | None = None) -> None:
        key = school_code.strip().lower()
        if not key:
            return
        with self._lock:
            self._last_active[key] = time.monotonic() if timestamp is None else float(timestamp)

    def clear(self, school_code: str | None = None) -> None:
        with self._lock:
            if school_code is None:
                self._last_active.clear()
            else:
                self._last_active.pop(school_code.strip().lower(), None)

    def is_idle_expired(self, school_code: str, idle_timeout_sec: int = 300, *, now_ts: float | None = None) -> bool:
        """Return True when a previously active WebVPN session has been idle past ``idle_timeout_sec``."""
        key = school_code.strip().lower()
        if not key or idle_timeout_sec <= 0:
            return False
        with self._lock:
            last = self._last_active.get(key)
        if last is None:
            return False
        current = time.monotonic() if now_ts is None else float(now_ts)
        return (current - last) >= idle_timeout_sec

    def last_active(self, school_code: str) -> float | None:
        with self._lock:
            return self._last_active.get(school_code.strip().lower())


session_tracker = WebVpnSessionTracker()
