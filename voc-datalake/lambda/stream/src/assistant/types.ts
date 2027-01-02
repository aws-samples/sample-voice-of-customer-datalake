/**
 * Unified assistant — internal interfaces between the runtime (handler, loop,
 * AG-UI emitter) and the tool catalogue. The runtime depends only on these
 * types and on `getAssistantToolset()` from `./tools/registry.ts`.
 */
import type { Tool } from '@aws-sdk/client-bedrock-runtime';
import type { BaseEvent } from '@ag-ui/core';
import type { z } from 'zod';
import type { ClientToolName, ForwardedProps, PageContext, ServerToolName, ToolPack } from './contract.js';
import type { ProjectAccessLedger } from './tools/project-access.js';
import type { LazyReadScope, ReadScope } from './tools/read-scope.js';
import type { AiWritingPolicy } from './runtime/ai-writing.js';

/**
 * Authorizer claims forwarded verbatim (only these keys) to internal API invokes, plus `voc:workspace`, the one key
 * that is not a claim: it is sent as the invoke's `X-Workspace-Id` header instead.
 * Matches the set the project-permissions work forwards (per-project roles are
 * computed by the Projects API from these), so writes and reads made on the
 * user's behalf are authorized exactly as the user's own requests.
 */
export interface CallerClaims {
  sub: string;
  'cognito:groups'?: string;
  'cognito:username'?: string;
  email?: string;
  /**
   * The verified token's issuer (the app user pool) and its `email_verified` flag, as the API Gateway
   * Cognito authorizer delivers them: the board routes (`/feature-requests/*`, shared/engagement_identity.py)
   * read the pool from `iss` and need a verified email. The stream sits behind the app-pool authorizer only.
   */
  iss?: string;
  email_verified?: string;
  /** Plan runtime only (voc-plan-step): the approver a plan acts for. Never read from a request. */
  'voc:acting_subject'?: string;
  /** Plan runtime only: `plan:{plan_id}`, the principal recorded by the domain APIs. */
  'voc:principal'?: string;
  /**
   * The workspace the caller's own request named (its `X-Workspace-Id` header, docs/multi-workspace.md "Request
   * flow"), as it came: runtime/event.ts reads it from the stream request. Not a claim: the internal invoker
   * sends it as the `X-Workspace-Id` header of each domain call, and each domain Lambda checks the caller's
   * membership itself (shared/workspace.py), so it grants nothing by being here.
   */
  'voc:workspace'?: string;
}

/** Feedback card shown under an answer (subset of FeedbackItem). */
export type FeedbackSource = Record<string, unknown> & { feedback_id: string };

export interface WebSourceRef {
  title: string;
  url: string;
}

/** A Documents Library item the answer used (a `#` mention or `library_search`): its citation chip opens it. */
export interface LibrarySourceRef {
  item_id: string;
  slug: string;
  title: string;
  /** The page of the passage cited (a PDF's page, a slide); absent for a native document or an unpaged text. */
  page?: number;
}

/** Everything a tool needs about the current run. */
export interface AssistantRunContext {
  claims: CallerClaims;
  /** An administrator of the scope the request acts in (contract.ts `AdminRights.scope`): outside a workspace the
   *  deployment's `admins` group, inside one the caller's own `admin` role there (session/workspace-member.ts
   *  `resolveRunMember`). */
  isAdmin: boolean;
  /** In the deployment's `admins` group (contract.ts `AdminRights.deployment`: the user directory's tools, in every
   *  scope). Absent: the same as `isAdmin` (a context outside any workspace, where the two are one). */
  deploymentAdmin?: boolean;
  page: PageContext;
  props: ForwardedProps;
  /** Resolved model id for the 'chat' surface (consult_personas reuses it). */
  modelId: string | undefined;
  /** Emit an AG-UI event on the open SSE stream (e.g. CUSTOM navigation, STEP_*). */
  emit: (event: BaseEvent) => void;
  /** What the project reads of this run reported about the caller's access (see tools/project-access.ts). */
  projectAccess: ProjectAccessLedger;
  /**
   * Where the tools that read tables directly read (tools/read-scope.ts): the deployment, a workspace the caller is a
   * verified member of, or refused. Absent: refused when the claims name a workspace, the deployment otherwise.
   */
  readScope?: ReadScope | LazyReadScope;
  /**
   * Whether the workspace the run acts in is still `active`, read fresh (its `META`, uncached) before each tool round
   * (session/workspace-member.ts `workspaceLiveCheck`; runtime/loop.ts, plan-step/think.ts): a workspace deleted
   * while a chat run or a plan step runs ends it before its next round reads anything (7.615.00). Absent outside a
   * workspace, and with no membership to ask (the named workspace's direct reads are refused then).
   */
  workspaceLive?: () => Promise<boolean>;
  /** The caller's way of working with AI (runtime/ai-writing.ts); absent = AI-driven (plan steps, tests). */
  aiWriting?: AiWritingPolicy;
  /**
   * Epoch ms at which the running Lambda invocation is cut off, when known.
   * A tool that waits on a background job stops waiting well before it.
   */
  deadlineMs?: number;
}

export interface ServerToolResult {
  /** Text handed back to the model as the toolResult (and as TOOL_CALL_RESULT content). */
  content: string;
  sources?: FeedbackSource[];
  webSources?: WebSourceRef[];
  librarySources?: LibrarySourceRef[];
}

export interface ServerToolDefinition {
  kind: 'server';
  name: ServerToolName;
  pack: ToolPack;
  /** Bedrock tool spec (name/description/inputSchema.json). */
  spec: Tool;
  execute(input: unknown, ctx: AssistantRunContext): Promise<ServerToolResult>;
}

export type ClientToolValidation =
  | { ok: true; args: Record<string, unknown> }
  | { ok: false; error: string };

export interface ClientToolDefinition {
  kind: 'client';
  name: ClientToolName;
  pack: ToolPack;
  spec: Tool;
  risk: 'write' | 'destructive';
  /**
   * Validate (and normalise, e.g. fill project_id from the page) the model's
   * arguments. Invalid input is returned to the model as a tool error — no
   * interrupt is raised.
   */
  validate(input: unknown, ctx: AssistantRunContext): ClientToolValidation;
  /**
   * The tool's strict argument schema (what `validate` parses after filling page
   * defaults). Read by plan validation (`plan/validate.ts`) to check a plan's
   * literal arguments; optional so hand-built test fakes need not carry one.
   */
  argsSchema?: z.ZodType<Record<string, unknown>>;
  /**
   * Optional read-only check of the VALIDATED args against current state (e.g.
   * a create whose id already exists), run before the approval card is raised.
   * Resolves to the refusal text for the model, or undefined to go ahead.
   */
  precheck?(args: Record<string, unknown>, ctx: AssistantRunContext): Promise<string | undefined>;
  /**
   * Optional server step after a passing precheck (8.00.00, Q5): the arguments as the server would store them, which
   * the approval card then shows and the SPA executes instead of the model's (update_document: its text with its
   * quotations checked). Throws to refuse the card; the result is parsed with the tool's schema again.
   */
  prepare?(args: Record<string, unknown>, ctx: AssistantRunContext): Promise<Record<string, unknown>>;
  /** One-line human summary for `Interrupt.message`, in English. */
  summarize(args: Record<string, unknown>): string;
  /**
   * Optional summary that reads current state (e.g. a list's stored NAME where `summarize`
   * only has its id). Run after a passing precheck; when it throws, `summarize` is used.
   */
  describe?(args: Record<string, unknown>, ctx: AssistantRunContext): Promise<string>;
}

export type AssistantToolDefinition = ServerToolDefinition | ClientToolDefinition;

export interface AssistantToolset {
  packs: ToolPack[];
  /** Stable, deterministic order (prompt-cache friendly). */
  tools: AssistantToolDefinition[];
  byName: ReadonlyMap<string, AssistantToolDefinition>;
  /** `tools.map(t => t.spec)` in the same order. */
  bedrockTools: Tool[];
}

export interface ToolsetOptions {
  page: PageContext;
  /** As `AssistantRunContext.isAdmin`: the scope's administrator. */
  isAdmin: boolean;
  /** As `AssistantRunContext.deploymentAdmin`; absent: `isAdmin`. */
  deploymentAdmin?: boolean;
  /** use_web_search requested AND gateway configured. */
  webSearch: boolean;
  /** Tool names referenced by the structured tail of the thread; always included. */
  alsoInclude?: readonly string[];
}
