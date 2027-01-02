/**
 * @fileoverview Rule 6b (7.468.00; keyed on the owner alone since 7.474.00): an automation that is on but has no owner
 * to run as. No run of it can start (7.462.00) and the heartbeat skips it, named `no_owner` (7.467.01), so its row says
 * it can't run and offers Enable, which makes the administrator its owner (api/agents_handler.py
 * `_owner_when_turned_on`), from the moment it has none, before any heartbeat tick. Once owned, it is Enabled with Run
 * now again, even before a run clears the skip.
 */
import { describe, expect, it } from 'vitest'
import { normalizeAgent } from '../../../api/agentsApi'
import { parseConnection } from '../../../api/engineeringConnectionsApi'
import { automationState } from './automationState'
import type { Agent } from '../../../api/agentsApi'
import type { AutomationInput, EngineeringRead } from './automationState'

function agentOf(extra: Record<string, unknown> = {}): Agent {
  const agent = normalizeAgent({ agent_id: 'ag_1', name: 'Weekly digest', enabled: true, workflow_id: 'wf_1', ...extra })
  if (agent === null) throw new Error('fixture agent did not normalise')
  return agent
}

/** The engineering reads with the one connection an engineering automation below names (so its own rules pass). */
function readsWithItsConnection(): EngineeringRead {
  const shop = parseConnection({ connection_id: 'shop', host: 'github', repository: 'example-org/shop',
    default_branch: 'main', version: 1, credential: { kind: 'app', set: true } })
  if (shop === null) throw new Error('fixture connection does not parse')
  return { state: 'ready', connections: [shop], budget: 20 }
}

const NO_OWNER = { owner_sub: null, stats: { last_skip_reason: 'no_owner' } }

const stateOf = (input: Partial<AutomationInput> & { agent: Agent }) =>
  automationState({ isAdmin: true, engineering: readsWithItsConnection(), checks: undefined, ...input })

describe('an automation that is on with no owner', () => {
  it("can't run, with Enable, its reason the missing owner", () => {
    const state = stateOf({ agent: agentOf(NO_OWNER) })
    expect([state.state, state.primary, state.reason]).toStrictEqual(['cant_run', 'enable', 'no_owner'])
  })

  it("can't run before the heartbeat has skipped it too: the owner alone decides (7.474.00)", () => {
    const state = stateOf({ agent: agentOf({ owner_sub: null }) })
    expect([state.state, state.primary, state.reason]).toStrictEqual(['cant_run', 'enable', 'no_owner'])
  })

  it('is Enabled with Run now again once it has an owner, before a run clears the skip', () => {
    const state = stateOf({ agent: agentOf({ ...NO_OWNER, owner_sub: 'admin-sub' }) })
    expect([state.state, state.primary, state.reason]).toStrictEqual(['enabled', 'run_now', null])
  })

  it('is read the same for an engineering automation once its own rules pass', () => {
    const engineering = { engineering: { connection: 'shop', language: 'python', feedback_type: 'bug' } }
    const state = stateOf({ agent: agentOf({ ...engineering, ...NO_OWNER }) })
    expect([state.state, state.primary, state.reason]).toStrictEqual(['cant_run', 'enable', 'no_owner'])
  })

  it('keeps Enable when its last run waits for a person: that run resumes only once it has an owner', () => {
    const state = stateOf({ agent: agentOf({ ...NO_OWNER, stats: { last_skip_reason: 'no_owner', last_run_status: 'needs_human' } }) })
    expect([state.state, state.primary, state.needsDecision]).toStrictEqual(['cant_run', 'enable', true])
  })

  it('stays paused, with Resume, when an administrator paused it (the pause comes first)', () => {
    const state = stateOf({ agent: agentOf({ ...NO_OWNER, paused: true, paused_at: '2026-12-08T10:00:00Z', paused_by: 'admin' }) })
    expect([state.state, state.primary]).toStrictEqual(['paused', 'resume'])
  })

  it('offers a person who is not an administrator the state and no action', () => {
    expect(stateOf({ agent: agentOf(NO_OWNER), isAdmin: false })).toMatchObject({ state: 'cant_run', primary: null })
  })
})
