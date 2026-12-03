/**
 * The plan card names each wait step by its kind (`preview.plan.waitFor.<kind>`, PlanCard.tsx): every kind the plan
 * contract has must have that label in every language, or the card shows the raw key (an `agent_run` wait, (B) slice 4).
 */
import { describe, expect, it } from 'vitest'
import { PLAN_WAIT_KINDS } from '@stream/assistant/plan/schema'
import de from '../../../../public/locales/de/assistantTools.json'
import en from '../../../../public/locales/en/assistantTools.json'
import es from '../../../../public/locales/es/assistantTools.json'
import fr from '../../../../public/locales/fr/assistantTools.json'
import ja from '../../../../public/locales/ja/assistantTools.json'
import ko from '../../../../public/locales/ko/assistantTools.json'
import pl from '../../../../public/locales/pl/assistantTools.json'
import pt from '../../../../public/locales/pt/assistantTools.json'
import zh from '../../../../public/locales/zh/assistantTools.json'

const LANGUAGES = { de, en, es, fr, ja, ko, pl, pt, zh }

describe('the plan card’s wait labels', () => {
  it('name every wait kind of the plan contract in every language', () => {
    const missing = Object.entries(LANGUAGES).flatMap(([language, catalogue]) => {
      const labels: Record<string, unknown> = catalogue.preview.plan.waitFor
      return PLAN_WAIT_KINDS.filter((kind) => typeof labels[kind] !== 'string' || labels[kind] === '').map((kind) => `${language}:${kind}`)
    })
    expect(missing).toStrictEqual([])
  })
})
