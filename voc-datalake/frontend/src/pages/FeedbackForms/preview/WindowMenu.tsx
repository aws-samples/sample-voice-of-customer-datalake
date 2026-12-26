/**
 * @fileoverview "Open in window ▾" (audit §1.4 B): the preview window at one of its sizes, a phone (390 × 844), the
 * phone rotated, a tablet, a desktop, or what the iframe snippet gives a site (1280 × 480). A menu, so the window
 * opens in the click on its item itself (pop-up rules), at that size.
 *
 * With `onHide` (the builder's in-pane preview) the menu is "View ▾": each size reads "Open in window: Tablet · 768 ×
 * 1024", then, apart, Hide preview, so the pane's toolbar ends with two controls, Style and this menu
 * (docs/kiro-design-system.md rule 10).
 *
 * @module pages/FeedbackForms/preview/WindowMenu
 */
import { useMemo } from 'react'
import { useTranslation } from 'react-i18next'
import { AppWindow, ChevronDown, EyeOff } from 'lucide-react'
import { RowActionsMenu } from '../../../components/RowActionsMenu/RowActionsMenu'
import type { RowMenuEntry } from '../../../components/RowActionsMenu/rowMenuEntries'
import { WINDOW_PRESETS, WINDOW_PRESET_IDS } from './previewChannel'
import type { WindowPreset } from './previewChannel'

export default function WindowMenu({ onOpen, onHide }: Readonly<{
  onOpen: (preset: WindowPreset) => void
  /** Hide preview, after the sizes: the menu is then "View ▾". */
  onHide?: () => void
}>) {
  const { t } = useTranslation('feedbackForms')
  const entries = useMemo<RowMenuEntry[]>(() => {
    const viewing = onHide !== undefined
    const sizes = WINDOW_PRESET_IDS.map((id): RowMenuEntry => {
      const { width, height } = WINDOW_PRESETS[id]
      const size = t('previewWindow.sizeOption', { name: t(`previewWindow.presets.${id}`), width, height })
      return { kind: 'action', id, label: viewing ? t('preview.openWindowAt', { size }) : size, onSelect: () => onOpen(id) }
    })
    if (onHide === undefined) return sizes
    return [...sizes, { kind: 'separator', id: 'hide-group' }, { kind: 'action', id: 'hide', label: t('preview.hide'), icon: EyeOff, onSelect: onHide }]
  }, [t, onOpen, onHide])
  const label = onHide === undefined ? t('preview.openWindow') : t('preview.viewMenu')
  return (
    <RowActionsMenu label={label} entries={entries} className="btn btn-ghost btn-sm"
      face={<><AppWindow size={14} aria-hidden="true" />{label}<ChevronDown size={14} aria-hidden="true" /></>} />
  )
}
