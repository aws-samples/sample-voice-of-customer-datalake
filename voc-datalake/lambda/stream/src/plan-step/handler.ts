/**
 * `voc-plan-step` Lambda handler (Node.js 26, ARM64; bundled by esbuild from
 * THIS file — `lambda/stream/src/plan-step/handler.ts`, export `handler`).
 * Invoked directly by the plan conductor (VocProcessingStack) once per `write`
 * or `think` step; never behind API Gateway. See event.ts for the contract and
 * write-step.ts / think.ts for what a step does.
 *
 * Environment:
 *   METRICS_FUNCTION, PROJECTS_FUNCTION, FEEDBACK_FORMS_FUNCTION, SETTINGS_FUNCTION,
 *   SCRAPERS_FUNCTION, MEMORY_FUNCTION, AGENTS_FUNCTION, INTEGRATIONS_FUNCTION,
 *   FEEDBACK_EDIT_FUNCTION, and (8.00.00, think steps' reads only) RADAR_FUNCTION and
 *   ENGAGEMENT_FUNCTION — domain functions it invokes as the approver (writes and the
 *   think steps' reads; never the Users API: lib/stacks/plan-step-lambda.ts);
 *   AGGREGATES_TABLE — the model picker's settings (surface `agent_worker`) and
 *     get_source_run;
 *   BEDROCK_INFERENCE_SCOPE — `eu` maps `global.` model ids to `eu.` profiles;
 *   FEEDBACK_TABLE (optional) — search_feedback in think steps;
 *   WORKSPACES_TABLE (optional) — the approver's membership of the step's workspace, before a think step reads a
 *     workspace's rows, and the workspace's slug before an automation create (without it, a named workspace is
 *     refused);
 *   USER_POOL_ID (optional) — the app user pool: a think step's `search_feature_requests` asks it for the approver's
 *     verified email at the call (AdminGetUser, board-identity.ts; without it the board search is unavailable).
 */
import { DynamoDBClient } from '@aws-sdk/client-dynamodb';
import { LambdaClient } from '@aws-sdk/client-lambda';
import { DynamoDBDocumentClient } from '@aws-sdk/lib-dynamodb';
import { z } from 'zod';
import { meteredConverse } from '../bedrock/converse-stream.js';
import { resetAttribution } from '../lib/usage-meter.js';
import { checkVerdicts, resolveModelOverride } from '../bedrock/model-override.js';
import { getDefaultCatalogue } from '../assistant/tools/catalogue.js';
import { createWorkspaceMembership } from '../assistant/session/workspace-member.js';
import { functionNamesFromEnv, invokeDomainRoute } from '../assistant/tools/internal-api.js';
import { AGENT_WORKER_DEFAULT, PLAN_STEP_SURFACE, type PlanStepDeps } from './deps.js';
import { lookupStoreApp } from '../tools/store-app-lookup.js';
import { cognitoAdminGetUser, createBoardIdentity } from './board-identity.js';
import type { PlanStepAnswer } from './event.js';
import { runPlanStep } from './run-step.js';
import { invocationDeadlineMs } from '../lib/lambda-deadline.js';
import { carriedRunId, withLogTags } from '../lib/log-tags.js';

/** voc-plan-step's Lambda timeout is 300 s: a Bedrock request never outlives it. */
const PLAN_STEP_BEDROCK_TIMEOUT_MS = 300_000;

const docClient = DynamoDBDocumentClient.from(new DynamoDBClient({}));
const lambdaClient = new LambdaClient({ maxAttempts: 2 });
const functionNames = functionNamesFromEnv();
const AGGREGATES_TABLE = process.env.AGGREGATES_TABLE ?? '';
const WORKSPACES_TABLE = process.env.WORKSPACES_TABLE ?? '';
const USER_POOL_ID = process.env.USER_POOL_ID ?? '';
const logIdsSchema = z.object({ plan_id: z.string().max(32), step: z.object({ id: z.string().max(8) }) });
// A plan's agents steps name the plan's own workspace (its approval's) as the header in every case
// (assistant/tools/internal-api.ts `namedWorkspace`).

/** The step's dependencies, exported for the wiring tests (handler.move.test.ts). */
export const deps: PlanStepDeps = {
  invoke: async (call, claims) => invokeDomainRoute(lambdaClient, functionNames, call, claims),
  get catalogue() {
    return getDefaultCatalogue();
  },
  // Metered: its bedrock_usage line (lib/usage-meter.ts).
  converse: (command) => meteredConverse(command, PLAN_STEP_BEDROCK_TIMEOUT_MS),
  // The plan's workspace's picks over the deployment's default (8.00.00), the deployment's for a plan made outside one.
  resolveModel: async (workspace) => (await resolveModelOverride(docClient, AGGREGATES_TABLE, PLAN_STEP_SURFACE, workspace))
    ?? AGENT_WORKER_DEFAULT,
  // The model check's verdicts, read with the model settings: a step is refused when none of its walk passes.
  checkVerdicts: (workspace) => checkVerdicts(docClient, AGGREGATES_TABLE, workspace),
  lookupStoreApp,
  // The approver's membership of the step's workspace (a think step's direct reads: assistant/tools/read-scope.ts;
  // an automation create's check: plan-step/deployment-shared.ts).
  ...(WORKSPACES_TABLE ? { membership: createWorkspaceMembership(docClient, WORKSPACES_TABLE) } : {}),
  // The approver's board identity, from Cognito at the call, for a think step's board search only (think.ts).
  ...(USER_POOL_ID ? { boardIdentity: createBoardIdentity(USER_POOL_ID, cognitoAdminGetUser) } : {}),
};

async function runHandler(event: unknown, context?: unknown): Promise<PlanStepAnswer> {
  // Nothing of the last invocation's workspace: the step's claims attribute this one (run-step.ts).
  resetAttribution();
  const deadlineMs = invocationDeadlineMs(context, Date.now());
  const result = await runPlanStep(event, deps, deadlineMs === undefined ? {} : { deadlineMs });
  // Ids and kinds only — never arguments, outputs or claims.
  const ids = logIdsSchema.safeParse(event);
  console.log(JSON.stringify({ event: 'plan_step', ...(ids.success ? { plan: ids.data.plan_id, step: ids.data.step.id } : {}), status: result.status }));
  return result;
}

/** Every console line of a step names its workspace (once its claims are read) and, for an e2e plan, its test run: the
 *  conductor's direct invoke carries no User-Agent, so the run id is the one its event carries (`test_run`, from the
 *  plan's META; lib/log-tags.ts `carriedRunId`, an invalid one dropped). */
export const handler = withLogTags(runHandler, { runIdOf: carriedRunId });
