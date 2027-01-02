/**
 * @fileoverview A participants read that failed reads as what it is (the owner's privacy fix, 12-02): a refusal (the
 * engagement API's 403) says who can read participants and offers no retry; any
 * other failure is a load that failed, with a retry. From the body the engagement API really sends
 * (`{success: false, error}`), through `apiErrorFor`, the transport every fetch goes through.
 */
import { describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import { apiErrorFor } from '../../api/client'
import ParticipantsReadFailed from './ParticipantsReadFailed'
import participantsEn from '../../../public/locales/en/participants.json'

const refusal = (status: number) => apiErrorFor(new Response(
  JSON.stringify({ success: false, error: 'Participants belong to the whole deployment.' }),
  { status, headers: { 'Content-Type': 'application/json' } }))

describe('ParticipantsReadFailed', () => {
  it('says a refused read is the administrators, with no retry', async () => {
    render(<ParticipantsReadFailed error={await refusal(403)} onRetry={vi.fn()} retrying={false} message="Lists failed" />)
    expect(screen.getByRole('alert')).toHaveTextContent(participantsEn.errors.adminOnly)
    expect(screen.queryByRole('button')).toBeNull()
    expect(screen.queryByText('Lists failed')).toBeNull()
  })

  it('offers a retry for any other failure', async () => {
    const onRetry = vi.fn()
    render(<ParticipantsReadFailed error={await refusal(500)} onRetry={onRetry} retrying={false} message="Lists failed" />)
    expect(screen.getByRole('alert')).toHaveTextContent('Lists failed')
    screen.getByRole('button').click()
    expect(onRetry).toHaveBeenCalledExactlyOnceWith()
  })
})
