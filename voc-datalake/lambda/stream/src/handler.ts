/**
 * Streaming assistant Lambda handler (Node.js 26).
 *
 * `POST /chat/stream` (API Gateway REST, Cognito authorizer, STREAM transfer
 * mode) speaks AG-UI 1.0: the body is a `RunAgentInput`, the response is a
 * stream of AG-UI events as SSE frames. The run itself lives in
 * `assistant/runtime/run.ts`; this file only wires real dependencies to it.
 */
import { DynamoDBClient } from '@aws-sdk/client-dynamodb';
import { DynamoDBDocumentClient } from '@aws-sdk/lib-dynamodb';

import { startHeartbeat, streamifyResponse, wrapStreamWithHeaders, writeJsonResponse } from './lib/streaming.js';
import { measureInvocationCost } from './lib/invocation-cost.js';
import { converseStream } from './bedrock/converse-stream.js';
import { checkVerdicts, resolveModelOverride } from './bedrock/model-override.js';
import { isWebSearchConfigured } from './tools/web-search.js';
import { getAssistantToolset, toolGuidance } from './assistant/tools/registry.js';
import { createStreamEmitter } from './assistant/runtime/emitter.js';
import { headerWorkspace, parseLambdaEvent, type LambdaEvent } from './assistant/runtime/event.js';
import {
  createDeploymentFreeze, deploymentMovingBody, DEPLOYMENT_MOVING_RETRY_AFTER_SECONDS, workspaceRequiredBody,
} from './assistant/runtime/deployment-freeze.js';
import { runAssistant, type RunLimits, type RuntimeDeps } from './assistant/runtime/run.js';
import { invocationDeadlineMs } from './lib/lambda-deadline.js';
import { createCompanyBriefLoader } from './assistant/runtime/company-brief.js';
import { createCategoryRestrictionLoader } from './assistant/runtime/category-restriction.js';
import { createAiWritingLoader } from './assistant/runtime/ai-writing.js';
import { createMemoryRecall } from './assistant/runtime/memory-recall.js';
import { getInternalApiInvoker, setInternalApiMove } from './assistant/tools/internal-api.js';
import { createDynamoSessionStore } from './assistant/session/store.js';
import { createWorkspaceMembership } from './assistant/session/workspace-member.js';
import { createWorkspaceSharing } from './assistant/session/workspace-sharing.js';
import { createWorkspaceStatusCheck } from './assistant/session/workspace-status.js';
import { createRealtimePublisher } from './lib/realtime-publish.js';
import { createPersonaRound } from './assistant/runtime/persona-round.js';
import { createFocusGroupRunner } from './assistant/runtime/focus-group.js';
import { resolveLibraryMentions } from './assistant/runtime/library-mentions.js';
import { getDefaultToolDeps } from './assistant/tools/deps.js';

// ── AWS Clients (module-level for connection reuse) ──
// Each DynamoDB request has its own bound (10 s; the SDK retries within its own attempts), so a hung status read or
// session put ends long before the invocation does.
const DYNAMODB_REQUEST_TIMEOUT_MS = 10_000;
const docClient = DynamoDBDocumentClient.from(new DynamoDBClient({ requestHandler: { requestTimeout: DYNAMODB_REQUEST_TIMEOUT_MS } }), {
  marshallOptions: { removeUndefinedValues: true },
});

const AGGREGATES_TABLE = process.env.AGGREGATES_TABLE ?? '';
// Server-side session persistence (assistant/session/): unset = not saved.
const CONVERSATIONS_TABLE = process.env.CONVERSATIONS_TABLE ?? '';
const WORKSPACES_TABLE = process.env.WORKSPACES_TABLE ?? '';
// Push notifications (docs/realtime.md): unset = none, the SPA polls.
const notify = createRealtimePublisher({ host: process.env.REALTIME_HTTP_DNS, region: process.env.AWS_REGION });
// M3's freeze and, while it stands, the cut-over's mark and the default slug's guard, read for every run (kept 30 s;
// without WORKSPACES_TABLE, read as frozen).
const deploymentFreeze = createDeploymentFreeze(docClient, WORKSPACES_TABLE);
// Once moved into default (slice D), the assistant's agents calls send the run's workspace header.
setInternalApiMove(async () => (await deploymentFreeze.moveState())?.moved === true);

const deps: RuntimeDeps = {
  converse: converseStream,
  getToolset: getAssistantToolset,
  toolGuidance,
  // The assistant is the "chat" AI surface of the admin model picker.
  resolveModel: () => resolveModelOverride(docClient, AGGREGATES_TABLE, 'chat'),
  // The model check's verdicts, read with the model settings: the chat is refused when none of its walk passes.
  checkVerdicts: () => checkVerdicts(docClient, AGGREGATES_TABLE),
  webSearchConfigured: isWebSearchConfigured,
  // Whether a run's workspace still shares the deployment's data (its META slug, the server's rule; 7.272.00).
  // The move into default (slice D) from the freeze reader's cache: the sharing rule and its sentence read it.
  ...(WORKSPACES_TABLE
    ? { workspaceSharing: createWorkspaceSharing(docClient, WORKSPACES_TABLE, undefined, () => deploymentFreeze.moveState()) }
    : {}),
  recallMemory: createMemoryRecall(getInternalApiInvoker()),
  loadCompanyBrief: createCompanyBriefLoader(getInternalApiInvoker()),
  loadCategoryRestriction: createCategoryRestrictionLoader(getInternalApiInvoker()),
  loadAiWriting: createAiWritingLoader(docClient, AGGREGATES_TABLE),
  now: () => new Date(),
  // Lazy like the tool catalogue: the tool deps open their clients on the first mention.
  personaRound: (input) => createPersonaRound(getDefaultToolDeps())(input),
  focusGroup: (input) => createFocusGroupRunner(getDefaultToolDeps())(input),
  // `#slug` Documents Library mentions: the projects API's library, as the caller (library-mentions.ts).
  resolveLibrary: (input) => resolveLibraryMentions({ ...input, invoke: getInternalApiInvoker() }),
  ...(CONVERSATIONS_TABLE
    ? {
        sessions: {
          // Inside a workspace each write first asks that it is still active (`createWorkspaceStatusCheck`); with no
          // workspaces table no workspace run reaches a write (no membership: the one 404 at its start).
          store: createDynamoSessionStore(docClient, CONVERSATIONS_TABLE, undefined,
            WORKSPACES_TABLE ? createWorkspaceStatusCheck(docClient, WORKSPACES_TABLE) : undefined),
          nowMs: () => Date.now(),
          ...(notify === undefined ? {} : { notify }),
          ...(WORKSPACES_TABLE ? { membership: createWorkspaceMembership(docClient, WORKSPACES_TABLE) } : {}),
        },
      }
    : {}),
};

/** The run, with the heartbeat and the stream closed however it ends. */
async function runAndClose(event: LambdaEvent, stream: NodeJS.WritableStream, limits: RunLimits) {
  // Keepalive comments for the whole run: a slow tool call or first token
  // would otherwise leave the edge-optimized API idle long enough to cut it.
  const stopHeartbeat = startHeartbeat(stream);
  try {
    return await runAssistant(event, createStreamEmitter(stream), deps, limits);
  } finally {
    stopHeartbeat();
    stream.end();
  }
}

async function streamRun(rawEvent: unknown, responseStream: NodeJS.WritableStream, context: unknown): Promise<void> {
  const deadlineMs = invocationDeadlineMs(context, Date.now());
  const event = parseLambdaEvent(rawEvent);
  // A run in the deployment's scope while M3's freeze stands (or cannot be read), or in the workspace the cut-over's
  // mark or the default slug's guard names: the retryable 503, before anything runs or is saved; after the move, a
  // run naming no workspace: the route split's 409 workspace_required (assistant/runtime/deployment-freeze.ts).
  const refusal = await deploymentFreeze.refusalOf(headerWorkspace(event));
  if (refusal === 'moving') {
    console.info('A chat run refused: the deployment is moving into its workspace');
    writeJsonResponse(responseStream, 503, { 'Retry-After': String(DEPLOYMENT_MOVING_RETRY_AFTER_SECONDS) },
      deploymentMovingBody());
    return;
  }
  if (refusal === 'workspace_required') {
    console.info('A chat run naming no workspace refused: the deployment has moved into its default workspace');
    writeJsonResponse(responseStream, 409, {}, workspaceRequiredBody());
    return;
  }
  const { persisted } = await runAndClose(event, wrapStreamWithHeaders(responseStream), deadlineMs === undefined ? {} : { deadlineMs });
  // The client already has every event; the last session write lands after
  // the stream is closed, and before the invocation ends (a frozen Lambda
  // would drop it). Runs to completion even when the client disconnected.
  await persisted;
}

// One `invocation_cost` line per run, covering the final session write too
// (lib/invocation-cost.ts; the sizing policy's CPU figure for this function).
export const handler = streamifyResponse(measureInvocationCost(streamRun));
