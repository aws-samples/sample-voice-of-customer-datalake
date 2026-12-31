/**
 * @fileoverview /company → Design system: an uploaded screenshot or HTML page is read once its file lands.
 *
 * 8.00.00 live run: an uploaded screenshot stayed "Reading…" for minutes, because the form PUT the file and stopped;
 * nothing started its read until `…/refresh` was called by hand, and the row offered no "Fetch again" for an upload.
 * The form now makes the upload-complete call after the PUT (after a failed PUT too, so the API marks the reference
 * failed with its reason), and a read or failed upload offers "Fetch again".
 */
import { afterEach, describe, expect, it, vi } from 'vitest'
import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { designCalls, registerDesignSectionHooks, renderDesignSection } from '@test/designSectionHarness'
import { ApiError } from '../../lib/errors'
import type { RouteHandler } from '@test/fetchApiRoutes'

vi.mock('../../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))
vi.mock('../../store/authStore', async (importOriginal) =>
  (await import('@test/fetchApiRoutes')).authStoreWithOriginal(importOriginal))

const NEW_SHOT = { id: 'ref_new', kind: 'screenshot', title: 'Home', s3_key: 'company-context/design/ref_new.png', status: 'pending' }
const CREATED = { reference: NEW_SHOT, upload: { url: 'https://bucket.example/put', method: 'PUT', headers: { 'Content-Type': 'image/png' } } }
const REFRESH = 'POST /settings/design-system/references/ref_new/refresh'

function renderSection(references: unknown[], routes: Record<string, RouteHandler> = {}) {
  renderDesignSection({
    'GET /settings/design-system': () => ({
      tokens: { colors: [], typography: [], spacing: [], radius: [] }, guidelines: '', references,
      integrations: { figma: false, github: false },
    }),
    ...routes,
  })
}

/** The presigned PUT's answer (it goes to S3 with `fetch`, not through `fetchApi`). */
function stubUpload(status: number) {
  const put = vi.fn(() => Promise.resolve(new Response(null, { status })))
  vi.stubGlobal('fetch', put)
  return put
}

async function addScreenshot() {
  await userEvent.selectOptions(await screen.findByRole('combobox', { name: 'Reference type' }), 'screenshot')
  await userEvent.type(screen.getByRole('textbox', { name: 'Title' }), 'Home')
  await userEvent.upload(screen.getByLabelText('File'), new File(['png'], 'home.png', { type: 'image/png' }))
  await userEvent.click(screen.getByRole('button', { name: 'Add reference' }))
}

registerDesignSectionHooks()
afterEach(() => { vi.unstubAllGlobals() })

describe('an uploaded reference', () => {
  it('starts its read once the PUT lands (the upload-complete call)', async () => {
    const put = stubUpload(200)
    renderSection([], { 'POST /settings/design-system/references': () => CREATED, [REFRESH]: () => ({ reference: NEW_SHOT }) })

    await addScreenshot()

    await waitFor(() => expect(designCalls(REFRESH)).toHaveLength(1))
    expect(put).toHaveBeenCalledWith('https://bucket.example/put', expect.objectContaining({ method: 'PUT' }))
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })

  it('makes the upload-complete call again when it never got an answer, so the row is not left pending (frontend-18)', async () => {
    stubUpload(200)
    const refresh = vi.fn()
      .mockImplementationOnce(() => { throw new TypeError('Failed to fetch') })
      .mockImplementation(() => ({ reference: NEW_SHOT }))
    renderSection([], { 'POST /settings/design-system/references': () => CREATED, [REFRESH]: refresh })

    await addScreenshot()

    await waitFor(() => expect(refresh).toHaveBeenCalledTimes(2))
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })

  it('after a failed PUT still makes the call, so the API marks it failed, and says the upload failed', async () => {
    stubUpload(403)
    const refresh = vi.fn(() => { throw new ApiError(409, 'The file did not arrive; add the reference again') })
    renderSection([], { 'POST /settings/design-system/references': () => CREATED, [REFRESH]: refresh })

    await addScreenshot()

    expect(await screen.findByRole('alert')).toHaveTextContent('Could not add the reference. Try again.')
    expect(refresh).toHaveBeenCalledTimes(1)
    await waitFor(() => expect(designCalls('GET /settings/design-system').length).toBeGreaterThan(1))
  })

  it.each([['failed', 'error'], ['read', 'ready']])('offers Fetch again once %s', async (_label, status) => {
    const refresh = vi.fn(() => ({ reference: { ...NEW_SHOT, status: 'pending' } }))
    renderSection([{ ...NEW_SHOT, status, error: 'The file did not arrive; add the reference again' }], { [REFRESH]: refresh })

    await openRowMenu()
    await userEvent.click(screen.getByRole('menuitem', { name: 'Fetch again' }))

    await waitFor(() => expect(refresh).toHaveBeenCalledTimes(1))
  })

  it('offers no Fetch again while it is being read', async () => {
    renderSection([NEW_SHOT])

    await openRowMenu()

    expect(screen.queryByRole('menuitem', { name: 'Fetch again' })).not.toBeInTheDocument()
  })
})

/** Open the "Home" reference row's ⋯ menu (Fetch again and Archive live there). */
async function openRowMenu() {
  const row = (await screen.findByText('Home')).closest('li')
  await userEvent.click(within(row ?? document.body).getByRole('button', { name: 'More actions for Home' }))
}
