#!/usr/bin/env node

/**
 * The dev mock's scripted assistant for the owner's request (mock-assistant-plans.js), as the stream answers it
 * (8.00.00, every feature per workspace: no plan is refused or reduced for sharing the deployment's data):
 *
 * - "import … project" is one plan card, propose_plan's call and its approval interrupt, with the project's create
 *   on it, outside a workspace and in one (acme) alike, with no sentence about sharing;
 * - any other message keeps the scripted search answer.
 *
 * Boots mock-server.js on a free port. Run: node --test scripts/mock-assistant-plans.test.mjs
 */

import { strict as assert } from 'node:assert'
import { after, before, describe, it } from 'node:test'
import { enableWorkspacesAndFind, mockCaller, useMockServer } from './mock-server-harness.mjs'

const mock = useMockServer()
const call = mockCaller(mock)

/** The SSE events of one assistant run for `text`, from workspace `id` (none when undefined). */
async function runEvents(text, id) {
  const headers = { 'Content-Type': 'application/json', ...(id === undefined ? {} : { 'X-Workspace-Id': id }) }
  const body = { threadId: 't1', runId: 'r1', messages: [{ id: 'u1', role: 'user', content: text }], tools: [], context: [],
    forwardedProps: { page: { kind: 'chat', path: '/chat' } } }
  const response = await fetch(`${mock.base}/chat/stream`, { method: 'POST', headers, body: JSON.stringify(body) })
  const raw = await response.text()
  return raw.split('\n').filter((line) => line.startsWith('data: ')).map((line) => JSON.parse(line.slice(6)))
}

const answerOf = (events) => events.filter((e) => e.type === 'TEXT_MESSAGE_CONTENT').map((e) => e.delta).join('')
const outcomeOf = (events) => events.find((e) => e.type === 'RUN_FINISHED')?.outcome
const toolCalls = (events) => events.filter((e) => e.type === 'TOOL_CALL_START').map((e) => e.toolCallName)
const REQUEST = 'Import the Example Air app reviews and make a project with personas, a PR/FAQ and a prototype.'

/** The run for the owner's request is one plan card with the project's create on it, and says nothing of sharing. */
function assertOnePlanCard(events) {
  assert.deepEqual(toolCalls(events), ['propose_plan'])
  assert.equal(outcomeOf(events).type, 'interrupt')
  assert.equal(outcomeOf(events).interrupts[0].metadata.toolName, 'propose_plan')
  const args = JSON.parse(events.find((e) => e.type === 'TOOL_CALL_ARGS').delta)
  assert.equal(args.schema, 'voc-plan/1')
  assert.deepEqual(args.steps.filter((step) => step.kind === 'write').map((step) => step.write.tool), ['create_project'])
  assert.doesNotMatch(answerOf(events), /shared/i)
  assert.equal(events.at(-1).type, 'RUN_FINISHED', 'the stream ends with its run, as the real one does')
}

describe('the mock assistant\'s plan for the owner\'s request', () => {
  it('is one plan card outside a workspace', async () => {
    assertOnePlanCard(await runEvents(REQUEST))
  })

  describe('in a workspace', () => {
    let acme = ''
    before(async () => {
      acme = await enableWorkspacesAndFind(call)
    })
    after(async () => { await call('PUT', '/__mock/workspaces', { enabled: false }) })

    it("is the same plan card, the project's create on it", async () => {
      assertOnePlanCard(await runEvents(REQUEST, acme))
    })
  })

  it('leaves any other message to the scripted search answer', async () => {
    const events = await runEvents('How are customers feeling?')
    assert.deepEqual(toolCalls(events), ['search_feedback'])
    assert.deepEqual(outcomeOf(events), { type: 'success' })
  })
})
