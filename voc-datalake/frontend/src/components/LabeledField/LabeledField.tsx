/**
 * @fileoverview A form field: a label (its words, or words with a mark such as a
 * step's number) wired to its control by a generated id, and an optional hint underneath (its id is `<id>-hint`, for the control's
 * aria-describedby; `hintTone: 'danger'` when it says what is wrong). The control
 * is a render prop so it receives the id to put on itself; `labelClassName` replaces the label's default style.
 *
 * @module components/LabeledField
 */
import { useId } from 'react'
import type { ReactNode } from 'react'

export function LabeledField({
  label, hint, hintTone = 'muted', labelClassName = 'block text-[12px] font-medium text-muted', children,
}: Readonly<{
  label: ReactNode; hint?: string; hintTone?: 'muted' | 'danger'; labelClassName?: string; children: (id: string) => ReactNode
}>) {
  const id = useId()
  return (
    <div className="space-y-1">
      <label htmlFor={id} className={labelClassName}>{label}</label>
      {children(id)}
      {hint !== undefined && <p id={`${id}-hint`} className={`text-[12px] ${hintTone === 'danger' ? 'text-danger' : 'text-muted'}`}>{hint}</p>}
    </div>
  )
}
