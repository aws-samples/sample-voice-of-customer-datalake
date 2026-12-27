/**
 * Refuses, before any approval card, a PR/FAQ / PRD write the caller's way of working
 * forbids (runtime/ai-writing.ts, docs/ways-of-working.md):
 *
 *   - `generate_document` / `merge_documents` into a type the AI may not write with them, and
 *     (8.01.00) `create_document` or a merge into `custom` for a person with a locked type: the
 *     same text filed as a custom document (TENETS.md tenet 3);
 *   - `propose_plan` with a step that would have a PR/FAQ, PRD or (8.01.00) custom document
 *     written autonomously (generate_document, create_document, any merge_documents) when the
 *     person is not AI-driven. A plan's `update_document` step is refused by the Projects API at
 *     run time when its target is a PR/FAQ, PRD or custom document (the target's type is not in
 *     the plan).
 *
 * `update_document` checks its target's stored type in its own precheck
 * (client/project.ts), because that needs a read. The REST routes enforce the same
 * rules; this keeps the user from approving a card that would only be refused.
 */
import { z } from 'zod';
import {
  FREE_TEXT_DOC_TYPE, docTypeLabel, isGatedDocType, mayWriteInteractively, type AiWritingPolicy,
} from '../runtime/ai-writing.js';

const CUSTOM_REFUSAL = 'not permitted — the user works Human-driven on PR/FAQs or PRDs: they write, you coach, and a '
  + 'custom document you write would carry the same text under another type. Do not create, merge into or rewrite '
  + 'one. Offer to coach them or to review their draft; they can write the document themselves.';

/** What the model reads when a card is refused for an interactive write. */
export function interactiveRefusal(docType: unknown): string {
  if (docType === FREE_TEXT_DOC_TYPE) return CUSTOM_REFUSAL;
  const label = isGatedDocType(docType) ? docTypeLabel(docType) : 'this document';
  return `not permitted — the user works Human-driven on ${label}s: they write it, you coach. Do not draft or `
    + `rewrite it. Offer to coach them section by section or to review their draft; an administrator can unlock `
    + `"${label} with AI" for them.`;
}

const AUTONOMOUS_REFUSAL = 'not permitted — agents and approved plans may not write a PR/FAQ, PRD or custom document '
  + 'for this user (they do not work AI-driven). Leave that step out of the plan; the user can write the document, or '
  + 'generate it in the chat when their way of working allows.';

const planStepsSchema = z.object({
  steps: z.array(z.object({
    write: z.object({ tool: z.string(), args: z.record(z.string(), z.unknown()).optional() }).loose().optional(),
  }).loose()),
}).loose();

/** The plan steps that write a PR/FAQ, PRD or custom document (a placeholder type counts): every merge too. */
const AUTONOMOUS_DOCUMENT_WRITES: ReadonlySet<string> = new Set(['generate_document', 'create_document', 'merge_documents']);

function planRefusal(args: Record<string, unknown>, policy: AiWritingPolicy): string | undefined {
  if (policy.autonomous) return undefined;
  const parsed = planStepsSchema.safeParse(args);
  if (!parsed.success) return undefined;
  const gated = parsed.data.steps.some((step) => step.write !== undefined && AUTONOMOUS_DOCUMENT_WRITES.has(step.write.tool));
  return gated ? AUTONOMOUS_REFUSAL : undefined;
}

/** The argument naming the written document's type, per interactive write tool. */
const DOC_TYPE_ARG: Readonly<Record<string, string>> = { generate_document: 'doc_type', merge_documents: 'output_type' };
/** The type a write tool always writes (8.01.00: `create_document` files a custom document). */
const FIXED_DOC_TYPE: Readonly<Record<string, string>> = { create_document: FREE_TEXT_DOC_TYPE };

/** The refusal text for a client tool call, or undefined when the policy allows it. */
export function aiWritingRefusal(
  toolName: string, args: Record<string, unknown>, policy: AiWritingPolicy | undefined,
): string | undefined {
  if (policy === undefined) return undefined;
  if (toolName === 'propose_plan') return planRefusal(args, policy);
  const typeArg = DOC_TYPE_ARG[toolName];
  const docType = typeArg === undefined ? FIXED_DOC_TYPE[toolName] : args[typeArg];
  if (docType === undefined) return undefined;
  return mayWriteInteractively(policy, docType) ? undefined : interactiveRefusal(docType);
}
