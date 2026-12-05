"""中国大陆高校已保存列表与当前学校切换。"""
from __future__ import annotations

from typing import Any

from . import lookup

SCHOOL_FIELDS = (
    "school_code",
    "school_name",
    "school_name_en",
    "school_entry_name",
    "idp_entity_id",
    "idp_login_hosts",
    "idp_login_pages",
    "idp_domains",
    "webvpn_portal_url",
)
SAVED_KEY = "saved_schools"
MAX_SAVED = 20


def current(config: dict[str, Any]) -> dict[str, Any] | None:
    if not str(config.get("school_code") or config.get("school_name") or config.get("idp_entity_id") or "").strip():
        return None
    return {key: config.get(key) for key in SCHOOL_FIELDS}


def saved(config: dict[str, Any]) -> list[dict[str, Any]]:
    raw = config.get(SAVED_KEY)
    if not isinstance(raw, list):
        return []
    return [
        {key: entry.get(key) for key in SCHOOL_FIELDS}
        for entry in raw
        if isinstance(entry, dict) and str(entry.get("school_name") or entry.get("school_code") or "").strip()
    ][:MAX_SAVED]


def _same(one: dict[str, Any], other: dict[str, Any]) -> bool:
    c1 = str(one.get("school_code") or "").strip().lower()
    c2 = str(other.get("school_code") or "").strip().lower()
    if c1 and c2:
        return c1 == c2
    ids = [str(entry.get("idp_entity_id") or "").strip().lower() for entry in (one, other)]
    if ids[0] and ids[1]:
        return ids[0] == ids[1]
    return str(one.get("school_name") or "").strip().casefold() == str(other.get("school_name") or "").strip().casefold()


def remember(config: dict[str, Any]) -> None:
    school = current(config)
    if school is None:
        return
    schools = saved(config)
    for index, entry in enumerate(schools):
        if _same(entry, school):
            schools[index] = school
            break
    else:
        schools.append(school)
    config[SAVED_KEY] = schools[:MAX_SAVED]


def _names(entry: dict[str, Any]) -> list[str]:
    domains = entry.get("idp_domains") if isinstance(entry.get("idp_domains"), list) else []
    return [
        str(value).strip()
        for value in (
            entry.get("school_code"),
            entry.get("school_name"),
            entry.get("school_name_en"),
            entry.get("school_entry_name"),
            entry.get("idp_entity_id"),
            *domains,
        )
        if str(value or "").strip()
    ]


def find(config: dict[str, Any], query: str) -> list[dict[str, Any]]:
    wanted = query.strip().casefold()
    if not wanted:
        return []
    remember(config)
    schools = saved(config)
    exact = [entry for entry in schools if any(name.casefold() == wanted for name in _names(entry))]
    if exact:
        return exact
    partial = [entry for entry in schools if any(wanted in name.casefold() for name in _names(entry))]
    if partial:
        return partial
    builtin = lookup.find(query, config).school
    if builtin is not None:
        temp: dict[str, Any] = {}
        lookup.save(temp, builtin)
        return [{key: temp.get(key) for key in SCHOOL_FIELDS}]
    return []


def apply(config: dict[str, Any], entry: dict[str, Any]) -> None:
    for key in SCHOOL_FIELDS:
        config[key] = entry.get(key)


def is_current(config: dict[str, Any], entry: dict[str, Any]) -> bool:
    school = current(config)
    return school is not None and _same(school, entry)


def summary(entry: dict[str, Any], config: dict[str, Any] | None = None) -> dict[str, Any]:
    out = {
        "code": entry.get("school_code") or "",
        "name": entry.get("school_name") or "",
        "name_en": entry.get("school_name_en") or "",
        "portal_url": entry.get("webvpn_portal_url") or "",
        "entity_id": entry.get("idp_entity_id") or "",
    }
    if config is not None:
        out["current"] = is_current(config, entry)
    return out


def use_for_download(config: dict[str, Any], query: str) -> str:
    matches = find(config, query)
    if len(matches) != 1:
        return "school_not_saved" if not matches else "school_ambiguous"
    apply(config, matches[0])
    return ""


def forget(config: dict[str, Any], entry: dict[str, Any]) -> bool:
    if is_current(config, entry):
        return False
    config[SAVED_KEY] = [other for other in saved(config) if not _same(other, entry)]
    return True
