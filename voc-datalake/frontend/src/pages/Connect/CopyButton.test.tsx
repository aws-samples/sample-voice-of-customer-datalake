/**
 * @fileoverview The Connect page's copy button: it hands its text and its key to the page's copy handler, and only
 * the button whose key was copied last says "Copied".
 */
import { describe, it, expect, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { CopyButton } from './CopyButton'

const ENDPOINT = 'https://api.example.com/v1/mcp/global'

describe('CopyButton', () => {
  it('hands its text and its key to the copy handler when pressed', async () => {
    const onCopy = vi.fn<(text: string, key: string) => void>()
    render(<CopyButton text={ENDPOINT} copyKey="endpoint" copiedKey={null} onCopy={onCopy} />)
    await userEvent.setup().click(screen.getByRole('button', { name: 'Copy' }))
    expect(onCopy).toHaveBeenCalledWith(ENDPOINT, 'endpoint')
  })

  it.each([
    ['endpoint', 'Copied'],
    ['skill', 'Copy'],
    [null, 'Copy'],
  ])('reads %s copied last as "%s"', (copiedKey, label) => {
    render(<CopyButton text={ENDPOINT} copyKey="endpoint" copiedKey={copiedKey} onCopy={vi.fn()} />)
    expect(screen.getByRole('button', { name: label })).toBeInTheDocument()
  })
})
