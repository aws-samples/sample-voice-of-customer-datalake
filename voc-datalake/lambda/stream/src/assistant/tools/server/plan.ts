/**
 * Plan-mode read tools of the `core` pack (docs/assistant-plan-mode.md, the
 * integrator's deviation 3): every page can plan, without loading every pack.
 *
 *   - `plan_catalogue`: one line per tool of every pack the caller may use
 *     (name, pack, read/write, purpose, admin-only, free-text fields, "asks
 *     again", its argument names), plus the plan rules. Text only: it widens what the model KNOWS,
 *     never what this run can call.
 *   - `plan_lookup {tool, args}`: runs ONE read-only server tool of any pack the
 *     caller may use, with that tool's own input validation and the caller's
 *     claims — so a plan can be grounded in facts (ids, existing projects)
 *     before approval. Admin-only reads stay admin-only; writes are never
 *     reachable here (only `kind: 'server'` tools are).
 *   - `get_plan {plan_id}`: a plan's progress, `GET /agents/plans/{plan_id}`.
 */
import { z } from 'zod';
import { connectorPluginOf } from '../../../plugin-capabilities.js';
import {
  ADMIN_ONLY_CLIENT_TOOLS, ADMIN_ONLY_PACKS, ADMIN_ONLY_SERVER_TOOLS, TOOL_PACKS, adminRightsOf, type ToolPack,
} from '../../contract.js';
import type { AssistantRunContext, AssistantToolDefinition, ServerToolDefinition } from '../../types.js';
import type { ToolDeps } from '../deps.js';
import { AssistantToolError } from '../errors.js';
import { isRecord } from '../../../lib/is-record.js';
import { jsonResult } from '../format.js';
import { parseToolInput, toolSpec } from '../spec.js';
import {
  FREE_TEXT_FIELDS, JOB_TOOLS, NEVER_PREAPPROVABLE_TOOLS, PLAN_CONTROL_TOOLS, PLAN_FIELD_LIMITS, PLAN_ID_RE, PLAN_LIMITS,
  planWriteTools,
} from '../../plan/schema.js';
import { THINK_DEFAULT_OUTPUT } from '../../plan/outputs.js';
import { DOCUMENT_JOB_TOOLS, WAIT_DOCUMENT_OUTPUT, WAIT_OUTPUTS, WRITE_OUTPUTS } from '../../plan/step-outputs.js';
import { seg, serverTool } from './common.js';

export type CatalogueSource = () => readonly AssistantToolDefinition[];

/** Tools about plans themselves: never a plan step, never listed, never looked up. */
const PLAN_META_TOOLS: ReadonlySet<string> = new Set(['get_plan', 'plan_catalogue', 'plan_lookup', ...PLAN_CONTROL_TOOLS]);
const ADMIN_ONLY_TOOLS: ReadonlySet<string> = new Set([...ADMIN_ONLY_CLIENT_TOOLS, ...ADMIN_ONLY_SERVER_TOOLS]);
const NEVER_PREAPPROVABLE: ReadonlySet<string> = new Set(NEVER_PREAPPROVABLE_TOOLS);

/**
 * Whether the caller is an administrator in a plan: the deployment's `admins` group, in every scope, as
 * `POST /agents/plans` validates the plan (lambda/api/agents_handler.py `approve_plan`, `caller.is_admin`) and the
 * conductor re-checks the approver in Cognito before an admin-only step; never the workspace role a chat's tools
 * follow (8.00.00: a plan keeps the deployment's rule).
 */
export function planAdmin(ctx: Pick<AssistantRunContext, 'isAdmin' | 'deploymentAdmin'>): boolean {
  return adminRightsOf(ctx).deployment;
}

/** Packs a caller may plan with: every pack, admin-only packs for admins only (deviation 4). */
export function planPacksFor(isAdmin: boolean): ToolPack[] {
  return TOOL_PACKS.filter((pack) => isAdmin || !ADMIN_ONLY_PACKS.includes(pack));
}

/** A write the plan validator refuses as a step (a card-only write: plan/schema.ts CARD_ONLY_WRITE_TOOLS). */
const notAPlanWrite = (tool: AssistantToolDefinition) => tool.kind !== 'server' && !planWriteTools(tool.pack).includes(tool.name);

/** The catalogue tools a caller may plan with, in catalogue order: never a plan tool nor a card-only write (since
 *  7.269.00 their lines showed a step form the validator always refuses). */
export function plannableTools(catalogue: readonly AssistantToolDefinition[], isAdmin: boolean): AssistantToolDefinition[] {
  const packs = planPacksFor(isAdmin);
  return catalogue.filter((tool) => !PLAN_META_TOOLS.has(tool.name) && !notAPlanWrite(tool)
    && packs.includes(tool.pack)
    && (isAdmin || !ADMIN_ONLY_TOOLS.has(tool.name)));
}

const MAX_PURPOSE_CHARS = 160;

/** The first sentence of a tool's description. */
function purposeOf(tool: AssistantToolDefinition): string {
  const description = tool.spec.toolSpec?.description ?? '';
  const sentence = /^.*?[.!?](?=\s|$)/s.exec(description)?.[0] ?? description;
  return sentence.replaceAll(/\s+/g, ' ').trim().slice(0, MAX_PURPOSE_CHARS);
}

/**
 * A tool's argument names, in its schema's order, an optional one marked `?` (`{}` when it takes none): what
 * plan_lookup's `args` and a write step's `args` take, so the model need not guess them from the purpose.
 */
function argumentsOf(tool: AssistantToolDefinition): string {
  const schema: unknown = tool.spec.toolSpec?.inputSchema?.json;
  const properties = isRecord(schema) && isRecord(schema.properties) ? Object.keys(schema.properties) : [];
  const required = new Set(isRecord(schema) && Array.isArray(schema.required) ? schema.required : []);
  const names = properties.map((name) => (required.has(name) ? name : `${name}?`));
  return `{${names.join(', ')}}`;
}

/**
 * How a plan reaches `tool`, written as the call itself: a read through plan_lookup, a write as a step's write. A bare
 * `args: name, …` read like a tool of its own, and the model called read tools by their own names (the Mac's 23:31 rerun).
 */
function callOf(tool: AssistantToolDefinition): string {
  const call = `{tool: "${tool.name}", args: ${argumentsOf(tool)}}`;
  return tool.kind === 'server' ? `call: plan_lookup ${call}` : `step: {pack: "${tool.pack}", kind: "write", write: ${call}}`;
}

function catalogueLine(tool: AssistantToolDefinition): string {
  const flags = [
    tool.kind === 'server' ? 'read' : 'write',
    ...(ADMIN_ONLY_TOOLS.has(tool.name) || ADMIN_ONLY_PACKS.includes(tool.pack) ? ['admin-only'] : []),
    ...(NEVER_PREAPPROVABLE.has(tool.name) ? ['asks again at run time'] : []),
  ];
  const free = FREE_TEXT_FIELDS[tool.name];
  const freeText = free === undefined ? '' : ` | free: ${free.join(', ')}`;
  return `- ${tool.name} | ${tool.pack} | ${flags.join(', ')}${freeText} — ${purposeOf(tool)} | ${callOf(tool)}`;
}

const CHOOSING_EXAMPLE_LABEL = 'A complete choosing plan, valid as written: ';

/** One complete choosing plan, valid as written (plan-calls.test.ts runs it through validatePlan): the shape the model
 *  got wrong in the Mac's 23:31 rerun (no feature_idea produced, choose_from outside think, a {{…}} in a brief). */
const CHOOSING_EXAMPLE = {
  schema: 'voc-plan/1',
  goal: 'Example Air: a PR/FAQ for the feature its reviews support best',
  steps: [
    { id: 's1', pack: 'core', kind: 'write', title: 'Make the project', write: { tool: 'create_project', args: { name: 'Example Air feedback' } },
      produces: ['project_id'] },
    { id: 's2', pack: 'insights', kind: 'think', after: ['s1'], title: 'Pick the feature the reviews support best',
      think: { brief: 'Read the Example Air iOS reviews and pick the candidate they support best, with counts.', choose_from: [
        { id: 'refunds', feature_idea: 'Faster refunds for Example Air customers whose flights are cancelled' },
        { id: 'tracking', feature_idea: 'Live baggage tracking for Example Air customers' },
      ] }, produces: ['feature_idea', 'reason'] },
    { id: 's3', pack: 'project', kind: 'write', after: ['s2'], title: 'Write the PR/FAQ', write: { tool: 'generate_document', args: {
      project_id: '{{s1.project_id}}', doc_type: 'prfaq', title: 'Example Air: the chosen feature', feature_idea: '{{s2.feature_idea}}',
      sources: ['ExampleAir_iOS'] } }, produces: ['job_id'] },
    { id: 's4', pack: 'project', kind: 'wait', after: ['s3'], title: 'Wait for the PR/FAQ',
      wait: { for: 'project_job', project_id: '{{s1.project_id}}', job_id: '{{s3.job_id}}' } },
  ],
};

const IMPORT_EXAMPLE_LABEL = 'A complete import, valid as written: ';

/** One import and its wait, valid as written (plan-slips.test.ts runs it through validatePlan): the wait's shape, which
 *  the model got wrong in the Mac's Haiku eval at 7.269.00 (`wait.for` with an invalid discriminator). */
/** The example's source: the App Store connector plugin (its manifest's `connectors.kind`, never a spelled id). */
const APP_STORE_SOURCE = connectorPluginOf('app_store') ?? 'app_store_source';
const IMPORT_EXAMPLE = {
  schema: 'voc-plan/1',
  goal: 'Example Air: its App Store reviews imported',
  steps: [
    { id: 's1', pack: 'scrapers', kind: 'write', title: 'Import every configured App Store app',
      write: { tool: 'run_source', args: { source: APP_STORE_SOURCE } }, produces: ['execution_id'] },
    { id: 's2', pack: 'scrapers', kind: 'wait', after: ['s1'], title: 'Wait for the App Store import',
      wait: { for: 'source_run', source: APP_STORE_SOURCE, execution_id: '{{s1.execution_id}}' } },
  ],
};

/** Said once, above the tool list: how a plan reaches each kind of tool. */
const REACH_RULE = 'Read tools are reached only through plan_lookup, as each read line\u2019s call shows; '
  + 'a write tool only as a plan step\u2019s write.';

/** `tool (out, …)` for every write that records an output, in the catalogue's order. */
function writeOutputsLine(): string {
  return Object.entries(WRITE_OUTPUTS).filter(([, names]) => names.length > 0)
    .map(([tool, names]) => `${tool} (${names.join(', ')})`).join('; ');
}

/** `kind (out, …)` for every wait kind. */
function waitOutputsLine(): string {
  return Object.entries(WAIT_OUTPUTS).map(([kind, names]) => `${kind} (${names.join(', ')})`).join('; ');
}

const PLAN_RULES = [
  'Plan rules (voc-plan/1): steps {id: "s1".., pack, kind, title, after?: [ids], produces?: [output names]}. '
    + `A title is a short label of at most ${PLAN_FIELD_LIMITS.titleChars} characters (a longer one is refused): put details in the brief or the arguments.`,
  `kind "write" {write: {tool, args}} — one write tool of the step's pack (at most ${PLAN_LIMITS.writes});`,
  `kind "wait" {wait: {for: source_run {source, execution_id} | project_job {project_id, job_id} | scraper_run {scraper_id, execution_id}`
    + ' | agent_run {agent_id, run_id: "{{sN.run_id}}" of a run_agent step this one runs after, agent_id exactly that step\'s}}}'
    + ` (at most ${PLAN_LIMITS.waits});`,
  `kind "think" {think: {brief}} — a read-only agent with its pack's read tools; its result text is the output "${THINK_DEFAULT_OUTPUT}" unless produces names it (at most ${PLAN_LIMITS.thinks}). `
    + 'A brief is written out: no {{\u2026}} inside it (the agent reads the feedback with its read tools; it does not see '
    + 'earlier steps\u2019 outputs).',
  'To let a think step pick among options you write out, add choose_from INSIDE think: think: {brief, choose_from: [{id: "refunds", feature_idea: "..."}, ...]} '
    + `(${PLAN_FIELD_LIMITS.candidatesMin}-${PLAN_FIELD_LIMITS.candidatesMax} candidates, ids a-z 0-9 _, each a feature_idea and/or custom_instructions, `
    + 'every one shown to the user and approved as written); the step must produce the field every candidate carries '
    + '(produces: ["feature_idea"], and/or "custom_instructions"; also choice, reason), '
    + 'and {{sN.feature_idea}} may fill only generate_document.feature_idea, {{sN.custom_instructions}} only '
    + 'generate_personas.custom_instructions (the picked candidate\u2019s own text, never the model\u2019s).',
  `${CHOOSING_EXAMPLE_LABEL}${JSON.stringify(CHOOSING_EXAMPLE)}`,
  `${IMPORT_EXAMPLE_LABEL}${JSON.stringify(IMPORT_EXAMPLE)}`,
  `At most ${PLAN_LIMITS.jobs} write steps that start a background job (${JOB_TOOLS.join(', ')}): a plan with more is refused.`,
  `At most ${PLAN_LIMITS.steps} steps. Arg values: literals (shown to the user and approved as-is), "{{s2.project_id}}" `
    + '(an output of a step this one runs after), or "{{free}}" (only on a free: field; written at run time).',
  `A step's produces names only outputs it records (any other is refused). A write records: ${writeOutputsLine()}. `
    + 'create_app_connector\u2019s source_platform is the source its reviews are stored under. '
    + `A wait records: ${waitOutputsLine()}. A job write records its job_id only: the document a `
    + `${DOCUMENT_JOB_TOOLS.join(', ')} job writes is the ${WAIT_DOCUMENT_OUTPUT} of the project_job wait on that job_id `
    + `(that wait produces ["${WAIT_DOCUMENT_OUTPUT}"]). So a PRD builds on the plan\u2019s PR/FAQ: generate_document prd with `
    + 'document_ids ["{{sN.document_id}}"], sN the PR/FAQ job\u2019s wait; build_prototype with source_prfaq_id and source_prd_id '
    + 'from those waits.',
  'Scope every generation job to the plan\u2019s subject with LITERALS the user approves: generate_personas.custom_instructions, '
    + 'generate_document.feature_idea and merge_documents.instructions are never "{{free}}" or a step reference — write them '
    + 'out (e.g. custom_instructions "Example Air customers, from Example Air reviews only"), and pin the job\u2019s feedback with '
    + 'sources: an app connector imports as "<app_name>_iOS" / "<app_name>_Android" (its app_name argument, exactly), '
    + 'so a connector with app_name "ExampleAir" is sources ["ExampleAir_iOS"]; a web_reviews connector imports as '
    + '"web_<site>_<app_name>" (its app_name lower-cased, other characters as "_"), so app_name "Example Air" on '
    + 'https://www.trustpilot.com/review/www.example-air.com is sources ["web_trustpilot_example_air"]. '
    + 'When the plan creates the connector, let its step produce source_platform and reference it instead, one per connector '
    + '(the connector step s1: sources ["{{s1.source_platform}}"]). '
    + 'Without sources a job reads every source the user can see.',
].join('\n');

/** What plan_catalogue lists for this conversation: the plannable tools, without web_search while web search is off
 * (plan_lookup refuses it then, so listing it only invites a lookup that fails). */
function catalogueFor(catalogue: readonly AssistantToolDefinition[], ctx: AssistantRunContext): AssistantToolDefinition[] {
  return plannableTools(catalogue, planAdmin(ctx)).filter((tool) => tool.name !== 'web_search' || ctx.props.useWebSearch === true);
}

function catalogueTool(catalogue: CatalogueSource): ServerToolDefinition {
  return serverTool('plan_catalogue', 'core', toolSpec(
    'plan_catalogue',
    'Every tool of every page you may plan with, one line each (name | pack | read/write | flags | free-text fields '
      + '— purpose | how a plan reaches it: a read\u2019s plan_lookup call, a write\u2019s step, with its argument names, "?" an '
      + 'optional one), the plan rules, one complete choosing plan and one complete import. Call it first for a request with several steps across '
      + 'pages; tools listed here exist even when this page does not load them. A write made only on its own card is '
      + 'never a plan step, so it is not listed here.',
    {},
  ), (input, ctx) => {
    parseToolInput(z.object({}).strict(), input);
    const lines = catalogueFor(catalogue(), ctx).map(catalogueLine);
    return Promise.resolve({ content: `${PLAN_RULES}\n\n${REACH_RULE}\nTools:\n${lines.join('\n')}` });
  });
}

const lookupInput = z.object({ tool: z.string().min(1).max(64), args: z.record(z.string(), z.unknown()).optional() }).strict();

/** The read tool `name` this caller may run through plan_lookup, else a refusal. */
function lookupTarget(catalogue: CatalogueSource, name: string, ctx: AssistantRunContext): ServerToolDefinition {
  const tool = plannableTools(catalogue(), planAdmin(ctx)).find((candidate) => candidate.name === name);
  if (tool?.kind !== 'server') {
    throw new AssistantToolError('invalid_input', `${name} is not a read tool you may use; plan_catalogue lists them.`);
  }
  if (tool.name === 'web_search' && ctx.props.useWebSearch !== true) {
    throw new AssistantToolError('not_permitted', 'Web search is off for this conversation.');
  }
  return tool;
}

function lookupTool(catalogue: CatalogueSource): ServerToolDefinition {
  return serverTool('plan_lookup', 'core', toolSpec(
    'plan_lookup',
    'Run one READ tool of any page (from plan_catalogue) to resolve a fact a plan needs before approval, e.g. '
      + 'list_scrapers, get_project, find_app_store_app. `args` are that tool\u2019s own arguments: the names its '
      + 'plan_catalogue line lists after "args:" ("?" marks an optional one). Never writes.',
    {
      tool: { type: 'string', maxLength: 64, description: 'A read tool name from plan_catalogue.' },
      args: { type: 'object', description: 'That tool\u2019s arguments.' },
    },
    ['tool'],
  ), async (input, ctx) => {
    const { tool, args } = parseToolInput(lookupInput, input);
    return lookupTarget(catalogue, tool, ctx).execute(args ?? {}, ctx);
  });
}

/** A plan id argument (get_plan, cancel_plan). */
export const planIdSchema = z.string().regex(PLAN_ID_RE, 'a plan id (pl_ + 12 hex)');
const getPlanInput = z.object({ plan_id: planIdSchema }).strict();

function getPlanTool(deps: ToolDeps): ServerToolDefinition {
  return serverTool('get_plan', 'core', toolSpec(
    'get_plan',
    'Progress of an approved plan: its status and each step\u2019s status, outputs (ids; a think step\u2019s result text), error, or what waits '
      + 'for approval (`pending`): a write that differs from the plan, or, with `pending.retry`, the one retry a failed step offers. Only the '
      + 'user who approved it (or an administrator) can read it.',
    { plan_id: { type: 'string', maxLength: 15, description: 'Plan id (pl_…) from the propose_plan result.' } },
    ['plan_id'],
  ), async (input, ctx) => {
    const { plan_id: planId } = parseToolInput(getPlanInput, input);
    const body = await deps.invoke({
      fn: 'agents', method: 'GET', path: `/agents/plans/${seg(planId)}`, resource: '/agents/{proxy+}', pathParameters: { proxy: `plans/${planId}` },
    }, ctx.claims);
    return { content: jsonResult(isRecord(body) && 'plan' in body ? body.plan : body) };
  });
}

export function createPlanServerTools(deps: ToolDeps, catalogue: CatalogueSource): ServerToolDefinition[] {
  return [getPlanTool(deps), catalogueTool(catalogue), lookupTool(catalogue)];
}
