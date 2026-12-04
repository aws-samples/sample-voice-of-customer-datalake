/**
 * @fileoverview The participants pages' status words: every ask and recipient status, cancelled included (7.287.00),
 * shows its own word in its own tone.
 */
import { describe, expect, it } from 'vitest'
import { render, screen } from '@testing-library/react'
import { AskStatusBadge, RecipientStatusBadge } from './ParticipantBadges'
import type { AskStatus, RecipientStatus } from '../../api/participantsSchema'

describe('AskStatusBadge', () => {
  it.each<[AskStatus, string, string]>([
    ['queued', 'Queued', 'badge-muted'], ['sending', 'Sending', 'badge-info'], ['sent', 'Sent', 'badge-ok'],
    ['failed', 'Failed', 'badge-danger'], ['cancelled', 'Cancelled', 'badge-muted'],
  ])('shows a %s ask as "%s"', (status, word, tone) => {
    render(<AskStatusBadge status={status} />)
    expect(screen.getByText(word)).toHaveClass(tone)
  })
})

describe('RecipientStatusBadge', () => {
  it.each<[RecipientStatus, string, string]>([
    ['queued', 'Queued', 'badge-muted'], ['sent', 'Sent', 'badge-info'], ['failed', 'Failed', 'badge-danger'],
    ['skipped_unsubscribed', 'Skipped (unsubscribed)', 'badge-warn'], ['responded', 'Responded', 'badge-ok'],
    ['cancelled', 'Cancelled', 'badge-muted'],
  ])('shows a %s recipient as "%s"', (status, word, tone) => {
    render(<RecipientStatusBadge status={status} />)
    expect(screen.getByText(word)).toHaveClass(tone)
  })
})
