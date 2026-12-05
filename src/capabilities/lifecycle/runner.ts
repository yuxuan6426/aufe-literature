import { spawnSync } from "node:child_process";
import { existsSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const PACKAGE_ROOT = fileURLToPath(new URL("../../..", import.meta.url));
export const LIFECYCLE_ENTRY_SCRIPT = join(
  PACKAGE_ROOT,
  "school",
  "paper_search_school",
  "lifecycle",
  "cli_entry.py",
);

export function resolveLifecyclePython(env: NodeJS.ProcessEnv = process.env): string {
  const explicit = (env.PAPER_SEARCH_PYTHON || env.AUFE_PYTHON || "").trim();
  if (explicit && existsSync(explicit)) return explicit;

  const schoolExe = (env.PAPER_SEARCH_SCHOOL_EXECUTABLE || "").trim();
  if (schoolExe && existsSync(schoolExe)) {
    const siblingDir = dirname(schoolExe);
    for (const name of process.platform === "win32" ? ["python.exe", "python3.exe"] : ["python3", "python"]) {
      const candidate = join(siblingDir, name);
      if (existsSync(candidate)) return candidate;
    }
  }

  const localCandidates = process.platform === "win32"
    ? [
        join(PACKAGE_ROOT, "runtime", ".venv", "python.exe"),
        join(PACKAGE_ROOT, "runtime", ".venv", "Scripts", "python.exe"),
      ]
    : [join(PACKAGE_ROOT, "runtime", ".venv", "bin", "python")];
  for (const candidate of localCandidates) {
    if (existsSync(candidate)) return candidate;
  }

  if (process.platform === "win32") {
    const miniconda = "C:\\ProgramData\\miniconda3\\python.exe";
    if (existsSync(miniconda)) return miniconda;
  }

  return process.platform === "win32" ? "python" : "python3";
}

export function runLifecyclePython<T = unknown>(
  args: string[],
  options?: { env?: NodeJS.ProcessEnv; timeoutMs?: number },
): T {
  const python = resolveLifecyclePython(options?.env);
  if (!existsSync(LIFECYCLE_ENTRY_SCRIPT)) {
    throw new Error(`Lifecycle Python script not found: ${LIFECYCLE_ENTRY_SCRIPT}`);
  }
  const mergedEnv: NodeJS.ProcessEnv = {
    ...process.env,
    ...(options?.env || {}),
    PYTHONIOENCODING: "utf-8",
  };
  const proc = spawnSync(python, ["-X", "utf8", "-B", LIFECYCLE_ENTRY_SCRIPT, ...args], {
    env: mergedEnv,
    encoding: "utf8",
    maxBuffer: 32 * 1024 * 1024,
    timeout: options?.timeoutMs ?? 600_000,
  });

  if (proc.error) {
    throw new Error(`Failed to execute Python (${python}): ${proc.error.message}`);
  }
  if (proc.status !== 0) {
    const detail = (proc.stderr || proc.stdout || "").trim() || `exit code ${proc.status}`;
    throw new Error(detail);
  }
  const stdout = (proc.stdout || "").trim();
  if (!stdout) {
    return {} as T;
  }
  return JSON.parse(stdout) as T;
}

export function withTempJsonFiles<T>(
  items: Record<string, unknown>,
  fn: (paths: Record<string, string>) => T,
): T {
  const tempDir = mkdtempSync(join(tmpdir(), "papersearch-lifecycle-"));
  try {
    const paths: Record<string, string> = {};
    for (const [name, value] of Object.entries(items)) {
      if (typeof value === "string" && existsSync(value)) {
        paths[name] = resolve(value);
      } else if (typeof value === "string" && name === "document" && !existsSync(value)) {
        const p = join(tempDir, `${name}.md`);
        writeFileSync(p, value, "utf8");
        paths[name] = p;
      } else {
        const p = join(tempDir, `${name}.json`);
        writeFileSync(p, `${JSON.stringify(value, null, 2)}\n`, "utf8");
        paths[name] = p;
      }
    }
    return fn(paths);
  } finally {
    rmSync(tempDir, { recursive: true, force: true });
  }
}

export interface LifecycleHealth {
  pythonExecutable: string;
  scriptAvailable: boolean;
  zhipuKeyConfigured: boolean;
  university: string;
  accessMode: string;
  pandocExecutable: string;
  pandocAvailable: boolean;
}

export function checkLifecycleHealth(env: NodeJS.ProcessEnv = process.env): LifecycleHealth {
  const pythonExecutable = resolveLifecyclePython(env);
  const pandocExecutable = (env.PAPER_SEARCH_PANDOC_PATH || env.AUFE_PANDOC || "pandoc").trim();
  let pandocAvailable = false;
  try {
    const check = spawnSync(pandocExecutable, ["--version"], { encoding: "utf8", timeout: 5_000 });
    pandocAvailable = check.status === 0;
  } catch {
    pandocAvailable = false;
  }
  return {
    pythonExecutable,
    scriptAvailable: existsSync(LIFECYCLE_ENTRY_SCRIPT),
    zhipuKeyConfigured: Boolean((env.ZHIPU_API_KEY || "").trim()),
    university: (env.PAPER_SEARCH_UNIVERSITY || env.PAPER_SEARCH_SCHOOL_CODE || "").trim(),
    accessMode: (env.PAPER_SEARCH_ACCESS_MODE || "auto").trim(),
    pandocExecutable,
    pandocAvailable,
  };
}
