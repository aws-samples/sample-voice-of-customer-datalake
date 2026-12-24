/**
 * A choosing step (a `think` step with `choose_from`, assistant/plan/choice-rules.ts): the think loop (think.ts) with
 * one more tool, `choose_candidate`, whose `candidate` is an enum of the approved ids. The step ends when the model
 * calls it. Its outputs are the chosen candidate's texts as the step's definition holds them (the text the user
 * approved), its id as `choice`, and the model's `reason`; nothing the model writes becomes a candidate's text. A pick
 * outside the list, or none, fails the step for good (a pick that is not id-shaped is never quoted: feedback text can
 * steer the model); the conductor checks the answer against the definition again before it records it
 * (agents/conductor/plan_execution.py).
 */
import type { ContentBlock, Tool } from '@aws-sdk/client-bedrock-runtime';
import { CANDIDATE_ID_RE, type PlanStep } from '../assistant/plan/schema.js';
import { isRecord } from '../lib/is-record.js';
import { toolSpec } from '../assistant/tools/spec.js';
import { finalFailure, type PlanStepResult } from './event.js';

const CHOOSE_TOOL = 'choose_candidate';
const MAX_REASON_CHARS = 500;
type Candidate = NonNullable<Extract<PlanStep, { kind: 'think' }>['think']['choose_from']>[number];
/** A candidate's texts (the contract's CHOICE_FIELDS fields; the type keeps the names to the schema's). */
const TEXT_FIELDS: readonly Exclude<keyof Candidate, 'id'>[] = ['feature_idea', 'custom_instructions'];

/** The pick tool: one of the candidates' ids, and why. */
export function chooseTool(candidates: readonly Candidate[]): Tool {
  const purpose = 'Pick the one approved option the evidence supports best. Call it once, when you have read enough.';
  return toolSpec(CHOOSE_TOOL, purpose, {
    candidate: { type: 'string', enum: candidates.map((candidate) => candidate.id), description: 'The id of the option you pick.' },
    reason: { type: 'string', description: 'One sentence: the evidence for this option.' },
  }, ['candidate', 'reason']);
}

/** The brief with every candidate in full, as the model reads them. */
export function choosingBrief(brief: string, candidates: readonly Candidate[]): string {
  const lines = (candidate: Candidate) => TEXT_FIELDS.flatMap((field) => (candidate[field] === undefined ? [] : [`  ${field}: ${candidate[field]}`]));
  const options = candidates.map((candidate) => [`- ${candidate.id}`, ...lines(candidate)].join('\n'));
  return `${brief}\n\nThe approved options (pick one with ${CHOOSE_TOOL}):\n${options.join('\n')}`;
}

/** The pick in `content`, when the model called the pick tool. */
export function pickIn(content: readonly ContentBlock[]): Record<string, unknown> | undefined {
  const use = content.find((block) => block.toolUse?.name === CHOOSE_TOOL)?.toolUse;
  if (use === undefined) return undefined;
  const input: unknown = use.input;
  return isRecord(input) ? input : {};
}

/** The step's answer to a pick: the definition's candidate, or a final failure for an id outside the list. */
export function choiceAnswer(candidates: readonly Candidate[], pick: Record<string, unknown>): PlanStepResult {
  const chosen = candidates.find((candidate) => candidate.id === pick.candidate);
  if (chosen === undefined) {
    const named = typeof pick.candidate === 'string' && CANDIDATE_ID_RE.test(pick.candidate) ? pick.candidate : undefined;
    return finalFailure(named === undefined ? 'The choosing step picked an option that is not on its approved list.'
      : `The choosing step picked ${named}, which is not one of its approved options.`);
  }
  const texts = Object.fromEntries(TEXT_FIELDS.flatMap((field) => (chosen[field] === undefined ? [] : [[field, chosen[field]]])));
  const reason = typeof pick.reason === 'string' ? pick.reason.trim().slice(0, MAX_REASON_CHARS) : '';
  return { status: 'done', outputs: { choice: chosen.id, ...texts, reason } };
}
