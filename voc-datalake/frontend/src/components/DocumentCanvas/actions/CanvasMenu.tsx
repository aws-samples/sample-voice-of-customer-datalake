/**
 * @fileoverview One menu of the document page's menu bar (Edit, Format, Insert, Review, View; menuBar.ts): a WAI-ARIA
 * menu button over a list of entries — actions (`menuitem`, with their keyboard shortcut shown and in
 * `aria-keyshortcuts`; a running one shows a spinner; a note under its name, its description, says why it is inert,
 * that it runs or what it will do), links (7.627.00: an anchor that is a `menuitem`, which navigates or downloads the
 * instant it is activated: a prototype's Open in new tab and Download .html), toggles (`menuitemcheckbox`), choices of
 * one (`menuitemradio`: the toolbar's versions) and separators. The entries are read when the menu renders open, so what can run (Undo with nothing to
 * undo) is the text's state at that moment. A disabled entry stays in the menu's roving focus (APG) and does nothing. Choosing an
 * entry closes the menu and puts focus back on its button, then runs it (an editor command takes the focus back to the
 * text; a toggle leaves it on the button). The page's toolbar (DocumentToolbar) draws its menus with the same entries
 * (`CanvasMenuEntries`).
 *
 * @module components/DocumentCanvas/actions/CanvasMenu
 */
import clsx from 'clsx'
import { Check, Loader2 } from 'lucide-react'
import { useId } from 'react'
import { useMenuButton } from '../../ProfileMenu/useMenuButton'
import { MENUBAR_MENU_CLASS, MENUBAR_POPUP_CLASS, MENUBAR_TRIGGER_CLASS } from './menuBar'
import { shortcutKeys, shortcutText, type Shortcut } from './menuShortcuts'
import type { LucideIcon } from 'lucide-react'

interface EntryBase {
  readonly id: string
  readonly label: string
  readonly shortcut?: Shortcut
}

interface MenuAction extends EntryBase {
  readonly kind: 'action'
  readonly icon: LucideIcon
  readonly onSelect: () => void
  readonly disabled?: boolean
  /** Its action is running: a spinner in place of its icon (pass `disabled` too: it is inert meanwhile). */
  readonly busy?: boolean
  /** A line under its name, its description: why it is inert, that it runs, or what it will do. */
  readonly note?: string
  /** A destructive action (Delete): drawn in the danger colour. */
  readonly danger?: boolean
}

interface MenuToggle extends EntryBase {
  readonly kind: 'toggle'
  readonly checked: boolean
  readonly onToggle: () => void
}

/** An anchor (components/PrototypeLinkActions: it must stay one): a new tab on `href`, or `download` of it. */
interface MenuLink extends EntryBase {
  readonly kind: 'link'
  readonly icon: LucideIcon
  readonly href: string
  /** The file's name: the link downloads `href` instead of opening it. */
  readonly download?: string
  /** What else describes it (the signed link's lifetime note), beside its own note. */
  readonly describedBy?: string
  readonly note?: string
}

/** One of a set, the checked one the set's current choice: `detail` (its date) and `badge` ("Latest") beside it. */
interface MenuRadio extends EntryBase {
  readonly kind: 'radio'
  readonly checked: boolean
  readonly detail: string
  readonly badge: string | null
  readonly onSelect: () => void
}

export type CanvasMenuEntry = MenuAction | MenuLink | MenuToggle | MenuRadio | { readonly kind: 'separator'; readonly id: string }

interface CanvasMenuProps {
  readonly label: string
  /** Read while the menu is open (see the module's doc). */
  readonly entries: () => readonly CanvasMenuEntry[]
}

const ITEM_CLASS = 'menu-item py-2.5 sm:py-1.5 active:bg-bg-hover'

function ShortcutHint({ shortcut }: Readonly<{ shortcut?: Shortcut }>) {
  if (shortcut === undefined) return null
  return <kbd aria-hidden="true" className="ml-auto pl-3 font-sans text-xs text-muted whitespace-nowrap">{shortcutText(shortcut)}</kbd>
}

/** A toggle's or a choice's mark: a check while on, the room for one otherwise. */
function CheckMark({ checked }: Readonly<{ checked: boolean }>) {
  return (
    <span aria-hidden="true" className="inline-flex size-4 flex-shrink-0 items-center justify-center">
      {checked ? <Check size={14} /> : null}
    </span>
  )
}

/**
 * One entry of a menu (`role="menu"`): CanvasMenu's, the toolbar's (CanvasMenuEntries) and the documents list's card
 * menu (DocumentCardMenu). `choose` closes the menu, then runs the entry.
 */
export function CanvasMenuItem({ entry, choose }: Readonly<{ entry: CanvasMenuEntry; choose: (run: () => void) => void }>) {
  if (entry.kind === 'separator') return <hr className="menu-separator border-0" />
  const keys = entry.shortcut === undefined ? undefined : shortcutKeys(entry.shortcut)
  if (entry.kind === 'toggle') {
    return (
      <button type="button" role="menuitemcheckbox" aria-checked={entry.checked} aria-keyshortcuts={keys}
        className={ITEM_CLASS} onClick={() => choose(entry.onToggle)}>
        <CheckMark checked={entry.checked} />
        <span className="truncate">{entry.label}</span>
        <ShortcutHint shortcut={entry.shortcut} />
      </button>
    )
  }
  if (entry.kind === 'radio') {
    return (
      <button type="button" role="menuitemradio" aria-checked={entry.checked} className={ITEM_CLASS}
        onClick={() => choose(entry.onSelect)}>
        <CheckMark checked={entry.checked} />
        <span className="font-mono text-text-strong">{entry.label}</span>
        {entry.badge === null ? null : <span className="badge badge-ok">{entry.badge}</span>}
        <span className="ml-auto pl-3 text-xs text-muted whitespace-nowrap">{entry.detail}</span>
      </button>
    )
  }
  if (entry.kind === 'link') return <LinkItem entry={entry} choose={choose} />
  return <ActionItem entry={entry} keys={keys} choose={choose} />
}

/**
 * A link entry: the browser follows it (or downloads it) as it is activated, nothing standing between; the menu closes
 * on the next task, once it has (an anchor taken out of the page before that is not followed).
 */
/** A link's run: nothing more (the browser followed it). */
const followed = (): void => { /* the browser followed the link */ }

function LinkItem({ entry, choose }: Readonly<{ entry: MenuLink; choose: (run: () => void) => void }>) {
  const noteId = useId()
  const Icon = entry.icon
  const describedBy = [entry.note === undefined ? null : noteId, entry.describedBy ?? null].filter(Boolean).join(' ')
  return (
    <a role="menuitem" href={entry.href} download={entry.download}
      target={entry.download === undefined ? '_blank' : undefined} rel="noopener noreferrer"
      aria-describedby={describedBy === '' ? undefined : describedBy} className={ITEM_CLASS}
      onClick={() => { window.setTimeout(() => { choose(followed) }, 0) }}>
      <Icon size={16} className="flex-shrink-0" aria-hidden="true" />
      <span className="flex min-w-0 flex-col text-left">
        <span className="truncate">{entry.label}</span>
        {entry.note === undefined ? null : <span id={noteId} aria-hidden="true" className="text-xs text-muted">{entry.note}</span>}
      </span>
    </a>
  )
}

function ActionItem({ entry, keys, choose }: Readonly<{
  entry: MenuAction; keys: string | undefined; choose: (run: () => void) => void
}>) {
  const noteId = useId()
  const Icon = entry.icon
  const disabled = entry.disabled === true
  const { note } = entry
  return (
    // Not `disabled`: a disabled item could not take the menu's roving focus (APG: disabled items stay focusable).
    <button type="button" role="menuitem" aria-disabled={disabled ? true : undefined} aria-keyshortcuts={keys}
      aria-describedby={note === undefined ? undefined : noteId}
      className={clsx(ITEM_CLASS, disabled && 'text-muted cursor-default hover:bg-transparent', entry.danger === true && !disabled && 'text-danger')}
      onClick={disabled ? undefined : () => choose(entry.onSelect)}>
      {entry.busy === true
        ? <Loader2 size={16} className="flex-shrink-0 animate-spin motion-reduce:animate-none" aria-hidden="true" />
        : <Icon size={16} className="flex-shrink-0" aria-hidden="true" />}
      <span className="flex min-w-0 flex-col text-left">
        <span className="truncate">{entry.label}</span>
        {/* Its description, not part of its name. */}
        {note === undefined ? null : <span id={noteId} aria-hidden="true" className="text-xs text-muted">{note}</span>}
      </span>
      <ShortcutHint shortcut={entry.shortcut} />
    </button>
  )
}

/** A menu's entries; `choose` closes the menu, then runs what was chosen. */
export function CanvasMenuEntries({ entries, choose }: Readonly<{
  entries: readonly CanvasMenuEntry[]; choose: (run: () => void) => void
}>) {
  return <>{entries.map((entry) => <CanvasMenuItem key={entry.id} entry={entry} choose={choose} />)}</>
}

export default function CanvasMenu({ label, entries }: CanvasMenuProps) {
  const { open, buttonRef, menuRef, toggle, choose, onButtonKeyDown, onMenuKeyDown } = useMenuButton()
  const menuId = useId()
  const triggerId = useId()
  return (
    <div className={MENUBAR_MENU_CLASS}>
      <button ref={buttonRef} id={triggerId} type="button" className={MENUBAR_TRIGGER_CLASS}
        data-menubar-trigger="" aria-haspopup="menu" aria-expanded={open}
        aria-controls={open ? menuId : undefined} onClick={toggle} onKeyDown={onButtonKeyDown}>
        {label}
      </button>
      {open ? (
        <div ref={menuRef} id={menuId} role="menu" aria-labelledby={triggerId} aria-orientation="vertical"
          onKeyDown={onMenuKeyDown} className={MENUBAR_POPUP_CLASS}>
          <CanvasMenuEntries entries={entries()} choose={choose} />
        </div>
      ) : null}
    </div>
  )
}
