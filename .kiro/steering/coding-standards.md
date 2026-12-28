# VoC Data Lake - Coding Standards

## General Principles

1. **Serverless First**: Always prefer managed serverless services over self-managed infrastructure
2. **Event-Driven**: Use async patterns (SQS, Streams) over synchronous calls where possible
3. **Idempotent**: All operations should be safe to retry
4. **Observable**: Include logging, tracing, and metrics in all Lambda functions
5. **IAM policy size limits**: a role's inline policies may total 10,240 characters (whitespace not counted) and one
   managed policy 6,144. `lib/stacks/api-stack-mcp.test.ts` measures every VocApiStack policy and fails at 70% of its
   quota. Split Lambdas by concern, or move statements into a customer-managed policy, to stay under it.
6. **Quality gates are human-owned (read-only for agents)**: `eslint-rules/quality-gates.mjs` and every gate setting
   (`max-lines` = 400 for production files, 750 for specs; complexity; ruff/pyright/jscpd/knip thresholds) are never
   raised, relaxed, pended or suppressed to make a change pass. Fix the code instead: split the file, extract a helper,
   simplify. A change to a gate value needs the human owner's explicit approval first.

## Python (Lambda Functions)

### File Structure

Every Lambda logs through the shared Powertools instances in `shared/logging.py` (metrics namespace `VoC`) and gets
its AWS clients from `shared/aws.py` (module-level, reused across invocations). A worker or job handler takes the
whole decorator stack from `instrumented_handler` (`shared/invocation_cost.py`); an API handler takes it from
`api_handler` (below).

```python
"""
Module docstring explaining purpose.
"""
import os
from typing import Any

from shared.aws import get_dynamodb_resource, get_s3_client
from shared.invocation_cost import instrumented_handler
from shared.logging import logger, tracer

# AWS clients (module-level for connection reuse)
dynamodb = get_dynamodb_resource()
s3 = get_s3_client()

# Configuration from environment
TABLE_NAME = os.environ['TABLE_NAME']
RAW_DATA_BUCKET = os.environ.get('RAW_DATA_BUCKET', '')

@tracer.capture_method
def helper_function():
    pass

# logger.inject_lambda_context, tracer.capture_lambda_handler, metrics.log_metrics (cold start)
# and the per-invocation cost line, in one decorator
@instrumented_handler
def lambda_handler(event: dict, context: Any) -> dict:
    pass
```

### API Lambda Pattern (using Powertools)

`create_api_resolver()` (`shared/api.py`) builds the Powertools REST resolver with the standard CORS config
(`ALLOWED_ORIGIN`, the `X-Workspace-Id` header), ETag/304 on GETs, the app-client check and the exception handlers.
`@api_handler` applies the logging, tracing, metrics and cost decorators. Never build a `CORSConfig` by hand.

```python
from typing import Any

from shared.api import api_handler, create_api_resolver
from shared.exceptions import NotFoundError
from shared.logging import tracer

app = create_api_resolver()

@app.get("/feedback")
@tracer.capture_method
def list_feedback():
    params = app.current_event.query_string_parameters or {}
    # ... implementation
    return {'count': len(items), 'items': items}

@app.get("/feedback/<feedback_id>")
@tracer.capture_method
def get_feedback(feedback_id: str):
    item = load(feedback_id)
    if item is None:
        raise NotFoundError('Feedback not found')  # answered 404 {success: false, error}
    return item

@api_handler
def lambda_handler(event: dict, context: Any) -> dict:
    return app.resolve(event, context)
```

### SQS Batch Processing Pattern

```python
from aws_lambda_powertools.utilities.batch import BatchProcessor, EventType, process_partial_response

processor = BatchProcessor(event_type=EventType.SQS)

def record_handler(record: SQSRecord) -> dict:
    raw_record = json.loads(record.body)
    # Process record...
    return {"status": "success"}

# `@batch_processor` is deprecated (pyright reportDeprecated is an error).
def lambda_handler(event: dict, context: Any) -> dict:
    return process_partial_response(event=event, record_handler=record_handler, processor=processor, context=context)
```

The processor and the aggregator build their handler with `batch_lambda_handler` (`shared/batch.py`), which wraps
`process_partial_response` with the shared decorators; the processor runs a batch's records in parallel with
`ConcurrentSqsBatchProcessor`.

### Bedrock Invocation

Never hardcode model ids. Resolution goes through `shared/model_config.py` (the admin model picker's per-surface
overrides apply automatically), and `shared/converse.py` shapes the request per model: a model flagged
`omit_temperature` or `adaptive_thinking` in the model table (Sonnet 5 / 5.5, Haiku 5.5, every Opus) gets no
`temperature` and no explicit thinking budget. Pass a `surface` (one of `PICKER_SURFACES`: `chat`, `documents`,
`product_extract`, `prototype`, `enrichment`, `utility`, ...) and let the helper resolve:

```python
from shared.converse import converse

@tracer.capture_method
def invoke_bedrock_llm(prompt: str) -> str:
    return converse(
        prompt=prompt,
        system_prompt=SYSTEM_PROMPT,
        max_tokens=800,
        surface='utility',  # resolved via shared/model_config.py
        step_name='my_feature',
    )
```

### Lambda Domain Isolation Pattern (MANDATORY)

> **⚠️ CRITICAL**: This pattern is MANDATORY for all API Lambda development. Never create monolithic API handlers.

An IAM role's inline policies are capped at 10,240 characters (General Principles, item 5). When a single Lambda needs
permissions for many resources (DynamoDB tables, S3, Secrets Manager, Bedrock, EventBridge, etc.), its policy passes
that cap and the deploy fails.

**Rules for Lambda API Development:**

1. **One domain per Lambda** - Each Lambda handles a single domain (e.g., metrics, chat, projects)
2. **Route-based isolation** - Group related routes in the same handler (e.g., `/feedback/*` and `/metrics/*` together)
3. **Minimal permissions** - Each Lambda only gets IAM permissions for resources it actually uses
4. **Naming convention** - Use `{domain}_handler.py` naming (e.g., `metrics_handler.py`, `chat_handler.py`)

**Current API Lambda Structure (21 handlers):**

```
lambda/api/
├── metrics_handler.py        # /feedback/*, /metrics/* (read-only)
├── feedback_edit_handler.py  # PUT /feedback/{id}/category|dimensions (voc-feedback-edit-api)
├── chat_handler.py           # /chat/* (conversations)
├── (AI assistant: lambda/stream — TypeScript, AG-UI 1.0 SSE at /chat/stream)
├── integrations_handler.py   # /integrations/*, /sources/*
├── scrapers_handler.py       # /scrapers/*
├── manual_import_handler.py  # /scrapers/manual/* (admin-only import)
├── s3_import_handler.py      # /s3-import/* (admin-only import bucket explorer)
├── settings_handler.py       # /settings/*
├── projects_handler.py       # /projects/*
├── users_handler.py          # /users/* (Cognito admin)
├── feedback_form_handler.py  # /feedback-forms/*
├── data_explorer_handler.py  # /data-explorer/* (S3 raw data & DynamoDB browser)
├── logs_handler.py           # /logs/*
├── memory_handler.py         # /memory/*
├── agents_handler.py         # /agents/*, /workflows/*
├── mcp_global_handler.py     # POST /mcp/global
├── mcp_tokens_handler.py     # /connect/tokens/*
├── engagement_handler.py     # /participants/*, /feature-requests/*, POST /unsubscribe
├── ballots_handler.py        # /voting-sessions/*
├── radar_handler.py          # /radar/*
├── workspaces_handler.py     # /me/* (the caller's workspaces, a workspace's members), /platform/* (create and list workspaces)
└── projects.py               # Shared business logic for projects

lambda/jobs/category_reprocess/handler.py  # voc-category-reprocess worker (async, Processing stack)
```

**Domain-to-Permission Mapping (21 handlers; the full per-Lambda grants are in tech.md "API Lambda Split"):**

"Workspace resolution" below is the stack's workspace-resolution grant (`lib/utils/workspace-resolution-grants.ts`):
the caller's membership read in voc-workspaces and, where a platform admin may enter, that entry audited in
`AUDIT#WS#*` and live-checked in Cognito.

| Domain | Handler | AWS Permissions |
|--------|---------|-----------------|
| Metrics | `metrics_handler.py` | DynamoDB read (feedback, aggregates), KMS, workspace resolution |
| Feedback Edit (`voc-feedback-edit-api`) | `feedback_edit_handler.py` | DynamoDB feedback GetItem/Query/UpdateItem (no Put or Delete), aggregates read and the cache-version bump, S3 PutObject of the silver history (`silver/*`, `ws/{ws}/silver/*`), workspace resolution |
| Chat | `chat_handler.py` | DynamoDB conversations read, PutItem/UpdateItem/DeleteItem; workspace membership reads |
| Chat Stream (AI assistant) | `lambda/stream` (TypeScript) | DynamoDB read (feedback, aggregates), Bedrock streaming, invoke ProjectsApi/MetricsApi/FeedbackFormApi/SettingsApi/ScrapersApi/MemoryApi/AgentsApi/UsersApi/RadarApi/EngagementApi/ManualImportApi, conversations GetItem/PutItem on `USER#*` and `WS#{one id}#USER#*` and PutItem on `WS#{one id}#CONVERSANTS` (`dynamodb:LeadingKeys`; the caller's own session and their row in the workspace's owner list only, the sub enforced in code), the web-search gateway when deployed. No projects table, no business-data writes |
| Integrations | `integrations_handler.py` | Secrets Manager Get/Put (the deployment's shared secret), SSM parameters of one workspace's `/voc/ws/{ws}/credentials/*`, DynamoDB aggregates read and PutItem (DeleteItem only on the circuit-breaker and web-review-method rows), EventBridge Enable/Disable/DescribeRule on the plugins' schedule rules, invoke the enabled ingestors, workspace resolution |
| Scrapers | `scrapers_handler.py` | Secrets Manager Get/Put (the deployment's shared secret), SSM parameters of one workspace's credentials path, DynamoDB aggregates read and PutItem, jobs table (assist jobs), watermarks BatchGetItem (last runs), invoke the webscraper ingestor and its assist twin, Bedrock, workspace resolution |
| Manual Import | `manual_import_handler.py` | DynamoDB aggregates read and Put/Update, feedback BatchGetItem, SQS, S3 PutObject (`raw/*`, `ws/{ws}/raw/*`), Comprehend PII detection, workspace resolution |
| S3 Import | `s3_import_handler.py` | S3 import bucket RW, KMS; reprocess: invoke the `s3_import` ingestor, aggregates `SOURCE_RUN#s3_import` rows only |
| Settings | `settings_handler.py` | DynamoDB aggregates read and Put/Update (DeleteItem only on `BRIEFSUB` and `EMAIL_INBOX#*`), jobs table (assist jobs), Bedrock, Service Quotas reads, invoke its workers (category reprocess, retention, its assist twin), workspace resolution (the erasure routes read a member admin's membership without a platform-admin entry) |
| Projects | `projects_handler.py` | DynamoDB projects and jobs read and every write, feedback read, aggregates read and Put/Update, Step Functions, Bedrock, S3 (avatars, product docs, prototypes; every version of a deleted object, `lib/utils/workspace-object-deletes.ts`), workspace resolution |
| Users | `users_handler.py` | Cognito admin; platform admin (live check) for `PUT /users/{username}/platform-admin` and for acting on a platform admin; DynamoDB aggregates GetItem/PutItem/BatchGetItem; DynamoDB workspaces (a deleted user's memberships: Query `USER#*`/`WS#*`, GetItem `WS#*`/`AUDIT#WS#*`, ConditionCheckItem `WS#*`, PutItem `AUDIT#WS#*`, DeleteItem `USER#*`/`WS#*`) |
| Feedback Forms | `feedback_form_handler.py` | DynamoDB aggregates read and Put/Update (DeleteItem only on form rows), feedback read, participants GetItem/UpdateItem, SQS, S3 PutObject (`raw/feedback_form/*`), workspace form routing |
| Data Explorer | `data_explorer_handler.py` | S3 read and put (an explicit Deny on prototypes), DynamoDB feedback read and UpdateItem, SQS, Comprehend PII detection, workspace resolution |
| Logs | `logs_handler.py` | CloudWatch Logs read and Logs Insights, its own CloudWatch alarms, the ops SNS topic, failure-queue peek, aggregates validation rows |
| Memory | `memory_handler.py` | DynamoDB (memory Get/Put/Update/Query, aggregates read), SQS memory-extract, S3 `memory-imports/*`, Bedrock and Titan Embed, workspace resolution |
| Agents | `agents_handler.py` | DynamoDB (agents Get/Put/Update/Query, aggregates GetItem; since 8.00.00 a workspace's archived agent or workflow deleted for good: DeleteItem and BatchWriteItem on one workspace id's agent, run and workflow partitions, PutItem on voc-workspaces' `AUDIT#WS#*`), Step Functions start/stop/describe on `voc-agent-run` only, workspace membership reads; the engineering module's reads (on by default, `-c engineeringAgents=false` opts out) in `AgentsApiEngineeringPolicy`, held by VocCoreStack (`lib/stacks/api-core-policies.ts`) |
| Global MCP | `mcp_global_handler.py` | DynamoDB (projects tokens, jobs audit), Cognito read, invoke ten domain APIs (metrics, settings, memory, projects, agents, engagement, radar, feedback edit, integrations, feedback forms) |
| MCP tokens | `mcp_tokens_handler.py` | DynamoDB (projects tokens, jobs audit), workspace membership reads |
| Engagement | `engagement_handler.py` | DynamoDB (participants, feature requests RW; projects, aggregates read), KMS, Bedrock, S3 PutObject (`raw/feature_requests/*`), SES (with `-c emailFrom`), self-invoke |
| Ballots | `ballots_handler.py` | DynamoDB (aggregates Get/Put/Update, projects GetItem), KMS, workspace membership reads |
| Radar | `radar_handler.py` | DynamoDB radar reads and PutItem of its settings rows only, aggregates read, KMS, SSM (the Exa key), invoke the Radar scan worker, workspace resolution |
| Workspaces | `workspaces_handler.py` | DynamoDB workspaces Query/GetItem; Put, Update, Delete and ConditionCheck held by `dynamodb:LeadingKeys` to the control-plane partitions (`AUDIT#WS#*`, `PLUGIN#*`, `SLUG#*`, `USER#*`, `WORKSPACES`, `WS#*`), each UpdateItem to named attributes; aggregates rows of one workspace's export and erasure jobs; S3 GetObject under `ws/{one id}/exports/*` (the download link); invoke `voc-workspace-export` and `voc-workspace-delete` by name (in `WorkspacesApiJobsPolicy`, held by VocCoreStack); KMS; Cognito (live platform-admin check, adding a member); SES with `-c emailFrom`; no Secrets Manager or SSM |
| Category Reprocess worker (`voc-category-reprocess`) | `jobs/category_reprocess/handler.py` | DynamoDB (feedback Scan/GetItem/UpdateItem and a workspace's date-index Query, aggregates GetItem/UpdateItem), S3 read (`raw/*`, one workspace's `ws/{ws}/raw/*`), S3 PutObject (`silver/*`, one workspace's `ws/{ws}/silver/*`), KMS, Bedrock, Comprehend, Translate, self-invoke |

**When adding new API endpoints:**

1. Identify which domain the endpoint belongs to
2. Add the route to the appropriate existing handler
3. If creating a new domain, create a new `{domain}_handler.py` file
4. Create the Lambda in the matching VocApiStack builder (`lib/stacks/api-*-lambdas.ts`, `api-*-lambda.ts`, or
   `global-mcp.ts` for the MCP endpoint) and wire its routes in `api-routes.ts`
5. Grant only the minimum required permissions
6. If the frontend calls it, mock it for local dev and add it to `frontend/mock-coverage.json` (see "Every frontend API call must be mocked" in tech.md); `npm run check:mock` gates this

**Example - Adding a new endpoint to existing domain:**

```python
# In metrics_handler.py - adding a new metrics endpoint
@app.get("/metrics/trends")
@tracer.capture_method
def get_trends():
    # Uses same tables as other metrics endpoints
    # No new permissions needed
    ...
```

**Example - Creating a new domain:**

```python
# New file: reports_handler.py
"""Reports API Lambda - Handles /reports/*"""
import os
from typing import Any

from shared.api import api_handler, create_api_resolver
from shared.aws import get_dynamodb_resource
from shared.logging import tracer

# Only the clients this Lambda needs
dynamodb = get_dynamodb_resource()
REPORTS_TABLE = os.environ.get('REPORTS_TABLE', '')

app = create_api_resolver()

@app.get("/reports")
@tracer.capture_method
def list_reports():
    ...

@api_handler
def lambda_handler(event: dict, context: Any) -> dict:
    return app.resolve(event, context)
```

### Naming Conventions

- Files: `snake_case.py`
- Classes: `PascalCase`
- Functions/variables: `snake_case`
- Constants: `UPPER_SNAKE_CASE`

### Error Handling

In an API handler, raise the `shared/exceptions.py` errors (`ValidationError` 400, `AuthorizationError` 403,
`NotFoundError` 404, `ConflictError` 409, ...): the resolver's handlers answer them as `{success: false, error}` with
the right status and log a 4xx at INFO. Elsewhere:

```python
try:
    result = risky_operation()
except SpecificException as e:
    logger.warning(f"Expected error: {e}")
    # Handle gracefully
except Exception as e:
    logger.exception(f"Unexpected error: {e}")
    metrics.add_metric(name="Errors", unit="Count", value=1)
    raise  # Re-raise for DLQ handling
```

## TypeScript (CDK & Frontend)

### CDK Stack Structure

```typescript
import * as cdk from 'aws-cdk-lib';
import * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import { Construct } from 'constructs';

export interface MyStackProps extends cdk.StackProps {
  // Typed props for cross-stack references
  someTable: dynamodb.Table;
}

export class MyStack extends cdk.Stack {
  // Public properties for cross-stack references
  public readonly outputResource: SomeResource;

  constructor(scope: Construct, id: string, props: MyStackProps) {
    super(scope, id, props);
    
    // Resource definitions
    
    // Outputs
    new cdk.CfnOutput(this, 'OutputName', { value: this.outputResource.arn });
  }
}
```

### CDK Lambda Domain Isolation (MANDATORY)

> **⚠️ CRITICAL**: Always create separate Lambdas per domain. Never create monolithic API Lambdas.

A role's inline policies are capped at 10,240 characters (General Principles, item 5). The CDK app creates a separate
Lambda and role for each domain with isolated permissions. When a role still nears the cap, its statements that name
only VocCoreStack's resources (or deterministic names) can move into a customer-managed policy made in VocCoreStack
(`lib/stacks/api-core-policies.ts`), which also costs VocApiStack no resource.

**Current Lambda Architecture (the `lib/stacks/api-*-lambda(s).ts` builders composed by `api-stack.ts`; a simplified
sketch, the real builders take their names from `ctx.uniqueName` and their code from `createApiLambdaCode`):**

```typescript
// 1. Metrics Lambda - read-only feedback/metrics queries
const metricsLambda = new lambda.Function(stack, 'MetricsApi', {
  handler: 'metrics_handler.lambda_handler',
  // ...
});
// Exactly the reads its code makes (lib/utils/table-write-grants.ts grantExactReads): no Scan, no stream read
grantExactReads(feedbackTable, metricsRole, ['GetItem', 'Query', 'BatchGetItem']);
grantExactReads(aggregatesTable, metricsRole, ['GetItem', 'Query', 'BatchGetItem']);

// 2. Chat Lambda - chat conversations
const chatLambda = new lambda.Function(stack, 'ChatApi', {
  handler: 'chat_handler.lambda_handler',
  // ...
});
grantExactReads(conversationsTable, chatRole, ['GetItem', 'Query'], ['PutItem', 'UpdateItem', 'DeleteItem']);

// 3. Integrations Lambda - credentials and source schedules
const integrationsLambda = new lambda.Function(stack, 'IntegrationsApi', {
  handler: 'integrations_handler.lambda_handler',
  // ...
});
// Secrets Manager + SSM (workspace credentials) + EventBridge (schedule rules) + invoke the ingestors
grantExactReads(aggregatesTable, integrationsRole, ['GetItem', 'Query', 'BatchGetItem'], ['PutItem']);

// 4. Scrapers Lambda - web scraper management
const scrapersLambda = new lambda.Function(stack, 'ScrapersApi', {
  handler: 'scrapers_handler.lambda_handler',
  // ...
});
// Secrets Manager + Lambda invoke + Bedrock

// 5. Settings Lambda - brand/category configuration
const settingsLambda = new lambda.Function(stack, 'SettingsApi', {
  handler: 'settings_handler.lambda_handler',
  // ...
});
grantExactReads(aggregatesTable, settingsRole, ['GetItem', 'Query'], ['PutItem', 'UpdateItem']);
grantKeyScopedWrites(aggregatesTable, settingsRole, ['DeleteItem'], ['BRIEFSUB', INBOX_CLAIM_PARTITION]); // its deletes, by partition
// + Bedrock for category generation

// 6. Projects Lambda - research projects
const projectsLambda = new lambda.Function(stack, 'ProjectsApi', {
  handler: 'projects_handler.lambda_handler',
  // ...
});
// Its exact reads in a VocCoreStack policy; every write, batches included (a project delete sweeps its rows and
// jobs), pinned by LeadingKeys to the partition families it writes (lib/stacks/api-projects-tables.ts)
grantProjectsApiTables(ctx, projectsRole);
// + Step Functions + Bedrock + S3 (avatars; every version of a deleted object, lib/utils/workspace-object-deletes.ts)

// 7. Users Lambda - Cognito user administration
const usersLambda = new lambda.Function(stack, 'UsersApi', {
  handler: 'users_handler.lambda_handler',
  // ...
});
// Cognito admin + aggregates (platform-admin audit rows) + a deleted user's workspace memberships

// 8. Feedback Form Lambda - embeddable forms
const feedbackFormLambda = new lambda.Function(stack, 'FeedbackFormApi', {
  handler: 'feedback_form_handler.lambda_handler',
  // ...
});
grantExactReads(aggregatesTable, feedbackFormRole, ['GetItem', 'Query'], ['PutItem', 'UpdateItem']);
grantKeyScopedWrites(aggregatesTable, feedbackFormRole, ['DeleteItem'], [
  'FEEDBACK_FORM', `WS#${WORKSPACE_ID_PATTERN}#FEEDBACK_FORM`,
  'FEEDBACK_FORM_TEST', `WS#${WORKSPACE_ID_PATTERN}#FEEDBACK_FORM_TEST`]);
// + SQS for processing queue

// 9. Data Explorer Lambda - S3 raw data and DynamoDB browser
const dataExplorerLambda = new lambda.Function(stack, 'DataExplorerApi', {
  handler: 'data_explorer_handler.lambda_handler',
  // ...
});
rawDataBucket.grantRead(dataExplorerRole);
rawDataBucket.grantPut(dataExplorerRole); // with an explicit Deny on prototypes/*
grantExactReads(feedbackTable, dataExplorerRole, ['GetItem', 'Query'], ['UpdateItem']); // in-place edit only, no delete
```

**API Gateway Route Mapping:**

```typescript
// Each domain routes to its dedicated Lambda
const metricsIntegration = new apigateway.LambdaIntegration(metricsLambda);
const chatIntegration = new apigateway.LambdaIntegration(chatLambda);
const integrationsIntegration = new apigateway.LambdaIntegration(integrationsLambda);
const scrapersIntegration = new apigateway.LambdaIntegration(scrapersLambda);
const settingsIntegration = new apigateway.LambdaIntegration(settingsLambda);
const projectsIntegration = new apigateway.LambdaIntegration(projectsLambda);
const usersIntegration = new apigateway.LambdaIntegration(usersLambda);
const feedbackFormIntegration = new apigateway.LambdaIntegration(feedbackFormLambda);

// Route paths to appropriate Lambdas (with Cognito auth)
feedbackResource.addMethod('GET', metricsIntegration, authMethodOptions);
metricsResource.addMethod('GET', metricsIntegration, authMethodOptions);
chatResource.addMethod('POST', chatIntegration, authMethodOptions);
integrationsResource.addMethod('GET', integrationsIntegration, authMethodOptions);
scrapersResource.addMethod('GET', scrapersIntegration, authMethodOptions);
settingsResource.addMethod('GET', settingsIntegration, authMethodOptions);
projectsResource.addMethod('GET', projectsIntegration, authMethodOptions);
usersResource.addMethod('GET', usersIntegration, authMethodOptions);
// Feedback form public endpoints (no auth for form submission)
feedbackFormSubmitResource.addMethod('POST', feedbackFormIntegration);
```

**When adding a new domain:**

1. Create new IAM Role with minimal permissions
2. Create new Lambda Function with domain-specific handler
3. Create LambdaIntegration
4. Add API Gateway routes pointing to the new integration
5. Grant only required table/service permissions to the role: exactly the reads and writes the code calls with
   `grantExactReads` / `grantWrites` / `grantKeyScopedWrites` (`lib/utils/table-write-grants.ts`), never
   `grantReadData` (every read, a Scan included) or `grantReadWriteData`. A delete of operational rows in a shared table is
   pinned by `dynamodb:LeadingKeys`; every deleter is listed in `lib/customer-data-deletes.test.ts`, and the
   `AUDIT#*` rows are denied to every writer but their own (`lib/utils/audit-row-guard.ts`, applied by
   `applyAppAspects`): a new code path that writes an audit row names its role in `AUDIT_WRITERS` there

**Benefits:**
- Each role stays under the IAM policy size limit
- Faster cold starts (smaller deployment packages)
- Independent scaling per endpoint type
- Easier to reason about and audit permissions
- Isolated blast radius for errors

### React Component Structure

```typescript
import { useQuery } from '@tanstack/react-query'
import { api } from '../api/client'
import { getDaysFromRange } from '../api/baseUrl'
import { useConfigStore } from '../store/configStore'

export default function Dashboard() {
  const { timeRange, customDays, dateBasis, config } = useConfigStore()
  const days = getDaysFromRange(timeRange, customDays)
  const isConfigured = !!config.apiEndpoint

  const { data: summary, isLoading } = useQuery({
    queryKey: ['summary', days, dateBasis],
    queryFn: () => api.getSummary({ days, date_basis: dateBasis }),
    enabled: isConfigured,
  })

  // Early returns for loading/error states
  if (!isConfigured) {
    return <div>Configure API endpoint in Settings</div>
  }
  if (isLoading) {
    return <div>Loading...</div>
  }

  return (
    <div className="space-y-6">
      {/* Metrics cards, charts, etc. */}
    </div>
  )
}
```

### API Client Pattern

```typescript
// api/baseUrl.ts
export function getBaseUrl(): string {
  const { config } = useConfigStore.getState()
  return stripTrailingSlashes(config.apiEndpoint === '' ? '/api' : config.apiEndpoint)
}

// api/client.ts
export async function fetchApi<T>(endpoint: string, options?: RequestInit, scope: HeaderScope = 'workspace'): Promise<T> {
  const fullUrl = `${getBaseUrl()}${endpoint}`
  const response = await fetch(fullUrl, { ...options, headers: getAuthHeaders(fullUrl, extraHeaders, scope) })
  if (response.ok) return parseJsonResponse<T>(response)
  // a 401 refreshes the session once and retries; otherwise:
  throw await apiErrorFor(response)
}

export const api = {
  getSummary: (range: DateRangeParams, source?: string, filters?: MetricFilterParams) =>
    fetchApi<MetricsSummary>(`/metrics/summary?${buildSearchParams({ ...range, source, ...filters })}`),
}
```

A simplified sketch of `frontend/src/api/client.ts`: `getAuthHeaders` (`api/baseUrl.ts`) adds the Cognito token and,
inside a workspace, `X-Workspace-Id` (`workspace/currentWorkspace.ts`), both only for a trusted origin. A transport
that sets its own headers (the feedback boards' `boardTransport`, `api/featureRequestsApi.ts`) adds
`workspaceHeader(url)` the same way. A call that must reach the deployment-wide row even inside a workspace passes
the request scope `'deployment'` (`fetchApi(path, options, 'deployment')`, `RequestScope` in `api/baseUrl.ts`; e.g.
the platform console's default brand, `api/brandApi.ts`): never strip the header by hand.

### Zustand Store Pattern

```typescript
import { create } from 'zustand'
import { persist } from 'zustand/middleware'

interface ConfigState {
  config: { apiEndpoint: string; brandName: string }
  timeRange: TimeRange // store/timeRanges.ts TIME_RANGES: '24h' | '48h' | '7d' | '14d' | '30d' | '90d' | 'custom' | 'all'
  setConfig: (config: Partial<ConfigState['config']>) => void
  setTimeRange: (range: TimeRange) => void
}

export const useConfigStore = create<ConfigState>()(
  persist(
    (set) => ({
      config: { apiEndpoint: '', brandName: '' },
      timeRange: DEFAULT_TIME_RANGE,
      setConfig: (config) => set((state) => ({ config: { ...state.config, ...config } })),
      setTimeRange: (timeRange) => set({ timeRange }),
    }),
    { name: workspaceStorageName('voc-config') }
  )
)
```

The real `store/configStore.ts` keeps its storage per workspace (`workspaceStorageName`), validates the persisted
state with Zod and refuses an `apiEndpoint` outside the trusted-origin allowlist.

### Naming Conventions

- Files: `PascalCase.tsx` for components, `camelCase.ts` for utilities
- Components: `PascalCase`
- Functions/variables: `camelCase`
- Types/Interfaces: `PascalCase`
- Constants: `UPPER_SNAKE_CASE` or `camelCase`

## DynamoDB Patterns

### Key Design

```
# One table per entity kind, composite keys
PK: TYPE#identifier
SK: SUBTYPE#identifier

# Examples (voc-feedback and its indexes; voc-aggregates):
PK: SOURCE#webscraper          SK: FEEDBACK#abc123                       (base table)
gsi1pk: DATE#2024-01-15        gsi1sk: 2024-01-15T09:30:00+00:00#abc123  (gsi1-by-date)
gsi2pk: CATEGORY#delivery      gsi2sk: -0.75#2024-01-15T09:30:00+00:00   (gsi2-by-category)
gsi3pk: URGENCY#high           gsi3sk: 2024-01-15T09:30:00+00:00         (gsi3-by-urgency)
PK: METRIC#daily_total         SK: 2024-01-15
```

A workspace's rows carry the same keys behind its prefix, `WS#{ws}#` (`WS#{ws}#SOURCE#webscraper`,
`WS#{ws}#DATE#…`), built only by `lambda/shared/ws_repo.py` and `lambda/shared/feedback_partitions.py`.

### GSI Strategy

- `gsi1-by-date`: query by date (time-series)
- `gsi2-by-category`: query by category (issue analysis)
- `gsi3-by-urgency`: query by urgency (alerts)
- `gsi4-by-feedback-id`: find an item by its id
- `gsi5-by-channel`: one channel's items, newest first

## S3 Raw Data Lake Patterns

### Partitioned Key Structure

```
raw/{source}/{year}/{month}/{day}/{id}/{sha16}.json
ws/{ws}/raw/{source}/{year}/{month}/{day}/{id}/{sha16}.json   (a workspace's items)

# Examples:
raw/webscraper/2025/11/28/abc123/3f9a1c0b7d2e4a58.json
raw/webscraper/2025/11/28/def456/a01b2c3d4e5f6071.json
```

`{sha16}` is the first 16 hex characters of the SHA-256 of the item's content, so the archive is write-once: an item
received again with different content is a new object in its folder, and nothing under `raw/` is overwritten.
Objects written before this layout (`…/{day}/{id}.json`) stay where they are.

### Storing Raw Data

Never call `put_object` under `raw/` yourself: the bucket policy refuses a put without `If-None-Match: *`. A plugin
calls `BaseIngestor.store_raw_to_s3` (`plugins/_shared/base_ingestor.py`, through `plugins/_shared/raw_archive.py`);
an API writer uses `shared/ingest_archive.py`. Both end in `put_raw_version` (`lambda/shared/raw_versions.py`), which
sends `If-None-Match: *`, treats a 412 (already archived) as success and returns the `s3://` URI.

```python
s3_raw_uri = self.store_raw_to_s3(item, raw_content)  # raw/ or the workspace's ws/{ws}/raw/
```

### SQS Message with S3 Reference

```python
# Normalized item includes s3_raw_uri for processor to fetch raw data if needed
{
    'id': 'abc123',
    'source_platform': 'webscraper',
    'text': 'Review text...',
    's3_raw_uri': 's3://voc-raw-data-123456789-us-east-1/raw/webscraper/2025/11/28/abc123/3f9a1c0b7d2e4a58.json',
    'raw_data': None  # Only populated if S3 storage failed
}
```

A run in a workspace adds `workspace_id` to every message, set last from the run's scope. The processor validates
every message with the Pydantic schemas in `shared/ingest_schemas.py`.

### Write Patterns

```python
# Use conditional writes for idempotency
table.put_item(
    Item=item,
    ConditionExpression='attribute_not_exists(pk)'
)

# Use atomic counters for aggregates
table.update_item(
    Key={'pk': pk, 'sk': sk},
    UpdateExpression='SET #count = if_not_exists(#count, :zero) + :inc',
    ExpressionAttributeNames={'#count': 'count'},
    ExpressionAttributeValues={':inc': 1, ':zero': 0}
)
```

## API Design

### REST Endpoints

```
# Feedback
GET  /feedback                    # List with filters (?days=7&source=webscraper&category=delivery)
GET  /feedback/{id}               # Single item
GET  /feedback/{id}/similar       # Similar feedback items
GET  /feedback/urgent             # Urgent items only
GET  /feedback/search             # Search with ?q=query
GET  /feedback/entities           # Get keywords, categories, issues for filters

# Metrics
GET  /metrics/summary             # Dashboard summary
GET  /metrics/sentiment           # Sentiment breakdown
GET  /metrics/categories          # Category breakdown
GET  /metrics/sources             # Source breakdown
GET  /metrics/personas            # Persona breakdown

# Chat
POST /chat/stream                 # Unified AI assistant (AG-UI RunAgentInput in, AG-UI SSE events out)

# Scrapers
GET  /scrapers                    # List scraper configs
POST /scrapers                    # Save scraper config
DELETE /scrapers/{id}             # Delete scraper
GET  /scrapers/templates          # Get scraper templates
POST /scrapers/{id}/run           # Trigger scraper run
GET  /scrapers/{id}/status        # Get run status

# Projects
GET  /projects                    # List projects
POST /projects                    # Create project
GET  /projects/{id}               # Get project with personas/documents
POST /projects/{id}/personas/generate  # Generate personas from feedback
POST /projects/{id}/research      # Run research job (Step Functions)
# (project chat → POST /chat/stream with forwardedProps.page.projectId)
```

### Response Format

```json
{
  "count": 42,
  "items": [...],
  "next_token": "..."
}
```

### Error Response

```json
{
  "success": false,
  "error": "Error description"
}
```

The resolver's exception handlers (`shared/api.py`) add `code` when the error carries one; a 413 also repeats the
text as `message`.

## Testing Guidelines

1. **Unit Tests**: Test business logic in isolation
2. **Integration Tests**: Test Lambda handlers with mocked AWS services
3. **E2E Tests**: Test full flow with deployed infrastructure
4. **Local Development**: Use mock server for frontend development

## Deployment & Validation

### Lambda Layer Building

Lambda layers with native dependencies (pydantic, etc.) must be built in a container (Docker, or Finch through
`CONTAINER_CMD`) for Linux ARM64:

```bash
# From voc-datalake/: build layers in a container (ARM64/Graviton)
./scripts/build-layers.sh
```

All Lambdas use ARM64 (Graviton) architecture for better price/performance.

### Post-Deployment API Validation

**ALWAYS validate API endpoints after deployment** using the test script (`voc-datalake/scripts/test-api.sh`). It
signs in as `VOC_TEST_USER` (default `deployment-test`) with `VOC_TEST_PASS` (required) over SRP
(`voc-datalake/frontend/scripts/cognito-id-token.mjs`, so `npm install` in `frontend/` first: the web client allows no
plain-password `USER_PASSWORD_AUTH` flow since 8.00.00) and reads the endpoints from the stacks in the credentials'
region:

```bash
# From voc-datalake/: run full API validation (includes the streaming API at {api}/chat/stream)
VOC_TEST_PASS=... ./scripts/test-api.sh

# Or against a given API endpoint
./scripts/test-api.sh "https://your-api.execute-api.us-east-1.amazonaws.com/v1"
```

### Bash Scripting - Special Character Escaping

> **⚠️ IMPORTANT**: When using passwords or strings containing `!` in bash, use **single quotes** to prevent history expansion.

```bash
# ❌ WRONG - bash will try to expand !2025 as history reference
PASSWORD="Example!2025"

# ✅ CORRECT - single quotes prevent expansion
PASSWORD='Example!2025'

# ✅ CORRECT - read a password into the environment without echo or history (never put one on a command line)
read -rs VOC_TEST_PASS && export VOC_TEST_PASS
```

### Manual Streaming API Test

Streaming chat is SSE through API Gateway at `POST {api}/chat/stream`. The body is an AG-UI `RunAgentInput`
(`threadId`, `runId`, `messages`, and `forwardedProps.page`); any other body still answers HTTP 200 with a single
`RUN_ERROR` event, because the SSE headers are sent first. A successful run is saved to the test user's
conversation history. For a prefixed deployment, the stacks are `<prefix>-VocCoreStack` and `<prefix>-VocApiStack`.

```bash
# Get endpoints from CloudFormation
USER_POOL_ID=$(aws cloudformation describe-stacks --stack-name VocCoreStack \
  --query 'Stacks[0].Outputs[?OutputKey==`UserPoolId`].OutputValue' --output text)
CLIENT_ID=$(aws cloudformation describe-stacks --stack-name VocCoreStack \
  --query 'Stacks[0].Outputs[?OutputKey==`UserPoolClientId`].OutputValue' --output text)
API_URL=$(aws cloudformation describe-stacks --stack-name VocApiStack \
  --query 'Stacks[0].Outputs[?OutputKey==`ApiEndpoint`].OutputValue' --output text)

# Get a Cognito id token over SRP (the web client allows no plain-password flow). The password is your test user's
# own, read from VOC_TEST_PASS: never commit one, never pass it as an argument.
# Note: Create test user first with aws cognito-idp admin-create-user, and sign in once in the web app to set its password
TOKEN=$(node voc-datalake/frontend/scripts/cognito-id-token.mjs "$USER_POOL_ID" "$CLIENT_ID" deployment-test)

# Test streaming API — expect RUN_STARTED, CUSTOM assistant.context, TEXT_MESSAGE_* events, RUN_FINISHED
curl -N -X POST "${API_URL%/}/chat/stream" \
  -H "Content-Type: application/json" \
  -H "Accept: text/event-stream" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"threadId":"smoke-test","runId":"run-1","messages":[{"id":"m1","role":"user","content":"hello"}],"tools":[],"context":[],"forwardedProps":{"page":{"kind":"chat","path":"/chat"}}}'
```

### Deployment Checklist

1. Build Lambda layers in a container: `./scripts/build-layers.sh` (from `voc-datalake/`)
2. Deploy stacks: `npm run deploy:infra` (from the repo root;
   it ends with `scripts/refresh-api-stage.sh` — after a bare `npx cdk deploy --all` run
   `bash voc-datalake/scripts/refresh-api-stage.sh` yourself, or removed routes stay live)
   — a clean synth/deploy prints **zero warnings** (`lib/app-baseline.test.ts`); treat new warnings as
   regressions. A new deployment goes to us-east-1; another region needs `-c region=<r>`, equal to the
   credentials' region, and an existing deployment stays where it is (docs/deployment.md "Region"). A user pool
   created before 0.2.0 also needs `-c omitUserPoolUsernameConfiguration=true` (see docs/deployment.md
   troubleshooting).
3. Validate API endpoints: `./scripts/test-api.sh <api_url>`
4. Check Lambda logs if any endpoint fails: `aws logs tail /aws/lambda/<function-name> --since 5m`. When sweeping
   logs for errors, exclude e2e test traffic by its tag (`userAgent` / `test_run`, see testing.md → "Production E2E
   Traffic and Log Sweeps")

### Common Deployment Issues

| Issue | Cause | Solution |
|-------|-------|----------|
| `No module named 'pydantic_core._pydantic_core'` | Layer built for wrong architecture | Rebuild with `./scripts/build-layers.sh` (uses ARM64) |
| `No module named 'shared'` | Lambda code bundling issue | Check `createApiLambdaCode` bundling in api-stack.ts |
| 502 errors | Lambda import/runtime error | Check CloudWatch logs for specific error |
| CORS errors on 4XX/5XX | Missing gateway responses | Ensure `addGatewayResponse` for DEFAULT_4XX/5XX (`lib/stacks/api-gateway.ts`) |
