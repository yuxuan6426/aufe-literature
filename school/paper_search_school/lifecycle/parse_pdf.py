"""Normalize local and cloud PDF layouts into a portable Markdown reading package."""
from contextlib import closing
import html
from importlib.metadata import version
import os
from pathlib import Path
import re

from common import digest, identifier, now, read_json, write_json, write_text, writer_lock
import zhipu


KINDS = {"heading", "text", "list", "footnote", "caption", "formula", "table", "figure"}
LOCAL_VERSION = 2
CLOUD_PROVIDER = "zhipu-glm-ocr"


def page_selection(expression, count):
    if not expression:
        return range(1, count + 1)
    numbers = set()
    for value in expression.split(","):
        match = re.fullmatch(r"(\d+)(?:-(\d+))?", value.strip())
        if not match:
            raise ValueError("Use page numbers or inclusive ranges such as 1,5-7.")
        first = int(match[1])
        last = int(match[2] or first)
        if not 1 <= first <= last <= count:
            raise ValueError(f"Page selection must be within 1–{count}.")
        numbers.update(range(first, last + 1))
    return sorted(numbers)


def rectangle(box):
    if not isinstance(box, (tuple, list)) or len(box) != 4 or any(type(v) not in (int, float) for v in box):
        raise ValueError("Invalid page bounding box.")
    left, top, right, bottom = box
    if not (0 <= left < right <= 1 and 0 <= top < bottom <= 1):
        raise ValueError("Page bounding box must lie inside the page.")
    return list(box)


def formula_text(text):
    for left, right in (("$$", "$$"), (r"\[", r"\]"), (r"\(", r"\)"), ("$", "$")):
        if text.startswith(left) and text.endswith(right):
            return text[len(left):-len(right)].strip()
    return text


def table_markup(table):
    rows, cols = table["rows"], table["cols"]
    if type(rows) is not int or type(cols) is not int or not (1 <= rows <= 1000 and 1 <= cols <= 100):
        raise ValueError("Invalid table dimensions.")
    origins, covered = {}, set()
    for cell in table["cells"]:
        row, col, height, width = (cell[key] for key in ("row", "col", "rowspan", "colspan"))
        if (any(type(n) is not int for n in (row, col, height, width)) or row < 0 or col < 0
                or height < 1 or width < 1 or row + height > rows or col + width > cols):
            raise ValueError("Table cell is outside its grid.")
        slots = {(y, x) for y in range(row, row + height) for x in range(col, col + width)}
        if covered.intersection(slots):
            raise ValueError("Table cells overlap.")
        covered.update(slots)
        origins[row, col] = cell
    if not origins:
        raise ValueError("Table cells were not extracted.")
    empty = {"text": "", "header": False, "colspan": 1, "rowspan": 1}
    has_header = any(cell["header"] for (row, _), cell in origins.items() if row == 0)
    if not has_header or any(c["rowspan"] > 1 or c["colspan"] > 1 or (r > 0 and c["header"])
                             for (r, _), c in origins.items()):
        lines = ["<table>"]
        for row in range(rows):
            lines.append("  <tr>")
            for col in range(cols):
                if (row, col) in covered and (row, col) not in origins:
                    continue
                cell = origins.get((row, col), empty)
                tag = "th" if cell["header"] else "td"
                attrs = "".join(f' {name}="{cell[name]}"' for name in ("rowspan", "colspan") if cell[name] > 1)
                content = html.escape(cell["text"], quote=False).replace("\n", "<br>")
                lines.append(f"    <{tag}{attrs}>{content}</{tag}>")
            lines.append("  </tr>")
        return "\n".join([*lines, "</table>"])
    matrix = []
    for row in range(rows):
        cells = [origins.get((row, col), empty) for col in range(cols)]
        matrix.append([html.escape(cell["text"], quote=False).replace("|", r"\|").replace("\n", "<br>") for cell in cells])
    matrix.insert(1, ["---"] * cols)
    return "\n".join("| " + " | ".join(row) + " |" for row in matrix)


def normalized_blocks(blocks, cloud=False):
    output = []
    for item in blocks:
        kind = item["kind"]
        if kind not in KINDS:
            raise ValueError("Unsupported document block.")
        text = item["text"].strip()
        box = item.get("bbox")
        issue = item.get("issue") or ""
        if cloud or box is not None:
            try:
                box = rectangle(box)
            except ValueError:
                if not cloud:
                    raise
                box = None
                issue = issue or "区块坐标待核"
        block = {"kind": kind, "text": text, "bbox": box, "issue": issue}
        if kind == "table":
            try:
                block["markup"] = table_markup(item)
            except (KeyError, TypeError, AttributeError, ValueError):
                block["issue"] = "表格结构待核"
        elif kind == "formula":
            block["text"] = formula_text(text)
            if not block["text"]:
                block["issue"] = "公式待核"
        elif kind == "figure" and not box:
            block["issue"] = "插图位置待核"
        elif kind != "figure" and not text:
            block["issue"] = block["issue"] or "文字待核"
        output.append(block)
    return output


class LocalParser:
    def __init__(self, formula_weights, artifacts=None):
        self.converters = {}
        self.formula_weights = formula_weights
        self.artifacts = artifacts

    def converter(self, scan):
        if scan not in self.converters:
            from docling.datamodel.base_models import InputFormat
            from docling.datamodel.pipeline_options import PdfPipelineOptions, RapidOcrOptions
            from docling.document_converter import DocumentConverter, PdfFormatOption

            options = PdfPipelineOptions(
                artifacts_path=self.artifacts,
                do_ocr=scan, ocr_options=RapidOcrOptions(lang=["ch"], force_full_page_ocr=scan),
                do_table_structure=True, do_formula_enrichment=self.formula_weights,
            )
            self.converters[scan] = DocumentConverter(
                format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=options)})
        return self.converters[scan]

    def page(self, pdf, page, number):
        from docling_core.types.doc import PictureItem, TableItem

        with closing(page.get_textpage()) as textpage:
            plain = textpage.get_text_bounded()
        usable = sum(char.isalnum() for char in plain)
        scanned = usable < 40 or plain.count("\ufffd") > max(3, usable // 20)
        result = self.converter(scanned).convert(pdf, page_range=(number, number), raises_on_error=False)
        if str(result.status.value).lower() != "success":
            raise ValueError("Local layout parser did not complete this page.")
        document = result.document
        blocks = []
        for item, _level in document.iterate_items():
            label = str(item.label)
            if label in {"page_header", "page_footer"}:
                continue
            kind = {"title": "heading", "section_header": "heading", "list_item": "list",
                    "formula": "formula", "caption": "caption", "footnote": "footnote"}.get(label, "text")
            text = getattr(item, "text", "")
            if isinstance(item, TableItem):
                kind = "table"
            elif isinstance(item, PictureItem):
                kind = "figure"
            box = None
            if item.prov:
                provenance = item.prov[0]
                size = document.pages[provenance.page_no].size
                bbox = provenance.bbox.to_top_left_origin(size.height)
                if size.width > 0 and size.height > 0:
                    box = [max(0, bbox.l / size.width), max(0, bbox.t / size.height),
                           min(1, bbox.r / size.width), min(1, bbox.b / size.height)]
                    if box[0] >= box[2] or box[1] >= box[3]:
                        box = None
            marker = getattr(item, "marker", "")
            if kind == "list":
                text = re.sub(r"^(?:[-*•]|\d+[.)])\s+", "", text)
            block = {"kind": kind, "text": text, "bbox": box}
            if isinstance(item, TableItem):
                block.update(text=item.caption_text(document), rows=item.data.num_rows, cols=item.data.num_cols,
                             cells=[{"row": cell.start_row_offset_idx, "col": cell.start_col_offset_idx,
                                     "rowspan": cell.row_span, "colspan": cell.col_span,
                                     "header": cell.column_header or cell.row_header, "text": cell.text}
                                    for cell in item.data.table_cells])
            if kind == "figure":
                block["text"] = item.caption_text(document)
            if kind == "list" and marker and marker not in ("-", "*", "•"):
                block["text"] = f"{marker} {text}"
            if kind == "text" and not block["text"].strip() and not box:
                continue
            blocks.append(block)
        return normalized_blocks(blocks)


def figure_assets(page, folder, number, provider, blocks):
    figures = folder / "figures"
    for index, block in enumerate(blocks, 1):
        block["id"] = f"p{number:04d}-b{index:03d}"
    for block in (b for b in blocks if b["kind"] == "figure" and b["bbox"]):
        with closing(page.render(scale=3, rev_byteorder=True)) as bitmap:
            image = bitmap.to_pil()
            left, top, right, bottom = block["bbox"]
            crop = image.crop((int(left * image.width), int(top * image.height),
                               max(int(left * image.width) + 1, round(right * image.width)),
                               max(int(top * image.height) + 1, round(bottom * image.height))))
        figures.mkdir(exist_ok=True)
        name = f"{block['id']}-{provider}.png"
        temporary = figures / f"{name}.part"
        try:
            crop.save(temporary, format="PNG")
            temporary.replace(figures / name)
        finally:
            temporary.unlink(missing_ok=True)
        block["resource"] = f"figures/{name}"
        block["resource_sha256"] = digest(figures / name)


def markdown_block(block):
    text = html.escape(block["text"], quote=False).replace("![", r"\![")
    kind = block["kind"]
    if kind == "formula":
        return "$$\n" + block["text"] + "\n$$" if block["text"] else ""
    if kind == "table":
        return "\n\n".join(piece for piece in (text, block.get("markup")) if piece)
    if kind == "figure":
        resource = block.get("resource")
        return "\n\n".join(piece for piece in (f"![插图]({resource})" if resource else "", text) if piece)
    return {"heading": "### ", "list": "- ", "footnote": "> "}.get(kind, "") + text


def checkpoint_ok(folder, value, signature):
    if not value or value.get("signature") != signature or value.get("status") not in {"extracted", "review"}:
        return False
    for block in value["blocks"]:
        if block.get("resource"):
            path = folder / block["resource"]
            if not path.is_file() or digest(path) != block["resource_sha256"]:
                return False
    return True


def render_package(folder, evidence, states, preferred=None):
    pdf_exists = (folder / "source.pdf").is_file()
    header_line = "[原始论文 PDF](source.pdf)" if pdf_exists else "> 原始 PDF 已按清理策略移除，保留解析后文档与页面证据记录。"
    contents = ["# " + evidence["title"], header_line]
    review_path = folder / "layout-review.json"
    review = read_json(review_path) if review_path.is_file() else {"pages": {}}
    manifest_path = folder / "parse-manifest.json"
    previous = read_json(manifest_path) if manifest_path.is_file() else {}
    preferences = previous.get("preferred_providers", {}) if previous.get("source_sha256") == evidence["sha256"] else {}
    preferences.update(preferred or {})
    summary = []
    for page in range(1, evidence["page_count"] + 1):
        variants = states.get(str(page), {})
        order = dict.fromkeys((preferences.get(str(page)), CLOUD_PROVIDER, "local", *variants))
        choices = [variants.get(provider) for provider in order]
        result = next((c for c in choices if c and c["status"] == "extracted"), None)
        review_choices = (variants.get(preferences.get(str(page))), *reversed(choices))
        result = result or next((c for c in review_choices if c and c["status"] == "review" and c["blocks"]), None)
        page_anchor = f"[原页](source.pdf#page={page})" if pdf_exists else f"第 {page} 页记录"
        contents.append(f'<a id="p{page:04d}"></a>\n\n## PDF 第 {page} 页 · {page_anchor}')
        if not result:
            contents.append("> 本页待解析或核对。")
            summary.append({"page": page, "status": "pending"})
            continue
        summary.append({"page": page, "status": result["status"], "provider": result["provider"]})
        blocks = result["blocks"]
        if page_review := review["pages"].get(str(page)):
            blocks = reviewed_blocks(blocks, page_review)
            summary[-1]["layout_review"] = page_review["note"]
        if not blocks:
            contents.append("> 本页无可转写内容。")
        for block in blocks:
            section = [f'<a id="{block["id"]}"></a>', markdown_block(block)]
            if block["issue"]:
                ref = f" [原页](source.pdf#page={page})" if pdf_exists else ""
                section.append(f"> 待核 · {html.escape(str(block['issue']), quote=False)}。{ref}")
            contents.append("\n\n".join(part for part in section if part.strip()))
    write_text(folder / "document.md", "\n\n".join(contents) + "\n")
    write_json(folder / "parse-manifest.json", {
        "schema_version": 1, "source_pdf": "source.pdf" if pdf_exists else None, "source_sha256": evidence["sha256"],
        "markdown": "document.md", "pages": summary, "checkpoints": states,
        **({"preferred_providers": preferences} if preferences else {}),
        "layout_review": "layout-review.json" if review_path.is_file() else None,
    })
    return summary


def reviewed_blocks(blocks, review):
    areas = review.get("keep", [])
    if areas:
        def retained(block):
            if not block["bbox"]:
                return True
            l, t, r, b = block["bbox"]
            x, y = (l + r) / 2, (t + b) / 2
            return any(left <= x <= right and top <= y <= bottom for left, top, right, bottom in areas)

        blocks = [block for block in blocks if retained(block)]
    cutoff = review.get("front_until")
    if cutoff is not None:
        top = [block for block in blocks if block["bbox"] and block["bbox"][3] <= cutoff]
        blocks = sorted(top, key=lambda block: (block["bbox"][1], block["bbox"][0])) + [
            block for block in blocks if block not in top]
    for edit in review.get("edits", []):
        matching = [index for index, block in enumerate(blocks)
                    if block["kind"] == edit["kind"] and block["text"] == edit["before"]]
        if len(matching) == 1:
            index, = matching
            blocks = list(blocks)
            blocks[index] = {**blocks[index], "text": edit["after"], "issue": ""}
    return blocks


def load_states(folder, source_sha):
    states = {}
    for path in sorted((folder / "parse-checkpoints").glob("*.json")):
        saved = read_json(path)
        if saved.get("source_sha256") == source_sha:
            states.setdefault(str(saved["page"]), {})[saved["provider"]] = saved
    return states


def approved_source(job, paper_id, require_pdf=True):
    folder = Path(job).resolve() / "papers" / identifier(paper_id)
    evidence = read_json(folder / "evidence.json")
    if not evidence.get("identity_verified"):
        raise ValueError("Adopt an identity-verified PDF before parsing.")
    source = folder / "source.pdf"
    if require_pdf or source.is_file():
        if not source.is_file() or evidence["sha256"] != digest(source):
            raise ValueError("Adopt an identity-verified, unchanged PDF before parsing.")
    elif not evidence.get("originals_purged_at"):
        raise ValueError("Source PDF is missing.")
    return folder, evidence


def review_layout(job, paper_id, review):
    folder, evidence = approved_source(job, paper_id, require_pdf=False)
    if review["source_sha256"] != evidence["sha256"] or not review["pages"]:
        raise ValueError("Identify the reviewed PDF by its current SHA-256.")
    for number, value in review["pages"].items():
        if not number.isdecimal() or str(int(number)) != number or not 1 <= int(number) <= evidence["page_count"]:
            raise ValueError("Review page is outside the adopted PDF.")
        if not value["note"].strip() or not (value.get("keep") or "front_until" in value or value.get("edits")):
            raise ValueError("Record the observed layout and at least one reviewed change.")
        for area in value.get("keep", []):
            rectangle(area)
        cutoff = value.get("front_until", 0)
        if type(cutoff) not in (int, float) or not 0 <= cutoff <= 1:
            raise ValueError("Front matter boundary is outside the page.")
        for edit in value.get("edits", []):
            if (edit["kind"] not in KINDS - {"figure", "table"}
                    or not isinstance(edit["before"], str) or not edit["after"].strip()):
                raise ValueError("Review edits require a text or formula block and exact before/after text.")
    with writer_lock(folder):
        states = load_states(folder, evidence["sha256"])
        if any(page not in states for page in review["pages"]):
            raise ValueError("Parse the pages before applying the review.")
        write_json(folder / "layout-review.json", review)
        summary = render_package(folder, evidence, states)
    return {"paper": paper_id, "markdown": str(folder / "document.md"), "pages": summary}


def parse(job, paper_id, provider=CLOUD_PROVIDER, pages=None, allow_cloud=True, retry_failed=False, env_file=None):
    import pypdfium2 as pdfium

    folder, evidence = approved_source(job, paper_id)
    pdf = folder / "source.pdf"
    selected = page_selection(pages, evidence["page_count"])
    cloud = provider == CLOUD_PROVIDER
    if cloud:
        if not allow_cloud:
            raise ValueError("Cloud parsing disabled; pass --allow-cloud or use --provider local.")
        env_path = Path(env_file) if env_file is not None else Path(os.environ.get("PAPER_SEARCH_WORKSPACE") or os.environ.get("AUFE_WORKSPACE") or Path.cwd()) / ".env"
        key, model = zhipu.settings(env_path)
        engine = f"{model}:{zhipu.CACHE_VERSION}"
    elif provider == "local":
        cache = Path(os.getenv("HF_HOME") or Path.home() / ".cache" / "huggingface") / "hub"
        snapshots = cache / "models--docling-project--CodeFormulaV2" / "snapshots"
        weights = any(config.with_name("model.safetensors").is_file() for config in snapshots.glob("*/config.json"))
        artifacts = os.getenv("PAPER_SEARCH_LOCAL_MODELS_DIR") or os.getenv("AUFE_MODELS")
        if artifacts:
            artifacts = Path(artifacts)
            for directory in ("docling-project--docling-layout-heron", "docling-project--docling-models", "RapidOcr"):
                if not (artifacts / directory).is_dir():
                    raise ValueError(f"Local model assets missing: {directory}. Run setup.ps1 install.")
            weights = (artifacts / "docling-project--CodeFormulaV2" / "model.safetensors").is_file()
        local = LocalParser(weights, artifacts)
        engine = f"docling-{version('docling')}:formula={weights}:v{LOCAL_VERSION}"
    else:
        raise ValueError("Unknown PDF parsing provider.")
    from hashlib import sha256

    signature = sha256(f"{evidence['sha256']}:{provider}:{engine}".encode()).hexdigest()
    with writer_lock(folder), pdfium.PdfDocument(pdf) as document:
        if len(document) != evidence["page_count"]:
            raise ValueError("The actual PDF page count differs from the acquisition evidence.")
        directory = folder / "parse-checkpoints"
        states = load_states(folder, evidence["sha256"])
        attempted = []
        for number in selected:
            variants = states.setdefault(str(number), {})
            checkpoint = variants.get(provider)
            if checkpoint_ok(folder, checkpoint, signature) and not (retry_failed and checkpoint["status"] == "review"):
                continue
            if cloud and checkpoint and checkpoint.get("status") in {"submitted", "uncertain"} and not retry_failed:
                break
            value = {"page": number, "provider": provider, "model": model if cloud else engine,
                     "source_sha256": evidence["sha256"], "signature": signature, "updated_at": now(),
                     "status": "submitted", "blocks": []}
            if checkpoint and cloud:
                previous = {field: checkpoint[field] for field in ("updated_at", "model", "status", "request_id", "task_id", "usage")
                            if field in checkpoint}
                value["attempt_history"] = [*checkpoint.get("attempt_history", []), previous]
            path = directory / f"{number:04d}-{provider}.json"
            with closing(document[number - 1]) as pdf_page:
                try:
                    if (checkpoint and checkpoint["signature"] == signature
                            and checkpoint["status"] == "extracted"):
                        blocks = checkpoint["blocks"]
                        value = checkpoint
                    elif cloud:
                        with closing(pdf_page.render(scale=3, rev_byteorder=True)) as bitmap:
                            payload = zhipu.page_payload(bitmap.to_pil(), model)
                        value["request_id"] = payload["request_id"]
                        write_json(path, value)
                        response = zhipu.request(payload, key)
                        value.update(request_id=response.get("request_id") or payload["request_id"],
                                     usage=response.get("usage"))
                        if response.get("id"):
                            value["task_id"] = response["id"]
                        candidate = zhipu.decode(response)
                        blocks = normalized_blocks(candidate["blocks"], cloud=True)
                        blocks = zhipu.join_split_formulas(pdf_page, blocks)
                        if not blocks:
                            with closing(pdf_page.get_textpage()) as original:
                                if any(char.isalnum() for char in original.get_text_bounded()):
                                    raise ValueError("Blank cloud result conflicts with the source text layer.")
                    else:
                        blocks = local.page(pdf, pdf_page, number)
                    figure_assets(pdf_page, folder, number, provider, blocks)
                    value.update(status="review" if any(b["issue"] for b in blocks) or
                                 (not blocks and provider == "local") else "extracted", blocks=blocks)
                except zhipu.RequestFailure as error:
                    value.update(status="uncertain" if error.uncertain else "failed", issue=str(error))
                except (ValueError, KeyError, TypeError, AttributeError, RuntimeError, OSError) as error:
                    issue = "GLM-OCR output requires page verification." if cloud else str(error)
                    value.update(status="failed", issue=issue)
            write_json(path, value)
            variants[provider] = value
            attempted.append(number)
            if cloud and value["status"] in {"uncertain", "failed"}:
                break
        preferred = {str(number): provider for number in selected} if cloud else None
        summary = render_package(folder, evidence, states, preferred)
    return {"paper": paper_id, "markdown": str(folder / "document.md"), "attempted": attempted,
            "pages": summary, "action_required": [
                {"page": page["page"], "status": page["status"], "issue": page.get("issue")}
                for variants in states.values() for page in variants.values()
                if page["provider"] == provider and page["status"] in {"submitted", "uncertain", "failed"}
            ]}
