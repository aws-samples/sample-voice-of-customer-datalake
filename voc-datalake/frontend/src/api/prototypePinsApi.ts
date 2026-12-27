/**
 * @fileoverview Prototype pin feedback (docs/feedback-forms.md): the review routes under
 * `/projects/{id}/prototypes/{document_id}/pins` (project EDIT), normalized at the
 * boundary with lenient Zod schemas — a sparse or drifted pin degrades to defaults,
 * a pin without an id is dropped.
 * @module api/prototypePinsApi
 */
import { post } from './requestKit'
import { z } from 'zod'
import { fetchApi } from './client'
import { readCursorPage } from './cursorPage'
import type { CursorPage } from './cursorPage'

/** A pin's statuses, in the order a pin moves through them (prototype_pins.STATUSES). */
export const PIN_STATUSES = ['open', 'addressed', 'resolved'] as const

const pct = z.number().catch(0)
const EMPTY_BBOX = { x: 0, y: 0, w: 0, h: 0 }

/**
 * A reply on a pin. A person's has `by` / `name`; one an incorporation wrote (docs/prototype-builder.md part 3,
 * a Not done pin's reason) is `kind: 'ai'`, the model's words (the editor who approved it is named by id only,
 * so the page says "an editor"). Anything that is not exactly `ai` reads as a person's reply.
 */
export const PinReplySchema = z.object({
  by: z.string().catch(''),
  name: z.string().catch(''),
  text: z.string().catch(''),
  at: z.string().catch(''),
  kind: z.literal('ai').optional().catch(undefined),
})

const PinAnchorSchema = z.object({
  selector: z.string().catch(''),
  text_snippet: z.string().catch(''),
  route: z.string().catch(''),
  bbox: z.object({ x: pct, y: pct, w: pct, h: pct }).catch(() => ({ ...EMPTY_BBOX })),
})

const PinSchema = z.object({
  pin_id: z.string().min(1),
  status: z.enum(PIN_STATUSES).catch('open'),
  comment: z.string().catch(''),
  flagged: z.boolean().catch(false),
  created_at: z.string().catch(''),
  addressed_by: z.string().nullish().catch(null).transform((value) => value ?? ''),
  anchor: PinAnchorSchema.catch(() => ({ selector: '', text_snippet: '', route: '', bbox: { ...EMPTY_BBOX } })),
  console: z.array(z.object({ level: z.string().catch('error'), message: z.string().catch('') })).catch([]),
  replies: z.array(PinReplySchema).catch([]),
})

export type PrototypePin = z.infer<typeof PinSchema>

/** One pin, or null when it has no usable id. */
function normalizePin(raw: unknown): PrototypePin | null {
  const parsed = PinSchema.safeParse(raw)
  return parsed.success ? parsed.data : null
}

function pinMutationResult(raw: unknown): PrototypePin {
  const pin = normalizePin(z.object({ pin: z.unknown() }).safeParse(raw).data?.pin)
  if (!pin) throw new Error('The pin response was malformed')
  return pin
}

const pinsPath = (projectId: string, documentId: string) =>
  `/projects/${encodeURIComponent(projectId)}/prototypes/${encodeURIComponent(documentId)}/pins`

const pinPath = (projectId: string, documentId: string, pinId: string) =>
  `${pinsPath(projectId, documentId)}/${encodeURIComponent(pinId)}`

/** One page of the pins (at most 200, the server's MAX_PINS_LISTED) after `cursor` (null: the first page). */
const pinsPagePath = (projectId: string, documentId: string, cursor: string | null) =>
  cursor === null ? pinsPath(projectId, documentId) : `${pinsPath(projectId, documentId)}?cursor=${encodeURIComponent(cursor)}`

export const prototypePinsApi = {
  /** A page of pins, oldest first; `nextCursor` reads on when the list was cut (G233). A pin without an id is left out. */
  list: async (projectId: string, documentId: string, cursor: string | null = null): Promise<CursorPage<PrototypePin>> =>
    readCursorPage(await fetchApi<unknown>(pinsPagePath(projectId, documentId, cursor)), 'pins', PinSchema),

  reply: async (projectId: string, documentId: string, pinId: string, text: string): Promise<PrototypePin> =>
    pinMutationResult(await fetchApi<unknown>(`${pinPath(projectId, documentId, pinId)}/replies`, post({ text }))),

  setStatus: async (projectId: string, documentId: string, pinId: string, action: 'resolve' | 'reopen'): Promise<PrototypePin> =>
    pinMutationResult(await fetchApi<unknown>(`${pinPath(projectId, documentId, pinId)}/${action}`, post())),
}

/** Every prototype's pin reads of a project (an Apply that marks pins refreshes them all, part 3). */
export const projectPrototypePinsKey = (projectId: string) => ['prototype-pins', projectId] as const

export const prototypePinsQueryKey = (projectId: string, documentId: string) =>
  [...projectPrototypePinsKey(projectId), documentId] as const

/** Under the pins root, so a reply or a status change on a pin refreshes the feedback view too. */
export const prototypeFeedbackQueryKey = (projectId: string, documentId: string) =>
  [...prototypePinsQueryKey(projectId, documentId), 'feedback'] as const
