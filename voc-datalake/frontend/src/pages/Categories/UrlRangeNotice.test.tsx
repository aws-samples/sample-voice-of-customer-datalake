/**
 * The date range a link opened Categories over (8.00.00, G231): said in words, as a status, with Clear to go back to
 * the header's time range.
 */
import { describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { UrlRangeNotice } from './UrlRangeNotice'

describe('UrlRangeNotice', () => {
  it('says the range the link opened, and clears it on Clear the range', async () => {
    const onClear = vi.fn()
    render(<UrlRangeNotice range={{ from: '2026-11-01', to: '2026-11-30' }} onClear={onClear} />)
    expect(screen.getByRole('status')).toHaveTextContent('Showing 2026-11-01 to 2026-11-30 (from a link)')
    await userEvent.click(screen.getByRole('button', { name: 'Clear the range' }))
    expect(onClear).toHaveBeenCalledTimes(1)
  })
})
