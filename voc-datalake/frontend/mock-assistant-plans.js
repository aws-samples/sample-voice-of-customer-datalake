// The scripted assistant's plan for the owner's request (import reviews, find the top issue, make a project for it),
// as the stream answers it (runtime/tool-calls.ts): the plan card (propose_plan's approval interrupt), in a workspace
// as outside one (8.00.00: every feature per workspace, so no plan is refused or reduced for sharing the deployment's
// data). Used by mock-server.js's POST /chat/stream; scripts/mock-assistant-plans.test.mjs pins it.

/** The request this script answers: an import that ends in a project. */
const PLAN_INTENT = /\bimport\b[\s\S]*\bproject\b/i;

/** The plan the card shows: one project create, valid for the stream's validator (voc-plan/1). */
const MOCK_PLAN = Object.freeze({
  schema: 'voc-plan/1',
  goal: 'Make a project for the top issue in the reviews',
  steps: [{ id: 's1', pack: 'core', kind: 'write', title: 'Create the project',
    write: { tool: 'create_project', args: { name: 'Top issue' } }, produces: ['project_id'] }],
});

/** The plan card's approval interrupt for `plan`. */
function planInterrupt(ids, plan) {
  return {
    type: 'interrupt',
    interrupts: [{
      id: `approval:${ids.writeCall}`, reason: 'tool_approval', toolCallId: ids.writeCall,
      message: `Run the plan "${plan.goal}" (${plan.steps.length} steps).`,
      expiresAt: new Date(Date.now() + 30 * 60_000).toISOString(),
      metadata: { toolName: 'propose_plan', risk: 'write' },
    }],
  };
}

/**
 * The run's events and outcome for a plan request, or null for any other message. `helpers` are mock-server.js's own
 * event builders (textEvents, toolCallEvents), as modules never import from that file.
 */
export function planRunEvents(_req, _shared, message, ids, helpers) {
  if (!PLAN_INTENT.test(message)) return null;
  return {
    events: [
      ...helpers.textEvents(ids.turn2, 'Here is the plan; nothing runs until you approve it.'),
      ...helpers.toolCallEvents(ids.writeCall, 'propose_plan', ids.turn2, MOCK_PLAN),
    ],
    outcome: planInterrupt(ids, MOCK_PLAN),
  };
}
