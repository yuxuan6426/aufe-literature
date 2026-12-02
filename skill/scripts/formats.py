"""Versioned source checks and CSL rendering."""
import hashlib
import re
import ssl
import subprocess
from datetime import timedelta
from difflib import SequenceMatcher
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import HTTPRedirectHandler, Request, build_opener

from citations import doi, to_csl
from common import SKILL, digest, identifier, now, public_url, read_json, timestamp, write_json, write_text

CATALOG = SKILL / "assets" / "formats.json"
MAX_SOURCE_BYTES = 12 * 1024 * 1024
PANDOC = "3.9.0.2"


def catalog():
    return {style["id"]: style for style in read_json(CATALOG)["formats"]}


class VisibleText(HTMLParser):
    suppressed = {"script", "style", "noscript", "nav", "header", "footer", "svg"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ignored = []
        self.text = []

    def handle_starttag(self, tag, attrs):
        if tag in self.suppressed:
            self.ignored.append(tag)

    def handle_endtag(self, tag):
        if self.ignored and self.ignored[-1] == tag:
            self.ignored.pop()

    def handle_data(self, data):
        if not self.ignored:
            self.text.append(data)


class PublicRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        public_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url):
    public_url(url)
    request = Request(url, headers={"User-Agent": "AUFE-Literature/0.1 (public author-guideline check)"})
    with build_opener(PublicRedirect()).open(request, timeout=12) as response:
        content = response.read(MAX_SOURCE_BYTES + 1)
        if len(content) > MAX_SOURCE_BYTES:
            raise ValueError("Guideline exceeds the configured document limit.")
        return content, response.headers.get_content_type(), response.headers.get_content_charset(), response.url


def fingerprint(content, media_type, charset, rule):
    html_response = media_type in {"text/html", "application/xhtml+xml"}
    if media_type == "application/octet-stream":
        html_response = content.lstrip().lower().startswith((b"<!doctype html", b"<html"))
    if not html_response:
        if not media_type.startswith("text/") and not content.startswith((b"%PDF-", b"PK\x03\x04")):
            raise ValueError("The source returned an unrecognized content type.")
        return hashlib.sha256(content).hexdigest(), None
    parser = VisibleText()
    parser.feed(content.decode(charset or "utf-8", errors="replace"))
    text = re.sub(r"\s+", " ", " ".join(parser.text)).strip()
    if re.search(r"^.{0,300}(just a moment|checking your browser|attention required|captcha verification)", text, re.I):
        raise ValueError("The page is an access verification response.")
    start = rule.get("start")
    if start:
        begin = text.casefold().find(start.casefold())
        if begin < 0:
            raise ValueError("The selected guideline section is unavailable.")
        text = text[begin:]
    end = rule.get("end")
    if end:
        boundary = text.casefold().find(end.casefold(), len(start or ""))
        if boundary < 0:
            raise ValueError("The guideline section boundary is unavailable.")
        text = text[:boundary]
    require = rule.get("require")
    if not text or (require and require.casefold() not in text.casefold()):
        raise ValueError("The page did not show the expected guideline.")
    return hashlib.sha256(text.encode()).hexdigest(), text


def source_check(spec, fetcher=fetch, keep_text=False):
    instant = now()
    if not spec.get("url"):
        return {"status": "no_official_source", "checked_at": instant}
    try:
        content, media, charset, final = fetcher(spec["url"])
        public_url(final)
        fingerprint_value, extracted = fingerprint(content, media, charset, spec)
    except (HTTPError, URLError, TimeoutError, OSError, ValueError) as error:
        if isinstance(error, HTTPError):
            status = f"HTTP {error.code}"
        elif isinstance(getattr(error, "reason", error), ssl.SSLCertVerificationError):
            status = "TLS certificate verification failed"
        else:
            status = type(error).__name__
        return {"status": "unavailable", "checked_at": instant, "official_url": spec["url"], "reason": status}
    baseline = spec.get("sha256")
    answer = {"status": "unchanged" if baseline == fingerprint_value else "source_changed" if baseline else "baseline_required",
              "checked_at": instant, "official_url": spec["url"], "resolved_url": final,
              "recorded_sha256": baseline, "observed_sha256": fingerprint_value}
    if extracted and spec.get("version_pattern"):
        match = re.search(spec["version_pattern"], extracted, flags=re.I)
        if match:
            answer["observed_version"] = match[0]
    if extracted and keep_text:
        answer["comparison_text"] = extracted[:32000]
    return answer


def check_style(job, style, refresh=False, fetcher=fetch):
    key = identifier(style["id"])
    folder = Path(job) / "format-checks"
    path = folder / f"{key}.json"
    snapshot = folder / f"{key}.baseline.json"
    if path.exists() and not refresh:
        prior = read_json(path)
        if prior["version"] == style["version"] and timestamp(now()) - timestamp(prior["checked_at"]) < timedelta(hours=24):
            return prior
    current = source_check(style["watch"], fetcher, keep_text=True)
    observed_text = current.pop("comparison_text", None)
    if current["status"] == "unchanged" and observed_text:
        write_json(snapshot, {"sha256": current["observed_sha256"], "text": observed_text})
    if current["status"] == "source_changed":
        current["choices"] = ["review_new_rules", "use_saved_version"]
        current["note"] = "The official source changed. Confirm whether its scope or formatting rules changed."
        if snapshot.is_file() and observed_text:
            old = read_json(snapshot)
            if old["sha256"] == current["recorded_sha256"]:
                before = old["text"].split()
                after = observed_text.split()
                differences = SequenceMatcher(None, before, after).get_opcodes()
                current["text_changes"] = [
                    {"before": " ".join(before[i:j])[:240], "after": " ".join(after[k:l])[:240]}
                    for action, i, j, k, l in differences if action != "equal"
                ][:6]
    check = {"style": style["id"], "version": style["version"], **current}
    write_json(path, check)
    return check


def pandoc_version(executable="pandoc"):
    line = subprocess.check_output([executable, "--version"], encoding="utf-8").splitlines()[0]
    return line.removeprefix("pandoc ")


def style_path(style):
    return SKILL / "assets" / "csl" / f"{identifier(style.get('csl_alias', style['id']))}.csl"


def style_item(style, record, index, draft):
    item = to_csl(record, index)
    if not style["id"].startswith("gb7714-2025-"):
        return item
    if item["type"] == "article":
        item["medium"] = "OL"
        if "publisher" not in item and item.get("container-title"):
            item["publisher"] = item["container-title"]
        if "URL" not in item and (ident := doi(item.get("DOI"))):
            item["URL"] = "https://doi.org/" + quote(ident, safe="/:()")
            item.pop("DOI")
        if not draft and not {"accessed", "URL"}.issubset(item):
            raise ValueError("GB/T 7714-2025 preprints require the verified access date and a public access path.")
        return item
    if item["type"] != "article-journal":
        return item
    carrier = record.get("carrier", "online" if item.get("URL") or item.get("DOI") else "print")
    if carrier not in {"print", "online"}:
        raise ValueError("GB/T 7714 requires a supported journal carrier, print or online.")
    if carrier == "print":
        item.pop("URL", None)
        item.pop("DOI", None)
    elif "URL" not in item:
        ident = doi(item.get("DOI"))
        if ident:
            item["URL"] = "https://doi.org/" + quote(ident, safe="/:()")
            item.pop("DOI", None)
        elif not draft:
            raise ValueError("Online journal articles require a public access path.")
    if not draft:
        if record.get("version") in {"ahead-of-print", "online-first"} and not record.get("issued_date"):
            raise ValueError("An online-first journal article requires the full publication date.")
        if "page" not in item and "number" not in item and record.get("version") == "issue":
            raise ValueError("A formally issued article needs its verified pages or article number.")
    return item


def render(job, style, records, document=None, use_saved=False, draft=False,
           executable="pandoc", check=True, output_name=None):
    if style["status"] != "accepted" and not draft:
        raise ValueError("This format has pending verification. Use a verified format or generate a labeled draft.")
    csl = style_path(style)
    if not csl.is_file() or not style.get("csl_sha256") or digest(csl) != style["csl_sha256"]:
        raise ValueError("The pinned CSL file is missing or its hash differs.")
    version = pandoc_version(executable)
    if version != PANDOC:
        raise ValueError(f"Use Pandoc {PANDOC}. Found {version}.")
    if not records:
        raise ValueError("Provide at least one bibliographic record.")
    if not draft and any(row.get("status") not in {"verified", "incorrect_fields"} or not row.get("corrected") for row in records):
        raise ValueError("Use the field verification results for a final bibliography.")
    receipt = check_style(job, style) if check else {"status": "offline_fixture", "checked_at": now()}
    if receipt["status"] != "unchanged" and check and not use_saved:
        raise ValueError(f"Official format check: {receipt['status']}. Review the receipt and select the previously saved version or a verified replacement.")
    if check and not draft and receipt["status"] in {"no_official_source", "baseline_required"} and not style.get("offline_review"):
        raise ValueError("The requested version has no validated source baseline.")

    bibliography_records = [row.get("corrected") or row for row in records]
    entries = [to_csl(record, index) for index, record in enumerate(bibliography_records, 1)]
    render_entries = [style_item(style, record, index, draft)
                      for index, record in enumerate(bibliography_records, 1)]
    required = {entry["type"] for entry in entries}
    if not draft and not required.issubset(style.get("verified_types", [])):
        raise ValueError("One or more document types are pending official-sample validation for this style.")
    languages = {entry.get("language", "").lower().split("-")[0] for entry in entries}
    if not draft and not languages.issubset(style.get("verified_languages", [])):
        raise ValueError("One or more bibliography languages are pending validation for this style.")
    ids = [entry["id"] for entry in entries]
    if len(set(ids)) != len(ids) or not all(re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*", item) for item in ids):
        raise ValueError("Citation IDs must be unique letters, digits, dots, underscores or hyphens.")
    folder = Path(job) / "formats" / style["id"]
    if output_name:
        from common import identifier
        folder /= identifier(output_name)
    bibliography = folder / "references.csl.json"
    write_json(bibliography, entries)
    render_bibliography = bibliography
    if render_entries != entries:
        render_bibliography = folder / "renderer-input.csl.json"
        write_json(render_bibliography, render_entries)
    sample = document if document is not None else "\n\n".join(
        f"引文 {index} [@{item}]" for index, item in enumerate(ids, 1)
    ) + "\n\n# 参考文献\n\n::: {#refs}\n:::\n"
    if document is not None:
        base = "../" * (3 if output_name else 2)

        def rebase_job_link(match):
            relative, fragment = match.groups()
            target = Path(relative)
            if target.is_absolute() or ".." in target.parts or not (Path(job) / target).is_file():
                return match[0]
            return f"]({base}{relative}{fragment or ''})"

        sample = re.sub(r"\]\(([A-Za-z0-9_./-]+)(#[^\s)]+)?\)", rebase_job_link, sample)
        if not re.search(r"(?m)^\s*:::+\s*\{#refs(?:\s|\})", sample):
            if not re.search(r"(?mi)^#{1,6}\s+(?:参考文献|References|Bibliography)\s*$", sample):
                sample = sample.rstrip() + "\n\n## 参考文献"
            sample = sample.rstrip() + "\n\n::: {#refs}\n:::\n"
    wrapper_filter = SKILL / "assets" / "citation-markdown.lua"
    completed = subprocess.run([executable, "--sandbox", "--from=markdown", "--to=gfm", "--citeproc",
                                "--csl", str(csl), "--bibliography", str(render_bibliography),
                                "--lua-filter", str(wrapper_filter)],
                               input=sample, text=True, encoding="utf-8", capture_output=True, check=True, timeout=45)
    if re.search(r"citation .* not found", completed.stderr, flags=re.I):
        raise ValueError(completed.stderr.strip())
    note = f"> 格式 {style['label']}，固定版本 {style['version']}。"
    if draft:
        note += " 样式或输入仍待核验，供核对使用。"
    if check and receipt["status"] != "unchanged":
        note += f" 使用已保存版本，官方来源检查状态为 {receipt['status']}。"
        if style.get("last_reviewed"):
            note += f" 上次人工核验日期为 {style['last_reviewed']}。"
    output = folder / "citations.md"
    write_text(output, note + "\n\n" + completed.stdout)
    write_json(folder / "receipt.json", {"format": style["id"], "version": style["version"],
                                       "pandoc": version, "draft": draft, "use_saved": use_saved,
                                       "official_check": receipt, "csl_sha256": digest(csl),
                                       "references_sha256": digest(bibliography), "output_sha256": digest(output),
                                       "renderer_input_sha256": digest(render_bibliography)})
    return {"markdown": str(output), "csl_json": str(bibliography), "references": len(entries),
            "check": receipt["status"], "draft": draft}
