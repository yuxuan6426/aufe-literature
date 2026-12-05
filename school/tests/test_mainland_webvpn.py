"""Unit tests for Mainland China university campus_direct + WebVPN routes (aufe, swufe, zuel) and Edge/CDP backend."""
from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from paper_search_school.browser import backend as browser_backend
from paper_search_school.config import DEFAULT_CONFIG, update_config
from paper_search_school.engine import bridge
from paper_search_school.schools import lookup, saved
from paper_search_school.webvpn import (
    WebVpnSessionTracker,
    chrome_wildcard_for_url,
    detect_blocked_crdownload,
    from_webvpn_url,
    insecure_download_diagnosis,
    is_portal_login_url,
    is_webvpn_proxy_url,
    to_webvpn_candidates,
    to_webvpn_url,
    wrdvpn_decode_host,
    wrdvpn_encode_host,
)


class TestMainlandSchoolsRegistry:
    def test_launch_three_schools_lookup(self):
        aufe = lookup.find("安徽财经大学").school
        assert aufe is not None and aufe.code == "aufe"
        assert aufe.domain == "aufe.edu.cn"
        assert aufe.webvpn["chrome_insecure_download_pattern"] == "http://[*.]vpn2.aufe.edu.cn:8118"
        assert lookup.find("安财").school == aufe
        assert lookup.find("vpn.aufe.edu.cn").school == aufe

        swufe = lookup.find("西财").school
        assert swufe is not None and swufe.code == "swufe"
        assert swufe.webvpn["portal_url"] == "https://webvpn.swufe.edu.cn"

        zuel = lookup.find("中南财经政法大学").school
        assert zuel is not None and zuel.code == "zuel"
        assert lookup.find("中南大").school == zuel
        assert "ids.zuel.edu.cn" in zuel.login_hosts

    def test_non_mainland_schools_rejected(self):
        for query in ("harvard.edu", "ox.ac.uk", "hku.edu.hk", "ntu.edu.tw", "um.edu.mo", "香港大学", "台湾大学"):
            res = lookup.find(query)
            assert res.school is None
            assert res.unsupported, f"Expected {query} to be marked unsupported"

    def test_federations_module_removed(self):
        with pytest.raises(ModuleNotFoundError):
            import paper_search_school.federations  # noqa: F401

    def test_retired_federation_keys_rejected(self):
        for retired in ("carsi_enabled", "publisher_institution_federation"):
            assert retired not in DEFAULT_CONFIG
            with pytest.raises(ValueError, match="no longer used"):
                update_config(retired, "true")


class TestWebVpnUrlRewriting:
    def test_aufe_host_suffix_roundtrip(self):
        aufe = lookup.by_code("aufe")
        assert aufe is not None
        orig = "https://link.springer.com/article/10.1007/s00181-024-02555-0?foo=1"
        candidates = to_webvpn_candidates(orig, aufe.webvpn)
        assert candidates[0] == "http://link-springer-com-s.vpn2.aufe.edu.cn:8118/article/10.1007/s00181-024-02555-0?foo=1"
        assert "http://link-springer-com.vpn2.aufe.edu.cn:8118/article/10.1007/s00181-024-02555-0?foo=1" in candidates
        for proxy in candidates:
            assert is_webvpn_proxy_url(proxy, aufe.webvpn)
            assert from_webvpn_url(proxy, aufe.webvpn) == orig

    def test_hyphenated_domain_host_suffix_roundtrip(self):
        aufe = lookup.by_code("aufe")
        assert aufe is not None
        orig = "https://www-tandfonline-com.example-pub.org/doi/pdf/10.1080/12345"
        proxy = to_webvpn_url(orig, aufe.webvpn)
        assert from_webvpn_url(proxy, aufe.webvpn) == orig

    def test_swufe_and_zuel_wrdvpn_roundtrip(self):
        token = wrdvpn_encode_host("www.sciencedirect.com")
        assert token.startswith("77726476706e69737468656265737421")
        assert wrdvpn_decode_host(token) == "www.sciencedirect.com"

        for school_code in ("swufe", "zuel"):
            school = lookup.by_code(school_code)
            assert school is not None
            orig = "https://www.sciencedirect.com/science/article/pii/S0304405X24000011"
            proxy = to_webvpn_url(orig, school.webvpn)
            assert is_webvpn_proxy_url(proxy, school.webvpn)
            assert from_webvpn_url(proxy, school.webvpn) == orig


class TestWebVpnSessionAndInsecureDownload:
    def test_portal_login_detection_and_idle_timeout(self):
        aufe = lookup.by_code("aufe")
        swufe = lookup.by_code("swufe")
        zuel = lookup.by_code("zuel")
        assert aufe and swufe and zuel

        assert is_portal_login_url("https://vpn.aufe.edu.cn/portal/#!/login", aufe.webvpn, aufe.login_hosts)
        assert is_portal_login_url("https://ids.zuel.edu.cn/authserver/login?service=x", zuel.webvpn, zuel.login_hosts)
        assert is_portal_login_url("https://webvpn.swufe.edu.cn/login", swufe.webvpn, swufe.login_hosts)
        assert not is_portal_login_url("http://link-springer-com-s.vpn2.aufe.edu.cn:8118/article/10.1007/x", aufe.webvpn, aufe.login_hosts)

        tracker = WebVpnSessionTracker()
        tracker.mark_active("aufe", timestamp=100.0)
        assert not tracker.is_idle_expired("aufe", 300, now_ts=350.0)
        assert tracker.is_idle_expired("aufe", 300, now_ts=401.0)

    def test_chrome_insecure_download_diagnosis(self, tmp_path: Path):
        aufe = lookup.by_code("aufe")
        assert aufe is not None
        cr = tmp_path / "paper.pdf.crdownload"
        cr.write_bytes(b"partial")
        found = detect_blocked_crdownload(tmp_path)
        assert found == [str(cr)]
        diag = insecure_download_diagnosis(
            "http://link-springer-com-s.vpn2.aufe.edu.cn:8118/content/pdf/10.1007/x.pdf",
            aufe.webvpn,
            browser_name="Google Chrome",
            pending_files=found,
        )
        assert diag["error_type"] == "webvpn_http_download_blocked"
        assert diag["wildcard_pattern"] == "http://[*.]vpn2.aufe.edu.cn:8118"
        assert "chrome://settings/content/insecureContent" in diag["agent_hint"]
        assert chrome_wildcard_for_url("http://x.webvpn.swufe.edu.cn/a.pdf") == "http://[*.]webvpn.swufe.edu.cn"


class TestCampusDirectZeroProbeAndAutoFallback:
    def test_auto_tries_campus_direct_then_webvpn(self, tmp_path: Path):
        cfg = dict(DEFAULT_CONFIG)
        aufe = lookup.by_code("aufe")
        assert aufe is not None
        lookup.save(cfg, aufe)
        cfg["access_mode"] = "auto"

        calls: list[str] = []

        def fake_browser_download(doi, output_path, config, profile, article_url="", *, route_mode="", school=None):
            calls.append(f"{route_mode}:{school.code if school else 'none'}")
            if route_mode == "campus_direct":
                return {
                    "success": False,
                    "identifier": doi,
                    "source": "institutional:campus_direct",
                    "error_type": "paywall",
                    "reason": "campus_direct_no_access",
                    "action": "review_entitlement",
                }
            output_path.write_bytes(b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF")
            return {
                "success": True,
                "identifier": doi,
                "doi": doi,
                "file": str(output_path),
                "source": f"institutional:webvpn:{school.code}:springer",
            }

        with (
            patch.object(bridge, "_resolve_doi", return_value="https://link.springer.com/article/10.1007/s00181-024-02555-0"),
            patch.object(bridge, "_try_browser_batch_download", side_effect=fake_browser_download),
        ):
            out = tmp_path / "out.pdf"
            res = bridge.try_institutional("10.1007/s00181-024-02555-0", out, cfg)

        assert calls == ["campus_direct:none", "webvpn:aufe"]
        assert res is not None and res["success"] is True
        assert res["source"] == "institutional:webvpn:aufe:springer"

    def test_campus_mode_skips_webvpn_completely(self, tmp_path: Path):
        cfg = dict(DEFAULT_CONFIG)
        aufe = lookup.by_code("aufe")
        assert aufe is not None
        lookup.save(cfg, aufe)
        cfg["access_mode"] = "campus"

        calls: list[str] = []

        def fake_browser_download(doi, output_path, config, profile, article_url="", *, route_mode="", school=None):
            calls.append(route_mode)
            return {
                "success": False,
                "identifier": doi,
                "source": "institutional:campus_direct",
                "error_type": "paywall",
                "reason": "campus_direct_no_access",
                "action": "review_entitlement",
            }

        with (
            patch.object(bridge, "_resolve_doi", return_value="https://link.springer.com/article/10.1007/s00181-024-02555-0"),
            patch.object(bridge, "_try_browser_batch_download", side_effect=fake_browser_download),
        ):
            res = bridge.try_institutional("10.1007/s00181-024-02555-0", tmp_path / "out.pdf", cfg)

        assert calls == ["campus_direct"]
        assert res is not None and res["success"] is False


class TestBrowserAttachAndEdgeResolution:
    def test_attach_url_auto_selects_attach_backend(self):
        cfg = {"browser_backend": "chrome", "browser_attach_url": "http://127.0.0.1:9222"}
        assert browser_backend.resolve_backend(cfg) == browser_backend.BACKEND_ATTACH

    def test_prefer_edge_selects_edge_when_installed(self, tmp_path: Path):
        fake_edge = tmp_path / "msedge.exe"
        fake_edge.write_bytes(b"MZ")
        cfg = {"browser_backend": "chrome", "browser_prefer_edge": True, "edge_executable": str(fake_edge)}
        assert browser_backend.find_edge(cfg) == fake_edge
        assert browser_backend.resolve_backend(cfg) == browser_backend.BACKEND_EDGE
