/**
 * Two `project` pack writes on what a person already made (8.00.00, docs/prototype-builder.md and docs/mcp.md), with
 * the arguments of their MCP twins:
 *
 * - `restore_document_version` = `documents_update` with `restore_from`: an earlier version's content saved again as
 *   the newest (`POST /projects/{project_id}/documents/{document_id}/versions/{restore_from}/restore`; a prototype's
 *   Back to vN). Nothing is rewritten. The person approves the card, so the save is theirs (an interactive caller),
 *   and the route applies its own rules: the way-of-working check binds autonomous callers only, as for an approved
 *   update_document card, and a restore writes no AI text (it re-saves a stored version).
 * - `update_prototype_pin` = `documents_update_prototype_pin`: a reply to, a resolve or a reopen of one tester pin,
 *   through the pin routes the prototype page uses (`…/prototypes/{document_id}/pins/{pin_id}/replies|resolve|reopen`).
 *   The route screens a reply's text and refuses a pin of another prototype.
 *
 * Both are card-only (plan/schema.ts CARD_ONLY_WRITE_TOOLS): a person decides on each one, never a plan.
 */
import { z } from 'zod';
import type { ClientToolDefinition } from '../../types.js';
import { idProperty, idSchema } from '../spec.js';
import { defineClientTool, q, stringProperty } from './define.js';

/** = shared/prototype_pins.py MAX_REPLY_CHARS (frontend lockstep: documentVersionSchemas.lockstep.test.ts). */
export const MAX_PIN_REPLY_CHARS = 2000;
const PIN_ACTIONS = ['reply', 'resolve', 'reopen'] as const;

const PROJECT_ID = idProperty('Project id (defaults to the project on screen).');

const restoreDocumentVersion = () => defineClientTool({
  name: 'restore_document_version',
  pack: 'project',
  description: 'Restore an earlier version of a project document: its content is saved again as the newest version '
    + '(nothing is deleted or rewritten; for a prototype this is Back to vN). `restore_from` is the version to bring '
    + 'back: its document_id for a PR/FAQ, PRD or prototype (each version has its own, see get_project), or r<N> '
    + 'for revision N of a research or custom document.',
  properties: {
    project_id: PROJECT_ID,
    document_id: idProperty('The document (any version of its series; defaults to the one on screen).'),
    restore_from: idProperty('The version to restore: a version\u2019s document_id, or r<N> of a custom document.'),
  },
  required: ['project_id', 'document_id', 'restore_from'],
  projectScoped: true,
  documentScoped: true,
  schema: z.object({ project_id: idSchema, document_id: idSchema, restore_from: idSchema }).strict(),
  summarize: (args) => `Restore version ${args.restore_from} of document ${args.document_id} in project `
    + `${args.project_id} as its newest version.`,
});

const pinSchema = z.discriminatedUnion('action', [
  z.object({
    project_id: idSchema, document_id: idSchema, pin_id: idSchema, action: z.literal('reply'),
    text: z.string().trim().min(1).max(MAX_PIN_REPLY_CHARS),
  }).strict(),
  z.object({ project_id: idSchema, document_id: idSchema, pin_id: idSchema, action: z.literal('resolve') }).strict(),
  z.object({ project_id: idSchema, document_id: idSchema, pin_id: idSchema, action: z.literal('reopen') }).strict(),
]);

const updatePrototypePin = () => defineClientTool({
  name: 'update_prototype_pin',
  pack: 'project',
  description: 'Answer one tester pin on a prototype (a pin_id from get_prototype_feedback): `action` reply with '
    + '`text` (plain words for the tester and the team), resolve (the point is settled), or reopen (it is not). '
    + 'Reply only with what the user asked you to say.',
  properties: {
    project_id: PROJECT_ID,
    document_id: idProperty('The prototype (defaults to the one on screen).'),
    pin_id: idProperty('The pin.'),
    action: { type: 'string', enum: [...PIN_ACTIONS] },
    text: stringProperty('The reply (action reply only).', MAX_PIN_REPLY_CHARS),
  },
  required: ['project_id', 'document_id', 'pin_id', 'action'],
  projectScoped: true,
  documentScoped: true,
  schema: pinSchema,
  summarize: (args) => {
    if (args.action === 'reply') return `Reply ${q(args.text)} to pin ${args.pin_id} on prototype ${args.document_id}.`;
    const verb = args.action === 'resolve' ? 'Resolve' : 'Reopen';
    return `${verb} pin ${args.pin_id} on prototype ${args.document_id}.`;
  },
});

export function createDocumentVersionClientTools(): ClientToolDefinition[] {
  return [restoreDocumentVersion(), updatePrototypePin()];
}
