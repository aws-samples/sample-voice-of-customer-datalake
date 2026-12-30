/**
 * The one-plan request goes to an agent when one fits ((B) slice 6): the guidance names every condition (an
 * administrator, an agent running the Reviews → Prototype workflow, no other product's source in its window, a project
 * that will be the user's; in a workspace, its own agents and the run there), how the plan ends then (run_agent after the imports and an agent_run
 * wait, the run step titled with what the agent does), the agent's window and what it makes, and that the assistant
 * says which path it took and why. The plan it describes is the shared fixture
 * valid-agent-route-after-imports.json.
 */
import { describe, expect, it } from 'vitest';
import { TOOL_PACKS } from '../contract.js';
import { PLAN_FIELD_LIMITS } from '../plan/schema.js';
import { buildCatalogue } from './catalogue.js';
import { AGENT_REVIEW_DAYS, AGENT_RUN_WAIT_MINUTES, buildToolGuidance } from './guidance.js';
import { toolsetOf } from './registry.js';
import { fakeDeps } from './test-fixtures.js';

const lines = buildToolGuidance(toolsetOf([...TOOL_PACKS], buildCatalogue(fakeDeps()))).split('\n');
const route = lines.find((line) => line.startsWith('- Route that request to an agent when one fits'));

describe('the route to an agent', () => {
  it('comes right after the one-plan recipe and reads the agents and the sources first', () => {
    const at = lines.findIndex((line) => line.startsWith('- Import, analyse and build in ONE plan'));
    expect(lines[at + 1]).toBe(route);
    expect(route).toContain('plan_lookup {tool: "list_agents", args: {}}, plan_lookup {tool: "get_workflow", args: {workflow_id: '
      + `<its workflow_id>}} and plan_lookup {tool: "get_metrics", args: {metric: "sources", days: ${AGENT_REVIEW_DAYS}}}`);
  });

  it('names every condition, each with its reason', () => {
    for (const condition of ['the user is an administrator (run_agent is theirs)', 'its workflow is Reviews → Prototype (steps aggregate_reviews',
      'holds no source of another product in that window (else it would pick their problems)',
      'its project will be the user’s (output public, or the user says it is their agent: ask']) {
      expect(route).toContain(condition);
    }
    expect(route).toContain('a run you start works while it is disabled');
  });

  it("starts the run in the chat's workspace, never sending the user outside it", () => {
    expect(route).toContain('In a workspace the agents are the workspace’s own and the run starts there, as outside one.');
    expect(route).not.toContain('no agent run starts');
    expect(route).not.toContain('the chat is not in a workspace');
  });

  it('ends the plan with run_agent after every import wait and an agent_run wait, with no jobs of its own', () => {
    expect(route).toContain('then run_agent {agent_id} after every import wait and an agent_run wait on its run');
    expect(route).toContain(`timeout_minutes ${AGENT_RUN_WAIT_MINUTES}`);
    expect(AGENT_RUN_WAIT_MINUTES).toBeLessThanOrEqual(PLAN_FIELD_LIMITS.waitTimeoutMinutesMax);
    expect(route).toContain('with no choosing step or jobs of your own');
  });

  it('titles the run step with what the agent does, and says its window and how its wait ends', () => {
    expect(route).toContain('title the run step with the agent’s name and what it does');
    expect(route).toContain(`The agent reads the reviews of the last ${AGENT_REVIEW_DAYS} days by review date`);
    expect(route).toContain('older imported reviews are left out: say so, and use the plan above when the user wants the whole history');
    expect(route).toContain('a run that stops for a person’s answer holds the wait until its timeout');
  });

  it('says what the agent makes, the PRD from the PR/FAQ included (an older workflow copy has none), and which path was taken and why', () => {
    expect(route).toContain('writes the PR/FAQ until the personas agree, then the PRD from it, and builds and reviews the prototype');
    expect(route).toContain('(a copy of the workflow made before 8.00.00 has no write_prd step, the methodology\u2019s step between the PR/FAQ and the prototype: when get_workflow shows none, say so and offer one afterwards)');
    expect(route).toContain('Say which path you took and why;');
  });

  it('names every condition that fails, not only the first, then proposes the plan without the agent', () => {
    expect(route).toContain('when conditions fail, name every one that fails, not only the first');
    expect(route).toContain('"you are not an administrator"), and propose the plan above.');
  });
});
