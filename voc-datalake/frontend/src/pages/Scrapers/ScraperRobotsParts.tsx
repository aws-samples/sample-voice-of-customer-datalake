/**
 * @fileoverview robots.txt on the Data sources page (docs/scrapers.md → robots.txt): the card's badge for a
 * scraper an admin marked "ignore robots.txt", the run view's note of the pages a site's robots.txt disallowed
 * (the scraper did not fetch them), and the editor's toggle.
 * @module pages/Scrapers/ScraperRobotsParts
 */

import { ShieldOff } from 'lucide-react'
import { useId } from 'react'
import { useTranslation } from 'react-i18next'
import type { SectionProps } from './ScraperEditorParts'

/** Shown beside the scraper's name when it does not honour the site's robots.txt. */
export function RobotsIgnoredBadge({ ignored }: Readonly<{ ignored: boolean | undefined }>) {
  const { t } = useTranslation('scrapers')
  if (ignored !== true) return null
  return (
    <span className="badge badge-warn flex-shrink-0 inline-flex items-center gap-1">
      <ShieldOff size={12} aria-hidden="true" /> {t('card.robotsIgnoredBadge')}
    </span>
  )
}

/** How many pages a run did not fetch because the site's robots.txt disallows them, and the first of them. Both
 *  props are optional: a run status stubbed or served without them renders nothing rather than throwing. */
export function RobotsSkippedNote({ urls, count }: Readonly<{ urls?: readonly string[]; count?: number }>) {
  const { t } = useTranslation('scrapers')
  const listed = urls ?? []
  const total = Math.max(count ?? 0, listed.length)
  if (total === 0) return null
  const first = listed[0]
  return (
    <div role="note" className="mt-2 text-xs text-warn">
      <p>{t('status.skippedByRobots')} <span className="font-mono font-semibold">{total}</span></p>
      <p className="text-muted">{t('status.skippedByRobotsHint')}</p>
      {first === undefined ? null : <p className="font-mono break-words [overflow-wrap:anywhere]">{first}</p>}
    </div>
  )
}

/**
 * The editor's opt-out. Unchecked leaves the field out of the saved record (absent = the scraper honours robots.txt),
 * so opening and closing a scraper without touching it changes nothing. `POST /scrapers` checks it is true or false.
 */
export function IgnoreRobotsToggle({ config, setConfig }: SectionProps) {
  const { t } = useTranslation('scrapers')
  const hintId = useId()
  return (
    <div className="border border-border rounded-lg p-3 sm:p-4">
      <label className="flex items-center gap-2">
        <input
          type="checkbox"
          checked={config.ignore_robots_txt === true}
          aria-describedby={hintId}
          onChange={(e) => setConfig({ ...config, ignore_robots_txt: e.target.checked ? true : undefined })}
          className="rounded-sm accent-accent"
        />
        <span className="font-medium text-sm">{t('editor.ignoreRobotsTxt')}</span>
      </label>
      <p id={hintId} className="text-xs text-muted mt-1">{t('editor.ignoreRobotsTxtHint')}</p>
    </div>
  )
}
