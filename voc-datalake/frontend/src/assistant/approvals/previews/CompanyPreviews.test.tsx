/**
 * @fileoverview The company-pack approval cards: the company vision, a person's own objectives and the design
 * system's guidelines each show the stored value beside the proposed one, read from their own preview query.
 */
import { screen } from '@testing-library/react'
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { renderWithQueryClient } from '../../../test/query-client'
import { CompanyContextPreview, DesignSystemPreview, MyContextPreview } from './CompanyPreviews'

const readers = vi.hoisted(() => ({
  readCompanyContext: vi.fn(),
  readMyContext: vi.fn(),
  readDesignSystem: vi.fn(),
}))
vi.mock('../companyExecutors', () => readers)

beforeEach(() => {
  readers.readCompanyContext.mockReset()
  readers.readMyContext.mockReset()
  readers.readDesignSystem.mockReset()
})

describe('the company cards', () => {
  it.each([
    ['the company vision', readers.readCompanyContext, { vision: 'Fly on time' }, () => <CompanyContextPreview args={{ vision: 'Fly on time, every time' }} />, 'Fly on time', 'Fly on time, every time'],
    ['the design guidelines', readers.readDesignSystem, { guidelines: 'Rounded corners' }, () => <DesignSystemPreview args={{ guidelines: 'Square corners' }} />, 'Rounded corners', 'Square corners'],
  ])('shows the stored %s beside the proposed value', async (_label, read, stored, card, before, after) => {
    read.mockResolvedValue(stored)

    renderWithQueryClient(card())

    expect(await screen.findByText(before)).toBeInTheDocument()
    expect(screen.getByText(after)).toBeInTheDocument()
  })

  it('marks a person’s objectives unchanged when the proposal repeats them', async () => {
    readers.readMyContext.mockResolvedValue({ objectives: [] })

    renderWithQueryClient(<MyContextPreview args={{ objectives: [] }} />)

    expect(await screen.findByText('Objectives · unchanged')).toBeInTheDocument()
    expect(readers.readMyContext).toHaveBeenCalledWith(expect.objectContaining({ queryKey: ['assistant', 'my-context-preview'] }))
  })
})
