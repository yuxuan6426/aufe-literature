"""Offline regressions for editable Markdown, unified PDF naming/manifests, original retention/purging, and GLM-OCR priority."""
from base64 import b64decode
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "school" / "paper_search_school" / "lifecycle"))

from aufe import execute, parser
from browser_downloads import browser_download
from common import digest, read_json
from formats import catalog, render
from papers import adopt, proposal, purge_originals
from parse_pdf import normalized_blocks, parse, reviewed_blocks, table_markup
from zhipu import join_split_formulas


def cell(row, col, text, colspan=1, header=False):
    return dict(row=row, col=col, text=text, rowspan=1, colspan=colspan, header=header)


class ReadingTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.pdf = self.root / "fixture.pdf"
        Image.new("RGB", (320, 480), "white").save(self.pdf)
        self.record = {"title": "Research sample", "authors": ["Ada Chen"], "year": 2026,
                       "database": "SpringerLink", "version": "issue", "source_url": "https://example.org/aufe"}
        self.review = dict.fromkeys(("title_match", "authors_match", "year_match", "version_match", "full_text"), True)
        self.review.update(sha256=digest(self.pdf), note="synthetic fixture", visual_identity_note="fixture metadata")
        self.env = self.root / ".env"

    def test_browser_download_unified_naming_and_manifest_registration(self):
        observation = {"browser": "chrome", "title": self.record["title"],
                       "source_url": self.record["source_url"], "note": "Download submitted"}
        browser_download(self.root, "article", {**observation, "state": "pending"})
        browser_download(self.root, "article", {**observation, "state": "blocked", "note": "Browser warning"})
        with self.assertRaisesRegex(ValueError, "original browser"):
            adopt(self.root, self.pdf, self.record, self.review, download_id="article")

        partial = self.root / "fixture.pdf.crdownload"
        shutil.copyfile(self.pdf, partial)
        completed = {**observation, "state": "completed", "note": "Browser shows the download as finished"}
        with self.assertRaisesRegex(ValueError, "complete PDF"):
            browser_download(self.root, "article", {**completed, "file": str(partial)})
        self.assertEqual(browser_download(self.root, "article")["observations"][-1]["state"], "blocked")

        completed["file"] = str(self.pdf)
        receipt = browser_download(self.root, "article", completed)
        self.assertEqual(browser_download(self.root, "article", completed), receipt)
        self.assertEqual([item["state"] for item in receipt["observations"]], ["pending", "blocked", "completed"])

        adopted = adopt(self.root, self.pdf, self.record, self.review, download_id="article")
        named = self.root / adopted["named_pdf"]
        self.assertEqual(named.name, f"SpringerLink - 2026 - Research sample - {adopted['id']}.pdf")
        self.assertEqual(digest(named), self.review["sha256"])
        self.assertTrue(adopted["keep_original"])
        self.assertEqual(adopted["original_filename"], "fixture.pdf")
        self.assertEqual(adopted["browser"], "chrome")
        self.assertEqual(adopt(self.root, self.pdf, self.record, self.review, download_id="article")["named_pdf"],
                         adopted["named_pdf"])
        self.assertEqual(digest(self.root / "papers" / adopted["id"] / "source.pdf"), self.review["sha256"])

        registry_entries = read_json(self.root / "papers.json")
        self.assertEqual(len(registry_entries), 1)
        self.assertEqual(registry_entries[0]["source"], "SpringerLink")
        self.assertEqual(registry_entries[0]["named_pdf"], adopted["named_pdf"])
        manifest_md = (self.root / "paper-manifest.md").read_text(encoding="utf-8")
        self.assertIn("SpringerLink", manifest_md)
        self.assertIn(adopted["id"], manifest_md)
        self.assertIn("保留原件", manifest_md)

        with self.pdf.open("ab") as changed:
            changed.write(b"\n% different file")
        with self.assertRaisesRegex(ValueError, "differs from the completed browser receipt"):
            adopt(self.root, self.pdf, self.record, self.review, download_id="article")

    def test_browser_pdf_filename_handles_reserved_names_punctuation_and_long_titles(self):
        record = {**self.record, "database": "CNKI/知网", "title": 'CON.txt: 乡村/电商? ' + "检索" * 100,
                  "authors": ["甲/乙", "丙"]}
        browser_download(self.root, "article", {**record, "browser": "edge", "state": "completed",
                         "note": "Finished", "file": str(self.pdf)})
        adopted = adopt(self.root, self.pdf, record, self.review, download_id="article")
        name = Path(adopted["named_pdf"]).name
        self.assertTrue(name.startswith("CNKI 知网 - 2026 - 论文 CON.txt 乡村 电商"))
        self.assertTrue(name.endswith(f" - {adopted['id']}.pdf"))
        self.assertLessEqual(len(name.encode("utf-8")), 150)
        self.assertEqual(digest(self.root / adopted["named_pdf"]), self.review["sha256"])

    def test_headerless_table_keeps_original_rows(self):
        result = table_markup({"rows": 2, "cols": 2, "cells": [
            cell(0, 0, "Method"), cell(0, 1, "AUROC"),
            cell(1, 0, "Sample"), cell(1, 1, "78.2"),
        ]})
        self.assertEqual(result.count("<tr>"), 2)
        self.assertIn("<td>Method</td>", result)
        self.assertIn("<td>78.2</td>", result)
        self.assertNotIn("<td></td>", result)

    def test_adjacent_formula_rows_require_a_shared_printed_number(self):
        page = Mock()
        page.get_rotation.return_value = 0
        blocks = [
            {"kind": "formula", "text": "a=b", "bbox": [0.10, 0.13, 0.45, 0.157], "issue": ""},
            {"kind": "formula", "text": "c=d", "bbox": [0.10, 0.160, 0.40, 0.18], "issue": ""},
        ]
        with patch("zhipu.equation_numbers", return_value=[("8", 0.46, 0.155)]):
            result = join_split_formulas(page, blocks)
            self.assertEqual(len(result), 1)
            self.assertIn(r"\tag{8}", result[0]["text"])
            self.assertIn("a=b", result[0]["text"])
            self.assertIn("c=d", result[0]["text"])
        with patch("zhipu.equation_numbers", return_value=[("8", 0.46, 0.145), ("9", 0.46, 0.172)]):
            self.assertEqual(join_split_formulas(page, blocks), blocks)

    def test_parse_cli_defaults_to_zhipu_glm_ocr_unless_local_requested(self):
        cli = parser()
        for flags, provider, allowed in (
            ([], "zhipu-glm-ocr", True),
            (["--allow-cloud"], "zhipu-glm-ocr", True),
            (["--provider", "local"], "local", False),
            (["--provider", "local", "--allow-cloud"], "local", True),
            (["--no-cloud"], "local", False),
        ):
            with self.subTest(flags=flags), patch("aufe.parse") as parse_document:
                arguments = cli.parse_args(["parse", str(self.root), "paper", "--pages", "1",
                                            "--env", str(self.env), *flags])
                execute(arguments)
                parse_document.assert_called_once_with(self.root, "paper", provider, "1", allowed, False, self.env)

    def test_missing_zhipu_key_prompts_for_local_fallback_decision(self):
        paper = adopt(self.root, self.pdf, self.record, self.review)
        with patch.dict("os.environ", {"ZHIPU_API_KEY": ""}, clear=False):
            with self.assertRaisesRegex(ValueError, "--provider local"):
                parse(self.root, paper["id"], "zhipu-glm-ocr", "1", True, False, self.env)

    def test_zhipu_package_uses_full_key_structured_layout_and_supports_authorized_original_purge(self):
        key = "synthetic-offline-id.synthetic-offline-secret"
        self.env.write_text(f'ZHIPU_API_KEY="{key}"\n', encoding="utf-8")
        paper = adopt(self.root, self.pdf, self.record, self.review, keep_original=False)
        self.assertFalse(paper["keep_original"])
        with self.assertRaisesRegex(ValueError, "Parse .* before deleting"):
            purge_originals(self.root, [paper["id"]], confirm_delete=True)
        response = {
            "id": "fixture-task",
            "request_id": "fixture-request",
            "usage": {"total_tokens": 123},
            "md_results": "Fixture fallback",
            "data_info": {"pages": [{"width": 320, "height": 480}]},
            "layout_details": [[
                {"index": 0, "label": "title", "bbox_2d": [0.1, 0.1, 0.8, 0.2], "content": "OCR heading"},
                {"index": 1, "label": "formula", "bbox_2d": [20, 100, 300, 130], "content": "$$x^2$$"},
                {"index": 2, "label": "table", "bbox_2d": [20, 140, 300, 240],
                 "content": "<table><tr><th colspan='2'>Columns</th></tr><tr><td>East</td><td>12.50</td></tr></table>"},
                {"index": 3, "label": "image", "bbox_2d": [20, 250, 300, 310],
                 "content": "![Image](https://example.org/figure.png)"},
            ]],
        }
        with patch("zhipu.build_opener") as opener:
            handler = opener.return_value.open
            handler.return_value.__enter__.return_value.read.return_value = json.dumps(response).encode()
            with self.assertRaisesRegex(ValueError, "--allow-cloud"):
                parse(self.root, paper["id"], "zhipu-glm-ocr", "1", False, False, self.env)
            handler.assert_not_called()
            result = parse(self.root, paper["id"], "zhipu-glm-ocr", "1", True, False, self.env)
            self.assertEqual(result["attempted"], [1])
            self.assertEqual(result["pages"], [{"page": 1, "status": "extracted", "provider": "zhipu-glm-ocr"}])
            self.assertEqual(parse(self.root, paper["id"], "zhipu-glm-ocr", "1", True, False, self.env)["attempted"], [])
            handler.assert_called_once()
            request = handler.call_args.args[0]
            self.assertEqual(request.full_url, "https://open.bigmodel.cn/api/paas/v4/layout_parsing")
            self.assertEqual(request.get_header("Authorization"), f"Bearer {key}")
            payload = json.loads(request.data)
            self.assertEqual(payload["model"], "glm-ocr")
            self.assertEqual(set(payload), {"model", "file", "request_id"})
            encoding, image = payload["file"].split(",", 1)
            self.assertEqual(encoding, "data:image/png;base64")
            self.assertTrue(b64decode(image).startswith(b"\x89PNG\r\n\x1a\n"))
        folder = self.root / "moved"
        shutil.copytree(Path(result["markdown"]).parent, folder)
        markdown = (folder / "document.md").read_text(encoding="utf-8")
        self.assertIn("### OCR heading", markdown)
        self.assertIn("$$\nx^2\n$$", markdown)
        self.assertIn('colspan="2"', markdown)
        self.assertIn("12.50", markdown)
        self.assertNotIn("example.org/figure.png", markdown)
        self.assertEqual(len(list((folder / "figures").glob("*.png"))), 1)
        receipt = folder / "parse-manifest.json"
        manifest = read_json(receipt)
        self.assertEqual(digest(folder / manifest["source_pdf"]), manifest["source_sha256"])
        checkpoint = manifest["checkpoints"]["1"]["zhipu-glm-ocr"]
        self.assertEqual(checkpoint["request_id"], "fixture-request")
        self.assertEqual(checkpoint["task_id"], "fixture-task")
        self.assertEqual(checkpoint["usage"], {"total_tokens": 123})
        self.assertNotIn(key, receipt.read_text(encoding="utf-8"))

        with self.assertRaisesRegex(ValueError, "--confirm-delete"):
            purge_originals(self.root, [paper["id"]], confirm_delete=False)
        purged = purge_originals(self.root, [paper["id"]], confirm_delete=True)
        self.assertEqual(len(purged["purged"][0]["removed"]), 2)
        self.assertFalse((self.root / "papers" / paper["id"] / "source.pdf").exists())
        self.assertFalse((self.root / paper["named_pdf"]).exists())
        post_proposal = proposal(self.root, {"title": "Purged check", "evidence": [
            {"paper_id": paper["id"], "page": 1, "finding": "Retained parsed anchor.", "citekey": "chen"}]})
        self.assertIn(f"papers/{paper['id']}/document.md#p0001", Path(post_proposal["proposal"]).read_text(encoding="utf-8"))

    def test_zhipu_timeout_retains_client_receipt_and_stops_batch(self):
        image = Image.new("RGB", (320, 480), "white")
        image.save(self.pdf, save_all=True, append_images=[image])
        self.review["sha256"] = digest(self.pdf)
        self.env.write_text("ZHIPU_API_KEY=synthetic-offline-id.synthetic-offline-secret\n", encoding="utf-8")
        paper = adopt(self.root, self.pdf, self.record, self.review)
        with patch("zhipu.build_opener") as opener:
            handler = opener.return_value.open
            handler.side_effect = TimeoutError()
            result = parse(self.root, paper["id"], "zhipu-glm-ocr", "1-2", True, False, self.env)
            self.assertEqual(result["attempted"], [1])
            self.assertEqual(result["action_required"][0]["status"], "uncertain")
            self.assertEqual(parse(self.root, paper["id"], "zhipu-glm-ocr", "1-2", True, False, self.env)["attempted"], [])
            handler.assert_called_once()
            request_id = json.loads(handler.call_args.args[0].data)["request_id"]
        folder = Path(result["markdown"]).parent
        checkpoints = read_json(folder / "parse-manifest.json")["checkpoints"]
        self.assertEqual(checkpoints["1"]["zhipu-glm-ocr"]["request_id"], request_id)
        self.assertFalse(checkpoints.get("2"))

    def test_proposal_has_relative_page_and_citation(self):
        paper = adopt(self.root, self.pdf, self.record, self.review)
        result = proposal(self.root, {"title": "Research question", "evidence": [
            {"paper_id": paper["id"], "page": 1, "finding": "Source-grounded claim.", "citekey": "chen"}]})
        text = Path(result["proposal"]).read_text(encoding="utf-8")
        self.assertIn(f"papers/{paper['id']}/source.pdf#page=1", text)
        self.assertIn("[@chen]", text)
        self.assertEqual(result["template"], "generic")

    def test_pipe_table_escapes_cells(self):
        value = table_markup({"rows": 2, "cols": 1, "cells": [
            cell(0, 0, "A", header=True), cell(1, 0, "<B>|C")]})
        self.assertEqual(value, "| A |\n| --- |\n| &lt;B&gt;\\|C |")

    def test_cloud_invalid_coordinates_keep_editable_text_for_review(self):
        blocks = normalized_blocks([{"kind": "text", "text": "Evidence", "bbox": [0.0, 0.0, 1.1, 1.0]}], cloud=True)
        self.assertEqual(blocks[0]["text"], "Evidence")
        self.assertIsNone(blocks[0]["bbox"])
        self.assertTrue(blocks[0]["issue"])

    def test_review_keeps_only_target_article_and_sorts_its_front_matter(self):
        body = {"kind": "text", "text": "Body", "bbox": [0.1, 0.5, 0.4, 0.7]}
        title = {"kind": "heading", "text": "Title", "bbox": [0.1, 0.22, 0.8, 0.27]}
        neighbour = {"kind": "heading", "text": "Neighbour", "bbox": [0.1, 0.03, 0.8, 0.09]}
        result = reviewed_blocks([body, title, neighbour], {"keep": [[0, 0.2, 1, 1]], "front_until": 0.3})
        self.assertEqual(result, [title, body])

    def test_formatted_proposal_rebases_source_link(self):
        paper = adopt(self.root, self.pdf, self.record, self.review)
        result = proposal(self.root, {"title": "Question", "evidence": [
            {"paper_id": paper["id"], "page": 1, "finding": "Finding", "citekey": "chen"}]})
        record = {"status": "verified", "corrected": {**self.record, "id": "chen",
                  "venue": "Research Review", "pages": "1-2", "type": "article-journal", "language": "en"}}
        (self.root / "searches.json").write_text("[]", encoding="utf-8")
        document = Path(result["proposal"]).read_text(encoding="utf-8")
        document += "\n[Search record](searches.json)\n"
        output = Path(render(self.root, catalog()["gb7714-2025-numeric"], [record], document, check=False)["markdown"])
        link = f"../../papers/{paper['id']}/source.pdf"
        rendered = output.read_text(encoding="utf-8")
        self.assertIn(f"({link}#page=1)", rendered)
        self.assertIn("[Search record](../../searches.json)", rendered)
        self.assertIn("## 参考文献", rendered)
        self.assertTrue((output.parent / link).is_file())


if __name__ == "__main__":
    unittest.main(verbosity=2)
