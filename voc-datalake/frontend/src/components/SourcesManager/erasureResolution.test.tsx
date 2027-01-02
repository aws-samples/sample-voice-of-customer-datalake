/**
 * @fileoverview An erasure job's participants part resolved by an admin (8.00.00): the control on a completed job
 * the worker could not finish, the request it sends in the job's own scope, what a resolved job shows, and that a
 * resolved job asks for no participants rerun (erasureOutcome.ts).
 */
import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { ParticipantsResolution } from './erasureResolution'
import { participantsResolvable } from './participantsResolvable'
import { jobReport } from './erasureOutcome'
import { normalizeErasureJob } from '../../api/sourceProfilesApi'
import { resolveErasureParticipants } from '../../api/erasureResolutionApi'

vi.mock('../../api/erasureResolutionApi', async (importOriginal) => ({
  ...await importOriginal<typeof import('../../api/erasureResolutionApi')>(),
  resolveErasureParticipants: vi.fn(),
}))

const REASON = 'Ticket SEC-42: the operator mended the kept row'

function jobWith(extra: Record<string, unknown>) {
  const job = normalizeErasureJob({ job: { job_id: 'er_00000000beef', status: 'completed', field: 'email',
    value_hash: 'abc', participants_walked: true, participants_complete: false, participants_not_erased: 1, ...extra } })
  if (job === null) throw new Error('fixture job did not normalize')
  return job
}

function renderResolution(extra: Record<string, unknown> = {}) {
  const client = new QueryClient({ defaultOptions: { mutations: { retry: false } } })
  return render(<QueryClientProvider client={client}><ParticipantsResolution job={jobWith(extra)} /></QueryClientProvider>)
}

beforeEach(() => {
  vi.mocked(resolveErasureParticipants).mockReset()
})

describe('ParticipantsResolution', () => {
  it('lets an admin resolve a completed job the worker could not finish, in the deployment\'s scope', async () => {
    vi.mocked(resolveErasureParticipants).mockResolvedValue({ by: 'sub-admin', at: '2026-12-26T10:00:00Z', reason: REASON })
    renderResolution()

    await userEvent.click(screen.getByRole('button', { name: 'Resolve with a reason' }))
    const submit = screen.getByRole('button', { name: 'Mark as resolved' })
    expect(submit).toBeDisabled()
    await userEvent.type(screen.getByLabelText('Why this participants part is resolved'), `  ${REASON} `)
    await userEvent.click(submit)

    expect(resolveErasureParticipants).toHaveBeenCalledWith('er_00000000beef', REASON, 'deployment')
  })

  it("sends a workspace's job in that workspace", async () => {
    vi.mocked(resolveErasureParticipants).mockResolvedValue({ by: 'sub-admin', at: '2026-12-26T10:00:00Z', reason: REASON })
    renderResolution({ workspace_id: 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8' })

    await userEvent.click(screen.getByRole('button', { name: 'Resolve with a reason' }))
    await userEvent.type(screen.getByLabelText('Why this participants part is resolved'), REASON)
    await userEvent.click(screen.getByRole('button', { name: 'Mark as resolved' }))

    expect(resolveErasureParticipants).toHaveBeenCalledWith('er_00000000beef', REASON,
      { workspaceId: 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8' })
  })

  it('says why the server refused, and keeps the form', async () => {
    vi.mocked(resolveErasureParticipants).mockRejectedValue(new Error('reason must not contain personal data'))
    renderResolution()

    await userEvent.click(screen.getByRole('button', { name: 'Resolve with a reason' }))
    await userEvent.type(screen.getByLabelText('Why this participants part is resolved'), 'x')
    await userEvent.click(screen.getByRole('button', { name: 'Mark as resolved' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('Not resolved. reason must not contain personal data')
    expect(screen.getByRole('button', { name: 'Mark as resolved' })).toBeInTheDocument()
  })

  it('shows who resolved a job, when and why, and offers no control', () => {
    renderResolution({ participants_resolution: { by: 'sub-admin', at: '2026-12-26T10:00:00Z', reason: REASON } })

    expect(screen.getByText(`Participants part resolved by an admin on 2026-12-26T10:00:00Z: ${REASON}`)).toBeInTheDocument()
    expect(screen.queryByRole('button')).not.toBeInTheDocument()
  })

  it.each([
    ['a complete participants part', { participants_complete: true }],
    ['a running job', { status: 'running' }],
    ['a job that walked no participants', { participants_complete: undefined, field: 'author' }],
  ])('offers nothing for %s', (_case, extra) => {
    const { container } = renderResolution(extra)
    expect(container).toBeEmptyDOMElement()
    expect(participantsResolvable(jobWith(extra))).toBe(false)
  })
})

describe('a resolved job in the outcome rules', () => {
  it('asks for no participants rerun once resolved', () => {
    const open = jobReport(jobWith({}))
    const resolved = jobReport(jobWith({ participants_resolution: { by: 's', at: 't', reason: REASON } }))

    expect(open.steps.map((step) => step.kind)).toContain('participants')
    expect(resolved.steps.map((step) => step.kind)).not.toContain('participants')
  })

  it('reads a malformed resolution as none, never as resolved', () => {
    const job = jobWith({ participants_resolution: { by: 7 } })
    expect(job.participants_resolution).toBeUndefined()
    expect(participantsResolvable(job)).toBe(true)
  })
})
