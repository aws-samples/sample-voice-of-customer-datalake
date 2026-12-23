/**
 * @fileoverview A button with a leading icon that turns into a spinner while its action is in flight
 * (a save, a passkey registration). The caller gives the classes, the label and when it is disabled.
 *
 * @module components/PendingButton
 */
import type { ReactNode } from 'react'
import { Loader2 } from 'lucide-react'
import type { LucideIcon } from 'lucide-react'

export default function PendingButton({ type, className, disabled, pending, icon: Icon, iconSize = 14, onClick, children }: Readonly<{
  type: 'button' | 'submit'
  className: string
  disabled: boolean
  /** The action is in flight: the spinner replaces the icon. */
  pending: boolean
  icon: LucideIcon
  iconSize?: number
  onClick?: () => void
  children: ReactNode
}>) {
  return (
    <button type={type} className={className} disabled={disabled} onClick={onClick}>
      {pending ? <Loader2 size={iconSize} className="animate-spin" aria-hidden /> : <Icon size={iconSize} aria-hidden />}
      {children}
    </button>
  )
}
