#!/usr/bin/env node

/**
 * The dev mock's scripted assistant for the owner's request (mock-assistant-plans.js), as the stream answers it
 * (lambda/stream/src/assistant/plan/workspace-plan-rules.ts, 7.272.00):
 *
 * - outside a workspace, "import … project" is one plan card: propose_plan's call and its approval interrupt;
 * - from a workspace that still shares the deployment's data (acme: every mock workspace does, there is no flip),
 *   the stream's notice says the server's sentence, then a card with no refused write carries it;
 * - any other message keeps the scripted search answer.
 *
 * Boots mock-server.js on a free port. Run: node --test scripts/mock-assistant-plans.test.mjs
 */

import { strict as assert } from 'node:assert'
import { after, before, describe, it } from 'node:test'
import { mockCaller, useMockServer } from './mock-server-harness.mjs'

const mock = useMockServer()
const call = mockCaller(mock)
const SHARED = 'Projects, people and agents are shared across the deployment until workspaces are switched on: do this '
  + 'outside a workspace or in the default workspace.'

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

describe('the mock assistant\'s plan for the owner\'s request', () => {
  it('is one plan card outside a workspace', async () => {
    const events = await runEvents(REQUEST)
    assert.deepEqual(toolCalls(events), ['propose_plan'])
    assert.equal(outcomeOf(events).type, 'interrupt')
    assert.equal(outcomeOf(events).interrupts[0].metadata.toolName, 'propose_plan')
    const args = JSON.parse(events.find((e) => e.type === 'TOOL_CALL_ARGS').delta)
    assert.equal(args.schema, 'voc-plan/1')
    assert.equal(events.at(-1).type, 'RUN_FINISHED', 'the stream ends with its run, as the real one does')
  })

  describe('in a workspace that shares the deployment\'s data', () => {
    let acme = ''
    before(async () => {
      assert.equal((await call('PUT', '/__mock/workspaces', { enabled: true }))[0], 200)
      const [, { workspaces }] = await call('GET', '/me/workspaces')
      acme = workspaces.find((workspace) => workspace.slug === 'acme').id
    })
    after(async () => { await call('PUT', '/__mock/workspaces', { enabled: false }) })

    it('shows the server\'s sentence as its notice, then a card with no refused write that carries it', async () => {
      const events = await runEvents(REQUEST, acme)
      assert.ok(answerOf(events).includes(SHARED), answerOf(events))
      assert.deepEqual(toolCalls(events), ['propose_plan'])
      const args = JSON.parse(events.find((e) => e.type === 'TOOL_CALL_ARGS').delta)
      assert.deepEqual(args.steps.filter((step) => step.kind === 'write'), [], 'no write on the card')
      assert.ok(outcomeOf(events).interrupts[0].message.startsWith(`${SHARED} `), outcomeOf(events).interrupts[0].message)
      assert.equal(events.at(-1).type, 'RUN_FINISHED', 'the stream ends with its run, as the real one does')
    })
  })

  it('leaves any other message to the scripted search answer', async () => {
    const events = await runEvents('How are customers feeling?')
    assert.deepEqual(toolCalls(events), ['search_feedback'])
    assert.deepEqual(outcomeOf(events), { type: 'success' })
  })
})
