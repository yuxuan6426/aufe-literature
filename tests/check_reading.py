"""Offline regressions for editable Markdown, evidence links and cloud resumption."""
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skill" / "scripts"))

from browser_downloads import browser_download
from common import digest, read_json
from formats import catalog, render
from papers import adopt, proposal
from parse_pdf import normalized_blocks, parse, reviewed_blocks, table_markup
from volc import RequestFailure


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
                       "version": "issue", "source_url": "https://example.org/aufe"}
        self.review = dict.fromkeys(("title_match", "authors_match", "year_match", "version_match", "full_text"), True)
        self.review.update(sha256=digest(self.pdf), note="synthetic fixture", visual_identity_note="fixture metadata")
        self.env = self.root / ".env"
        self.env.write_text("VOLC_AGENT_API_KEY=synthetic-offline-key\n", encoding="utf-8")

    def test_browser_download_resumes_same_article_after_confirmed_completion(self):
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
        named_folder = self.root / "论文原件"
        named_folder.mkdir()
        collision = named_folder / "Research sample - Ada Chen - 2026.pdf"
        collision.write_bytes(b"existing file")
        adopted = adopt(self.root, self.pdf, self.record, self.review, download_id="article")
        named = self.root / adopted["named_pdf"]
        self.assertIn(adopted["id"], named.name)
        self.assertEqual(digest(named), self.review["sha256"])
        self.assertEqual(collision.read_bytes(), b"existing file")
        self.assertEqual(adopt(self.root, self.pdf, self.record, self.review, download_id="article")["named_pdf"],
                         adopted["named_pdf"])
        self.assertEqual(adopt(self.root, self.pdf, self.record, self.review)["named_pdf"], adopted["named_pdf"])
        self.assertEqual(digest(self.root / "papers" / adopted["id"] / "source.pdf"), self.review["sha256"])

        with self.pdf.open("ab") as changed:
            changed.write(b"\n% different file")
        with self.assertRaisesRegex(ValueError, "differs from the completed browser receipt"):
            adopt(self.root, self.pdf, self.record, self.review, download_id="article")

    def test_browser_pdf_filename_handles_reserved_names_punctuation_and_long_titles(self):
        record = {**self.record, "title": 'CON.txt: 乡村/电商? ' + "检索" * 100,
                  "authors": ["甲/乙", "丙"]}
        browser_download(self.root, "article", {**record, "browser": "edge", "state": "completed",
                         "note": "Finished", "file": str(self.pdf)})
        adopted = adopt(self.root, self.pdf, record, self.review, download_id="article")
        name = Path(adopted["named_pdf"]).name
        self.assertTrue(name.startswith("论文 CON.txt 乡村 电商"))
        self.assertTrue(name.endswith(" - 甲 乙 等 - 2026.pdf"))
        self.assertLessEqual(len(name.encode("utf-8")), 150)
        self.assertEqual(digest(self.root / adopted["named_pdf"]), self.review["sha256"])

    def test_cloud_package_uses_local_figures_and_editable_math_table(self):
        block = {"bbox": [0.1, 0.1, 0.7, 0.6]}
        blocks = [
            {**block, "kind": "formula", "text": r"I=\sum_i w_i x_i"},
            {**block, "kind": "table", "text": "Observed data", "rows": 2, "cols": 2,
             "cells": [cell(0, 0, "Columns", 2, True), cell(1, 0, "East"), cell(1, 1, "12.50")]},
            {**block, "kind": "figure", "text": "Figure 1"},
        ]
        response = {"id": "fixture", "status": "completed", "usage": {"input_tokens": 123},
                    "output": [{"type": "message", "content": [{"type": "output_text", "text": json.dumps({"blocks": blocks})}]}]}
        paper = adopt(self.root, self.pdf, self.record, self.review)
        with patch("volc.request", return_value=response) as request:
            result = parse(self.root, paper["id"], "volc-agent-plan", "1", True, False, self.env)
            self.assertEqual(result["attempted"], [1])
            self.assertEqual(parse(self.root, paper["id"], "volc-agent-plan", "1", True, False, self.env)["attempted"], [])
            self.assertEqual(request.call_count, 1)
        folder = Path(result["markdown"]).parent
        moved = self.root / "moved"
        shutil.copytree(folder, moved)
        markdown = (moved / "document.md").read_text(encoding="utf-8")
        self.assertIn(r"I=\sum_i w_i x_i", markdown)
        self.assertIn('colspan="2"', markdown)
        self.assertIn("12.50", markdown)
        self.assertEqual(len(list((moved / "figures").glob("*.png"))), 1)
        manifest = read_json(moved / "parse-manifest.json")
        self.assertEqual(digest(moved / manifest["source_pdf"]), manifest["source_sha256"])
        self.assertEqual(manifest["checkpoints"]["1"]["volc-agent-plan"]["request_id"], "fixture")

    def test_uncertain_response_is_not_automatically_replayed(self):
        paper = adopt(self.root, self.pdf, self.record, self.review)
        with patch("volc.request", side_effect=RequestFailure("Uncertain", uncertain=True)) as request:
            result = parse(self.root, paper["id"], "volc-agent-plan", "1", True, False, self.env)
            self.assertEqual(result["action_required"][0]["status"], "uncertain")
            parse(self.root, paper["id"], "volc-agent-plan", "1", True, False, self.env)
            self.assertEqual(request.call_count, 1)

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
