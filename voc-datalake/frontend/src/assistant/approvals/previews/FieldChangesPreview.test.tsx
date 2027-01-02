/**
 * @fileoverview The before → after cards of `update_persona` and `update_product_context`: each changed field
 * shows its current and proposed value, an unchanged one says so, a field left out is not shown, and while the
 * current record loads (or when it cannot be read) the card says so and shows the proposed values only.
 */
import { render, screen } from '@testing-library/react'
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { renderWithQueryClient } from '../../../test/query-client'
import { FieldChanges, PersonaChangesPreview, ProductContextPreview } from './FieldChangesPreview'

const getProject = vi.hoisted(() => vi.fn())
const getProductContext = vi.hoisted(() => vi.fn())
vi.mock('../../../api/projectsApi', () => ({ projectsApi: { getProject, getProductContext } }))

const LOADING = 'Loading the current version…'
const UNAVAILABLE = "The current values couldn't be loaded; only the proposed values are shown."

beforeEach(() => {
  getProject.mockReset()
  getProductContext.mockReset()
})

describe('FieldChanges', () => {
  it('shows a changed field before and after, and marks an unchanged one', () => {
    render(<FieldChanges updates={{ tagline: 'Flies weekly', name: 'Frequent flyer', notes: undefined }} current={{ tagline: 'Flies monthly', name: 'Frequent flyer' }} isLoading={false} />)

    expect(screen.getByText('Tagline')).toBeInTheDocument()
    expect(screen.getByText('Flies monthly')).toBeInTheDocument()
    expect(screen.getByText('Name · unchanged')).toBeInTheDocument()
    expect(screen.queryByText('Notes')).not.toBeInTheDocument()
  })

  it('says it is loading and shows no current column meanwhile', () => {
    render(<FieldChanges updates={{ tagline: 'Flies weekly' }} current={undefined} isLoading />)

    expect(screen.getByText(LOADING)).toBeInTheDocument()
    expect(screen.queryByText(UNAVAILABLE)).not.toBeInTheDocument()
    expect(screen.queryByText('Current')).not.toBeInTheDocument()
  })

  it('warns when the current values could not be read, and shows the proposal alone', () => {
    render(<FieldChanges updates={{ tagline: 'Flies weekly' }} current={undefined} isLoading={false} />)

    expect(screen.getByText(UNAVAILABLE)).toBeInTheDocument()
    expect(screen.getByText('Proposed')).toBeInTheDocument()
    expect(screen.getByText('Flies weekly')).toBeInTheDocument()
  })
})

describe('PersonaChangesPreview', () => {
  function showPersona(personas: readonly Record<string, unknown>[]): void {
    getProject.mockResolvedValue({ project: { project_id: 'proj_1' }, documents: [], personas })
    renderWithQueryClient(<PersonaChangesPreview args={{ project_id: 'proj_1', persona_id: 'p_1', updates: { tagline: 'Flies weekly' } }} />)
  }

  it('names the persona and compares with its stored values', async () => {
    showPersona([{ persona_id: 'p_1', name: 'Frequent flyer', tagline: 'Flies monthly' }])

    expect(await screen.findByText('Frequent flyer')).toBeInTheDocument()
    expect(screen.getByText('Flies monthly')).toBeInTheDocument()
    expect(getProject).toHaveBeenCalledWith('proj_1')
  })

  it('falls back to the persona id and warns when the project has no such persona', async () => {
    showPersona([])

    expect(await screen.findByText(UNAVAILABLE)).toBeInTheDocument()
    expect(screen.getByText('p_1')).toBeInTheDocument()
  })
})

describe('ProductContextPreview', () => {
  function showContext(context: unknown): void {
    getProductContext.mockResolvedValue({ context })
    renderWithQueryClient(<ProductContextPreview args={{ project_id: 'proj_1', updates: { product_name: 'Example Air app' } }} />)
  }

  it('compares with the stored product description', async () => {
    showContext({ product_name: 'Example Air web' })

    expect(await screen.findByText('Example Air web')).toBeInTheDocument()
    expect(screen.getByText('Example Air app')).toBeInTheDocument()
    expect(getProductContext).toHaveBeenCalledWith('proj_1')
  })

  it('warns when the stored description is not a record', async () => {
    showContext('none')

    expect(await screen.findByText(UNAVAILABLE)).toBeInTheDocument()
  })
})
