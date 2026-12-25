/**
 * What a workspace refuses in a plan before its card: nothing, since 8.00.00. The shared stores (the participants, a
 * board request's Promote, the automations, the brief) are split per workspace on every deployment
 * (lambda/shared/project_request_scope.py), and agent runs, enables and cancels act in the run's own workspace, so a
 * plan's project, automation, flow or agent step made in a workspace goes to its card. The server's own refusals
 * still stand behind it.
 *
 * Kept only until their last importers go: `workspacePlanErrors` (tools/client/plan.ts still asks) and the rubric's
 * old constants (evals/rubric.ts and its tests); then this module is deleted.
 *
 * @module assistant/plan/workspace-plan-rules
 */
import { DEPLOYMENT_AUTOMATION_CREATES } from '../../plan-step/deployment-shared.js';
import { SHARED_UNTIL_SWITCHED } from '../session/workspace-sharing.js';
import type { AssistantRunContext } from '../types.js';
import type { VocPlan } from './schema.js';

/** The plan writes and direct writes the sharing rule refused before 8.00.00, and its refusal text. Nothing reads
 *  them to refuse any more: kept only for evals/rubric.ts and its tests (their old cases), then deleted. */
export const SHARED_PLAN_WRITES: readonly string[] = ['create_project', ...DEPLOYMENT_AUTOMATION_CREATES];
export const SHARED_DIRECT_WRITES: readonly string[] = [...SHARED_PLAN_WRITES, 'create_participant_list', 'add_participants'];
export const SHARED_REFUSAL = `${SHARED_UNTIL_SWITCHED} Tell the user that this cannot be done in this workspace, and `
  + 'why, in those words; do not propose it again here.';

type PlanError = { step: string; field: string; message: string };

/** Every step of `plan` its workspace refuses: none (the plan and the run are unread, kept for the caller's shape). */
export function workspacePlanErrors(_plan: VocPlan, _ctx: Pick<AssistantRunContext, 'claims'>): PlanError[] {
  return [];
}
