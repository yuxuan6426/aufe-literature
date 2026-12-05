import { resolve } from "node:path";
import { runLifecyclePython, withTempJsonFiles } from "./runner.js";

function textResponse(summary: string, data: unknown) {
  return {
    content: [
      {
        type: "text" as const,
        text: `${summary}\n\n${JSON.stringify(data, null, 2)}`,
      },
    ],
  };
}

export async function handlePaperAdopt(args: {
  job: string;
  pdf: string;
  record: unknown;
  review: unknown;
  downloadId?: string;
  keepOriginal?: boolean;
}) {
  const data = withTempJsonFiles({ record: args.record, review: args.review }, (paths) => {
    const cliArgs = ["adopt", resolve(args.job), resolve(args.pdf), paths.record, paths.review];
    if (args.downloadId) cliArgs.push("--download-id", args.downloadId);
    if (args.keepOriginal === true) cliArgs.push("--keep-original");
    else if (args.keepOriginal === false) cliArgs.push("--delete-original-after");
    return runLifecyclePython<Record<string, unknown>>(cliArgs);
  });
  return textResponse(`Adopted paper ${String(data.id || "")}.`, data);
}

export async function handlePaperManifest(args: { job: string }) {
  const data = runLifecyclePython<Record<string, unknown>>(["manifest", resolve(args.job)]);
  return textResponse("Updated paper manifest.", data);
}

export async function handlePaperPurgeOriginals(args: {
  job: string;
  paperIds?: string[];
  confirmDelete?: boolean;
}) {
  const cliArgs = ["purge-originals", resolve(args.job), ...(args.paperIds || [])];
  if (args.confirmDelete) cliArgs.push("--confirm-delete");
  const data = runLifecyclePython<Record<string, unknown>>(cliArgs);
  return textResponse("Purged original PDFs.", data);
}

export async function handlePaperParse(args: {
  job: string;
  paperId: string;
  provider?: "zhipu-glm-ocr" | "local";
  pages?: string;
  allowCloud?: boolean;
  retryFailed?: boolean;
  envFile?: string;
}) {
  const cliArgs = ["parse", resolve(args.job), args.paperId];
  if (args.provider) cliArgs.push("--provider", args.provider);
  if (args.pages) cliArgs.push("--pages", args.pages);
  if (args.allowCloud === true) cliArgs.push("--allow-cloud");
  else if (args.allowCloud === false) cliArgs.push("--no-cloud");
  if (args.retryFailed) cliArgs.push("--retry-failed");
  if (args.envFile) cliArgs.push("--env", resolve(args.envFile));
  const data = runLifecyclePython<Record<string, unknown>>(cliArgs);
  return textResponse(`Parsed paper ${args.paperId}.`, data);
}

export async function handlePaperReviewLayout(args: {
  job: string;
  paperId: string;
  review: unknown;
}) {
  const data = withTempJsonFiles({ review: args.review }, (paths) =>
    runLifecyclePython<Record<string, unknown>>(["review-layout", resolve(args.job), args.paperId, paths.review]),
  );
  return textResponse(`Applied layout review for ${args.paperId}.`, data);
}

export async function handlePaperReport(args: { job: string; input: unknown }) {
  const data = withTempJsonFiles({ input: args.input }, (paths) =>
    runLifecyclePython<Record<string, unknown>>(["report", resolve(args.job), paths.input]),
  );
  return textResponse("Generated reading report / literature review.", data);
}

export async function handlePaperProposal(args: { job: string; input: unknown }) {
  const data = withTempJsonFiles({ input: args.input }, (paths) =>
    runLifecyclePython<Record<string, unknown>>(["proposal", resolve(args.job), paths.input]),
  );
  return textResponse("Generated research proposal draft.", data);
}

export async function handleReferencesVerify(args: { job: string; input: unknown }) {
  const data = withTempJsonFiles({ input: args.input }, (paths) =>
    runLifecyclePython<Record<string, unknown>>(["verify", resolve(args.job), paths.input]),
  );
  return textResponse("Verified bibliographic references.", data);
}

export async function handleReferencesFormats() {
  const data = runLifecyclePython<unknown[]>(["formats"]);
  return textResponse(`Loaded ${Array.isArray(data) ? data.length : 0} bibliography formats.`, data);
}

export async function handleReferencesStyleCheck(args: {
  job: string;
  format: string;
  refresh?: boolean;
}) {
  const cliArgs = ["style-check", resolve(args.job), args.format];
  if (args.refresh) cliArgs.push("--refresh");
  const data = runLifecyclePython<Record<string, unknown>>(cliArgs);
  return textResponse(`Checked bibliography style ${args.format}.`, data);
}

export async function handleReferencesFormat(args: {
  job: string;
  format: string;
  records: unknown;
  document?: string;
  outputName?: string;
  useSaved?: boolean;
  draft?: boolean;
}) {
  const items: Record<string, unknown> = { records: args.records };
  if (args.document !== undefined) items.document = args.document;
  const data = withTempJsonFiles(items, (paths) => {
    const cliArgs = ["format", resolve(args.job), args.format, paths.records];
    if (paths.document) cliArgs.push("--document", paths.document);
    if (args.outputName) cliArgs.push("--output-name", args.outputName);
    if (args.useSaved) cliArgs.push("--use-saved");
    if (args.draft) cliArgs.push("--draft");
    return runLifecyclePython<Record<string, unknown>>(cliArgs);
  });
  return textResponse(`Rendered bibliography with style ${args.format}.`, data);
}
