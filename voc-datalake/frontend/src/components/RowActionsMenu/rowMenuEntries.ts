/**
 * @fileoverview The entries of a row's ⋯ menu (RowActionsMenu.tsx): an action, a link to another page, or a line between
 * two groups; and the entries as the menu shows them. Apart from the component, so its file exports components only (react-refresh).
 *
 * @module components/RowActionsMenu/rowMenuEntries
 */
import { Trash2 } from 'lucide-react'
import type { LucideIcon } from 'lucide-react'

/** One item of the menu. */
export interface RowMenuAction {
  readonly kind: 'action'
  readonly id: string
  readonly label: string
  readonly icon?: LucideIcon
  readonly onSelect: () => void
  /** A destructive action (Delete, Remove): the danger tone; put it last, after a separator. */
  readonly danger?: boolean
  /** Why it cannot act now, shown under its label; the item stays focusable (`aria-disabled`) and does nothing. */
  readonly reason?: string
}

/**
 * An item that goes to another page: a real link (`to`, an app path), so it opens in a new tab with a middle click,
 * Ctrl/Cmd+click or the browser's own menu, as a link outside the menu does. It takes the focus and the arrows like the
 * other items; following it closes the menu.
 */
export interface RowMenuLink {
  readonly kind: 'link'
  readonly id: string
  readonly label: string
  readonly icon?: LucideIcon
  readonly to: string
}

/** A line between two groups of items. */
interface RowMenuSeparator {
  readonly kind: 'separator'
  readonly id: string
}

export type RowMenuEntry = RowMenuAction | RowMenuLink | RowMenuSeparator

/** The menu's last group: a line, then the destructive action `label` (Delete). */
export function deleteGroup(label: string, onSelect: () => void): RowMenuEntry[] {
  return [
    { kind: 'separator', id: 'delete-group' },
    { kind: 'action', id: 'delete', label, icon: Trash2, onSelect, danger: true },
  ]
}

/** An item (an action or a link), not a separator; an absent neighbour is no item. */
function isItem(entry: RowMenuEntry | undefined): entry is RowMenuAction | RowMenuLink {
  return entry !== undefined && entry.kind !== 'separator'
}

/** The entries as shown: no separator first, last or twice in a row (a group left empty by the caller's conditions). */
export function tidyEntries(entries: readonly RowMenuEntry[]): RowMenuEntry[] {
  const kept = entries.filter((entry, index) => isItem(entry) || isItem(entries[index + 1]))
  const start = kept.findIndex((entry) => isItem(entry))
  if (start === -1) return []
  return kept.slice(start).filter((entry, index, list) => isItem(entry) || isItem(list[index - 1]))
}
