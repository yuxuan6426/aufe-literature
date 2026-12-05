"""Collect public author-guide observations and optionally seed missing baselines."""
import argparse
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "school" / "paper_search_school" / "lifecycle"))
from common import digest, read_json, write_json
from formats import CATALOG, source_check, style_path

UPSTREAM = "https://github.com/citation-style-language/styles/tree/2af1e5307375f5471e6c20a4050af5f5e41aacf2"
NAMESPACE = {"c": "http://purl.org/net/xbiblio/csl"}


def inventory(record):
    for style in record["formats"]:
        path = style_path(style)
        if not path.is_file():
            continue
        xml = ET.parse(path).getroot()
        style["csl_sha256"] = digest(path)
        style["csl_title"] = xml.findtext("c:info/c:title", namespaces=NAMESPACE)
        style["csl_updated"] = xml.findtext("c:info/c:updated", namespaces=NAMESPACE)
        style["csl_license"] = xml.find("c:info/c:rights", NAMESPACE).get("license")
        style["csl_source"] = "Local Zotero style snapshot" if style["id"] == "gb7714-2005-numeric" else UPSTREAM


def collect(record):
    domains = OrderedDict()
    for style in record["formats"]:
        url = style["watch"].get("url", "")
        host = urlsplit(url).hostname or ""
        domains.setdefault(host, []).append(style)

    def scan(styles):
        seen, outcomes = {}, {}
        for style in styles:
            rule = style["watch"]
            key = tuple(sorted(rule.items()))
            if key not in seen:
                seen[key] = source_check(rule)
            outcomes[style["id"]] = seen[key]
        return outcomes

    with ThreadPoolExecutor(max_workers=5) as pool:
        return {key: value for group in pool.map(scan, domains.values()) for key, value in group.items()}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output", type=Path)
    cli.add_argument("--pin-local-assets", action="store_true")
    cli.add_argument("--seed-watch-baselines", action="store_true")
    args = cli.parse_args()
    record = read_json(CATALOG)
    if args.pin_local_assets:
        inventory(record)
    if args.output:
        results = collect(record)
        write_json(args.output, results)
        if args.seed_watch_baselines:
            for style in record["formats"]:
                observed = results[style["id"]]
                if observed["status"] == "baseline_required":
                    style["watch"]["sha256"] = observed["observed_sha256"]
                    style["watch"]["baseline_checked_at"] = observed["checked_at"]
        print({name: sum(row["status"] == name for row in results.values())
               for name in sorted({row["status"] for row in results.values()})})
    if args.pin_local_assets or args.seed_watch_baselines:
        write_json(CATALOG, record)


if __name__ == "__main__":
    main()
