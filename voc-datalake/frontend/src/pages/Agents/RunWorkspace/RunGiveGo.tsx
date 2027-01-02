/**
 * @fileoverview (8.00.00, G174) **Give the go** on a run waiting for one, in the run's header beside its control bar,
 * for administrators: an AI-assisted run stops before each step that commits (its committer's, its PR author's) until
 * a person's go on that step (TENETS.md tenet 3, lambda/engineering/flow/dial_steps.py), on every kind of connection,
 * a GitHub App's and a fine-grained token's alike. The overview names the step (`awaiting_go`); the button gives that
 * step's go (`POST /agents/engineering/<run_id>/go` with `{step}`, api/engineeringGoApi.ts), once, and the server
 * resumes the run from it. On a token connection only the token's owner may give it: anyone else's is refused (403
 * `token_owner_go`), said in plain words; a step that stopped waiting meanwhile (409) is said as such. The overview is
 * read again after a go, so the run's new state shows.
 *
 * @module pages/Agents/RunWorkspace/RunGiveGo
 */
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { Loader2, Play } from 'lucide-react'
import { apiErrorStatus } from '../../../api/apiErrorStatus'
import { TOKEN_OWNER_GO, engineeringGoApi } from '../../../api/engineeringGoApi'
import { engineeringRunsKeys } from '../../../api/engineeringRunsApi'
import { apiErrorCode } from '../../../lib/errors'
import type { RunGo } from '../../../api/engineeringGoApi'

/** What a go's answer says: given and resumed, given (the person resumes the run), or given already. */
function Given({ go, step }: Readonly<{ go: RunGo; step: string }>) {
  const { t } = useTranslation('agents')
  const resumedWords = go.resumed ? t('runWorkspace.giveGo.given', { step }) : t('runWorkspace.giveGo.givenResume', { step })
  const words = go.created ? resumedWords : t('runWorkspace.giveGo.already')
  return <p role="status" className="text-[12px] text-ok">{words}</p>
}

/** The refusal's words: the token's owner only first, then a step that no longer waits, else the plain failure. */
function refusalKey(error: unknown): 'runWorkspace.giveGo.refused' | 'runWorkspace.giveGo.moved' | 'runWorkspace.giveGo.failed' {
  if (apiErrorCode(error) === TOKEN_OWNER_GO) return 'runWorkspace.giveGo.refused'
  if (apiErrorStatus(error) === 409) return 'runWorkspace.giveGo.moved'
  return 'runWorkspace.giveGo.failed'
}

/** Why a go was refused: not the token's owner, the step no longer waits, or anything else. */
function Refused({ error }: Readonly<{ error: unknown }>) {
  const { t } = useTranslation('agents')
  return <p role="alert" className="text-[12px] text-danger">{t(refusalKey(error))}</p>
}

export function RunGiveGo({ runId, step }: Readonly<{ runId: string; step: string }>) {
  const { t } = useTranslation('agents')
  const queryClient = useQueryClient()
  const give = useMutation({
    mutationFn: () => engineeringGoApi.give(runId, step),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: engineeringRunsKeys.overview(runId) }),
  })
  const sent = give.isPending || give.isSuccess
  return (
    <div className="space-y-1" data-testid="run-give-go">
      <p className="text-[12px] text-text">{t('runWorkspace.giveGo.hint', { step })}</p>
      <button type="button" className="btn btn-primary btn-sm" aria-disabled={sent || undefined}
        onClick={() => { if (!sent) give.mutate() }}>
        {give.isPending ? <Loader2 size={14} className="animate-spin" aria-hidden="true" /> : <Play size={14} aria-hidden="true" />}
        {t('runWorkspace.giveGo.give')}
      </button>
      {give.isSuccess && <Given go={give.data} step={step} />}
      {give.isError && <Refused error={give.error} />}
    </div>
  )
}
