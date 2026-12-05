"""Command-line entry point for the Mainland China university academic lifecycle engine."""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote, urlencode

_THIS_DIR = str(Path(__file__).resolve().parent)
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

from browser_downloads import browser_download
from citations import doi, from_crossref, verify
from common import identifier, public_url, read_json, write_json, write_text, writer_lock
from formats import catalog, check_style, fetch, render
from papers import adopt, proposal, purge_originals, report, write_manifest
from parse_pdf import CLOUD_PROVIDER, parse, review_layout
from pilot import Pilot, registry


def verify_file(job, bundle):
    results = []
    for entry in bundle:
        results.append(verify(entry["reference"], entry.get("sources", []), entry.get("evidence_complete") is True))
    labels = {"verified": "已核实", "incorrect_fields": "字段有误", "version_conflict": "版本冲突",
              "source_conflict": "来源冲突", "multiple_candidates": "多个候选",
              "doi_points_elsewhere": "DOI 指向其他作品", "insufficient_evidence": "证据不足"}
    lines = ["# 参考文献逐条核验", "", "| 条目 | 核验状态 | 字段差异 | 来源 |",
             "|---|---|---|---|"]

    def cell(value):
        return " ".join(str(value).split()).replace("|", r"\|").replace("<", "&lt;").replace(">", "&gt;")

    for index, entry in enumerate(results, 1):
        original = entry["original"]
        candidate_sources = entry.get("matched") or entry["candidates"]
        links = " · ".join(f"[来源 {number}](<{url}>)" for number, url in enumerate(
            dict.fromkeys(row["source_url"] for row in candidate_sources), 1))
        differences = []
        for field, values in entry.get("corrections", {}).items():
            differences.append(f"{field} · {cell(values['input'])} → {cell(values['observed'])}")
        if entry.get("conflicts"):
            differences.append("冲突字段 " + "、".join(entry["conflicts"]))
        if entry.get("unresolved"):
            differences.append("待核字段 " + "、".join(entry["unresolved"]))
        if entry.get("publication_updates"):
            differences.append("出版动态 " + "、".join(map(cell, entry["publication_updates"])))
        title = cell(original.get("raw") or original.get("title") or original.get("doi") or str(index))
        lines.append(f"| {title} | {labels[entry['status']]} | {'。'.join(differences) or '—'} | {links or '—'} |")
    folder = Path(job)
    write_json(folder / "reference-verification.json", results)
    write_text(folder / "reference-verification.md", "\n".join(lines) + "\n")
    return {"checked": len(results), "statuses": [entry["status"] for entry in results]}


def search_log(job, record):
    if not all(record.get(field) for field in ("question", "database", "query", "observed_at", "scope")):
        raise ValueError("A search record needs the question, database, query, date and scope.")
    from common import timestamp
    timestamp(record["observed_at"])
    for result in record.get("results", []):
        public_url(result["source_url"])
    if type(record.get("result_count")) is not int or record["result_count"] < len(record.get("results", [])):
        raise ValueError("Record the observed result count and any selected items.")
    folder = Path(job)
    path = folder / "searches.json"
    with writer_lock(folder):
        items = read_json(path) if path.exists() else []
        if record not in items:
            items.append(record)
            write_json(path, items)
    return {"searches": len(items), "selected": len(record.get("results", []))}


def lookup_doi(value):
    ident = doi(value)
    if not ident:
        raise ValueError("Provide a DOI such as 10.1257/aer.103.6.2121.")
    content, _, _, _ = fetch("https://api.crossref.org/works/" + quote(ident, safe="/"))
    return from_crossref(json.loads(content)["message"])


def public_search(query, limit, from_year=None, to_year=None):
    query = query.strip()
    if not query or not 1 <= limit <= 20:
        raise ValueError("Provide a non-empty query and a result limit between 1 and 20.")
    if any(year is not None and not 1000 <= year <= 9999 for year in (from_year, to_year)):
        raise ValueError("Use four-digit years.")
    if from_year is not None and to_year is not None and from_year > to_year:
        raise ValueError("Start year cannot be later than the end year.")
    filters = ["type:journal-article"]
    if from_year is not None:
        filters.append(f"from-pub-date:{from_year}-01-01")
    if to_year is not None:
        filters.append(f"until-pub-date:{to_year}-12-31")
    params = urlencode({"query.bibliographic": query, "rows": limit, "filter": ",".join(filters)})
    data, _, _, _ = fetch("https://api.crossref.org/works?" + params)
    candidates = json.loads(data)["message"]
    return {"source": "Crossref", "scope": "public journal metadata", "query": query,
            "result_count": candidates["total-results"],
            "results": [from_crossref(work) for work in candidates["items"] if doi(work.get("DOI"))]}


def parser():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="command", required=True)
    for name in ("databases", "formats"):
        sub.add_parser(name)
    item = sub.add_parser("doi")
    item.add_argument("identifier")
    item = sub.add_parser("public-search")
    item.add_argument("query")
    item.add_argument("--limit", type=int, default=8)
    item.add_argument("--from-year", type=int)
    item.add_argument("--to-year", type=int)
    for name in ("search-log", "verify", "report", "proposal", "pilot-record"):
        item = sub.add_parser(name)
        item.add_argument("job", type=Path)
        item.add_argument("input", type=Path)
    item = sub.add_parser("adopt")
    item.add_argument("job", type=Path)
    item.add_argument("pdf", type=Path)
    item.add_argument("record", type=Path)
    item.add_argument("review", type=Path)
    item.add_argument("--download-id", help="Match an institutional browser download receipt.")
    retention = item.add_mutually_exclusive_group()
    retention.add_argument("--keep-original", dest="keep_original", action="store_true", default=None,
                           help="Retain the original PDF after processing (default behavior).")
    retention.add_argument("--delete-original-after", dest="keep_original", action="store_false",
                           help="Record user authorization to delete the original PDF after parsing and formatting.")
    item = sub.add_parser("manifest")
    item.add_argument("job", type=Path)
    item = sub.add_parser("purge-originals")
    item.add_argument("job", type=Path)
    item.add_argument("paper_ids", nargs="*")
    item.add_argument("--confirm-delete", action="store_true",
                      help="Delete original PDFs only after user confirmation and completed parsing.")
    item = sub.add_parser("browser-download")
    item.add_argument("job", type=Path)
    item.add_argument("download_id")
    item.add_argument("observation", type=Path, nargs="?")
    item = sub.add_parser("parse")
    item.add_argument("job", type=Path)
    item.add_argument("paper_id")
    item.add_argument("--provider", choices=("local", CLOUD_PROVIDER),
                      help="Select a backend. Defaults to Zhipu GLM-OCR; pass --provider local for local parsing.")
    item.add_argument("--pages")
    cloud_group = item.add_mutually_exclusive_group()
    cloud_group.add_argument("--allow-cloud", dest="allow_cloud", action="store_true", default=None,
                             help="Authorize sending selected pages to Zhipu GLM-OCR (enabled by default for GLM-OCR).")
    cloud_group.add_argument("--no-cloud", dest="allow_cloud", action="store_false",
                             help="Disallow cloud calls.")
    item.add_argument("--retry-failed", action="store_true")
    workspace = Path(os.environ.get("PAPER_SEARCH_WORKSPACE") or os.environ.get("AUFE_WORKSPACE") or Path.cwd())
    item.add_argument("--env", type=Path, default=workspace / ".env")
    item = sub.add_parser("review-layout")
    item.add_argument("job", type=Path)
    item.add_argument("paper_id")
    item.add_argument("review", type=Path)
    item = sub.add_parser("pilot-report")
    item.add_argument("job", type=Path)
    item.add_argument("--write", type=Path)
    item = sub.add_parser("pilot-claim")
    item.add_argument("job", type=Path)
    item.add_argument("database")
    item.add_argument("action", choices=("search", "download"))
    item.add_argument("policy", type=Path)
    item = sub.add_parser("pilot-finish")
    item.add_argument("job", type=Path)
    item.add_argument("lease")
    item.add_argument("outcome")
    item.add_argument("note")
    item = sub.add_parser("pilot-recover")
    item.add_argument("job", type=Path)
    item.add_argument("route")
    item.add_argument("note")
    item = sub.add_parser("style-check")
    item.add_argument("job", type=Path)
    item.add_argument("format")
    item.add_argument("--refresh", action="store_true")
    item = sub.add_parser("format")
    item.add_argument("job", type=Path)
    item.add_argument("format")
    item.add_argument("records", type=Path)
    item.add_argument("--document", type=Path)
    item.add_argument("--output-name", help="Write a separate rendition under the named subdirectory.")
    item.add_argument("--use-saved", action="store_true")
    item.add_argument("--draft", action="store_true")
    return cli


def execute(args):
    match args.command:
        case "databases":
            return list(registry().values())
        case "formats":
            return list(catalog().values())
        case "doi":
            return lookup_doi(args.identifier)
        case "public-search":
            return public_search(args.query, args.limit, args.from_year, args.to_year)
        case "search-log":
            return search_log(args.job, read_json(args.input))
        case "verify":
            return verify_file(args.job, read_json(args.input))
        case "adopt":
            return adopt(args.job, args.pdf, read_json(args.record), read_json(args.review),
                         download_id=args.download_id, keep_original=args.keep_original)
        case "manifest":
            return {"papers": write_manifest(args.job), "manifest": str(args.job / "paper-manifest.md")}
        case "purge-originals":
            return purge_originals(args.job, args.paper_ids, confirm_delete=args.confirm_delete)
        case "browser-download":
            observation = read_json(args.observation) if args.observation else None
            return browser_download(args.job, args.download_id, observation)
        case "report":
            return report(args.job, read_json(args.input))
        case "proposal":
            return proposal(args.job, read_json(args.input))
        case "parse":
            provider = args.provider or ("local" if args.allow_cloud is False else CLOUD_PROVIDER)
            allow_cloud = (provider == CLOUD_PROVIDER) if args.allow_cloud is None else args.allow_cloud
            return parse(args.job, args.paper_id, provider, args.pages, allow_cloud,
                         args.retry_failed, args.env)
        case "review-layout":
            return review_layout(args.job, args.paper_id, read_json(args.review))
        case "pilot-record":
            return Pilot(args.job).record(read_json(args.input))
        case "pilot-report":
            result = Pilot(args.job).report()
            if args.write:
                write_json(args.write, result)
            return result
        case "pilot-claim":
            return Pilot(args.job).claim(identifier(args.database), args.action, read_json(args.policy))
        case "pilot-finish":
            return Pilot(args.job).finish(args.lease, args.outcome, args.note)
        case "pilot-recover":
            return Pilot(args.job).recover(args.route, args.note)
        case "style-check":
            return check_style(args.job, catalog()[identifier(args.format)], args.refresh)
        case "format":
            document = args.document.read_text(encoding="utf-8-sig") if args.document else None
            style = "gb7714-2025-numeric" if args.format == "auto" else identifier(args.format)
            executable = os.environ.get("PAPER_SEARCH_PANDOC_PATH") or os.environ.get("AUFE_PANDOC") or "pandoc"
            return render(args.job, catalog()[style], read_json(args.records), document,
                          args.use_saved, args.draft, executable=executable,
                          output_name=args.output_name)


def main():
    try:
        result = execute(parser().parse_args())
    except (KeyError, ImportError, ValueError, OSError, RuntimeError, subprocess.SubprocessError) as error:
        print(f"{type(error).__name__}: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
