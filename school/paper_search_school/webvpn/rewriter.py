"""WebVPN 双向 URL 转换器：支持校园网子域名端口反代（host_suffix）与瑞达/深信服路径加密反代（wrdvpn）。"""
from __future__ import annotations

import re
from typing import Any
from urllib.parse import urlsplit, urlunsplit

DEFAULT_WRDVPN_KEY = b"wrdvpnisthebest!"
DEFAULT_WRDVPN_IV = b"wrdvpnisthebest!"

# Standard FIPS-197 AES S-Box & Rcon for dependency-free AES-128-CFB-128 (wrdvpn URL codec)
_SBOX = (
    0x63, 0x7C, 0x77, 0x7B, 0xF2, 0x6B, 0x6F, 0xC5, 0x30, 0x01, 0x67, 0x2B, 0xFE, 0xD7, 0xAB, 0x76,
    0xCA, 0x82, 0xC9, 0x7D, 0xFA, 0x59, 0x47, 0xF0, 0xAD, 0xD4, 0xA2, 0xAF, 0x9C, 0xA4, 0x72, 0xC0,
    0xB7, 0xFD, 0x93, 0x26, 0x36, 0x3F, 0xF7, 0xCC, 0x34, 0xA5, 0xE5, 0xF1, 0x71, 0xD8, 0x31, 0x15,
    0x04, 0xC7, 0x23, 0xC3, 0x18, 0x96, 0x05, 0x9A, 0x07, 0x12, 0x80, 0xE2, 0xEB, 0x27, 0xB2, 0x75,
    0x09, 0x83, 0x2C, 0x1A, 0x1B, 0x6E, 0x5A, 0xA0, 0x52, 0x3B, 0xD6, 0xB3, 0x29, 0xE3, 0x2F, 0x84,
    0x53, 0xD1, 0x00, 0xED, 0x20, 0xFC, 0xB1, 0x5B, 0x6A, 0xCB, 0xBE, 0x39, 0x4A, 0x4C, 0x58, 0xCF,
    0xD0, 0xEF, 0xAA, 0xFB, 0x43, 0x4D, 0x33, 0x85, 0x45, 0xF9, 0x02, 0x7F, 0x50, 0x3C, 0x9F, 0xA8,
    0x51, 0xA3, 0x40, 0x8F, 0x92, 0x9D, 0x38, 0xF5, 0xBC, 0xB6, 0xDA, 0x21, 0x10, 0xFF, 0xF3, 0xD2,
    0xCD, 0x0C, 0x13, 0xEC, 0x5F, 0x97, 0x44, 0x17, 0xC4, 0xA7, 0x7E, 0x3D, 0x64, 0x5D, 0x19, 0x73,
    0x60, 0x81, 0x4F, 0xDC, 0x22, 0x2A, 0x90, 0x88, 0x46, 0xEE, 0xB8, 0x14, 0xDE, 0x5E, 0x0B, 0xDB,
    0xE0, 0x32, 0x3A, 0x0A, 0x49, 0x06, 0x24, 0x5C, 0xC2, 0xD3, 0xAC, 0x62, 0x91, 0x95, 0xE4, 0x79,
    0xE7, 0xC8, 0x37, 0x6D, 0x8D, 0xD5, 0x4E, 0xA9, 0x6C, 0x56, 0xF4, 0xEA, 0x65, 0x7A, 0xAE, 0x08,
    0xBA, 0x78, 0x25, 0x2E, 0x1C, 0xA6, 0xB4, 0xC6, 0xE8, 0xDD, 0x74, 0x1F, 0x4B, 0xBD, 0x8B, 0x8A,
    0x70, 0x3E, 0xB5, 0x66, 0x48, 0x03, 0xF6, 0x0E, 0x61, 0x35, 0x57, 0xB9, 0x86, 0xC1, 0x1D, 0x9E,
    0xE1, 0xF8, 0x98, 0x11, 0x69, 0xD9, 0x8E, 0x94, 0x9B, 0x1E, 0x87, 0xE9, 0xCE, 0x55, 0x28, 0xDF,
    0x8C, 0xA1, 0x89, 0x0D, 0xBF, 0xE6, 0x42, 0x68, 0x41, 0x99, 0x2D, 0x0F, 0xB0, 0x54, 0xBB, 0x16,
)
_RCON = (0x00, 0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80, 0x1B, 0x36)


def _xtime(a: int) -> int:
    return (((a << 1) ^ 0x1B) & 0xFF) if (a & 0x80) else (a << 1)


def _aes128_expand_key(key: bytes) -> list[list[int]]:
    if len(key) != 16:
        raise ValueError("AES-128 key must be 16 bytes.")
    words = [list(key[i : i + 4]) for i in range(0, 16, 4)]
    for i in range(4, 44):
        temp = list(words[i - 1])
        if i % 4 == 0:
            temp = [_SBOX[temp[1]] ^ _RCON[i // 4], _SBOX[temp[2]], _SBOX[temp[3]], _SBOX[temp[0]]]
        words.append([words[i - 4][j] ^ temp[j] for j in range(4)])
    return [[words[r * 4 + c][row] for c in range(4) for row in range(4)] for r in range(11)]


def _aes128_encrypt_block(block: bytes, round_keys: list[list[int]]) -> bytes:
    s = [block[i] ^ round_keys[0][i] for i in range(16)]
    for r in range(1, 10):
        s = [_SBOX[b] for b in s]
        s = [
            s[0], s[5], s[10], s[15],
            s[4], s[9], s[14], s[3],
            s[8], s[13], s[2], s[7],
            s[12], s[1], s[6], s[11],
        ]
        out = [0] * 16
        for c in range(4):
            idx = c * 4
            a0, a1, a2, a3 = s[idx], s[idx + 1], s[idx + 2], s[idx + 3]
            t = a0 ^ a1 ^ a2 ^ a3
            out[idx] = a0 ^ t ^ _xtime(a0 ^ a1)
            out[idx + 1] = a1 ^ t ^ _xtime(a1 ^ a2)
            out[idx + 2] = a2 ^ t ^ _xtime(a2 ^ a3)
            out[idx + 3] = a3 ^ t ^ _xtime(a3 ^ a0)
        s = [out[i] ^ round_keys[r][i] for i in range(16)]
    s = [_SBOX[b] for b in s]
    s = [
        s[0], s[5], s[10], s[15],
        s[4], s[9], s[14], s[3],
        s[8], s[13], s[2], s[7],
        s[12], s[1], s[6], s[11],
    ]
    return bytes(s[i] ^ round_keys[10][i] for i in range(16))


def _cfb128_crypt(data: bytes, key: bytes, iv: bytes, *, decrypt: bool) -> bytes:
    rks = _aes128_expand_key(key)
    feedback = bytearray(iv)
    result = bytearray()
    for offset in range(0, len(data), 16):
        chunk = data[offset : offset + 16]
        keystream = _aes128_encrypt_block(bytes(feedback), rks)
        transformed = bytes(chunk[i] ^ keystream[i] for i in range(len(chunk)))
        result.extend(transformed)
        if len(chunk) == 16:
            feedback[:] = chunk if decrypt else transformed
    return bytes(result)


def wrdvpn_encode_host(host: str, key: bytes = DEFAULT_WRDVPN_KEY, iv: bytes = DEFAULT_WRDVPN_IV) -> str:
    """Encode hostname into wrdvpn hex token: ``<iv.hex()><cipher.hex()>``."""
    raw = host.strip().lower().encode("utf-8")
    cipher = _cfb128_crypt(raw, key, iv, decrypt=False)
    return iv.hex() + cipher.hex()


def wrdvpn_decode_host(token_hex: str, key: bytes = DEFAULT_WRDVPN_KEY) -> str:
    """Decode wrdvpn hex token ``<iv_hex_32><cipher_hex>`` back to plain hostname."""
    clean = token_hex.strip().lower()
    if len(clean) <= 32 or len(clean) % 2 != 0 or not re.fullmatch(r"[0-9a-f]+", clean):
        raise ValueError("Invalid wrdvpn host token.")
    iv = bytes.fromhex(clean[:32])
    cipher = bytes.fromhex(clean[32:])
    return _cfb128_crypt(cipher, key, iv, decrypt=True).decode("utf-8")


# --------------------------------------------------------------------------- Host-suffix codec

def _encode_dashed_host(host: str, scheme: str, port: int | None) -> tuple[str, str]:
    """Encode publisher host into Sangfor/campus dashed subdomain labels (with -s and plain)."""
    base = host.strip().lower().replace("-", "--").replace(".", "-")
    port_tag = f"-{port}-p" if port and not ((scheme == "http" and port == 80) or (scheme == "https" and port == 443)) else ""
    https_tag = "-s" if scheme == "https" else ""
    with_scheme = f"{base}{port_tag}{https_tag}"
    plain = f"{host.strip().lower().replace('.', '-')}"
    return with_scheme, plain


def _decode_dashed_host(label: str) -> tuple[str, str, int | None]:
    """Reverse Sangfor/campus dashed subdomain label to ``(scheme, host, port)``."""
    work = label.strip().lower()
    scheme = "http"
    if work.endswith("-s"):
        scheme = "https"
        work = work[:-2]
    port: int | None = None
    port_match = re.search(r"-(\d{2,5})-p$", work)
    if port_match:
        port = int(port_match.group(1))
        work = work[: port_match.start()]
    placeholder = "\x00"
    restored = work.replace("--", placeholder).replace("-", ".").replace(placeholder, "-")
    return scheme, restored, port


# --------------------------------------------------------------------------- Public API

def is_webvpn_proxy_url(url: str, webvpn_cfg: dict[str, Any] | None = None) -> bool:
    parts = urlsplit(str(url or "").strip())
    host = (parts.hostname or "").lower()
    if not host:
        return False
    if re.match(r"^/(https?|http-\d+|https-\d+)/[0-9a-f]{34,}(/|$)", parts.path.lower()):
        return True
    if webvpn_cfg:
        suffix = str(webvpn_cfg.get("proxy_host_suffix") or "").strip().lower().lstrip(".")
        if suffix and (host == suffix or host.endswith("." + suffix)):
            return True
        portal = str(webvpn_cfg.get("portal_url") or "").strip()
        portal_host = (urlsplit(portal).hostname or "").lower()
        if portal_host and host == portal_host and parts.path.lower().startswith(("/http/", "/https/")):
            return True
    return bool(re.search(r"\.(vpn\d*|webvpn)\.[a-z0-9-]+\.edu\.cn$", host))


def to_webvpn_candidates(target_url: str, webvpn_cfg: dict[str, Any]) -> list[str]:
    """Generate ordered WebVPN proxy URL candidates for ``target_url``."""
    if is_webvpn_proxy_url(target_url, webvpn_cfg):
        return [target_url]
    parts = urlsplit(target_url.strip())
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise ValueError(f"Unsupported target URL for WebVPN rewrite: {target_url}")

    scheme_kind = str(webvpn_cfg.get("scheme") or "wrdvpn_or_portal").strip().lower()
    suffix = str(webvpn_cfg.get("proxy_host_suffix") or "").strip().lower().lstrip(".")
    proxy_proto = str(webvpn_cfg.get("proxy_protocol") or "https").strip().lower()
    proxy_port = webvpn_cfg.get("proxy_port")
    portal = str(webvpn_cfg.get("portal_url") or "").strip()
    portal_parts = urlsplit(portal) if portal else None
    path = parts.path or "/"
    candidates: list[str] = []

    if scheme_kind == "host_suffix" and suffix:
        port_str = f":{int(proxy_port)}" if proxy_port else ""
        tagged, plain = _encode_dashed_host(parts.hostname, parts.scheme, parts.port)
        for sub in dict.fromkeys((tagged, plain)):
            netloc = f"{sub}.{suffix}{port_str}"
            candidates.append(urlunsplit((proxy_proto, netloc, path, parts.query, parts.fragment)))
        return candidates

    # wrdvpn_or_portal: generate standard wrdvpn path URL first, then host-suffix fallback if configured
    if portal_parts and portal_parts.hostname:
        key_str = str(webvpn_cfg.get("wrdvpn_key") or "wrdvpnisthebest!")
        iv_str = str(webvpn_cfg.get("wrdvpn_iv") or key_str)
        key_bytes = key_str.encode("utf-8")[:16].ljust(16, b"0")
        iv_bytes = iv_str.encode("utf-8")[:16].ljust(16, b"0")
        proto_seg = parts.scheme
        if parts.port and not ((parts.scheme == "http" and parts.port == 80) or (parts.scheme == "https" and parts.port == 443)):
            proto_seg = f"{parts.scheme}-{parts.port}"
        token = wrdvpn_encode_host(parts.hostname, key=key_bytes, iv=iv_bytes)
        portal_netloc = portal_parts.netloc
        wrd_path = f"/{proto_seg}/{token}{path if path.startswith('/') else '/' + path}"
        candidates.append(urlunsplit((portal_parts.scheme or "https", portal_netloc, wrd_path, parts.query, parts.fragment)))

    if suffix:
        port_str = f":{int(proxy_port)}" if proxy_port else ""
        tagged, plain = _encode_dashed_host(parts.hostname, parts.scheme, parts.port)
        for sub in dict.fromkeys((tagged, plain)):
            netloc = f"{sub}.{suffix}{port_str}"
            url = urlunsplit((proxy_proto, netloc, path, parts.query, parts.fragment))
            if url not in candidates:
                candidates.append(url)
    return candidates


def to_webvpn_url(target_url: str, webvpn_cfg: dict[str, Any]) -> str:
    """Return the primary WebVPN proxy URL for ``target_url``."""
    candidates = to_webvpn_candidates(target_url, webvpn_cfg)
    if not candidates:
        raise ValueError("WebVPN configuration lacks portal_url or proxy_host_suffix.")
    return candidates[0]


def from_webvpn_url(proxy_url: str, webvpn_cfg: dict[str, Any] | None = None) -> str:
    """Restore a WebVPN proxy URL back to its original publisher URL when possible."""
    parts = urlsplit(proxy_url.strip())
    host = (parts.hostname or "").lower()
    if not host:
        return proxy_url

    # 1. Wrdvpn path format: /https(-port)?/<hex_token>/...
    m = re.match(r"^/(https?)(?:-(\d{2,5}))?/([0-9a-f]{34,})(/.*)?$", parts.path, flags=re.I)
    if m:
        orig_scheme = m.group(1).lower()
        orig_port = m.group(2)
        token = m.group(3)
        rest_path = m.group(4) or "/"
        key_str = str((webvpn_cfg or {}).get("wrdvpn_key") or "wrdvpnisthebest!")
        key_bytes = key_str.encode("utf-8")[:16].ljust(16, b"0")
        try:
            orig_host = wrdvpn_decode_host(token, key=key_bytes)
            netloc = f"{orig_host}:{orig_port}" if orig_port else orig_host
            return urlunsplit((orig_scheme, netloc, rest_path, parts.query, parts.fragment))
        except ValueError:
            return proxy_url

    # 2. Host-suffix format: <encoded>.<proxy_host_suffix>
    suffix = str((webvpn_cfg or {}).get("proxy_host_suffix") or "").strip().lower().lstrip(".")
    if not suffix:
        sm = re.search(r"\.((?:vpn\d*|webvpn)\.[a-z0-9-]+\.edu\.cn)$", host)
        suffix = sm.group(1) if sm else ""
    if suffix and host.endswith("." + suffix):
        label = host[: -(len(suffix) + 1)]
        if label and "." not in label:
            orig_scheme, orig_host, orig_port = _decode_dashed_host(label)
            if not label.endswith("-s") and "." in orig_host:
                # Plain host without -s defaults to https for academic publishers
                orig_scheme = "https"
            netloc = f"{orig_host}:{orig_port}" if orig_port else orig_host
            return urlunsplit((orig_scheme, netloc, parts.path or "/", parts.query, parts.fragment))

    return proxy_url
