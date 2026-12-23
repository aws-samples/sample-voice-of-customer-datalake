/**
 * @fileoverview A form field: a label wired to its control by a generated id,
 * and an optional hint underneath (its id is `<id>-hint`, for the control's
 * aria-describedby). The control is a render prop so it receives the id to put on itself.
 *
 * @module components/LabeledField
 */
import { useId } from 'react'
import type { ReactNode } from 'react'

export function LabeledField({ label, hint, labelClassName = 'block text-[12px] font-medium text-muted', children }: Readonly<{
  label: string; hint?: string; labelClassName?: string; children: (id: string) => ReactNode
}>) {
  const id = useId()
  return (
    <div className="space-y-1">
      <label htmlFor={id} className={labelClassName}>{label}</label>
      {children(id)}
      {hint !== undefined && <p id={`${id}-hint`} className="text-[12px] text-muted">{hint}</p>}
    </div>
  )
}
