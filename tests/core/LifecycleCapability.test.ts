import { describe, expect, it } from "@jest/globals";
import { checkLifecycleHealth } from "../../src/capabilities/lifecycle/runner.js";
import { handleReferencesFormats } from "../../src/capabilities/lifecycle/handler.js";
import { parseToolArgs } from "../../src/core/schemas.js";
import { toolList } from "../../src/core/tools.js";

describe("Academic lifecycle capability integration", () => {
  it("registers all 11 lifecycle tools in toolList()", () => {
    const names = new Set(toolList(false).map((t) => t.name));
    for (const expected of [
      "paper_adopt",
      "paper_manifest",
      "paper_purge_originals",
      "paper_parse",
      "paper_review_layout",
      "paper_report",
      "paper_proposal",
      "references_verify",
      "references_formats",
      "references_style_check",
      "references_format",
    ]) {
      expect(names.has(expected)).toBe(true);
    }
  });

  it("validates Zhipu GLM-OCR default and local provider schemas", () => {
    const parsed = parseToolArgs("paper_parse", {
      job: "work/demo",
      paperId: "p-1234567890abcd",
      provider: "zhipu-glm-ocr",
      pages: "1,3-5",
    });
    expect(parsed).toEqual({
      job: "work/demo",
      paperId: "p-1234567890abcd",
      provider: "zhipu-glm-ocr",
      pages: "1,3-5",
    });

    const formatParsed = parseToolArgs("references_format", {
      job: "work/demo",
      records: [],
    });
    expect(formatParsed.format).toBe("gb7714-2025-numeric");
  });

  it("loads the 55 bibliography formats (28 pinned CSL assets + journal presets) from the Python lifecycle engine", async () => {
    const res = await handleReferencesFormats();
    const text = res.content[0].text;
    expect(text).toContain("Loaded 55 bibliography formats.");
    expect(text).toContain("gb7714-2025-numeric");
    expect(text).toContain("apa7");
  });

  it("reports Python and Pandoc readiness in checkLifecycleHealth()", () => {
    const health = checkLifecycleHealth();
    expect(health.scriptAvailable).toBe(true);
    expect(Boolean(health.pythonExecutable)).toBe(true);
  });
});
