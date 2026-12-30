/**
 * (8.00.00, FX5) A running erasure is named where people meet it: above the person erasure form while the list holds
 * a live job ("An erasure is running (started <time>, <stage>)"), and in place of the generic error when the server
 * refuses a start because one runs (its 409's `running_job`).
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { renderWithQueryClient } from '@test/query-client'
import { supportProfile } from '@test/dimensionFixtures'

vi.mock('../../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))
import { resetFetchApi, routeFetchApi } from '@test/fetchApiRoutes'
import ErasurePanel from './ErasurePanel'
import { normalizeSourceProfiles } from '../../api/sourceProfilesApi'
import { ApiError } from '../../lib/errors'

const PROFILES = normalizeSourceProfiles({ sources: [supportProfile] })
const RUNNING_ERROR = 'An erasure is already running in this workspace; wait for it to finish'
const base = {
  job_id: 'er_00000000abcd', field: 'author', value_hash: 'f'.repeat(64), deleted_items: 0, deleted_objects: 0,
  started_by: 'admin', created_at: '2026-12-30T09:40:00Z',
}
const done = { ...base, job_id: 'er_00000000dddd', status: 'completed', finished_at: '2026-12-30T09:41:00Z' }

/** The list, and the workspaces a start reads again before it sends (erasureScope.ts `readMoveAgain`): none moved. */
const BEFORE_THE_MOVE = {
  'GET /settings/erasure': () => ({ jobs: [done], sources: [] }),
  'GET /me/workspaces': () => ({ workspaces: [] }),
}

const panel = () => screen.findByRole('region', { name: "Erase one person's feedback" })

/** The panel drawn over `routes` (the list and the workspaces by default, `BEFORE_THE_MOVE`). */
function drawn(routes: Parameters<typeof routeFetchApi>[0] = BEFORE_THE_MOVE) {
  routeFetchApi(routes)
  renderWithQueryClient(<ErasurePanel profiles={PROFILES} />)
  return panel()
}

const listing = (jobs: readonly unknown[]) => drawn({ ...BEFORE_THE_MOVE, 'GET /settings/erasure': () => ({ jobs, sources: [] }) })

async function startAuthorErasure(region: HTMLElement) {
  const user = userEvent.setup()
  await user.type(within(region).getByLabelText('Value'), 'Jane Doe')
  await user.type(within(region).getByLabelText('Legal basis'), 'GDPR art. 17 request #789')
  await user.click(within(region).getByRole('button', { name: 'Erase' }))
  await user.click(within(await screen.findByRole('dialog')).getByRole('button', { name: 'Erase' }))
}

beforeEach(() => {
  resetFetchApi()
})

describe('ErasurePanel: the running erasure', () => {
  it('shows a banner with its start and stage while the list holds a live job', async () => {
    const region = await listing([{ ...base, status: 'running', phase: 'items', started_at: '2026-12-30T09:40:09Z' }, done])
    const banner = await within(region).findByText(/^An erasure is running \(started .+, erasing reviews\)$/)
    expect(banner).toHaveAttribute('role', 'status')
  })

  it('says the exports phase waits for a running export to end, and until when', async () => {
    const region = await listing([{ ...base, status: 'running', phase: 'exports', started_at: '2026-12-30T09:40:09Z',
      waiting_until: '2026-12-30T09:56:09Z' }])
    expect(await within(region).findByText(/waiting until .+ for an export to end\)$/)).toBeInTheDocument()
  })

  it('calls a queued job starting', async () => {
    const region = await listing([{ ...base, status: 'queued' }])
    expect(await within(region).findByText(/^An erasure is running \(started .+, starting\)$/)).toBeInTheDocument()
  })

  it('shows no banner when every job has ended', async () => {
    const region = await listing([done])
    // The ended job's row (its hash's first 12 characters) is drawn: the list was read.
    expect(await within(region).findByText('f'.repeat(12))).toBeInTheDocument()
    expect(within(region).queryByText(/An erasure is running/)).not.toBeInTheDocument()
  })

  it('on a 409 that names the running erasure, says that instead of the generic error', async () => {
    const region = await drawn({
      ...BEFORE_THE_MOVE,
      'POST /settings/erasure': () => {
        throw new ApiError(409, RUNNING_ERROR, undefined, undefined, undefined, undefined,
          { job_id: 'er_00000000abcd', started_at: '2026-12-30T09:40:09Z', phase: 'exports' })
      },
    })
    await startAuthorErasure(region)
    const alert = await within(region).findByRole('alert')
    expect(alert).toHaveTextContent(/^An erasure is running \(started .+, clearing exports\)$/)
    expect(within(region).queryByText(/The erasure was not started/)).not.toBeInTheDocument()
  })

  it('keeps the generic error for a 409 that names no erasure (an older server)', async () => {
    const region = await drawn({
      ...BEFORE_THE_MOVE,
      'POST /settings/erasure': () => { throw new ApiError(409, RUNNING_ERROR) },
    })
    await startAuthorErasure(region)
    expect(await within(region).findByRole('alert')).toHaveTextContent(`The erasure was not started: ${RUNNING_ERROR}`)
  })
})
