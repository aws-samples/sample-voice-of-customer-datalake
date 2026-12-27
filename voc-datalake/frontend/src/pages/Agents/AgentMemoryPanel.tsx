/**
 * @fileoverview Agents → Skills, on a connection: **Agent memory** (8.00.00, G204; api/engineeringMemoryApi.ts). The
 * connection's memories (its repository's, then each role's lessons that has any), what waits for review first in
 * each, each one's actions (AgentMemoryItem.tsx); **Add a memory** (approved at once, the administrator its source);
 * and **Hide what is past review**: the retention pass, previewed first (what it would forget, and why), then applied
 * behind a confirmation. It deletes nothing: a forgotten memory is restorable here.
 *
 * @module pages/Agents/AgentMemoryPanel
 */
import { useId, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import ConfirmModal from '../../components/ConfirmModal/ConfirmModal'
import LoadFailed from '../../components/LoadFailed/LoadFailed'
import {
  engineeringMemoryApi, engineeringMemoryKeys, isDueReason, MAX_STATEMENT, MAX_SUBJECT, MEMORY_KINDS, MEMORY_ROLES,
  MEMORY_SCOPES,
} from '../../api/engineeringMemoryApi'
import { serverReason } from '../../lib/errors'
import { useConfigStore } from '../../store/configStore'
import { AgentMemoryItem } from './AgentMemoryItem'
import type { MemoryScope, MemoryScopeView, NewMemory, RetentionPass } from '../../api/engineeringMemoryApi'

/** Waiting drafts first, then the live ones, the forgotten last. */
const ORDER: Readonly<Record<string, number>> = { proposed: 0, active: 1, archived: 2 }

/** The message key that says why the retention pass would hide a memory. */
const dueKey = (due: string): string => `curation.memory.due.${due}`

function ScopeSection({ connection, view }: Readonly<{ connection: string; view: MemoryScopeView }>) {
  const { t } = useTranslation('agents')
  const title = view.scope === 'role'
    ? t('curation.memory.roleScope', { role: t(`skills.role.${view.role ?? ''}`) })
    : t('curation.memory.repositoryScope')
  const memories = [...view.memories].sort((a, b) => (ORDER[a.status] ?? 3) - (ORDER[b.status] ?? 3))
  return (
    <section className="space-y-1" aria-label={title}>
      <h4 className="text-[12px] font-semibold uppercase tracking-[.04em] text-muted-strong">{title}</h4>
      {memories.length === 0 ? <p className="text-sm text-muted">{t('curation.memory.none')}</p> : (
        <ul role="list">{memories.map((memory) => <AgentMemoryItem key={memory.memory_id} connection={connection} memory={memory} />)}</ul>
      )}
    </section>
  )
}

function AddMemory({ connection }: Readonly<{ connection: string }>) {
  const { t } = useTranslation('agents')
  const queryClient = useQueryClient()
  const id = useId()
  const [scope, setScope] = useState<MemoryScope>('repository')
  const [role, setRole] = useState<string>('fixer')
  const [kind, setKind] = useState<string>(MEMORY_KINDS.repository[0] ?? 'convention')
  const [subject, setSubject] = useState('')
  const [statement, setStatement] = useState('')
  const write = useMutation({
    mutationFn: (memory: NewMemory) => engineeringMemoryApi.write(connection, memory),
    onSuccess: async () => {
      setSubject('')
      setStatement('')
      await queryClient.invalidateQueries({ queryKey: engineeringMemoryKeys.connection(connection) })
    },
  })
  const pickScope = (next: MemoryScope) => { setScope(next); setKind(MEMORY_KINDS[next][0] ?? '') }
  const ready = subject.trim() !== '' && statement.trim() !== ''
  return (
    <form className="space-y-2 rounded-lg border border-border p-3" aria-label={t('curation.memory.add')}
      onSubmit={(event) => {
        event.preventDefault()
        if (ready) write.mutate({ scope, role: scope === 'role' ? role : null, kind, subject: subject.trim(), statement: statement.trim() })
      }}>
      <p className="text-sm font-medium text-text-strong">{t('curation.memory.add')}</p>
      <div className="flex flex-wrap gap-2">
        <select className="input" aria-label={t('curation.memory.scope')} value={scope}
          onChange={(event) => { pickScope(event.target.value === 'role' ? 'role' : 'repository') }}>
          {MEMORY_SCOPES.map((value) => <option key={value} value={value}>{t(`curation.memory.scopes.${value}`)}</option>)}
        </select>
        {scope === 'role' && (
          <select className="input" aria-label={t('curation.memory.role')} value={role} onChange={(event) => { setRole(event.target.value) }}>
            {MEMORY_ROLES.map((value) => <option key={value} value={value}>{t(`skills.role.${value}`)}</option>)}
          </select>
        )}
        <select className="input" aria-label={t('curation.memory.kind')} value={kind} onChange={(event) => { setKind(event.target.value) }}>
          {MEMORY_KINDS[scope].map((value) => <option key={value} value={value}>{t(`curation.memory.kinds.${value}`)}</option>)}
        </select>
        <input className="input min-w-0 flex-1" aria-label={t('curation.memory.subject')} placeholder={t('curation.memory.subjectHint')}
          maxLength={MAX_SUBJECT} value={subject} onChange={(event) => { setSubject(event.target.value.toLowerCase()) }} />
      </div>
      <label htmlFor={id} className="block text-[12px] font-semibold text-muted">{t('curation.memory.statement')}</label>
      <textarea id={id} className="input w-full" rows={2} maxLength={MAX_STATEMENT} value={statement}
        onChange={(event) => { setStatement(event.target.value) }} />
      <button type="submit" className="btn btn-secondary btn-sm" disabled={!ready || write.isPending}>{t('curation.memory.addButton')}</button>
      {write.isError && (
        <p role="alert" className="text-sm text-danger">{t('curation.memory.failed', { reason: serverReason(write.error) ?? t('curation.retry') })}</p>
      )}
    </form>
  )
}

function Retention({ connection }: Readonly<{ connection: string }>) {
  const { t } = useTranslation('agents')
  const queryClient = useQueryClient()
  const [preview, setPreview] = useState<RetentionPass | null>(null)
  const run = useMutation({
    mutationFn: (apply: boolean) => engineeringMemoryApi.retention(connection, apply),
    onSuccess: async (pass) => {
      setPreview(pass.apply ? null : pass)
      if (pass.apply) await queryClient.invalidateQueries({ queryKey: engineeringMemoryKeys.connection(connection) })
    },
  })
  const applied = run.data?.apply === true ? run.data : null
  return (
    <div className="space-y-1">
      <button type="button" className="btn btn-secondary btn-sm" disabled={run.isPending} onClick={() => { run.mutate(false) }}>
        {t('curation.memory.retention.preview')}
      </button>
      <p className="text-[12px] text-muted">{t('curation.memory.retention.hint')}</p>
      <p role="status" className="text-[13px]">
        {preview?.due.length === 0 && t('curation.memory.retention.nothing')}
        {applied !== null && t('curation.memory.retention.done', { number: applied.hidden.length })}
      </p>
      {run.isError && <p role="alert" className="text-sm text-danger">{t('curation.memory.failed', { reason: serverReason(run.error) ?? t('curation.retry') })}</p>}
      {preview !== null && preview.due.length > 0 && (
        <ConfirmModal isOpen variant="info" title={t('curation.memory.retention.confirmTitle')}
          message={t('curation.memory.retention.confirmMessage', { number: preview.due.length })}
          confirmLabel={t('curation.memory.retention.apply')} cancelLabel={t('common.cancel')} isLoading={run.isPending}
          onConfirm={() => { run.mutate(true) }} onCancel={() => { setPreview(null) }}>
          <ul className="max-h-48 list-disc space-y-1 overflow-y-auto ps-5 text-sm">
            {preview.due.map((memory) => (
              <li key={memory.memory_id} className="break-words">
                {memory.statement === '' ? memory.latest_statement : memory.statement}
                {isDueReason(memory.due) && ` (${t(dueKey(memory.due))})`}
              </li>
            ))}
          </ul>
        </ConfirmModal>
      )}
    </div>
  )
}

export function AgentMemoryPanel({ connection }: Readonly<{ connection: string }>) {
  const { t } = useTranslation('agents')
  const configured = useConfigStore((s) => s.config.apiEndpoint) !== ''
  const read = useQuery({
    queryKey: engineeringMemoryKeys.connection(connection),
    queryFn: () => engineeringMemoryApi.list(connection),
    enabled: configured && connection !== '',
  })
  if (connection === '') return null
  return (
    <section className="card space-y-3" aria-labelledby="agent-memory-title" aria-busy={read.isFetching}>
      <div className="flex flex-wrap items-center gap-2">
        <h3 id="agent-memory-title" className="mr-auto text-sm font-medium text-text-strong">{t('curation.memory.title')}</h3>
        {read.data !== undefined && read.data.pending > 0 && (
          <span className="badge badge-warn">{t('curation.memory.pending', { number: read.data.pending })}</span>
        )}
      </div>
      <p className="text-sm text-muted max-w-prose">{t('curation.memory.hint')}</p>
      {read.isLoading && <div className="skeleton h-16" role="status" aria-label={t('curation.memory.loading')} />}
      {read.isError && <LoadFailed message={t('curation.memory.loadFailed')} onRetry={() => void read.refetch()} retrying={read.isFetching} />}
      {read.data?.scopes.map((view) => <ScopeSection key={`${view.scope}-${view.role ?? ''}`} connection={connection} view={view} />)}
      {read.data !== undefined && (
        <>
          <AddMemory connection={connection} />
          <Retention connection={connection} />
        </>
      )}
    </section>
  )
}
