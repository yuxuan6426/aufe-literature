"""Compare citation fields with independently observed bibliographic records."""
import html
import re
import unicodedata
from itertools import groupby
from urllib.parse import quote, unquote, urlsplit

from common import public_url

FIELDS = ("title", "authors", "venue", "year", "volume", "issue", "pages",
          "article_number", "doi", "version")
PRIMARY = {"publisher", "journal-toc", "registration", "institutional-index"}
CROSSREF_TYPES = {
    "journal-article": "article-journal", "proceedings-article": "paper-conference",
    "monograph": "book", "book": "book", "edited-book": "book",
    "book-chapter": "chapter", "dissertation": "thesis", "posted-content": "manuscript",
    "report": "report", "standard": "standard", "dataset": "dataset", "software": "software",
}


def doi(value):
    text = unquote(str(value or "").strip())
    text = re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", text, flags=re.I)
    text = text.strip().lower()
    return text if re.fullmatch(r"10\.\d{4,9}/[^\s<>]+", text) else ""


def normalized(value):
    text = unicodedata.normalize("NFKC", html.unescape(str(value or ""))).casefold()
    return "".join(ch for ch in text if ch.isalnum())


def author_label(author):
    if isinstance(author, str):
        return author
    return author.get("literal") or " ".join(x for x in (author.get("family"), author.get("given")) if x)


def author_keys(authors):
    if not isinstance(authors, list):
        raise ValueError("authors must be an ordered list")
    return tuple(normalized(author_label(item)) for item in authors)


def key(field, value):
    if field == "authors":
        return author_keys(value)
    if field == "doi":
        return doi(value)
    if field == "pages":
        return re.sub(r"\s+", "", unicodedata.normalize("NFKC", str(value))).replace("–", "-").replace("—", "-")
    return normalized(value)


def present(value):
    return value not in (None, "", [], {})


def valid_evidence(records):
    for record in records:
        public_url(record["source_url"])
        if not record.get("title") or not record.get("authors"):
            raise ValueError("Candidate records require a title and authors.")
        author_keys(record["authors"])
        yield record


def identity_matches(query, record):
    if not query.get("title") or normalized(query["title"]) != normalized(record["title"]):
        return False
    authors = author_keys(query.get("authors", []))
    first_author = bool(authors and authors[0] == author_keys(record["authors"])[0])
    same_venue = bool(query.get("venue") and key("venue", query["venue"]) == key("venue", record.get("venue")))
    same_year = bool(query.get("year") and key("year", query["year"]) == key("year", record.get("year")))
    return first_author and (same_venue or same_year)


def citation_group(record):
    return doi(record.get("doi")) or "|".join((
        normalized(record["title"]), str(author_keys(record["authors"])),
        normalized(record.get("venue")), normalized(record.get("year"))
    ))


def verify(query, candidate_records, evidence_complete=False):
    records = list(valid_evidence(candidate_records))
    # Search-engine hits remain visible as leads, but do not establish identity.
    trusted = [record for record in records if record.get("source_kind") in PRIMARY]
    supplied_doi = doi(query.get("doi"))
    by_doi = [record for record in trusted if supplied_doi and doi(record.get("doi")) == supplied_doi]
    matched_by_fields = [record for record in trusted if identity_matches(query, record)]
    if by_doi and query.get("title"):
        matches_title = lambda record: normalized(record["title"]) == normalized(query["title"])
        if not any(matches_title(record) for record in by_doi):
            return result(query, records, "doi_points_elsewhere", alternatives=matched_by_fields)
    matches = by_doi or matched_by_fields
    if not matches:
        return result(query, records, "insufficient_evidence")

    with_doi = {doi(record.get("doi")) for record in matches if doi(record.get("doi"))}
    if len(with_doi) == 1:
        selected_doi, = with_doi
        doi_records = [record for record in matches if doi(record.get("doi")) == selected_doi]
        matches = [record for record in matches if doi(record.get("doi")) or any(
            identity_matches(record, item) and key("year", record.get("year")) == key("year", item.get("year"))
            for item in doi_records
        )]
        group_count = 1
    else:
        group_count = sum(1 for _ in groupby(sorted(matches, key=citation_group), key=citation_group))
    if group_count != 1:
        return result(query, records, "multiple_candidates")

    # Only a single agreed response field can correct an input field.
    checked, conflicts, corrections, unresolved = {}, {}, {}, []
    for field in FIELDS:
        values = {}
        for record in matches:
            value = record.get(field)
            if present(value):
                values.setdefault(key(field, value), value)
        before = query.get(field)
        if len(values) > 1:
            conflicts[field] = list(values.values())
        elif values:
            expected_key, expected = next(iter(values.items()))
            checked[field] = expected
            if present(before) and key(field, before) != expected_key:
                corrections[field] = {"input": before, "observed": expected}
        elif present(before):
            unresolved.append(field)

    if present(query.get("doi")) and not supplied_doi:
        if "doi" in checked:
            corrections["doi"] = {"input": query["doi"], "observed": checked["doi"]}
        elif "doi" not in unresolved:
            unresolved.append("doi")

    publication = list(dict.fromkeys(update for record in matches for update in record.get("updates", [])))
    core = {"title", "authors", "year"}
    if any(record.get("type", "article-journal") in {"article-journal", "paper-conference"} for record in matches):
        core.add("venue")
    complete = evidence_complete and core.issubset(checked)
    if conflicts or "version" in corrections:
        status = "version_conflict" if ({"version", "year", "volume", "issue", "pages", "article_number"} & conflicts.keys()
                                       or "version" in corrections) else "source_conflict"
    elif corrections:
        status = "incorrect_fields"
    elif unresolved or not complete:
        status = "insufficient_evidence"
    else:
        status = "verified"
    corrected = None
    if status in {"verified", "incorrect_fields"} and not unresolved and complete:
        corrected = {field: value for field, value in checked.items()}
        if query.get("id"):
            corrected["id"] = query["id"]
        for field in ("type", "language", "publisher", "publisher_place", "editors", "accessed", "url",
                      "carrier", "issued_date", "version_number"):
            values = [record[field] for record in matches if present(record.get(field))]
            if values and all(value == values[0] for value in values):
                corrected[field] = values[0]
    return result(query, records, status, matched=matches, checked=checked, conflicts=conflicts,
                  corrections=corrections, unresolved=unresolved, publication_updates=publication,
                  corrected=corrected)


def result(query, candidates, status, **details):
    return {"original": query, "status": status, "candidates": candidates, **details}


def to_csl(record, index=1):
    formats = {"venue": "container-title", "pages": "page", "doi": "DOI", "url": "URL",
               "article_number": "number", "publisher_place": "publisher-place"}
    fields = ("title", "venue", "volume", "issue", "pages", "article_number", "language",
              "doi", "url", "publisher", "publisher_place")
    item = {formats.get(name, name): record[name] for name in fields if present(record.get(name))}
    if item.get("URL"):
        public_url(item["URL"])
    item.update(id=record.get("id", f"ref-{index}"), type=record.get("type", "article-journal"))
    if record.get("version") == "preprint" or item["type"] == "preprint":
        item["type"] = "article"
    if item["type"] == "article":
        version = record.get("version_number")
        url = urlsplit(item.get("URL", ""))
        if not version and url.hostname in {"arxiv.org", "www.arxiv.org"} and url.path.startswith(("/abs/", "/pdf/")):
            match = re.search(r"v(\d+)(?:\.pdf)?$", url.path)
            if match:
                version = match[1]
        if version:
            item["version"] = re.sub(r"^[vV](?=\d)", "", str(version))
    for role, output in (("authors", "author"), ("editors", "editor")):
        if record.get(role):
            item[output] = [name if isinstance(name, dict) else {"literal": name} for name in record[role]]
    if record.get("issued_date"):
        from datetime import date
        day = date.fromisoformat(record["issued_date"])
        if record.get("year") and int(record["year"]) != day.year:
            raise ValueError("Publication year disagrees with the full date.")
        item["issued"] = {"date-parts": [[day.year, day.month, day.day]]}
    elif record.get("year"):
        item["issued"] = {"date-parts": [[int(record["year"])]]}
    if record.get("accessed"):
        from datetime import date
        day = date.fromisoformat(record["accessed"])
        item["accessed"] = {"date-parts": [[day.year, day.month, day.day]]}
    return item


def from_crossref(work):
    authors = [{key: item[key] for key in ("given", "family", "literal") if item.get(key)}
               or {"literal": item.get("name", "")} for item in work.get("author", [])]
    online = work.get("published-online", {}).get("date-parts", [[]])[0]
    print_date = work.get("published-print", {}).get("date-parts", [[]])[0]
    issue_date = work.get("journal-issue", {}).get("published-print", {}).get("date-parts", [[]])[0]
    posted = work.get("posted", {}).get("date-parts", [[]])[0]
    issued = print_date or issue_date or work.get("issued", {}).get("date-parts", [[]])[0] or online or posted
    preprint = work.get("type") == "posted-content" and work.get("subtype") == "preprint"
    ident = doi(work.get("DOI"))
    if not ident:
        raise ValueError("Crossref record lacks a valid DOI.")
    relations = {direction: [{"type": item["type"], "doi": doi(item.get("DOI")),
                               "date": item.get("updated", {}).get("date-time")}
                              for item in entries if item.get("type")]
                 for direction in ("update-to", "updated-by") if (entries := work.get(direction))}
    record = {"title": (work.get("title") or [""])[0], "authors": authors,
              "venue": (work.get("container-title") or [""])[0], "year": issued[0] if issued else None,
              "volume": work.get("volume"), "issue": work.get("issue"), "pages": work.get("page"),
              "article_number": work.get("article-number"), "doi": ident, "language": work.get("language"),
              "type": "article" if preprint else CROSSREF_TYPES.get(work.get("type")),
              "version": "preprint" if preprint else "issue" if print_date or work.get("issue") else None,
              "online_year": online[0] if online else None, "source_kind": "registration",
              "source_url": "https://doi.org/" + quote(ident, safe="/:"),
              "updates": list(dict.fromkeys(item["type"] for entries in relations.values() for item in entries)),
              "publication_relations": relations}
    if preprint and len(issued) >= 3:
        year, month, day = issued[:3]
        record["issued_date"] = f"{year:04d}-{month:02d}-{day:02d}"
    return {field: value for field, value in record.items() if present(value)}
