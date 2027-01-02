/**
 * One plan step, end to end, over injected deps (handler.ts wires the real
 * ones). Never throws: every failure is a `failed` result with client-safe
 * text, so the conductor records it and offers its one retry (agents/conductor/plan_execution.py). Every
 * answer carries `model_calls` — the Converse calls made through `deps`
 * (free-field fills, think-step rounds) — for the plan's model-call cap.
 */
import { attributeFrom } from '../lib/usage-meter.js';
import { DEFAULT_PLAN_DAYS } from '../assistant/plan/write-requests.js';
import type { WriteEnv } from '../assistant/plan/write-routes.js';
import { isAdminCaller } from '../assistant/runtime/event.js';
import { profiledModelId } from '../bedrock/model-profile.js';
import { checkedStart } from '../bedrock/model-fallback.js';
import { NO_MODEL } from '../bedrock/model-pick.js';
import { NoModelAvailableError } from '../assistant/runtime/errors.js';
import { ProjectAccessLedger } from '../assistant/tools/project-access.js';
import { lazyReadScope, type LazyReadScope } from '../assistant/tools/read-scope.js';
import { workspaceLiveCheck } from '../assistant/session/workspace-member.js';
import { describeToolError } from '../assistant/tools/errors.js';
import type { PageContext } from '../assistant/contract.js';
import type { AssistantRunContext, CallerClaims } from '../assistant/types.js';
import type { RunLimits } from '../assistant/runtime/run.js';
import { failed, finalFailure, planStepEventSchema, type PlanStepAnswer, type PlanStepEvent, type PlanStepResult } from './event.js';
import { AGENT_WORKER_DEFAULT, PLAN_STEP_SURFACE, type PlanStepDeps } from './deps.js';
import { runThinkStep } from './think.js';
import { runWriteStep } from './write-step.js';

/** The claims the domain APIs see: exactly the event's, nothing added. */
function claimsOf(event: PlanStepEvent): CallerClaims {
  const { sub, ...rest } = event.claims;
  const optional = (key: keyof typeof rest) => (rest[key] === undefined || rest[key] === '' ? {} : { [key]: rest[key] });
  return {
    sub,
    ...optional('cognito:username'),
    ...optional('cognito:groups'),
    ...optional('voc:acting_subject'),
    ...optional('voc:principal'),
    ...optional('voc:workspace'),
  };
}

function envOf(event: PlanStepEvent, claims: CallerClaims): WriteEnv {
  return {
    days: event.env?.days ?? DEFAULT_PLAN_DAYS,
    ...(event.env?.response_language === undefined ? {} : { responseLanguage: event.env.response_language }),
    ...(event.env?.date_basis === 'review' ? { dateBasis: 'review' } : {}),
    ...(claims['cognito:username'] === undefined ? {} : { author: claims['cognito:username'] }),
    // Stable per step, so a retried document edit is the same edit (shared/document_history.py).
    editId: `${event.plan_id}-${event.step.id}`,
  };
}

/**
 * The run context the catalogue's read tools expect, for a plan acting as its approver; `readScope` is its
 * membership of the step's workspace, checked when a read tool first asks (assistant/tools/read-scope.ts).
 */
function readContext(claims: CallerClaims, isAdmin: boolean, modelId: string, env: WriteEnv,
  run: { limits: RunLimits; readScope: LazyReadScope }): AssistantRunContext {
  const { limits, readScope } = run;
  const page: PageContext = { kind: 'other', path: '/agents' };
  return {
    claims, isAdmin, page, modelId, readScope,
    props: { page, days: env.days, ...(env.dateBasis === undefined ? {} : { dateBasis: env.dateBasis }) },
    // A plan step has no client stream: tool progress events (STEP_*, navigation chips) go nowhere.
    emit: () => {},
    projectAccess: new ProjectAccessLedger(),
    // A tool waiting on a background job (analyze_scraper_url) stops before this Lambda is cut off.
    ...(limits.deadlineMs === undefined ? {} : { deadlineMs: limits.deadlineMs }),
  };
}

function memo(load: () => Promise<string>): () => Promise<string> {
  const cell: { value?: Promise<string> } = {};
  return () => {
    cell.value ??= load();
    return cell.value;
  };
}

async function dispatch(deps: PlanStepDeps, event: PlanStepEvent, limits: RunLimits): Promise<PlanStepResult> {
  const claims = claimsOf(event);
  // Every model call of the step counts to the workspace the plan was approved in (lib/usage-meter.ts).
  attributeFrom(claims);
  const isAdmin = isAdminCaller(claims);
  const env = envOf(event, claims);
  // The approver's e2e profile rides the claims the conductor built from Cognito (bedrock/model-profile.ts). The model
  // check judges the model sent (the profile applied): its walk's first, or the step refused before any model call.
  const modelId = memo(async () => {
    const workspace = claims['voc:workspace'];
    const asked = profiledModelId(await deps.resolveModel(workspace), claims['cognito:groups'], PLAN_STEP_SURFACE);
    const first = checkedStart(asked, await deps.checkVerdicts(workspace), PLAN_STEP_SURFACE, AGENT_WORKER_DEFAULT);
    if (first === undefined) throw new NoModelAvailableError();
    return first;
  });
  const { step } = event;
  if (step.kind === 'wait') return finalFailure('A wait step is run by the plan runtime, not by voc-plan-step.');
  if (step.kind === 'think') {
    const context = Object.values(event.think_outputs).join('\n\n');
    // Fresh, when a read tool first asks in this step: a removed member's plan reads none of the workspace's rows, and a
    // step that reads nothing makes no membership read.
    const readScope = lazyReadScope(deps.membership, claims);
    const id = await modelId();
    // And again before each of its tool rounds (7.615.00): a workspace deleted mid-step is read no further.
    const ctx = { ...readContext(claims, isAdmin, id, env, { limits, readScope }),
      ...workspaceLiveCheck(deps.membership, claims) };
    return runThinkStep(deps, { step, ctx, context, modelId: id });
  }
  // A write step never gets the board identity: its claims are the event's, and no email ever joins them.
  return runWriteStep({ ...deps, boardIdentity: undefined }, { event: { ...event, step }, claims, isAdmin, env, modelId });
}

/** `deps` with its Converse calls counted. */
function counted(deps: PlanStepDeps): { deps: PlanStepDeps; calls: () => number } {
  const tally = { calls: 0 };
  return {
    deps: {
      invoke: (call, claims) => deps.invoke(call, claims),
      catalogue: deps.catalogue,
      resolveModel: (workspace) => deps.resolveModel(workspace),
      checkVerdicts: (workspace) => deps.checkVerdicts(workspace),
      lookupStoreApp: (platform, id) => deps.lookupStoreApp(platform, id),
      ...(deps.membership === undefined ? {} : { membership: deps.membership }),
      ...(deps.boardIdentity === undefined ? {} : { boardIdentity: deps.boardIdentity }),
      converse: (command) => {
        tally.calls += 1;
        return deps.converse(command);
      },
    },
    calls: () => tally.calls,
  };
}

async function outcome(raw: unknown, deps: PlanStepDeps, limits: RunLimits): Promise<PlanStepResult> {
  const parsed = planStepEventSchema.safeParse(raw);
  if (!parsed.success) return finalFailure('The plan step event is invalid.');
  try {
    return await dispatch(deps, parsed.data, limits);
  } catch (error) {
    // No model of the step's walk passes the model check: a retry would meet it again, so it is final, in its words.
    if (error instanceof NoModelAvailableError) return finalFailure(NO_MODEL);
    return failed(describeToolError(error));
  }
}

export async function runPlanStep(raw: unknown, deps: PlanStepDeps, limits: RunLimits = {}): Promise<PlanStepAnswer> {
  const counter = counted(deps);
  const result = await outcome(raw, counter.deps, limits);
  return { ...result, model_calls: counter.calls() };
}
