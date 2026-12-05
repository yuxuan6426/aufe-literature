import { z } from "zod";

const JsonOrPathSchema = z.union([z.string().min(1), z.record(z.any()), z.array(z.any())]);

export const PaperAdoptSchema = z
  .object({
    job: z.string().min(1),
    pdf: z.string().min(1),
    record: JsonOrPathSchema,
    review: JsonOrPathSchema,
    downloadId: z.string().optional(),
    keepOriginal: z.boolean().optional(),
  })
  .strip();

export const PaperManifestSchema = z
  .object({
    job: z.string().min(1),
  })
  .strip();

export const PaperPurgeOriginalsSchema = z
  .object({
    job: z.string().min(1),
    paperIds: z.array(z.string().min(1)).optional(),
    confirmDelete: z.boolean().default(false),
  })
  .strip();

export const PaperParseSchema = z
  .object({
    job: z.string().min(1),
    paperId: z.string().min(1),
    provider: z.enum(["zhipu-glm-ocr", "local"]).optional(),
    pages: z.string().optional(),
    allowCloud: z.boolean().optional(),
    retryFailed: z.boolean().optional(),
    envFile: z.string().optional(),
  })
  .strip();

export const PaperReviewLayoutSchema = z
  .object({
    job: z.string().min(1),
    paperId: z.string().min(1),
    review: JsonOrPathSchema,
  })
  .strip();

export const PaperReportSchema = z
  .object({
    job: z.string().min(1),
    input: JsonOrPathSchema,
  })
  .strip();

export const PaperProposalSchema = z
  .object({
    job: z.string().min(1),
    input: JsonOrPathSchema,
  })
  .strip();

export const ReferencesVerifySchema = z
  .object({
    job: z.string().min(1),
    input: JsonOrPathSchema,
  })
  .strip();

export const ReferencesFormatsSchema = z.object({}).strip();

export const ReferencesStyleCheckSchema = z
  .object({
    job: z.string().min(1),
    format: z.string().min(1),
    refresh: z.boolean().optional().default(false),
  })
  .strip();

export const ReferencesFormatSchema = z
  .object({
    job: z.string().min(1),
    format: z.string().min(1).default("gb7714-2025-numeric"),
    records: JsonOrPathSchema,
    document: z.string().optional(),
    outputName: z.string().optional(),
    useSaved: z.boolean().optional().default(false),
    draft: z.boolean().optional().default(false),
  })
  .strip();
