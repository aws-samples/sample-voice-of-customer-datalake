/**
 * @fileoverview Agents → Skills → a connection → Benchmark cases (BenchmarkCases.tsx, BenchmarkCaseForm.tsx): the
 * connection's own cases with their kind, version and last change, the live count against the bound, the empty and
 * failed reads; Retire on a live case only, on the version the screen showed; Add or replace a case checked before it
 * is sent, a new id at version 0 and a known one on its shown version, the server's refusals said.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { renderWithQueryClient } from '@test/query-client'
import { fetchApi, resetFetchApi, routeFetchApi, sentFetchApiBody } from '@test/fetchApiRoutes'
import { ApiError } from '../../lib/errors'
import type { RouteHandler } from '@test/fetchApiRoutes'
import { at } from '@test/defined'

vi.mock('../../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))

const { BenchmarkCases } = await import('./BenchmarkCases')

const CASES = '/agents/engineering/connections/storefront/benchmark-cases'
const LIST = `GET ${CASES}`
const LIVE = { id: 'cart-total-bug', version: 2, kind: 'bug', title: 'A cart of one item totals zero', retired: false, by: 'admin-demo', at: '2026-11-20T09:00:00Z' }
const RETIRED = { id: 'coupon-review', version: 2, kind: 'review', title: 'A coupon applied twice is not flagged', retired: true, by: 'admin-demo', at: '2026-11-10T09:00:00Z' }
const RECORD = { schema: 'voc-bench/1', kind: 'bug', title: 'Tax is rounded per line', task: 'Fix it.', fixture: 'repo', check: {} }
const FILES = { 'tax.py': 'def tax(lines):\n    return 0\n' }
const CASE_JSON = JSON.stringify({ record: RECORD, files: FILES })

const listed = (cases: readonly object[]) => () => ({ connection: 'storefront', cases, max_live: 10 })

function renderCases(routes: Record<string, RouteHandler>) {
  routeFetchApi({ [LIST]: listed([LIVE, RETIRED]), ...routes })
  return renderWithQueryClient(<BenchmarkCases connection="storefront" />)
}

/** The open sheet closed (a saved change closes it once the list is read again). */
const closed = () => waitFor(() => { expect(screen.queryByRole('dialog')).not.toBeInTheDocument() })

const listReads = () => fetchApi.mock.calls.filter(([path, options]) => path === CASES && (options?.method ?? 'GET') === 'GET').length

async function openForm(id: string, text: string) {
  await userEvent.click(await screen.findByRole('button', { name: 'Add or replace a case' }))
  const dialog = await screen.findByRole('dialog', { name: 'Add or replace a benchmark case' })
  await userEvent.type(within(dialog).getByLabelText('Case id'), id)
  await userEvent.click(within(dialog).getByLabelText('The case (JSON)'))
  await userEvent.paste(text)
  return dialog
}

beforeEach(() => { resetFetchApi() })

/** The listed table's body rows: the live case first, then the retired one. */
async function listedRows() {
  renderCases({})
  const table = await screen.findByRole('table', { name: 'Benchmark cases' })
  const rows = within(table).getAllByRole('row')
  return { live: at(rows, 1), retired: at(rows, 2) }
}

describe('Benchmark cases: the list', () => {
  it('lists a live case with its id and title', async () => {
    const { live } = await listedRows()
    expect(live).toHaveTextContent('cart-total-bug')
    expect(live).toHaveTextContent('A cart of one item totals zero')
  })

  it('lists a live case with its kind, its version and who changed it last', async () => {
    const { live } = await listedRows()
    expect(live).toHaveTextContent('Bug')
    expect(live).toHaveTextContent('Version 2')
    expect(live).toHaveTextContent('admin-demo')
  })

  it('lists a retired case as Retired, with its kind', async () => {
    const { retired } = await listedRows()
    expect(within(retired).getByText('Retired')).toHaveClass('badge')
    expect(retired).toHaveTextContent('Review')
  })

  it('counts the live cases against the connection\'s bound', async () => {
    renderCases({})
    expect(await screen.findByText('1 of 10 in use')).toBeInTheDocument()
  })

  it('offers Retire on a live case only', async () => {
    renderCases({})
    await screen.findByRole('table', { name: 'Benchmark cases' })
    expect(screen.getByRole('button', { name: 'Retire the case cart-total-bug' })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Retire the case coupon-review' })).not.toBeInTheDocument()
  })

  it('says a connection with no cases of its own is measured on the shipped cases only', async () => {
    renderCases({ [LIST]: listed([]) })
    expect(await screen.findByText(/has no benchmark cases of its own/)).toBeInTheDocument()
    expect(screen.queryByRole('table')).not.toBeInTheDocument()
  })

  it('says a failed read failed, never that there are no cases, and offers a retry', async () => {
    routeFetchApi({}, { missStatus: 500 })
    renderWithQueryClient(<BenchmarkCases connection="storefront" />)
    expect(await screen.findByRole('alert')).toHaveTextContent('The benchmark cases could not be loaded. Try again in a moment.')
    expect(screen.getByRole('button', { name: /Try again|Retry/ })).toBeInTheDocument()
    expect(screen.queryByText(/has no benchmark cases of its own/)).not.toBeInTheDocument()
  })
})

describe('Benchmark cases: Retire', () => {
  it('retires the case on the version it showed, with the reason, then reads the list again and closes', async () => {
    renderCases({ [`PUT ${CASES}/cart-total-bug`]: () => ({ connection: 'storefront', case: { ...LIVE, version: 3, retired: true } }) })
    await userEvent.click(await screen.findByRole('button', { name: 'Retire the case cart-total-bug' }))
    const dialog = await screen.findByRole('dialog', { name: 'Retire the case cart-total-bug?' })
    await userEvent.type(within(dialog).getByLabelText('Reason (optional)'), 'The cart was rewritten.')
    await userEvent.click(within(dialog).getByRole('button', { name: 'Retire the case' }))
    await closed()
    expect(sentFetchApiBody(`${CASES}/cart-total-bug`, 'PUT')).toStrictEqual({ expected_version: 2, retired: true, reason: 'The cart was rewritten.' })
    expect(listReads()).toBe(2)
  })

  it('says the case moved on a 409 and keeps Retire off until it is opened again', async () => {
    renderCases({ [`PUT ${CASES}/cart-total-bug`]: () => { throw new ApiError(409, 'the case changed since you opened it: read it again') } })
    await userEvent.click(await screen.findByRole('button', { name: 'Retire the case cart-total-bug' }))
    const dialog = await screen.findByRole('dialog', { name: 'Retire the case cart-total-bug?' })
    await userEvent.click(within(dialog).getByRole('button', { name: 'Retire the case' }))
    expect(await within(dialog).findByRole('alert')).toHaveTextContent(/It changed since you opened it/)
    expect(within(dialog).getByRole('button', { name: 'Retire the case' })).toBeDisabled()
  })
})

describe('Benchmark cases: Add or replace a case', () => {
  it('saves a new id at version 0, its record under that id', async () => {
    renderCases({ [`PUT ${CASES}/tax-round-bug`]: () => ({ connection: 'storefront', case: { ...LIVE, id: 'tax-round-bug', version: 1 } }) })
    const dialog = await openForm('tax-round-bug', CASE_JSON)
    await userEvent.click(within(dialog).getByRole('button', { name: 'Save the case' }))
    await closed()
    expect(sentFetchApiBody(`${CASES}/tax-round-bug`, 'PUT')).toStrictEqual({
      expected_version: 0, case: { record: { ...RECORD, id: 'tax-round-bug' }, files: FILES }, reason: '',
    })
  })

  it('saves an id the connection has on the version it showed, a retired one too', async () => {
    renderCases({ [`PUT ${CASES}/coupon-review`]: () => ({ connection: 'storefront', case: { ...RETIRED, version: 3, retired: false } }) })
    const dialog = await openForm('coupon-review', CASE_JSON)
    await userEvent.click(within(dialog).getByRole('button', { name: 'Save the case' }))
    await closed()
    expect(sentFetchApiBody(`${CASES}/coupon-review`, 'PUT')).toMatchObject({ expected_version: 2 })
  })

  it.each([
    ['an id off its shape', 'Tax_Bug', CASE_JSON, 'A case id is lower-case letters'],
    ['text that is not JSON', 'tax-round-bug', '{"record": ', 'The case is not valid JSON.'],
    ['JSON of another shape', 'tax-round-bug', JSON.stringify({ record: RECORD }), 'The case is an object with "record"'],
  ])('says what is wrong with %s and sends nothing', async (_what, id, text, said) => {
    renderCases({})
    const dialog = await openForm(id, text)
    await userEvent.click(within(dialog).getByRole('button', { name: 'Save the case' }))
    expect(within(dialog).getByRole('alert')).toHaveTextContent(said)
    expect(fetchApi.mock.calls.some(([, options]) => options?.method === 'PUT')).toBe(false)
  })

  it('says the server\'s refusal in its words and stays open', async () => {
    const why = 'the case does not load: a case\'s kind is one of bug, feature, review'
    renderCases({ [`PUT ${CASES}/tax-round-bug`]: () => { throw new ApiError(400, why) } })
    const dialog = await openForm('tax-round-bug', CASE_JSON)
    await userEvent.click(within(dialog).getByRole('button', { name: 'Save the case' }))
    expect(await within(dialog).findByRole('alert')).toHaveTextContent(`The action was refused: ${why}`)
    expect(screen.getByRole('dialog', { name: 'Add or replace a benchmark case' })).toBeInTheDocument()
  })
})
