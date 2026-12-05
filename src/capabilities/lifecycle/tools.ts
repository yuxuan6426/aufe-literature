import type { CliTool } from "../../core/tools.js";

export const LIFECYCLE_TOOLS: CliTool[] = [
  {
    name: "paper_adopt",
    description:
      "Adopt an identity-verified PDF into a task workspace (work/<job>), publish unified filename '来源 - 年份 - 题名 - paper_id.pdf', and update papers.json & paper-manifest.md.",
    inputSchema: {
      type: "object",
      properties: {
        job: { type: "string", description: "Task workspace directory path (e.g. work/thesis-2026)" },
        pdf: { type: "string", description: "Path to the downloaded PDF file" },
        record: { description: "Path to bibliographic record JSON or inline object (title, authors, year, version, source_url, doi)" },
        review: { description: "Path to PDF identity review JSON or inline object (sha256, title_match, authors_match, year_match, version_match, full_text, note)" },
        downloadId: { type: "string", description: "Optional institutional browser download receipt ID" },
        keepOriginal: { type: "boolean", description: "Retain original PDF after parsing (default true; false records authorization to purge later)" },
      },
      required: ["job", "pdf", "record", "review"],
    },
  },
  {
    name: "paper_manifest",
    description: "Refresh and return the adopted paper manifest (papers.json and paper-manifest.md) for a task workspace.",
    inputSchema: {
      type: "object",
      properties: {
        job: { type: "string", description: "Task workspace directory path" },
      },
      required: ["job"],
    },
  },
  {
    name: "paper_purge_originals",
    description: "Delete adopted PDF binaries after Markdown reading packages are generated, only when confirmed by the user.",
    inputSchema: {
      type: "object",
      properties: {
        job: { type: "string", description: "Task workspace directory path" },
        paperIds: { type: "array", items: { type: "string" }, description: "Optional subset of paper IDs to purge" },
        confirmDelete: { type: "boolean", description: "Must be true after explicit user confirmation" },
      },
      required: ["job", "confirmDelete"],
    },
  },
  {
    name: "paper_parse",
    description:
      "Parse an adopted PDF into an editable Markdown reading package with page anchors, LaTeX formulas, tables, and cropped figures. Defaults to Zhipu GLM-OCR (ZHIPU_API_KEY), with optional local Docling+RapidOCR fallback.",
    inputSchema: {
      type: "object",
      properties: {
        job: { type: "string", description: "Task workspace directory path" },
        paperId: { type: "string", description: "Adopted paper ID (e.g. p-xxxxxxxxxxxxxx)" },
        provider: { type: "string", enum: ["zhipu-glm-ocr", "local"], description: "OCR/layout backend (default: zhipu-glm-ocr)" },
        pages: { type: "string", description: "Optional inclusive page selection (e.g. 1,3-5)" },
        allowCloud: { type: "boolean", description: "Allow sending rendered page images to Zhipu GLM-OCR" },
        retryFailed: { type: "boolean", description: "Retry failed or uncertain page checkpoints" },
        envFile: { type: "string", description: "Optional .env file path containing ZHIPU_API_KEY" },
      },
      required: ["job", "paperId"],
    },
  },
  {
    name: "paper_review_layout",
    description: "Apply bounding-box keep areas, front-matter cutoffs, or text/formula corrections to a parsed paper and re-render document.md.",
    inputSchema: {
      type: "object",
      properties: {
        job: { type: "string", description: "Task workspace directory path" },
        paperId: { type: "string", description: "Adopted paper ID" },
        review: { description: "Path to layout review JSON or inline review object" },
      },
      required: ["job", "paperId", "review"],
    },
  },
  {
    name: "paper_report",
    description: "Generate a page-evidence-bound reading report (full_text / abstract) or multi-paper literature review (literature_review).",
    inputSchema: {
      type: "object",
      properties: {
        job: { type: "string", description: "Task workspace directory path" },
        input: { description: "Path to report specification JSON or inline object" },
      },
      required: ["job", "input"],
    },
  },
  {
    name: "paper_proposal",
    description: "Generate a thesis or course research proposal draft (generic structure or college/major/cohort official template) bound to verified source evidence.",
    inputSchema: {
      type: "object",
      properties: {
        job: { type: "string", description: "Task workspace directory path" },
        input: { description: "Path to proposal specification JSON or inline object" },
      },
      required: ["job", "input"],
    },
  },
  {
    name: "references_verify",
    description: "Verify bibliographic fields item-by-item against primary registration/publisher records and output reference-verification.md.",
    inputSchema: {
      type: "object",
      properties: {
        job: { type: "string", description: "Task workspace directory path" },
        input: { description: "Path to verification bundle JSON or inline array" },
      },
      required: ["job", "input"],
    },
  },
  {
    name: "references_formats",
    description: "List the 28 pinned CSL bibliography formats (including GB/T 7714-2025 numeric and author-date, APA 7, IEEE, Journal of Finance, Econometrica).",
    inputSchema: {
      type: "object",
      properties: {},
    },
  },
  {
    name: "references_style_check",
    description: "Check whether an official author-guideline source changed relative to the pinned CSL style baseline.",
    inputSchema: {
      type: "object",
      properties: {
        job: { type: "string", description: "Task workspace directory path" },
        format: { type: "string", description: "Format style ID (e.g. gb7714-2025-numeric)" },
        refresh: { type: "boolean", description: "Force refresh even within 24h cache window" },
      },
      required: ["job", "format"],
    },
  },
  {
    name: "references_format",
    description: "Render in-text citations, formatted bibliography (citations.md), and CSL JSON using Pandoc citeproc and pinned CSL styles (defaults to GB/T 7714-2025 numeric).",
    inputSchema: {
      type: "object",
      properties: {
        job: { type: "string", description: "Task workspace directory path" },
        format: { type: "string", description: "Style ID (e.g. auto / gb7714-2025-numeric / apa7 / ieee)" },
        records: { description: "Path to verified bibliographic records JSON or inline array" },
        document: { type: "string", description: "Optional Markdown document path or inline Markdown text containing [@citekey] citations" },
        outputName: { type: "string", description: "Optional subdirectory rendition name (e.g. review, proposal)" },
        useSaved: { type: "boolean", description: "Use saved style baseline when online guideline check is unavailable or changed" },
        draft: { type: "boolean", description: "Allow draft bibliography rendering before full field verification" },
      },
      required: ["job", "format", "records"],
    },
  },
];
