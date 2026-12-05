"""Unified JSON CLI entry for the academic lifecycle engine (invoked by `paper-search` TypeScript CLI)."""
from __future__ import annotations

from contextlib import closing
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

_DIR = str(Path(__file__).resolve().parent)
if _DIR not in sys.path:
    sys.path.insert(0, _DIR)

import aufe
from common import digest, now, pdf_digest, write_json, write_text
from parse_pdf import CLOUD_PROVIDER, LocalParser, figure_assets, markdown_block, normalized_blocks, page_selection
import zhipu


def convert_standalone_pdf(
    pdf_path: Path,
    output_md: Path,
    *,
    title: str = "",
    provider: str = CLOUD_PROVIDER,
    pages: str | None = None,
    env_file: Path | None = None,
) -> dict:
    """Convert a standalone downloaded PDF into a Markdown reading package using Zhipu GLM-OCR (or local Docling)."""
    import pypdfium2 as pdfium

    pdf_path = Path(pdf_path).resolve()
    output_md = Path(output_md).resolve()
    folder = output_md.parent
    folder.mkdir(parents=True, exist_ok=True)
    source_sha = pdf_digest(pdf_path)

    cloud = provider == CLOUD_PROVIDER
    if cloud:
        env_path = Path(env_file) if env_file is not None else Path(
            os.environ.get("PAPER_SEARCH_WORKSPACE") or os.environ.get("AUFE_WORKSPACE") or Path.cwd()
        ) / ".env"
        key, model = zhipu.settings(env_path)
    elif provider == "local":
        cache = Path(os.getenv("HF_HOME") or Path.home() / ".cache" / "huggingface") / "hub"
        snapshots = cache / "models--docling-project--CodeFormulaV2" / "snapshots"
        weights = any(cfg.with_name("model.safetensors").is_file() for cfg in snapshots.glob("*/config.json"))
        artifacts = os.getenv("PAPER_SEARCH_LOCAL_MODELS_DIR") or os.getenv("AUFE_MODELS")
        if artifacts:
            artifacts = Path(artifacts)
            weights = (artifacts / "docling-project--CodeFormulaV2" / "model.safetensors").is_file()
        local = LocalParser(weights, artifacts)
    else:
        raise ValueError(f"Unsupported PDF parsing provider: {provider}")

    rel_pdf = os.path.relpath(pdf_path, folder).replace("\\", "/")
    heading_title = title.strip() or pdf_path.stem
    contents = [f"# {heading_title}", f"[原始论文 PDF]({rel_pdf})"]
    page_summaries = []

    with pdfium.PdfDocument(pdf_path) as document:
        total_pages = len(document)
        selected = page_selection(pages, total_pages)
        for number in selected:
            contents.append(f'<a id="p{number:04d}"></a>\n\n## PDF 第 {number} 页 · [原页]({rel_pdf}#page={number})')
            with closing(document[number - 1]) as pdf_page:
                if cloud:
                    with closing(pdf_page.render(scale=3, rev_byteorder=True)) as bitmap:
                        payload = zhipu.page_payload(bitmap.to_pil(), model)
                    response = zhipu.request(payload, key)
                    candidate = zhipu.decode(response)
                    blocks = normalized_blocks(candidate["blocks"], cloud=True)
                    blocks = zhipu.join_split_formulas(pdf_page, blocks)
                else:
                    blocks = local.page(pdf_path, pdf_page, number)
                figure_assets(pdf_page, folder, number, provider, blocks)
            if not blocks:
                contents.append("> 本页无可转写内容。")
            for block in blocks:
                section = [f'<a id="{block["id"]}"></a>', markdown_block(block)]
                if block.get("issue"):
                    section.append(f"> 待核 · {block['issue']}。[原页]({rel_pdf}#page={number})")
                contents.append("\n\n".join(part for part in section if part.strip()))
            page_summaries.append({"page": number, "provider": provider, "blocks": len(blocks)})

    write_text(output_md, "\n\n".join(contents) + "\n")
    manifest_file = output_md.with_name(output_md.stem + ".parse-manifest.json")
    write_json(manifest_file, {
        "schema_version": 1,
        "source_pdf": str(pdf_path),
        "source_sha256": source_sha,
        "provider": provider,
        "updated_at": now(),
        "markdown": str(output_md),
        "pages": page_summaries,
    })
    return {
        "ok": True,
        "provider": provider,
        "markdown": str(output_md),
        "manifest": str(manifest_file),
        "pages_parsed": len(page_summaries),
    }


def main(argv: list[str] | None = None) -> int:
    args_list = list(sys.argv[1:] if argv is None else argv)
    if args_list and args_list[0] == "convert-pdf":
        import argparse

        cli = argparse.ArgumentParser(prog="lifecycle convert-pdf")
        cli.add_argument("command")
        cli.add_argument("pdf", type=Path)
        cli.add_argument("output", type=Path)
        cli.add_argument("--title", default="")
        cli.add_argument("--provider", choices=("local", CLOUD_PROVIDER), default=CLOUD_PROVIDER)
        cli.add_argument("--pages")
        workspace = Path(os.environ.get("PAPER_SEARCH_WORKSPACE") or os.environ.get("AUFE_WORKSPACE") or Path.cwd())
        cli.add_argument("--env", type=Path, default=workspace / ".env")
        try:
            parsed = cli.parse_args(args_list)
            res = convert_standalone_pdf(
                parsed.pdf, parsed.output, title=parsed.title,
                provider=parsed.provider, pages=parsed.pages, env_file=parsed.env,
            )
        except (KeyError, ImportError, ValueError, OSError, RuntimeError, subprocess.SubprocessError) as error:
            print(f"{type(error).__name__}: {error}", file=sys.stderr)
            return 2
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0

    try:
        result = aufe.execute(aufe.parser().parse_args(args_list))
    except (KeyError, ImportError, ValueError, OSError, RuntimeError, subprocess.SubprocessError) as error:
        print(f"{type(error).__name__}: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
