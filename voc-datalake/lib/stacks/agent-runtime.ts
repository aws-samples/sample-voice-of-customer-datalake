/**
 * Autonomous-agent runtime (VocProcessingStack) — docs/autonomous-agents.md.
 *
 *   EventBridge 15 min → agent-heartbeat ──StartExecution──▶ voc-agent-run
 *   agents API "Run now" ─────────────────StartExecution──▶ voc-agent-run
 *
 * voc-agent-run is a CONDUCTOR LOOP, not a static pipeline: the workflow
 * definition is data (voc-agents `WORKFLOW#…`), interpreted by the conductor
 * Lambda one directive at a time, the KiroCrew way — the conductor decides and
 * verifies, crewmates do the work.
 *
 *   Init(conductor) ─▶ Route
 *     execute + persona_review ─▶ PersonaPanel(panel Lambda) ─▶ Advance
 *     execute                  ─▶ ExecuteNode(nodes Lambda)  ─▶ Advance
 *     wait  ─▶ WaitForJob ─▶ PollNode(nodes Lambda)          ─▶ Advance
 *     finish (anything else)   ─▶ Done
 *   Advance(conductor) ─▶ Route;  any task error ─▶ RecordFailure ─▶ Failed
 *
 * THE CONTRACT is lambda/agents/state_machine.py (rendered to
 * state_machine.asl.json, which this construct loads verbatim): conductor
 * actions init / advance / fail, crewmate actions start / poll.
 *
 * Node executors call the EXISTING Projects/Metrics/Memory API Lambdas
 * (synthetic API Gateway events as `agent:{agent_id}`), never their tables — so
 * no runtime role holds a projects- or feedback-table grant at all.
 */
import * as fs from 'fs';
import * as path from 'path';

import * as cdk from 'aws-cdk-lib';
import * as cognito from 'aws-cdk-lib/aws-cognito';
import * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as events from 'aws-cdk-lib/aws-events';
import * as iam from 'aws-cdk-lib/aws-iam';
import * as kms from 'aws-cdk-lib/aws-kms';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import * as logs from 'aws-cdk-lib/aws-logs';
import { LOG_RETENTION } from '../utils/log-retention';
import * as s3 from 'aws-cdk-lib/aws-s3';
import * as sqs from 'aws-cdk-lib/aws-sqs';
import * as sfn from 'aws-cdk-lib/aws-stepfunctions';
import { Construct } from 'constructs';

import {
  MEMORY_API_FUNCTION_BASE_NAME, METRICS_API_FUNCTION_BASE_NAME, PROJECTS_API_FUNCTION_BASE_NAME,
} from '../utils/function-names';
import { grantClaudeModels } from '../utils/claude-model-grant';
import { ERASED_ADDRESS_ATTRIBUTES, ERASED_ADDRESS_PARTITIONS } from '../utils/erased-addresses';
import { grantScheduledRunRecord } from '../utils/scheduled-run-grant';
import { projectedQuery } from '../utils/table-write-grants';
import { createWorkerFunction, grantInvokeByName, scheduleWorker, workerRole } from '../utils/worker-lambda';
import {
  grantMigrationFreezeRead, grantMigrationMarkRead, grantWorkspaceMembershipReads,
} from '../utils/workspace-resolution-grants';
import { grantHeartbeatEngineering } from './agent-heartbeat-engineering';
import { createDecisionMailWorker, DECISION_MAIL_FUNCTION_ENV } from './agent-decision-mail';
import { WORKSPACE_PROTOTYPE_OBJECTS } from './core-buckets';
import { denyOtherWritersRows } from './engineering-runtime-grants';
import { createPlanStepFunction } from './plan-step-lambda';
import { REALTIME_HTTP_DNS_ENV, type RealtimePublishing } from '../utils/realtime';

/**
 * The rendered voc-agent-run definition. Its `TimeoutSeconds` (24 h, the
 * brief's ceiling on one run) and its retries live in the Python builder.
 */
const AGENT_RUN_ASL_PATH = path.join(__dirname, '../../lambda/agents/state_machine.asl.json');

/** The four Lambdas voc-agent-run invokes. */
interface AgentRunFunctions {
  conductor: lambda.IFunction;
  nodes: lambda.IFunction;
  personaPanel: lambda.IFunction;
  /** voc-plan-step: one step of an approved assistant plan (plan-step-lambda.ts). */
  planStep: lambda.IFunction;
}

/** What differs between the runtime Lambdas (see AgentRuntime.crewmate). */
interface CrewmateSpec {
  /** Base physical name, also the Powertools service name. */
  serviceName: string;
  handler: string;
  timeout: cdk.Duration;
  aggregatesActions: string[];
  /** Env var → base name of each domain API Lambda it invokes as the agent. */
  invokes: Record<string, string>;
  invokeSid: string;
  /** Extra grants beyond the shared ones. */
  grant?: (role: iam.IRole) => void;
  environment?: Record<string, string>;
  /** MemorySize (lib/sizing/policy.ts); 1024 unless the capacity evidence raised it. */
  memorySize?: number;
}

export interface AgentRuntimeProps {
  /** The owning stack's prefix-aware `uniqueName()`. */
  uniqueName: (baseName: string) => string;
  layer: lambda.ILayerVersion;
  kmsKey: kms.IKey;
  agentsTable: dynamodb.ITable;
  /** Read by the heartbeat (new-review trigger counts) and voc-plan-step (think steps' search_feedback). */
  feedbackTable: dynamodb.ITable;
  aggregatesTable: dynamodb.ITable;
  rawDataBucket: s3.IBucket;
  /** Agent runs are a memory source (`agent_run`). */
  memoryExtractQueue: sqs.IQueue;
  /** Plan `project_job` waits read the job's status row (GetItem only). */
  jobsTable: dynamodb.ITable;
  /**
   * The conductor re-checks a plan's approver before each step (AdminGetUser + AdminListGroupsForUser); voc-plan-step
   * reads the approver's account for a think step's board search (AdminGetUser only, 8.00.00).
   */
  userPool: cognito.IUserPool;
  /** The conductor re-checks a workspace plan's approver's membership before each step and wait (7.29.00). */
  workspacesTable: dynamodb.ITable;
  /** VocCoreStack's Event API: the conductor publishes run / plan notices to `runs` (docs/realtime.md). */
  realtime: RealtimePublishing;
  /**
   * The AgentCore web-search gateway (VocWebSearchStack), when deployed. Agent steps
   * search the web by default, capped per run (agents/nodes/web.py); without it the
   * nodes Lambda has no gateway variables and every step runs without the web.
   */
  webSearchGatewayUrl?: string;
  webSearchGatewayArn?: string;
  webSearchToolName?: string;
  /** voc-engineering (with the engineering agents): the heartbeat reads an engineering run's status (7.47.00). */
  engineeringTable?: dynamodb.ITable;
}

export class AgentRuntime extends Construct {
  public readonly stateMachine: sfn.StateMachine;

  constructor(scope: Construct, id: string, private readonly props: AgentRuntimeProps) {
    super(scope, id);
    this.stateMachine = this.createStateMachine({
      conductor: this.createConductor(),
      nodes: this.createNodes(),
      personaPanel: this.createPersonaPanel(),
      planStep: createPlanStepFunction(this, {
        uniqueName: props.uniqueName, kmsKey: props.kmsKey, aggregatesTable: props.aggregatesTable,
        feedbackTable: props.feedbackTable, workspacesTable: props.workspacesTable, userPool: props.userPool,
      }),
    });
    this.createHeartbeat(this.stateMachine);
  }

  /**
   * One runtime Lambda: its role (voc-agents rows without DeleteItem, the
   * aggregates actions it reads, KMS, Bedrock on the allowlist, and invoke on
   * exactly the domain API Lambdas it calls AS THE AGENT), then the function
   * with each of those API names in its environment.
   */
  private crewmate(id: string, spec: CrewmateSpec): lambda.Function {
    const { uniqueName, kmsKey, agentsTable, aggregatesTable } = this.props;
    const role = workerRole(this, `${id}Role`);
    agentsTable.grant(role, 'dynamodb:GetItem', 'dynamodb:PutItem', 'dynamodb:UpdateItem', 'dynamodb:Query');
    // (never the engineering hard cap's row, the repository connections' rows or their history: the Agents API is
    // their one writer; nor an issue's trusted triage or, 7.617.00, a Kiro key's models listings: the engineering
    // runtime's alone)
    denyOtherWritersRows(this, role, agentsTable);
    aggregatesTable.grant(role, ...spec.aggregatesActions);
    kmsKey.grantEncryptDecrypt(role);
    // agent_* surfaces are picker surfaces (and per-agent overrides), so every
    // allowlisted model, like every other Bedrock caller here (issue #96).
    grantClaudeModels(role, 'invoke');
    spec.grant?.(role);
    const apis = Object.fromEntries(Object.entries(spec.invokes).map(([env, base]) => [env, uniqueName(base)]));
    grantInvokeByName(cdk.Stack.of(this), role, Object.values(apis), spec.invokeSid);
    return createWorkerFunction(this, id, {
      tree: 'agents',
      functionName: uniqueName(spec.serviceName),
      handler: spec.handler,
      role,
      layer: this.props.layer,
      timeout: spec.timeout,
      memorySize: spec.memorySize ?? 1024,
      serviceName: spec.serviceName,
      environment: {
        AGENTS_TABLE: agentsTable.tableName,
        AGGREGATES_TABLE: aggregatesTable.tableName,
        ...spec.environment,
        ...apis,
      },
    });
  }

  private createConductor(): lambda.Function {
    const { memoryExtractQueue, jobsTable, userPool, workspacesTable, rawDataBucket } = this.props;
    // A workspace plan's approver is re-checked as a member of its workspace (agents/plan_identity.py): the member
    // row's role and the workspace's status, held to the resolver's projections.
    const workspaceEnv: Record<string, string> = { WORKSPACES_TABLE: workspacesTable.tableName };
    // (G258) With -c emailFrom only: the worker a run that enters needs_human is handed to (agent-decision-mail.ts).
    const decisionMail = createDecisionMailWorker(this, {
      uniqueName: this.props.uniqueName, layer: this.props.layer, kmsKey: this.props.kmsKey,
      agentsTable: this.props.agentsTable, aggregatesTable: this.props.aggregatesTable, workspacesTable, userPool,
    });
    const decisionMailEnv: Record<string, string> = decisionMail === undefined
      ? {} : { [DECISION_MAIL_FUNCTION_ENV]: decisionMail };
    return this.crewmate('AgentConductor', {
      serviceName: 'voc-agent-conductor',
      handler: 'agents/conductor/handler.lambda_handler',
      timeout: cdk.Duration.minutes(5),
      memorySize: 1536, // CPU: 83.0 % p95 at 1024 MB, 2026-10-18 (lib/sizing/policy.ts)
      // Model picker (orchestrator surface) — a GetItem. It builds no
      // design-system block, the only aggregates Query (company_context.list_references).
      // Plan waits read `SOURCE_RUN#…` / `SCRAPER_RUN#…` status rows by key (GetItem too).
      aggregatesActions: ['dynamodb:GetItem'],
      grant: (role) => {
        // A finished run is a memory source (`agent_run`).
        memoryExtractQueue.grantSendMessages(role);
        // Plan `project_job` waits: the job's status row, by key.
        jobsTable.grant(role, 'dynamodb:GetItem');
        // Plans: the approver is re-checked before every step (agents/plan_identity.py).
        userPool.grant(role, 'cognito-idp:AdminGetUser', 'cognito-idp:AdminListGroupsForUser');
        // ... and, for a plan approved in a workspace, as a member of it (GetItem on `WS#*`, resolver projections).
        grantWorkspaceMembershipReads(workspacesTable, role);
        // (8.00.00) A write step is checked against the erased addresses' record before it runs: one projected Query
        // of one address's partition, never a Scan (lambda/agents/conductor/plan_erasure.py).
        role.addToPrincipalPolicy(projectedQuery('ErasedAddressReads', this.props.aggregatesTable.tableArn,
          [ERASED_ADDRESS_PARTITIONS], [...ERASED_ADDRESS_ATTRIBUTES]));
        // Run / plan notices (docs/realtime.md): publish on exactly `runs` (VocCoreStack's managed policy).
        role.addManagedPolicy(this.props.realtime.publishPolicies.runs);
        // (G258) The decision email's hand-off: invoke exactly that one worker, by name, only when it is built.
        if (decisionMail !== undefined) {
          grantInvokeByName(cdk.Stack.of(this), role, [decisionMail], 'InvokeDecisionMail');
        }
        // (8.00.00) The AI judge at a gate reads the prototype under review, as the persona panel does: the
        // deployment's or its workspace's run's (agents/judge.py). Reads only.
        rawDataBucket.grantRead(role, 'prototypes/*');
        rawDataBucket.grantRead(role, WORKSPACE_PROTOTYPE_OBJECTS);
      },
      environment: {
        MEMORY_EXTRACT_QUEUE_URL: memoryExtractQueue.queueUrl,
        RAW_DATA_BUCKET: rawDataBucket.bucketName,
        JOBS_TABLE: jobsTable.tableName,
        USER_POOL_ID: userPool.userPoolId,
        ...workspaceEnv,
        ...decisionMailEnv,
        [REALTIME_HTTP_DNS_ENV]: this.props.realtime.httpDns,
      },
      // Verification re-reads every claimed project/document AS THE AGENT through
      // the Projects API — the conductor never trusts a crewmate's claim.
      invokes: { PROJECTS_FUNCTION: PROJECTS_API_FUNCTION_BASE_NAME },
      invokeSid: 'InvokeProjectsApi',
    });
  }

  /** The crewmates: every node type except persona_review (agents/nodes). */
  private createNodes(): lambda.Function {
    const { rawDataBucket, webSearchGatewayUrl, webSearchGatewayArn, webSearchToolName } = this.props;
    const webSearch = webSearchGatewayUrl && webSearchGatewayArn && webSearchToolName
      ? { WEB_SEARCH_GATEWAY_URL: webSearchGatewayUrl, WEB_SEARCH_TOOL_NAME: webSearchToolName }
      : undefined;
    return this.crewmate('AgentNodes', {
      serviceName: 'voc-agent-nodes',
      handler: 'agents/nodes/handler.lambda_handler',
      timeout: cdk.Duration.minutes(15),
      // Model picker, company context, design system, category owners, fallback owner.
      aggregatesActions: ['dynamodb:GetItem', 'dynamodb:Query'],
      // final_review reads the built prototype it judges, the deployment's or (W1, 7.617.00) its workspace's run's;
      // custom_llm searches the web.
      grant: (role) => {
        rawDataBucket.grantRead(role, 'prototypes/*');
        rawDataBucket.grantRead(role, WORKSPACE_PROTOTYPE_OBJECTS);
        if (webSearchGatewayArn && webSearch) {
          role.addToPrincipalPolicy(new iam.PolicyStatement({
            actions: ['bedrock-agentcore:InvokeGateway'], resources: [webSearchGatewayArn],
          }));
        }
      },
      environment: { RAW_DATA_BUCKET: rawDataBucket.bucketName, ...webSearch },
      // Reviews, projects/documents/personas and memories — each through its own
      // API Lambda as the agent principal, so the API's access rules apply.
      invokes: {
        PROJECTS_FUNCTION: PROJECTS_API_FUNCTION_BASE_NAME,
        METRICS_FUNCTION: METRICS_API_FUNCTION_BASE_NAME,
        MEMORY_FUNCTION: MEMORY_API_FUNCTION_BASE_NAME,
      },
      invokeSid: 'InvokeDomainApis',
    });
  }

  private createPersonaPanel(): lambda.Function {
    const { rawDataBucket } = this.props;
    return this.crewmate('AgentPersonaPanel', {
      serviceName: 'voc-agent-persona-panel',
      handler: 'agents/persona_panel/handler.lambda_handler',
      timeout: cdk.Duration.minutes(5),
      aggregatesActions: ['dynamodb:GetItem'],
      // The prototype under review, the deployment's or (W1, 7.617.00) its workspace's run's.
      grant: (role) => {
        rawDataBucket.grantRead(role, 'prototypes/*');
        rawDataBucket.grantRead(role, WORKSPACE_PROTOTYPE_OBJECTS);
      },
      environment: { RAW_DATA_BUCKET: rawDataBucket.bucketName },
      // Persona + document reads go through the Projects API (its access rules).
      invokes: { PROJECTS_FUNCTION: PROJECTS_API_FUNCTION_BASE_NAME },
      invokeSid: 'InvokeProjectsApi',
    });
  }

  /**
   * voc-agent-run from the runtime's OWN definition (lambda/agents/state_machine.py
   * renders state_machine.asl.json; a Python test keeps the two identical), so the
   * Lambdas and the state machine can never disagree about actions or shapes.
   */
  private createStateMachine(functions: AgentRunFunctions): sfn.StateMachine {
    const { uniqueName } = this.props;
    const machine = new sfn.StateMachine(this, 'AgentRunStateMachine', {
      stateMachineName: uniqueName('voc-agent-run'),
      definitionBody: sfn.DefinitionBody.fromString(fs.readFileSync(AGENT_RUN_ASL_PATH, 'utf8')),
      definitionSubstitutions: {
        ConductorFunctionArn: functions.conductor.functionArn,
        NodesFunctionArn: functions.nodes.functionArn,
        PersonaPanelFunctionArn: functions.personaPanel.functionArn,
        PlanStepFunctionArn: functions.planStep.functionArn,
      },
      tracingEnabled: true,
      logs: {
        destination: new logs.LogGroup(this, 'AgentRunStateMachineLogs', {
          logGroupName: uniqueName('/aws/stepfunctions/voc-agent-run'),
          retention: LOG_RETENTION,
          removalPolicy: cdk.RemovalPolicy.DESTROY,
        }),
        level: sfn.LogLevel.ALL,
        // Every transition, but never a payload: directives and node results
        // carry document/review content, which is never logged.
        includeExecutionData: false,
      },
    });
    // Exactly the four unqualified ARNs the definition invokes — not
    // grantInvoke(), which adds `<arn>:*` (every version and alias).
    const runtime = [functions.conductor, functions.nodes, functions.personaPanel, functions.planStep];
    machine.addToRolePolicy(new iam.PolicyStatement({
      actions: ['lambda:InvokeFunction'],
      resources: runtime.map((fn) => fn.functionArn),
    }));
    return machine;
  }

  private createHeartbeat(stateMachine: sfn.StateMachine): void {
    const { uniqueName, kmsKey, agentsTable, feedbackTable, aggregatesTable } = this.props;
    const role = workerRole(this, 'AgentHeartbeatRole');
    // Enabled agents (index), cursors, the queued RUN row it creates.
    agentsTable.grant(role, 'dynamodb:GetItem', 'dynamodb:PutItem', 'dynamodb:UpdateItem', 'dynamodb:Query');
    // (the hard cap's and the connections' rows: the Agents API's alone; it reads an issue's trusted triage, which the
    // runtime writes, as it does a Kiro key's models listings, 7.617.00)
    denyOtherWritersRows(this, role, agentsTable);
    // new_reviews trigger: in-scope reviews since the agent's cursor (date index).
    feedbackTable.grant(role, 'dynamodb:Query');
    // threshold trigger: METRIC#daily_category / daily_subcategory rows; with scope.sources (8.00.00) the per-source
    // METRIC#daily_source_category_sentiment and METRIC#daily_source_subcategory rows and the scope's METRIC#meta /
    // source_counters_from row (GetItem).
    aggregatesTable.grant(role, 'dynamodb:GetItem', 'dynamodb:Query');
    kmsKey.grantEncryptDecrypt(role);
    stateMachine.grantStartExecution(role);
    // The tick wakes nobody while the migration's freeze is set, and none of the deployment's once it moved
    // (heartbeat `run_heartbeat`, 7.581.00): the freeze row, its keys, and the mark, its keys and `migrated_to`
    // (once moved, read again for the workspace default's pass may wake agents in, `_wakes_in_the_marked`).
    // The tick is recorded first and ended after (heartbeat `lambda_handler`, shared/scheduled_runs.py): a run row's
    // put in voc-aggregates.
    grantMigrationFreezeRead(role, this.props.workspacesTable);
    grantMigrationMarkRead(role, this.props.workspacesTable);
    // The tick wakes every workspace's agents (W1, 7.617.00: the registry of workspaces with an agent on,
    // shared/agents_on.py; with -c engineeringWorkspace default's too, 3g3-r2b), each run acting as its owner: their
    // membership in that workspace is read first (heartbeat `_owner_left`), the resolver's projections only.
    grantWorkspaceMembershipReads(this.props.workspacesTable, role);
    grantScheduledRunRecord(role, aggregatesTable, 'agent_heartbeat');
    // The engineering agents' runs (7.47.00), with the engineering agents (agent-heartbeat-engineering.ts).
    const engineering = grantHeartbeatEngineering(this, role, {
      uniqueName, engineeringTable: this.props.engineeringTable, userPool: this.props.userPool,
    });

    const fn = createWorkerFunction(this, 'AgentHeartbeat', {
      tree: 'agents',
      functionName: uniqueName('voc-agent-heartbeat'),
      handler: 'agents/heartbeat/handler.lambda_handler',
      role,
      layer: this.props.layer,
      timeout: cdk.Duration.minutes(5),
      memorySize: 1769, // one vCPU 2026-10-23: single-threaded Python gains nothing above it (lib/sizing/policy.ts)
      serviceName: 'voc-agent-heartbeat',
      environment: {
        AGENTS_TABLE: agentsTable.tableName,
        FEEDBACK_TABLE: feedbackTable.tableName,
        AGGREGATES_TABLE: aggregatesTable.tableName,
        AGENT_RUN_STATE_MACHINE_ARN: stateMachine.stateMachineArn,
        WORKSPACES_TABLE: this.props.workspacesTable.tableName,
        ...engineering,
      },
    });
    scheduleWorker(this, 'AgentHeartbeatSchedule', fn, uniqueName('voc-agent-heartbeat-schedule'),
      events.Schedule.rate(cdk.Duration.minutes(15)));
  }
}
