/**
 * @fileoverview (8.00.00, G251) Agents → Skills → a connection → Benchmark cases → Add or replace a case: its id and the
 * case as JSON (`{record, files}`: its `case.json` and its fixture's files), checked here first (benchmarkCaseRules.ts),
 * then loaded by the server as the benchmark loads it. Saving an id the connection has is its next version, on the one
 * the screen showed; a retired one comes back.
 *
 * @module pages/Agents/BenchmarkCaseForm
 */
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import ConfirmModal from '../../components/ConfirmModal/ConfirmModal'
import { readBenchCase } from './benchmarkCaseRules'
import { useBenchCaseChange } from './useBenchCaseChange'
import { ActionFailureLine, Field, ReasonField } from './SkillActionParts'
import type { BenchCaseLine } from '../../api/engineeringBenchCasesApi'
import type { BenchCaseProblem } from './benchmarkCaseRules'

export function BenchmarkCaseForm({ connection, cases, onClose }: Readonly<{
  connection: string; cases: readonly BenchCaseLine[]; onClose: () => void
}>) {
  const { t } = useTranslation('agents')
  const [id, setId] = useState('')
  const [json, setJson] = useState('')
  const [reason, setReason] = useState('')
  const [problem, setProblem] = useState<BenchCaseProblem | null>(null)
  const change = useBenchCaseChange(connection, onClose)
  const submit = () => {
    const caseId = id.trim()
    const read = readBenchCase(caseId, json)
    setProblem(read.ok ? null : read.problem)
    if (!read.ok) return
    const shown = cases.find((line) => line.id === caseId)
    change.run({ caseId, change: { expected_version: shown?.version ?? 0, case: read.body, reason } })
  }
  return (
    <ConfirmModal isOpen title={t('skills.benchCases.form.title')} message={t('skills.benchCases.form.message')}
      confirmLabel={t('skills.benchCases.form.confirm')} variant="info" isLoading={change.pending}
      confirmDisabled={change.failure?.kind === 'changed'} onConfirm={submit} onCancel={onClose}>
      <div className="mt-3 space-y-3">
        <Field label={t('skills.benchCases.form.id')}>{(fieldId) => (
          <input id={fieldId} className="input w-full" maxLength={63} value={id} onChange={(e) => setId(e.target.value)} />)}</Field>
        <Field label={t('skills.benchCases.form.body')}>{(fieldId) => (
          <textarea id={fieldId} className="input w-full font-mono text-[12px]" rows={10} value={json}
            onChange={(e) => setJson(e.target.value)} />)}</Field>
        <ReasonField value={reason} onChange={setReason} />
      </div>
      {problem !== null && <p role="alert" className="mt-3 text-sm text-danger">{t(`skills.benchCases.form.invalid.${problem}`)}</p>}
      <ActionFailureLine failure={change.failure} />
    </ConfirmModal>
  )
}
