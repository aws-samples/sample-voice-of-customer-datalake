/**
 * @fileoverview Argument schemas of `restore_document_version` and `update_prototype_pin` (8.00.00,
 * docs/prototype-builder.md): an earlier version saved again as the newest (the restore route, a prototype's Back to
 * vN), and a reply to, a resolve or a reopen of one tester pin (the pin routes the prototype page uses).
 *
 * LOCKSTEP with the stream Lambda's tool schemas (`lambda/stream/src/assistant/tools/client/document-versions.ts`;
 * pinned by `documentVersionSchemas.lockstep.test.ts`): a longer reply on one side would be a card the user approves
 * and the route then refuses.
 *
 * @module assistant/approvals/documentVersionSchemas
 */
import { z } from 'zod'
import { nonEmpty } from '@stream/assistant/tools/client/text-schemas'
import { idSchema } from './schemas'

/** = the pin route's reply bound (MAX_REPLY_CHARS in lambda/shared/prototype_pins.py). */
export const MAX_PIN_REPLY_CHARS = 2000

export const restoreDocumentVersionArgs = z.strictObject({
  project_id: idSchema,
  document_id: idSchema,
  restore_from: idSchema,
})

export type RestoreDocumentVersionArgs = z.infer<typeof restoreDocumentVersionArgs>

const pinTarget = { project_id: idSchema, document_id: idSchema, pin_id: idSchema }

export const updatePrototypePinArgs = z.discriminatedUnion('action', [
  z.strictObject({ ...pinTarget, action: z.literal('reply'), text: nonEmpty(MAX_PIN_REPLY_CHARS) }),
  z.strictObject({ ...pinTarget, action: z.literal('resolve') }),
  z.strictObject({ ...pinTarget, action: z.literal('reopen') }),
])

export type UpdatePrototypePinArgs = z.infer<typeof updatePrototypePinArgs>
