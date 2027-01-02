/**
 * @fileoverview Lifting a person's refusal to the engineering agents' memory (8.00.00): the form on a deployment with
 * the engineering agents only, the request it sends (the trimmed address and reason), and what it says after.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import AgentMemoryLift from './AgentMemoryLift'
import { liftAgentMemoryRefusal } from '../../api/agentMemoryLiftApi'
import { isEngineeringAvailable } from '../../runtimeConfig'

vi.mock('../../api/agentMemoryLiftApi', async (importOriginal) => ({
  ...await importOriginal<typeof import('../../api/agentMemoryLiftApi')>(),
  liftAgentMemoryRefusal: vi.fn(),
}))
vi.mock('../../runtimeConfig', async (importOriginal) => ({
  ...await importOriginal<typeof import('../../runtimeConfig')>(),
  isEngineeringAvailable: vi.fn(),
}))

const EMAIL = 'erased.person@example.com'
const REASON = 'Ticket SEC-77: the person asked to be remembered again'

function renderLift() {
  const client = new QueryClient({ defaultOptions: { mutations: { retry: false } } })
  return render(<QueryClientProvider client={client}><AgentMemoryLift /></QueryClientProvider>)
}

async function fill() {
  await userEvent.type(screen.getByLabelText('Email of the erased person'), EMAIL)
  await userEvent.type(screen.getByLabelText('Why the refusal is lifted'), ` ${REASON}  `)
}

beforeEach(() => {
  vi.mocked(liftAgentMemoryRefusal).mockReset()
  vi.mocked(isEngineeringAvailable).mockReturnValue(true)
})

describe('AgentMemoryLift', () => {
  it('is not offered without the engineering agents', () => {
    vi.mocked(isEngineeringAvailable).mockReturnValue(false)
    renderLift()
    expect(screen.queryByRole('button', { name: 'Lift the refusal' })).toBeNull()
  })

  it('sends the address and the trimmed reason, and says the refusal is lifted', async () => {
    vi.mocked(liftAgentMemoryRefusal).mockResolvedValue({
      tombstone_at: '2026-01-04T09:03:00Z', lifted_at: '2026-12-27T10:00:00Z', reason: REASON })
    renderLift()
    const submit = screen.getByRole('button', { name: 'Lift the refusal' })
    expect(submit).toBeDisabled()
    await fill()
    await userEvent.click(submit)

    expect(liftAgentMemoryRefusal).toHaveBeenCalledWith(EMAIL, REASON)
    expect(await screen.findByRole('status')).toHaveTextContent('Refusal lifted.')
    expect(screen.getByLabelText('Email of the erased person')).toHaveValue('')
  })

  it("shows the server's reason when the lift is refused", async () => {
    vi.mocked(liftAgentMemoryRefusal).mockRejectedValue(new Error("This person's refusal is lifted already"))
    renderLift()
    await fill()
    await userEvent.click(screen.getByRole('button', { name: 'Lift the refusal' }))

    expect(await screen.findByRole('alert')).toHaveTextContent("Not lifted. This person's refusal is lifted already")
  })
})
