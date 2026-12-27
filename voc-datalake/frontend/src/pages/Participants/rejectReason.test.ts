/**
 * @fileoverview Why an address was not added, said as a sentence: each reason a list's add result or a
 * project's invite can answer reads as its own translated text.
 */
import { describe, expect, it } from 'vitest'
import i18n from 'i18next'
import { rejectReason } from './rejectReason'
import type { RejectReason } from '../../api/participantsSchema'

const t = i18n.getFixedT('en')

describe('rejectReason', () => {
  it.each<[RejectReason, string]>([
    ['invalid_email', 'Enter a valid email address.'],
    ['external_not_allowed', 'Only addresses at the company\'s domains may be added.'],
    ['unsubscribed', 'This person has unsubscribed.'],
  ])('says why %s was refused', (reason, sentence) => {
    expect(rejectReason(reason, t)).toBe(sentence)
  })
})
