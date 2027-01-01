/**
 * voc-engineering-start (engineering-runtime.ts, with the engineering agents): the name the Agents API invokes for
 * `POST /agents/engineering/runs` (api-assistant-lambdas.ts, ENGINEERING_START_FUNCTION). The runtime's code, with a
 * role of its own holding only what a start needs (`startRole`), entered at `start_handler`, which takes `start_run`,
 * `restart_run` (7.51.00: a person's Resume or Restart of an ended run, as a child run, its seeds handed on to the
 * runtime's `seed_restart`) and `ask_reactions`, and refuses every other action before anything is read; it writes
 * the run and hands the coordinator's launch on to voc-engineering-runtime (`launch_coordinator`). The API's
 * role may invoke this function and never voc-engineering-runtime, so it can start a run and never tick, launch,
 * signal an agent or end a run otherwise. Since 7.50.03 it also takes `stop_run`, the run monitor's Stop of a whole
 * run (lambda/engineering/runtime/stop.py): it ends the run (its META, its tasks, its launch holds) or records the
 * request, and hands the rest on to voc-engineering-runtime (`end_run`, `stop_run`), so a Stop never needs the
 * runtime's own function or the bus. Since 7.51.02 it takes `signal_run` too, a person's Pause, Resume and Save of a
 * run and an agent's Save, Pause, Resume, Shut down, Stop now and Restart (lambda/engineering/runtime/run_signals.py):
 * it checks the run, the agent and the state (never while a Stop is under way), records who asked on a `RUNLOG#` row
 * (D4) and hands the signal on to voc-engineering-runtime's `signal`, with the grants it already had (its run rows'
 * reads and puts, its invoke of the runtime): the Agents API reaches the signals through it, never the runtime's own
 * function. Since 7.47.00 the agents' heartbeat invokes it too, by name (agent-heartbeat-engineering.ts: an
 * engineering agent's trigger), and a start that resolves its commit calls the broker's `head` (its function URL, which
 * admits this role for that operation and, since 7.52.00, `push_approved_docs`, the `publish_docs` action's: an
 * administrator's request for the approved docs' pull request; the broker holds every check, this role holds no
 * repository credential and no knowledge row). Pay per use: no fixed cost.
 */
import * as cdk from 'aws-cdk-lib';
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';
import type * as kms from 'aws-cdk-lib/aws-kms';
import type * as lambda from 'aws-cdk-lib/aws-lambda';
import type { Construct, IConstruct } from 'constructs';

import { ENGINEERING_START_FUNCTION_BASE_NAME } from '../utils/function-names';
import { grantFunctionUrlCall } from '../utils/function-url-grants';
import { createWorkerFunction, grantInvokeByName, workerRole } from '../utils/worker-lambda';
import { engineeringKeysOf } from './core-buckets';
import { grantRunScopeStart } from './engineering-run-scopes';
import {
  START_WRITES_POLICY_ID, addEngineeringWrite, engineeringWritesIn, grantRunHistory,
} from './engineering-core-writes';
import { grantWorkspaceStatusRead } from '../utils/workspace-resolution-grants';
import { ENGINEERING_SETTINGS_PARTITIONS, grantKiroListingReads, viaServices } from './engineering-runtime-grants';

/** `-c engineeringRunCapUsd` and `-c engineeringRunTokenCap`: every run's cost and token caps (TENETS.md tenet 7). */
const RUN_CAPS = [
  { context: 'engineeringRunCapUsd', env: 'ENGINEERING_RUN_CAP_USD', fallback: '50', pattern: /^\d+(\.\d{1,2})?$/,
    unit: 'amount of dollars and cents' },
  { context: 'engineeringRunTokenCap', env: 'ENGINEERING_RUN_TOKEN_CAP', fallback: '10000000', pattern: /^\d+$/,
    unit: 'whole number of model tokens' },
] as const;

/**
 * The Agents API's environment for the caps every run it starts gets (agents_handler.py start_engineering_run): its
 * cost cap (default 50 USD; the hard cap, when on, lowers it to what is left of the flow's month) and its model tokens
 * (default 10 million). A value that is not a positive number fails the synth, so no deployment starts an uncapped run.
 */
export function engineeringRunCaps(scope: Construct): Record<string, string> {
  return Object.fromEntries(RUN_CAPS.map(({ context, env, fallback, pattern, unit }) => {
    const raw: unknown = scope.node.tryGetContext(context);
    const text = raw === undefined || raw === null || raw === '' ? fallback : String(raw).trim();
    if (!pattern.test(text) || Number(text) <= 0) throw new Error(`-c ${context} is a positive ${unit}.`);
    return [env, text];
  }));
}

interface StartProps {
  /** The owning stack's prefix-aware `uniqueName()`. */
  uniqueName: (baseName: string) => string;
  layer: lambda.ILayerVersion;
  kmsKey: kms.IKey;
  /** voc-engineering: the runs' partitions and the registry of active runs. */
  engineeringTable: dynamodb.ITable;
  /** voc-agents: the administrators' hard cap row, read at a budgeted start. */
  agentsTable: dynamodb.ITable;
  /** voc-aggregates: the model check's row, read at a first start and a restart naming a model (its GetItem:
   *  `StartReadsTheModelCheck`), and (8.00.00) the starter's way of working, its `mode` alone
   *  (`StartReadsTheWayOfWorking`). */
  aggregatesTable: dynamodb.ITable;
  /** voc-workspaces (8.00.00, W7d): a workspace's status, which the start and the runtime read before they write. */
  workspacesTable: dynamodb.ITable;
  /** The supervisor's EventBridge rule, which a start switches on. */
  ruleName: string;
  /** The supervisor's environment; the start takes all of it but the benchmark's cases (it runs no retrospective). */
  environment: Record<string, string>;
  /** voc-engineering-runtime, which launches the run's coordinator once the run is written. */
  runtime: lambda.IFunction;
  /** The connector broker, whose function URL a start that resolves its commit calls for its `head` (7.47.00). */
  broker: lambda.IFunction;
  /** The broker's admission of this function's role for `head` alone (EngineeringBroker.admitStart). */
  admitStart: (role: iam.IRole, functionName: string) => void;
}

/**
 * What a start writes (lambda/engineering/runtime/runs.py RunStore.start, needs_human): its run's partition, the registry
 * and (7.51.00) its month's runs list.
 */
const startPartitions = (scope: IConstruct): string[] => [...runPartitions(scope),
  ...engineeringKeysOf(scope, (keys) => `WS#${keys.workspace}#RUNS`), ...engineeringKeysOf(scope, (keys) => keys.runlistPartitions)];
/**
 * The runs' partitions alone, never the registry: a Stop reads its run's tasks and agents there (7.50.03:
 * runtime/stop.py), a restart its parent's flow plan (its tasks and step rows, 7.51.00). Under each scope a grant
 * names (`default` and one workspace id), never `WS#*#…`, whose `*` crosses `#` (the PR #606 review).
 */
const runPartitions = (scope: IConstruct): string[] => engineeringKeysOf(scope, (keys) => `WS#${keys.workspace}#RUN#*`);

/** The model check's row's partition (lambda/shared/model_pick.py CHECK_KEY's pk). */
const MODEL_CHECK_PARTITION = 'SETTINGS#model_check';
/** (8.00.00) The people's flag partitions (lambda/shared/user_flags.py USERFLAGS_PREFIX; the way of working's row). */
const START_PEOPLE_PARTITIONS = 'USERFLAGS#*';
/** The way-of-working row's attributes a start may read: its key, and `mode` (connectors/dial.py MODE_ATTRIBUTE). */
const START_PEOPLE_ATTRIBUTES = ['pk', 'sk', 'mode'];

/** One read `action` on `table`, held by `dynamodb:LeadingKeys` (`StringLike`) to the partition patterns `partitions`. */
function keyedRead(sid: string, action: string, table: dynamodb.ITable,
  partitions: string | readonly string[]): iam.PolicyStatement {
  return new iam.PolicyStatement({
    sid, actions: [action], resources: [table.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [partitions].flat() } },
  });
}

/**
 * voc-engineering-start's own role (TENETS.md tenet 6: a role per Lambda), with only what `start_run` without its launch
 * (and `restart_run`, 7.51.00: a child run, its parent's partition read) uses: the run's rows, its registry row and its
 * runs list row (GetItem, PutItem, UpdateItem: the start's transaction, a decision point),
 * a flow's month total and the hard cap's row (GetItem, at a budgeted start), the stack's key through DynamoDB, its
 * rule switched on (never off), and the runtime invoked by name for the launch. Since 7.50.03 a Stop: Query of the run's
 * own partition (its tasks and agent rows, `StopRunReads`), its writes those of the run's rows above. Since 7.51.02 a
 * person's signal, with nothing more: its checks read the run's META, the agent's row and its task (GetItem), its
 * `RUNLOG#` row is a put in the run's partition (`StartRunRows`), its hand-on the runtime's invoke (`HandTheLaunchOn`).
 * No agent session, no AssumeRole of an agent role, no bus, no delete, no registry query: the supervisor's role keeps
 * those.
 */
function startRole(scope: Construct, props: StartProps): iam.Role {
  const role = workerRole(scope, 'EngineeringStartRole');
  // (8.00.00, stream A5) Its every voc-engineering write in a VocCoreStack policy (engineering-core-writes.ts).
  engineeringWritesIn(role, props.engineeringTable, START_WRITES_POLICY_ID,
    'The engineering start function\'s writes of the engineering table: a run\'s start, restart, Stop, signals, '
      + 'caps raise and budget hold');
  const stack = cdk.Stack.of(scope);
  addEngineeringWrite(role, new iam.PolicyStatement({
    sid: 'StartRunRows',
    actions: ['dynamodb:GetItem', 'dynamodb:PutItem', 'dynamodb:UpdateItem'],
    resources: [props.engineeringTable.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': startPartitions(role) } },
  }));
  // (8.00.00) The run's routing row and its row in the registry of the scopes with active runs, in the same
  // transaction (engineering-run-scopes.ts).
  grantRunScopeStart(role, props.engineeringTable);
  // (8.00.00, stream A5) A start's, a Stop's, a signal's and a caps raise's history rows in the runs' audit partitions.
  grantRunHistory(role, props.engineeringTable);
  // A Resume or Restart of an ended run (7.51.00, restart_run): its parent's partition read (the flow's plan: its tasks
  // and step rows), so the child inherits the steps the parent had done. Reads only, the runs' partitions only.
  role.addToPrincipalPolicy(keyedRead('RestartReadsTheParent', 'dynamodb:Query', props.engineeringTable, runPartitions(role)));
  role.addToPrincipalPolicy(keyedRead('StopRunReads', 'dynamodb:Query', props.engineeringTable, runPartitions(role)));
  role.addToPrincipalPolicy(keyedRead('StartFlowMonthTotal', 'dynamodb:GetItem', props.engineeringTable,
    engineeringKeysOf(role, (keys) => keys.spendPartitions)));
  // (8.00.00, lambda/engineering/budget_holds.py) A hard-capped start holds its cap on the flow's month: the month
  // total's held_usd and the run's HOLD# row, in one transaction of two updates, and gives it back when the start
  // fails after it. UpdateItem only, the spend partitions only (the code ADDs to the total and writes the hold row).
  addEngineeringWrite(role, new iam.PolicyStatement({
    sid: 'StartBudgetHold', actions: ['dynamodb:UpdateItem'], resources: [props.engineeringTable.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': engineeringKeysOf(role, (keys) => keys.spendPartitions) } },
  }));
  // (8.00.00) The engineering settings a first start reads (the hard cap, the roles' models, the Fable switch): the
  // run's scope's own, the deployment's partition or any one workspace's.
  role.addToPrincipalPolicy(keyedRead('StartHardCapSetting', 'dynamodb:GetItem', props.agentsTable,
    ENGINEERING_SETTINGS_PARTITIONS));
  // (7.616.00) The stored Kiro key's listed models, where a judgement seat on Kiro takes Fable at a start: read only.
  grantKiroListingReads(role, props.agentsTable);
  // The model check's row (lambda/shared/model_pick.py CHECK_KEY), read at a first start and a restart naming a
  // model, to judge its roles' models
  // (engineering/runtime/model_check_start.py): its partition alone, read only; none of the model settings' rows.
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'StartReadsTheModelCheck', actions: ['dynamodb:GetItem'], resources: [props.aggregatesTable.tableArn],
    conditions: { 'ForAllValues:StringEquals': { 'dynamodb:LeadingKeys': [MODEL_CHECK_PARTITION] } },
  }));
  // (8.00.00, G173) The way of working of the person starting a run (lambda/engineering/connectors/dial.py, read by
  // handler.py `_start_dial`), written on its META for the conductor: a GetItem in the people's flag partitions alone,
  // of the row's `mode` alone (a projection: any other attribute, or the whole item, is denied), as the broker's own
  // `WaysOfWorking` statement (engineering-broker.ts).
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'StartReadsTheWayOfWorking', actions: ['dynamodb:GetItem'], resources: [props.aggregatesTable.tableArn],
    conditions: {
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [START_PEOPLE_PARTITIONS] },
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': START_PEOPLE_ATTRIBUTES },
      StringEqualsIfExists: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
      // ForAllValues passes a request naming no attribute vacuously: without this it would read the whole row.
      Null: { 'dynamodb:Attributes': 'false' },
    },
  }));
  role.addToPrincipalPolicy(viaServices(props.kmsKey, ['kms:Decrypt', 'kms:GenerateDataKey'], ['dynamodb']));
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'SwitchTheSupervisorOn', actions: ['events:EnableRule'],
    resources: [stack.formatArn({ service: 'events', resource: 'rule', resourceName: props.ruleName })],
  }));
  grantInvokeByName(stack, role, [props.runtime.functionName], 'HandTheLaunchOn');
  // An engineering agent's start resolves its commit (7.47.00): the broker's `head`, through its function URL with IAM
  // auth only, as the agents and the runtime call it; the broker admits this role for that operation and, since 7.52.00,
  // `push_approved_docs` (publish_docs) alone.
  grantFunctionUrlCall(role, props.broker, { url: 'StartBrokerHead', throughUrl: 'StartBrokerHeadThroughUrl' });
  return role;
}

export function createEngineeringStart(scope: Construct, props: StartProps): lambda.Function {
  const functionName = props.uniqueName(ENGINEERING_START_FUNCTION_BASE_NAME);
  const role = startRole(scope, props);
  props.admitStart(role, functionName);
  // (8.00.00, W7d) The writers' fence (lambda/engineering/workspace_fence.py): the start's and the runtime's read of a
  // workspace's META status, the one GetItem every writer of a workspace's data makes (`grantWorkspaceStatusRead`).
  for (const fenced of [role, props.runtime.role]) if (fenced !== undefined) grantWorkspaceStatusRead(fenced, props.workspacesTable);
  return createWorkerFunction(scope, 'EngineeringStart', {
    tree: 'engineering',
    functionName,
    handler: 'engineering/runtime/handler.start_handler',
    role,
    layer: props.layer,
    // A start only writes the run and switches the rule on, then hands the coordinator's launch on to
    // voc-engineering-runtime (`launch_coordinator`, asynchronously: its 5 minutes cover a session's start, which API
    // Gateway's 29 s could not): the API waits 25 s for this, and answers 202 once the run is written.
    timeout: cdk.Duration.seconds(30),
    memorySize: 512,
    serviceName: 'voc-engineering-start',
    environment: {
      ...Object.fromEntries(Object.entries(props.environment).filter(([name]) => name !== 'ENGINEERING_BENCHMARK_CASES')),
      // Where the launch is handed on (its role's HandTheLaunchOn).
      ENGINEERING_RUNTIME_FUNCTION: props.runtime.functionName,
      // The model check's table, a start's alone (`StartReadsTheModelCheck`): the supervisor's launches read no check.
      AGGREGATES_TABLE: props.aggregatesTable.tableName,
    },
    // Never retried: an asynchronous invoke (which the API's grant would allow) is not retried either.
    retryAttempts: 0,
  });
}
