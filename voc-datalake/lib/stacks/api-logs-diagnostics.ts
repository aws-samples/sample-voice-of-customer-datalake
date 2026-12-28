/**
 * Administration → Logs diagnostics on the LogsApi role (lambda/shared/system_*.py):
 * what `GET /logs/system`, `/logs/system/request`, `/logs/system/queues` and
 * `/logs/system/environment` read, and the env vars that name it.
 *
 * Every name is a deterministic string built here — no cross-stack reference, no new export,
 * no new resource (the app is at its five-stack ceiling, and VocApiStack near its resource gate):
 *
 * - Lambda logs: `/aws/lambda/[<prefix>-]voc-*-<account>-<region>` (SYSTEM_LOG_GROUP_PATTERN);
 * - VocCoreStack's own Lambdas whose log group CloudFormation named
 *   (`<core stack>-<construct id><hash>-<random>`): one `<function>=<name prefix>` pair each
 *   (SYSTEM_EXTRA_LOG_GROUPS). CDK provider handlers are deliberately not listed;
 * - the state machines: `/aws/stepfunctions/[<prefix>-]voc-*-<account>-<region>`;
 * - the API stage's access log: `/aws/apigateway/[<prefix>-]voc-analytics-api-<account>-<region>`
 *   (api-gateway.ts names it the same way);
 * - the failure queues alerting watches (OPS_ALERTS_QUEUES, dlq-alarms.ts): peeked, never consumed. (8.00.00) Their
 *   grants are in the role's customer-managed policy in VocCoreStack (api-core-policies.ts: ARNs of deterministic names),
 *   off its inline policy, past its 70% size check with the K wave's listing read and counted queue
 *   (api-stack-mcp.test.ts).
 */
import * as iam from 'aws-cdk-lib/aws-iam';
import { grantLogsInsightsQueries, logGroupArn } from '../utils/lambda-log-grants';
import { acknowledgeNag, resourceFinding } from '../utils/nag-ack';
import type { ApiStackContext } from './api-context';
import { corePolicyFor } from './api-core-policies';
import { COUNTED_ONLY_QUEUE_SLUGS } from './dlq-alarms';

/**
 * VocCoreStack's application Lambdas with a CloudFormation-named log group: function short name →
 * the LogGroup's construct id (its logical id starts with it). Pinned against the synthesized
 * VocCoreStack by api-logs-diagnostics.test.ts, so a new one cannot be forgotten.
 */
export const CORE_LAMBDA_LOG_GROUPS: Readonly<Record<string, string>> = {
  'product-doc-extractor': 'ProductDocExtractorLambdaLogs',
  'cognito-custom-message': 'CustomMessageLambdaLogs',
  'admin-bootstrap': 'AdminBootstrapLambdaLogs',
  'cdn-signing-keys': 'CdnSigningKeysLambdaLogs',
  'board-pre-signup': 'BoardPreSignUpLambdaLogs',
  'board-custom-message': 'BoardCustomMessageLambdaLogs',
  // The image model's agreement custom resource (ImageModelAccess, bedrock-access-stack.ts; 5.45.00):
  // a refused agreement is logged there as a warning and never fails the deploy.
  'image-model-access': 'ImageModelAccessModelAgreementLambdaLogs',
};

export interface LogsDiagnosticsInputs {
  /** OPS_ALERTS_QUEUES as opsAlertsWiring() built it: `slug=queueName` pairs, comma-separated. */
  opsAlertsQueues: string;
  /** VocCoreStack's stack name (the prefix of its CloudFormation-named log groups). */
  coreStackName: string;
}

/** The queue names out of `slug=name,slug=name` (names carry account/region tokens, never `,` or `=`). */
export function queueNamesOf(opsAlertsQueues: string): string[] {
  return opsAlertsQueues.split(',').map((pair) => pair.split('=')[1] ?? '').filter((name) => name !== '');
}

/** The names of the queues the logs API peeks into: every one but those counted only (8.00.00, G119:
 *  dlq-alarms.ts `COUNTED_ONLY_QUEUE_SLUGS`, whose bodies it never receives). */
export function peekedQueueNamesOf(opsAlertsQueues: string): string[] {
  const peeked = opsAlertsQueues.split(',')
    .filter((pair) => !COUNTED_ONLY_QUEUE_SLUGS.includes(pair.split('=')[0] ?? ''));
  return queueNamesOf(peeked.join(','));
}

interface LogSearchGrant {
  environment: Record<string, string>;
  /** Every log-group ARN granted; those with a wildcard are the cdk-nag IAM5 findings. */
  arns: string[];
}

function grantLogSearch(ctx: ApiStackContext, role: iam.Role, inputs: LogsDiagnosticsInputs): LogSearchGrant {
  const { stack } = ctx;
  const lambdaPattern = ctx.uniqueNamePattern('/aws/lambda/voc-*');
  const workflowPattern = ctx.uniqueNamePattern('/aws/stepfunctions/voc-*');
  const apiAccessLog = `/aws/apigateway/${ctx.uniqueName('voc-analytics-api')}`;
  const extras = Object.entries(CORE_LAMBDA_LOG_GROUPS)
    .map(([fn, constructId]) => [fn, `${inputs.coreStackName}-${constructId}`] as const);
  const queried = [
    ...[lambdaPattern, workflowPattern, apiAccessLog].flatMap((name) => [logGroupArn(stack, name), logGroupArn(stack, `${name}:*`)]),
    // `<prefix>*` already covers the `:*` stream form.
    ...extras.map(([, prefix]) => logGroupArn(stack, `${prefix}*`)),
  ];
  const allGroups = grantLogsInsightsQueries(stack, role, queried);
  return {
    environment: {
      SYSTEM_LOG_GROUP_PATTERN: lambdaPattern,
      SYSTEM_WORKFLOW_LOG_GROUP_PATTERN: workflowPattern,
      SYSTEM_API_ACCESS_LOG_GROUP: apiAccessLog,
      SYSTEM_EXTRA_LOG_GROUPS: extras.map(([fn, prefix]) => `${fn}=${prefix}`).join(','),
    },
    arns: [allGroups, ...queried],
  };
}

/** The logs API's VocCoreStack policy (api-core-policies.ts): the failure queues' peek. */
const LOGS_API_CORE_POLICY_ID = 'LogsApiCorePolicy';

function grantQueuePeek(ctx: ApiStackContext, role: iam.Role, inputs: LogsDiagnosticsInputs): void {
  const { stack } = ctx;
  const arnOf = (name: string) => stack.formatArn({ service: 'sqs', resource: name });
  const peekedNames = peekedQueueNamesOf(inputs.opsAlertsQueues);
  const queueArns = peekedNames.map(arnOf);
  if (queueArns.length === 0) return;
  const peek = corePolicyFor(ctx, role, LOGS_API_CORE_POLICY_ID,
    'The logs API\'s peek of the failure queues alerting watches: their attributes, a message read without consuming '
      + 'it, and their key through SQS alone');
  // Peek only: ReceiveMessage with VisibilityTimeout=0. No DeleteMessage, no ChangeMessageVisibility.
  peek.addStatements(new iam.PolicyStatement({
    actions: ['sqs:GetQueueUrl', 'sqs:GetQueueAttributes', 'sqs:ReceiveMessage'],
    resources: queueArns,
  }));
  // (8.00.00, G119) A queue counted only: its count, never a body (no ReceiveMessage, no decrypt).
  const countedArns = queueNamesOf(inputs.opsAlertsQueues).filter((name) => !peekedNames.includes(name)).map(arnOf);
  if (countedArns.length > 0) {
    peek.addStatements(new iam.PolicyStatement({
      actions: ['sqs:GetQueueUrl', 'sqs:GetQueueAttributes'], resources: countedArns,
    }));
  }
  // The queues' CMK (the Core key, the deployment's one customer-managed key) decrypts
  // ONLY through SQS and ONLY for these queues: no key ARN crosses a stack.
  peek.addStatements(new iam.PolicyStatement({
    actions: ['kms:Decrypt'],
    resources: ['*'],
    conditions: {
      StringEquals: { 'kms:ViaService': `sqs.${stack.region}.amazonaws.com` },
      'ForAnyValue:StringEquals': { 'kms:EncryptionContext:aws:sqs:arn': queueArns },
    },
  }));
  acknowledgeNag(peek, [{ id: 'AwsSolutions-IAM5', reason: 'kms:Decrypt is conditioned on kms:ViaService sqs and the SQS '
    + 'encryption context of exactly the failure queues alerting watches (System → Logs diagnostics, admin-only)',
  findings: ['Resource::*'] }]);
  // ApproximateAgeOfOldestMessage per queue (one GetMetricData call); a read with no resource type.
  role.addToPolicy(new iam.PolicyStatement({ actions: ['cloudwatch:GetMetricData'], resources: ['*'] }));
}

/** Grants the diagnostics reads to the LogsApi role; returns the env vars that name what it reads. */
export function grantLogsDiagnostics(ctx: ApiStackContext, role: iam.Role, inputs: LogsDiagnosticsInputs): Record<string, string> {
  const { environment, arns } = grantLogSearch(ctx, role, inputs);
  grantQueuePeek(ctx, role, inputs);
  acknowledgeNag(role, [{
    id: 'AwsSolutions-IAM5',
    reason: 'System → Logs diagnostics (admin-only): DescribeLogGroups is a list call authorized against log-group:*; '
      + 'StartQuery is limited to this deployment\'s Lambda, Step Functions and API access log groups (name patterns) and '
      + 'to VocCoreStack\'s CloudFormation-named Lambda log groups (stack-name prefix + construct id); GetQueryResults, '
      + 'StopQuery and cloudwatch:GetMetricData support no resource type; kms:Decrypt is conditioned on kms:ViaService '
      + 'sqs and the SQS encryption context of exactly the failure queues.',
    // cdk-nag reports a granted resource only when it holds a wildcard.
    findings: [...arns.filter((arn) => arn.includes('*')).map(resourceFinding), 'Resource::*'],
  }]);
  return environment;
}
