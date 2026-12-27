/**
 * @fileoverview One memory of a connection on Agents → Skills (8.00.00, G204; api/engineeringMemoryApi.ts): its
 * statement (the approved one, and a newer draft's beside it), its status, its review date and, when the retention
 * pass would hide it, why. An administrator approves a waiting draft, edits it (a new version, approved at once: the
 * old one stays), forgets it (out of every recall, restorable) or restores it. Every statement is text, never HTML.
 *
 * @module pages/Agents/AgentMemoryItem
 */
import { useId, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { engineeringMemoryApi, engineeringMemoryKeys, isDueReason, MAX_STATEMENT } from '../../api/engineeringMemoryApi'
import { serverReason } from '../../lib/errors'
import { formatCalendarDay } from '../../utils/dateUtils'
import type { AgentMemory, MemoryChange, MemoryPlace, MemoryVersion } from '../../api/engineeringMemoryApi'

const STATUSES = new Set(['proposed', 'active', 'archived'])

/** What the item's next change sends beside its scope. */
function fieldsOf(change: MemoryChange, memory: AgentMemory, statement: string): Record<string, unknown> {
  if (change === 'approve') return { version: memory.latest_version }
  if (change === 'edit') return { base_version: memory.latest_version, statement }
  return {}
}

function Editor({ memory, busy, onSave, onCancel }: Readonly<{
  memory: AgentMemory; busy: boolean; onSave: (statement: string) => void; onCancel: () => void
}>) {
  const { t } = useTranslation('agents')
  const id = useId()
  const [statement, setStatement] = useState(memory.latest_statement)
  const empty = statement.trim() === ''
  return (
    <div className="space-y-2">
      <label htmlFor={id} className="block text-[12px] font-semibold text-muted">{t('curation.memory.statement')}</label>
      <textarea id={id} className="input w-full" rows={2} maxLength={MAX_STATEMENT} value={statement}
        onChange={(event) => { setStatement(event.target.value) }} />
      <p className="text-[12px] text-muted">{t('curation.memory.editHint')}</p>
      <div className="flex gap-2">
        <button type="button" className="btn btn-primary btn-sm" disabled={busy || empty} onClick={() => { onSave(statement.trim()) }}>
          {t('curation.memory.save')}
        </button>
        <button type="button" className="btn btn-secondary btn-sm" onClick={onCancel}>{t('common.cancel')}</button>
      </div>
    </div>
  )
}

/** Every version of the memory, oldest first (none is replaced: D1), who wrote each and who approved it. */
function History({ connection, memory, place }: Readonly<{ connection: string; memory: AgentMemory; place: MemoryPlace }>) {
  const { t, i18n } = useTranslation('agents')
  const read = useQuery({
    queryKey: engineeringMemoryKeys.detail(connection, memory.memory_id),
    queryFn: () => engineeringMemoryApi.detail(connection, memory.memory_id, place),
  })
  if (read.isLoading) return <div className="skeleton h-8" role="status" aria-label={t('curation.memory.loading')} />
  if (read.isError) return <p role="alert" className="text-sm text-danger">{t('curation.memory.loadFailed')}</p>
  const versions: readonly MemoryVersion[] = read.data?.versions ?? []
  return (
    <ol className="space-y-1 border-s border-border ps-3 text-[13px]" aria-label={t('curation.memory.history')}>
      {versions.map((version) => (
        <li key={version.version} className="break-words">
          <span className="text-muted">{t('curation.memory.versionLine', {
            version: version.version,
            status: version.status === 'approved' ? t('curation.memory.versionApproved') : t('curation.memory.versionDraft'),
            when: formatCalendarDay(version.created_at, i18n.language),
          })}</span>{' '}{version.statement}
        </li>
      ))}
    </ol>
  )
}

/** The memory's status, subject, review date and, when the retention pass would hide it, why. */
function MemoryMeta({ memory }: Readonly<{ memory: AgentMemory }>) {
  const { t, i18n } = useTranslation('agents')
  const status = STATUSES.has(memory.status) ? t(`curation.memory.status.${memory.status}`) : memory.status
  return (
    <p className="flex flex-wrap items-center gap-2 text-[12px] text-muted">
      <span className={memory.status === 'archived' ? 'badge badge-muted' : 'badge badge-info'}>{status}</span>
      <span className="break-words">{memory.subject}</span>
      {memory.review_by !== null && (
        <span>{t('curation.memory.reviewBy', { day: formatCalendarDay(memory.review_by, i18n.language) })}</span>
      )}
      {isDueReason(memory.due) && <span className="badge badge-warn">{t(`curation.memory.due.${memory.due}`)}</span>}
    </p>
  )
}

interface MemoryActionsProps {
  readonly memory: AgentMemory
  /** A newer draft waits for approval. */
  readonly waiting: boolean
  readonly busy: boolean
  /** The history is open. */
  readonly history: boolean
  readonly onAct: (kind: MemoryChange) => void
  readonly onEdit: () => void
  readonly onToggleHistory: () => void
}

/** Approve (a waiting draft), edit (not forgotten), forget or restore, and the history's toggle. */
function MemoryActions({ memory, waiting, busy, history, onAct, onEdit, onToggleHistory }: MemoryActionsProps) {
  const { t } = useTranslation('agents')
  const archived = memory.status === 'archived'
  return (
    <div className="flex flex-wrap gap-2">
      {waiting && (
        <button type="button" className="btn btn-primary btn-sm" disabled={busy} onClick={() => { onAct('approve') }}>
          {t('curation.memory.approve', { version: memory.latest_version })}
        </button>
      )}
      {!archived && (
        <button type="button" className="btn btn-secondary btn-sm" onClick={onEdit}>
          {t('curation.memory.edit')}
        </button>
      )}
      <button type="button" className="btn btn-ghost btn-sm" disabled={busy}
        onClick={() => { onAct(archived ? 'restore' : 'forget') }}>
        {archived ? t('curation.memory.restore') : t('curation.memory.forget')}
      </button>
      <button type="button" className="btn btn-ghost btn-sm" aria-expanded={history} onClick={onToggleHistory}>
        {t('curation.memory.history')}
      </button>
    </div>
  )
}

export function AgentMemoryItem({ connection, memory }: Readonly<{ connection: string; memory: AgentMemory }>) {
  const { t } = useTranslation('agents')
  const queryClient = useQueryClient()
  const [editing, setEditing] = useState(false)
  const [history, setHistory] = useState(false)
  const place: MemoryPlace = { scope: memory.scope, role: memory.role }
  const change = useMutation({
    mutationFn: ({ kind, statement }: { kind: MemoryChange; statement: string }) =>
      engineeringMemoryApi.change(connection, memory.memory_id, place, kind, fieldsOf(kind, memory, statement)),
    onSuccess: async () => {
      setEditing(false)
      await queryClient.invalidateQueries({ queryKey: engineeringMemoryKeys.connection(connection) })
    },
  })
  const act = (kind: MemoryChange, statement = '') => { change.mutate({ kind, statement }) }
  const archived = memory.status === 'archived'
  const waiting = !archived && memory.latest_version > memory.approved_version
  const shown = memory.statement === '' ? memory.latest_statement : memory.statement
  return (
    <li className="space-y-2 border-t border-border py-3 first:border-t-0">
      <MemoryMeta memory={memory} />
      {editing ? (
        <Editor memory={memory} busy={change.isPending} onSave={(statement) => { act('edit', statement) }}
          onCancel={() => { setEditing(false) }} />
      ) : (
        <>
          <p className="whitespace-pre-wrap break-words text-sm text-text-strong">{shown}</p>
          {waiting && memory.statement !== '' && (
            <p className="whitespace-pre-wrap break-words text-sm text-muted">
              {t('curation.memory.draft', { version: memory.latest_version, statement: memory.latest_statement })}
            </p>
          )}
          <MemoryActions memory={memory} waiting={waiting} busy={change.isPending} history={history} onAct={act}
            onEdit={() => { setEditing(true) }} onToggleHistory={() => { setHistory((open) => !open) }} />
          {history && <History connection={connection} memory={memory} place={place} />}
        </>
      )}
      {change.isError && (
        <p role="alert" className="text-sm text-danger">
          {t('curation.memory.failed', { reason: serverReason(change.error) ?? t('curation.retry') })}
        </p>
      )}
    </li>
  )
}
