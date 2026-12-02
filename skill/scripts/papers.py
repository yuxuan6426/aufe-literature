"""Adopt a user-authorized PDF and attach page-level reading evidence."""
from contextlib import closing
from pathlib import Path
import hashlib
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unicodedata

from browser_downloads import require_completed_download
from citations import author_label, normalized
from common import digest, identifier, now, pdf_digest, public_url, read_json, write_json, write_text, writer_lock


def named_pdf(job, source, record, paper_id, sha256):
    """Publish a readable filename for the same verified PDF bytes."""
    job = Path(job)
    folder = job / "论文原件"
    budget = min(150, 249 - len(str(folder.resolve()).encode("utf-16-le")) // 2)

    def cleaned(value):
        value = unicodedata.normalize("NFC", str(value))
        return " ".join(re.sub(r'[<>:"/\\|?*\x00-\x1f\x7f]', " ", value).split()).strip(" .")

    def fit(value, limit):
        return value.encode("utf-8")[:limit].decode("utf-8", errors="ignore").rstrip(" .")

    title = cleaned(record["title"]) or "论文"
    if re.fullmatch(r"(?:con|prn|aux|nul|com[1-9¹²³]|lpt[1-9¹²³])", title.split(".", 1)[0].rstrip(), re.I):
        title = "论文 " + title
    author = fit(cleaned(author_label(record["authors"][0])), 36) or "作者待核"
    if len(record["authors"]) > 1:
        author += " 等"
    year = fit(cleaned(record["year"]), 12) or "年份待核"
    with writer_lock(folder):
        for disambiguation in ("", f" ({paper_id})"):
            suffix = f" - {author} - {year}{disambiguation}.pdf"
            title_budget = budget - len(suffix.encode("utf-8"))
            if title_budget < 8:
                raise ValueError("Use a shorter task folder for the named PDF.")
            destination = folder / (fit(title, title_budget) + suffix)
            if destination.is_symlink():
                continue
            if not destination.exists():
                break
            if destination.is_file() and digest(destination) == sha256:
                return destination.relative_to(job).as_posix()
        else:
            raise ValueError("Another file already occupies both names for this PDF.")

        with TemporaryDirectory(prefix=".pdf-", dir=folder) as temporary:
            staged = Path(temporary) / "source.pdf"
            shutil.copyfile(source, staged)
            if digest(staged) != sha256:
                raise ValueError("The named PDF differs from the verified original.")
            staged.rename(destination)
    return destination.relative_to(job).as_posix()


def adopt(job, path, record, review, program="pdftotext", *, download_id=None):
    path = Path(path)
    source = public_url(record["source_url"])
    if not all(record.get(field) for field in ("title", "authors", "year", "version")):
        raise ValueError("A source title, author list, year and version are required.")
    if not isinstance(record["authors"], list):
        raise ValueError("Source authors must be an ordered list.")
    sha = pdf_digest(path)
    if download_id is not None:
        require_completed_download(job, download_id, source, sha)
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
    folder = Path(job) / "papers" / item
    with writer_lock(folder):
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
        evidence = {"id": item, "title": record["title"], "authors": record["authors"],
                    "year": record["year"], "doi": record.get("doi"), "version": record["version"],
                    "source_url": source, "acquisition": record.get("acquisition", "user-provided"),
                    "sha256": sha, "page_count": len(pages), "pages_with_text": sum(bool(page.strip()) for page in pages),
                    "identity_verified": True, "review": review, "verified_at": now()}
        if download_id is not None:
            evidence["named_pdf"] = named_pdf(job, target, record, item, sha)
        elif (folder / "evidence.json").is_file():
            existing_name = read_json(folder / "evidence.json").get("named_pdf")
            if existing_name:
                evidence["named_pdf"] = existing_name
        write_json(folder / "evidence.json", evidence)
        write_json(folder / "pages.json", [{"page": number, "text": page.strip()} for number, page in enumerate(pages, 1)])
        return evidence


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
            paper = read_json(Path(job) / "papers" / item / "evidence.json")
            page = evidence.get("page")
            if type(page) is not int or not 1 <= page <= paper["page_count"] or not paper.get("identity_verified"):
                raise ValueError("Use an actual page of an identity-verified PDF.")
            if digest(Path(job) / "papers" / item / "source.pdf") != paper["sha256"]:
                raise ValueError("The report source PDF changed.")
            source = f"[{paper['title']}, PDF 第 {page} 页](papers/{item}/source.pdf#page={page})"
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
