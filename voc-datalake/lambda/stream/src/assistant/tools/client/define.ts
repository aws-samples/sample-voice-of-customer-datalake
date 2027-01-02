/**
 * Factory for client (write) tool definitions.
 *
 * The server never executes these. `validate()` checks and normalises the
 * model's arguments (strict: unknown keys are refused), fills `project_id` from
 * the page when the tool is project-scoped and the model omitted it, and
 * refuses an admin-only tool to a caller without the admin it needs (contract.ts `holdsAdminFor`). The normalised args are what the
 * approval card shows and what the SPA executes.
 */
import { z } from 'zod';
import {
  ADMIN_ONLY_CLIENT_TOOLS,
  DESTRUCTIVE_CLIENT_TOOLS,
  adminRightsOf,
  holdsAdminFor,
  type ClientToolName,
  type PageContext,
  type ToolPack,
} from '../../contract.js';
import type { AssistantRunContext, ClientToolDefinition, ClientToolValidation } from '../../types.js';
import { isRecord } from '../../../lib/is-record.js';
import { AssistantToolError } from '../errors.js';
import { clip } from '../format.js';
import { describeIssues, idSchema, toolSpec, type JsonSchemaProperties } from '../spec.js';
import { MAX_JOB_SOURCES, MAX_SOURCE_ID_CHARS } from './project-job-schemas.js';

const APPROVAL_NOTE = ' Requires the user\u2019s approval: the user sees exactly these arguments in an approval '
  + 'card and nothing changes unless they approve. Never say the change was made unless the tool result has '
  + 'status "executed".';

type ArgsSchema<T> = z.ZodType<T>;

export interface ClientToolConfig<T extends Record<string, unknown>> {
  name: ClientToolName;
  pack: ToolPack;
  description: string;
  properties: JsonSchemaProperties;
  required: readonly string[];
  schema: ArgsSchema<T>;
  /** Fill a missing `project_id` from `ctx.page.projectId`. */
  projectScoped?: boolean;
  /** Fill a missing `feedback_id` from `ctx.page.feedbackId` (the item on screen). */
  feedbackScoped?: boolean;
  /** Fill a missing `agent_id` from `ctx.page.agentId` (the agent on screen). */
  agentScoped?: boolean;
  /** Fill a missing `document_id` from `ctx.page.documentId` (the prototype on screen). */
  documentScoped?: boolean;
  summarize(args: T): string;
  /** See `ClientToolDefinition.precheck`; receives the parsed args. */
  precheck?: (args: T, ctx: AssistantRunContext) => Promise<string | undefined>;
  /** See `ClientToolDefinition.prepare`; receives the parsed args, its answer parsed with `schema` again. */
  prepare?: (args: T, ctx: AssistantRunContext) => Promise<T>;
  /** See `ClientToolDefinition.describe`; receives the parsed args. */
  describe?: (args: T, ctx: AssistantRunContext) => Promise<string>;
  /** A direct call's parsed arguments as its card shows them and it runs (the chat's own call, `validate`); a plan
   *  step's never pass through here: they are checked against `argsSchema` and are what propose_plan approved. */
  direct?: (args: T) => T;
}

/** Tool id argument → the page field that defaults it, per scoping flag. */
const PAGE_DEFAULTS = [
  { flag: 'projectScoped', arg: 'project_id', field: 'projectId' },
  { flag: 'feedbackScoped', arg: 'feedback_id', field: 'feedbackId' },
  { flag: 'agentScoped', arg: 'agent_id', field: 'agentId' },
  { flag: 'documentScoped', arg: 'document_id', field: 'documentId' },
] as const;

type ScopingFlags = Pick<ClientToolConfig<Record<string, unknown>>, (typeof PAGE_DEFAULTS)[number]['flag']>;

/** The model's arguments with page defaults filled in for the ids it omitted. */
function withPageDefaults(input: Record<string, unknown>, config: ScopingFlags, page: PageContext): Record<string, unknown> {
  const filled = { ...input };
  for (const { flag, arg, field } of PAGE_DEFAULTS) {
    if (config[flag] === true && filled[arg] === undefined && page[field] !== undefined) filled[arg] = page[field];
  }
  return filled;
}

/** Quote a user-visible value for a one-line summary. */
export function q(value: string, max = 80): string {
  return `'${clip(value.replaceAll(/\s+/g, ' ').trim(), max)}'`;
}

export function defineClientTool<T extends Record<string, unknown>>(config: ClientToolConfig<T>): ClientToolDefinition {
  const adminOnly = ADMIN_ONLY_CLIENT_TOOLS.includes(config.name);
  const { precheck, describe, prepare } = config;
  return {
    ...(prepare === undefined ? {} : {
      prepare: async (args: Record<string, unknown>, ctx: AssistantRunContext) => {
        const prepared = config.schema.safeParse(await prepare(config.schema.parse(args), ctx));
        if (!prepared.success) throw new AssistantToolError('too_large', `the checked arguments are not valid (${describeIssues(prepared.error)})`);
        return prepared.data;
      },
    }),
    ...(describe === undefined ? {} : {
      describe: async (args: Record<string, unknown>, ctx: AssistantRunContext) => describe(config.schema.parse(args), ctx),
    }),
    ...(precheck === undefined ? {} : {
      precheck: async (args: Record<string, unknown>, ctx: AssistantRunContext) => {
        const parsed = config.schema.safeParse(args);
        return parsed.success ? precheck(parsed.data, ctx) : 'Invalid arguments.';
      },
    }),
    kind: 'client',
    name: config.name,
    pack: config.pack,
    argsSchema: config.schema,
    risk: DESTRUCTIVE_CLIENT_TOOLS.includes(config.name) ? 'destructive' : 'write',
    spec: toolSpec(config.name, config.description + APPROVAL_NOTE, config.properties, config.required),
    validate(input, ctx): ClientToolValidation {
      if (adminOnly && !holdsAdminFor(config.name, adminRightsOf(ctx))) {
        return { ok: false, error: `${config.name} is only available to administrators.` };
      }
      if (!isRecord(input)) return { ok: false, error: 'Arguments must be a JSON object.' };
      const parsed = config.schema.safeParse(withPageDefaults(input, config, ctx.page));
      if (!parsed.success) return { ok: false, error: `Invalid arguments — ${describeIssues(parsed.error)}` };
      return { ok: true, args: config.direct === undefined ? parsed.data : config.direct(parsed.data) };
    },
    summarize(args) {
      const parsed = config.schema.safeParse(args);
      return parsed.success ? config.summarize(parsed.data) : `Run ${config.name}.`;
    },
  };
}

// ── Shared argument schemas ──

/** "a, b" of the parts that are present — for summaries of optional-field writes. */
export function presentParts(parts: readonly (string | false)[]): string {
  return parts.filter(Boolean).join(', ');
}

export const idListSchema = (max: number) => z.array(idSchema).max(max);

/** The model-facing shape of `sourceListSchema` (project-job-schemas.ts). */
export const SOURCES_PROPERTY: JsonSchemaProperties[string] = {
  type: 'array', items: { type: 'string', maxLength: MAX_SOURCE_ID_CHARS }, maxItems: MAX_JOB_SOURCES,
  description: 'Only feedback from these sources (source_platform values: an app connector imports as '
    + '"<app_name>_iOS" / "<app_name>_Android"). Omit for every source the user can see.',
};

export function stringProperty(description: string, maxLength?: number): JsonSchemaProperties[string] {
  return maxLength === undefined ? { type: 'string', description } : { type: 'string', maxLength, description };
}

export function idListProperty(description: string, maxItems: number): JsonSchemaProperties[string] {
  return { type: 'array', items: { type: 'string' }, maxItems, description };
}
