/**
 * @fileoverview REST executors for the `agents` pack write tools, through the
 * agents / workflows API clients (the user's own token; the agents Lambda
 * enforces admin-only and its own limits). A stale `update_workflow`
 * (`expected_revision` behind the stored one, 409) is reported to the model so
 * it re-reads and rebuilds instead of retrying blindly; (7.52.00) one refused
 * because other automations run the flow (409 `shared_flow`) names them, and the
 * model asks the user before it proposes the save again with `confirm_shared`.
 *
 * @module assistant/approvals/agentExecutors
 */
import { agentsApi } from '../../api/agentsApi'
import { apiErrorStatus } from '../../api/apiErrorStatus'
import { isSharedFlowRefusal, usedByOf, workflowsApi } from '../../api/workflowsApi'
import { invalidateKeys, keysFor } from './invalidation'
import { ApiError } from '../../lib/errors'
import { SHARED_UNTIL_SWITCHED_CODE, automationRefusedNow, sharedUntilSwitchedText } from '../../workspace/sharedUntilSwitched'
import { StaleApprovalError } from './shown'
import type { WriteToolExecutionContext } from '../types'
import type {
  AgentActionArgs, CancelAgentRunArgs, CreateAgentArgs, CreateWorkflowArgs, DuplicateWorkflowArgs, UpdateAgentArgs,
  UpdateWorkflowArgs,
} from './agentSchemas'

export const STALE_WORKFLOW_MESSAGE = 'A newer revision of this workflow was saved since you read it; nothing was saved. '
  + 'Read it again with get_workflow, rebuild the change on top of it and propose update_workflow with the new revision.'

export async function createAgent(args: CreateAgentArgs, ctx: WriteToolExecutionContext) {
  // As the Agents page's dialog: in a workspace that still shares the deployment's data the automation would be the
  // deployment's, and its call carries no workspace for the server to refuse (3g3-ui-agents).
  // The server's refusal's shape, so the card and the model read the same sentence (safeError.ts).
  if (await automationRefusedNow(ctx.queryClient)) throw new ApiError(400, sharedUntilSwitchedText(), SHARED_UNTIL_SWITCHED_CODE)
  const agent = await agentsApi.create(args)
  void invalidateKeys(ctx.queryClient, keysFor.agents())
  return { summary: `Created agent "${agent.name}" (${agent.agent_id}), disabled.`, data: { agent_id: agent.agent_id } }
}

export async function updateAgent(args: UpdateAgentArgs, ctx: WriteToolExecutionContext) {
  await agentsApi.update(args.agent_id, args.updates)
  void invalidateKeys(ctx.queryClient, keysFor.agent(args.agent_id))
  return { summary: `Updated agent ${args.agent_id} (${Object.keys(args.updates).join(', ')}): ${args.change_summary}` }
}

export async function enableAgent(args: AgentActionArgs, ctx: WriteToolExecutionContext) {
  await agentsApi.enable(args.agent_id)
  void invalidateKeys(ctx.queryClient, keysFor.agent(args.agent_id))
  return { summary: `Enabled agent ${args.agent_id}; its triggers now wake it.` }
}

export async function disableAgent(args: AgentActionArgs, ctx: WriteToolExecutionContext) {
  await agentsApi.disable(args.agent_id)
  void invalidateKeys(ctx.queryClient, keysFor.agent(args.agent_id))
  return { summary: `Disabled agent ${args.agent_id}; no new runs start (a run in flight finishes).` }
}

export async function runAgent(args: AgentActionArgs, ctx: WriteToolExecutionContext) {
  try {
    const run = await agentsApi.run(args.agent_id)
    void invalidateKeys(ctx.queryClient, keysFor.agent(args.agent_id))
    return { summary: `Started run ${run.run_id} of agent ${args.agent_id}; follow it in the agent's Runs tab.`, data: { run_id: run.run_id } }
  } catch (error) {
    if (apiErrorStatus(error) === 409) throw new StaleApprovalError(`Agent ${args.agent_id} already has a run in progress; nothing was started.`)
    throw error
  }
}

export async function cancelAgentRun(args: CancelAgentRunArgs, ctx: WriteToolExecutionContext) {
  const run = await agentsApi.cancelRun(args.agent_id, args.run_id)
  void invalidateKeys(ctx.queryClient, keysFor.agent(args.agent_id))
  return { summary: `Run ${args.run_id} is now ${run.status}; work already written to its project stays.` }
}

/** A create's only 409 (agents_handler `_create_from`): a new engineering flow where the module is not deployed. */
const ENGINEERING_CREATE_OFF = 'Engineering flows are created only where the engineering module is deployed; nothing '
  + 'was created.'

/** A new workflow's write: the server's only 409 for it means the deployment has no engineering module. */
const engineeringOffOn409 = (message: string) => (error: unknown): never => {
  if (apiErrorStatus(error) === 409) throw new StaleApprovalError(message)
  throw error
}

export async function createWorkflow(args: CreateWorkflowArgs, ctx: WriteToolExecutionContext) {
  // The card checks the module first; this 409 means the app and the server disagree about it.
  const view = await workflowsApi.create(args.definition).catch(engineeringOffOn409(ENGINEERING_CREATE_OFF))
  void invalidateKeys(ctx.queryClient, keysFor.workflows())
  return { summary: `Created workflow "${view.name}" (${view.workflow_id}, revision ${view.revision}).`, data: { workflow_id: view.workflow_id } }
}

/**
 * (7.52.00) A save refused because other automations run the flow (409 `shared_flow`): nothing was saved. `names`: the
 * automations, when they could be read.
 */
export function sharedWorkflowMessage(names: readonly string[]): string {
  const who = names.length === 0 ? 'Other automations run this flow' : `Other automations run this flow (${names.join(', ')})`
  return `${who}; nothing was saved. Tell the user the change would reach each of them from its next run, and only if `
    + 'they agree to change it for all of them, propose update_workflow again with confirm_shared: true (or duplicate_workflow '
    + 'to change a copy instead).'
}

/** The automations that run the workflow, by name (none when the read fails: the refusal is still reported). */
async function automationNames(workflowId: string): Promise<string[]> {
  try {
    const { workflow } = await workflowsApi.get(workflowId)
    return usedByOf(workflow).automations.map((automation) => automation.name)
  } catch {
    return []
  }
}

export async function updateWorkflow(args: UpdateWorkflowArgs, ctx: WriteToolExecutionContext) {
  try {
    const view = await workflowsApi.save(args.workflow_id, args.definition, args.expected_revision,
      { confirmShared: args.confirm_shared === true })
    void invalidateKeys(ctx.queryClient, keysFor.workflows())
    return { summary: `Saved workflow ${args.workflow_id} as revision ${view.revision}: ${args.change_summary}`, data: { revision: view.revision } }
  } catch (error) {
    if (isSharedFlowRefusal(error)) throw new StaleApprovalError(sharedWorkflowMessage(await automationNames(args.workflow_id)))
    if (apiErrorStatus(error) === 409) throw new StaleApprovalError(STALE_WORKFLOW_MESSAGE)
    throw error
  }
}

/**
 * The duplicate's only 409: a copy of an engineering flow where the deployment has no engineering module
 * (agents_handler `_create_from`; the store's `create_workflow` raises no conflict of its own, a new id each time).
 */
const ENGINEERING_COPY_OFF = 'Engineering flows are copied only where the engineering module is deployed; nothing was '
  + 'created (the flow itself still opens and saves).'

export async function duplicateWorkflow(args: DuplicateWorkflowArgs, ctx: WriteToolExecutionContext) {
  const view = await workflowsApi.duplicate(args.workflow_id, args.name).catch(engineeringOffOn409(ENGINEERING_COPY_OFF))
  void invalidateKeys(ctx.queryClient, keysFor.workflows())
  return { summary: `Copied workflow ${args.workflow_id} to "${view.name}" (${view.workflow_id}).`, data: { workflow_id: view.workflow_id } }
}
