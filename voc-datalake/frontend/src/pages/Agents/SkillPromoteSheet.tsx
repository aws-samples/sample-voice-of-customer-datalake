/**
 * @fileoverview Agents → Skills → a connection's role → **Promote to shared** (8.00.00, G204;
 * api/engineeringCurationApi.ts `promote`): the connection's version in use, written again in general terms as the
 * shared skill's next version, which every connection without its own falls back to. It is a PROPOSAL: it never applies
 * itself, and an administrator accepts it on the shared skills as any other. The server refuses a text that copies the
 * connection's own lines (the shared skill names no repository) and a shared skill that moved since this opened.
 *
 * @module pages/Agents/SkillPromoteSheet
 */
import { useId, useRef, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import LoadFailed from '../../components/LoadFailed/LoadFailed'
import SideSheet from '../../components/SideSheet/SideSheet'
import { engineeringCurationApi } from '../../api/engineeringCurationApi'
import { engineeringSkillsApi, engineeringSkillsKeys } from '../../api/engineeringSkillsApi'
import { serverReason } from '../../lib/errors'
import { SkillExamplesField } from './SkillExamplesField'
import { SKILL_LIMITS } from './documents/skillDocument'
import type { SkillRole, SkillVersionDetail } from '../../api/engineeringSkillsApi'
import type { EditedExample } from './SkillExamplesField'

interface SheetProps {
  readonly connection: string
  readonly role: SkillRole
  /** The connection's own version in use (an accepted one). */
  readonly version: number
  /** The shared skill's version in use, 0 for none: what the promotion is written on. */
  readonly shared: number
  readonly onClose: () => void
}

function PromoteForm({ connection, role, version, shared, source, onClose }: Readonly<SheetProps & { source: SkillVersionDetail }>) {
  const { t } = useTranslation('agents')
  const queryClient = useQueryClient()
  const summaryId = useId()
  const instructionsId = useId()
  const keys = useRef(source.record.examples.length)
  const nextKey = () => { keys.current += 1; return keys.current }
  const [summary, setSummary] = useState('')
  const [instructions, setInstructions] = useState(source.record.instructions)
  const [examples, setExamples] = useState<readonly EditedExample[]>(
    () => source.record.examples.map((example, index) => ({ ...example, key: index + 1 })))
  const send = useMutation({
    mutationFn: () => engineeringCurationApi.promote(connection, role, version, {
      expected_shared: shared, instructions, summary: summary.trim(),
      examples: examples.map(({ situation, action }) => ({ situation, action })),
    }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: engineeringSkillsKeys.all() }),
  })
  const ready = summary.trim() !== '' && instructions.trim() !== ''
  const footer = (
    <>
      <button type="button" className="btn btn-secondary btn-sm" onClick={onClose}>{t('common.cancel')}</button>
      <button type="button" className="btn btn-primary btn-sm" disabled={!ready || send.isPending || send.isSuccess}
        onClick={() => { send.mutate() }}>{t('curation.promote.send')}</button>
    </>
  )
  return (
    <SideSheet isOpen size="wide" onClose={onClose} footer={footer}
      title={t('curation.promote.title', { role: t(`skills.role.${role}`), version })}
      description={t('curation.promote.hint', { connection })}>
      <div className="space-y-4">
        <div className="space-y-1">
          <label htmlFor={summaryId} className="block text-[12px] font-semibold text-muted">{t('skills.propose.summary')}</label>
          <input id={summaryId} className="input w-full" maxLength={SKILL_LIMITS.maxSummaryChars} value={summary}
            onChange={(event) => { setSummary(event.target.value) }} />
        </div>
        <div className="space-y-1">
          <label htmlFor={instructionsId} className="block text-[12px] font-semibold text-muted">{t('skills.propose.instructions')}</label>
          <textarea id={instructionsId} className="input w-full font-mono text-[13px]" rows={12} value={instructions}
            maxLength={SKILL_LIMITS.maxInstructionsChars} onChange={(event) => { setInstructions(event.target.value) }} />
          <p className="text-[12px] text-muted">{t('curation.promote.general')}</p>
        </div>
        <SkillExamplesField examples={examples} onChange={setExamples} nextKey={nextKey} />
        <p role="status" className="text-sm">
          {send.isSuccess && t('curation.promote.sent', { version: send.data })}
        </p>
        {send.isError && (
          <p role="alert" className="text-sm text-danger">
            {t('curation.promote.refused', { reason: serverReason(send.error) ?? t('curation.retry') })}
          </p>
        )}
      </div>
    </SideSheet>
  )
}

export function SkillPromoteSheet(props: Readonly<SheetProps>) {
  const { t } = useTranslation('agents')
  const { connection, role, version, onClose } = props
  const read = useQuery({
    queryKey: engineeringSkillsKeys.version(connection, role, version),
    queryFn: () => engineeringSkillsApi.version(connection, role, version),
  })
  if (read.data !== undefined) return <PromoteForm {...props} source={read.data} />
  return (
    <SideSheet isOpen onClose={onClose} title={t('curation.promote.title', { role: t(`skills.role.${role}`), version })}>
      {read.isError
        ? <LoadFailed message={t('skills.versionFailed')} onRetry={() => void read.refetch()} retrying={read.isFetching} />
        : <div className="skeleton h-24" role="status" aria-label={t('skills.loading')} />}
    </SideSheet>
  )
}
