/**
 * The choosing step's rules (validatePlan's step and reference checks; mirrored by `lambda/shared/plan_schema.py`
 * `_choice_step_errors` / `_choice_reference_error`).
 *
 * A choosing step is a `think` step with `choose_from`: 2-8 candidates the user approves on the plan card, each an id
 * and the text of a CHOICE_FIELDS field. At run time it picks one (plan-step/choose.ts) and outputs `choice` (the id),
 * the chosen candidate's own texts and `reason` (the model's why). So:
 *   - its candidate ids are distinct, its texts hold no `{{` or `}}` (they are approved as written, never resolved),
 *     its `produces` names only CHOICE_OUTPUTS and at least one text, and every candidate carries each text it
 *     produces (the output always exists, whichever is picked);
 *   - a reference to its `feature_idea` / `custom_instructions` fills only that same field of the one tool it was
 *     written for (CHOICE_FIELDS: the one exception to "a think output fills only a free-text field"); its `choice`
 *     fills nothing; its `reason` is model text, so the think rule applies (free-text fields only).
 */
import { CHOICE_FIELDS, CHOICE_OUTPUTS, type PlanStep } from './schema.js';

interface ChoiceError {
  step: string;
  field: string;
  message: string;
}

type ThinkStep = Extract<PlanStep, { kind: 'think' }>;

const OUTPUTS: ReadonlySet<string> = new Set(CHOICE_OUTPUTS);
/** Each choice text → the one tool whose field of the same name it may fill. */
const TOOL_OF: ReadonlyMap<string, string> = new Map(
  Object.entries(CHOICE_FIELDS).flatMap(([tool, fields]) => fields.map((field) => [field, tool] as const)),
);
const PLACEHOLDER_MARKS = /\{\{|\}\}/u;

type ChoosingStep = ThinkStep & { think: { choose_from: NonNullable<ThinkStep['think']['choose_from']> } };
type Candidate = ChoosingStep['think']['choose_from'][number];
/** A candidate's texts (CHOICE_FIELDS' fields; the type keeps the names to the schema's). */
const TEXT_FIELDS: readonly Exclude<keyof Candidate, 'id'>[] = ['feature_idea', 'custom_instructions'];

/** Whether `step` is a choosing step. */
function isChoosing(step: PlanStep): step is ChoosingStep {
  return step.kind === 'think' && step.think.choose_from !== undefined;
}

function duplicateIds(ids: readonly string[]): string[] {
  return [...new Set(ids.filter((id, index) => ids.indexOf(id) !== index))];
}

/** The errors of a choosing step's own definition; for any other step, only that it may not produce `choice`. */
export function choiceStepErrors(step: PlanStep): ChoiceError[] {
  if (!isChoosing(step)) return (step.produces ?? []).includes('choice') ? [{ step: step.id, field: 'produces', message: 'only a choosing step produces choice' }] : [];
  const candidates = step.think.choose_from;
  const repeated = duplicateIds(candidates.map((candidate) => candidate.id))
    .map((id) => ({ step: step.id, field: 'think.choose_from', message: `candidate id ${id} is used more than once` }));
  const marked = candidates.flatMap((candidate, index) => TEXT_FIELDS
    .filter((field) => PLACEHOLDER_MARKS.test(candidate[field] ?? ''))
    .map((field) => ({ step: step.id, field: `think.choose_from.${index}.${field}`, message: "a candidate's text is approved as written: it may not contain {{ or }}" })));
  return [...repeated, ...marked, ...producesErrors(step)];
}

function producesErrors(step: ChoosingStep): ChoiceError[] {
  const produces = step.produces ?? [];
  const error = (message: string) => ({ step: step.id, field: 'produces', message });
  const unknown = produces.some((name) => !OUTPUTS.has(name))
    ? [error('a choosing step produces only choice, feature_idea, custom_instructions or reason')]
    : [];
  const texts = produces.filter((name) => TOOL_OF.has(name));
  const none = texts.length === 0 ? [error('a choosing step must produce the feature_idea or custom_instructions it picks')] : [];
  const missing = texts.filter((name) => step.think.choose_from.some((candidate) => !(name in candidate)))
    .map((name) => error(`every candidate of a choosing step must carry the ${name} it produces`));
  return [...unknown, ...none, ...missing];
}

/**
 * The verdict on a reference to `output` of `target` at `path` of `tool`'s args: undefined when `target` is no
 * choosing step or the output is its `reason` (the think rule decides), null when allowed, else the error.
 */
export function choiceReferenceError(
  target: PlanStep, output: string, tool: string | undefined, path: readonly (string | number)[],
): string | null | undefined {
  if (!isChoosing(target)) return undefined;
  if (output === 'choice') return 'the choice a choosing step outputs is its candidate id: it fills no argument';
  const owner = TOOL_OF.get(output);
  if (owner === undefined) return undefined;
  const whole = tool === owner && path.length === 1 && path[0] === output;
  return whole ? null : `the ${output} a choosing step outputs may only fill ${owner}.${output}`;
}
