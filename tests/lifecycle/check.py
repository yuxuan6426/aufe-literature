"""Validate citation decisions, renderer cues, and the pilot gate offline."""
from pathlib import Path
import shutil
import ssl
import sys
import tempfile
import unittest
from urllib.error import URLError

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "school" / "paper_search_school" / "lifecycle"))

from citations import from_crossref, verify
from common import digest, public_url, read_json
from formats import catalog, check_style, fingerprint, render, source_check, style_path
from pilot import Pilot, registry

SUPPLIED = {"id": "case", "raw": "Original citation", "title": "Benefits of evidence",
            "authors": [{"given": "Ada", "family": "Chen"}], "venue": "Research Review",
            "year": 2025, "volume": "3", "issue": "2", "pages": "12-19",
            "doi": "10.1234/evidence", "type": "article-journal"}
URL = "https://example.org/evidence"
SOURCE = {**SUPPLIED, "source_url": URL, "source_kind": "publisher", "version": "issue"}
POLICY = {"automation_allowed": True, "url": "https://example.org/policy",
          "note": "Test policy", "round": 1}


class CitationTests(unittest.TestCase):
    def test_verified_and_normalized(self):
        query = {**SUPPLIED, "doi": "https://doi.org/10.1234/EVIDENCE", "pages": "12–19"}
        result = verify(query, [SOURCE], True)
        self.assertEqual(result["status"], "verified")
        self.assertEqual(result["corrected"]["doi"], SUPPLIED["doi"])
        self.assertEqual(result["original"]["raw"], "Original citation")

    def test_incomplete_evidence_prevents_correction(self):
        result = verify({**SUPPLIED, "pages": "2-9"}, [SOURCE])
        self.assertEqual(result["status"], "incorrect_fields")
        self.assertIsNone(result["corrected"])

    def test_wrong_doi_and_ambiguous_titles(self):
        different = {**SOURCE, "title": "Another work"}
        correct = {**SOURCE, "doi": "10.1234/other"}
        self.assertEqual(verify(SUPPLIED, [different, correct], True)["status"], "doi_points_elsewhere")
        no_doi = {**SUPPLIED, "doi": ""}
        self.assertEqual(verify(no_doi, [SOURCE, correct], True)["status"], "multiple_candidates")

    def test_no_doi_use_confirmed_record(self):
        query = {**SUPPLIED, "doi": ""}
        record = {**SOURCE, "doi": ""}
        result = verify(query, [record], True)
        self.assertEqual(result["status"], "verified")
        self.assertNotIn("doi", result["corrected"])

    def test_version_mismatch_and_publication_updates(self):
        online = {**SOURCE, "year": 2024, "version": "ahead-of-print"}
        final = {**SOURCE, "updates": ["correction"]}
        result = verify(SUPPLIED, [online, final], True)
        self.assertEqual(result["status"], "version_conflict")
        self.assertEqual(result["publication_updates"], ["correction"])
        self.assertEqual(result["conflicts"]["year"], [2024, 2025])

    def test_date_from_final_issue_and_lead_only(self):
        work = {"DOI": "10.1234/test", "title": ["Paper"], "author": [{"family": "T"}], "type": "journal-article",
                "published-online": {"date-parts": [[2024, 6]]},
                "published-print": {"date-parts": [[2025, 1]]}}
        self.assertEqual((from_crossref(work)["year"], from_crossref(work)["online_year"]), (2025, 2024))
        self.assertEqual(from_crossref(work)["type"], "article-journal")
        self.assertEqual(verify(SUPPLIED, [{**SOURCE, "source_kind": "lead"}], True)["status"], "insufficient_evidence")

    def test_reject_session_links(self):
        for value in ("https://x.vpn2.aufe.edu.cn/p", "https://webvpn.swufe.edu.cn/https/77726476706e69737468656265737421aa/p",
                      "https://vpn.zuel.edu.cn/p", "https://example.org/p?Sangfor_sessid=a",
                      "https://example.org/?mhEnc=opaque", "https://127.0.0.1/"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                public_url(value)


class PilotTests(unittest.TestCase):
    def test_catalog_and_shared_provider(self):
        db = registry()
        self.assertEqual(db["econlit"]["provider"], db["ebsco"]["provider"])
        self.assertEqual(db["vip"]["catalog_positions"], ["zh:2", "en:7"])

    def test_provider_limit_pause_and_round_budget(self):
        with tempfile.TemporaryDirectory() as temp:
            use = Pilot(temp)
            t = "2026-11-30T13:00:00+08:00"
            a = use.claim("ebsco", "search", POLICY, t)
            b = use.claim("cnki", "search", POLICY, t)
            with self.assertRaisesRegex(ValueError, "concurrency"):
                use.claim("vip", "search", POLICY, t)
            use.finish(b["id"], "ok", "Observed test result", t)
            with self.assertRaisesRegex(ValueError, "concurrency"):
                use.claim("econlit", "search", POLICY, t)
            use.finish(a["id"], "captcha", "Test challenge", t)
            with self.assertRaisesRegex(ValueError, "paused"):
                use.claim("econlit", "search", POLICY, t)
            use.recover("ebsco", "Fixture access restored")
            with self.assertRaisesRegex(ValueError, "60 seconds"):
                use.claim("econlit", "search", POLICY, "2026-11-30T13:00:20+08:00")
            with self.assertRaisesRegex(ValueError, "specified round"):
                use.claim("ebsco", "search", POLICY, "2026-11-30T13:05:00+08:00")
            self.assertEqual(use.claim("econlit", "search", POLICY, "2026-11-30T13:05:00+08:00")["provider"], "ebsco")

    def test_route_promotes_only_after_two_observations(self):
        data = {"database": "web-of-science", "round": 1, "observed_at": "2026-11-30T13:00:00+08:00",
                "mode": "manual", "note": "Test observation of a matched citation", "sample": "Trial",
                "sample_source": URL, "stages": dict.fromkeys(("entry", "institution", "search", "metadata"), "ok")}
        with tempfile.TemporaryDirectory() as temp:
            use = Pilot(temp)
            use.record({**data, "stages": {"entry": "ok", "search": "no_result"}})
            with self.assertRaisesRegex(ValueError, "passing first"):
                use.record({**data, "round": 2, "observed_at": "2026-12-07T13:00:00+08:00"})
            use.record(data)
            with self.assertRaisesRegex(ValueError, "seven days"):
                use.record({**data, "round": 2, "observed_at": "2026-12-06T13:00:00+08:00"})
            self.assertNotIn("institutional", use.report()["route_counts"])
            use.record({**data, "round": 2, "observed_at": "2026-12-07T13:00:00+08:00"})
            self.assertEqual(use.report()["route_counts"]["institutional"], 1)


class FormatTests(unittest.TestCase):
    def test_check_change_rejects_challenges_and_marks_offline(self):
        payload = b"<body>Guide v.1 <nav>other stuff</nav></body>"
        hash_value, _ = fingerprint(payload, "text/html", None, {"require": "Guide"})
        spec = {"url": URL, "sha256": hash_value, "version_pattern": r"v\.\d+", "require": "Guide"}
        fetcher = lambda url: (payload, "text/html", "utf-8", url)
        self.assertEqual(source_check(spec, fetcher)["status"], "unchanged")
        updated = lambda url: (payload.replace(b"v.1", b"v.2"), "text/html", "utf-8", url)
        self.assertEqual(source_check(spec, updated)["observed_version"], "v.2")
        offline = lambda url: (_ for _ in ()).throw(URLError("offline"))
        self.assertEqual(source_check(spec, offline)["status"], "unavailable")
        cert_error = lambda url: (_ for _ in ()).throw(URLError(ssl.SSLCertVerificationError(1, "test")))
        certificate_check = source_check(spec, cert_error)
        self.assertEqual(certificate_check["status"], "unavailable")
        self.assertEqual(certificate_check["reason"], "TLS certificate verification failed")
        challenge = lambda url: (b"<body>Access verification</body>", "text/html", "utf-8", url)
        self.assertEqual(source_check(spec, challenge)["status"], "unavailable")
        with tempfile.TemporaryDirectory() as temp:
            style = {"id": "test-style", "version": "1", "watch": spec}
            self.assertEqual(check_style(temp, style, fetcher=fetcher)["status"], "unchanged")
            result = check_style(temp, style, refresh=True, fetcher=updated)
            self.assertEqual(result["choices"], ["review_new_rules", "use_saved_version"])
            self.assertEqual(result["text_changes"], [{"before": "v.1", "after": "v.2"}])

    @unittest.skipUnless(shutil.which("pandoc"), "Pandoc is required for output checks")
    def test_every_pinned_asset_can_render_and_exports_csl_json(self):
        records = [SUPPLIED,
                   {**SUPPLIED, "id": "sameyear", "title": "Constraints of evidence", "pages": "", "article_number": "e0001"},
                   {**SUPPLIED, "id": "book", "title": "Evidence Handbook", "type": "book",
                    "publisher": "Example Press", "publisher_place": "Example City"},
                   {**SUPPLIED, "id": "zh", "title": "文献证据", "authors": ["张三", "李四", "王五", "赵六"],
                    "venue": "研究前沿", "language": "zh-CN", "doi": "", "type": "article-journal"}]
        with tempfile.TemporaryDirectory() as temp:
            available = 0
            for item in catalog().values():
                if not item.get("csl_sha256"):
                    continue
                with self.subTest(style=item["id"]):
                    available += 1
                    self.assertEqual(item["csl_sha256"], digest(style_path(item)))
                    result = render(temp, item, records, draft=True, check=False)
                    text = Path(result["markdown"]).read_text(encoding="utf-8")
                    self.assertNotIn("[@case]", text)
                    self.assertIn("benefits of evidence", " ".join(text.casefold().split()))
                    self.assertEqual(len(read_json(result["csl_json"])), 4)
                    self.assertEqual(read_json(result["csl_json"])[1]["number"], "e0001")
            self.assertGreaterEqual(available, 25)

    def test_unknown_source_and_candidate_fail_before_final_render(self):
        item = {**catalog()["apa7"], "status": "candidate"}
        with tempfile.TemporaryDirectory() as temp, self.assertRaisesRegex(ValueError, "pending verification"):
            render(temp, item, [SUPPLIED], check=False)

    @unittest.skipUnless(shutil.which("pandoc"), "Pandoc is required for output checks")
    def test_gb7714_preprint_exports_type_version_and_verified_dates(self):
        record = {
            "id": "preprint", "title": "Sample evidence", "authors": ["Ada Chen"],
            "venue": "arXiv", "type": "manuscript", "version": "preprint", "language": "en",
            "url": "https://arxiv.org/abs/2601.12345v2",
            "year": 2026, "issued_date": "2026-01-20", "accessed": "2026-01-29",
        }
        with tempfile.TemporaryDirectory() as temp:
            for style_id in ("gb7714-2025-numeric", "gb7714-2025-author-date"):
                with self.subTest(style=style_id):
                    style = catalog()[style_id]
                    result = render(temp, style, [{"status": "verified", "corrected": record}], check=False)
                    bibliography = Path(result["markdown"]).read_text(encoding="utf-8")
                    self.assertIn("PP/OL", bibliography)
                    self.assertIn("V2", bibliography)
                    self.assertIn("arXiv", bibliography)
                    self.assertIn("2026-01-20", bibliography)
                    self.assertIn("2026-01-29", bibliography)
                    canonical = read_json(result["csl_json"])[0]
                    self.assertEqual(canonical["type"], "article")
                    self.assertEqual(canonical["version"], "2")
                    missing = {key: value for key, value in record.items() if key != "accessed"}
                    with self.assertRaisesRegex(ValueError, "verified access date"):
                        render(temp, style, [{"status": "verified", "corrected": missing}], check=False)


if __name__ == "__main__":
    unittest.main(verbosity=2)
