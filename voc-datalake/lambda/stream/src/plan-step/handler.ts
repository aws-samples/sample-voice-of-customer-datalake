/**
 * `voc-plan-step` Lambda handler (Node.js 26, ARM64; bundled by esbuild from
 * THIS file — `lambda/stream/src/plan-step/handler.ts`, export `handler`).
 * Invoked directly by the plan conductor (VocProcessingStack) once per `write`
 * or `think` step; never behind API Gateway. See event.ts for the contract and
 * write-step.ts / think.ts for what a step does.
 *
 * Environment:
 *   METRICS_FUNCTION, PROJECTS_FUNCTION, FEEDBACK_FORMS_FUNCTION, SETTINGS_FUNCTION,
 *   SCRAPERS_FUNCTION, MEMORY_FUNCTION, AGENTS_FUNCTION, USERS_FUNCTION,
 *   INTEGRATIONS_FUNCTION, FEEDBACK_EDIT_FUNCTION — domain functions it invokes
 *     as the approver (writes and the think steps' reads);
 *   AGGREGATES_TABLE — the model picker's settings (surface `agent_worker`) and
 *     get_source_run;
 *   BEDROCK_INFERENCE_SCOPE — `eu` maps `global.` model ids to `eu.` profiles;
 *   FEEDBACK_TABLE (optional) — search_feedback in think steps;
 *   WORKSPACES_TABLE (optional) — the approver's membership of the step's workspace, before a think step reads a
 *     workspace's rows, and the workspace's slug before an automation create (without it, a named workspace is
 *     refused).
 */
import { DynamoDBClient } from '@aws-sdk/client-dynamodb';
import { LambdaClient } from '@aws-sdk/client-lambda';
import { DynamoDBDocumentClient } from '@aws-sdk/lib-dynamodb';
import { z } from 'zod';
import { meteredConverse } from '../bedrock/converse-stream.js';
import { resetAttribution } from '../lib/usage-meter.js';
import { CHAT_SURFACE_DEFAULT } from '../bedrock/model-fallback.js';
import { resolveModelOverride } from '../bedrock/model-override.js';
import { getDefaultCatalogue } from '../assistant/tools/catalogue.js';
import { createWorkspaceMembership } from '../assistant/session/workspace-member.js';
import { functionNamesFromEnv, invokeDomainRoute } from '../assistant/tools/internal-api.js';
import { PLAN_STEP_SURFACE, type PlanStepDeps } from './deps.js';
import { createDeploymentFreeze, emitLine, warnLine } from '../assistant/runtime/deployment-freeze.js';
import { createWorkspaceSharing } from '../assistant/session/workspace-sharing.js';
import { lookupStoreApp } from '../tools/store-app-lookup.js';
import type { PlanStepAnswer } from './event.js';
import { runPlanStep } from './run-step.js';
import { invocationDeadlineMs } from '../lib/lambda-deadline.js';

/** shared/model_config.py SURFACE_DEFAULTS['agent_worker'] (Sonnet 5.5, the chat default too). */
const AGENT_WORKER_DEFAULT = CHAT_SURFACE_DEFAULT;

/** voc-plan-step's Lambda timeout is 300 s: a Bedrock request never outlives it. */
const PLAN_STEP_BEDROCK_TIMEOUT_MS = 300_000;

const docClient = DynamoDBDocumentClient.from(new DynamoDBClient({}));
const lambdaClient = new LambdaClient({ maxAttempts: 2 });
const functionNames = functionNamesFromEnv();
const AGGREGATES_TABLE = process.env.AGGREGATES_TABLE ?? '';
const WORKSPACES_TABLE = process.env.WORKSPACES_TABLE ?? '';
const logIdsSchema = z.object({ plan_id: z.string().max(32), step: z.object({ id: z.string().max(8) }) });
// The move into default (the route split, slice D): the freeze row and, with none, the cut-over's mark, read as the
// chat stream reads them (one answer kept 30 s, the move sticky once seen; lib/stacks/plan-step-lambda.ts holds the
// reads). Once moved, a plan's agents steps send the plan's own workspace (its approval's, default's) as the header,
// and the shared rule and its sentence read the move.
/** The service an unreadable freeze is counted under here (lib/stacks/plan-step-lambda.ts, the function's base name;
 *  lib/stacks/dlq-alarms.ts names it among the freeze alarm's services). */
const FREEZE_METRIC_SERVICE = 'voc-plan-step';
const deploymentFreeze = createDeploymentFreeze(docClient, WORKSPACES_TABLE, () => Date.now(), warnLine, emitLine,
  FREEZE_METRIC_SERVICE);
const moved = async (): Promise<boolean> => (await deploymentFreeze.moveState())?.moved === true;

/** The step's dependencies, exported for the wiring tests (handler.move.test.ts). */
export const deps: PlanStepDeps = {
  invoke: async (call, claims) => invokeDomainRoute(lambdaClient, functionNames, call, claims, await moved()),
  get catalogue() {
    return getDefaultCatalogue();
  },
  // Metered: its bedrock_usage line (lib/usage-meter.ts).
  converse: (command) => meteredConverse(command, PLAN_STEP_BEDROCK_TIMEOUT_MS),
  resolveModel: async () => (await resolveModelOverride(docClient, AGGREGATES_TABLE, PLAN_STEP_SURFACE)) ?? AGENT_WORKER_DEFAULT,
  lookupStoreApp,
  // The approver's membership of the step's workspace (a think step's direct reads: assistant/tools/read-scope.ts).
  ...(WORKSPACES_TABLE ? { membership: createWorkspaceMembership(docClient, WORKSPACES_TABLE) } : {}),
  // Whether it still shares the deployment's data (an automation create's refusal: plan-step/deployment-shared.ts).
  ...(WORKSPACES_TABLE
    ? { sharing: createWorkspaceSharing(docClient, WORKSPACES_TABLE, undefined, () => deploymentFreeze.moveState()) }
    : {}),
};

export async function handler(event: unknown, context?: unknown): Promise<PlanStepAnswer> {
  // Nothing of the last invocation's workspace: the step's claims attribute this one (run-step.ts).
  resetAttribution();
  const deadlineMs = invocationDeadlineMs(context, Date.now());
  const result = await runPlanStep(event, deps, deadlineMs === undefined ? {} : { deadlineMs });
  // Ids and kinds only — never arguments, outputs or claims.
  const ids = logIdsSchema.safeParse(event);
  console.log(JSON.stringify({ event: 'plan_step', ...(ids.success ? { plan: ids.data.plan_id, step: ids.data.step.id } : {}), status: result.status }));
  return result;
}
