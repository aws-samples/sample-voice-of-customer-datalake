/**
 * @fileoverview What adding people to a list did, on the page (an administrator's): the added / already / new counts.
 */
import { describe, expect, it } from 'vitest'
import { render, screen } from '@testing-library/react'
import AddResultNotice from './AddResultNotice'

describe('AddResultNotice', () => {
  it('says an administrator’s added, already and new counts', () => {
    render(<AddResultNotice result={{ added: 1, already: 2, created: 1, rejected: [] }} />)
    expect(screen.getByRole('status')).toHaveTextContent('Added: 1 · already on the list: 2 · new people: 1')
  })
})
