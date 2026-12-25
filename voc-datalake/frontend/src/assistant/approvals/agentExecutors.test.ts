/**
 * The assistant's create_agent (8.00.00, every feature per workspace): as the Agents page's dialog, it creates the
 * automation in the scope its call names (the current workspace's, or the deployment's outside one), never refused
 * in the web app for a workspace; the agents API decides who may create it.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { QueryClient } from '@tanstack/react-query'

const create = vi.hoisted(() => vi.fn())
vi.mock('../../api/agentsApi', async (importOriginal) => {
  const original = await importOriginal<typeof import('../../api/agentsApi')>()
  return { ...original, agentsApi: { ...original.agentsApi, create } }
})

import { ACME } from '../../test/workspaceFixtures'
import { setCurrentWorkspace } from '../../workspace/currentWorkspace'
import { createAgent } from './agentExecutors'
import { createAgentArgs } from './agentSchemas'
import type { WriteToolExecutionContext } from '../types'

const ARGS = createAgentArgs.parse({ name: 'Scout', scope: { all: true, categories: [], subcategories: [] } })

const context = (): WriteToolExecutionContext => ({ queryClient: new QueryClient() })

beforeEach(() => {
  create.mockReset()
  create.mockResolvedValue({ agent_id: 'ag_new', name: 'Scout' })
})
afterEach(() => { setCurrentWorkspace(null) })

describe('createAgent', () => {
  it('creates outside a workspace', async () => {
    await expect(createAgent(ARGS, context())).resolves.toMatchObject({ data: { agent_id: 'ag_new' } })
    expect(create).toHaveBeenCalledExactlyOnceWith(ARGS)
  })

  it('creates in a workspace, without asking the server about the workspace first', async () => {
    setCurrentWorkspace(ACME)
    const ctx = context()
    await expect(createAgent(ARGS, ctx)).resolves.toMatchObject({ data: { agent_id: 'ag_new' } })
    expect(create).toHaveBeenCalledExactlyOnceWith(ARGS)
    expect(ctx.queryClient.getQueryCache().getAll()).toStrictEqual([])
  })
})
