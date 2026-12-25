/**
 * @fileoverview The prototype frame with its pin feedback and its walkthrough wired up (docs/feedback-forms.md,
 * docs/prototype-builder.md Part 1).
 *
 * Every viewer gets the BRIDGE, so the widget's "Feedback" button works for anyone who can open the prototype
 * here (testers included — the submit route is public), and the version's walkthrough starts once by itself on a
 * version not yet seen (unless the series says "don't show again"), with **Show walkthrough** to replay it. Project
 * editors additionally get the review overlay on demand (the pin list beside the frame and numbered markers inside
 * it; nothing is fetched until the panel is opened) and the **Walkthrough** editor. Legacy inline prototypes have
 * no widget; a version written before 6.17.00 has no walkthrough runtime (no Show walkthrough, no picking).
 * @module components/PrototypePins/PrototypePinsReview
 */
import { useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { ListChecks, MapPin, PlayCircle } from 'lucide-react'
import PrototypeActionsBar, { type PrototypeAction } from './PrototypeActionsBar'
import type { ProjectDocument } from '../../api/types'
import { useAuthStore } from '../../store/authStore'
import { HtmlPrototypeFrame } from '../PrototypeRenderer'
import WalkthroughEditor from '../PrototypeWalkthrough/WalkthroughEditor'
import { usePinBridge } from './usePinBridge'
import { useWalkthroughHost } from './useWalkthroughHost'
import PrototypePinsPanel from './PrototypePinsPanel'

interface PrototypePinsReviewProps {
  readonly projectId: string
  readonly documentId: string
  /** The shown document's pin form (`pin_form_id`): the bridge forwards pins to it only; none known = none forwarded. */
  readonly formId?: string
  readonly url?: string
  readonly html?: string
  readonly title: string
  /** Project editor: may list and moderate pins, and edit the walkthrough. */
  readonly canEdit: boolean
  /** The prototype series ("don't show again" is remembered per series); '' keys it by the version alone. */
  readonly seriesKey?: string
  /** A saved walkthrough is a new version: the page selects it. Without it there is no walkthrough editor. */
  readonly onSelectDoc?: (doc: ProjectDocument) => void
  /** (7.627.00) The page's own actions, in the one bar with the review's: its Prototype menu's, and its review ones. */
  readonly actions?: { readonly prototype: readonly PrototypeAction[]; readonly review: readonly PrototypeAction[] }
}

// Below lg the panels stack under the frame in a pane that grows: the frame keeps half the viewport of its own.
const FRAME_CLASS = 'w-full h-full min-h-[50vh] lg:min-h-0 border-0 rounded-lg'
// From lg the frame's row has a height of its own (7.617.00, the owner's "i can not see the full height of the demo"):
// the window less the page's header and padding (10rem), at most 900 px, so once the page is scrolled to it the whole
// frame is in view (a phone prototype's walkthrough popup and bottom bar included) beside the pins panel and the
// walkthrough editor, whatever the page above it holds; the page scrolls, the row never stretches or squeezes.
const ROW_CLASS = 'flex-1 overflow-hidden flex flex-col lg:flex-row gap-3 min-h-0 lg:flex-none lg:h-[min(calc(100vh-10rem),900px)]'
// (7.627.00, the owner's "the length looks crop") A page that tells its height (the pin widget of a version built from
// 7.627.00: `size`, capped at MAX_PROTOTYPE_HEIGHT) is shown at it, its designed length: the frame is as tall as the
// page, the row follows it, its panels keep their own height at its top, and the viewer's page scrolls, never the frame.
// A page that tells none (an older version, an inline one) keeps the row's own height above.
const DESIGNED_ROW_CLASS = 'flex flex-col lg:flex-row gap-3 lg:items-start'
// (in the column below lg the frame's box is not flex-1: a flex basis of 0 would put its height aside; content-box, so
// the page's height is the frame's own and its border goes around it)
const DESIGNED_FRAME_BOX = 'box-content flex-none lg:flex-1 overflow-hidden border rounded-lg bg-card min-w-0'

/** The shown version's own height, as its page told it (null: none told; another version's never counts). */
function useToldHeight(documentId: string): { readonly height: number | null; readonly onSize: (height: number) => void } {
  const [told, setTold] = useState<{ readonly documentId: string; readonly height: number } | null>(null)
  return {
    height: told?.documentId === documentId ? told.height : null,
    onSize: (height) => setTold({ documentId, height }),
  }
}

/** The review's boxes for a page that told its height (`designed`), or the row's own height (null). */
function layoutFor(designed: number | null) {
  if (designed === null) {
    return { outer: 'flex-1 overflow-hidden flex flex-col gap-2 min-h-0', row: ROW_CLASS,
      box: 'flex-1 overflow-hidden border rounded-lg bg-card min-w-0', boxStyle: undefined }
  }
  return { outer: 'flex flex-col gap-2', row: DESIGNED_ROW_CLASS, box: DESIGNED_FRAME_BOX, boxStyle: { height: designed } }
}

/** The bar's two lists: the page's actions (none passed: none), the review's own after its review ones. */
function barActions(actions: PrototypePinsReviewProps['actions'], own: readonly PrototypeAction[]) {
  return { prototype: actions?.prototype ?? [], review: [...(actions?.review ?? []), ...own] }
}

/** The review's own actions in the bar (7.627.00): Tester pins (reviewers), Walkthrough (editors), both panels beside
 *  the frame (pressed while open), and Show walkthrough (a version with steps). */
function useReviewActions({ reviewable, panelOpen, onPins, steps, onShow, editable, editorOpen, onEditor }: Readonly<{
  reviewable: boolean; panelOpen: boolean; onPins: () => void; steps: number; onShow: () => void
  editable: boolean; editorOpen: boolean; onEditor: () => void
}>): PrototypeAction[] {
  const { t } = useTranslation('projectDetail')
  const { t: tc } = useTranslation('components')
  const actions: PrototypeAction[] = []
  if (reviewable) {
    actions.push({ kind: 'button', id: 'pins', label: t('prototypePins.toggle'), hint: t('documents.prototype.pinsHint'),
      icon: MapPin, pressed: panelOpen, run: onPins })
  }
  if (editable) {
    actions.push({ kind: 'button', id: 'walkthrough', label: tc('prototypeWalkthrough.open'),
      hint: t('documents.prototype.walkthroughHint'), icon: ListChecks, pressed: editorOpen, run: onEditor })
  }
  if (steps > 0) {
    actions.push({ kind: 'button', id: 'show-walkthrough', label: tc('prototypeWalkthrough.show'),
      hint: t('documents.prototype.showWalkthroughHint'), icon: PlayCircle, run: onShow })
  }
  return actions
}

export default function PrototypePinsReview({
  projectId, documentId, formId, url, html, title, canEdit, seriesKey = '', onSelectDoc, actions,
}: PrototypePinsReviewProps) {
  const frameRef = useRef<HTMLIFrameElement>(null)
  const [panelOpen, setPanelOpen] = useState(false)
  const [editorOpen, setEditorOpen] = useState(false)
  const [showMarkers, setShowMarkers] = useState(false)
  // Bumped when a tester's pin is stored (refetch) and when the frame (re)loads (re-send markers).
  const [refreshToken, setRefreshToken] = useState(0)
  const [frameEpoch, setFrameEpoch] = useState(0)
  const told = useToldHeight(documentId)
  const layout = layoutFor(told.height)
  const reviewable = canEdit && Boolean(url)
  const person = useAuthStore((state) => state.user?.sub ?? '')
  const rowRef = useRef<HTMLDivElement>(null)
  // Bring the whole frame into view when it is to be used: a walkthrough starts (its popup sits at the frame's foot),
  // an element is picked in it (Add a step), or the pins panel or the walkthrough editor opens beside it (7.619.00: they
  // opened with the frame low on the page, about 290 px of it in a 772 px window, until the page was scrolled).
  const reveal = () => rowRef.current?.scrollIntoView({ block: 'nearest' })
  const toggleBeside = (open: boolean, set: (next: boolean) => void) => {
    if (!open) reveal()
    set(!open)
  }
  const walkthrough = useWalkthroughHost({ person, projectId, seriesKey: seriesKey === '' ? documentId : seriesKey, documentId },
    reveal)

  const widgetPort = usePinBridge(frameRef, {
    formId,
    onReady: (review) => {
      if (review && reviewable) {
        setPanelOpen(true)
        setShowMarkers(true)
      }
      setFrameEpoch((epoch) => epoch + 1)
    },
    onSubmitted: () => setRefreshToken((token) => token + 1),
    onWalkthrough: walkthrough.onMessage,
    onSize: told.onSize,
  })

  const frame = (
    <div className={layout.box} style={layout.boxStyle} data-testid="prototype-frame-box">
      <HtmlPrototypeFrame frameRef={frameRef} url={url} html={html} title={title} className={FRAME_CLASS} />
    </div>
  )
  // The walkthrough editor needs the page's selection of the version a save writes.
  const editorSave = canEdit ? onSelectDoc : undefined
  const own = useReviewActions({
    reviewable, panelOpen, onPins: () => { toggleBeside(panelOpen, setPanelOpen) }, steps: walkthrough.steps,
    onShow: walkthrough.show, editable: editorSave !== undefined, editorOpen,
    onEditor: () => { toggleBeside(editorOpen, setEditorOpen) },
  })
  const bar = barActions(actions, own)

  return (
    <div className={layout.outer}>
      {/* One tree whatever the bar shows: the frame never moves, so a walkthrough arriving does not reload it. */}
      {bar.prototype.length + bar.review.length > 0 ? <PrototypeActionsBar prototype={bar.prototype} review={bar.review} /> : null}
      <div ref={rowRef} className={layout.row}>
        {frame}
        {reviewable && panelOpen ? (
          <PrototypePinsPanel projectId={projectId} documentId={documentId} widgetPortRef={widgetPort}
            showMarkers={showMarkers} onShowMarkersChange={setShowMarkers}
            refreshToken={refreshToken} frameEpoch={frameEpoch} />
        ) : null}
        {editorSave !== undefined && editorOpen ? (
          <WalkthroughEditor key={documentId} projectId={projectId} documentId={documentId} host={walkthrough}
            onSaved={editorSave} onClose={() => setEditorOpen(false)} />
        ) : null}
      </div>
    </div>
  )
}
