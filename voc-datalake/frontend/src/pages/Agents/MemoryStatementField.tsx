/**
 * @fileoverview An engineering agent memory's statement, labelled and capped at MAX_STATEMENT: the field of the
 * memory panel's add form and of a memory's editor.
 *
 * @module pages/Agents/MemoryStatementField
 */
import { useId } from 'react'
import { useTranslation } from 'react-i18next'
import { MAX_STATEMENT } from '../../api/engineeringMemoryApi'

interface MemoryStatementFieldProps {
  value: string
  onChange: (statement: string) => void
}

export function MemoryStatementField({ value, onChange }: Readonly<MemoryStatementFieldProps>) {
  const { t } = useTranslation('agents')
  const id = useId()
  return (
    <>
      <label htmlFor={id} className="block text-[12px] font-semibold text-muted">{t('curation.memory.statement')}</label>
      <textarea id={id} className="input w-full" rows={2} maxLength={MAX_STATEMENT} value={value}
        onChange={(event) => { onChange(event.target.value) }} />
    </>
  )
}
