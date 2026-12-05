import { existsSync, readFileSync } from "fs";
import { join } from "path";
import { describe, expect, it } from "@jest/globals";
import { toolList } from "../../src/core/tools.js";
import { skillVersion } from "../../src/management/skills/index.js";

const SKILL_ROOT = join(process.cwd(), "skills", "china-uni-literature");

function readSkillFile(relativePath: string): string {
  return readFileSync(join(SKILL_ROOT, relativePath), "utf8");
}

const REFERENCE_FILES = [
  "references/schools-webvpn.md",
  "references/parsing-ocr.md",
  "references/writing-citations.md",
  "references/zotero-and-cli.md",
];

describe("china-uni-literature bundled skill contract", () => {
  it("keeps the routing skill backed by Chinese references and version-synced with package.json", () => {
    const skill = readSkillFile("SKILL.md");
    const pkg = JSON.parse(readFileSync(join(process.cwd(), "package.json"), "utf8")) as { version: string };

    expect(skillVersion(SKILL_ROOT)).toBe(pkg.version);
    for (const file of REFERENCE_FILES) {
      expect(existsSync(join(SKILL_ROOT, file))).toBe(true);
      expect(skill).toContain(file);
    }
    expect(skill).toContain("请开始配置");
    expect(skill).toContain("paper-search doctor --pretty");
    expect(skill).toContain("GLM-OCR");
    expect(skill).toContain("gb7714-2025-numeric");
  });

  it("documents Mainland China campus direct (zero-probe) and the three launch WebVPN schools without overseas federations", () => {
    const webvpn = readSkillFile("references/schools-webvpn.md");
    expect(webvpn).toContain("aufe");
    expect(webvpn).toContain("swufe");
    expect(webvpn).toContain("zuel");
    expect(webvpn).toContain("http://[*.]vpn2.aufe.edu.cn:8118");
    expect(webvpn).toContain("campus_direct");
    expect(webvpn).not.toMatch(/OpenAthens|eduGAIN|GakuNin|HKAF/i);
  });

  it("keeps direct run tool names synchronized with the source tool registry", () => {
    const contract = readSkillFile("references/zotero-and-cli.md");
    const section = contract.match(/## 三、`paper-search run` 直接调用工具全表[\s\S]*?## 四、/);
    expect(section).not.toBeNull();

    const contractTools = Array.from((section?.[0] || "").matchAll(/^- `([^`]+)`$/gm))
      .map((match) => match[1])
      .sort();
    const sourceTools = toolList(false).map((tool) => tool.name).sort();

    expect(contractTools).toEqual(sourceTools);
  });

  it("never asks the user to paste plaintext API keys or passwords into chat", () => {
    for (const file of ["SKILL.md", ...REFERENCE_FILES]) {
      const content = readSkillFile(file);
      expect(content).not.toMatch(/直接发给 Agent|key 是直接发给|paste (?:the|your) keys?/i);
    }
  });
});
