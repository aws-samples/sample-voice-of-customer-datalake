/**
 * Argument fragments of the `project` pack job writes, shared with the SPA's approval boundary
 * (`frontend/src/assistant/approvals/schemas.ts` imports this module through `@stream`), so a card
 * re-checks a job's sources and its persona options with the rule the tool declared.
 *
 * Pure on purpose: zod only, because the SPA bundles it. The id schema stays out: the stream and the
 * SPA each keep their own (the same rule, different messages) and add `project_id` themselves.
 */
import { z } from 'zod';

/** Feedback sources a job reads (`source_platform` values; see docs/assistant-plan-mode.md → "Scoping a job"). */
export const MAX_JOB_SOURCES = 20;
export const MAX_SOURCE_ID_CHARS = 256;
export const sourceListSchema = z.array(z.string().trim().min(1).max(MAX_SOURCE_ID_CHARS)).max(MAX_JOB_SOURCES);

/** `generate_personas` without its `project_id`. */
export const generatePersonasShape = {
  persona_count: z.number().int().min(1).max(8),
  custom_instructions: z.string().max(2000).optional(),
  sources: sourceListSchema.optional(),
  /** Absent or true adds next to the project's personas; false replaces them (#353). */
  keep_existing_personas: z.boolean().optional(),
};
