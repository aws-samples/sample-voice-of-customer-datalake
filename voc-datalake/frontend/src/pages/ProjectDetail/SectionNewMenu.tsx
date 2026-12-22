/**
 * @fileoverview A document section's New, the same menu in every section (7.627.00, the owner's "we should unify all
 * to the same behaviour"): its ways to start a document of the section. PRD and PR/FAQ: "Blank" (an empty canvas,
 * named in place) or "With the wizard" (the guided flow); Prototypes: the build (its dialog), unavailable with its
 * reason while the project has no PRD or PR/FAQ; Documents: "Blank". A choice that needs more input opens its dialog.
 *
 * A WAI-ARIA menu button (components/ProfileMenu/useMenuButton): Enter, Space or the arrows open it, arrows / Home /
 * End move, Escape closes it with focus back on New, Tab leaves it for the control after New (or before, Shift+Tab).
 * Each item says what it does under its label (its description); an unavailable one says why, and stays in the arrows'
 * reach (`aria-disabled`).
 *
 * Fixed and in a portal on the body (utils/fixedMenu), above the page and the app's sidebar (it opened under the
 * sidebar before), kept inside the viewport: under New at its start edge, shifted in from an edge and flipped above it
 * when there is no room below. A scroll or a resize closes it, as a press outside does.
 *
 * @module pages/ProjectDetail/SectionNewMenu
 */
import clsx from 'clsx'
import { ChevronDown, Loader2, Plus } from 'lucide-react'
import { useId, useLayoutEffect } from 'react'
import { createPortal } from 'react-dom'
import { useTranslation } from 'react-i18next'
import { useMenuButton } from '../../components/ProfileMenu/useMenuButton'
import { useCloseOnViewportChange } from '../../hooks/useCloseOnViewportChange'
import { placeFixedMenu, tabTargetFrom } from '../../utils/fixedMenu'
import type { KeyboardEvent } from 'react'
import type { LucideIcon } from 'lucide-react'

/** One way to start a document of the section. */
export interface SectionNewChoice {
  readonly id: string
  readonly label: string
  /** What it does; for an unavailable choice, why it cannot be used now. */
  readonly description: string
  readonly icon: LucideIcon
  readonly onSelect: () => void
  /** Unavailable now (its description says why): shown, focusable, never run. */
  readonly disabled?: boolean
}

interface SectionNewMenuProps {
  /** The button's name ("New PRD"); its text is "New". */
  readonly label: string
  readonly choices: readonly SectionNewChoice[]
  readonly disabled?: boolean
  /** Its action is on its way (a blank document being created): New is disabled, with a spinner. */
  readonly busy?: boolean
  readonly describedBy?: string
}

export default function SectionNewMenu({ label, choices, disabled, busy, describedBy }: SectionNewMenuProps) {
  const { t } = useTranslation('projectDetail')
  const { open, buttonRef, menuRef, toggle, close, onButtonKeyDown, onMenuKeyDown } = useMenuButton()
  const menuId = useId()
  const triggerId = useId()
  useCloseOnViewportChange(open, close, menuRef, buttonRef)
  useLayoutEffect(() => {
    const menu = menuRef.current
    const button = buttonRef.current
    if (!open || menu === null || button === null) return
    placeFixedMenu(menu, button.getBoundingClientRect(), 'start')
  }, [open, menuRef, buttonRef])
  // Tab leaves the menu for the control after New (the menu is on the body, so the page's own order is not its).
  const onKeyDown = (event: KeyboardEvent<HTMLDivElement>) => {
    const button = buttonRef.current
    if (event.key !== 'Tab' || button === null) {
      onMenuKeyDown(event)
      return
    }
    event.preventDefault()
    close()
    tabTargetFrom(button, event.shiftKey).focus()
  }
  return (
    <div className="ml-auto flex-shrink-0">
      <button ref={buttonRef} id={triggerId} type="button" className="btn btn-secondary btn-sm" aria-label={label}
        aria-haspopup="menu" aria-expanded={open} aria-controls={open ? menuId : undefined}
        aria-describedby={describedBy} aria-busy={busy === true ? true : undefined}
        disabled={disabled === true || busy === true} onClick={toggle} onKeyDown={onButtonKeyDown}>
        {busy === true ? <Loader2 size={14} className="animate-spin" aria-hidden /> : <Plus size={14} aria-hidden />}
        {t('documents.sections.new')}<ChevronDown size={12} aria-hidden />
      </button>
      {open ? createPortal(
        <div ref={menuRef} id={menuId} role="menu" aria-labelledby={triggerId} aria-orientation="vertical"
          onKeyDown={onKeyDown} className="menu fixed z-[75] w-64 max-w-[calc(100vw-1rem)]">
          {choices.map((choice) => <ChoiceItem key={choice.id} choice={choice} onDone={() => close(true)} />)}
        </div>,
        document.body,
      ) : null}
    </div>
  )
}

function ChoiceItem({ choice, onDone }: Readonly<{ choice: SectionNewChoice; onDone: () => void }>) {
  const labelId = useId()
  const descriptionId = useId()
  const Icon = choice.icon
  const unavailable = choice.disabled === true
  return (
    // Named by its label alone; the line under it is its description (for an unavailable one, why).
    <button type="button" role="menuitem" aria-labelledby={labelId} aria-describedby={descriptionId}
      aria-disabled={unavailable ? true : undefined}
      className={clsx('menu-item items-start py-2', unavailable && 'opacity-60 cursor-not-allowed')}
      onClick={() => {
        if (unavailable) return
        onDone()
        choice.onSelect()
      }}>
      <Icon size={16} className="mt-0.5 flex-shrink-0" aria-hidden />
      <span className="min-w-0">
        <span id={labelId} className="block font-medium">{choice.label}</span>
        <span id={descriptionId} className="block text-xs text-muted">{choice.description}</span>
      </span>
    </button>
  )
}
