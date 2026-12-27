/**
 * @fileoverview REST executors of `restore_document_version` and `update_prototype_pin` (8.00.00): exactly what the
 * approval card showed, through the API calls the project pages make (the Versions list's Restore and a prototype's
 * Back to vN, the pin thread's reply, resolve and reopen). The route decides: its 4xx is the failed card's message.
 *
 * The summary goes to the model, in English, and names what changed so it can refer back; never a tester's text.
 *
 * @module assistant/approvals/documentVersionExecutors
 */
import { projectsApi } from '../../api/projectsApi'
import { projectPrototypePinsKey, prototypePinsApi } from '../../api/prototypePinsApi'
import type { WriteToolExecutionContext } from '../types'
import { keysFor, refreshAfterWrite } from './invalidation'
import type { RestoreDocumentVersionArgs, UpdatePrototypePinArgs } from './documentVersionSchemas'

export async function restoreDocumentVersion(
  args: RestoreDocumentVersionArgs, ctx: WriteToolExecutionContext,
): Promise<{ summary: string; data: { document_id: string | null; version: number | null } }> {
  // A fresh edit id, as the page's Restore sends: this approval is one save.
  const restored = await projectsApi.restoreDocumentVersion(args.project_id, args.document_id, args.restore_from,
    crypto.randomUUID())
  // The project record holds every version list (documentVersionsKey sits under projectKey).
  refreshAfterWrite(ctx, keysFor.projectRecord(args.project_id))
  const version = restored?.version ?? null
  return {
    summary: `Restored version ${args.restore_from} as version ${version === null ? '(unknown)' : String(version)} `
      + `(document ${restored?.document_id ?? 'unknown'}); nothing was deleted.`,
    data: { document_id: restored?.document_id ?? null, version },
  }
}

/** What each action did, for the model's summary. */
const PIN_DONE: Record<UpdatePrototypePinArgs['action'], string> = { reply: 'Replied to', resolve: 'Resolved', reopen: 'Reopened' }

export async function updatePrototypePin(
  args: UpdatePrototypePinArgs, ctx: WriteToolExecutionContext,
): Promise<{ summary: string; data: { pin_id: string; status: string } }> {
  const pin = args.action === 'reply'
    ? await prototypePinsApi.reply(args.project_id, args.document_id, args.pin_id, args.text)
    : await prototypePinsApi.setStatus(args.project_id, args.document_id, args.pin_id, args.action)
  refreshAfterWrite(ctx, [projectPrototypePinsKey(args.project_id)])
  return {
    summary: `${PIN_DONE[args.action]} pin ${pin.pin_id}; its status is ${pin.status}.`,
    data: { pin_id: pin.pin_id, status: pin.status },
  }
}
