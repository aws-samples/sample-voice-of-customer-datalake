/**
 * The import dialogs' policy note names the source whose personal-data policy the reviews take (7.614.00): the CSV
 * upload's chosen source by its profile's label, else Manual import, the source every JSON upload and paste goes in
 * under.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { screen } from '@testing-library/react'
import { renderWithQueryClient } from '@test/query-client'
import { sourcesWire } from '@test/dimensionFixtures'
import { importPolicyNote } from '@test/importPolicyNote'

vi.mock('../../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))
import { resetFetchApi, routeFetchApi } from '@test/fetchApiRoutes'
import ImportPolicyNote from './ImportPolicyNote'

beforeEach(() => {
  resetFetchApi()
  routeFetchApi({ 'GET /settings/sources': () => sourcesWire })
})

describe('ImportPolicyNote', () => {
  it('names Manual import by default (a JSON upload, a paste)', () => {
    renderWithQueryClient(<ImportPolicyNote />)
    expect(screen.getByText(importPolicyNote())).toBeInTheDocument()
  })

  it('names the chosen source by its profile\'s label once the profiles are read', async () => {
    renderWithQueryClient(<ImportPolicyNote source="sales_csv" />)
    expect(await screen.findByText(importPolicyNote('Sales CSV'))).toBeInTheDocument()
  })
})
