import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { afterEach, describe, expect, it } from "@jest/globals";
import { markdownStatsFile, readMarkdownStats, recordMarkdownSaved } from "../../src/capabilities/download/content/markdown/stats.js";

describe("the Markdown conversion statistics", () => {
  const dirs: string[] = [];
  const home = () => {
    const dir = mkdtempSync(join(tmpdir(), "papersearch-stats-"));
    dirs.push(dir);
    return { XDG_DATA_HOME: dir };
  };
  afterEach(() => dirs.splice(0).forEach((dir) => rmSync(dir, { recursive: true, force: true })));

  it("counts each Markdown saved and those complete", () => {
    const env = home();
    expect(readMarkdownStats(env)).toEqual({ converted: 0, complete: 0 });
    recordMarkdownSaved(true, env);
    recordMarkdownSaved(false, env);
    recordMarkdownSaved(true, env);
    expect(readMarkdownStats(env)).toEqual({ converted: 3, complete: 2 });
    expect(markdownStatsFile(env)).toBe(join(env.XDG_DATA_HOME, "paper-search-cli", "pro", "stats.json"));
    writeFileSync(markdownStatsFile(env), "{broken");
    expect(readMarkdownStats(env)).toEqual({ converted: 0, complete: 0 });
    writeFileSync(markdownStatsFile(env), JSON.stringify({ converted: 2, complete: 9 }));
    expect(readMarkdownStats(env)).toEqual({ converted: 2, complete: 2 });
  });
});
