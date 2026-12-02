"""Use Zhipu's GLM-OCR layout parsing API on one rendered page at a time."""
from base64 import b64encode
from contextlib import closing
from io import BytesIO
import json
import os
import re
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener
from uuid import uuid4


ENDPOINT = "https://open.bigmodel.cn/api/paas/v4/layout_parsing"
NAME = "GLM-OCR"
MODEL = "glm-ocr"
CACHE_VERSION = "layout-v2"
KINDS = {
    "title": "heading", "paragraph_title": "heading", "section_header": "heading",
    "image": "figure", "figure": "figure",
    "table": "table", "formula": "formula", "display_formula": "formula",
    "caption": "caption", "figure_title": "caption", "table_title": "caption",
    "footnote": "footnote", "list_item": "list",
}
PAGE_FURNITURE = {"header", "footer", "page_header", "page_footer", "page_number"}


class RequestFailure(ValueError):
    def __init__(self, message, uncertain=False):
        super().__init__(message)
        self.uncertain = uncertain


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def settings(env_file):
    key = ""
    if env_file.is_file():
        for line in env_file.read_text(encoding="utf-8-sig").splitlines():
            name, sep, value = line.strip().removeprefix("export ").partition("=")
            if sep and name.strip() == "ZHIPU_API_KEY":
                key = value.strip()
                if len(key) > 1 and key[0] in ("'", '"') and key[-1] == key[0]:
                    key = key[1:-1]
    key = key or os.getenv("ZHIPU_API_KEY")
    if not key or not re.fullmatch(r"[A-Za-z0-9._~+/-]+=*", key):
        raise ValueError(
            f"Missing or invalid ZHIPU_API_KEY in {env_file}. "
            "Configure a standard Zhipu API Key, or confirm with the user whether to temporarily switch to --provider local."
        )
    return key, MODEL


def page_payload(image, model):
    stream = BytesIO()
    image.save(stream, format="PNG")
    mime = "image/png"
    if stream.tell() > 10_000_000:
        stream = BytesIO()
        image.convert("RGB").save(stream, format="JPEG", quality=94, optimize=True)
        mime = "image/jpeg"
    if stream.tell() > 10_000_000:
        raise ValueError("GLM-OCR rendered image exceeds 10 MB.")
    contents = b64encode(stream.getvalue()).decode("ascii")
    return {"model": model, "file": f"data:{mime};base64,{contents}", "request_id": uuid4().hex}


def request(payload, key):
    req = Request(ENDPOINT, data=json.dumps(payload).encode("utf-8"), method="POST",
                  headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    try:
        with build_opener(NoRedirect()).open(req, timeout=300) as response:
            body = response.read(8_000_001)
            if len(body) > 8_000_000:
                raise RequestFailure(f"{NAME} response exceeds the supported size.", uncertain=True)
            result = json.loads(body)
    except HTTPError as error:
        raise RequestFailure(f"{NAME} HTTP {error.code}.", uncertain=error.code >= 500) from None
    except (URLError, TimeoutError, OSError, UnicodeError, json.JSONDecodeError):
        raise RequestFailure(f"{NAME} request outcome could not be confirmed.", uncertain=True) from None
    if not isinstance(result, dict):
        raise RequestFailure(f"Invalid {NAME} response.", uncertain=True)
    return result


def box_coordinates(box, width, height):
    if not isinstance(box, list) or len(box) != 4 or any(type(n) not in (int, float) for n in box):
        return None
    if all(0 <= n <= 1 for n in box):
        return box
    if all(type(n) in (int, float) and n > 0 for n in (width, height)):
        return [value / extent for value, extent in zip(box, (width, height, width, height))]
    return None


def table_grid(content):
    from lxml import etree, html

    try:
        table = html.fromstring(content, parser=html.HTMLParser(no_network=True))
        if table.tag != "table" or table.xpath(".//table"):
            return {}
        rows = table.xpath("./tr|./thead/tr|./tbody/tr|./tfoot/tr")
        if not 1 <= len(rows) <= 1000:
            return {}
        cells, occupied = [], set()
        for row_number, row in enumerate(rows):
            column = 0
            for cell in row.xpath("./th|./td"):
                while (row_number, column) in occupied:
                    column += 1
                height = int(cell.get("rowspan", "1"))
                width = int(cell.get("colspan", "1"))
                if not (1 <= height <= len(rows) - row_number and 1 <= width <= 100 - column):
                    return {}
                slots = {(y, x) for y in range(row_number, row_number + height)
                         for x in range(column, column + width)}
                if occupied.intersection(slots):
                    return {}
                occupied.update(slots)
                for br in cell.iter("br"):
                    br.tail = "\n" + (br.tail or "")
                cells.append({"row": row_number, "col": column, "rowspan": height, "colspan": width,
                              "header": cell.tag == "th", "text": cell.text_content().strip()})
                column += width
        if cells:
            return {"rows": len(rows), "cols": max(col for _, col in occupied) + 1, "cells": cells}
    except (etree.LxmlError, ValueError):
        pass
    return {}


def decode(response):
    if error := response.get("error"):
        code = str(error.get("code", "")) if isinstance(error, dict) else ""
        detail = f" (code {code})" if re.fullmatch(r"\d{3,8}", code) else ""
        raise RequestFailure(f"{NAME} API error{detail}.")
    pages = response.get("layout_details")
    markdown = response.get("md_results")
    if not pages and isinstance(markdown, str):
        pages = [[]]
    if not isinstance(pages, list) or len(pages) != 1 or not isinstance(pages[0], list):
        raise ValueError("GLM-OCR did not return a single page of layout details.")

    page_sizes = (response.get("data_info") or {}).get("pages") or [{}]
    page_size = page_sizes[0]
    blocks = []
    for region in pages[0]:
        label = region["label"]
        if label in PAGE_FURNITURE:
            continue
        kind = KINDS.get(label, "text")
        box = box_coordinates(region.get("bbox_2d"), page_size.get("width"), page_size.get("height"))
        # Figures are cropped from the original PDF by the shared renderer.
        text = "" if kind == "figure" else region.get("content") or ""
        block = {"kind": kind, "bbox": box, "text": text}
        if kind == "table" and (grid := table_grid(text)):
            block.update(grid, text="")
        blocks.append(block)
    if not blocks:
        if not isinstance(markdown, str):
            raise ValueError("GLM-OCR returned no page contents.")
        if markdown.strip():
            blocks.append({"kind": "text", "text": markdown, "issue": "缺少版面区块，按原页复核"})
    return {"blocks": blocks}


def equation_numbers(page):
    left, bottom, right, top = page.get_bbox()
    with closing(page.get_textpage()) as original:
        labels = dict.fromkeys(re.findall(r"\((\d{1,4}(?:\.\d+)?[a-z]?)\)", original.get_text_range()))
        for label in labels:
            with closing(original.search(f"({label})")) as matches:
                while hit := matches.get_next():
                    x, y0, _, y1 = original.get_charbox(hit[0])
                    yield label, (x - left) / (right - left), (top - (y0 + y1) / 2) / (top - bottom)


def join_split_formulas(page, blocks):
    if page.get_rotation():
        return blocks
    numbers = None
    joined = []
    for current in blocks:
        previous = joined[-1] if joined else None
        if (previous and previous["kind"] == current["kind"] == "formula"
                and all(block["bbox"] and not block["issue"] and r"\tag" not in block["text"]
                        for block in (previous, current))):
            x0, y0, x1, y1 = previous["bbox"]
            left, top, right, bottom = current["bbox"]
            if 0 <= top - y1 <= 0.02 and abs(left - x0) <= 0.02 and min(x1, right) > max(x0, left):
                if numbers is None:
                    numbers = list(equation_numbers(page))
                edge = max(x1, right)
                candidates = [(label, y) for label, x, y in numbers
                              if edge - 0.015 <= x <= edge + 0.08 and y0 <= y <= bottom]
                # A single printed number centered between the two rows identifies the same equation.
                if len(candidates) == 1:
                    label, center = candidates[0]
                    if abs(center - (y0 + bottom) / 2) <= min(0.009, (bottom - y0) / 6):
                        joined[-1] = {**previous, "bbox": [min(x0, left), y0, edge, bottom],
                                      "text": (r"\begin{aligned}" + "\n& " + previous["text"] + r" \\"
                                               + "\n& " + current["text"] + "\n" + rf"\end{{aligned}}\tag{{{label}}}")}
                        continue
        joined.append(current)
    return joined
