/**
 * @fileoverview One brief card: what it is (Spike, Urgent, What's new, Trending, Competitor…,
 * tinted by severity), words, quotes, the reviews behind it, and only the buttons that fit it.
 * An act button opens the assistant on a NEW conversation with the prompt
 * prefilled (never sent); Dismiss hides the card for the rest of the day.
 * @module pages/Home/brief/BriefCardItem
 */
import { useTranslation } from 'react-i18next'
import { Link } from 'react-router-dom'
import {
  AlertTriangle, CalendarRange, ChevronDown, ExternalLink, Eye, Info, MessageSquarePlus, Radar, X,
} from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import { cardLinks, cardQuotes, cardType, presetsFor, radarBrandKey, radarPath, releaseWindowPath } from './briefCards'
import type { BriefCard, BriefSeverity } from '../../../api/briefingApi'
import type { CardLink, PresetAction } from './briefCards'
import EvidenceLinks from './EvidenceLinks'
import { RowActionsMenu } from '../../../components/RowActionsMenu/RowActionsMenu'

const SEVERITY: Record<BriefSeverity, { badge: string; icon: LucideIcon }> = {
  info: { badge: 'badge badge-info', icon: Info },
  warn: { badge: 'badge badge-warn', icon: Eye },
  alert: { badge: 'badge badge-danger', icon: AlertTriangle },
}

const PROMPT_KEYS: Record<PresetAction, 'actions.investigatePrompt' | 'actions.prfaqPrompt' | 'actions.comparePrompt'> = {
  investigate: 'actions.investigatePrompt',
  prfaq: 'actions.prfaqPrompt',
  compare: 'actions.comparePrompt',
}

export interface CardHandlers {
  onAct: (card: BriefCard, prompt: string) => void
  onDismiss: (card: BriefCard) => void
}

/** Hide a card for the rest of the day (its state becomes `dismissed`). */
export function DismissButton({ card, onDismiss }: Readonly<{ card: BriefCard; onDismiss: CardHandlers['onDismiss'] }>) {
  const { t } = useTranslation('briefing')
  return (
    <button type="button" className="btn btn-ghost btn-sm" aria-label={`${t('cards.dismiss')}: ${card.title}`}
      onClick={() => { onDismiss(card) }}>
      <X size={14} aria-hidden="true" />
    </button>
  )
}

function Quotes({ card }: Readonly<{ card: BriefCard }>) {
  const { t } = useTranslation('briefing')
  const quotes = cardQuotes(card)
  if (quotes.length === 0) return null
  return (
    <figure className="space-y-1">
      <figcaption className="text-xs font-medium text-muted">{t('cards.quotes')}</figcaption>
      {quotes.map((quote) => (
        <blockquote key={quote.feedback_id} className="border-l-2 border-border pl-3 text-sm italic text-text">
          {quote.text}
        </blockquote>
      ))}
    </figure>
  )
}

/** The card's cited sources (Radar releases): http(s) links only, opened in a new tab. */
function Sources({ links }: Readonly<{ links: readonly CardLink[] }>) {
  const { t } = useTranslation('briefing')
  if (links.length === 0) return null
  return (
    <div className="space-y-1">
      <p className="text-xs font-medium text-muted">{t('cards.sources')}</p>
      <ul className="flex flex-wrap gap-x-3 gap-y-1">
        {links.map((link) => (
          <li key={link.href}>
            <a href={link.href} target="_blank" rel="noopener noreferrer"
              className="link inline-flex items-center gap-1 text-sm">
              <ExternalLink size={12} aria-hidden="true" />
              {/* The space stays outside the hidden span (an accessible name trims each
                  element's text); in the inline-flex link it renders nothing. */}
              {link.host}{' '}
              <span className="sr-only">{`(${t('cards.newTab')})`}</span>
            </a>
          </li>
        ))}
      </ul>
    </div>
  )
}

/** "Open Radar" on a Radar card: the Radar page with the card's brand preselected. */
function OpenRadar({ card }: Readonly<{ card: BriefCard }>) {
  const { t } = useTranslation('briefing')
  const brand = radarBrandKey(card)
  if (brand === undefined) return null
  return (
    <Link to={radarPath(brand)} className="link inline-flex items-center gap-1 text-sm">
      <Radar size={14} aria-hidden="true" />
      {t('actions.openRadar')}
    </Link>
  )
}

/** "Open in Categories" on a release watch card: Categories over the release's window (8.00.00); a page, so a text
 *  link as Open Radar is (two buttons a row). */
function OpenWindow({ card }: Readonly<{ card: BriefCard }>) {
  const { t } = useTranslation('briefing')
  const path = releaseWindowPath(card)
  if (path === undefined) return null
  return (
    <Link to={path} className="link inline-flex items-center gap-1 text-sm">
      <CalendarRange size={14} aria-hidden="true" />
      {t('actions.openCategories')}
    </Link>
  )
}

interface CardAction {
  readonly id: string
  readonly label: string
  readonly prompt: string
}

/**
 * The card's own actions, then the presets that fit it: the first as a button and, past two, the rest in a More menu
 * (two buttons a row, docs/kiro-design-system.md rule 10); Open Radar, a page, is a text link.
 */
function Actions({ card, onAct }: Readonly<{ card: BriefCard; onAct: CardHandlers['onAct'] }>) {
  const { t } = useTranslation('briefing')
  const words = { title: card.title, body: card.body }
  const asks: CardAction[] = [
    ...card.actions.map((action) => ({ id: `own:${action.label}`, label: action.label, prompt: action.prompt })),
    ...presetsFor(card.kind).map((preset) => ({ id: preset, label: t(`actions.${preset}`), prompt: t(PROMPT_KEYS[preset], words) })),
  ]
  const shown = asks.length > 2 ? asks.slice(0, 1) : asks
  const folded = asks.length > 2 ? asks.slice(1) : []
  return (
    <div className="flex flex-wrap items-center gap-2">
      {shown.map((ask, index) => (
        <button key={ask.id} type="button" className={index === 0 ? 'btn btn-primary btn-sm' : 'btn btn-secondary btn-sm'}
          onClick={() => { onAct(card, ask.prompt) }}>
          {index === 0 ? <MessageSquarePlus size={14} aria-hidden="true" /> : null}
          {ask.label}
        </button>
      ))}
      {folded.length > 0 ? (
        <RowActionsMenu label={t('actions.more', { title: card.title })} className="btn btn-secondary btn-sm"
          face={<>{t('common:actions.moreFace')}<ChevronDown size={14} aria-hidden="true" /></>}
          entries={folded.map((ask) => ({ kind: 'action' as const, id: ask.id, label: ask.label, onSelect: () => { onAct(card, ask.prompt) } }))} />
      ) : null}
      <OpenRadar card={card} />
      <OpenWindow card={card} />
    </div>
  )
}

export default function BriefCardItem({ card, onAct, onDismiss }: Readonly<{ card: BriefCard } & CardHandlers>) {
  const { t } = useTranslation('briefing')
  const severity = SEVERITY[card.severity]
  const Icon = severity.icon
  return (
    <li className="card space-y-3" data-card-kind={card.kind}>
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0 space-y-1">
          <span className={severity.badge}>
            <Icon size={12} aria-hidden="true" />
            {t(`cards.type.${cardType(card.kind)}`)}
          </span>
          <h3 className="font-semibold text-text-strong">{card.title}</h3>
          {card.body !== '' && <p className="text-sm text-text">{card.body}</p>}
        </div>
        <DismissButton card={card} onDismiss={onDismiss} />
      </div>
      <Quotes card={card} />
      <Sources links={cardLinks(card)} />
      <EvidenceLinks feedbackIds={card.feedback_ids} brand={radarBrandKey(card)} />
      <Actions card={card} onAct={onAct} />
    </li>
  )
}
