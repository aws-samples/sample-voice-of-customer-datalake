/**
 * @fileoverview An action's icon that turns into the spinner while the action runs (both decorative: the button
 * carries the name). Used by the document Delete button and the Library preview's Read it again.
 *
 * @module components/BusyIcon
 */
import { Loader2, type LucideIcon } from 'lucide-react'

export default function BusyIcon({ busy, Icon, size }: Readonly<{ busy: boolean; Icon: LucideIcon; size: number }>) {
  return busy
    ? <Loader2 size={size} className="animate-spin" aria-hidden="true" />
    : <Icon size={size} aria-hidden="true" />
}
