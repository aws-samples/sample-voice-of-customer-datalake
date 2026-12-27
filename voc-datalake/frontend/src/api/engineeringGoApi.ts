/**
 * @fileoverview A person's go on an engineering run (`POST /agents/engineering/<run_id>/go`, administrators acting for
 * themselves): what an AI-assisted run's push and pull request wait for, and (7.60.00) every push of a run on a
 * fine-grained token connection, in every way of working, which only the token's owner may give (anyone else: 403
 * with the code `token_owner_go`). Written once: a go already given is answered as it stands (`created: false`).
 *
 * (8.01.00) With a `step`: the go on that committing step of an AI-assisted run, which waits for it (the overview's
 * `awaiting_go`), one go per committing step; the server then resumes the run from that step (`resumed`; false when
 * it did not wait there any more, or the Resume could not be handed on: the person resumes the run). A step that does
 * not wait for a go is refused (409).
 *
 * @module api/engineeringGoApi
 */
import { fetchApi } from './client'
import { post } from './requestKit'
import { isRecord } from '../lib/typeGuards'

export interface RunGo {
  /** Given now; false when a go was given already (who gave it and when stay on the server's record). */
  created: boolean
  /** (8.01.00) The committing step it is for; null for the whole run's go. */
  step: string | null
  /** (8.01.00) A step's go resumed the run waiting at it; false for the whole run's go. */
  resumed: boolean
}

/** The refusal of a go from anyone but a token connection's owner. */
export const TOKEN_OWNER_GO = 'token_owner_go'

function parseGo(raw: unknown): RunGo {
  const go = isRecord(raw) ? raw.go : undefined
  if (!isRecord(go) || typeof go.by !== 'string') throw new Error('The go was unreadable')
  return {
    created: go.created === true,
    step: typeof go.step === 'string' && go.step !== '' ? go.step : null,
    resumed: isRecord(raw) && raw.resumed === true,
  }
}

export const engineeringGoApi = {
  give: async (runId: string, step: string | null = null): Promise<RunGo> =>
    parseGo(await fetchApi<unknown>(`/agents/engineering/${encodeURIComponent(runId)}/go`,
      post(step === null ? {} : { step }))),
}
