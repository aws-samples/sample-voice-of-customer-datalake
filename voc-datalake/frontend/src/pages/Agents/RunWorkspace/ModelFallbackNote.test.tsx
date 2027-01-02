/**
 * @fileoverview (7.616.00) A session's model fallback on the run page: under the session's header, a note (never an
 * alert) that says which model declined to go on, or was refused for the data retention, that the session went on with
 * another from there and that a continuation starts on its own model again (the retention's pointing at readiness by
 * the page's own labels); on the run's header, the sessions it happened in, joined as the locale joins a list; and the
 * overview's field read leniently.
 */
import { describe, expect, it } from 'vitest'
import { render, screen } from '@testing-library/react'
import i18n from 'i18next'
import de from '../../../../public/locales/de/agents.json'
import en from '../../../../public/locales/en/agents.json'
import es from '../../../../public/locales/es/agents.json'
import fr from '../../../../public/locales/fr/agents.json'
import ja from '../../../../public/locales/ja/agents.json'
import ko from '../../../../public/locales/ko/agents.json'
import pl from '../../../../public/locales/pl/agents.json'
import pt from '../../../../public/locales/pt/agents.json'
import zh from '../../../../public/locales/zh/agents.json'
import { TestRouter } from '@test/TestRouter'
import fixture from '@test/engineeringRunWorkspace.json'
import { parseOverview } from '../../../api/engineeringRunsApi'
import { ModelFallbackNote } from './ModelFallbackNote'
import { RunHeader } from './RunHeader'
import type { AgentModelFallback } from '../../../api/engineeringRunsApi'

const ANSWER = fixture.overview.answer
const FABLE = 'global.anthropic.claude-fable-5-2'
const OPUS = 'global.anthropic.claude-opus-5-5'
const FELL: AgentModelFallback = { from: FABLE, to: OPUS, why: 'refusal', turn: 4, continuation: 0 }

function overviewWith(fallbacks: Record<string, unknown>) {
  return parseOverview({
    ...ANSWER, agents: ANSWER.agents.map((agent) => ({ ...agent, model_fallback: fallbacks[agent.agent] })),
  })
}

describe('a session\'s model fallback', () => {
  it('says under the session that it went on with another model from where its model declined', () => {
    render(<ModelFallbackNote fallback={FELL} />)
    const note = screen.getByRole('note')
    // (never read as where the session is now: a continuation starts on its own model again)
    expect(note).toHaveTextContent(
      'Fable 5.2 declined to go on with this session\'s task at one point, so the session went on with Opus 5.5 from '
      + 'there, in a new conversation from its notes; a continuation starts on Fable 5.2 again. Both models\' tokens '
      + 'are on the Cost tab.')
    // (information: the info tint, never the warning's)
    expect([note.classList.contains('bg-info-subtle'), note.classList.contains('bg-warn-subtle')])
      .toStrictEqual([true, false])
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })

  it('says a retention refusal and points at readiness by the page\'s own labels, in the warning tint', () => {
    render(<ModelFallbackNote fallback={{ ...FELL, why: 'retention_mode' }} />)
    const note = screen.getByRole('note')
    expect(note).toHaveTextContent(
      'Bedrock refused Fable 5.2 for part of this session because of the account\'s data retention, so the session '
      + 'went on with Opus 5.5 from there, in a new conversation from its notes; a continuation starts on Fable 5.2 '
      + 'again. The account\'s retention may have changed '
      + 'since the last deploy recorded aws_review: Agent orchestration → Automations → Set up or Change setup… → '
      + 'Before it can run shows the recorded mode and how to read it again.')
    expect([note.classList.contains('bg-warn-subtle'), note.classList.contains('bg-info-subtle')])
      .toStrictEqual([true, false])
  })

  it('says nothing for a session that kept its model', () => {
    const { container } = render(<ModelFallbackNote fallback={null} />)
    expect(container).toBeEmptyDOMElement()
  })

  it('names on the run\'s header each session that went on with another model, and nothing when none', () => {
    const both = overviewWith({ 'fixer-3': FELL, 'coordinator-1': { ...FELL, why: 'retention_mode' } })
    const { unmount } = render(<TestRouter><RunHeader overview={both} controls={null} /></TestRouter>)
    expect(screen.getByText('2 sessions went on with another model for part of their work: coordinator-1 and fixer-3'))
      .toHaveAttribute('role', 'note')
    unmount()
    const one = overviewWith({ 'fixer-3': FELL })
    const { unmount: again } = render(<TestRouter><RunHeader overview={one} controls={null} /></TestRouter>)
    expect(screen.getByText('1 session went on with another model for part of its work: fixer-3')).toBeInTheDocument()
    again()
    render(<TestRouter><RunHeader overview={overviewWith({})} controls={null} /></TestRouter>)
    expect(screen.queryByText(/went on with another model/)).not.toBeInTheDocument()
  })

  it('says in every locale that a continuation starts on the session\'s own model again', () => {
    const catalogues = { de, en, es, fr, ja, ko, pl, pt, zh }
    const named = Object.entries(catalogues).map(([locale, catalogue]) => {
      const notes = catalogue.engineeringRun.agent.modelFallback
      // (the model that declined, then once more in the continuation's sentence)
      return [locale, [notes.refusal, notes.retention_mode].map((note) => note.split('{{from}}').length - 1)]
    })
    expect(Object.fromEntries(named)).toStrictEqual(
      Object.fromEntries(Object.keys(catalogues).map((locale) => [locale, [2, 2]])))
  })

  it('joins the run header\'s sessions as the locale joins a list', async () => {
    i18n.addResourceBundle('de', 'agents', de)
    await i18n.changeLanguage('de')
    try {
      const both = overviewWith({ 'fixer-3': FELL, 'coordinator-1': FELL })
      render(<TestRouter><RunHeader overview={both} controls={null} /></TestRouter>)
      expect(screen.getByText(
        '2 Sitzungen gingen für einen Teil ihrer Arbeit mit einem anderen Modell weiter: coordinator-1 und fixer-3',
      )).toHaveAttribute('role', 'note')
    } finally {
      await i18n.changeLanguage('en')
    }
  })

  it('reads the overview\'s field, and one off its shape as none, costing only itself', () => {
    const overview = overviewWith({
      'fixer-3': FELL, 'coordinator-1': { ...FELL, why: 'capacity' }, 'final-go-5': 'refusal',
      'gate-runner-4': { ...FELL, from: '' },
    })
    expect(Object.fromEntries(overview.agents.map((agent) => [agent.agent, agent.model_fallback]))).toStrictEqual({
      'coordinator-1': null, 'final-go-5': null, 'fixer-3': FELL, 'gate-runner-4': null,
    })
    expect(parseOverview(ANSWER).agents.every((agent) => agent.model_fallback === null)).toBe(true)
  })

  it('reads a turn or a continuation that is not a whole number as no fallback, never as turn 0', () => {
    const overview = overviewWith({
      'fixer-3': { ...FELL, turn: -1 }, 'coordinator-1': { ...FELL, turn: 2.5 }, 'final-go-5': { ...FELL, turn: '4' },
      'gate-runner-4': { ...FELL, continuation: null },
    })
    expect(overview.agents.map((agent) => agent.model_fallback)).toStrictEqual([null, null, null, null])
  })
})
