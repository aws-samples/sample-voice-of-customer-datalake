/**
 * @fileoverview The Triggers tab of an automation: the kinds it may add (each with its defaults), every field of a
 * new-reviews, schedule, threshold and GitHub issue trigger written back to the draft, a schedule's cadence that
 * brings or drops its cron, removing a trigger, the cap of five, and the read-only view.
 * (The engineering agent's own rules: AgentTriggers.engineering.test.tsx.)
 */
import { describe, it, expect, vi } from 'vitest'
import { fireEvent, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { scoutAgent } from '@test/agentFixtures'
import { at } from '@test/defined'
import { TriggersSection } from './AgentTriggers'
import { draftOf } from './agentDraft'
import type { AgentTrigger } from '../../api/agentsApi'
import type { AgentDraft } from './agentDraft'

const NEW_REVIEWS = { kind: 'new_reviews', min_new: 5, cooldown_hours: 12 } satisfies AgentTrigger
const DAILY = { kind: 'schedule', every: '24h', timezone: 'Europe/Berlin' } satisfies AgentTrigger
const CRON = { kind: 'schedule', every: 'cron', cron: '0 8 * * 1', timezone: 'Europe/Berlin' } satisfies AgentTrigger
const THRESHOLD = { kind: 'threshold', count: 10, per: 'category', window_days: 7 } satisfies AgentTrigger
const ISSUE = { kind: 'github_issue', label: 'voc-agent', trusted_authors: false, lookback_days: 7 } satisfies AgentTrigger

const draftWith = (triggers: AgentTrigger[]): AgentDraft => ({ ...draftOf(scoutAgent()), triggers })

/** Add a trigger of the kind `name` from the one "Add a trigger" menu (design system rule 10: no button per kind). */
async function addKind(name: string): Promise<void> {
  const user = userEvent.setup()
  await user.click(screen.getByRole('button', { name: 'Add a trigger' }))
  await user.click(screen.getByRole('menuitem', { name }))
}

function renderTriggers(triggers: AgentTrigger[], { readOnly = false, engineering = false } = {}) {
  const onChange = vi.fn<(draft: AgentDraft) => void>()
  render(<TriggersSection draft={draftWith(triggers)} readOnly={readOnly} onChange={onChange} engineering={engineering} />)
  return { triggersSent: () => onChange.mock.lastCall?.[0].triggers, onChange }
}

describe('TriggersSection — adding', () => {
  it('says the agent has no triggers yet, and what triggers do', () => {
    renderTriggers([])
    expect(screen.getByText('No triggers — it only runs when someone presses Run now.')).toBeInTheDocument()
    expect(screen.getByText(/^What wakes the agent\./)).toBeInTheDocument()
  })

  it.each([
    ['New reviews', false, NEW_REVIEWS],
    ['Threshold', false, THRESHOLD],
    ['GitHub issue', true, ISSUE],
  ])('adds a "%s" trigger with its defaults', async (name, engineering, added) => {
    const { triggersSent } = renderTriggers([], { engineering })
    await addKind(name)
    expect(triggersSent()).toStrictEqual([added])
  })

  it("adds a daily schedule in the browser's time zone", async () => {
    const { triggersSent } = renderTriggers([NEW_REVIEWS])
    await addKind('Schedule')
    const browserZone = Intl.DateTimeFormat().resolvedOptions().timeZone
    expect(triggersSent()).toStrictEqual([NEW_REVIEWS, { kind: 'schedule', every: '24h', timezone: browserZone }])
  })

  it('offers no more kinds once the agent has five triggers', () => {
    renderTriggers(Array.from({ length: 5 }, () => NEW_REVIEWS))
    expect(screen.queryByRole('button', { name: 'Add a trigger' })).not.toBeInTheDocument()
    expect(screen.getAllByRole('button', { name: 'Remove trigger' })).toHaveLength(5)
  })
})

describe('TriggersSection — editing', () => {
  it('says when each kind of trigger runs', () => {
    renderTriggers([THRESHOLD])
    expect(screen.getByText('Runs when a category or subcategory reaches a number of reviews within a window.')).toBeInTheDocument()
  })

  it.each([
    ['the reviews needed', NEW_REVIEWS, 'New reviews needed', '20', { ...NEW_REVIEWS, min_new: 20 }],
    ['the cooldown', NEW_REVIEWS, 'Cooldown (hours)', '48', { ...NEW_REVIEWS, cooldown_hours: 48 }],
    ['the cron expression', CRON, 'Cron expression', '0 7 * * *', { ...CRON, cron: '0 7 * * *' }],
    ['the time zone', CRON, 'Time zone', 'UTC', { ...CRON, timezone: 'UTC' }],
    ['the cadence to a custom cron, from weekdays at 09:00', DAILY, 'Every', 'cron', { ...DAILY, every: 'cron', cron: '0 9 * * 1-5' }],
    ['the cadence away from cron, dropping it', CRON, 'Every', '12h', { kind: 'schedule', every: '12h', timezone: 'Europe/Berlin' }],
    ['the threshold count', THRESHOLD, 'Reviews', '50', { ...THRESHOLD, count: 50 }],
    ['the threshold period', THRESHOLD, 'Per', 'subcategory', { ...THRESHOLD, per: 'subcategory' }],
    ['the threshold window', THRESHOLD, 'Within (days)', '30', { ...THRESHOLD, window_days: 30 }],
    ['the issue label', ISSUE, 'Label', 'needs-fix', { ...ISSUE, label: 'needs-fix' }],
    ['the issue look-back', ISSUE, 'Look back (days)', '14', { ...ISSUE, lookback_days: 14 }],
  ])('writes %s back to the draft', (_what, trigger, label, value, edited) => {
    const { triggersSent } = renderTriggers([trigger], { engineering: true })
    fireEvent.change(screen.getByLabelText(label), { target: { value } })
    expect(triggersSent()).toStrictEqual([edited])
  })

  it('keeps a cron schedule as it is for a cadence that is not on the list', () => {
    const { onChange } = renderTriggers([CRON])
    fireEvent.change(screen.getByLabelText('Every'), { target: { value: 'weekly' } })
    expect(onChange).not.toHaveBeenCalled()
  })

  it('removes the trigger whose Remove was pressed', async () => {
    const { triggersSent } = renderTriggers([NEW_REVIEWS, THRESHOLD])
    await userEvent.setup().click(at(screen.getAllByRole('button', { name: 'Remove trigger' }), 0))
    expect(triggersSent()).toStrictEqual([THRESHOLD])
  })
})

describe('TriggersSection — read-only', () => {
  it('shows the triggers with no remove or add, and every field disabled', () => {
    renderTriggers([DAILY], { readOnly: true })
    expect(screen.queryAllByRole('button')).toStrictEqual([])
    expect(screen.getByLabelText('Every')).toBeDisabled()
    expect(screen.getByLabelText('Time zone')).toBeDisabled()
  })
})
