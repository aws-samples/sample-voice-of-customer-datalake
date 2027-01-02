/**
 * A failed plan_lookup does not stop a plan (the eval case plan-despite-failed-lookup): the guidance tells the
 * assistant to quote the error, say what the plan assumes instead (in the shaped step's title too, so the card shows
 * it) and still propose it, and to ask only for a fact
 * the plan cannot be written without (an id: never guessed).
 */
import { describe, expect, it } from 'vitest';
import { TOOL_PACKS } from '../contract.js';
import { buildCatalogue } from './catalogue.js';
import { buildToolGuidance } from './guidance.js';
import { toolsetOf } from './registry.js';
import { fakeDeps } from './test-fixtures.js';

const lines = buildToolGuidance(toolsetOf([...TOOL_PACKS], buildCatalogue(fakeDeps()))).split('\n');
const failed = lines.find((line) => line.startsWith('- A plan_lookup that fails'));

describe('a plan_lookup that errors', () => {
  it('comes right after the planning steps', () => {
    const at = lines.findIndex((line) => line.startsWith('- A request with several steps across pages'));
    expect(lines[at + 1]).toBe(failed);
  });

  it('is quoted, its assumption said, and the whole plan still proposed in the same answer', () => {
    expect(failed).toContain('quote its error to the user, say what the plan assumes instead');
    expect(failed).toContain('still propose the whole plan in the same answer');
  });

  it('puts the assumption in the title of the step it shapes, which the plan card shows', () => {
    expect(failed).toContain('put the assumption in the title of the step it shapes, which the plan card shows');
  });

  it('tells a workspace\'s refusal from a lookup that errors: what cannot happen there, in its words', () => {
    expect(failed).toContain('A refusal that names the workspace is not a failed lookup: say what cannot happen there, '
      + 'in its words.');
    expect(failed).not.toContain('shared across the deployment');
  });

  it('stops the plan only for a fact it cannot be written without, never a guessed id', () => {
    expect(failed).toContain('Ask instead only when the plan cannot be written without the');
    expect(failed).toContain('(never guess one)');
  });
});
