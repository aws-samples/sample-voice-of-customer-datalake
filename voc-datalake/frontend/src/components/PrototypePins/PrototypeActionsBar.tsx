/**
 * @fileoverview A prototype's actions as the document editor has its own (7.627.00, the owner's item 3b: "it looks a
 * little weird if not"): a menu bar and a toolbar built from DocumentCanvas's actions components, in place of the row
 * of links and pill buttons above the preview. Every action the row had is here, in both:
 *
 * - **Prototype** (a menu): Open in new tab and Download .html. They stay anchors (components/PrototypeLinkActions:
 *   the browser navigates or downloads the instant one is activated, so nothing can stand between the click and the
 *   signed URL), described by the link's lifetime note; a legacy inline prototype downloads its HTML from a button.
 * - **Review** (a menu): Edit with the assistant, Feedback, Revise with feedback (each opens its panel or dialog),
 *   Tester pins and Walkthrough (panels beside the frame: checked while open), Show walkthrough.
 *
 * The menus are CanvasMenu's (a WAI-ARIA menu button each; the bar's ArrowLeft / ArrowRight walk them,
 * menuBar.ts); the toolbar is the editor's (one Tab stop, the arrows move: useRovingToolbar; ToolbarButton,
 * ToolbarLink), every item named as the row named it, its description in its tooltip. An action absent for this
 * viewer (a viewer has no review actions) is left out of both, never shown disabled.
 *
 * @module components/PrototypePins/PrototypeActionsBar
 */
import { useTranslation } from 'react-i18next'
import CanvasMenu, { type CanvasMenuEntry } from '../DocumentCanvas/actions/CanvasMenu'
import { MENUBAR_CLASS, onMenuBarKeyDown } from '../DocumentCanvas/actions/menuBar'
import { ToolbarButton, ToolbarLink } from '../DocumentCanvas/actions/toolbarControls'
import { useRovingToolbar } from '../DocumentCanvas/actions/useRovingToolbar'
import type { LucideIcon } from 'lucide-react'

interface ActionBase {
  readonly id: string
  /** Its name in the menu and the toolbar (the row's own words). */
  readonly label: string
  /** What it does, in the toolbar's tooltip and under its name in the menu. */
  readonly hint: string
  readonly icon: LucideIcon
}

/** An action run by a click: a panel's switch (`pressed`: open now), or what opens a dialog or the assistant. */
interface PrototypeButtonAction extends ActionBase {
  readonly kind: 'button'
  readonly run: () => void
  /** A panel beside the frame: open now (a checkbox in the menu, a pressed button in the toolbar). */
  readonly pressed?: boolean
  readonly opensDialog?: boolean
}

/** An anchor: the signed prototype URL opened in a new tab, or downloaded (`download`: the file's name). */
interface PrototypeLinkAction extends ActionBase {
  readonly kind: 'link'
  readonly href: string
  readonly download?: string
  /** The link's lifetime note (PrototypeLinkLifetimeNote), when it has one. */
  readonly describedBy?: string
}

export type PrototypeAction = PrototypeButtonAction | PrototypeLinkAction

interface PrototypeActionsBarProps {
  /** Open in new tab, Download .html. */
  readonly prototype: readonly PrototypeAction[]
  /** The review actions (an editor's; a viewer's Show walkthrough). */
  readonly review: readonly PrototypeAction[]
}

/** A menu's entries for `actions`: a panel's switch is a toggle, a link a link, the rest an action. */
function entriesOf(actions: readonly PrototypeAction[]): CanvasMenuEntry[] {
  return actions.map((action): CanvasMenuEntry => {
    if (action.kind === 'link') {
      return { kind: 'link', id: action.id, label: action.label, icon: action.icon, href: action.href,
        download: action.download, describedBy: action.describedBy, note: action.hint }
    }
    if (action.pressed !== undefined) {
      return { kind: 'toggle', id: action.id, label: action.label, checked: action.pressed, onToggle: action.run }
    }
    return { kind: 'action', id: action.id, label: action.label, icon: action.icon, onSelect: action.run, note: action.hint }
  })
}

export default function PrototypeActionsBar({ prototype, review }: PrototypeActionsBarProps) {
  const { t } = useTranslation('projectDetail')
  const all = [...review, ...prototype]
  const { ref, onKeyDown, rove } = useRovingToolbar(all.map((action) => action.id))
  return (
    <div role="group" aria-label={t('documents.prototype.actionsLabel')} data-testid="prototype-actions-bar"
      className="flex flex-wrap items-center gap-x-3 gap-y-1">
      <div role="group" aria-label={t('documents.prototype.menubarLabel')} onKeyDown={onMenuBarKeyDown}
        className={MENUBAR_CLASS}>
        {prototype.length === 0 ? null : <CanvasMenu label={t('documents.prototype.menu')} entries={() => entriesOf(prototype)} />}
        {review.length === 0 ? null : <CanvasMenu label={t('documents:menubar.review')} entries={() => entriesOf(review)} />}
      </div>
      <div ref={ref} role="toolbar" aria-label={t('documents.prototype.toolbarLabel')} aria-orientation="horizontal"
        onKeyDown={onKeyDown} className="ml-auto flex flex-wrap items-center gap-1">
        {all.map((action) => (action.kind === 'link' ? (
          <ToolbarLink key={action.id} rove={rove(action.id)} label={action.label} hint={action.hint} icon={action.icon}
            href={action.href} download={action.download} describedBy={action.describedBy} />
        ) : (
          <ToolbarButton key={action.id} rove={rove(action.id)} label={action.label} hint={action.hint} icon={action.icon}
            pressed={action.pressed} opensDialog={action.opensDialog} onClick={action.run} />
        )))}
      </div>
    </div>
  )
}
