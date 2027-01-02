/**
 * Argument schemas of the plan-mode write tools (`run_source`, `set_source_enabled`, `build_prototype`;
 * docs/assistant-plan-mode.md → "Tools used by plans"), declared once: the tools (`plan-writes.ts`) and the SPA's
 * approval boundary (`frontend/src/assistant/approvals/planSchemas.ts`, through `@stream`) parse with these, so a
 * card re-checks an argument with the rule the tool declared. `build_prototype` takes its caller's id rule (the
 * tool spec's `idSchema` here, the SPA's own there), as each side words an id's refusal.
 * Pure (zod only): it runs in the browser bundle (eslint `browser-safe` block).
 */
import { z } from 'zod';
import { RUN_SOURCE_IDS, SCHEDULED_SOURCE_IDS } from '../../../plugin-capabilities.js';
import { nonEmpty } from './text-schemas.js';

/** Bounds of build_prototype's free-text fields (FREE_TEXT_FIELDS `build_prototype`: title, feedback). */
export const PROTOTYPE_LIMITS = { titleChars: 200, feedbackChars: 4000 } as const;

/** `POST /sources/{source}/run`: a plugin whose ingestor runs by hand. */
export const runSourceArgsSchema = z.object({ source: z.enum(RUN_SOURCE_IDS) }).strict();

/** `PUT /sources/{source}/enable|disable`: a plugin with a schedule. */
export const setSourceEnabledArgsSchema = z.object({ source: z.enum(SCHEDULED_SOURCE_IDS), enabled: z.boolean() }).strict();

/**
 * `POST /projects/{id}/build-prototype`, keeping the route's body names: `feedback` revises `base_prototype_id`;
 * `source_prd_id` / `source_prfaq_id` build from those documents instead of the newest PRD / PR/FAQ.
 */
export function buildPrototypeArgsSchema(id: z.ZodType<string>) {
  return z.object({
    project_id: id,
    title: nonEmpty(PROTOTYPE_LIMITS.titleChars).optional(),
    feedback: nonEmpty(PROTOTYPE_LIMITS.feedbackChars).optional(),
    base_prototype_id: id.optional(),
    source_prd_id: id.optional(),
    source_prfaq_id: id.optional(),
  }).strict();
}
