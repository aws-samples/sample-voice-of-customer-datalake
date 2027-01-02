/**
 * @fileoverview The Company sections' shared wiring: a section shows its loading or failed state (Retry refetches)
 * until its query has data, then its body; the draft-backed save row is enabled only while the draft is dirty and
 * valid, offers Discard only then, and says whether the last save landed or failed.
 */
import { describe, it, expect, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import type { Mock } from 'vitest'
import { DraftSaveRow, LoadedSection } from './SectionParts'

interface TestQuery {
  data: string | undefined
  isLoading: boolean
  isError: boolean
  refetch: Mock<() => Promise<unknown>>
}

function sectionQuery(fields: Partial<Omit<TestQuery, 'refetch'>> = {}): TestQuery {
  return { data: undefined, isLoading: false, isError: false, refetch: vi.fn<() => Promise<unknown>>(() => Promise.resolve()), ...fields }
}

function renderSection(query: TestQuery) {
  render(<LoadedSection query={query}>{(data) => <p>Body: {data}</p>}</LoadedSection>)
}

interface SaveState { isPending: boolean; isSuccess: boolean; isError: boolean }

const IDLE: SaveState = { isPending: false, isSuccess: false, isError: false }

function renderSaveRow(props: Partial<{ save: SaveState; dirty: boolean; invalid: boolean; failedLabel: string }> = {}) {
  const onSave = vi.fn<() => void>()
  const onDiscard = vi.fn<() => void>()
  render(<DraftSaveRow save={IDLE} dirty={false} onSave={onSave} onDiscard={onDiscard} {...props} />)
  return { onSave, onDiscard }
}

const saveButton = () => screen.getByRole('button', { name: 'Save Changes' })

describe('LoadedSection', () => {
  it('shows the loading line and no body while the query loads', () => {
    renderSection(sectionQuery({ isLoading: true }))
    expect(screen.getByText('Loading…')).toBeInTheDocument()
    expect(screen.queryByText(/Body:/)).not.toBeInTheDocument()
  })

  it('says the section failed to load, and Retry refetches it', async () => {
    const query = sectionQuery({ isError: true })
    renderSection(query)
    expect(screen.getByRole('alert')).toHaveTextContent('Could not load this section.')
    await userEvent.setup().click(screen.getByRole('button', { name: 'Retry' }))
    expect(query.refetch).toHaveBeenCalledWith()
  })

  it("renders the body from the query's data once it has loaded", () => {
    renderSection(sectionQuery({ data: 'Example Air' }))
    expect(screen.getByText('Body: Example Air')).toBeInTheDocument()
    expect(screen.queryByText('Loading…')).not.toBeInTheDocument()
  })
})

describe('DraftSaveRow', () => {
  it('disables Save and offers no Discard while the draft is clean', () => {
    renderSaveRow()
    expect(saveButton()).toBeDisabled()
    expect(screen.queryByRole('button', { name: 'Discard changes' })).not.toBeInTheDocument()
  })

  it('saves and discards a dirty draft', async () => {
    const user = userEvent.setup()
    const { onSave, onDiscard } = renderSaveRow({ dirty: true })
    await user.click(saveButton())
    await user.click(screen.getByRole('button', { name: 'Discard changes' }))
    expect([onSave.mock.calls.length, onDiscard.mock.calls.length]).toStrictEqual([1, 1])
  })

  it('keeps Save disabled for a dirty draft that is not valid', () => {
    renderSaveRow({ dirty: true, invalid: true })
    expect(saveButton()).toBeDisabled()
  })

  it('says Saved once the save landed and the draft is gone', () => {
    renderSaveRow({ save: { ...IDLE, isSuccess: true } })
    expect(screen.getByRole('status')).toHaveTextContent('Saved!')
  })

  it.each([
    ['a failed request', { save: { ...IDLE, isError: true } }, 'Could not save. Try again.'],
    ['a refusal the section names', { dirty: true, failedLabel: 'The name is too long.' }, 'The name is too long.'],
  ])('says what failed after %s', (_case, props, message) => {
    renderSaveRow(props)
    expect(screen.getByRole('alert')).toHaveTextContent(message)
  })

  it('shows Saving… and blocks both buttons while the save is pending', () => {
    renderSaveRow({ dirty: true, save: { ...IDLE, isPending: true } })
    expect(screen.getByRole('button', { name: 'Saving...' })).toBeDisabled()
    expect(screen.getByRole('button', { name: 'Discard changes' })).toBeDisabled()
  })
})
