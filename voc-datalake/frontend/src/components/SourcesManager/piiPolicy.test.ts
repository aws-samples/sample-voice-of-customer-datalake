/**
 * The PII policies a source profile can take: each has a label and a hint a person reads, and only the contract's
 * three policy names are policies.
 */
import { describe, expect, it } from 'vitest'
import i18n from 'i18next'
import { DEFAULT_RETENTION_DAYS, isPiiPolicy, PII_COPY } from './piiPolicy'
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
