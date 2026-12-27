/**
 * @fileoverview The anonymous ballot page — what a phone opens after scanning the
 * facilitator's QR.
 *
 * A DELIBERATELY UNAUTHENTICATED SPA ROUTE. Every other route in this app sits
 * behind `ProtectedRoute`, which fails closed in production, so this is a routing
 * decision rather than a page like any other; `routes.tsx` places it as a sibling
 * of `/login`, outside the protected layout, and a test pins that it is not inside
 * it.
 *
 * Why an SPA route and not an API-served HTML page (the pattern the feedback
 * widget's `/iframe` uses):
 *
 *  * Its copy belongs in the eight locale catalogues with the rest of the
 *    product's. An API-served page would either be English-only in front of a room
 *    or would need a second translation mechanism inside a Python handler.
 *  * A ballot page is OURS. The widget's page is served by the API because it is
 *    embedded in customers' own sites; nothing embeds this, and a phone opens it
 *    directly.
 *  * It reuses this app's own building blocks — the same range inputs, the same
 *    typography, the same i18n — rather than a second hand-written stylesheet
 *    inside a Python string.
 *
 * The cost, stated because it is real: this page ships as a lazy chunk of the SPA,
 * so a phone loads the app shell to render a form. That is one request more than
 * an API-served page would need, on a route nobody visits twice.
 *
 * WHAT THIS PAGE MUST SAY, and does: an anonymous ballot is NOT attributed to a
 * person. It counts, it moves the team's score, and it establishes nothing about
 * who thought what. Presenting it otherwise would be the misrepresentation the
 * feature's own risk note is most emphatic about.
 *
 * @module pages/Vote
 */
import { useMutation, useQuery } from '@tanstack/react-query'
import { CheckCircle2 } from 'lucide-react'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { useParams } from 'react-router-dom'
import BallotForm from './BallotForm'
import { votingSessionsApi } from '../../api/votingSessionsApi'
import type { AnonymousBallot, BallotFailure, BallotSessionConfig } from '../../api/votingSessionsApi'
import type { ReactElement } from 'react'

/**
 * Where a device remembers the ballot it already cast.
 *
 * `localStorage`, keyed by session, so re-opening the page (or re-scanning the
 * QR) offers to CORRECT that ballot rather than casting a second one. This is a
 * convenience, not the control: the server is what refuses a second ballot beyond
 * the cap, and a device that clears its storage simply gets a first submission
 * again — which costs a slot, which the cap bounds. Anything stronger would mean
 * fingerprinting a stranger's phone.
 */
const BALLOT_ID_STORAGE_PREFIX = 'voc-ballot-'

function readStoredBallotId(sessionId: string): string {
  try {
    return window.localStorage.getItem(`${BALLOT_ID_STORAGE_PREFIX}${sessionId}`) ?? ''
  } catch {
    // Private browsing, or storage disabled. A first submission then, which is
    // correct behaviour rather than an error worth showing anybody.
    return ''
  }
}

function storeBallotId(sessionId: string, ballotId: string): void {
  try {
    window.localStorage.setItem(`${BALLOT_ID_STORAGE_PREFIX}${sessionId}`, ballotId)
  } catch {
    // The ballot is cast either way; only the correction affordance is lost.
  }
}

/** The words for each reason a session will not take a ballot.
 *
 *  Every key is a LITERAL: `scripts/i18n-check.mjs` only sees a key it reads
 *  verbatim, so one assembled from a variable is reported unused and becomes a
 *  deletion candidate — leaving this page rendering a raw key path at a room. */
function refusalMessage(failure: BallotFailure, t: (key: string) => string): string {
  switch (failure) {
    case 'not_found': return t('ballot.closed.notFound')
    case 'closed': return t('ballot.closed.closed')
    case 'expired': return t('ballot.closed.expired')
    case 'cap_reached': return t('ballot.closed.capReached')
    case 'gone': return t('ballot.closed.gone')
    // A ballot the API could not read — an axis that is not a number, a note past
    // the bound. PERMANENT, which is why it is not folded into `unknown`: the
    // generic sentence says "try again in a moment", and trying again in a moment
    // is exactly what will not help.
    case 'invalid': return t('ballot.closed.invalid')
    case 'unknown': return t('ballot.closed.unknown')
  }
}

/** The HEADLINE for a refusal, which is not the same question as the sentence.
 *
 *  Four of the failures are statements about the SESSION — it does not exist, the
 *  facilitator closed it, it expired, it is full — and for those "this vote is not
 *  open" is exactly right. Two are statements about THIS BALLOT: the API could not
 *  read it, or the request did not complete. Those happen while the vote is open
 *  and running, so the closed headline would be a false claim about the session
 *  and would send a submitter away from a form they can still use.
 *
 *  Same literal-key rule as `refusalMessage`: `scripts/i18n-check.mjs` reads keys
 *  verbatim, so they are written out per case rather than held in a table. */
function refusalTitle(failure: BallotFailure, t: (key: string) => string): string {
  switch (failure) {
    case 'not_found':
    case 'closed':
    case 'expired':
    case 'cap_reached':
    case 'gone':
      return t('ballot.closed.title')
    case 'invalid':
    case 'unknown':
      return t('ballot.rejected.title')
  }
}

/** A refusal of THIS BALLOT rather than of the session: the vote is still open, so
 *  the form stays on the page under the sentence, and "check the note, then submit
 *  again" or "try again in a moment" has something to act on. */
function isBallotRefusal(failure: BallotFailure): boolean {
  return failure === 'invalid' || failure === 'unknown'
}

/** What the page shows. Only `form` puts input fields on the page, so only `form`
 *  carries the header's instructions about them ("score this", "type a name
 *  below"): a closed vote that still said "type one below" pointed at nothing. */
type VoteView =
  | { readonly kind: 'loading' }
  | { readonly kind: 'message'; readonly title: string; readonly text: string }
  | { readonly kind: 'done' }
  | {
    readonly kind: 'form'
    readonly notice: { readonly title: string; readonly text: string } | null
    /** The metrics the room scores (the public config's active axes). */
    readonly axes: BallotSessionConfig['axes']
  }

interface VoteState {
  readonly sessionId: string
  readonly isPending: boolean
  readonly isError: boolean
  readonly session: BallotSessionConfig | undefined
  readonly failure: BallotFailure | null
  readonly submitted: boolean
}

function resolveView(state: VoteState, t: (key: string) => string): VoteView {
  const { sessionId, isPending, isError, session, failure, submitted } = state
  if (!sessionId) return { kind: 'message', title: t('ballot.closed.title'), text: t('ballot.closed.notFound') }
  if (isPending) return { kind: 'loading' }
  // A failed CONFIG read is not a statement about the session and not a refusal
  // of a ballot — nothing was submitted yet — so it gets copy of its own rather
  // than borrowing either. "This vote is not open" would tell a room their vote
  // is over because a fetch failed, and "your ballot could not be recorded"
  // would claim to have refused a ballot nobody had cast.
  if (isError || session === undefined) {
    return { kind: 'message', title: t('ballot.unavailable.title'), text: t('ballot.unavailable.description') }
  }
  // A session-level refusal at Submit — closed, expired or full between loading
  // the page and pressing the button — reads exactly like finding it so on arrival.
  if (failure !== null && !isBallotRefusal(failure)) {
    return { kind: 'message', title: refusalTitle(failure, t), text: refusalMessage(failure, t) }
  }
  if (submitted) return { kind: 'done' }
  if (!session.open) {
    return { kind: 'message', title: t('ballot.closed.title'), text: refusalMessage(session.reason ?? 'unknown', t) }
  }
  return {
    kind: 'form',
    notice: failure === null ? null : { title: refusalTitle(failure, t), text: refusalMessage(failure, t) },
    axes: session.axes,
  }
}

function VotePanel({
  title, children,
}: {
  readonly title: string
  readonly children?: ReactElement | string
}): ReactElement {
  return (
    <div className="card p-4 space-y-2">
      <h2 className="text-sm font-semibold tracking-tight text-text-strong">{title}</h2>
      {children === undefined ? null : <p className="text-sm text-text">{children}</p>}
    </div>
  )
}

function BallotRecorded({ title, text, erasureNote }: {
  readonly title: string; readonly text: string; readonly erasureNote: string | null
}): ReactElement {
  return (
    <div role="status" className="bg-ok-subtle border border-ok/30 rounded-lg p-4 flex items-start gap-3">
      <CheckCircle2 size={20} className="text-ok shrink-0 mt-0.5" aria-hidden="true" />
      <div className="space-y-1">
        <h2 className="text-sm font-semibold text-text-strong">{title}</h2>
        <p className="text-sm text-text">{text}</p>
        {/* (8.01.00) The ballot's id, the one way to ask for this anonymous ballot's erasure. */}
        {erasureNote === null ? null : <p className="text-xs text-muted break-all">{erasureNote}</p>}
      </div>
    </div>
  )
}

/** The loading state. A live region, so a screen reader hears the page is working
 *  rather than landing on silence; the skeleton bars hold the form's place so the
 *  ballot does not jump in under the reader's thumb when it arrives. */
function BallotLoading({ label }: { readonly label: string }): ReactElement {
  return (
    <div role="status" aria-busy="true" className="card p-4 space-y-3">
      <p className="text-sm font-medium text-text-strong">{label}</p>
      <div className="skeleton h-4 w-2/3" aria-hidden="true" />
      <div className="skeleton h-8 w-full" aria-hidden="true" />
      <div className="skeleton h-4 w-1/2" aria-hidden="true" />
      <div className="skeleton h-8 w-full" aria-hidden="true" />
    </div>
  )
}

export default function Vote(): ReactElement {
  const { t } = useTranslation('prioritization')
  const { sessionId = '' } = useParams()
  const [failure, setFailure] = useState<BallotFailure | null>(null)
  const [submitted, setSubmitted] = useState(false)
  const [ballotId, setBallotId] = useState('')

  const { data: session, isPending, isError } = useQuery({
    queryKey: ['ballot-session', sessionId],
    queryFn: () => votingSessionsApi.getBallotSessionConfig(sessionId),
    enabled: sessionId.length > 0,
    // No polling and no refetch on focus: a room submits once, and a phone
    // waking up mid-meeting should not silently replace the form under a
    // half-filled ballot.
    refetchOnWindowFocus: false,
  })

  const submitMutation = useMutation({
    mutationFn: (ballot: AnonymousBallot) => {
      // Read ONCE. Two calls would be two reads of storage that could disagree,
      // and the branch would then be deciding on a different value from the one it
      // sends.
      const storedBallotId = readStoredBallotId(sessionId)
      return votingSessionsApi.submitBallot(sessionId, {
        ...ballot,
        // Echoed back when this device has voted before, which makes the second
        // submission a CORRECTION of its own ballot rather than a new one.
        ...(storedBallotId ? { ballot_id: storedBallotId } : {}),
      })
    },
    onSuccess: (result) => {
      if (result.ok) {
        storeBallotId(sessionId, result.ballotId)
        setBallotId(result.ballotId)
        setSubmitted(true)
        setFailure(null)
        return
      }
      // A refusal, not an exception: the session was closed, expired or full
      // between loading the page and pressing Submit. That is the ordinary case
      // in a meeting, and it deserves the same sentence as finding it closed on
      // arrival.
      setFailure(result.failure)
    },
    onError: () => setFailure('unknown'),
  })

  const view = resolveView({ sessionId, isPending, isError, session, failure, submitted }, t)
  const formShown = view.kind === 'form'

  const body = (): ReactElement => {
    switch (view.kind) {
      case 'loading': return <BallotLoading label={t('ballot.loading')} />
      case 'message': return <VotePanel title={view.title}>{view.text}</VotePanel>
      case 'done': return (
        <BallotRecorded title={t('ballot.done.title')} text={t('ballot.done.description')}
          erasureNote={ballotId === '' ? null : t('ballot.done.erasureId', { id: ballotId })} />
      )
      case 'form':
        // ONE branch with and without the notice, so a refusal of this ballot
        // keeps the form mounted — and the sliders and note as the submitter
        // left them — under the sentence asking them to submit again.
        return (
          <div className="space-y-5">
            {view.notice === null ? null : (
              <div role="alert"><VotePanel title={view.notice.title}>{view.notice.text}</VotePanel></div>
            )}
            <BallotForm
              axes={view.axes}
              onSubmit={(ballot) => submitMutation.mutate(ballot)}
              isSubmitting={submitMutation.isPending}
            />
          </div>
        )
    }
  }

  return (
    // `max-w-lg` and centred: this is read on a phone, and the same page projected
    // on a laptop should not stretch a slider across a monitor.
    // `<main>`: this route renders outside the app shell, so it has to supply its
    // own landmark — the shell's `<main>` is not on the page.
    <main className="min-h-screen bg-bg px-4 py-6 sm:py-10">
      <div className="mx-auto max-w-lg space-y-5">
        <header className="space-y-1">
          {/* "Score this proposal" is an instruction, so it heads the page only
              while there is a ballot to fill in; every other state is named. */}
          <h1 className="text-xl font-bold tracking-tight text-text-strong">
            {formShown ? t('ballot.title') : t('ballot.titleInactive')}
          </h1>
          {/* WHICH proposal this session scores. It names the prioritization ROW —
              a project's set of documents — so one ballot covers the whole proposal
              rather than whichever of its documents a QR happened to sit on, which
              is what the page used to have to hedge about. Empty until the config
              read lands, and blank for a session whose facilitator sent no title. */}
          {session?.row_title ? (
            <p className="text-base text-text">{session.row_title}</p>
          ) : null}
          {/* Says plainly WHAT is being scored, since the room cannot see the
              row (a proposal's documents, together, in one ballot), and THE
              condition of voting: a ballot cast here counts and is not tied to an
              account. Above the form rather than under the button, because it is
              a condition of voting and not a footnote about it — and ONLY with
              the form, because both sentences talk about the fields below ("type
              one below"), and a closed vote has none. */}
          {formShown ? (
            <>
              <p className="text-sm text-text">{t('ballot.scopeNote')}</p>
              <p className="text-sm text-muted">{t('ballot.anonymousNotice')}</p>
            </>
          ) : null}
        </header>
        {body()}
      </div>
    </main>
  )
}
