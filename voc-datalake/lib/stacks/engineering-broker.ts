/**
 * The engineering agents' connector broker (VocProcessingStack, with the engineering agents, on by default;
 * docs/autonomous-engineering.md, "Repository connectors").
 *
 *   agent session (assumed agent role) ──SigV4──▶ function URL (AWS_IAM) ──▶ voc-engineering-broker
 *
 * The only code that will hold a repository host's credential. It takes the caller's role, run and agent from the
 * request's assumed-role identity (lambda/engineering/connectors/identity.py), never from the body.
 *
 * What exists: the caller identity, the operations per role, the write rules and the GitHub and GitLab clients
 * (lambda/engineering/connectors/github.py, gitlab.py, each connection on its own host's: router.py), which read a
 * connection's GitHub App credential or GitLab project access token from the SSM SecureString
 * `/[<prefix>-]voc/engineering/{connection_id}` (credentials.py; the same grant below covers both); the run's record,
 * the board's GO ledger and a person's go (records.py), the committer's submitted patch (patches.py) and the dial
 * (dial.py), all read, never written. Beyond writing its own log group (lib/utils/lambda-log-grants.ts), the role holds exactly:
 * - `ssm:GetParameter` on the connections' parameters (no other parameter, no put or delete) and `kms:Decrypt` on
 *   the stack's key through SSM (`kms:ViaService`) only for those parameters (the `PARAMETER_ARN` context);
 * - `dynamodb:GetItem` and `dynamodb:Query` on voc-engineering, only in the runs' partitions (`WS#<scope>#RUN#*`, as a
 *   `dynamodb:LeadingKeys` condition): the run's META and its `GO#person` row by key, its `TASK#` rows by one Query
 *   (IAM cannot narrow a GetItem by sort key; the code reads those rows only);
 * - `dynamodb:GetItem` on the aggregates table, only in the people's flag partitions (`USERFLAGS#*`): the way of
 *   working of the person who started a run (shared/ai_mode.py), and of that row only `mode` (with its key: a
 *   `dynamodb:Attributes` condition, the read a projection);
 * - `s3:GetObject` on voc-eng-workspace's agents' patches and final-go and gate-runner agents' gate records only
 *   (`ws/<scope>/runs/*\/commits/*\/_patches/*`, `ws/<scope>/runs/*\/final-go-*\/commits/*\/_gate/*`,
 *   `ws/<scope>/runs/*\/gate-runner-*\/commits/*\/_gate/*`, under each scope a grant names, core-buckets.ts
 *   `engineeringGrantScopesOf`; no ListBucket, so a key never written answers 403,
 *   read as missing);
 * - `dynamodb:GetItem`, `dynamodb:PutItem` and `dynamodb:UpdateItem` on voc-engineering, only in the runs' writes'
 *   partitions (`WS#<scope>#WRITES#*`, never a run's own) and of a row only a write claim's attributes (7.02.00: each write
 *   made once per caller, attempt, operation and what it writes, records.py WriteClaims; since 7.09.00 also the run's
 *   pull request's row, `PULL_REQUEST` in the same partition with the same attributes, so no new grant), with
 *   `kms:GenerateDataKey` on the stack's key through DynamoDB only, for it;
 * - `dynamodb:Query` on voc-engineering, only in those writes' partitions (7.10.00: the run's recorded pull request,
 *   its author's done claims, for the runtime's reactions read; run_links.py run_pull_request), read only;
 * - `dynamodb:Query` on voc-agents, only in the connections' CI attestations' partitions (`CONNECTIONS#*#CI#*`, 7.04.00:
 *   the newest version of the run's connection's attestation, connectors/attestations.py) and of a row only its key,
 *   `state`, `repository` and `version` (a projection: a `dynamodb:Attributes` condition);
 * - `kms:Decrypt` on the stack's key through DynamoDB and S3 only;
 * - since 7.52.00, for voc-engineering-start's `push_approved_docs` and the agents' read of the accepted tenets:
 *   `dynamodb:GetItem` on voc-engineering, only in the repositories' partitions (`WS#<scope>#REPO#*`, each scope a grant
 *   names: core-buckets.ts `engineeringGrantScopesOf`; the knowledge packs' versions and their rendering, the tenets'
 *   versions), read only; `s3:GetObject` on the knowledge packs' objects (`ws/<scope>/knowledge/*`); and the docs writes' claims in the connections' docs partitions (`WS#<scope>#DOCS#*`, records.py
 *   DocsClaims) with the claims' own grant and attributes.
 * - since 7.60.00, for a fine-grained connection's push and pull request: `ssm:GetParameter` on the write tokens'
 *   parameters alone (`/[<prefix>-]voc/engineering-token/*`, beside the connections' path and never under it), and
 *   `kms:Decrypt` of the stack's key only through SSM and only for those parameters; no other role reads them
 *   (engineering-write-tokens.test.ts pins it, negatively, for every other role of the engineering agents);
 * - since 7.57.00, for its `open_upstream_pr` (a fork connection's pull request to the upstream, one click away: the
 *   app never opens it itself, 7.58.00), no grant of its own: the upstream is read with the fork's own token, and the
 *   run's upstream pull request's record is a claim row in the runs' writes' partitions, under the claims' grant above.
 * No other write to any table or bucket. The function URL has no
 * resource-based policy, so only identities of this account that an IAM policy grants `lambda:InvokeFunctionUrl`
 * on it can call it: the agent roles (engineering-runtime.ts) and, since 7.10.00, voc-engineering-runtime's role for the
 * `reactions` operation alone (engineering-reactions.ts; `admitRuntime`). Idle, it costs nothing (tenet 7): standard
 * SSM parameters have no monthly charge.
 */
import * as cdk from 'aws-cdk-lib';
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';
import type * as kms from 'aws-cdk-lib/aws-kms';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import type * as s3 from 'aws-cdk-lib/aws-s3';
import { Construct, type IConstruct } from 'constructs';

import { booleanContextFlag } from '../utils/context-flag';
import { engineeringFamilyPartitions } from '../utils/engineering-partitions';
import { ENGINEERING_CI_LAYER_DIR, SIGNING_LAYER_DIR, dependencyLayer } from '../utils/dependency-layers';
import { tableKeyStatement } from '../utils/dynamodb-key-grant';
import { acknowledgeNag, resourceFinding } from '../utils/nag-ack';
import { grantParameters } from '../utils/parameter-grants';
import { createWorkerFunction, workerRole } from '../utils/worker-lambda';
import { engineeringGrantScopesOf, engineeringKeysOf, engineeringObjectArns } from './core-buckets';
import { grantRunScopeRead } from './engineering-run-scopes';
import {
  grantFreezeRefusalReads, grantWorkspaceSlugRead, grantWorkspaceStatusRead,
} from '../utils/workspace-resolution-grants';

/** The CDK context key that deploys the engineering agents (on by default; `false` leaves them out). */
const ENGINEERING_AGENTS_CONTEXT_KEY = 'engineeringAgents';

/**
 * The agent roles' IAM role names before the stack's naming (`[prefix-]voc-eng-{role}-<account>-<region>`), `{role}`
 * being an agent role of lambda/engineering/connectors/identity.py AGENT_ROLES.
 */
export const ENGINEERING_ROLE_NAME_TEMPLATE = 'voc-eng-{role}';

/** The connections' credentials, one SecureString each under this path (lambda/engineering/connectors/credentials.py). */
const ENGINEERING_PARAMETER_PATH = 'voc/engineering/';
/**
 * The fine-grained connections' write tokens (7.60.00, credentials.py WriteTokens), one SecureString each, beside the
 * connections' path and never under it: no grant on `/[<prefix>-]voc/engineering/*` reaches them.
 */
const ENGINEERING_TOKEN_PARAMETER_PATH = 'voc/engineering-token/';

/**
 * `/voc/engineering/`, or `/<prefix>-voc/engineering/` on a prefixed deployment (the prefix on the `voc` segment, as
 * `DeploymentNaming.prefixed` places it; lib/utils/radar-exa-parameter.ts does the same): the broker's
 * `ENGINEERING_PARAMETER_PREFIX`.
 */
export function engineeringParameterPrefix(deploymentPrefix: string | undefined): string {
  return deploymentPrefix ? `/${deploymentPrefix}-${ENGINEERING_PARAMETER_PATH}` : `/${ENGINEERING_PARAMETER_PATH}`;
}

/**
 * (8.00.00, W5b) The segment a workspace's own engineering credentials sit under, before its id, in each of the
 * engineering parameters' paths (`…/engineering/ws/<ws>/…`, `…/engineering-token/ws/<ws>/…`,
 * `…/engineering-kiro/ws/<ws>/api-key`); the deployment's own scope keeps the names of before. LOCKSTEP with
 * lambda/shared/engineering_parameters.py `WORKSPACE_SEGMENT`. The connections' and write tokens' grants
 * (`…/engineering/*`, `…/engineering-token/*`) already reach it.
 */
export const WORKSPACE_PARAMETERS_SEGMENT = 'ws/';

/**
 * Every connection's parameter (`/[<prefix>-]voc/engineering/*`) in `stack`'s account and region: the broker reads them,
 * the Agents API writes and deletes them (api-assistant-lambdas.ts).
 */
export function engineeringParameterArns(stack: cdk.Stack, deploymentPrefix: string | undefined): string {
  return stack.formatArn({
    service: 'ssm', resource: 'parameter', resourceName: `${engineeringParameterPrefix(deploymentPrefix).slice(1)}*`,
    arnFormat: cdk.ArnFormat.SLASH_RESOURCE_NAME,
  });
}

/** `/voc/engineering-token/`, or `/<prefix>-voc/engineering-token/`: the broker's and the Agents API's
 * `ENGINEERING_TOKEN_PARAMETER_PREFIX` (7.60.00). */
export function engineeringTokenParameterPrefix(deploymentPrefix: string | undefined): string {
  return deploymentPrefix ? `/${deploymentPrefix}-${ENGINEERING_TOKEN_PARAMETER_PATH}` : `/${ENGINEERING_TOKEN_PARAMETER_PATH}`;
}

/** Every write token's parameter (`/[<prefix>-]voc/engineering-token/*`): the broker reads them, the Agents API puts and
 * deletes them (api-assistant-lambdas.ts), and no other role reaches them. */
export function engineeringTokenParameterArns(stack: cdk.Stack, deploymentPrefix: string | undefined): string {
  return stack.formatArn({
    service: 'ssm', resource: 'parameter', resourceName: `${engineeringTokenParameterPrefix(deploymentPrefix).slice(1)}*`,
    arnFormat: cdk.ArnFormat.SLASH_RESOURCE_NAME,
  });
}

/** `lambda/engineering/connectors/handler.py`, path-style inside the worker bundle. */
const BROKER_HANDLER = 'engineering/connectors/handler.lambda_handler';

/** The runs' partitions in voc-engineering (`WS#<ws>#RUN#<run>`: META, TASK#, GO#person), a LeadingKeys pattern under
 *  each scope an engineering grant names (8.00.00, lib/utils/engineering-partitions.ts: never `WS#*#`, as below). */
const brokerRunPartitions = (scope: IConstruct): string[] => engineeringFamilyPartitions(scope, 'RUN');
/** The people's flag partitions in the aggregates table (shared/user_flags.py USERFLAGS_PREFIX; ai_mode's row). */
const BROKER_PEOPLE_PARTITIONS = 'USERFLAGS#*';
/**
 * The workspace keys the broker reads: an agent's submitted patches and the gate records (workspace/layout.py:
 * `ws/<ws>/runs/<run>/<agent>/commits/<sha>/_<kind>/attempt-<n>/<name>`). The workspace is spelled out, as in
 * every grant on the bucket (core-buckets.ts).
 */
const brokerWorkspaceKeys = (workspace: string): string[] => [
  `ws/${workspace}/runs/*/commits/*/_patches/*`,
  // Only a final-go agent's and a gate runner's gate records (`<agent>` is `final-go-<n>`, `gate-runner-<n>`): the
  // GO ledger reads the final go's GO and the gate runner's GO on the same tree (flow/ledger.py go_tree), no other's.
  `ws/${workspace}/runs/*/final-go-*/commits/*/_gate/*`,
  `ws/${workspace}/runs/*/gate-runner-*/commits/*/_gate/*`,
];
/** The way-of-working row's attributes the broker may read (its key, and `mode`: connectors/dial.py MODE_ATTRIBUTE). */
const BROKER_PEOPLE_ATTRIBUTES = ['pk', 'sk', 'mode'];
/**
 * A write's claim row's attributes, all the broker may write (connectors/records.py WriteClaims; the run's pull
 * request's row uses `op`, `at` and `result` of them: run_links.py).
 */
const BROKER_CLAIM_ATTRIBUTES = ['pk', 'sk', 'state', 'op', 'at', 'result', 'closed_at'];
/**
 * (8.00.00, D4) A host write's audit row's attributes (connectors/records.py HOSTWRITE_ATTRIBUTES): put only, in the
 * claims' own partitions, never updated by this grant (the claims' statement does not take `actor` or `target`).
 */
const BROKER_HOSTWRITE_ATTRIBUTES = ['pk', 'sk', 'op', 'at', 'actor', 'target'];
/** The runs' writes' partitions (`WS#<ws>#WRITES#<run>`, records.py writes_pk): the claim rows', and nothing else. */
const brokerWritePartitions = (scope: IConstruct): string[] => engineeringFamilyPartitions(scope, 'WRITES');
/**
 * The connections' docs writes' partitions (7.52.00, `WS#<ws>#DOCS#<connection>`, records.py docs_pk): the approved
 * docs' claim rows, once per (connection, kind, version), with a run's claims' attributes.
 */
const brokerClaimPartitions = (scope: IConstruct): string[] => [...brokerWritePartitions(scope),
  ...engineeringFamilyPartitions(scope, 'DOCS')];
/** (8.00.00, the owner's decision #9) The host writes' audit partitions (records.py hostwrite_pk:
 *  `WS#<scope>#AUDIT#hostwrite#WRITES#<run>`, `…#AUDIT#hostwrite#DOCS#<connection>`), apart from the claims'. */
const BROKER_HOSTWRITE_AUDIT_FAMILY = 'AUDIT#hostwrite';
const brokerHostWriteAuditPartitions = (scope: IConstruct): string[] =>
  engineeringFamilyPartitions(scope, BROKER_HOSTWRITE_AUDIT_FAMILY);
/**
 * The connections' CI attestations' partitions in voc-agents (`CONNECTIONS#<ws>#CI#<connection>`, attestations.py
 * attestation_pk): beside the connections' own (`CONNECTIONS#<ws>`), which this pattern does not match.
 */
const BROKER_ATTESTATION_PARTITIONS = 'CONNECTIONS#*#CI#*';
/** An attestation version's attributes the broker may read (attestations.py BROKER_ATTRIBUTES). */
const BROKER_ATTESTATION_ATTRIBUTES = ['pk', 'sk', 'state', 'repository', 'version'];

/**
 * Whether this synth deploys the engineering agents: on by default, `-c engineeringAgents=false` leaves them out (CLI
 * context arrives as a string), strictly parsed: a typo fails the synth instead of deploying the opposite. The one
 * parser of the flag (core, processing, runtime).
 */
export function engineeringAgentsEnabled(scope: Construct): boolean {
  return booleanContextFlag(scope.node.tryGetContext(ENGINEERING_AGENTS_CONTEXT_KEY), ENGINEERING_AGENTS_CONTEXT_KEY,
    true, `Use -c ${ENGINEERING_AGENTS_CONTEXT_KEY}=true or false.`);
}

export interface EngineeringBrokerProps {
  uniqueName: (baseName: string) => string;
  /** The agent roles' IAM role names, `{role}` standing for the role (identity.py ROLE_PLACEHOLDER). */
  roleNamePattern: string;
  layer: lambda.ILayerVersion;
  /** The stack's customer-managed key, which encrypts the connections' SecureString parameters. */
  kmsKey: kms.IKey;
  deploymentPrefix: string | undefined;
  /** voc-engineering (VocCoreStack): the runs' META, tasks and a person's go, read only. */
  engineeringTable: dynamodb.ITable;
  /** voc-eng-workspace (VocCoreStack): the agents' submitted patches and the gate records, read only. */
  workspaceBucket: s3.IBucket;
  /** The aggregates table: the people's way of working (shared/ai_mode.py), read only. */
  aggregatesTable: dynamodb.ITable;
  /** voc-agents (VocCoreStack): the connections' CI attestations, read only (7.04.00). */
  agentsTable: dynamodb.ITable;
  /** voc-workspaces (VocCoreStack): M3's freeze row, the cut-over's mark and the default slug's guard, read only,
   *  so its writes are refused under the freeze and after the move (engineering/freeze.py). */
  workspacesTable: dynamodb.ITable;
  /** (8.00.00, G246) The web app's domain (VocCoreStack's distribution): the run's pull request names the address of
   *  its pull request report there (lambda/engineering/run_pages.py). */
  frontendDomainName: string;
}

export class EngineeringBroker extends Construct {
  /** The broker: the agent roles may call its function URL (engineering-runtime.ts). */
  public readonly function: lambda.IFunction;
  /** Its function URL (IAM authentication), handed to every agent's harness as `VOC_BROKER_URL`. */
  public readonly url: string;
  /** The connections' credentials it reads, which the checkout cache's writer reads the same way. */
  public readonly connectionParameters: ConnectionParameters;
  /** cryptography for the App JWT: the GitHub Apps' token function shares it (engineering-app-tokens.ts). */
  public readonly signingLayer: lambda.ILayerVersion;
  /** The function itself, whose environment admits the runtime (`admitRuntime`). */
  private readonly brokerFunction: lambda.Function;

  constructor(scope: Construct, id: string, props: EngineeringBrokerProps) {
    super(scope, id);
    const functionName = props.uniqueName('voc-engineering-broker');
    const stack = cdk.Stack.of(this);
    const parameterPrefix = engineeringParameterPrefix(props.deploymentPrefix);
    const role = workerRole(this, 'Role');
    const broker = createWorkerFunction(this, 'Function', {
      tree: 'engineering',
      functionName,
      handler: BROKER_HANDLER,
      role,
      layer: props.layer,
      // A push rebuilds every commit with the Git Data API (a tree and a commit per commit, a blob per binary file, then
      // the ref once), one request after another: 30 s was shorter than a large bundle's chain. Idle cost is nil either way.
      timeout: cdk.Duration.seconds(120),
      memorySize: 256,
      environment: {
        AGENT_ROLE_NAME_PATTERN: props.roleNamePattern,
        ENGINEERING_PARAMETER_PREFIX: parameterPrefix,
        // (7.60.00: the write tokens' path, this function's alone of the engineering agents' roles)
        ENGINEERING_TOKEN_PARAMETER_PREFIX: engineeringTokenParameterPrefix(props.deploymentPrefix),
        ENGINEERING_TABLE: props.engineeringTable.tableName,
        ENGINEERING_WORKSPACE_BUCKET: props.workspaceBucket.bucketName,
        AGGREGATES_TABLE: props.aggregatesTable.tableName,
        ENGINEERING_CONNECTIONS_TABLE: props.agentsTable.tableName,
        WORKSPACES_TABLE: props.workspacesTable.tableName,
        // (8.00.00, G246) the origin of the run's pull request report address (lambda/engineering/run_pages.py)
        FRONTEND_URL: `https://${props.frontendDomainName}`,
      },
      serviceName: 'voc-engineering-broker',
    });
    // cryptography signs the GitHub App's JWT (RS256): the signing layer, for this function and the GitHub Apps' token
    // function (7.45.00, engineering-app-tokens.ts), the stack's only two that sign.
    this.signingLayer = dependencyLayer(this, 'SigningDepsLayer', SIGNING_LAYER_DIR,
      'RS256 signing for the engineering broker (GitHub App JWT; ARM64/Graviton)');
    broker.addLayers(this.signingLayer);
    // PyYAML reads a GitLab project's CI files before a push (connectors/ci_yaml.py): its own small layer.
    broker.addLayers(dependencyLayer(this, 'CiDepsLayer', ENGINEERING_CI_LAYER_DIR,
      'YAML reader for the engineering broker (GitLab CI files; ARM64/Graviton)'));
    this.connectionParameters = { prefix: parameterPrefix, arns: engineeringParameterArns(stack, props.deploymentPrefix) };
    grantConnectionCredentials(role, props.kmsKey, this.connectionParameters.arns);
    grantWriteTokenReads(role, props.kmsKey, engineeringTokenParameterArns(stack, props.deploymentPrefix));
    grantRunRecordReads(role, props);
    // M3's freeze and the move (3g3-c Option A's rest, slice 2): the three rows, each its own GetItem, read only
    grantFreezeRefusalReads(role, props.workspacesTable);
    // (8.00.00, W7d) the writers' fence: a workspace's META status (lambda/engineering/workspace_fence.py)
    grantWorkspaceStatusRead(role, props.workspacesTable);
    // (8.00.00, G246) a workspace's slug: the run page's address, /workspace/<slug> (lambda/engineering/run_pages.py)
    grantWorkspaceSlugRead(role, props.workspacesTable);
    this.url = broker.addFunctionUrl({ authType: lambda.FunctionUrlAuthType.AWS_IAM }).url;
    this.function = broker;
    this.brokerFunction = broker;
  }

  /**
   * Admit voc-engineering-runtime (7.10.00, engineering-reactions.ts) as the one caller besides the agents, for the
   * `reactions` operation alone: its execution role's name and its function's (Lambda names the role's session after
   * the function), which the broker checks the caller's assumed-role identity against (connectors/identity.py
   * runtime_caller_from_event). The function URL stays without a resource-based policy: the runtime's role reaches it
   * through its own IAM grant, as the agent roles do.
   */
  public admitRuntime(role: iam.IRole, functionName: string): void {
    this.brokerFunction.addEnvironment('ENGINEERING_RUNTIME_ROLE_NAME', role.roleName);
    this.brokerFunction.addEnvironment('ENGINEERING_RUNTIME_FUNCTION_NAME', functionName);
  }

  /**
   * Admit voc-engineering-start's role, in the session Lambda names after its function, for the `head` operation
   * (7.47.00; lambda/engineering/connectors/identity.py runtime_caller_from_event with START_ROLE): a start that
   * resolves its commit reads its connection's default branch's head and its issue's state, read only; and since
   * 7.52.00 for `push_approved_docs` (its `publish_docs`: the approved docs' commit and pull request, which no agent role
   * may ask for). The caller still needs its own IAM grant on the function URL (engineering-start.ts).
   */
  public admitStart(role: iam.IRole, functionName: string): void {
    this.brokerFunction.addEnvironment('ENGINEERING_START_ROLE_NAME', role.roleName);
    this.brokerFunction.addEnvironment('ENGINEERING_START_FUNCTION_NAME', functionName);
  }
}

/** The connections' credentials as their readers name them: the parameters' path and every parameter's ARN. */
export interface ConnectionParameters {
  /** `ENGINEERING_PARAMETER_PREFIX` (engineeringParameterPrefix). */
  prefix: string;
  /** engineeringParameterArns: `/[<prefix>-]voc/engineering/*`. */
  arns: string;
}

/**
 * A reader of the connections' GitHub App credentials (the broker; the checkout cache's writer, engineering-cache.ts):
 * `ssm:GetParameter` on the connections' parameters only, and `kms:Decrypt` on the stack's key only through SSM and
 * only for those parameters. No put, no delete, no other parameter.
 */
export function grantConnectionCredentials(role: iam.Role, kmsKey: kms.IKey, parameters: string): void {
  // (the key only through SSM, and only for the connections' parameters: SSM puts the parameter's ARN in the context)
  grantParameters(role, kmsKey, {
    sid: 'EngineeringConnectionCredentials', actions: ['ssm:GetParameter'], keyActions: ['kms:Decrypt'],
    parameters: [parameters],
    reason: 'One SecureString per repository connection, created by an administrator at run time, so the read '
      + 'is scoped to the connections\' path (/[<prefix>-]voc/engineering/*), read-only, and nothing else',
  });
}

/**
 * The broker's read of the fine-grained connections' write tokens (7.60.00): `ssm:GetParameter` on their parameters
 * alone, and `kms:Decrypt` on the stack's key only through SSM and only for them. No put, no delete, no listing.
 */
function grantWriteTokenReads(role: iam.Role, kmsKey: kms.IKey, parameters: string): void {
  grantParameters(role, kmsKey, {
    sid: 'EngineeringWriteTokens', actions: ['ssm:GetParameter'], keyActions: ['kms:Decrypt'], parameters: [parameters],
    reason: 'One SecureString per fine-grained token connection, saved by an administrator at run time, so the read is '
      + 'scoped to the write tokens\' path (/[<prefix>-]voc/engineering-token/*), read-only, and nothing else',
  });
}

/**
 * The broker's reads of what a run recorded (records.py, patches.py, dial.py): the runs' partitions of voc-engineering
 * (GetItem, Query), the people's flags of the aggregates table (GetItem), the connections' CI attestations in voc-agents
 * (Query), the agents' patches and gate records in the
 * workspace (GetObject), and the stack's key to decrypt them through DynamoDB and S3. Nothing written.
 */
function grantRunRecordReads(role: iam.Role, props: EngineeringBrokerProps): void {
  // (8.00.00) A run's scope, by its id alone (engineering-run-scopes.ts): its routing row, read only.
  grantRunScopeRead(role, props.engineeringTable);
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'EngineeringRunRecords',
    actions: ['dynamodb:GetItem', 'dynamodb:Query'],
    resources: [props.engineeringTable.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': brokerRunPartitions(role) } },
  }));
  // The broker's one write: a write's claim row (records.py WriteClaims: create-only PutItem, then one UpdateItem that
  // closes it, and the GetItem a repeat reads), in a partition of the run's writes alone, so the grant reaches no row
  // of the run's own partition (META, TASK#, GO#person, RUNLOG#), and of a row only the claim's attributes.
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'WriteClaims',
    actions: ['dynamodb:GetItem', 'dynamodb:PutItem', 'dynamodb:UpdateItem'],
    resources: [props.engineeringTable.tableArn],
    conditions: {
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': brokerClaimPartitions(role) },
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': BROKER_CLAIM_ATTRIBUTES },
      StringEqualsIfExists: { 'dynamodb:ReturnValues': 'NONE' },
    },
  }));
  // (8.00.00, D4) Each write the host accepted gets one audit row (records.py WriteClaims.audit): a PutItem of its own
  // attributes alone, the code's put only if its key is new. Since the owner's decision #9 (the PR #606 review,
  // cdk-iam-04) in an audit partition of its own beside the claims' (records.py hostwrite_pk,
  // `WS#<scope>#AUDIT#hostwrite#…`), which `WriteClaims` does not reach and the audit-row guard covers: the broker is
  // its one writer (audit-row-guard.ts AUDIT_WRITERS), and no role, this one included, may change or remove a row there.
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'HostWriteAudit',
    actions: ['dynamodb:PutItem'],
    resources: [props.engineeringTable.tableArn],
    conditions: {
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': brokerHostWriteAuditPartitions(role) },
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': BROKER_HOSTWRITE_ATTRIBUTES },
      StringEqualsIfExists: { 'dynamodb:ReturnValues': 'NONE' },
    },
  }));
  // The run's recorded pull request, for the runtime's reactions read (7.10.00, run_links.py run_pull_request): its row
  // by key (the WriteClaims statement's GetItem) and one bounded Query of its author's claims, in the runs' writes'
  // partitions alone. Read only.
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'RunPullRequestReads',
    actions: ['dynamodb:Query'],
    resources: [props.engineeringTable.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': brokerWritePartitions(role) } },
  }));
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'WaysOfWorking',
    actions: ['dynamodb:GetItem'],
    resources: [props.aggregatesTable.tableArn],
    // Only the mode of the row, asked by a projection (dial.py): a GetItem asking for any other attribute, or for
    // the whole item, is denied.
    conditions: {
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [BROKER_PEOPLE_PARTITIONS] },
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': BROKER_PEOPLE_ATTRIBUTES },
      StringEqualsIfExists: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
      // ForAllValues passes a request naming no attribute vacuously: without this it would read the whole row.
      Null: { 'dynamodb:Attributes': 'false' },
    },
  }));
  // The CI attestation of the run's connection (records.py attested): one Query of the newest version, projected, in
  // the attestations' partitions alone: never a connection's own row, its audit rows or any other row of voc-agents.
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'ConnectionAttestations',
    actions: ['dynamodb:Query'],
    resources: [props.agentsTable.tableArn],
    conditions: {
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [BROKER_ATTESTATION_PARTITIONS] },
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': BROKER_ATTESTATION_ATTRIBUTES },
      StringEqualsIfExists: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
    },
  }));
  const objects = engineeringGrantScopesOf(role).flatMap(brokerWorkspaceKeys).map((pattern) => props.workspaceBucket.arnForObjects(pattern));
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'SubmittedPatchesAndGateRecords', actions: ['s3:GetObject'], resources: objects,
  }));
  // The approved docs (7.52.00, knowledge/docs.py through records.py ApprovedDocsRecords): their rows, read only, in the
  // repositories' partitions alone, and the knowledge packs' objects they render from, read only.
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'ApprovedDocsRecords', actions: ['dynamodb:GetItem'], resources: [props.engineeringTable.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': engineeringKeysOf(role, (keys) => keys.repoPartitions) } },
  }));
  const knowledge = engineeringObjectArns(role, props.workspaceBucket, (keys) => keys.knowledge);
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'ApprovedDocsObjects', actions: ['s3:GetObject'], resources: knowledge,
  }));
  acknowledgeNag(role, [{
    id: 'AwsSolutions-IAM5',
    reason: 'The workspace bucket\'s agents\' patches and gate records (their run, agent and commit are known only at '
      + 'run time), read only; the code reads the caller\'s own patch and the run\'s recorded gate record alone; and '
      + 'the knowledge packs\' objects (their connection, package and version known only at run time), read only, '
      + 'for the approved docs the broker renders again',
    findings: [...objects, ...knowledge].map(resourceFinding),
  }]);
  const { region } = cdk.Stack.of(role);
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'EngineeringRunRecordsKey',
    actions: ['kms:Decrypt'],
    resources: [props.kmsKey.keyArn],
    conditions: { StringEquals: { 'kms:ViaService': ['dynamodb', 's3'].map((service) => `${service}.${region}.amazonaws.com`) } },
  }));
  // The claim rows' encryption: through DynamoDB alone (it encrypts nothing in S3), and for voc-engineering alone
  // (DynamoDB puts the table's name in the encryption context).
  role.addToPrincipalPolicy(tableKeyStatement('WriteClaimsKey', ['kms:GenerateDataKey'], props.kmsKey,
    props.engineeringTable, region));
}
