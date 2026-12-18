/**
 * @fileoverview The engineering agents' Kiro API key (7.615.00, administrators only, while the engineering agents are
 * on; `lambda/shared/agents_engineering_kiro_routes.py`), write-only from the browser:
 * - `GET /agents/engineering/kiro` → `{set, last4, stored_at, stored_by, removed_at, removed_by, listed_at, models}`:
 *   whether a key is stored, its last four characters at most, who stored or removed it and when, and the models its
 *   last listing named (none until one is stored);
 * - `PUT /agents/engineering/kiro-key` `{key}` → the same state, stored (or replaced); 400 for a key off its shape;
 * - `DELETE /agents/engineering/kiro-key` → the same state, removed (the key deleted, the listing dropped);
 * - `POST /agents/engineering/kiro/refresh` `{}` → 202: the key's models listed again by the runtime (slice D2b-2; a
 *   store asks for it too), one at a time: 409 while one is under way. The state then says `under_way` until it
 *   ends, and `unread` (why) when it read no model.
 * A 503 says in the server's words what happened, a change that went through but whose record failed included.
 *
 * @module api/engineeringKiroApi
 */
import { z } from 'zod'
import { fetchApi } from './client'
import { del, post, put } from './requestKit'

const maybeText = z.string().nullable().catch(null)

const KiroStateSchema = z.object({
  set: z.boolean().catch(false),
  last4: maybeText,
  stored_at: maybeText,
  stored_by: maybeText,
  removed_at: maybeText,
  removed_by: maybeText,
  listed_at: maybeText,
  models: z.array(z.string()).catch([]),
  unread: maybeText,
  under_way: z.boolean().catch(false),
})
export type KiroState = z.output<typeof KiroStateSchema>

/** The key's answer, read leniently field by field; an answer that is no object at all is an error. */
function parseKiroState(raw: unknown): KiroState {
  const parsed = KiroStateSchema.safeParse(raw)
  if (!parsed.success) throw new Error('The Kiro key answer was unreadable')
  return parsed.data
}

export const kiroKeys = { state: () => ['engineering-kiro'] as const }

/** What a key may be (shared/engineering_kiro_key.py `check_key`): 16 to 4096 printable characters, no space. */
export const KIRO_KEY = /^[!-~]{16,4096}$/u

export const engineeringKiroApi = {
  state: async (): Promise<KiroState> => parseKiroState(await fetchApi<unknown>('/agents/engineering/kiro')),
  store: async (key: string): Promise<KiroState> =>
    parseKiroState(await fetchApi<unknown>('/agents/engineering/kiro-key', put({ key }))),
  remove: async (): Promise<KiroState> =>
    parseKiroState(await fetchApi<unknown>('/agents/engineering/kiro-key', del())),
  /** Refresh models: 202 once the listing is asked for; 409 while one is under way (the server's words). */
  refresh: async (): Promise<void> => { await fetchApi<unknown>('/agents/engineering/kiro/refresh', post({})) },
}
