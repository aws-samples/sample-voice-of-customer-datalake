/**
 * The assistant's create_agent, refused as the Agents page's dialog refuses it: in a workspace that still shares the
 * deployment's data (`GET /me/workspaces/current` `deployment_shared`), the automation would be the deployment's, and
 * its call carries no workspace for the server to refuse (3g3-ui-agents). Outside a workspace and in default it goes on.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { QueryClient } from '@tanstack/react-query'

const create = vi.hoisted(() => vi.fn())
vi.mock('../../api/agentsApi', async (importOriginal) => {
  const original = await importOriginal<typeof import('../../api/agentsApi')>()
  return { ...original, agentsApi: { ...original.agentsApi, create } }
})

import { currentWorkspaceKey } from '../../api/workspacesApi'
import { ACME } from '../../test/workspaceFixtures'
import { setCurrentWorkspace } from '../../workspace/currentWorkspace'
import { createAgent } from './agentExecutors'
import { safeErrorMessage } from './safeError'
import { createAgentArgs } from './agentSchemas'
import type { WriteToolExecutionContext } from '../types'

const ARGS = createAgentArgs.parse({ name: 'Scout', scope: { all: true, categories: [], subcategories: [] } })

function context(deploymentShared: boolean | null): WriteToolExecutionContext {
  const queryClient = new QueryClient()
  if (deploymentShared !== null) {
    queryClient.setQueryData(currentWorkspaceKey(ACME.id),
      { ...ACME, trial: null, playbook: null, deployment_shared: deploymentShared })
  }
  return { queryClient }
}

beforeEach(() => {
  create.mockReset()
  create.mockResolvedValue({ agent_id: 'ag_new', name: 'Scout' })
})
afterEach(() => { setCurrentWorkspace(null) })

describe('createAgent', () => {
  it('creates outside a workspace', async () => {
    await expect(createAgent(ARGS, context(null))).resolves.toMatchObject({ data: { agent_id: 'ag_new' } })
    expect(create).toHaveBeenCalledExactlyOnceWith(ARGS)
  })

  it("refuses in a workspace that still shares the deployment's data, saying why, and sends nothing", async () => {
    setCurrentWorkspace(ACME)
    const refused = await createAgent(ARGS, context(true)).then(() => null, (error: unknown) => error)
    // What the approval card and the model read (safeError.ts), not a generic failure.
    expect(safeErrorMessage(refused)).toMatch(
      /^Projects, people and agents are shared across the deployment until workspaces are switched on: do this/)
    expect(create).not.toHaveBeenCalled()
  })

  it('creates in a workspace that does not (default, or after the flip)', async () => {
    setCurrentWorkspace(ACME)
    await createAgent(ARGS, context(false))
    expect(create).toHaveBeenCalledExactlyOnceWith(ARGS)
  })
})
