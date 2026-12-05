"""Adopt a user-authorized PDF, maintain intake manifests, and attach page-level reading evidence."""
from contextlib import closing
from pathlib import Path
import hashlib
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unicodedata
from urllib.parse import urlsplit

from browser_downloads import require_completed_download
from citations import author_label, normalized
from common import digest, identifier, now, pdf_digest, public_url, read_json, write_json, write_text, writer_lock


def cleaned_token(value):
    value = unicodedata.normalize("NFC", str(value or ""))
    return " ".join(re.sub(r'[<>:"/\\|?*\x00-\x1f\x7f]', " ", value).split()).strip(" .")


def fit_utf8(value, limit):
    return value.encode("utf-8")[:limit].decode("utf-8", errors="ignore").rstrip(" .")


def source_label(record, source_url):
    for field in ("database", "source", "venue", "acquisition"):
        label = cleaned_token(record.get(field))
        if label and label != "user-provided":
            return fit_utf8(label, 28)
    host = (urlsplit(source_url).hostname or "").removeprefix("www.")
    return fit_utf8(cleaned_token(host), 28) or "本地来源"


def named_pdf(job, source, record, paper_id, sha256):
    """Publish a unified filename (source - year - title - paper_id) for the verified PDF bytes."""
    job = Path(job)
    folder = job / "论文原件"
    budget = min(150, 249 - len(str(folder.resolve()).encode("utf-16-le")) // 2)

    origin = source_label(record, record["source_url"])
    year = fit_utf8(cleaned_token(record["year"]), 12) or "年份待核"
    title = cleaned_token(record["title"]) or "论文"
    if re.fullmatch(r"(?:con|prn|aux|nul|com[1-9¹²³]|lpt[1-9¹²³])", title.split(".", 1)[0].rstrip(), re.I):
        title = "论文 " + title
    prefix = f"{origin} - {year} - "
    suffix = f" - {paper_id}.pdf"
    title_budget = budget - len((prefix + suffix).encode("utf-8"))
    if title_budget < 8:
        raise ValueError("Use a shorter task folder for the named PDF.")
    filename = f"{prefix}{fit_utf8(title, title_budget)}{suffix}"
    with writer_lock(folder):
        destination = folder / filename
        if destination.is_symlink():
            raise ValueError("Refusing to write named PDF through a symbolic link.")
        if destination.exists():
            if destination.is_file() and digest(destination) == sha256:
                return destination.relative_to(job).as_posix()
            raise ValueError("Another file already occupies the unified PDF name.")
        with TemporaryDirectory(prefix=".pdf-", dir=folder) as temporary:
            staged = Path(temporary) / "source.pdf"
            shutil.copyfile(source, staged)
            if digest(staged) != sha256:
                raise ValueError("The named PDF differs from the verified original.")
            staged.rename(destination)
    return destination.relative_to(job).as_posix()


def write_manifest(job):
    job = Path(job)
    registry_path = job / "papers.json"
    entries = []
    for evidence_file in sorted((job / "papers").glob("*/evidence.json")):
        item = read_json(evidence_file)
        entries.append({
            "id": item["id"],
            "title": item["title"],
            "authors": item["authors"],
            "year": item["year"],
            "source": item.get("source") or source_label(item, item["source_url"]),
            "source_url": item["source_url"],
            "doi": item.get("doi"),
            "acquisition": item.get("acquisition"),
            "original_filename": item.get("original_filename"),
            "downloaded_at": item.get("downloaded_at"),
            "verified_at": item["verified_at"],
            "named_pdf": item.get("named_pdf"),
            "source_pdf": f"papers/{item['id']}/source.pdf" if not item.get("originals_purged_at") else None,
            "sha256": item["sha256"],
            "page_count": item["page_count"],
            "keep_original": item.get("keep_original", True),
            "originals_purged_at": item.get("originals_purged_at"),
        })
    write_json(registry_path, entries)
    lines = [
        "# 已收录论文登记与下载清单",
        "",
        "| 论文 ID | 来源 | 年份 | 题名 | 重命名原件 | 原件状态 |",
        "|---|---|---|---|---|---|",
    ]

    def cell(value):
        return " ".join(str(value or "—").split()).replace("|", r"\|")

    for row in entries:
        status = f"已清理（{row['originals_purged_at']}）" if row.get("originals_purged_at") else (
            "完成后待清理" if row.get("keep_original") is False else "保留原件"
        )
        named = f"[{Path(row['named_pdf']).name}](<{row['named_pdf']}>)" if row.get("named_pdf") and not row.get("originals_purged_at") else cell(row.get("named_pdf"))
        lines.append(
            f"| `{row['id']}` | {cell(row['source'])} | {cell(row['year'])} | "
            f"[{cell(row['title'])}](<{row['source_url']}>) | {named} | {status} |"
        )
    write_text(job / "paper-manifest.md", "\n".join(lines) + "\n")
    return entries


def adopt(job, path, record, review, program="pdftotext", *, download_id=None, keep_original=None):
    job = Path(job)
    path = Path(path)
    source = public_url(record["source_url"])
    if not all(record.get(field) for field in ("title", "authors", "year", "version")):
        raise ValueError("A source title, author list, year and version are required.")
    if not isinstance(record["authors"], list):
        raise ValueError("Source authors must be an ordered list.")
    sha = pdf_digest(path)
    download_meta = None
    if download_id is not None:
        receipt, completed = require_completed_download(job, download_id, source, sha)
        download_meta = {
            "download_id": receipt["id"],
            "browser": receipt["browser"],
            "downloaded_at": completed["observed_at"],
            "original_filename": Path(completed["file"]).name,
        }
    if review.get("sha256") != sha or not review.get("note"):
        raise ValueError("The reviewer must link the observed article identity to the current PDF hash.")
    matches = ("title_match", "authors_match", "year_match", "version_match", "full_text")
    if any(review.get(field) is not True for field in matches):
        raise ValueError("The PDF identity and full-text review is incomplete.")
    try:
        process = subprocess.run([program, "-enc", "UTF-8", "-layout", str(path), "-"],
                                 capture_output=True, text=True, encoding="utf-8", check=True, timeout=60)
        pages = process.stdout.split("\f")
        if pages and pages[-1] == "":
            pages.pop()
    except (FileNotFoundError, subprocess.SubprocessError):
        import pypdfium2 as pdfium
        with pdfium.PdfDocument(path) as document:
            pages = []
            for index in range(len(document)):
                with closing(document[index]) as page:
                    with closing(page.get_textpage()) as textpage:
                        pages.append(textpage.get_text_bounded())
    if not pages:
        raise ValueError("No pages were extracted.")
    first = normalized(" ".join(pages[:2]))
    title_match = normalized(record["title"]) in first

    def forms(author):
        usual = normalized(author_label(author))
        if isinstance(author, str) or author.get("literal"):
            return (usual,)
        alternate = normalized(" ".join(author.get(field, "") for field in ("given", "family")))
        return usual, alternate

    author_match = all(any(form and form in first for form in forms(author)) for author in record["authors"])
    if not (title_match and author_match) and not review.get("visual_identity_note"):
        raise ValueError("Text extraction could not corroborate the PDF title or authors. Record page-level visual evidence.")
    identity = str(record.get("doi") or [record["title"], record["authors"], record["year"]]) + "|" + record["version"]
    item = "p-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:14]
    folder = job / "papers" / item
    origin = source_label(record, source)
    with writer_lock(folder):
        prior = read_json(folder / "evidence.json") if (folder / "evidence.json").is_file() else {}
        target = folder / "source.pdf"
        if target.exists() and digest(target) != sha:
            raise ValueError("This article version already has a different PDF.")
        if not target.exists():
            stage = folder / "source.pdf.part"
            try:
                shutil.copyfile(path, stage)
                if digest(stage) != sha:
                    raise ValueError("The original PDF changed while copying.")
                stage.replace(target)
            finally:
                stage.unlink(missing_ok=True)
        resolved_keep = prior.get("keep_original", True) if keep_original is None else bool(keep_original)
        named_rel = named_pdf(job, target, {**record, "source_url": source}, item, sha)
        evidence = {
            "id": item,
            "title": record["title"],
            "authors": record["authors"],
            "year": record["year"],
            "doi": record.get("doi"),
            "version": record["version"],
            "source": origin,
            "database": record.get("database"),
            "venue": record.get("venue"),
            "source_url": source,
            "acquisition": record.get("acquisition", "institutional-browser" if download_id else "user-provided"),
            "original_filename": (download_meta or {}).get("original_filename") or prior.get("original_filename") or path.name,
            "downloaded_at": (download_meta or {}).get("downloaded_at") or record.get("downloaded_at") or prior.get("downloaded_at"),
            "download_id": (download_meta or {}).get("download_id") or prior.get("download_id"),
            "browser": (download_meta or {}).get("browser") or prior.get("browser"),
            "named_pdf": named_rel,
            "keep_original": resolved_keep,
            "sha256": sha,
            "page_count": len(pages),
            "pages_with_text": sum(bool(page.strip()) for page in pages),
            "identity_verified": True,
            "review": review,
            "verified_at": now(),
        }
        write_json(folder / "evidence.json", evidence)
        write_json(folder / "pages.json", [{"page": number, "text": page.strip()} for number, page in enumerate(pages, 1)])
    with writer_lock(job):
        write_manifest(job)
    return evidence


def purge_originals(job, paper_ids=None, *, confirm_delete=False):
    """Remove adopted PDF binaries after Markdown parsing completes, when explicitly requested by the user."""
    if not confirm_delete:
        raise ValueError("Confirm with the user before deleting original PDFs (pass --confirm-delete).")
    job = Path(job)
    targets = ([identifier(pid) for pid in paper_ids] if paper_ids
               else sorted(p.parent.name for p in (job / "papers").glob("*/evidence.json")))
    if not targets:
        raise ValueError("No adopted papers found in this job.")
    purged = []
    for item in targets:
        folder = job / "papers" / item
        with writer_lock(folder):
            evidence_path = folder / "evidence.json"
            if not evidence_path.is_file():
                raise ValueError(f"Unknown paper: {item}.")
            evidence = read_json(evidence_path)
            markdown = folder / "document.md"
            manifest_path = folder / "parse-manifest.json"
            if not markdown.is_file() or not manifest_path.is_file():
                raise ValueError(f"Parse {item} into a Markdown reading package before deleting its original PDF.")
            manifest = read_json(manifest_path)
            if not any(row.get("status") in {"extracted", "review"} for row in manifest.get("pages", [])):
                raise ValueError(f"No parsed pages recorded in parse-manifest.json for {item}.")
            removed_files = []
            source_pdf = folder / "source.pdf"
            if source_pdf.is_file():
                source_pdf.unlink()
                removed_files.append(source_pdf.relative_to(job).as_posix())
            if evidence.get("named_pdf"):
                named_path = (job / evidence["named_pdf"]).resolve()
                if job.resolve() in named_path.parents and named_path.is_file():
                    named_path.unlink()
                    removed_files.append(evidence["named_pdf"])
            stamp = evidence.get("originals_purged_at") or now()
            evidence["keep_original"] = False
            evidence["originals_purged_at"] = stamp
            write_json(evidence_path, evidence)
            from parse_pdf import load_states, render_package
            render_package(folder, evidence, load_states(folder, evidence["sha256"]))
            purged.append({"id": item, "removed": removed_files, "purged_at": stamp})
    named_folder = job / "论文原件"
    if named_folder.is_dir() and not any(p.name != ".writer.lock" for p in named_folder.iterdir()):
        shutil.rmtree(named_folder, ignore_errors=True)
    with writer_lock(job):
        write_manifest(job)
    return {"purged": purged}


def report(job, report_data):
    mode = report_data["scope"]
    if mode not in {"full_text", "abstract", "literature_review"}:
        raise ValueError("Choose full_text, abstract, or literature_review.")
    missing = ("research_question", "methods", "data", "findings", "limitations")
    if mode != "literature_review" and not all(report_data.get(field) for field in missing):
        raise ValueError("Include question, methods, data, findings and limitations. Mark unavailable details explicitly.")
    if mode == "literature_review" and not all(report_data.get(field) for field in ("research_question", "findings", "gaps", "next_question")):
        raise ValueError("Provide the question, synthesis, gaps and a refined research question.")
    citations, full_text = evidence_links(job, report_data.get("evidence", []))
    if not citations or (mode == "full_text" and not full_text) or (mode == "abstract" and full_text):
        raise ValueError("Evidence does not match the specified reading scope.")
    scope_label = {"full_text": "全文阅读", "abstract": "摘要与题录", "literature_review": "文献综述"}[mode]
    labels = {"research_question": "研究问题", "methods": "研究方法", "data": "材料与数据", "findings": "主要发现",
              "limitations": "局限", "gaps": "分歧与证据缺口", "next_question": "可收敛的研究问题"}
    output = [f"# {report_data['title']}", f"**阅读范围**　{scope_label}"]
    for field, label in labels.items():
        if report_data.get(field):
            output.append(f"## {label}\n\n{report_data[field]}")
    if report_data.get("themes"):
        for theme in report_data["themes"]:
            if not theme.get("evidence"):
                raise ValueError("Each review theme needs specific source evidence.")
            links, _ = evidence_links(job, theme["evidence"])
            output.append(f"## {theme['title']}\n\n{theme['synthesis']}\n\n" + "\n".join(links))
    output.append("## 来源证据\n\n" + "\n".join(citations))
    path = Path(job) / f"{identifier(report_data.get('id', 'reading-report'))}.md"
    write_text(path, "\n\n".join(output) + "\n")
    return {"report": str(path), "scope": mode, "evidence_count": len(citations)}


def evidence_links(job, entries):
    citations, full_text = [], []
    for evidence in entries:
        if evidence.get("paper_id"):
            item = identifier(evidence["paper_id"])
            folder = Path(job) / "papers" / item
            paper = read_json(folder / "evidence.json")
            page = evidence.get("page")
            if type(page) is not int or not 1 <= page <= paper["page_count"] or not paper.get("identity_verified"):
                raise ValueError("Use an actual page of an identity-verified PDF.")
            pdf_file = folder / "source.pdf"
            doc_file = folder / "document.md"
            if pdf_file.is_file():
                if digest(pdf_file) != paper["sha256"]:
                    raise ValueError("The report source PDF changed.")
                source = f"[{paper['title']}, PDF 第 {page} 页](papers/{item}/source.pdf#page={page})"
            elif paper.get("originals_purged_at") and doc_file.is_file():
                source = f"[{paper['title']}, PDF 第 {page} 页](papers/{item}/document.md#p{page:04d})"
            else:
                raise ValueError("The report source PDF is missing.")
            full_text.append(item)
        else:
            source = f"[摘要或公开题录]({public_url(evidence['source_url'])})"
        citation = f" [@{identifier(evidence['citekey'])}]" if evidence.get("citekey") else ""
        citations.append(f"- {evidence['finding']}{citation}　{source}")
    return citations, full_text


PROPOSAL_SECTIONS = {
    "background": "选题依据与文献基础",
    "research_question": "研究问题与目标",
    "methods": "拟采用的方法",
    "data": "数据来源与可得性",
    "feasibility": "可行性与局限",
    "timeline": "拟定进度",
}


def proposal(job, data):
    template = data.get("template")
    sections = PROPOSAL_SECTIONS
    output = [f"# {data['title']}", "**文档状态**　开题报告草稿"]
    if template:
        scope = template["applicability"].strip()
        source = public_url(template["source_url"]) if template.get("source_url") else None
        sha = template.get("source_sha256", "")
        if not scope or not (source or len(sha) == 64 and all(c in "0123456789abcdef" for c in sha)):
            raise ValueError("Provide template applicability and its official URL or local file SHA-256.")
        sections = {identifier(row["key"].replace("_", "-")).replace("-", "_"): row["heading"]
                    for row in template["sections"]}
        if not sections or len(sections) != len(template["sections"]):
            raise ValueError("Template sections must have distinct keys.")
        attribution = f"[模板来源]({source})" if source else f"模板 SHA-256 `{sha}`"
        output.append(f"**模板适用范围**　{scope} · {attribution}")
    else:
        output.append("**模板**　通用结构")
    for field, label in sections.items():
        output.append(f"## {label}\n\n{data.get(field) or '待补充'}")
    citations, _ = evidence_links(job, data.get("evidence", []))
    if not citations:
        raise ValueError("Link the proposal to at least one verified PDF page or public source.")
    output.append("## 选题来源证据\n\n" + "\n".join(citations))
    path = Path(job) / f"{identifier(data.get('id', 'proposal'))}.md"
    write_text(path, "\n\n".join(output) + "\n")
    return {"proposal": str(path), "template": "specified" if template else "generic", "evidence_count": len(citations)}
