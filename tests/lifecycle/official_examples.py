"""Compare the pinned APA and IEEE assets with publisher-authored examples."""
from pathlib import Path
import re
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "school" / "paper_search_school" / "lifecycle"))
from common import now, read_json, write_json
from formats import CATALOG, catalog, render

EXAMPLES = {
    "apa7": {
        "url": "https://apastyle.apa.org/style-grammar-guidelines/references/examples/journal-article-references",
        "required": ("(grady et al., 2019)", "grady, j. s., her, m., moreno, g., perez, c., & yelinek, j.",
                     "psychology of popular media culture, 8(3), 207–217",
                     "https://doi.org/10.1037/ppm0000185", "article e01346"),
        "records": [
            {"id": "grady", "title": "Emotions in storybooks: A comparison of storybooks that represent ethnic and racial groups in the United States",
             "authors": [{"family": family, "given": given} for family, given in
                         (("Grady", "J. S."), ("Her", "M."), ("Moreno", "G."), ("Perez", "C."), ("Yelinek", "J."))],
             "venue": "Psychology of Popular Media Culture", "volume": "8", "issue": "3",
             "pages": "207-217", "doi": "10.1037/ppm0000185", "year": 2019, "language": "en"},
            {"id": "sample-number", "title": "Example article identifier", "authors": [{"family": "Chen", "given": "G."}],
             "venue": "Example Research", "year": 2026, "volume": "8", "issue": "3",
             "article_number": "e01346", "language": "en"},
        ],
    },
    "ieee": {
        "url": "https://procomm.ieee.org/transactions-of-professional-communication/for-prospective-authors/guidelines-to-follow/guidelines-for-preparing-references/",
        "required": ("[1]", "i. thompson", "women and feminism in technical communication",
                     "journal of business and technical communication", "vol. 13", "no. 2", "154–178", "1999"),
        "records": [
            {"id": "thompson", "title": "Women and feminism in technical communication",
             "authors": [{"family": "Thompson", "given": "I."}], "venue": "Journal of Business and Technical Communication",
             "volume": "13", "issue": "2", "pages": "154-178", "year": 1999, "language": "en"},
        ],
    },
}


def main():
    verified = {}
    with tempfile.TemporaryDirectory() as tmp:
        profiles = catalog()
        for style, example in EXAMPLES.items():
            receipt = render(tmp, profiles[style], example["records"], draft=True, check=False)
            formatted = Path(receipt["markdown"]).read_text(encoding="utf-8")
            normalized = re.sub(r"\s+", " ", formatted.replace("*", "").replace("\\", "")).casefold()
            missing = [term for term in example["required"] if term not in normalized]
            if missing:
                raise AssertionError(f"{style} official sample differs: {missing}\n{formatted}")
            verified[style] = {"tested": "English journal articles", "source": example["url"], "at": now()}
    print("Verified publisher examples:", ", ".join(verified))
    if "--record-acceptance" in sys.argv:
        assets = read_json(CATALOG)
        for style in assets["formats"]:
            if style["id"] in verified:
                record = verified[style["id"]]
                watch = style["watch"]
                if watch["url"] != record["source"]:
                    style["watch"] = {"url": record["source"]}
                style.update(status="accepted", last_reviewed=record["at"][:10],
                             verified_types=["article-journal"], verified_languages=["en"],
                             offline_review=record["source"])
        write_json(CATALOG, assets)
        root = CATALOG.parents[2]
        write_json(root / "work" / "pilot-20261130" / "format-official-examples.json", verified)


if __name__ == "__main__":
    main()
