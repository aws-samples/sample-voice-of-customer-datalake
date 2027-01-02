/**
 * @fileoverview (8.00.00, G251) Agents → Skills → a connection's scope → **Benchmark cases**: the connection's own
 * `voc-bench/1` cases, which a coach's version for this connection is measured on beside the shipped ones (the
 * platform's benchmark step, in a session of its own). Each lists its kind, title, version and last change; a live one
 * can be retired (a version of its own: it stays in its history, and is no longer run), and **Add or replace a case**
 * saves one (BenchmarkCaseForm.tsx). Administrators only, as every Skills screen.
 *
 * @module pages/Agents/BenchmarkCases
 */
import { useState } from 'react'
import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { Plus } from 'lucide-react'
import ConfirmModal from '../../components/ConfirmModal/ConfirmModal'
import LoadFailed from '../../components/LoadFailed/LoadFailed'
import { engineeringBenchCasesApi, engineeringBenchCasesKeys } from '../../api/engineeringBenchCasesApi'
import { useConfigStore } from '../../store/configStore'
import { formatDateTime } from '../../utils/dateUtils'
import { BenchmarkCaseForm } from './BenchmarkCaseForm'
import { useBenchCaseChange } from './useBenchCaseChange'
import { ActionFailureLine, ReasonField } from './SkillActionParts'
import type { BenchCaseLine } from '../../api/engineeringBenchCasesApi'

function RetireCase({ connection, line, onClose }: Readonly<{ connection: string; line: BenchCaseLine; onClose: () => void }>) {
  const { t } = useTranslation('agents')
  const [reason, setReason] = useState('')
  const change = useBenchCaseChange(connection, onClose)
  return (
    <ConfirmModal isOpen title={t('skills.benchCases.retireTitle', { id: line.id })}
      message={t('skills.benchCases.retireMessage')} confirmLabel={t('skills.benchCases.retireConfirm')} variant="danger"
      isLoading={change.pending} confirmDisabled={change.failure?.kind === 'changed'} onCancel={onClose}
      onConfirm={() => change.run({ caseId: line.id, change: { expected_version: line.version, retired: true, reason } })}>
      <div className="mt-3"><ReasonField value={reason} onChange={setReason} /></div>
      <ActionFailureLine failure={change.failure} />
    </ConfirmModal>
  )
}

function CasesTable({ cases, onRetire }: Readonly<{ cases: readonly BenchCaseLine[]; onRetire: (line: BenchCaseLine) => void }>) {
  const { t, i18n } = useTranslation('agents')
  const th = 'px-3 py-2 text-left text-[12px] font-semibold text-muted'
  return (
    <div className="overflow-x-auto rounded-lg border border-border">
      <table className="w-full min-w-[40rem]">
        <caption className="sr-only">{t('skills.benchCases.title')}</caption>
        <thead className="bg-bg-accent border-b border-border">
          <tr>
            <th scope="col" className={th}>{t('skills.benchCases.columns.id')}</th>
            <th scope="col" className={th}>{t('skills.benchCases.columns.title')}</th>
            <th scope="col" className={th}>{t('skills.benchCases.columns.kind')}</th>
            <th scope="col" className={th}>{t('skills.benchCases.columns.version')}</th>
            <th scope="col" className={th}>{t('skills.benchCases.columns.changed')}</th>
            <th scope="col" className={th}><span className="sr-only">{t('skills.benchCases.columns.actions')}</span></th>
          </tr>
        </thead>
        <tbody className="divide-y divide-border">
          {cases.map((line) => (
            <tr key={line.id}>
              <th scope="row" className="px-3 py-2 text-left font-mono text-[12px] font-normal">{line.id}</th>
              <td className="px-3 py-2 text-sm break-words [overflow-wrap:anywhere]">{line.title}</td>
              <td className="px-3 py-2 text-sm">{t(`skills.benchCases.kinds.${line.kind}`, { defaultValue: line.kind })}</td>
              <td className="px-3 py-2 text-sm">
                {line.retired ? <span className="badge">{t('skills.benchCases.retired')}</span>
                  : t('skills.version', { version: line.version })}
              </td>
              <td className="px-3 py-2 text-[12px] text-muted">
                {t('skills.benchCases.changedBy', { by: line.by, at: formatDateTime(line.at, i18n.language, line.at) })}
              </td>
              <td className="px-3 py-2 text-right">
                {!line.retired && (
                  <button type="button" className="btn btn-ghost btn-sm" onClick={() => onRetire(line)}
                    aria-label={t('skills.benchCases.retireCase', { id: line.id })}>{t('skills.benchCases.retire')}</button>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

type Sheet = { readonly kind: 'add' } | { readonly kind: 'retire'; readonly line: BenchCaseLine } | null

interface CaseSheetProps {
  readonly sheet: Sheet
  readonly connection: string
  readonly cases: readonly BenchCaseLine[]
  readonly onClose: () => void
}

/** The open sheet: the add-or-replace form, or a case's retirement; nothing when none is open. */
function CaseSheet({ sheet, connection, cases, onClose }: CaseSheetProps) {
  if (sheet === null) return null
  if (sheet.kind === 'add') return <BenchmarkCaseForm connection={connection} cases={cases} onClose={onClose} />
  return <RetireCase connection={connection} line={sheet.line} onClose={onClose} />
}

export function BenchmarkCases({ connection }: Readonly<{ connection: string }>) {
  const { t } = useTranslation('agents')
  const configured = useConfigStore((s) => s.config.apiEndpoint) !== ''
  const [sheet, setSheet] = useState<Sheet>(null)
  const read = useQuery({
    queryKey: engineeringBenchCasesKeys.list(connection),
    queryFn: () => engineeringBenchCasesApi.list(connection),
    enabled: configured,
    placeholderData: keepPreviousData,
  })
  const cases = read.data?.cases ?? []
  const live = cases.filter((line) => !line.retired).length
  return (
    <section aria-busy={read.isFetching} className="space-y-3">
      <div className="flex flex-wrap items-center gap-3">
        <h2 className="mr-auto text-lg font-semibold text-text-strong">{t('skills.benchCases.title')}</h2>
        {read.data !== undefined && (
          <span className="text-[12px] text-muted">{t('skills.benchCases.count', { live, max: read.data.maxLive })}</span>
        )}
        <button type="button" className="btn btn-secondary btn-sm" onClick={() => setSheet({ kind: 'add' })}>
          <Plus size={14} aria-hidden="true" />{t('skills.benchCases.add')}
        </button>
      </div>
      <p className="text-sm text-muted max-w-prose">{t('skills.benchCases.hint')}</p>
      {read.isLoading && <div className="skeleton h-16" role="status" aria-label={t('skills.benchCases.loading')} />}
      {read.isError && <LoadFailed message={t('skills.benchCases.failed')} onRetry={() => void read.refetch()} retrying={read.isFetching} />}
      {read.data !== undefined && cases.length === 0 && (
        <p className="card p-6 text-center text-sm text-muted">{t('skills.benchCases.empty')}</p>
      )}
      {cases.length > 0 && <CasesTable cases={cases} onRetire={(line) => setSheet({ kind: 'retire', line })} />}
      <CaseSheet sheet={sheet} connection={connection} cases={cases} onClose={() => setSheet(null)} />
    </section>
  )
}
