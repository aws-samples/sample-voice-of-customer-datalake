/**
 * What a plan step needs from the outside, injected so every path runs in
 * tests with stubs (no module mocking, no AWS):
 *
 *   - `invoke`: one route on a domain function as the step's claims, ANY method
 *     (writes too) — the plan-step write invoker; reads of think-step tools go
 *     through the catalogue's own read-only invoker instead;
 *   - `catalogue`: the assistant tool catalogue (tool definitions exist once);
 *   - `converse` + `resolveModel`: Bedrock Converse on the `agent_worker` surface;
 *   - `lookupStoreApp`: does an App Store id / Google Play package exist (create_app_connector, #38);
 *   - `membership`: the approver's membership of the step's workspace (a think step's direct reads, and an
 *     automation create's check: plan-step/deployment-shared.ts);
 *   - `boardIdentity`: the approver's verified email and the app pool's issuer, from Cognito at the call, for a think
 *     step's `search_feature_requests` only (board-identity.ts).
 */
import { ConverseCommand, type ConverseCommandOutput, type Message, type SystemContentBlock, type Tool } from '@aws-sdk/client-bedrock-runtime';
import type { AssistantToolDefinition, CallerClaims } from '../assistant/types.js';
import type { ApiCall } from '../assistant/tools/internal-api.js';
import { capOutputTokens } from '../bedrock/custom-models.js';
import { invocationModelId } from '../bedrock/model-override.js';
import type { Verdicts } from '../bedrock/model-pick.js';
import type { StoreLookupFn } from '../assistant/tools/client/store-app-check.js';
import type { WorkspaceMembership } from '../assistant/session/workspace-member.js';
import type { BoardIdentity } from './board-identity.js';

export interface PlanStepDeps {
  invoke(call: ApiCall, claims: CallerClaims): Promise<unknown>;
  catalogue: readonly AssistantToolDefinition[];
  converse(command: ConverseCommand): Promise<ConverseCommandOutput>;
  /** The `agent_worker` model (admin override, else the surface default): the picks of `workspace` (the plan's, from
   *  the step's claims; 8.00.00) over the deployment's default, or the deployment's with none. */
  resolveModel(workspace?: string): Promise<string>;
  /**
   * The model check's verdicts (bedrock/model-override.ts checkVerdicts, read with the model settings on their cache);
   * undefined: no check yet, every model usable. The step's model walks them (run-step.ts).
   */
  checkVerdicts(workspace?: string): Promise<Verdicts>;
  lookupStoreApp: StoreLookupFn;
  /**
   * The approver's membership of the workspace the step names, checked at its start before a think step's tools read
   * a workspace's rows (assistant/tools/read-scope.ts); absent (no WORKSPACES_TABLE): a named workspace is refused.
   */
  membership?: WorkspaceMembership;
  /**
   * The approver's board claims, asked of Cognito at the call (board-identity.ts), for a think step's
   * `search_feature_requests` only (think.ts); never a write step's. Absent (no USER_POOL_ID): that tool answers that
   * the boards are unavailable in the step.
   */
  boardIdentity?: BoardIdentity;
}

/** The step agents' surface in the admin model picker (shared/model_config.py). */
export const PLAN_STEP_SURFACE = 'agent_worker';

/** shared/model_config.py SURFACE_DEFAULTS['agent_worker'] (Sonnet 5.5): its pick's default, its walk's home line. */
export const AGENT_WORKER_DEFAULT = 'global.anthropic.claude-sonnet-5-5';

export interface ConverseRequest {
  modelId: string;
  system: string;
  messages: Message[];
  maxTokens: number;
  tools?: Tool[];
}

/**
 * One Converse command. No `temperature` and no thinking budget: the current
 * allowlisted models reject both (docs: shared/converse.py), and the older ones
 * run fine without.
 */
export function converseCommand(request: ConverseRequest): ConverseCommand {
  const system: SystemContentBlock[] = [{ text: request.system }];
  return new ConverseCommand({
    modelId: invocationModelId(request.modelId),
    system,
    messages: request.messages,
    inferenceConfig: { maxTokens: capOutputTokens(request.modelId, request.maxTokens) },
    ...(request.tools === undefined || request.tools.length === 0 ? {} : { toolConfig: { tools: request.tools } }),
  });
}

