---
inclusion: fileMatch
fileMatchPattern: "lib/**/*.ts"
---

# CDK Infrastructure Patterns

This guide applies when working with CDK stack definitions.

## Stack Structure

Every stack extends `VocStack` (`lib/utils/voc-stack.ts`), which owns the physical names: `this.uniqueName(base)` gives
`[prefix-]base-<account>-<region>` and registers it for the synth-time length check. Never build a physical name by
hand (`lib/utils/naming-single-source.test.ts`).

```typescript
import * as cdk from 'aws-cdk-lib';
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import type * as kms from 'aws-cdk-lib/aws-kms';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import type { Construct } from 'constructs';

import { VocStack, type VocStackProps } from '../utils/voc-stack';

// Typed props for cross-stack references
export interface MyStackProps extends VocStackProps {
  feedbackTable: dynamodb.Table;
  kmsKey: kms.IKey;
}

export class MyStack extends VocStack {
  // Expose resources needed by other stacks
  public readonly myLambda: lambda.Function;

  constructor(scope: Construct, id: string, props: MyStackProps) {
    super(scope, id, props);
    // Resource definitions...
    new cdk.CfnOutput(this, 'LambdaArn', { value: this.myLambda.functionArn });
  }
}
```

The app has exactly five stacks, the most a downstream packaging consumer accepts: fold new infrastructure into an
existing stack (see deployment.md, "The stack count is capped at 5").

## DynamoDB Tables

On-demand billing, the stack's customer-managed KMS key, and the deployment's data protection
(`lib/utils/data-protection.ts`: retained with deletion protection by default, deleted with the stack only under
`-c protectData=false`). `VocCoreStack.createEncryptedTable` builds the customer-data tables this way:

```typescript
const table = new dynamodb.Table(this, 'MyTable', {
  tableName: this.uniqueName('voc-my-table'),
  partitionKey: { name: 'pk', type: dynamodb.AttributeType.STRING },
  sortKey: { name: 'sk', type: dynamodb.AttributeType.STRING },
  billingMode: dynamodb.BillingMode.PAY_PER_REQUEST,  // Serverless
  encryption: dynamodb.TableEncryption.CUSTOMER_MANAGED,
  encryptionKey: kmsKey,
  pointInTimeRecoverySpecification: { pointInTimeRecoveryEnabled: true },
  removalPolicy: dataProtectionOf(this).removalPolicy,
  deletionProtection: dataProtectionOf(this).deletionProtection,
  timeToLiveAttribute: 'ttl',  // only for rows that may expire
  stream: dynamodb.StreamViewType.NEW_AND_OLD_IMAGES,  // If needed
});

// Add GSIs for access patterns
table.addGlobalSecondaryIndex({
  indexName: 'gsi1-by-date',
  partitionKey: { name: 'gsi1pk', type: dynamodb.AttributeType.STRING },
  sortKey: { name: 'gsi1sk', type: dynamodb.AttributeType.STRING },
  projectionType: dynamodb.ProjectionType.ALL,
});
```

## Lambda Functions

Python 3.15 (`lambda.Runtime.PYTHON_3_15`) on ARM64 with Powertools. `createWorkerFunction`
(`lib/utils/worker-lambda.ts`) is the shared shape of the worker Lambdas:

```typescript
const fn = new lambda.Function(this, 'MyFunction', {
  functionName: this.uniqueName('voc-my-function'),
  runtime: lambda.Runtime.PYTHON_3_15,
  architecture: lambda.Architecture.ARM_64,
  handler: 'handler.lambda_handler',
  code: myLambdaCode,
  timeout: cdk.Duration.minutes(5),
  memorySize: 1024,  // sized by lib/sizing/policy.ts (lib/lambda-memory.test.ts)
  environment: {
    TABLE_NAME: table.tableName,
    POWERTOOLS_SERVICE_NAME: 'my-service',
    LOG_LEVEL: 'INFO',
  },
  layers: [dependenciesLayer],
  logGroup: new logs.LogGroup(this, 'MyFunctionLogs', {
    logGroupName: `/aws/lambda/${functionName}`,
    retention: LOG_RETENTION, // lib/utils/log-retention.ts: 30 days, every log group
    removalPolicy: cdk.RemovalPolicy.DESTROY,
  }),
});

// Grant exactly the reads and writes the code calls (lib/utils/table-write-grants.ts), never grantReadData or
// grantReadWriteData
grantExactReads(table, fn, ['GetItem', 'Query'], ['PutItem', 'UpdateItem']);
```

The role's log writes come from `lib/utils/lambda-log-grants.ts` (its own log group only), applied by an aspect.

## SQS Queues

Always include a DLQ. `kmsQueueWithDlq` (`lib/stacks/kms-queue-with-dlq.ts`) builds the pair: both KMS-encrypted and
TLS-only, the DLQ keeping messages 14 days.

```typescript
const { queue, dlq } = kmsQueueWithDlq(this, {
  ids: { queue: 'Queue', dlq: 'DLQ' },
  names: { queue: this.uniqueName('voc-my-queue'), dlq: this.uniqueName('voc-my-queue-dlq') },
  key: kmsKey,
  visibilityTimeout: cdk.Duration.minutes(6),  // > Lambda timeout
  maxReceiveCount: 3,
  denyInsecureTransport,
});
```

## EventBridge Schedules

`scheduleWorker` (`lib/utils/worker-lambda.ts`) adds a rule with `retryAttempts: 2`:

```typescript
const rule = new events.Rule(this, 'ScheduleRule', {
  ruleName: this.uniqueName('voc-my-schedule'),
  schedule: events.Schedule.rate(cdk.Duration.minutes(5)),
  targets: [new targets.LambdaFunction(fn, { retryAttempts: 2 })],
});
```

## API Gateway

The REST API is built once in `lib/stacks/api-gateway.ts` (stage `v1`, 100 rps / burst 200 by default, per-method
throttles on the public routes, ERROR-level execution logs, an access log). Routes are declared explicitly in
`api-routes.ts`:

```typescript
const integration = new apigateway.LambdaIntegration(apiLambda);
// No defaultCorsPreflightOptions: it puts a MOCK OPTIONS on every path-only parent too.
// Add a preflight only where a browser method lives (addBrowserPreflight in api-gateway.ts), answering the
// site's origin (gateway.sitePreflight); only the feedback widget's public routes use gateway.widgetPreflight ('*').
const items = addBrowserPreflight(api.root.addResource('items'), gateway.sitePreflight);
items.addMethod('GET', integration, authMethodOptions);
```

## IAM Best Practices

Least privilege with specific actions on specific resources; no CDK grant wildcards (`lib/utils/exact-grants.ts`).
Claude models are granted through the shared helper, never one hardcoded model id:

```typescript
// ✅ Good - every allowlisted model in AWS's cross-Region shape (lib/utils/model-allowlist.ts)
grantClaudeModels(role, 'invoke'); // lib/utils/claude-model-grant.ts; 'stream' adds InvokeModelWithResponseStream

// ❌ Bad - too permissive
role.addToPolicy(new iam.PolicyStatement({
  actions: ['bedrock:*'],
  resources: ['*'],
}));
```

A role's inline policy is limited to 10,240 characters and a managed policy to 6,144; `lib/stacks/api-stack-mcp.test.ts`
fails at 70% of either. A delete of operational rows is pinned by `dynamodb:LeadingKeys` (`grantKeyScopedWrites`), and
`AUDIT#*` rows are denied to every writer but those named in `AUDIT_WRITERS` (`lib/utils/audit-row-guard.ts`).

## Cross-Stack References

```typescript
// In core-stack.ts
export class VocCoreStack extends VocStack {
  public readonly feedbackTable: dynamodb.Table;
  // ...
}

// In processing-stack-consolidated.ts
export interface VocProcessingStackProps extends VocStackProps {
  feedbackTable: dynamodb.Table;
}

// In bin/voc-datalake.ts
const processingStack = new VocProcessingStack(app, stackId('VocProcessingStack'), {
  env,
  deploymentPrefix,
  feedbackTable: coreStack.feedbackTable,
});
processingStack.addStackDependency(coreStack);
```

## Naming Conventions

- Stack names: `VocXxxStack` (e.g., `VocCoreStack`), prefixed under `-c deploymentPrefix=<p>`
- Resource IDs: `PascalCase` (e.g., `FeedbackTable`)
- Physical names: `kebab-case` through `this.uniqueName()` (e.g., `voc-feedback-<account>-<region>`)
