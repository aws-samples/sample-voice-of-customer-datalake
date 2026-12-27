/**
 * The blank PR/FAQ and PRD outlines in the reader's language (G188): before 8.01.00 the SPA sent no `content`, so every
 * hand-written document started from the server's English outline whatever the reader's language.
 */
import { describe, expect, it } from 'vitest'
import i18n from 'i18next'
import es from '../../../public/locales/es/projectDetail.json'
import { blankTemplate } from './blankTemplates'

/** `lambda/shared/human_documents.py` `TEMPLATES`, character for character: the English build must not drift from it. */
const SERVER_PRFAQ = '# Press release\n\n'
  + '## Headline\n\n_One sentence a customer would understand._\n\n'
  + '## Subheading\n\n_Who the customer is and the benefit they get._\n\n'
  + '## Summary\n\n_The product and the benefit, in a paragraph._\n\n'
  + '## Problem\n\n_The problem, in the customer\'s words, with evidence._\n\n'
  + '## Solution\n\n_How the product solves it._\n\n'
  + '## Quote from us\n\n_Why we built it._\n\n'
  + '## How to get started\n\n_What the customer does first._\n\n'
  + '## Customer quote\n\n_What a customer would say after using it._\n\n'
  + '# FAQ\n\n## External FAQ\n\n**Q:** \n\n**A:** \n\n'
  + '## Internal FAQ\n\n**Q:** \n\n**A:** \n'
const SERVER_PRD = '# Overview\n\n_What we are building and why now._\n\n'
  + '# Problem and evidence\n\n_The customer problem, with the feedback behind it._\n\n'
  + '# Goals and non-goals\n\n- Goal: \n- Non-goal: \n\n'
  + '# Users and personas\n\n_Who it is for._\n\n'
  + '# Requirements\n\n| # | Requirement | Priority |\n|---|---|---|\n| 1 | | |\n\n'
  + '# Success metrics\n\n- \n\n'
  + '# Risks and open questions\n\n- \n'

describe('blankTemplate', () => {
  const en = i18n.getFixedT('en', 'projectDetail')

  it('builds in English exactly the server\'s outline', () => {
    expect(blankTemplate('prfaq', en)).toBe(SERVER_PRFAQ)
    expect(blankTemplate('prd', en)).toBe(SERVER_PRD)
  })

  it('builds the outline in the reader\'s language, with the same shape', () => {
    i18n.addResourceBundle('es', 'projectDetail', es, true, true)
    const spanish = i18n.getFixedT('es', 'projectDetail')
    const prfaq = blankTemplate('prfaq', spanish)
    const prd = blankTemplate('prd', spanish)

    expect(prfaq.startsWith('# Comunicado de prensa\n\n## Titular\n\n_Una frase que un cliente entendería._')).toBe(true)
    expect(prd).toContain('| # | Requisito | Prioridad |')
    expect(prd).toContain('- Objetivo: \n- No objetivo: ')
    // The same headings, in number and level, as the English outline: only the words change.
    const levels = (text: string) => text.split('\n').filter((line) => line.startsWith('#')).map((line) => line.split(' ')[0])
    expect([levels(prfaq), levels(prd)]).toStrictEqual([levels(SERVER_PRFAQ), levels(SERVER_PRD)])
    expect(`${prfaq}${prd}`).not.toMatch(/documents\.blank/)
  })
})
