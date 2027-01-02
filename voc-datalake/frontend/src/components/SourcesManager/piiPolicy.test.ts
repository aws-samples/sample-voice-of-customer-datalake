/**
 * The PII policies a source profile can take: each has a label and a hint a person reads, and only the contract's
 * three policy names are policies.
 */
import { describe, expect, it } from 'vitest'
import i18n from 'i18next'
import { DEFAULT_RETENTION_DAYS, isPiiPolicy, PII_COPY, withModelPass } from './piiPolicy'
import { defaultSourceProfile } from '../../api/sourceProfilesApi'
import type { PiiPolicy } from '../../api/types'

describe('isPiiPolicy', () => {
  it.each([
    ['allow', true],
    ['redact', true],
    ['summary_only', true],
    ['summary-only', false],
    ['', false],
    ['Allow', false],
  ])('reads "%s" as a policy: %s', (value, expected) => {
    expect(isPiiPolicy(value)).toBe(expected)
  })
})

describe('PII_COPY', () => {
  it.each<[PiiPolicy, string, string]>([
    ['allow', 'Keep as received', 'Text, author and title are stored as the source sent them.'],
    ['redact', 'Redact', 'Emails, phone numbers, IBANs, card numbers and IP addresses are replaced before storage; the author is dropped; no raw copy is kept.'],
    ['summary_only', 'Summary only', 'Only derived fields (summary, category, sentiment, dimensions) are kept; the original text is withheld.'],
  ])('labels the %s policy and explains it', (policy, label, hint) => {
    const copy = PII_COPY[policy]
    expect([i18n.t(copy.labelKey), i18n.t(copy.hintKey)]).toStrictEqual([label, hint])
  })

  it('starts a retention window at a year', () => {
    expect(DEFAULT_RETENTION_DAYS).toBe(365)
  })
})

describe('withModelPass (8.00.00)', () => {
  const profile = defaultSourceProfile('support_tickets')

  it('turns the model pass on, and off by leaving the field out, as the server stores it', () => {
    const on = withModelPass(profile, true)
    expect(on.pii_llm).toBe(true)
    const off = withModelPass(on, false)
    expect(off).toStrictEqual(profile)
    expect('pii_llm' in off).toBe(false)
  })

  it('labels the switch and says what it costs', () => {
    expect(i18n.t('components:sourcesManager.modelPassLabel')).toBe('Find names and addresses in other languages')
    expect(i18n.t('components:sourcesManager.modelPassHint')).toContain('one model call')
  })
})
