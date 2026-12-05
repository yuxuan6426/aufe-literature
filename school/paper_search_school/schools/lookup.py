"""中国大陆高校注册表与查找模块（仅适配中国大陆地区高校，基于校园网免认证直连与 WebVPN 认证链路）。

首发内置三所高校：
- 安徽财经大学 (aufe)
- 西南财经大学 (swufe)
- 中南财经政法大学 (zuel)

支持用户在配置 ``custom_mainland_schools`` 中追加其他中国大陆 ``*.edu.cn`` 高校 WebVPN 配置；
非中国大陆高校域名（如 .edu, .ac.uk, .edu.hk, .edu.tw, .edu.mo 等）明确拒绝扩充。
"""
from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import urlparse

BUILTIN_FILE = Path(__file__).with_name("builtin_mainland.json")

_NON_MAINLAND_SUFFIXES = (
    ".edu.hk", ".edu.mo", ".edu.tw", ".edu.sg", ".edu.au", ".edu.my",
    ".ac.uk", ".ac.jp", ".ac.kr", ".ac.in", ".ac.nz", ".ac.za",
)


def is_mainland_edu_domain(host_or_domain: str) -> bool:
    """Return True iff the domain belongs to a Mainland China university (*.edu.cn)."""
    host = (urlparse(host_or_domain).hostname if "://" in host_or_domain else host_or_domain) or ""
    host = host.strip().lower().lstrip(".")
    if not host:
        return False
    if any(host.endswith(suffix) for suffix in _NON_MAINLAND_SUFFIXES):
        return False
    return host == "edu.cn" or host.endswith(".edu.cn")


@dataclass(frozen=True)
class School:
    code: str
    name: str
    name_en: str
    domain: str = ""
    aliases: tuple[str, ...] = ()
    login_hosts: tuple[str, ...] = ()
    scopes: tuple[str, ...] = field(default=(), compare=False)
    webvpn: dict[str, Any] = field(default_factory=dict, compare=False, hash=False)
    entry_name: str = field(default="", compare=False)

    @property
    def entity_id(self) -> str:
        return f"webvpn://{self.code}"

    @property
    def federation(self) -> str:
        return "webvpn"

    def summary(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "name": self.name,
            "name_en": self.name_en,
            "region": "CN-Mainland",
            "route": "campus_direct+webvpn",
            "domain": self.domain,
            "portal_url": str(self.webvpn.get("portal_url") or ""),
            "chrome_insecure_download_pattern": str(self.webvpn.get("chrome_insecure_download_pattern") or ""),
            "entity_id": self.entity_id,
        }


@dataclass
class Lookup:
    school: School | None = None
    candidates: list[School] = field(default_factory=list)
    unsupported: list[tuple[str, str]] = field(default_factory=list)
    unavailable: list[str] = field(default_factory=list)


def _from_dict(raw: dict[str, Any]) -> School | None:
    code = str(raw.get("code") or "").strip().lower()
    name_zh = str(raw.get("name") or "").strip()
    if not code or not name_zh:
        return None
    campus_domains = tuple(
        str(d).strip().lower().lstrip(".")
        for d in (raw.get("campus_domains") or ([raw["domain"]] if raw.get("domain") else ()))
        if str(d).strip()
    )
    if not campus_domains or not all(is_mainland_edu_domain(d) for d in campus_domains):
        return None
    webvpn = dict(raw.get("webvpn") or {})
    hosts = tuple(
        dict.fromkeys(
            str(h).strip().lower()
            for h in (webvpn.get("login_hosts") or raw.get("login_hosts") or ())
            if str(h).strip()
        )
    )
    aliases = tuple(str(a).strip() for a in (raw.get("aliases") or ()) if str(a).strip())
    return School(
        code=code,
        name=name_zh,
        name_en=str(raw.get("name_en") or "").strip(),
        domain=campus_domains[0],
        aliases=aliases,
        login_hosts=hosts,
        scopes=campus_domains,
        webvpn=webvpn,
        entry_name=str(raw.get("entry_name") or "").strip(),
    )


def builtin_schools() -> tuple[School, ...]:
    data = json.loads(BUILTIN_FILE.read_text(encoding="utf-8"))
    out: list[School] = []
    for row in data.get("schools", ()):
        if isinstance(row, dict):
            parsed = _from_dict(row)
            if parsed is not None:
                out.append(parsed)
    return tuple(out)


def all_mainland_schools(config: dict[str, Any] | None = None) -> tuple[School, ...]:
    by_code: dict[str, School] = {s.code: s for s in builtin_schools()}
    custom = (config or {}).get("custom_mainland_schools")
    if isinstance(custom, list):
        for row in custom:
            if isinstance(row, dict):
                parsed = _from_dict(row)
                if parsed is not None:
                    by_code[parsed.code] = parsed
    return tuple(by_code.values())


def by_code(code: str, config: dict[str, Any] | None = None) -> School | None:
    wanted = str(code or "").strip().lower().removeprefix("webvpn://")
    if not wanted:
        return None
    return next((s for s in all_mainland_schools(config) if s.code == wanted), None)


# --------------------------------------------------------------------------- saved helpers

def names(config: dict[str, Any]) -> tuple[str, ...]:
    found = [str(config.get(key) or "").strip() for key in ("school_name", "school_name_en", "school_code")]
    return tuple(dict.fromkeys(n for n in found if n))


def name(config: dict[str, Any]) -> str:
    return str(config.get("school_name") or "").strip()


def code(config: dict[str, Any]) -> str:
    raw = str(config.get("school_code") or "").strip().lower()
    if raw:
        return raw
    entity = str(config.get("idp_entity_id") or "").strip().lower()
    if entity.startswith("webvpn://"):
        return entity.removeprefix("webvpn://")
    saved_name = name(config)
    if saved_name:
        matched = find(saved_name, config).school
        if matched:
            return matched.code
    return ""


def current_school(config: dict[str, Any]) -> School | None:
    found = by_code(code(config), config)
    if found is not None:
        portal_override = str(config.get("webvpn_portal_url") or "").strip()
        if portal_override and portal_override != found.webvpn.get("portal_url"):
            merged = dict(found.webvpn)
            merged["portal_url"] = portal_override
            return School(
                code=found.code,
                name=found.name,
                name_en=found.name_en,
                domain=found.domain,
                aliases=found.aliases,
                login_hosts=found.login_hosts,
                scopes=found.scopes,
                webvpn=merged,
                entry_name=found.entry_name,
            )
        return found
    portal = str(config.get("webvpn_portal_url") or "").strip()
    school_zh = name(config)
    domains_cfg = domains(config)
    if portal and school_zh and domains_cfg and all(is_mainland_edu_domain(d) for d in domains_cfg):
        portal_host = (urlparse(portal).hostname or "").lower()
        return School(
            code=domains_cfg[0].split(".")[0],
            name=school_zh,
            name_en=str(config.get("school_name_en") or "").strip(),
            domain=domains_cfg[0],
            login_hosts=tuple(dict.fromkeys((*login_hosts(config), *( [portal_host] if portal_host else [] )))),
            scopes=domains_cfg,
            webvpn={"scheme": "wrdvpn_or_portal", "portal_url": portal, "idle_timeout_sec": 900},
        )
    return None


def login_hosts(config: dict[str, Any]) -> tuple[str, ...]:
    hosts = [str(h).strip().lower() for h in config.get("idp_login_hosts") or () if str(h).strip()]
    portal = str(config.get("webvpn_portal_url") or "").strip()
    if portal:
        phost = (urlparse(portal).hostname or "").lower()
        if phost:
            hosts.insert(0, phost)
    school = by_code(str(config.get("school_code") or ""), config)
    if school:
        hosts.extend(school.login_hosts)
    return tuple(dict.fromkeys(h for h in hosts if h))


def domains(config: dict[str, Any]) -> tuple[str, ...]:
    configured = [str(d).strip().lower().lstrip(".") for d in config.get("idp_domains") or () if str(d).strip()]
    school = by_code(str(config.get("school_code") or ""), config)
    if school:
        configured.extend(school.scopes)
    return tuple(dict.fromkeys(d for d in configured if is_mainland_edu_domain(d)))


def login_pages(config: dict[str, Any]) -> tuple[str, ...]:
    return tuple(str(p).strip().lower() for p in config.get("idp_login_pages") or () if str(p).strip())


def on_login_page(config: dict[str, Any], url: str) -> bool:
    lower = str(url or "").lower()
    for page in login_pages(config):
        pattern = re.escape(page).replace(r"\*", "[^/?#]+")
        if re.match(pattern, lower):
            return True
    return False


def entity_id(config: dict[str, Any], data_dir: Path | None = None) -> str:
    school = current_school(config)
    if school is not None:
        return school.entity_id
    return str(config.get("idp_entity_id") or "").strip()


def save(config: dict[str, Any], school: School) -> None:
    """Persist a Mainland China university configuration into backend config."""
    portal = str(school.webvpn.get("portal_url") or "")
    config.update(
        school_code=school.code,
        school_name=school.name,
        school_name_en=school.name_en,
        school_entry_name=school.entry_name,
        idp_entity_id=school.entity_id,
        idp_login_hosts=list(school.login_hosts),
        idp_login_pages=[portal] if portal else [],
        idp_domains=list(school.scopes or ((school.domain,) if school.domain else ())),
        webvpn_portal_url=portal,
    )


def access_mode(config: dict[str, Any]) -> str:
    mode = str(config.get("access_mode") or "auto").strip().lower()
    return mode if mode in ("auto", "campus", "webvpn") else "auto"


def institutional_configured(config: dict[str, Any]) -> bool:
    """Institutional route is available when campus-direct mode is active or a mainland school is set."""
    mode = access_mode(config)
    if mode == "campus":
        return True
    return current_school(config) is not None or mode == "auto" and bool(
        str(config.get("school_code") or config.get("school_name") or config.get("webvpn_portal_url") or "").strip()
    )


# --------------------------------------------------------------------------- lookup

def _key(text: str) -> str:
    norm = unicodedata.normalize("NFKC", str(text or "")).casefold().strip()
    norm = re.sub(r"^the\s+", "", norm)
    return re.sub(r"[\W_]+", "", norm.replace("&", " and "))


def _looks_non_mainland_query(query: str) -> bool:
    q = query.strip().lower()
    host = (urlparse(q).hostname if "://" in q else q).strip().lstrip(".")
    if "." in host and not is_mainland_edu_domain(host):
        if host.endswith((".edu", *_NON_MAINLAND_SUFFIXES)) or any(seg in host for seg in (".ac.", ".edu.")):
            return True
    non_mainland_keywords = ("香港", "澳門", "澳门", "台灣", "台湾", "hong kong", "macau", "macao", "taiwan", "harvard", "mit.edu", "oxford", "cambridge", "tokyo")
    return any(kw in q for kw in non_mainland_keywords)


def find(
    query: str,
    config: dict[str, Any] | None = None,
    data_dir: Path | None = None,
    *,
    also: Iterable[str] = (),
) -> Lookup:
    """Find a Mainland China university by code, Chinese/English name, alias, or *.edu.cn domain."""
    raw_terms = [str(t).strip() for t in (query, *also) if str(t or "").strip()]
    if not raw_terms:
        return Lookup()

    if any(_looks_non_mainland_query(t) for t in raw_terms):
        return Lookup(unsupported=[(raw_terms[0], "non-mainland-region")])

    catalog = all_mainland_schools(config)
    exact: list[School] = []
    partial: list[School] = []

    for school in catalog:
        exact_tokens = {
            _key(school.code),
            _key(school.name),
            _key(school.name_en),
            _key(school.entity_id),
            *(_key(a) for a in school.aliases),
            *(_key(d) for d in school.scopes),
            *(_key(h) for h in school.login_hosts),
        } - {""}
        matched_exact = False
        matched_partial = False
        for term in raw_terms:
            k = _key(term.removeprefix("webvpn://"))
            host = (urlparse(term).hostname if "://" in term else term).strip().lower().lstrip("www.")
            if k in exact_tokens or any(host == d or host.endswith("." + d) for d in school.scopes):
                matched_exact = True
                break
            if k and any(k in tok or tok in k for tok in exact_tokens if len(tok) >= 2):
                matched_partial = True
        if matched_exact:
            exact.append(school)
        elif matched_partial:
            partial.append(school)

    if len(exact) == 1:
        return Lookup(school=exact[0])
    if len(exact) > 1:
        return Lookup(candidates=exact)
    if partial:
        if len(partial) == 1:
            return Lookup(school=partial[0])
        return Lookup(candidates=partial)
    return Lookup()
