// The scripted assistant's plan for the owner's request (import reviews, find the top issue, make a project for it),
// as the stream answers it (lambda/stream/src/assistant/plan/workspace-plan-rules.ts, runtime/tool-calls.ts): from a
// workspace that still shares the deployment's data (mock-workspaces.js refuseDeploymentWrite: the server's rule,
// which the mock keeps with no flip) the stream's own notice, the server's sentence, then a reduced plan card with no
// refused write, its message carrying the notice; elsewhere, the full plan card (propose_plan's approval interrupt). Used by mock-server.js's POST /chat/stream; scripts/mock-assistant-plans.test.mjs pins it.

import { refuseDeploymentWrite } from './mock-workspaces.js';

/** The request this script answers: an import that ends in a project. */
const PLAN_INTENT = /\bimport\b[\s\S]*\bproject\b/i;

/** The plan the card shows: one project create, valid for the stream's validator (voc-plan/1). */
const MOCK_PLAN = Object.freeze({
  schema: 'voc-plan/1',
  goal: 'Make a project for the top issue in the reviews',
  steps: [{ id: 's1', pack: 'core', kind: 'write', title: 'Create the project',
    write: { tool: 'create_project', args: { name: 'Top issue' } }, produces: ['project_id'] }],
});

/** The reduced plan a sharing workspace's card shows: the analysis alone, no write the workspace refuses. */
const REDUCED_PLAN = Object.freeze({
  schema: 'voc-plan/1',
  goal: 'Find the top issue in the reviews',
  steps: [{ id: 's1', pack: 'insights', kind: 'think', title: 'Pick the top issue',
    think: { brief: 'Read the reviews and name the issue most of them raise.' } }],
});

/** The plan card's approval interrupt for `plan`, its message after `notice` when there is one. */
function planInterrupt(ids, plan, notice) {
  const lead = notice === undefined ? '' : notice + ' ';
  return {
    type: 'interrupt',
    interrupts: [{
      id: `approval:${ids.writeCall}`, reason: 'tool_approval', toolCallId: ids.writeCall,
      message: `${lead}Run the plan "${plan.goal}" (${plan.steps.length} steps).`,
      expiresAt: new Date(Date.now() + 30 * 60_000).toISOString(),
      metadata: { toolName: 'propose_plan', risk: 'write' },
    }],
  };
}

/**
 * The run's events and outcome for a plan request, or null for any other message. `helpers` are mock-server.js's own
 * event builders (textEvents, toolCallEvents), as modules never import from that file.
 */
export function planRunEvents(req, shared, message, ids, helpers) {
  if (!PLAN_INTENT.test(message)) return null;
  const refusal = refuseDeploymentWrite(req, shared);
  if (refusal !== null) {
    const notice = typeof refusal[1].error === 'string' ? refusal[1].error : 'That cannot be done here.';
    return {
      events: [
        ...helpers.textEvents(ids.turn1, notice),
        ...helpers.toolCallEvents(ids.writeCall, 'propose_plan', ids.turn2, REDUCED_PLAN),
      ],
      outcome: planInterrupt(ids, REDUCED_PLAN, notice),
    };
  }
  return {
    events: [
      ...helpers.textEvents(ids.turn2, 'Here is the plan; nothing runs until you approve it.'),
      ...helpers.toolCallEvents(ids.writeCall, 'propose_plan', ids.turn2, MOCK_PLAN),
    ],
    outcome: planInterrupt(ids, MOCK_PLAN, undefined),
  };
}
