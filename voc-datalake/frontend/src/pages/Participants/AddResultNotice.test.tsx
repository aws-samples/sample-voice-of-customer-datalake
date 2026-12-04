/**
 * @fileoverview What adding people to a list did, as each caller is answered (the email probes): an administrator's
 * added / already / new counts, anyone else's how many are on the list now, never who was already there; each refused
 * address with its reason either way.
 */
import { describe, expect, it } from 'vitest'
import { render, screen } from '@testing-library/react'
import AddResultNotice from './AddResultNotice'

describe('AddResultNotice', () => {
  it('says an administrator’s added, already and new counts', () => {
    render(<AddResultNotice result={{ added: 1, already: 2, created: 1, rejected: [] }} />)
    expect(screen.getByRole('status')).toHaveTextContent('Added: 1 · already on the list: 2 · new people: 1')
  })

  it('says only how many are on the list now for anyone else, with each refused address', () => {
    render(<AddResultNotice result={{ accepted: 2, rejected: [{ email: 'x@other.example', reason: 'external_not_allowed' }] }} />)
    const notice = screen.getByRole('status')
    expect(notice).toHaveTextContent('On the list now: 2')
    expect(notice).not.toHaveTextContent('already on the list')
    expect(screen.getByText(/x@other\.example/)).toBeInTheDocument()
  })
})
