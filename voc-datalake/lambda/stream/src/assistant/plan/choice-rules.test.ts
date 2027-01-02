/**
 * The choosing step's rules (choice-rules.ts, mirrored by shared/plan_schema.py and test_plan_choice_rules.py): a
 * `think` step with `choose_from` picks one of 2-8 candidates the user approved on the plan card, and its outputs
 * (the chosen candidate's own text) fill only the one field each was written for.
 */
import { describe, expect, it } from 'vitest';
import { ALL, errorsOf, fixture as kitFixture } from './plan-rule-fixtures.js';
import { validatePlan } from './validate.js';

type Step = { id: string; produces?: string[]; think?: Record<string, unknown>; write?: { tool: string; args: Record<string, unknown> } };
type Plan = { steps: Step[] };

const fixture = (name: string): Plan => kitFixture(name) as Plan;

/** The valid fixture with the PR/FAQ's `field` filled by the choosing step's `output`. */
function filling(field: string, output: string): Plan {
  const plan = fixture('valid-choose-feature-idea');
  const [project, choose, document] = plan.steps;
  const args = { ...document?.write?.args, [field]: `{{s2.${output}}}` };
  return { ...plan, steps: [project, { ...choose, produces: ['choice', 'feature_idea', 'reason'] }, { ...document, write: { tool: 'generate_document', args } }] as Step[] };
}

describe('choosing steps', () => {
  it('accept a pick whose approved feature idea becomes the PR/FAQ’s', () => {
    const result = validatePlan(fixture('valid-choose-feature-idea'), ALL);
    expect(result.ok ? result.plan.steps[1] : undefined).toMatchObject({
      kind: 'think', think: { choose_from: [{ id: 'refunds' }, { id: 'tracking' }] }, produces: ['choice', 'feature_idea', 'reason'],
    });
  });

  it('let a chosen text fill only the one field it was written for', () => {
    expect(errorsOf(fixture('invalid-choice-into-another-field'))).toStrictEqual([
      { step: 's3', field: 'write.args.title', message: 'the feature_idea a choosing step outputs may only fill generate_document.feature_idea' },
    ]);
    expect(errorsOf(fixture('invalid-choice-into-another-tool'))).toStrictEqual([
      { step: 's3', field: 'write.args.custom_instructions', message: 'the feature_idea a choosing step outputs may only fill generate_document.feature_idea' },
    ]);
  });

  it('let the pick’s id fill nothing and its reason only a free-text field', () => {
    expect(errorsOf(filling('title', 'choice'))).toStrictEqual([
      { step: 's3', field: 'write.args.title', message: 'the choice a choosing step outputs is its candidate id: it fills no argument' },
    ]);
    expect(errorsOf(filling('doc_type', 'reason'))).toStrictEqual([
      { step: 's3', field: 'write.args.doc_type', message: 'the text output of think step s2 may only fill a free-text field' },
    ]);
    expect(errorsOf(filling('title', 'reason'))).toStrictEqual([]);
  });

  it('produce only what every candidate carries', () => {
    expect(errorsOf(fixture('invalid-choice-output-not-in-every-candidate'))).toContainEqual(
      { step: 's2', field: 'produces', message: 'every candidate of a choosing step must carry the custom_instructions it produces' },
    );
    const extra = fixture('valid-choose-feature-idea');
    const [project, choose, document] = extra.steps;
    expect(errorsOf({ ...extra, steps: [project, { ...choose, produces: ['choice', 'summary'] }, document] })).toContainEqual(
      { step: 's2', field: 'produces', message: 'a choosing step produces only choice, feature_idea, custom_instructions or reason' },
    );
  });

  it('produce a text the pick fills, never only the id or the reason', () => {
    const plan = fixture('valid-choose-feature-idea');
    const [project, choose, document] = plan.steps;
    const without = (produces: string[] | undefined) => ({ ...plan, steps: [project, { ...choose, produces }, document] });
    const expected = { step: 's2', field: 'produces', message: 'a choosing step must produce the feature_idea or custom_instructions it picks' };
    expect(errorsOf(without(['choice', 'reason']))).toContainEqual(expected);
    expect(errorsOf(without(undefined))).toContainEqual(expected);
  });

  it('refuse a placeholder inside a candidate’s approved text', () => {
    const plan = fixture('valid-choose-feature-idea');
    const choose = plan.steps[1];
    const candidates = [{ id: 'refunds', feature_idea: '{{s1.project_id}}' }, { id: 'tracking', feature_idea: 'Tracking' }];
    const steps = [plan.steps[0], { ...choose, think: { ...choose?.think, choose_from: candidates } }, plan.steps[2]];
    expect(errorsOf({ ...plan, steps })).toContainEqual({ step: 's2', field: 'think.choose_from.0.feature_idea', message: "a candidate's text is approved as written: it may not contain {{ or }}" });
  });

  it('let a chosen text fill its field whole, never a part of it', () => {
    const plan = fixture('valid-choose-feature-idea');
    const document = plan.steps[2];
    const args = { ...document?.write?.args, feature_idea: ['{{s2.feature_idea}}'] };
    const steps = [plan.steps[0], plan.steps[1], { ...document, write: { tool: 'generate_document', args } }];
    expect(errorsOf({ ...plan, steps })).toStrictEqual([
      { step: 's3', field: 'write.args.feature_idea.0', message: 'the feature_idea a choosing step outputs may only fill generate_document.feature_idea' },
    ]);
  });

  it('keep the choice output for a choosing step, so no analysis text is shown as a pick', () => {
    const plan = fixture('valid-choose-feature-idea');
    const [project, choose, document] = plan.steps;
    const plain = { ...choose, think: { brief: 'Summarise the delivery reviews.' }, produces: ['choice'] };
    expect(errorsOf({ ...plan, steps: [project, plain, document] })).toContainEqual({ step: 's2', field: 'produces', message: 'only a choosing step produces choice' });
  });

  it('report a candidate with a bad id and no text twice, as the Python mirror does', () => {
    const plan = fixture('valid-choose-feature-idea');
    const choose = plan.steps[1];
    const candidates = [{ id: 'refunds', feature_idea: 'Refunds' }, { id: 'Bad Id' }];
    const steps = [plan.steps[0], { ...choose, think: { ...choose?.think, choose_from: candidates } }, plan.steps[2]];
    const fields = errorsOf({ ...plan, steps }).map((error) => error.field).filter((field) => field?.startsWith('think.choose_from'));
    expect(fields).toStrictEqual(['think.choose_from.1.id', 'think.choose_from.1']);
  });

  it('refuse fewer than two candidates and a repeated id', () => {
    expect(errorsOf(fixture('invalid-choose-one-candidate')).map((error) => [error.step, error.field])).toContainEqual(['s2', 'think.choose_from']);
    expect(errorsOf(fixture('invalid-choose-duplicate-candidate'))).toContainEqual(
      { step: 's2', field: 'think.choose_from', message: 'candidate id refunds is used more than once' },
    );
  });
});
