"""Check real literature tasks using two downloaded PLOS ONE fixtures and Crossref receipts."""
import argparse
from pathlib import Path
import re
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "school" / "paper_search_school" / "lifecycle"))
from aufe import search_log, verify_file
from citations import from_crossref
from common import digest, now, read_json, write_json
from formats import catalog, render
from papers import adopt, proposal, report
from parse_pdf import parse


IDS = ("0258162", "0300418")


def run(fixtures, job, pandoc, parse_local):
    records, papers = [], []
    for article in IDS:
        filename = fixtures / f"{article}.pdf"
        metadata = from_crossref(read_json(fixtures / f"{article}-crossref.json")["message"])
        official = f"https://journals.plos.org/plosone/article?id=10.1371/journal.pone.{article}"
        publisher = {**metadata, "id": f"plos-{article}", "source_kind": "publisher", "source_url": official,
                     "article_number": f"e{article}", "version": "issue", "language": "en"}
        reference = {**publisher, "year": publisher["year"] - 1}
        records.append({"reference": reference, "sources": [publisher, metadata], "evidence_complete": True})
        checked = dict.fromkeys(("title_match", "authors_match", "year_match", "version_match", "full_text"), True)
        checked.update(sha256=digest(filename), note="Check official PLOS printable PDF and Crossref record.",
                       visual_identity_note="Identity cross-checked on PDF page 1.")
        item = adopt(job, filename, {**publisher, "acquisition": "publisher-open-access"}, checked)
        papers.append(item)
    search_log(job, {"question": "农村电商参与与农户信贷或创业行为有何关系？", "database": "PLOS ONE / Crossref",
                     "query": "农村电商 农户 信贷 创业 / rural e-commerce China farmer credit entrepreneurship",
                     "observed_at": now(), "scope": "中英文线索，范围限定为有正式出处和公开原文的期刊论文",
                     "result_count": len(papers), "results": [{"source_url": p["source_url"], "title": p["title"]}
                                                               for p in papers]})
    write_json(job / "screening.json", {"include": "期刊正式版，研究农村电商、使用中国农户数据，全文可获得。",
                                       "exclude": "重复版本、无正式来源、未报告农户层面结果。",
                                       "included_dois": [p["doi"] for p in papers]})
    result = verify_file(job, records)
    assert result["statuses"] == ["incorrect_fields"] * 2, result
    notice = from_crossref(read_json(fixtures / "0292249-crossref.json")["message"])
    assert any(item["doi"] == "10.1371/journal.pone.0360864"
               for item in notice["publication_relations"]["updated-by"])
    e1 = {"paper_id": papers[0]["id"], "page": 11, "citekey": "plos-0258162",
          "finding": "研究将数字信贷行为作为结果，分别展示编号的估计方程。"}
    e2 = {"source_url": records[1]["sources"][0]["source_url"], "citekey": "plos-0300418",
          "finding": "出版商摘要所述研究关注农户创业行为，使用中国家庭追踪调查数据。"}
    base = {"title": "农村电商参与与农户行为", "research_question": "信贷和创业结果有哪些可比性？",
            "methods": "对照两个研究的定义、样本和识别设计。", "data": "已公开的论文。原始调查数据可得性待确认。",
            "findings": "两项研究针对不同结果，需分别解释。", "limitations": "当前结论限于已阅读的原文与摘要。"}
    report(job, {**base, "id": "full-reading", "scope": "full_text", "evidence": [e1]})
    report(job, {**base, "id": "abstract-reading", "scope": "abstract", "evidence": [e2]})
    review = report(job, {**base, "id": "review", "scope": "literature_review",
                           "gaps": "结果变量和因果条件需要进一步可比化。",
                           "next_question": "不同地区信贷使用与新创业的变化是否一致？", "evidence": [e1, e2],
                           "themes": [{"title": "结果变量", "synthesis": "区分信贷决策和创业决策。", "evidence": [e1, e2]}]})
    data = {**base, "background": "两篇文献均关注电商参与，分别考察信贷和创业。",
            "feasibility": "先确认变量和数据权限。", "timeline": "先筛选文献并定义变量，再验证数据可行性。",
            "evidence": [e1, e2]}
    opened = proposal(job, data)
    template = job / "sample-template.md"
    template.write_text("# 研究目标\n# 数据可得性\n", encoding="utf-8")
    proposal(job, {**data, "id": "template-proposal", "template": {
        "applicability": "合成测试模板", "source_sha256": digest(template),
        "sections": [{"key": "research_question", "heading": "研究目标"},
                     {"key": "data", "heading": "数据可得性"}]}})
    verified = read_json(job / "reference-verification.json")
    for style in ("gb7714-2025-numeric", "gb7714-2025-author-date", "apa7", "ieee"):
        for name, path in (("review", review["report"]), ("proposal", opened["proposal"])):
            text = Path(path).read_text(encoding="utf-8")
            formatted = render(job, catalog()[style], verified, document=text, executable=pandoc,
                               output_name=name, check=False)
            output = Path(formatted["markdown"])
            markdown = output.read_text(encoding="utf-8")
            links = re.findall(r"\]\((\.\./\.\./\.\./papers/[^#)]+)#page=\d+\)", markdown)
            assert links and all((output.parent / link).is_file() for link in links), formatted
    if parse_local:
        for item, pages in zip(papers, ("11", "12,13")):
            parsed = parse(job, item["id"], "local", pages, False, False, job / ".env")
            assert not parsed["action_required"], parsed["action_required"]
            folder = Path(parsed["markdown"]).parent
            moved = job / "relocated" / folder.name
            shutil.copytree(folder, moved, dirs_exist_ok=True)
            markdown = (moved / "document.md").read_text(encoding="utf-8")
            links = re.findall(r"\]\((source\.pdf(?:#page=\d+)?|figures/[^)]+)\)", markdown)
            assert links and all((moved / link.split("#")[0]).is_file() for link in links)
            assert digest(moved / "source.pdf") == item["sha256"]
            assert not parse(job, item["id"], "local", pages, False, False, job / ".env")["attempted"]
    write_json(job / "smoke.json", {"topic_search": "pass", "public_pdf_adoption": "pass",
                                   "crossref_correction_and_notice": "pass", "reading_review_proposal": "pass",
                                   "four_styles_and_links": "pass", "local_selected_pages": "pass" if parse_local else "not_run"})


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("fixtures", type=Path)
    cli.add_argument("job", type=Path)
    cli.add_argument("--pandoc", required=True)
    cli.add_argument("--parse-local", action="store_true")
    args = cli.parse_args()
    run(args.fixtures, args.job, args.pandoc, args.parse_local)
