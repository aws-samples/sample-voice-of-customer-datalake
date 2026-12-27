/**
 * The engineering agents' runtime (VocProcessingStack, on by default): docs/autonomous-engineering.md → Runtime.
 *
 *   EventBridge rule, rate(1 minute), created DISABLED ───▶ voc-engineering-runtime {action: tick}  (the supervisor)
 *   the run coordinator ───────────────────────────────────▶ voc-engineering-runtime {action: launch}
 *   the run monitor ───────────────────────────────────────▶ voc-engineering-runtime {action: signal}
 *   the inbox router (async) ──────────────────────────────▶ voc-engineering-delivery {message, seq}
 *   the Agents API (POST /agents/engineering/runs) ────────▶ voc-engineering-start {action: start_run} (only that)
 *   a run's start / its end ──────────────▶ voc-engineering-runtime {action: start_run / end_run} (and the rule)
 *   a coordinator's launch (waited for) ──▶ voc-engineering-cache {connection, commit, generation} (the cache's writer)
 *   a learning write (waited for) ───────▶ voc-engineering-proposals {op, ws, ...} (the learning loop's writer, G155)
 *   a run's one reactions schedule ───────▶ voc-engineering-runtime {action: reactions} (engineering-reactions.ts)
 *   the weekly cross-run Learn schedule ──▶ voc-engineering-runtime {action: learn_cross_run} (engineering-cross-run.ts,
 *                                           ENABLED unless -c engineeringCrossRunLearn=off)
 *
 * One AgentCore Runtime session (its own microVM) per agent, on its language's runtime (engineering-agentcore.ts: the
 * images' repositories, the runtimes, their network and their execution role). Its agent user gets a 15-minute session
 * of its agent role from a launcher (the supervisor's
 * role, or the delivery function's, whose wake renews a session: the only principals the agent roles trust and the
 * only ones that may tag their sessions): ONE fixed role per agent role, narrowed by the session's tags (ws, run,
 * agent, connection). It calls the board's and the broker's function URLs and puts events on the bus only with its
 * own source (its policy and the bus's both deny any other); it reads no queue (there are none: the router invokes
 * voc-engineering-delivery, which records its run's messages in the run's inbox and wakes it).
 * No session holds a host token (the connector's broker does). The supervisor's role: the run and session rows and
 * the registry, the spend ledger's ADDs and a flow's month total (GetItem), the budget alerts' own partition, the
 * checkpoints it reads, its own rule, the sessions' calls on this deployment's runtimes (invoke, command, stop) and
 * the launcher's AssumeRole, and the checkout cache: its writer's invoke (voc-engineering-cache, engineering-cache.ts:
 * a coordinator's launch waits for its run's commit to be filled) and the entries' READY markers read (a launch is
 * refused without one). The delivery's role: the runs' rows only (no registry, no delete), the spend ledger's
 * ADDs, the checkpoints, waking, continuing and ending a session (invoke, stop: no command), the launcher's AssumeRole
 * and its failure records; no rule. No IAM write: a stop cuts a run's sessions by
 * not renewing them.
 *
 * Deployed by default; `-c engineeringAgents=false` leaves all of it out. With them, no fixed cost: the default synth
 * that fixed-cost-guard.test.ts reads holds it, and it is pay per use: the rule runs only while a run is active,
 * and a tick it could not deliver goes to the bus's voc-engineering-dlq (the stack's key; alerting watches it). The
 * supervisor's errors alarm is a fixed monthly cost, so it is a second opt-in
 * (`-c engineeringSupervisorAlarm=true`). The AgentCore IAM actions and ARN shapes follow the service's developer
 * guide and are not yet checked by a real call (see the doc).
 */

import * as cdk from 'aws-cdk-lib';
import * as cloudwatch from 'aws-cdk-lib/aws-cloudwatch';
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as events from 'aws-cdk-lib/aws-events';
import * as targets from 'aws-cdk-lib/aws-events-targets';
import * as iam from 'aws-cdk-lib/aws-iam';
import * as kms from 'aws-cdk-lib/aws-kms';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import * as s3 from 'aws-cdk-lib/aws-s3';
import * as sqs from 'aws-cdk-lib/aws-sqs';
import { Construct } from 'constructs';

import { capitalize } from '../plugin-loader';
import { ENGINEERING_CACHE_PREFIX, ENGINEERING_GATE_RECORD_KEYS } from './core-buckets';
import {
  EngineeringAgentCore, buildMemoryMiB, buildRoles, grantSessions, maxSessions, pricingEnvironment, refuseRemovedSettings,
} from './engineering-agentcore';
import {
  agentModelsOf, grantBudgetWork, grantCacheReadyReads, grantKiroListing, grantKiroListingReads, grantLauncherRows,
  grantPlanReviewReads, grantRunEnd, viaServices,
} from './engineering-runtime-grants';
import { benchmarkCaseIds } from './engineering-benchmark-cases';
import { grantBenchmark } from './engineering-benchmark-grants';
import { grantClaudeModels } from '../utils/claude-model-grant';
import { booleanContextFlag } from '../utils/context-flag';
import { type ConnectionParameters, engineeringAgentsEnabled } from './engineering-broker';
import { ENGINEERING_REPORTS_FUNCTION_BASE_NAME } from './engineering-bus';
import { eventSource, publishAgentRole, tagAgentRole } from './engineering-bus-source';
import { createEngineeringCache } from './engineering-cache';
import { PROPOSALS_FUNCTION_ENV, createProposalWriter } from './engineering-proposals';
import { grantCrossRunLearn } from './engineering-cross-run';
import { grantReactions } from './engineering-reactions';
import { acknowledgeNag, resourceFinding } from '../utils/nag-ack';
import { createEngineeringStart } from './engineering-start';
import { grantLearningTables } from './engineering-learning-grants';
import { RUN_SCOPES_PARTITION, grantRunScopeRuntime } from './engineering-run-scopes';
import { addFablePrice } from './engineering-fable-price';
import { addFableRetention } from './engineering-fable-retention';
import { wireKiroHarness } from './engineering-kiro';
import { createWorkerFunction, grantInvokeByName, workerRole } from '../utils/worker-lambda';
import { MEMORY_API_FUNCTION_BASE_NAME } from '../utils/function-names';

/** A fixed monthly cost, so an opt-in of its own (lib/test-support/fixed-cost-rules.ts OPT_IN_FIXED_COSTS). */
export const SUPERVISOR_ALARM_FLAG = 'engineeringSupervisorAlarm';
/**
 * The session's own S3 keys, one template each: its connection's cache in the raw bucket (checkout.py), its run's
 * keys in the workspace bucket (voc-eng-workspace, lambda/engineering/workspace/layout.py; checkpoints.py).
 */
const CACHE_KEYS = `${ENGINEERING_CACHE_PREFIX}\${aws:PrincipalTag/connection}/*`;
const RUN_KEYS = 'ws/${aws:PrincipalTag/ws}/runs/${aws:PrincipalTag/run}/*';
// The agent comes right after the run in every workspace key, so this cannot match another agent's keys.
const OWN_KEYS = 'ws/${aws:PrincipalTag/ws}/runs/${aws:PrincipalTag/run}/${aws:PrincipalTag/agent}/*';
/** Every agent's checkpoints of every run (the supervisor picks the one a continuation restores from). */
const CHECKPOINT_KEYS = 'ws/*/runs/*/*/commits/*/_checkpoints/*';
/** The session tags only the launcher sets (launcher.py); an AssumeRole without every one of them is refused. */
const SESSION_TAGS = ['ws', 'run', 'agent', 'connection'];
/**
 * The supervisor's keys in voc-engineering (lambda/engineering/runtime/runs.py, sessions.py): the runs' partitions
 * (`WS#<ws>#RUN#<run>`: their META and their agents' rows) and the workspace's registry of active runs.
 */
const RUN_PARTITIONS = 'WS#*#RUN#*';
const RUN_REGISTRY = 'WS#*#RUNS';
/**
 * The agent roles of lambda/engineering/runtime/interface.py ROLES, which is the broker's connectors/identity.py
 * AGENT_ROLES (one execution role each); a Python test keeps this list and ROLES equal.
 */
export const AGENT_ROLES = [
  'builder', 'coach', 'commit-reviewer', 'committer', 'coordinator', 'final-go', 'fixer', 'gate-runner', 'hunter',
  'mapper', 'plan-reviewer', 'pr-author', 'pr-reviewer', 'understander',
];

/** What the runtime takes from the bus (engineering-bus.ts) and the connector broker (engineering-broker.ts). */
export interface EngineeringPeers {
  /**
   * voc-engineering-dlq: the supervisor rule's undelivered ticks. It is on the stack's key, whose EventBridge grant
   * VocCoreStack scopes to that queue, and alerting watches it (dlq-alarms.ts).
   */
  deadLetterQueue: sqs.IQueue;
  bus: events.IEventBus;
  /** The bus policy's pin of a role to its one source (EngineeringBus.addPublisher). */
  addPublisher: (statementId: string, role: iam.IRole, source: string) => void;
  board: lambda.IFunction;
  /** The board's function URL: handed to every agent's harness, its host on the agent's egress. */
  boardUrl: string;
  broker: lambda.IFunction;
  /** The broker's function URL: handed to every agent's harness (`VOC_BROKER_URL`), its host on the agent's egress. */
  brokerUrl: string;
  /** The connections' credentials the broker reads: the checkout cache's writer reads them the same way. */
  connectionParameters: ConnectionParameters;
  /**
   * The broker's admission of voc-engineering-runtime's role, in the session named after its function, for its
   * `reactions` operation alone (7.10.00, engineering-reactions.ts; EngineeringBroker.admitRuntime).
   */
  admitRuntime: (role: iam.IRole, functionName: string) => void;
  /** The same for voc-engineering-start's role, its `head` alone (7.47.00; EngineeringBroker.admitStart). */
  admitStart: (role: iam.IRole, functionName: string) => void;
}


interface EngineeringRuntimeProps {
  /** The owning stack's prefix-aware `uniqueName()`. */
  uniqueName: (baseName: string) => string;
  layer: lambda.ILayerVersion;
  kmsKey: kms.IKey;
  /**
   * voc-engineering (VocCoreStack): the runs' META rows, their agents' session rows and the registry of active runs.
   * Required with the flag on; it is deployed with the same flag.
   */
  engineeringTable: dynamodb.ITable | undefined;
  /** voc-agents (VocCoreStack): the administrators' hard cap row, beside the workflows whose budgets it caps. */
  agentsTable: dynamodb.ITable;
  /** voc-aggregates (VocCoreStack): the model check's row, which a run's start reads (engineering-start.ts). */
  aggregatesTable: dynamodb.ITable;
  /** voc-workspaces (VocCoreStack, 8.00.00 W7d): a workspace's status, the writers' fence's (engineering-start.ts). */
  workspacesTable: dynamodb.ITable;
  /** The raw data lake: the connections' caches (`engineering/cache/`). */
  rawDataBucket: s3.IBucket;
  /**
   * voc-eng-workspace (VocCoreStack): the runs' checkpoints, patches and findings. Create-only (it refuses a put
   * without If-None-Match) and nothing in it expires. Required with the flag on; it is deployed with the same flag.
   */
  workspaceBucket: s3.IBucket | undefined;
  /** The bus and the broker. Required with the flag on; they are deployed with the same flag. */
  peers: EngineeringPeers | undefined;
}

type WiredProps = EngineeringRuntimeProps & {
  peers: EngineeringPeers, engineeringTable: dynamodb.ITable, workspaceBucket: s3.IBucket,
};

/** A boolean context flag of the runtime's own, strictly parsed (a typo fails the synth, not the opposite). */
function flag(scope: Construct, name: string): boolean {
  return booleanContextFlag(scope.node.tryGetContext(name), name, false, `Use -c ${name}=true or false.`);
}

/** The source the supervisor speaks with on the bus (lambda/engineering/runtime/board_bus.py SOURCE). */
const SUPERVISOR_SOURCE = 'voc.engineering/supervisor';
/** voc-engineering-runtime's name before the stack's naming. */
const RUNTIME_FUNCTION = 'voc-engineering-runtime';

class EngineeringRuntime extends Construct {
  constructor(scope: Construct, id: string, props: WiredProps) {
    super(scope, id);
    const ruleName = props.uniqueName('voc-engineering-supervisor');
    const supervisorRole = workerRole(this, 'EngineeringSupervisorRole');
    // The delivery function's own role (least privilege): a wake renews agent sessions, so it is a launcher too.
    const deliveryRole = workerRole(this, 'EngineeringDeliveryRole');
    const agentRoles = new Map(AGENT_ROLES.map((agentRole) => [agentRole, this.createAgentRole(props, agentRole,
      [supervisorRole, deliveryRole])]));
    const kiro = wireKiroHarness(this, agentRoles, props.kmsKey, props.peers.connectionParameters.prefix,
      { role: supervisorRole, uniqueName: props.uniqueName });
    for (const [id, role] of [['Supervisor', supervisorRole], ['Delivery', deliveryRole]] as const) {
      this.grantSupervisorVoice(props, id, role);
    }
    const sessions = new EngineeringAgentCore(this, 'AgentCore', { uniqueName: props.uniqueName });
    // The supervisor runs commands in a session; the delivery wakes and continues sessions, never a command.
    grantSessions(supervisorRole, sessions.runtimeArns, true);
    grantSessions(deliveryRole, sessions.runtimeArns, false);
    // (7.614.00) The account's Bedrock data retention for Fable 5.2 and its read-back (engineering-fable-retention.ts);
    // (7.617.00) Fable 5.2's price as the deploy read it from the Price List (engineering-fable-price.ts).
    const fableEnv = Object.fromEntries([addFableRetention, addFablePrice].flatMap((add) => Object.entries(add(this, {
      uniqueName: props.uniqueName, parameterPrefix: props.peers.connectionParameters.prefix, roles: AGENT_ROLES }))));
    const environment = { ...this.environment(props, agentRoles, ruleName, sessions), ...kiro, ...fableEnv };
    // The checkout cache's writer: the supervisor fills a run's commit before its coordinator's launch (only it: the
    // start and the delivery never launch an agent).
    const cacheWriter = this.grantCheckoutCache(props, supervisorRole);
    // People's reactions on the host (7.10.00): the broker's read, the one schedule per run and its role.
    const reactions = grantReactions(this, {
      uniqueName: props.uniqueName, runtimeRole: supervisorRole, runtimeFunctionName: props.uniqueName(RUNTIME_FUNCTION),
      broker: props.peers.broker, admitRuntime: props.peers.admitRuntime, engineeringTable: props.engineeringTable,
    });
    // (8.00.00, G155) The learning loop's writer: the supervisor's only way to write a skill, a lesson or a scorecard.
    const proposals = this.grantProposalWriter(props, supervisorRole);
    // (8.00.00) The report builder, asked at a run's end and after each lesson (lambda/engineering/reports/requests.py)
    const reports = props.uniqueName(ENGINEERING_REPORTS_FUNCTION_BASE_NAME);
    grantInvokeByName(cdk.Stack.of(this), supervisorRole, [reports], 'AskTheReportBuilder');
    // (8.00.00) A flow's memory step's company recall, and (the owner's decision of 2026-12-26) a memory write's note
    // in the run starter's own memory: the memory API's `POST /memory/retrieve` and `POST /memory`, invoked by name as
    // the run's agent principal (lambda/engineering/runtime/company_memory.py, person_note.py), as voc-agent-nodes recall
    const memoryApi = props.uniqueName(MEMORY_API_FUNCTION_BASE_NAME);
    grantInvokeByName(cdk.Stack.of(this), supervisorRole, [memoryApi], 'FlowMemoryRecall');
    const fn = this.createSupervisor(props, supervisorRole, agentRoles, ruleName, {
      ...environment, ENGINEERING_CACHE_FUNCTION: cacheWriter.functionName,
      [PROPOSALS_FUNCTION_ENV]: proposals.functionName, ...reactions,
      ENGINEERING_REPORTS_FUNCTION: reports, MEMORY_FUNCTION: memoryApi,
    });
    createEngineeringStart(this, { ...props, ...props.peers, ruleName, environment, runtime: fn });
    this.createRule(props.peers.deadLetterQueue, fn, ruleName);
    // The scheduled cross-run Learn pass (7.53.00): its weekly schedule, DISABLED unless asked for, and its grants.
    grantCrossRunLearn(this, { ...props, runtime: fn, runtimeRole: supervisorRole });
    // A wake's continuation looks the cache up again (the generation it clones), as the supervisor's does.
    grantCacheReadyReads(deliveryRole, props.rawDataBucket);
    this.createDelivery(props, deliveryRole, agentRoles, environment);
    if (flag(this, SUPERVISOR_ALARM_FLAG)) this.createAlarms(fn);
  }

  /**
   * voc-engineering-cache (engineering-cache.ts), and the supervisor's two grants on it: the invoke of that one
   * function (a coordinator's launch waits for the fill), and `s3:GetObject` on the entries' READY markers only (their
   * manifests: a launch is refused while the run's commit has none for the run's repository; lambda/engineering/runtime/checkout_cache.py).
   */
  private grantCheckoutCache(props: WiredProps, role: iam.Role): lambda.IFunction {
    const writer = createEngineeringCache(this, {
      uniqueName: props.uniqueName, kmsKey: props.kmsKey, engineeringTable: props.engineeringTable,
      rawDataBucket: props.rawDataBucket, connectionParameters: props.peers.connectionParameters,
    });
    role.addToPrincipalPolicy(new iam.PolicyStatement({
      sid: 'FillTheCheckoutCache', actions: ['lambda:InvokeFunction'], resources: [writer.functionArn],
    }));
    // A fill's claim read (its lease's end only), so a burst of board launches hands one fill on, not many.
    role.addToPrincipalPolicy(new iam.PolicyStatement({
      sid: 'CheckoutCacheClaims', actions: ['dynamodb:GetItem'], resources: [props.engineeringTable.tableArn],
      conditions: {
        'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['WS#*#CACHE#*'] },
        'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'expires_at'] },
        StringEqualsIfExists: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
      },
    }));
    grantCacheReadyReads(role, props.rawDataBucket);
    return writer;
  }

  /**
   * voc-engineering-proposals (engineering-proposals.ts) and the supervisor's invoke of that one function: a
   * retrospective's scorecards, a failure's lesson and the coach's proposal, the reactions read's human edits and the
   * cross-run pass's lessons and proposals are written there, waited for.
   */
  private grantProposalWriter(props: WiredProps, role: iam.Role): lambda.IFunction {
    const writer = createProposalWriter(this, {
      uniqueName: props.uniqueName, layer: props.layer, kmsKey: props.kmsKey, engineeringTable: props.engineeringTable,
      workspacesTable: props.workspacesTable,
    });
    role.addToPrincipalPolicy(new iam.PolicyStatement({
      sid: 'LearningWritesThroughTheWriter', actions: ['lambda:InvokeFunction'], resources: [writer.functionArn],
    }));
    return writer;
  }

  /** Read only, the agents' checkpoints in the workspace bucket: a continuation restores from the latest one. */
  private grantCheckpointReads(role: iam.Role, workspaceBucket: s3.IBucket): string {
    const checkpoints = workspaceBucket.arnForObjects(CHECKPOINT_KEYS);
    role.addToPrincipalPolicy(new iam.PolicyStatement({ actions: ['s3:GetObject'], resources: [checkpoints] }));
    role.addToPrincipalPolicy(new iam.PolicyStatement({
      actions: ['s3:ListBucket'], resources: [workspaceBucket.bucketArn],
      conditions: { StringLike: { 's3:prefix': [CHECKPOINT_KEYS] } },
    }));
    return checkpoints;
  }

  /**
   * The supervisor's voice on the bus, for both functions' role (a wake's continuation speaks too): PutEvents, only
   * with `voc.engineering/supervisor` (denied here for any other source, and by the bus's policy too).
   */
  private grantSupervisorVoice(props: WiredProps, id: string, role: iam.Role): void {
    role.addToPrincipalPolicy(new iam.PolicyStatement({
      sid: 'SpeakAsTheSupervisor', actions: ['events:PutEvents'], resources: [props.peers.bus.eventBusArn],
      conditions: { StringEquals: { 'events:source': SUPERVISOR_SOURCE } },
    }));
    props.peers.addPublisher(id, role, SUPERVISOR_SOURCE);
  }

  /** The launcher's AssumeRole of the agent roles (their trust also requires all four session tags). */
  private grantLaunch(role: iam.Role, agentRoles: Map<string, iam.Role>): void {
    role.addToPrincipalPolicy(new iam.PolicyStatement({
      actions: ['sts:AssumeRole', 'sts:TagSession'],
      resources: [...agentRoles.values()].map((agentRole) => agentRole.roleArn),
    }));
  }

  /** The supervisor's and the delivery function's environment (one code; the delivery takes a subset). */
  private environment(
    props: WiredProps, agentRoles: Map<string, iam.Role>, ruleName: string, sessions: EngineeringAgentCore,
  ): Record<string, string> {
    const stack = cdk.Stack.of(this);
    return {
      ENGINEERING_TABLE: props.engineeringTable.tableName,
      // voc-agents: the administrators' hard cap row (engineering/settings.py), read by a start.
      ENGINEERING_SETTINGS_TABLE: props.agentsTable.tableName,
      WORKSPACES_TABLE: props.workspacesTable.tableName,   // (W7d: lambda/engineering/workspace_fence.py)
      ENGINEERING_BUS_NAME: props.peers.bus.eventBusName,
      ENGINEERING_BOARD_URL: props.peers.boardUrl,
      ENGINEERING_BROKER_URL: props.peers.brokerUrl,
      RAW_DATA_BUCKET: props.rawDataBucket.bucketName,
      ENGINEERING_WORKSPACE_BUCKET: props.workspaceBucket.bucketName,
      SUPERVISOR_RULE_NAME: ruleName,
      // The launcher's roles (launcher.py `agent_role_arns`): one ARN prefix and each name (W7d: the 4 KB headroom).
      ENGINEERING_AGENT_ROLES: stack.toJsonString({ arn_prefix: `arn:${cdk.Aws.PARTITION}:iam::${cdk.Aws.ACCOUNT_ID}:role/`,
        names: Object.fromEntries([...agentRoles].map(([agentRole, agentIam]) => [agentRole, agentIam.roleName])) }),
      // The AgentCore runtimes per language and size, once its image is pushed and named (`-c engineeringImages`) and
      // the sessions have a network (docs/deployment.md); a language without one is refused at launch.
      ENGINEERING_AGENT_RUNTIMES: stack.toJsonString(sessions.runtimes),
      // The roles on the build runtimes (`-c engineeringBuildRoles`) and their resource configuration (0: none).
      ENGINEERING_BUILD_ROLES: JSON.stringify(buildRoles(this, AGENT_ROLES)),
      ENGINEERING_BUILD_MEMORY_MIB: String(buildMemoryMiB(this)),
      // How many agent sessions this deployment runs at once (`-c engineeringMaxSessions`, the account's 5,000).
      ENGINEERING_MAX_SESSIONS: String(maxSessions(this)),
      ENGINEERING_EXTRA_EGRESS: '[]',
      // The supervisor's settable clocks (lambda/engineering/runtime/caps.py SETTABLE); {} keeps the defaults.
      ENGINEERING_TIMINGS: '{}',
      // AgentCore's rates, each session's vCPU and memory priced into its cost (`-c engineeringSessionRates`), and
      // each model's token price (`-c engineeringModelPrices`, 7.50.00): ENGINEERING_SESSION_RATES and _MODEL_PRICES.
      ...pricingEnvironment(this),
      // The benchmark's case ids, for the coach the run's retrospective asks (learning/loop.py).
      ENGINEERING_BENCHMARK_CASES: JSON.stringify(benchmarkCaseIds()),
    };
  }

  /**
   * voc-engineering-delivery, the name the inbox router invokes (engineering-bus.ts ENGINEERING_DELIVERY_FUNCTION):
   * a message for an agent, the conductor or a role of a run goes into that run's inbox (its rows in voc-engineering)
   * and its addressees are woken (lambda/engineering/runtime/delivery.py, through Supervisor.wake). The supervisor's
   * code, but a role of its own with only what a wake needs: the runs' partitions (never the registry, no delete),
   * waking a held session and handing it a fresh agent session (the agent roles trust it as a launcher, with the same
   * four session tags), continuing a held agent in a new session from its checkpoint (its AgentCore grants:
   * engineering-agentcore.ts grantSessions, no command), and its failure records. No rule switch. An invocation fails while an addressee is busy or its wake failed: Lambda retries it twice, then
   * records it in voc-engineering-dlq.
   */
  private createDelivery(
    props: WiredProps, role: iam.Role, agentRoles: Map<string, iam.Role>, environment: Record<string, string>,
  ): void {
    const { kmsKey, engineeringTable, workspaceBucket } = props;
    const dlq = props.peers.deadLetterQueue;
    // The run's inbox rows, META and its agents' session rows (claim, save, release), in the runs' partitions only.
    role.addToPrincipalPolicy(new iam.PolicyStatement({
      sid: 'RunRows',
      actions: ['dynamodb:GetItem', 'dynamodb:PutItem', 'dynamodb:UpdateItem', 'dynamodb:Query'],
      resources: [engineeringTable.tableArn],
      conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [RUN_PARTITIONS] } },
    }));
    grantLauncherRows(role, engineeringTable);   // (the spend ledger; the walls a continuation it starts says)
    const checkpoints = this.grantCheckpointReads(role, workspaceBucket);
    role.addToPrincipalPolicy(viaServices(kmsKey, ['kms:Decrypt', 'kms:GenerateDataKey'], ['s3', 'dynamodb', 'sqs']));
    acknowledgeNag(role, [{
      id: 'AwsSolutions-IAM5',
      reason: 'Read-only on the agents\' checkpoint objects of every run: a continuation restores from the latest',
      findings: [resourceFinding(checkpoints)],
    }]);
    this.grantLaunch(role, agentRoles);
    role.addToPrincipalPolicy(new iam.PolicyStatement({
      sid: 'DeliveryFailureRecords', actions: ['sqs:SendMessage'], resources: [dlq.queueArn],
    }));
    createWorkerFunction(this, 'EngineeringDelivery', {
      tree: 'engineering',
      functionName: props.uniqueName('voc-engineering-delivery'),
      handler: 'engineering/runtime/handler.delivery_handler',
      role,
      layer: props.layer,
      // A wake can start a session (a continuation); no model call.
      timeout: cdk.Duration.minutes(2),
      memorySize: 512,
      serviceName: 'voc-engineering-delivery',
      // It never takes the launch action (a continuation reuses the session's stored egress), switches no rule and
      // runs no retrospective: neither the extra egress, the rule's name nor the benchmark's cases; nor the hard cap's
      // table: only a start reads it, and the delivery has no grant on it.
      environment: Object.fromEntries(Object.entries(environment)
        .filter(([name]) => ![
          'ENGINEERING_EXTRA_EGRESS', 'SUPERVISOR_RULE_NAME', 'ENGINEERING_BENCHMARK_CASES', 'ENGINEERING_SETTINGS_TABLE',
          // (nor the session ceiling: it launches nobody; nor the harness: a continuation runs its session row's)
          // (nor voc-workspaces, W7d: a closed workspace's board and broker, fenced, send it nothing)
          'ENGINEERING_MAX_SESSIONS', 'ENGINEERING_HARNESS', 'ENGINEERING_KIRO_KEY_PARAMETER', 'WORKSPACES_TABLE',
        ].includes(name))),
      // The inbox row is written once (a conditional put), so a retry only wakes again.
      retryAttempts: 2,
      // Not destinations.SqsDestination, whose grant adds every key action: the send above and the key's use
      // through SQS below are all a failure record needs.
      onFailure: { bind: () => ({ destination: dlq.queueArn }) },
    });
  }

  /**
   * ONE fixed execution role per agent role (never per run), narrowed per session by the tags only the launcher
   * sets (ws, run, agent, connection): read its connection's cache and its run's workspace, write only its own
   * keys, call the board's and the broker's function URLs and the allowlisted models, and put events on the bus with
   * its own source. It can assume no role and use no other source.
   */
  private createAgentRole(props: WiredProps, agentRole: string, launchers: [iam.IRole, ...iam.IRole[]]): iam.Role {
    const { rawDataBucket, workspaceBucket, kmsKey, uniqueName, peers } = props;
    const id = capitalize(agentRole.replace(/-/g, '_'));
    // Only the launchers (the supervisor; the delivery function, whose wake renews a session) may assume it and tag
    // the session, and only with every session tag the conditions read (an untagged session would match no key, but
    // it is refused outright rather than relied on).
    // ...and with no other tag key (aws:TagKeys), so no session tag can stand in for the role's own tag
    // (engineering-bus-source.ts `tagAgentRole`).
    const tagged = {
      'Null': Object.fromEntries(SESSION_TAGS.map((tag) => [`aws:RequestTag/${tag}`, 'false'])),
      'ForAllValues:StringEquals': { 'aws:TagKeys': SESSION_TAGS },
    };
    const [first, ...others] = launchers;
    const role = new iam.Role(this, `EngineeringAgent${id}Role`, {
      // The broker's AGENT_ROLE_NAME_PATTERN reads the role back from this name (`voc-eng-{role}` + the naming).
      roleName: uniqueName(`voc-eng-${agentRole}`),
      assumedBy: new iam.SessionTagsPrincipal(new iam.ArnPrincipal(first.roleArn)).withConditions(tagged),
      maxSessionDuration: cdk.Duration.hours(1),
    });
    tagAgentRole(role, agentRole);
    for (const launcher of others) {
      role.assumeRolePolicy?.addStatements(new iam.PolicyStatement({
        actions: ['sts:AssumeRole', 'sts:TagSession'],
        principals: [new iam.ArnPrincipal(launcher.roleArn)],
        conditions: tagged,
      }));
    }
    const cacheObjects = rawDataBucket.arnForObjects(CACHE_KEYS);
    const runObjects = workspaceBucket.arnForObjects(RUN_KEYS);
    const ownObjects = workspaceBucket.arnForObjects(OWN_KEYS);
    acknowledgeNag(role, [{
      id: 'AwsSolutions-IAM5',
      reason: 'Object keys under ONE session-tagged prefix (the connection\'s cache, the run\'s workspace, the agent\'s own keys); the trailing wildcard is the object key, never another connection, run or agent',
      findings: [cacheObjects, runObjects, ownObjects].map(resourceFinding),
    }]);
    role.addToPolicy(new iam.PolicyStatement({
      sid: 'ReadCacheAndRun', actions: ['s3:GetObject'], resources: [cacheObjects, runObjects],
    }));
    role.addToPolicy(new iam.PolicyStatement({
      sid: 'ListCache', actions: ['s3:ListBucket'], resources: [rawDataBucket.bucketArn],
      conditions: { StringLike: { 's3:prefix': [CACHE_KEYS] } },
    }));
    role.addToPolicy(new iam.PolicyStatement({
      sid: 'ListRun', actions: ['s3:ListBucket'], resources: [workspaceBucket.bucketArn],
      conditions: { StringLike: { 's3:prefix': [RUN_KEYS] } },
    }));
    // Create-only: the bucket refuses a put without If-None-Match, so no object is ever written over.
    role.addToPolicy(new iam.PolicyStatement({ sid: 'WriteOwnKeys', actions: ['s3:PutObject'], resources: [ownObjects] }));
    // No queue: its run's messages, posted tasks included, are pushed to it by the delivery function and read
    // through the board's inbox op (its run's only).
    // The board's and the broker's function URLs (IAM-authenticated, no resource policy): the URL call, and the
    // invoke behind it only through a function URL.
    // One statement each, on its one function: the harness calls the broker's URL as the agent's own session
    // (harness/broker_client.py), and the broker refuses any operation the caller's role may not make.
    const urls = [peers.board.functionArn, peers.broker.functionArn];
    for (const [sid, fn] of [['BoardUrl', peers.board], ['BrokerUrl', peers.broker]] as const) {
      role.addToPolicy(new iam.PolicyStatement({
        sid, actions: ['lambda:InvokeFunctionUrl'], resources: [fn.functionArn],
        conditions: { StringEquals: { 'lambda:FunctionUrlAuthType': 'AWS_IAM' } },
      }));
    }
    role.addToPolicy(new iam.PolicyStatement({
      sid: 'BoardAndBrokerThroughUrls', actions: ['lambda:InvokeFunction'], resources: urls,
      conditions: { Bool: { 'lambda:InvokedViaFunctionUrl': 'true' } },
    }));
    // The bus, with its own source only: denied here for any other, and by the bus's policy too (which denies
    // every role it does not admit everything).
    role.addToPolicy(new iam.PolicyStatement({
      sid: 'PutOnTheBus', actions: ['events:PutEvents'], resources: [peers.bus.eventBusArn],
    }));
    // Under the drain switch (step 1 of 7.608.00's upgrade) the role is no publisher: the bus denies it every put.
    publishAgentRole(this, peers, agentRole, id, role);
    role.addToPolicy(new iam.PolicyStatement({
      sid: 'NoRoleChaining',
      effect: iam.Effect.DENY,
      actions: ['sts:AssumeRole', 'sts:TagSession'],
      resources: ['*'],
    }));
    role.addToPolicy(new iam.PolicyStatement({
      sid: 'OwnEventSourceOnly',
      effect: iam.Effect.DENY,
      actions: ['events:PutEvents'],
      resources: ['*'],
      conditions: { StringNotEquals: { 'events:source': eventSource(agentRole) } },
    }));
    // The bucket's key, only through S3 (its reads and its own puts): never a direct KMS call.
    role.addToPolicy(viaServices(kmsKey, ['kms:Decrypt', 'kms:GenerateDataKey'], ['s3']));
    // The Claude allowlist only: the native harness runs Claude's adaptive thinking (Q17), never a -c customModels model;
    // (7.607.00) and the agents' own models (Fable 5.2) the deployment prices (-c engineeringModelPrices), where its
    // inference scope has their profile; never to a role on Kiro, which never runs one (model_choice.native_only).
    // (8.00.00) InvokeModel and InvokeModelWithResponseStream on the same model ARNs: the native harness's calls are
    // ConverseStream (runtime/harness/stream.py), the benchmark's and a Converse fallback InvokeModel.
    grantClaudeModels(role, 'stream', { customModels: false, agentModels: agentModelsOf(this, agentRole, AGENT_ROLES) });
    return role;
  }

  private createSupervisor(
    props: WiredProps, role: iam.Role, agentRoles: Map<string, iam.Role>, ruleName: string,
    environment: Record<string, string>,
  ): lambda.Function {
    const { uniqueName, kmsKey, engineeringTable, workspaceBucket } = props;
    const stack = cdk.Stack.of(this);
    // A run's start and end (its META, its registry row) and its agents' session rows, in those partitions only
    // (a session is created with a check that its run's META is still active).
    role.addToPrincipalPolicy(new iam.PolicyStatement({
      actions: ['dynamodb:GetItem', 'dynamodb:PutItem', 'dynamodb:UpdateItem', 'dynamodb:ConditionCheckItem',
        'dynamodb:Query'],
      resources: [engineeringTable.tableArn],
      conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [RUN_PARTITIONS, RUN_REGISTRY] } },
    }));
    grantLauncherRows(role, engineeringTable);   // (the spend ledger; each started session's walls, 7.50.03)
    // A flow's month total, its budget alerts' own partition and the hard cap's row (SpendTotals, BudgetAlerts,
    // HardCapSetting).
    grantBudgetWork(role, engineeringTable, props.agentsTable);
    // (8.00.00) The runs' routing rows and the registry of the scopes with active runs (engineering-run-scopes.ts):
    // a start's puts, the tick's Query of the registry, a run's scope read by its id.
    grantRunScopeRuntime(role, engineeringTable);
    // Its one delete: an ended run's row in the registry of active runs and (8.00.00) in the registry of the scopes
    // with active runs, at its release; never a run's own rows.
    role.addToPrincipalPolicy(new iam.PolicyStatement({
      actions: ['dynamodb:DeleteItem'],
      resources: [engineeringTable.tableArn],
      conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [RUN_REGISTRY, RUN_SCOPES_PARTITION] } },
    }));
    // The agents' checkpoints, to pick the one a continuation restores from: read only.
    const checkpoints = this.grantCheckpointReads(role, workspaceBucket);
    // (7.608.00) The plan reviewers' reviews, read only: a plan check's rounds, in the tick's plan.
    grantPlanReviewReads(role, workspaceBucket);
    // The key, only through S3 (checkpoint reads) and DynamoDB (the run and session rows): never a direct KMS call.
    // (Its rule's undelivered ticks reach the DLQ through EventBridge, not this role.)
    role.addToPrincipalPolicy(viaServices(kmsKey, ['kms:Decrypt', 'kms:GenerateDataKey'], ['s3', 'dynamodb']));
    // (Its AgentCore calls, on this deployment's runtimes only: engineering-agentcore.ts grantSessions.)
    acknowledgeNag(role, [{
      id: 'AwsSolutions-IAM5',
      reason: 'Read-only on the agents\' checkpoint objects of every run: it picks the one a continuation restores from',
      findings: [resourceFinding(checkpoints)],
    }]);
    // The launcher: a 15-minute session of an agent role, with its tags (launcher.py). No IAM write anywhere: a
    // stop cuts a run's sessions by not renewing them.
    this.grantLaunch(role, agentRoles);
    // Its own rule only, by name (a reference to the rule would be a cycle: the rule targets this function).
    role.addToPrincipalPolicy(new iam.PolicyStatement({
      actions: ['events:EnableRule', 'events:DisableRule'],
      resources: [stack.formatArn({ service: 'events', resource: 'rule', resourceName: ruleName })],
    }));
    const functionName = uniqueName(RUNTIME_FUNCTION);
    this.grantLearning(props, role, functionName);
    // (7.50.00: a run's end: its issue's triage row, its manifest and index entry, Learn's read of its transcripts;
    // 7.51.00: its runs list row, and a child run's seeds; 7.52.00: a Tenets run's draft, a triage's tenets lock;
    // 7.114.00: an Understand run's pack drafts, never an approval)
    grantRunEnd(role, workspaceBucket, props.agentsTable, engineeringTable);
    // (7.615.00, slice D2b-2: a Kiro key's models listing, its one result row, create-only)
    grantKiroListing(role, props.agentsTable);
    // (8.00.00, the owner's "allow it" of 2026-12-26: a launch of a role on Kiro with a person's Fable choice reads the
    // stored key's listing for the Fable name it runs, runtime/handler.py _launch_model; GetItem on KIRO_LISTING#* alone)
    grantKiroListingReads(role, props.agentsTable);
    return createWorkerFunction(this, 'EngineeringSupervisor', {
      tree: 'engineering',
      functionName,
      handler: 'engineering/runtime/handler.lambda_handler',
      role,
      layer: props.layer,
      timeout: cdk.Duration.minutes(5),
      memorySize: 512,
      serviceName: 'voc-engineering-runtime',
      environment,
      // No asynchronous retry: its asynchronous callers are its own rule (the next tick is a minute away), its own
      // hand-on of a retrospective, whose every step is claimed by a create-only row and never raises, and
      // voc-engineering-start's hand-on of `launch_coordinator`, which never raises (a failure sends the run to a
      // person; one cut off at its limit is caught by a later tick); a retry would only repeat what those already stop.
      retryAttempts: 0,
    });
  }

  /**
   * The learning loop's grants on the runtime's role (lambda/engineering/learning/loop.py, the `retrospective`
   * action a run's end hands on): the run's own rows it already reads and writes (its board, agents and gate-record
   * keys; its `LEARN#` claims, create-only), plus only what the loop adds:
   * - the gate records the final-go tasks named, read only (`GetObject`, no listing);
   * - the skills' partitions: the coach's reads (`GetItem`), never a write (8.00.00, G155: its proposal, the
   *   version counter's `ADD` and the create-only version and `RUN#` guard, is voc-engineering-proposals', which the
   *   role invokes: `grantProposalWriter`), so nothing it runs can write over an accepted version or `HEAD`;
   * - the roles' lessons in agent memory: the scope's bounded read (`Query`, `GetItem`), never a write (the draft or
   *   its confirmation is the writer's too); never a person's memories;
   * - the scorecards: nothing (their create-only rows are the writer's; nothing here reads them back);
   * - (8.00.00) a flow's memory steps' repository memories and late reaction failures, each held to its partitions and
   *   never a delete (engineering-learning-grants.ts `grantLearningTables`); a person's note goes through the memory
   *   API (`FlowMemoryRecall`'s invoke);
   * - Converse on the allowlisted Claude models (one call per failure, at most three per run);
   * - an asynchronous invoke of this function itself, by name (a reference to it would be a cycle), so the
   *   retrospective and each failure run in invocations of their own.
   */
  private grantLearning(props: WiredProps, role: iam.Role, functionName: string): void {
    const { engineeringTable, workspaceBucket } = props;
    const gateRecords = workspaceBucket.arnForObjects(ENGINEERING_GATE_RECORD_KEYS);
    role.addToPrincipalPolicy(new iam.PolicyStatement({
      sid: 'LearningReadsGateRecords', actions: ['s3:GetObject'], resources: [gateRecords],
    }));
    acknowledgeNag(role, [{
      id: 'AwsSolutions-IAM5',
      reason: 'Read-only on the quality gate\'s record objects of every run: a retrospective reads only the keys its run\'s final-go tasks recorded',
      findings: [resourceFinding(gateRecords)],
    }]);
    // (the skills, the roles' lessons, a flow's memory steps, the late reactions: engineering-learning-grants.ts)
    grantLearningTables(role, engineeringTable);
    grantClaudeModels(role, 'invoke', { customModels: false });   // the coach asks Claude only (coach/model.py)
    grantInvokeByName(cdk.Stack.of(this), role, [functionName], 'LearningHandsOnToItself');
    grantBenchmark(role, engineeringTable, workspaceBucket);   // (8.00.00, G249: engineering-benchmark-grants.ts)
  }

  /**
   * The supervisor's EventBridge rule (TENETS.md tenet 7: schedules run on EventBridge rules): every minute,
   * created DISABLED; a run's start turns it on, and it goes off once no run is listed (handler.start_run, and its
   * settling after an end_run or a tick).
   */
  private createRule(deadLetters: sqs.IQueue, fn: lambda.Function, ruleName: string): void {
    new events.Rule(this, 'SupervisorRule', {
      ruleName,
      schedule: events.Schedule.rate(cdk.Duration.minutes(1)),
      enabled: false,
      targets: [new targets.LambdaFunction(fn, {
        event: events.RuleTargetInput.fromObject({ action: 'tick' }),
        // The next tick is a minute away: no retry, a failure is recorded instead.
        retryAttempts: 0,
        deadLetterQueue: deadLetters,
      })],
    });
  }

  /** The supervisor's own errors; its undelivered ticks are the engineering DLQ's, which alerting already watches. */
  private createAlarms(fn: lambda.Function): void {
    new cloudwatch.Alarm(this, 'SupervisorErrorsAlarm', {
      metric: fn.metricErrors({ period: cdk.Duration.minutes(5) }),
      threshold: 3, evaluationPeriods: 1,
      treatMissingData: cloudwatch.TreatMissingData.NOT_BREACHING,
      alarmDescription: 'The engineering supervisor failed 3 times in 5 minutes: agents may not be watched.',
    });
  }
}

/**
 * The engineering runtime, unless the stack's context says `engineeringAgents=false`: then nothing at all
 * (no function, no rule, no role, no grant).
 */
export function addEngineeringRuntime(scope: Construct, props: EngineeringRuntimeProps): boolean {
  refuseRemovedSettings(scope);
  if (!engineeringAgentsEnabled(scope)) return false;
  const { peers, engineeringTable, workspaceBucket } = props;
  if (!peers) throw new Error('engineeringAgents needs the engineering bus (its dead-letter queue) and broker');
  if (!engineeringTable) throw new Error('engineeringAgents needs VocCoreStack\'s voc-engineering table');
  if (!workspaceBucket) throw new Error('engineeringAgents needs VocCoreStack\'s voc-eng-workspace bucket');
  new EngineeringRuntime(scope, 'EngineeringRuntime', { ...props, peers, engineeringTable, workspaceBucket });
  return true;
}
