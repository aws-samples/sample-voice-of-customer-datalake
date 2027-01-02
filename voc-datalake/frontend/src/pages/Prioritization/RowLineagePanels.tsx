/**
 * @fileoverview How a row SHOWS what its documents say about each other: a badge
 * on the resting row, the reason in words inside the expansion, and — for a
 * frozen row the project has moved past — where to go instead.
 *
 * Its own module rather than more of `PRFAQRow`, which is near its `max-lines`
 * budget, and a genuine seam besides: everything here is about the row's
 * EVIDENCE, while that file is about scoring it and `RowCompositionPanel` is
 * about changing it.
 *
 * NOTHING HERE GATES ANYTHING. Every state renders words and nothing else: no
 * control is withheld, no slider disabled, no row filtered. A row whose documents
 * cross generations, or record no lineage at all, is fully scorable — see the
 * `rowLineage` module docstring for why that is the deliberate reading rather
 * than a leniency.
 *
 * THE STATE IS NEVER CARRIED BY COLOUR ALONE. Each badge renders a text label,
 * and the reason behind it is announced (visually-hidden text) as well as
 * hovered (a `Tooltip`) — because a hover hint alone never appears on a touch device, and a `title`
 * is announced inconsistently, which is the trap `SortControls` records for its
 * own hint. So the tint is reinforcement for a reader who can see it, never the
 * distinction itself.
 *
 * @module pages/Prioritization/RowLineagePanels
 */

import clsx from 'clsx'
import { BadgeCheck, GitBranch, History } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { LINEAGE_REASON_KEY, LINEAGE_STYLE } from './rowLineage'
import { Tooltip } from '../../components/Tooltip/Tooltip'
import type { RowLineage } from './rowLineage'
import type { ReactElement } from 'react'
import type { TFunction } from 'i18next'

/**
 * The words and tint a row's lineage renders with — the ACKNOWLEDGED crossing ("Keep
 * both versions", #399) included, which is a quiet neutral label rather than the amber
 * warning. The acknowledged keys are read verbatim here so `scripts/i18n-check.mjs`
 * collects them.
 */
function lineageText(lineage: RowLineage, t: TFunction): {
  readonly label: string
  readonly reason: string
  readonly color: string
} {
  if (lineage.acknowledged === true) {
    return {
      label: t('lineage.acknowledged'),
      reason: t('lineage.acknowledgedReason'),
      color: 'bg-bg-hover text-text',
    }
  }
  const style = LINEAGE_STYLE[lineage.state]
  return { label: t(style.labelKey), reason: t(LINEAGE_REASON_KEY[lineage.reason].sentenceKey), color: style.color }
}

/**
 * Which lineage state this row is in, on the resting row beside the priority band.
 *
 * ON THE COLLAPSED ROW, because that is where a reviewer decides which proposals
 * to open: "how good is the evidence behind this number" is exactly the question
 * a ranked backlog cannot answer today, and a signal only visible after expanding
 * a row is a signal for the rows somebody already trusted.
 *
 * The label is the distinction and the reason is the explanation, both of them
 * text. The reason is visually hidden rather than printed: the header already
 * carries the title, the document badges, the band, the spread and the team's
 * four numbers, and a sentence per row there would bury all of it — while a
 * screen reader, which reads the header as one button, gets the sentence as part
 * of it. The same sentence is printed in full inside the expansion
 * (`RowLineageNote`), so the sighted reader has somewhere to read it too.
 *
 * THE COST OF THAT, NAMED: this row header is one big `button`, so everything
 * inside it — this sentence included — joins its accessible name, which was
 * already long (title, type badges, band, spread, project, date, four team
 * numbers). Accepted on the precedent `SortControls` sets, in its own words: a
 * `title` "never appears on a touch device and screen-reader support for it is
 * inconsistent, so the readers who most need [the answer] were the ones who could
 * not reach it". Dropping to `title` alone would leave a screen-reader user with
 * strictly less than a mouse user, which is the trade this page has already
 * refused once. `aria-describedby` is not the escape either — inside a `button` a
 * description is announced with the name anyway; it becomes the right shape only
 * if the header is ever split so the badges sit outside the button.
 */
export function RowLineageBadge({ lineage }: { readonly lineage: RowLineage }): ReactElement {
  const { t } = useTranslation('prioritization')
  // Every key is looked up OUTSIDE `t(...)` — from the two tables in `rowLineage`,
  // whose entries are namespace-qualified literals, or verbatim in `lineageText` —
  // because `scripts/i18n-check.mjs` only collects a key it reads verbatim. A key
  // assembled inside the call is reported unused and becomes a deletion
  // candidate, which lands a raw key path on every row.
  const { label, reason, color } = lineageText(lineage, t)
  const acknowledged = lineage.acknowledged === true
  const Icon = acknowledged ? BadgeCheck : GitBranch
  return (
    // The bubble repeats the reason the badge already announces (sr-only): a label tip.
    <Tooltip kind="label" content={reason}>
      <span
        data-testid="row-lineage"
        data-lineage={acknowledged ? 'acknowledged' : lineage.state}
        className={clsx('inline-flex items-center gap-1 text-xs px-2 py-0.5 rounded-full whitespace-nowrap', color)}
      >
        <Icon size={12} aria-hidden="true" />
        {label}
        {/* Announced, not only hovered — see the module docstring. */}
        <span className="sr-only"> {reason}</span>
      </span>
    </Tooltip>
  )
}

/**
 * That a FROZEN row's documents have been superseded by a fresher combination that
 * does not itself cross generations (`fresherCoherentSelection` decides which
 * candidates qualify; a candidate that merely records no lineage does).
 *
 * A SECOND badge rather than a fourth lineage state, because the two answer
 * different questions and a frozen row can be both: "these documents belong
 * together" is about the combination, "the project has moved past them" is about
 * the passage of time. Folding staleness into `LineageState` would have made a
 * coherent-but-superseded row indistinguishable from an incoherent one, which is
 * the conflation the whole signal exists to end.
 *
 * WHAT IT DOES NOT DO: it does not touch the row. The frozen row keeps the
 * concrete ids its ballots were cast on and keeps its ballots — that is what
 * freezing is for — so this states a fact and `RowLineageNote` names the action.
 * Silently re-pointing the row at the fresher documents would rewrite what
 * existing ballots described, which is the defect the row model was introduced
 * to prevent.
 *
 * ITS OWN TINT, recorded here because this is the one colour pair the badge
 * introduces and `LINEAGE_STYLE`'s note next door covers only the three lineage
 * states. The `danger` status token rather than `warn` so the two badges a stale
 * row shows at once (this and a cross-generation `warn`) are not the same colour —
 * but as everywhere here the tint is reinforcement: the badge says "Superseded" in
 * words. Its colour values, like every token's, live in `index.css`.
 */
export function RowStaleBadge({ lineage }: { readonly lineage: RowLineage }): ReactElement | null {
  const { t } = useTranslation('prioritization')
  if (!lineage.stale) return null
  return (
    <Tooltip kind="label" content={t('lineage.staleReason')}>
      <span
        data-testid="row-stale"
        className="inline-flex items-center gap-1 text-xs px-2 py-0.5 rounded-full whitespace-nowrap bg-danger-subtle text-danger"
      >
        <History size={12} aria-hidden="true" />
        {t('lineage.stale')}
        <span className="sr-only"> {t('lineage.staleReason')}</span>
      </span>
    </Tooltip>
  )
}

/**
 * The reason in full, inside the expanded row — and, for a stale frozen row, the
 * action that IS available.
 *
 * Beside the composition panel, because both sentences are about which documents
 * this row holds rather than about the numbers on it, and because the control the
 * stale sentence points at — "Add a row with the newer documents" (G190: the Add-row picker with the row's
 * `fresherDocumentIds` ticked; "Add row" when there are none) — is the next thing on screen. That
 * adjacency is the whole of the advice: a reviewer told to score a fresher
 * combination should not have to go looking for how.
 *
 * ORDINARY TEXT, not a live region: it describes the row it renders in and
 * changes only when the row does, which is the same treatment
 * `composition.locked` gets one panel over.
 *
 * THE BUTTON IS NAMED BY INTERPOLATION, never restated in prose. The sentence's
 * whole value is that it points at a control the reader can see, so the label has
 * to be the one that control renders — `composition.addFresherRow` (else `composition.addRow`), the same keys
 * `RowCompositionPanel` reads — rather than eight independent copies of it that a
 * relabel or a translation pass silently desynchronises. Not hypothetical: spelled
 * out per locale, zh already said 新增行 while the button said 添加行. Each catalogue
 * keeps its own quotation marks AROUND the placeholder (`„…“`, `« … »`, `「…」`,
 * `“…”`), which is why this interpolates rather than concatenating.
 */
export function RowLineageNote({ lineage }: { readonly lineage: RowLineage }): ReactElement {
  const { t } = useTranslation('prioritization')
  const { label, reason } = lineageText(lineage, t)
  // The label only: what it means is explained ONCE, in "How this is scored" above
  // the list, instead of a paragraph inside every expanded row.
  return (
    <div data-testid="row-lineage-note" className="mt-1 space-y-1">
      <Tooltip kind="description" content={reason}>
        <p className="flex items-start gap-1.5 text-xs text-text">
          <GitBranch size={14} className="mt-0.5 flex-shrink-0 text-muted" aria-hidden="true" />
          {t('explainer.rowNote', { label })}
        </p>
      </Tooltip>
      {/* The stale sentence NAMES "Add row" — the button below it — rather than
          leaving a reader to infer that a locked row with superseded documents has
          anything they can do about it. The row itself is untouched, ballots
          included, which is why the advice is to add rather than to edit. */}
      {lineage.stale ? (
        <p className="flex items-start gap-1.5 text-xs text-danger">
          <History size={14} className="mt-0.5 flex-shrink-0 text-danger" aria-hidden="true" />
          {t('lineage.staleAction', {
            action: t(lineage.fresherDocumentIds.length > 0 ? 'composition.addFresherRow' : 'composition.addRow'),
          })}
        </p>
      ) : null}
    </div>
  )
}
