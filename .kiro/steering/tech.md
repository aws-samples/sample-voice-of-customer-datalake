# VoC Data Lake - Tech Stack & Best Practices

## Infrastructure (AWS CDK)

- **Language**: TypeScript
- **CDK Version**: 2.279.0 (exact) per `voc-datalake/package.json` (the `aws-cdk` CLI is pinned exactly too, as a devDependency; assembly schema 54+)
- **Runtime**: Node.js 26 (26.13 or later, below 27: every package's `engines`); CI runs 26.13.1, the pin in `.nvmrc`, the major the Node Lambdas run (`voc-datalake/lambda/shared/test/test_node_runtime_lockstep.py` holds `.nvmrc`, every workflow's `node-version`, the Lambdas' `Runtime.NODEJS_*_X`, the agent images and `engines` equal; the voice relay's AgentCore `NODE_22` is the one exception)
- **Entry Point**: `bin/voc-datalake.ts`

### AWS Services (All Serverless)

| Service | Purpose | Key Config |
|---------|---------|------------|
| **DynamoDB** | Processed data, streams | On-demand billing, KMS encryption, TTL; a workspace's rows keyed `WS#{ws}#…` in the shared tables (pool model, docs/multi-workspace.md) |
| **S3** | Raw data lake, avatars | KMS encryption, partitioned by source/date; a workspace's objects under `ws/{ws}/` |
| **Lambda** | Compute | Python 3.15 (the assistant stream: Node.js 26), ARM64 (Graviton), Powertools |
| **SQS** | Processing queue | DLQ, visibility timeout, batch processing |
| **API Gateway** | REST API | Throttling, CORS, Cognito auth |
| **Cognito** | Authentication | User Pool, `admins`/`users` groups and `platform-admins` (create workspaces and enter any of them, audited; a workspace's own roles, `viewer`/`editor`/`admin`, live in voc-workspaces, `lambda/shared/workspace.py`); a second pool for feedback boards and review links (`lib/stacks/core-board-auth.ts`) |
| **API Gateway throttling** | API protection | Per-method stage throttles (`lib/stacks/api-gateway.ts`); no WAF by default (a fixed monthly cost); opt in with `-c enableWaf=true` (`lib/utils/waf.ts`, also on with `-c performanceTier=true`) |
| **EventBridge** | Scheduled ingestion | Rate expressions (1-30 min) |
| **Secrets Manager** | API credentials | The deployment's shared secret (auto-rotation capable) |
| **SSM Parameter Store** | A workspace's credentials | One standard-tier SecureString per plugin of a workspace, `{prefix}/{ws}/credentials/{plugin}` (`/voc/ws/…`), made by its first save, KMS-encrypted, no monthly fee (`lambda/shared/workspace_credentials.py`, `lib/utils/workspace-secrets.ts`) |
| **KMS** | Encryption | Customer-managed key, key rotation |
| **Bedrock** | LLM inference | Per-surface model picker (`SURFACE_DEFAULTS` in `shared/model_config.py`: Sonnet 5.5 for the AI assistant, documents, utilities, the product extract, agent workers/personas; Opus 5.5 for prototypes and the agent conductor/reviewer; Haiku 5.5 for enrichment and memory; Claude allowlist in `lib/utils/model-allowlist.ts`); `-c inferenceScope=eu` maps `global.` → `eu.` profiles at call time (docs/eu-deployment.md). The web search surface (`web_reviews_search`) runs OpenAI GPT models instead (default `openai.gpt-5.6-luna`, `lib/utils/web-search-models.ts`), always in us-east-1 on bedrock-mantle (Data Sources below) |
| **Comprehend** | NLP | Sentiment, language detection, key phrases; `DetectPiiEntities` for source-policy redaction (en/es, `PII_COMPREHEND=1`) |
| **Translate** | Multi-language | Auto language pair detection |
| **Step Functions** | Long-running jobs | Research workflows, persona generation, agent runs and approved plans (`voc-agent-run`) |
| **CloudFront** | CDN | Frontend distribution, avatar images |
| **Bedrock AgentCore** | Browser, runtimes | The Web Reviews custom browser; the engineering agents' sessions (`lib/stacks/engineering-agentcore.ts`, per second, nothing always on); the voice personas' relay (`lib/stacks/voice-relay.ts`, billed per second while a session lives, nothing between sessions). Voice is on by default only in `VOICE_REGIONS` (us-east-1, us-west-2, eu-north-1, ap-northeast-1; `lib/utils/voice-personas.ts`), 3,000 minutes a month by default (`-c voiceMonthlyMinutes`); `-c voicePersonas=false` leaves it out |
| **AppSync Events** | Push notices to the SPA | One Event API in VocCoreStack (`lib/stacks/core-realtime.ts`); publish grants = one managed policy per namespace, attached to each publisher's role in its own stack; namespaces `jobs`, `chat`, `runs`, channels `/<ns>/<cognito sub>`; subscribe = app pool (SPA client only) + own-channel onSubscribe handler, publish = IAM only; pay per use, no fixed cost; polling stays the fallback (docs/realtime.md) |

## Data Sources

| Source | Type | Auth | Schedule |
|--------|------|------|----------|
| Web Scraper | HTTP | None | 15 min tick, per-scraper frequency |
| Feedback Forms | API | None (public) | Real-time |
| GitHub Issues (plugin, enabled; idle until configured) | GitHub REST + webhook | Read-only token + webhook secret: the deployment's in its Secrets Manager secret, a workspace's in its SSM parameter | 30 min (+ real-time webhook) |
| iOS / Android App Reviews (plugins `app_reviews_ios`, `app_reviews_android`) | Public App Store / Google Play reviews | None (an app id or package name per connector) | 30 min tick, per-connector frequency |
| S3 Bulk Import (plugin `s3_import`) | S3 object trigger (`.csv`, `.json`, `.jsonl`) | IAM only | On upload (+ `POST /s3-import/reprocess`) |
| Synthetic Data Review Generator (plugin `synthetic_reviews`) | Bedrock-generated demo reviews | IAM only | Manual run |
| Web Reviews (plugin `web_reviews`, enabled; idle until a page is added) | The deployment's AgentCore custom browser with Web Bot Auth signing and a browser profile (`aws.browser.v1` with `-c webReviewsBotAuth=false`) over CDP (`websocket-client`), JSON-LD or `enrichment`-model extraction; per target `method: bedrock_web_search` reads the page from the Amazon Bedrock web search cache through an OpenAI GPT model (the Responses API on bedrock-mantle, always in us-east-1 whatever the app region: `WEB_SEARCH_REGION` in `lib/utils/web-search-models.ts` and `lambda/shared/mantle_responses.py`, held equal by `lib/stacks/ingestion-web-search.test.ts`; never under `-c inferenceScope=eu`; the `web_reviews_search` surface's model, Administration → AI models, with its capacity fallback, which also moves to the next model on a mantle 404 "does not exist"); `method: auto` (the default) tries the browser, then that, then AgentCore Web Search snippets (excerpts), learning per workspace and site which works (`WS#{ws}#WEB_REVIEWS#METHODS`); one source per connector `web_<site>_<app_name>` (stored on the target as `source_id`); blocked sites reported (docs/web-reviews.md) | IAM only (`lib/stacks/ingestion-roles.ts`: Start/Stop/SaveBrowserSessionProfile on the deployment's browser and profile, ConnectBrowserAutomationStream on `*`; `bedrock-mantle:CreateInference` on the default project in us-east-1, `bedrock-websearch:InvokeSearch`/`InvokeFetch` on `*` held to us-east-1 by `aws:RequestedRegion`, neither under `-c inferenceScope=eu`, never `ExternalWebAccess`; `bedrock-agentcore:InvokeWebSearch` on the app region's `aws:tool/web-search.v1`) | Manual / per-target frequency (15 min tick, rule disabled) |

## Backend (Lambda - Python)

### Runtime & Libraries

- **Runtime**: Python 3.15 (CDK `Runtime.PYTHON_3_15`; CI tests on `.python-version`, 3.15; ruff and pyright still target 3.12, the local tooling floor, `templates/orchestration/images/` included (`voc-datalake/ruff.toml` `target-version`); since 8.00.00 those images run their harness on one pinned CPython 3.15 at `/opt/voc/python`, `common/install-python.sh`)
- **Architecture**: ARM64 (Graviton) for better price/performance
- **Core**: `aws-lambda-powertools` (logging, tracing, metrics, batch processing)
- **HTTP**: `requests`
- **Scraping**: `beautifulsoup4`, `lxml`
- **Pattern**: Base class inheritance for ingestors

### API Lambda Split (IAM policy size quotas)

IAM limits a role's inline policies to **10,240 characters** and a customer-managed policy to **6,144** (whitespace not
counted); `lib/stacks/api-stack-mcp.test.ts` measures every role and fails at 70%. To stay under them, the API is split into focused, domain-specific Lambdas, one per `lambda/api/*_handler.py` (21 handlers) plus the TypeScript assistant stream, and statements that would push a role past its quota go into customer-managed policies of their own (VocCoreStack holds the Agents API's `AgentsApiEngineeringPolicy`, `AgentsApiKiroKeyWrites` and `DenyKiroListingWritesPolicy` and the workspaces API's `WorkspacesApiJobsPolicy`, attached from the role's side: `lib/stacks/api-core-policies.ts`):

| Lambda | Handler | Routes | Permissions |
|--------|---------|--------|-------------|
| `voc-metrics-api` | `metrics_handler.py` | `/feedback/*`, `/metrics/*` | DynamoDB read (feedback, aggregates) |
| `voc-chat-api` | `chat_handler.py` | `/chat/*` | DynamoDB RW (conversations), and voc-workspaces GetItem on `WS#*` only (inside a workspace the caller's conversations are `WS#{ws}#USER#{sub}`, their membership read through `lambda/shared/request_workspace.py` with `elevate=False`, and each save first puts the caller's row in `WS#{ws}#CONVERSANTS` if absent) — no feedback/aggregates access, no Bedrock (the assistant is `voc-chat-stream`) |
| `voc-integrations-api` | `integrations_handler.py` | `/integrations/*`, `/sources/*` | Secrets Manager (the deployment's shared secret, off workspaces only: none on a deployment on workspaces since 8.00.00), SSM Get/Put/GetParametersByPath on one workspace's `/voc/ws/{ws}/credentials/*` (`credentials/_*` and its key use denied, 8.00.00), DynamoDB (aggregates: a workspace's `WS#{ws}#PLUGIN_CONFIG` rows and their `#PLUGIN_CONFIG#HISTORY`; voc-workspaces GetItem of a `PLUGIN#*` row's `pk`, Run now's check), EventBridge |
| `voc-scrapers-api` | `scrapers_handler.py` | `/scrapers/*` | Secrets Manager (the deployment's shared secret, off workspaces only: none on a deployment on workspaces since 8.00.00), SSM Get/Put/GetParametersByPath on one workspace's `/voc/ws/{ws}/credentials/*` (`credentials/_*` and its key use denied, 8.00.00), Lambda invoke, Bedrock, DynamoDB (aggregates, a workspace's `WS#{ws}#PLUGIN_CONFIG` rows and their `#PLUGIN_CONFIG#HISTORY`; voc-workspaces GetItem of a `PLUGIN#*` row's `pk`, a run's check) |
| `voc-settings-api` | `settings_handler.py` | `/settings/*` (incl. dimensions, sources, erasure, model test/capacity) | DynamoDB (aggregates, a workspace's erasure jobs and lock under `WS#{ws}#JOB#erasure` included: the erasure routes' `X-Workspace-Id`, member admins only, the membership read through the workspace-resolution policy below), Bedrock, `servicequotas:ListServiceQuotas` + `GetServiceQuota` on `bedrock/*` (read-only), invoke `voc-category-reprocess` + `voc-retention` + its assist twin `voc-settings-assist`, and (8.00.00) `voc-feedback-form-api` synchronously, as the starter, for a form report's AI summary to read the stored answers (`shared/forms_report_answers.py`); with the engineering agents (8.00.00, the refusal lift, `lib/stacks/api-agent-memory-lift.ts`) voc-engineering GetItem of `AUDIT#tombstone#agent_memory_person` and `AUDIT#tombstone_lift#agent_memory_person` and PutItem of the latter only; image-model row: `bedrock:InvokeModel` on the image model ARN only, `bedrock:GetFoundationModelAvailability`, Marketplace ViewSubscriptions + Subscribe (ProductId-scoped, `lib/stacks/api-marketplace.ts`); the web search surface's Test (while `web_reviews` is enabled, not under `-c inferenceScope=eu`): `bedrock-mantle:CreateInference` on the default project in us-east-1 only (`lib/stacks/api-marketplace.ts`); Cognito `AdminGetUser` + `AdminListGroupsForUser` on the user pool (the brief's email; the live platform-admin check of `PUT /settings/appearance`, `lambda/shared/platform_admin_gate.py`, and of a platform admin entering a workspace); voc-workspaces GetItem on `WS#*` and `AUDIT#WS#*`, PutItem on `AUDIT#WS#*` only, through the stack's one workspace-resolution managed policy (`GET`/`PUT /settings/resolved-problems` and `/settings/brand` act in the caller's workspace, `lambda/shared/request_workspace.py`, `lib/utils/workspace-resolution-grants.ts`; the rows `WS#{ws}#SETTINGS#resolved_problems` and `WS#{ws}#SETTINGS#brand`; a request with no `X-Workspace-Id` uses `SETTINGS#resolved_problems` and `SETTINGS#brand`); (8.00.00) a Query of voc-workspaces' `WORKSPACES` listing partition only (`PUT /settings/retention-windows` asks whether any workspace exists: a live platform admin from then on, `lambda/shared/retention_windows_routes.py`) |
| `voc-projects-api` | `projects_handler.py` | `/projects/*`, `/review/*` (document review links, board authorizer; docs/document-review.md), `/company-personas/*` (the company persona library, admin writes; docs/project-workspace.md → Company personas) | DynamoDB (projects, jobs, feedback; voc-workspaces GetItem and PutItem of `FORM#pf_…` rows only, a workspace prototype's pin form lookup row, no delete), Step Functions, Bedrock (also Titan Text Embeddings V2, in-Region, its exact ARN, for the Documents Library), S3 (also the raw bucket's `library/*` and `ws/{id}/library/*`, the Library's objects; the Product tab's sources under `projects/*/product_docs/`: a PDF/DOCX/PPTX upload's presigned PUT under `source/` with its SHA-256 signed as the checksum, read on the assist twin with a link's page, their text under `extracted/`; one workspace id's `ws/{id}/prototypes/*` beside `prototypes/*`, a workspace's prototypes), the stack's workspace-resolution policy (an attachment: the Library's routes resolve `X-Workspace-Id`). The four project job Lambdas run their jobs; the document generator's (`voc-job-document-generator`, `lib/stacks/api-job-lambdas.ts`) also streams the Product tab's extract (`bedrock:InvokeModelWithResponseStream` beside `InvokeModel` on the same allowlisted Claude models) and reads its sources with one statement, `s3:GetObject` on `projects/*/product_docs/extracted/*` and `projects/*/product_docs/raw/*` and the same two under one workspace id's `ws/{id}/` only (a workspace's text since 3h-S8, its image upload since 8.00.00; never a `source/` upload, no ListBucket) |
| `voc-users-api` | `users_handler.py` | `/users/*` (incl. `PUT /users/{username}/platform-admin`, platform admins only; `DELETE /users/{username}` first removes the user's workspace memberships, `lambda/shared/workspace_members.py`) | Cognito admin; DynamoDB aggregates GetItem/PutItem/BatchGetItem (+ the version bump), its only audit write there the `AUDIT#platform-admins` partition (a conditional put; the audit-row guard denies it every other audit partition and any change or removal); workspaces Query on `USER#*`/`WS#*`, GetItem on `WS#*`/`AUDIT#WS#*`, ConditionCheckItem on `WS#*`, PutItem on `AUDIT#WS#*` only (each removal's audit row; the guard names it a writer of that pattern only), DeleteItem on `USER#*`/`WS#*` (the code deletes `MEMBER#` and `USER#` keys only) |
| `voc-feedback-form-api` | `feedback_form_handler.py` | `/feedback-forms/*` | DynamoDB (aggregates Put/Update; DeleteItem on `FEEDBACK_FORM`, `FEEDBACK_FORM_TEST` and one workspace id's `WS#{ws}#FEEDBACK_FORM` / `#FEEDBACK_FORM_TEST` only; feedback read; participants GetItem/UpdateItem, an ask's attribution), SQS, S3 PutObject under `raw/feedback_form/*` and one workspace id's `ws/{ws}/raw/feedback_form/*`, and for a workspace's forms the stack's workspace-resolution policy (`grantRequestWorkspace`) with GetItem, PutItem and DeleteItem of voc-workspaces' `FORM#*` lookup rows (`lib/stacks/api-engagement-lambdas.ts` `grantFormRouting`) |
| `voc-chat-stream` | `lambda/stream` (TypeScript, esbuild-bundled) | `/chat/stream` — unified AI assistant, AG-UI 1.0 SSE via API Gateway | DynamoDB read (feedback, aggregates), Bedrock streaming, `lambda:InvokeFunction` on exactly ProjectsApi/MetricsApi/FeedbackFormApi/SettingsApi/ScrapersApi/MemoryApi/AgentsApi/UsersApi/RadarApi/EngagementApi/ManualImportApi (eleven, `lib/stacks/api-assistant-lambdas.ts`; UsersApi only for the admin-only `list_users` / `get_user_access` reads; RadarApi for `get_radar`; EngagementApi for `list_participant_lists`; ManualImportApi for the admin-only `list_import_runs`); conversations `GetItem`/`PutItem` (table ARN only, `dynamodb:LeadingKeys` `USER#*` and `WS#{one id}#USER#*`, and `PutItem` alone on `WS#{one id}#CONVERSANTS`) — its writes are the caller's own session, saved while a run streams, and inside a workspace, before the first, the caller's row in the workspace's list of conversation owners, put if absent (`assistant/session/`; partition `USER#{verified sub}`, or `WS#{ws}#USER#{verified sub}` inside a workspace the caller is a verified member of, the sub enforced in code, IAM cannot pin it; voc-workspaces GetItem on `WS#*` only, for that membership check, `assistant/session/workspace-member.ts`); no projects-table access, no business-data writes; its only POSTs are reads (`READ_POSTS`: chat context, a document's quote check (8.00.00, Q5: the `update_document` card's text, `tools/server/quote-check.ts`) and a new document's (the `create_document` card's), library context, persona evidence pack, memory retrieve, workflow validate, `POST /scrapers/analyze-url` for admins, which starts an assist job the tool then polls); the Lambda and the `/chat/stream` integration run up to 15 min (900 s), `STALE_RUN_SECONDS` 960; `forwardedProps.mentions` (project pages) runs a review-only persona round of `consult_personas` calls before the model's turn, no new grant (docs/assistant-mentions.md) |
| `voc-data-explorer-api` | `data_explorer_handler.py` | `/data-explorer/*` | S3 (never a write or delete of `prototypes/*` or `ws/{id}/prototypes/*`: an IAM Deny), DynamoDB (feedback) |
| `voc-logs-api` | `logs_handler.py` | `/logs/*` | CloudWatch Logs read; CloudWatch Put/Delete/DescribeAlarms on `alarm:voc-alerts-<suffix>-*`; SNS Subscribe/Unsubscribe/ListSubscriptionsByTopic on the ops topic (Administration → System → Logs → Alerts); Logs Insights for `GET /logs/system*` (System errors, `lib/stacks/api-logs-diagnostics.ts`): `logs:DescribeLogGroups` on `log-group:*`, `logs:StartQuery` on `/aws/lambda/` + `/aws/stepfunctions/[<prefix>-]voc-*-<account>-<region>`, the API access log and VocCoreStack's CFN-named Lambda log groups (`<stack>-<construct id>*`) only, `logs:GetQueryResults`/`StopQuery` + `cloudwatch:GetMetricData` on `*`; failure-queue peek: `sqs:GetQueueUrl`/`GetQueueAttributes`/`ReceiveMessage` on exactly the `OPS_ALERTS_QUEUES` (no delete), `kms:Decrypt` via SQS for those queues only, but `voc-retention-failures`, counted only (8.00.00: `GetQueueUrl`/`GetQueueAttributes`, no receive, no decrypt); Cognito `AdminGetUser` + `AdminListGroupsForUser` on the user pool (the live platform-admin check of the alert writes, `lambda/shared/platform_admin_gate.py`); the stack's workspace-resolution policy (voc-workspaces reads, the `AUDIT#WS#*` put that also takes a workspace clear's audit row) with `WORKSPACES_TABLE`; `BatchWriteItem` on voc-aggregates held to `LOGS#validation#*` and one workspace id's `WS#{ws}#LOGS#validation#*` (`DELETE /logs/validation/{source}`); since 8.00.00 a Query of voc-workspaces' `WORKSPACES` listing only (System → Environment's `pending_enrichment`: each active workspace's pending reviews counted, `lambda/shared/enrichment_pending_counts.py`) |
| `voc-manual-import-api` | `manual_import_handler.py` | `/scrapers/manual/*` (admin-only) | DynamoDB (aggregates RW; feedback `BatchGetItem` only, for a CSV dataset preview, docs/csv-import.md), SQS, S3 |
| `voc-feedback-edit-api` | `feedback_edit_handler.py` | `PUT /feedback/{id}/category`, `PUT /feedback/{id}/dimensions` (correct a review's category / dimensions + tags) | DynamoDB (feedback RW, aggregates read) |
| `voc-memory-api` | `memory_handler.py` | `/memory`, `/memory/{proxy+}` (inside a workspace, its memories: `WS#{ws}#MEM…`, its admins curating) | DynamoDB (memory Get/Put/Update/Query — no delete, aggregates read), the stack's workspace-resolution managed policy and Cognito `AdminListGroupsForUser`/`AdminGetUser` (a platform admin's entry, live-checked), SQS memory-extract, S3 `memory-imports/*` read+put and a workspace's `ws/{ws}/memory-imports/*` put, Bedrock + Titan Embed V2 |
| `voc-agents-api` | `agents_handler.py` | `/agents/*` (incl. `/agents/plans*`, not admin-only), `/workflows/*`; the agents and workflows routes act in the workspace `X-Workspace-Id` names (its own `WS#{ws}#AGENT#…`, `#WORKFLOW#…` rows and registry; any member reads, its admins acting for themselves write, `shared/agents_gate.py`; its agents' runs start, are cancelled and decided there, and `/agents/plans*` lists and acts on that workspace's own plans, 8.00.00; load: an agent create there is one two-item transaction, a workflow create three items, all on the workspace's own partitions, its listing partition `WS#{ws}#AGENTS` small by design; with the engineering module a PRD run's project is checked to be of the run's own scope, the deployment's or the workspace's, one GetItem, `shared/engineering_prd.py`) | DynamoDB (agents Get/Put/Update/Query, aggregates read; with the engineering module a projected GetItem of voc-projects' `PROJECT#*` and one workspace id's `WS#{ws}#PROJECT#*` only, `lib/stacks/api-engineering-prd-check.ts`; since 8.00.00 DeleteItem and BatchWriteItem pinned by `dynamodb:LeadingKeys` to one workspace id's `WS#{ws}#AGENT#*`, `#RUN#*` and `#WORKFLOW#*`, a workspace's archived agent or workflow deleted for good, and PutItem on voc-workspaces' `AUDIT#WS#*` alone, its record first, `lib/stacks/api-agents-delete.ts`), Step Functions start/stop on `voc-agent-run` only; with the engineering agents (on unless `-c engineeringAgents=false`) the engineering routes' grants (`engineeringReads` in `lib/stacks/api-assistant-lambdas.ts`: voc-engineering reads and the run requests' writes, the board and start functions by name, the run workspace's reads), part of them in VocCoreStack's `AgentsApiEngineeringPolicy` and `AgentsApiKiroKeyWrites`; off, the routes answer 404 |
| `voc-mcp-global-api` | `mcp_global_handler.py` | `POST /mcp/global` (global MCP token) | DynamoDB projects `MCPGTOKEN` Get/Update, jobs audit Put; Cognito AdminGetUser/AdminListGroupsForUser; `lambda:InvokeFunction` on exactly Metrics/Settings/Memory/Projects/Agents/Engagement/Radar/FeedbackEdit/Integrations/FeedbackForm APIs |
| `voc-mcp-tokens-api` | `mcp_tokens_handler.py` | `/connect/tokens/*` (Cognito) | DynamoDB projects `MCPGTOKEN` Query/Get/Put/Update + `PROJECT#*` Get (pin check), jobs audit Query; voc-workspaces GetItem on `WS#*` (a mint inside a workspace pins it, with the minter's own membership: `lambda/shared/request_workspace.py` `elevate=False`) |
| `voc-engagement-api` | `engagement_handler.py` (routers in `shared/*_routes.py`) | `/participants/*`, `/feature-requests/*` (board authorizer: app + board pools), public `POST /unsubscribe` | DynamoDB participants + feature-requests RW, projects read, aggregates GetItem, KMS, `ses:SendEmail` (only with `-c emailFrom`, `ses:FromAddress` pinned), invoke itself (async send slices, no retries), voc-retention by name (a board row's raw-copy sweep, its sweep row a PutItem of that row's attributes alone) and voc-settings-api by name (PR #606 review cdk-02: a participant's erasure by id starts its boards erasure through `POST /settings/erasure`, as the caller; no erasure job row of its own); the stack's workspace-resolution managed policy and Cognito `AdminGetUser` + `AdminListGroupsForUser` (`grantRequestWorkspace`, 8.00.00: the participants and board routes act in the request's workspace, for its admins or an entered platform admin, live-checked and audited in `AUDIT#WS#*`) |
| `voc-ballots-api` | `ballots_handler.py` | `/voting-sessions/*` (room votes on a Prioritization row; `GET .../config` and `POST .../submit` public) | DynamoDB aggregates Get/Put/Update, projects GetItem, KMS; voc-workspaces PutItem on `AUDIT#WS#*` only (8.00.00: a workspace's room vote opened or closed, its audit row; the deployment's goes to `AUDIT#write#*` in aggregates; the audit-row guard names the role a writer of those two) |
| `voc-radar-api` | `radar_handler.py` | `/radar`, `/radar/{proxy+}` (other brands, docs/radar.md) | DynamoDB radar Get/Query/Put/BatchGet, aggregates read, PutItem on one workspace id's `WS#{ws}#RADAR_BRAND_GUARD` and, on its `WS#{ws}#PLUGIN_CONFIG`, ConditionCheckItem and an UpdateItem of a legacy guard's `moved_at` alone (the brand guard, 8.00.00: `lambda/shared/radar_brand_guard.py`, its own partition since the PR #606 review, cdk-08; the scrapers and integrations APIs hold ConditionCheckItem on both), KMS, invoke the Radar scan worker |
| `voc-workspaces-api` | `workspaces_handler.py` (`lambda/shared/workspace.py`, `platform_workspaces.py`, `platform_admin.py`, `workspace_members.py`) | `GET`/`POST`/`PUT`/`DELETE /me/{proxy+}`: `GET /me/workspaces`, `GET`/`PUT /me/workspaces/current` (a rename, workspace admins, `lambda/shared/workspace_rename.py`), `GET`/`POST /me/workspaces/current/members` and `PUT`/`DELETE /me/workspaces/current/members/{sub}` (any member reads; workspace admins add, change roles and remove; a member may leave), `POST`/`GET /me/workspaces/current/export` and `POST /me/workspaces/current/export/link` (workspace admins only: start an export, read its status, sign a fresh, audited 15-minute download link; `lambda/shared/export_jobs.py`), `POST /me/workspaces/current/delete` (workspace admins), `GET /me/workspaces/current/plugins` and `PUT /me/workspaces/current/plugins/{plugin_id}` (`workspace_plugin_settings.py`: any member reads, workspace admins turn a plugin of the deployment on or off, an enable puts `PLUGIN#{plugin}` / `WS#{ws}` and a disable deletes it, `ENABLED_SOURCES` the ceiling); `GET`/`POST /platform/{proxy+}`: `GET`/`POST /platform/workspaces`, a trial's `POST /platform/workspaces/{ws}/trial/extend` and `…/trial/convert`, a delete's `…/delete/cancel` and `…/delete/resume`, `GET /platform/costs` (cost per workspace, an estimate from list prices, `lambda/shared/platform_costs.py`) (platform admins only, live check; docs/multi-workspace.md) | `lib/stacks/api-workspaces-lambda.ts`: DynamoDB workspaces Query/GetItem, PutItem only where `dynamodb:LeadingKeys` matches `AUDIT#WS#*`, `PLUGIN#*`, `SLUG#*`, `USER#*`, `WORKSPACES` or `WS#*` (a workspace's creation, a member's add and a plugin enabled, each one transaction of conditional puts, and the audit rows; the audit-row guard names this role the table's audit writer), UpdateItem only on `WS#*` and `USER#*` and only the attribute `role` (a member's role change) or `name` (a rename: `META` and the members' `USER#` rows), DeleteItem only on `PLUGIN#*`, `WORKSPACES` (a rename moves its listing row), `WS#*` and `USER#*` (a member's removal: the code deletes `MEMBER#` and `USER#` keys; IAM cannot pin the sort key), ConditionCheckItem only on `WS#*`; KMS; Cognito `AdminListGroupsForUser` + `AdminGetUser` on the user pool (the live platform-admin check), `ListUsers` + `AdminCreateUser` (adding a member: the email's account, or a new one); no Secrets Manager or SSM (a workspace's credentials are SSM SecureStrings its first save makes, `lib/utils/workspace-secrets.ts`); voc-aggregates Query of the cost rows only (`WS#{one id}#COST`, `DEPLOYMENT#COST`, `UNATTRIBUTED#COST`); a trial's writes: UpdateItem of the `trial` attributes on `WS#*` and `WORKSPACES`, GetItem and UpdateItem of a trial workspace's forms partition in voc-aggregates (`grantTrialWrites`); with `-c emailFrom`, `ses:SendEmail` from that address only (the notice an added member gets, `lambda/shared/member_notice.py`); for the export routes (`lib/stacks/api-workspace-export.ts`): voc-aggregates PutItem and UpdateItem on `WS#{one id}#JOB#export` only (the lock, the job row), and in VocCoreStack's `WorkspacesApiJobsPolicy` that partition's Query, `s3:GetObject` under `ws/{one id}/exports/*` (it signs the download link) and the invoke of `voc-workspace-export`; for the delete routes (`lib/stacks/api-workspace-delete.ts`): whatever the flag, the cancel's UpdateItem on `WS#{one id}#JOB#erasure`, of `status` and `deleting_at` on `WS#{one id}` and `WORKSPACES`, on `WSDELETE`, and PutItem on `AUDIT#workspace-deletes`; with the hard delete on (the default; `-c workspaceHardDelete=false` turns it off) also the erasure lock's PutItem and Query, PutItem on `WSDELETE`, the invoke of `voc-workspace-delete` and `DELETE_FUNCTION`; no other table |
| `voc-s3-import-api` | `s3_import_handler.py` | `/s3-import/*` (admin-only; incl. `POST /s3-import/reprocess`, `GET /s3-import/reprocess/{run_id}`; in a workspace a folder, an upload link or a reprocess only while the deployment enables the deployment-only `s3_import` plugin and the workspace is not a paused trial, 409 otherwise) | S3 import bucket RW, KMS; voc-workspaces GetItem of a `WS#*` `META`'s keys, `status` and `trial` (that check, `lib/utils/plugin-pause-grants.ts`); with the `s3_import` plugin enabled (`lib/stacks/api-s3-import-lambda.ts`): `lambda:InvokeFunction` on exactly `voc-ingestor-s3_import` (by name, env `S3_IMPORT_INGESTOR_FUNCTION`) and aggregates Put/Get/UpdateItem + Query (the duplicate-run check, 409) pinned by `dynamodb:LeadingKeys` to `SOURCE_RUN#s3_import` (the reprocess run rows) |

Write audit (8.00.00, G136 and G139; docs/data-lake-structure.md → Write audit): beside the grants above, every API
role but the ballots API's (its own room-vote rows) and the global MCP endpoint's (no write of its own) puts one row per
accepted write, `lambda/shared/write_audit.py` installed as each handler's middleware: a workspace's in its
`AUDIT#WS#{ws}` (the workspace-resolution policy's put, or the role's own on `AUDIT#WS#*`), the deployment's in
`AUDIT#write#{day}` of the table the handler names, a PutItem held to that partition (`lib/utils/write-audit-grants.ts`)
unless the role's put there was already table-wide; the audit-row guard names each role that partition's writer
(`lib/utils/audit-row-guard.ts`). The agents API's put is in its VocCoreStack policy `AgentsApiWriteAuditPolicy` (its
inline policy at its 70% size check).

Push notices (docs/realtime.md): `appsync:EventPublish` on exactly one namespace each, as VocCoreStack's
managed policy for that namespace (`RealtimeJobsPublishPolicy` / `RealtimeChatPublishPolicy` / `RealtimeRunsPublishPolicy`,
`lib/stacks/core-realtime.ts`) attached to the publisher's role in its own stack (`lib/utils/realtime.ts`
`grantRealtimePublish`), with `REALTIME_HTTP_DNS` (Core's Event API HTTP host, a stack reference) in the environment:
`jobs` for the projects, settings and scrapers roles (each shared with its assist twin, which publishes when an assist
job ends), `chat` for `voc-chat-stream` (a run's session notice), `runs` for `voc-agent-conductor` (VocProcessingStack;
run / plan status notices) and (8.00.00) `voc-engineering-router` (an engineering run's new message, to its starter, and
a Kiro models listing's end, which `voc-engineering-runtime` hands it by name: the runtime's 4 KB environment takes no
host; `lambda/engineering/bus/notices.py`). Job ends (`shared/job_notices.py`, `{type: 'job', job_id, job_type, status, project_id?}`
to the starter's `/jobs/<sub>`) are published on `jobs` too: in VocApiStack by the four project job Lambdas
(`job_handler`) and `voc-manual-import-processor`; in VocProcessingStack by `voc-research-step`, `voc-category-reprocess`,
`voc-retention` (erase mode), `voc-workspace-export`, `voc-memory-extractor` (page imports) and `voc-briefing` (a settled brief); in
VocIngestionStack by the `s3_import` ingestor (an API-started reprocess run; its manifest's
`infrastructure.ingestor.jobNotices` gives it a dedicated role `IngestorRoleS3Import`, so no other plugin may publish)
and (8.00.00) `voc-design-capture` (a design reference's read, to the `started_by` the settings route names).

Assist twins (`lib/stacks/api-assist-workers.ts`): `voc-projects-assist`,
`voc-settings-assist`, `voc-scrapers-assist` run the SAME code, handler, role and env as their API
Lambda with a 15-minute timeout (async invoke, no retries, max event age 1 h, failure destination).
The API Lambda answers a model-backed route 202 + `job_id` and async-invokes its twin
(`ASSIST_WORKER_FUNCTION`); the handler's first line routes an assist event to
`lambda/shared/assist_jobs.py` `run`. No model call sits on a 29 s REST path except the one-shot
`POST /settings/model/test`. Routes and poll paths: structure.md → Scrapers → "Assist jobs".

Not behind API Gateway (Processing stack), memory + agents: `voc-memory-scanner`
(15 min) → SQS `voc-memory-extract` (+DLQ) → `voc-memory-extractor` (a workspace's sessions and imports
extracted in that workspace while it is active and the session's owner still writes there: docs/memory.md); `voc-memory-retention`
(daily); `voc-agent-heartbeat` (15 min) → Step Functions `voc-agent-run` (24 h max), or, for an engineering agent
(with the engineering agents, on unless `-c engineeringAgents=false`), `voc-engineering-start` by name (its `github_issue`, `new_reviews`,
`threshold` and `schedule` triggers; one run per GitHub issue, `ISSUE_RUN#` in voc-agents). The state
machine is the runtime's own rendered definition (`lambda/agents/state_machine.asl.json`). It runs a
conductor loop, `voc-agent-conductor` (init / advance / fail), dispatching each workflow node to
`voc-agent-nodes`, or to `voc-agent-persona-panel` for `persona_review`. Handlers
are path-style (`memory/extractor/handler.lambda_handler`). The runtime reaches
project, feedback and memory data only by invoking `voc-projects-api` / `voc-metrics-api` /
`voc-memory-api` as the `agent:` principal (names from `lib/utils/function-names.ts`); a finished
run is queued to `voc-memory-extract` as an `agent_run` memory source. With `-c emailFrom` only (8.00.00, G258), a run
that enters `needs_human` is handed by the conductor to `voc-agent-decision-mail` (`agents/decision_mail/handler.py`,
one async invoke, no retry): the people its Home card is for who opted in (`/settings/my-decision-email`), re-checked
in Cognito, get one email per run, at most 10 a day (`ses:SendEmail` pinned by `ses:FromAddress`; aggregates writes
pinned to `AGENTMAIL` and `WS#{one id}#AGENTMAIL`; docs/autonomous-agents.md "Email when a run waits"). The settings API also reads and writes the
`/voc/design/integrations` SSM SecureString (8.00.00; the `voc/design-integrations` secret before; a workspace's tokens: its `_design_tools` credentials parameter) and reads and puts `company-context/*` objects (docs/company-context.md).

Plan mode (docs/assistant-plan-mode.md, docs/autonomous-agents.md → "Plans"): an approved
assistant plan runs on `voc-agent-run` too (input `{run_kind: 'plan', plan_id}`). The conductor's
`plan_decide` / `plan_prepare` / `plan_record` / `plan_fail` walk it; `plan_prepare` re-checks the
approver in Cognito (AdminGetUser/AdminListGroupsForUser) and forwards `admins` only for an
admin-only step; the state machine (≤ 3 in a Map) invokes `voc-plan-step` (Node, built from
`lambda/stream/src/plan-step/handler.ts`), which runs the step as the approver through the domain
APIs (`lambda:InvokeFunction` on exactly `PLAN_STEP_DELEGATES`, `lib/stacks/plan-step-lambda.ts`: projects, metrics,
feedback forms, settings, scrapers, memory, agents, integrations and feedback edit, and since 8.00.00 Radar and engagement for think steps' reads, by name; aggregates GetItem/Query, feedback read for think steps, `cognito-idp:AdminGetUser` on the user pool (8.00.00: the approver's verified email for a think step's `search_feature_requests`, asked at the call, never in the step's event), Bedrock allowlist,
no table writes; bundled like `voc-chat-stream`). Its answers carry `model_calls` and the executed
write's `fingerprint`. Waits read `SOURCE_RUN#…` / `SCRAPER_RUN#…` / jobs rows (the conductor's
aggregates + jobs GetItem). Plans are proposed in the ordinary chat run (`plan_catalogue`,
`plan_lookup`, then the `propose_plan` client tool, whose card is the plan card).

Not behind API Gateway (Processing stack): `voc-category-reprocess` —
`lambda/jobs/category_reprocess/handler.py`, async worker started by
`POST /settings/categories/reprocess` (the settings Lambda holds its name in
`CATEGORY_REPROCESS_FUNCTION` plus an invoke grant). Re-categorises stored
feedback in place, checkpointing and re-invoking itself before its 15-minute
timeout. A job started with `X-Workspace-Id` (`workspace_id` on its
event and row) replays only that workspace's `WS#{ws}#…` reviews, through the
workspace layer, with the workspace's own categories and dimensions. Permissions:
feedback Scan/GetItem/UpdateItem, aggregates GetItem/UpdateItem, raw-bucket read
(`raw/*` and one workspace's `ws/{ws}/raw/*`), PutObject on `silver/*` and one
workspace's `ws/{ws}/silver/*`, KMS, Bedrock, Comprehend, Translate, invoke itself.
Since 8.00.00 (G177) the same worker runs the hourly re-enrich pass (`{mode: 'pending'}` from its EventBridge rule
`voc-pending-enrichment-schedule`, a free scheduled rule, pay per use; `lambda/jobs/category_reprocess/pending.py`,
handler `jobs/category_reprocess/handler.lambda_handler`, the job's package bundled whole): it enriches the reviews
the processor stored `enrichment: 'pending'` on a Bedrock outage, in place (Silver version first, `change_reason`
`enrichment_retry`), with its own grants: voc-aggregates Query and DeleteItem held by `dynamodb:LeadingKeys` to
`ENRICH_PENDING` and one workspace id's `WS#{ws}#ENRICH_PENDING` (the registry, `lambda/shared/enrichment_pending.py`;
its lease row claimed by the table's UpdateItem, deleted at the pass's end by that DeleteItem), and a Query of voc-workspaces' `WORKSPACES` listing only. The
processor puts each pending review's registry row first (PutItem held to the same partitions,
`lib/stacks/processing-roles.ts`), voc-retention deletes it with the review (its one key-scoped aggregates
DeleteItem statement names those partitions too), and a workspace's hard delete sweeps it (family
`enrichment_pending`). docs/processing-pipeline.md.

Not behind API Gateway (Processing stack), built unless `-c workspaceHardDelete=false` (on by default;
off, the request and the resume answer 403
and write nothing, the cancel still works): `voc-workspace-delete` —
`lambda/jobs/workspace_delete/handler.py` (docs/multi-workspace.md "Export and delete"; `lib/stacks/workspace-delete-worker.ts`, whose test pins every statement), async invoke by
name from `POST /me/workspaces/current/delete` and `POST /platform/workspaces/{ws}/delete/resume` (env
`DELETE_FUNCTION` on the workspaces API) with `{workspace_id}` (and `run`, its next generation only, at a hand-over or a resume; the checkpoint stays on the job row).
`POST /platform/workspaces/{ws}/delete/cancel` (during the fence) moves the same row. Its rows, all in voc-workspaces
(`lambda/shared/workspace_deletes.py`): the job `WSDELETE` / `{ws}` (status `waiting` → `running` → `completed` or
`failed`, or `cancelled`; phase, generation, checkpoint, counts, the request's who, when and basis, `counters_rebuild`
after a cancel; kept for good) and the platform's `AUDIT#workspace-deletes` / `{iso}#{random}` (requested, cancelled,
resumed, completed: counts, never a row's content), beside the workspace's own `AUDIT#WS#{ws}`. It claims each
generation on its job row, deletes nothing before the row's `fence_at` (21 minutes after `deleting`; the row's status
and phase, not the event, decide), then runs the registry `SWEEPS` (`sweeps.py`) a page at a time, one tombstone per
item and per memory before its delete (a conditional put of a new key, near 800 a second; throttled writes back off
and retry), a verify pass (8.00.00: every sweep's prefixes and partitions checked empty one by one, what is left
reported per sweep, counts only, on the job row and the `completed` row, `verified`; a key no sweep names is beyond
it), the inventory and the
export `LOCK` last, and the platform's `completed` audit row. 1,024 MB, reserved concurrency 2, no async retry, events
older than 40 minutes dropped, at most 600 generations. Permissions (each delete and data read on keys of one
workspace id's shape): BatchWriteItem only on `WS#{one id}#*` (voc-feedback `WS#{one id}#SOURCE#*`), Query of its
partitions and index partitions, GetItem on `WS#{one id}#*` (its own `SETTINGS#categories` and `#dimensions` rows:
the closed counter families; never the deployment's settings), PutItem only on `AUDIT#tombstone#*` and `AUDIT#workspace-deletes`, DeleteItem of the
control-plane rows (`WS#{one id}`, `USER#*`, `FORM#*`, `PLUGIN#*`, `WORKSPACES`), UpdateItem of `SLUG#*` `deleted_at`
and of its job row; S3 version listing with the `s3:prefix` `ws/{one id}/*`, `DeleteObjectVersion` and
`AbortMultipartUpload` under it, `ListBucketMultipartUploads` bucket-wide (keys and ids only); SSM
`GetParametersByPath` and `DeleteParameters` on the workspace's credentials path, kms:Decrypt via SSM denied; for
its projects Query and BatchWriteItem on `WS#{one id}#PROJECT#*`, `#DOCUMENT_VERSIONS#PROJECT#*`,
`#DCOMMENTS#*` and `#PROJECT_IDS` in voc-projects and on `WS#{one id}#PROJECT#*` in voc-jobs and
voc-participants, and GetItem and DeleteItem on `PROJECT_ID#*` in voc-projects (a claim's key names no workspace: only
the code, which releases a claim only while it names this workspace, of an id from its own registry, keeps it to its
own); for its review links Query and BatchWriteItem on `WS#{one id}#DOCSHARE_IDS`, BatchWriteItem alone
on `#DOCSHARE#*` in voc-projects, and DeleteItem alone on `DOCSHARE#*` (a link's routing row; the deployment's own links share the key, so
only the code, which deletes a route only while it names this workspace, of an id from its own registry, keeps it to
its own); for its people and lists Query (keys only) and BatchWriteItem on `WS#{one id}#PARTICIPANTS`,
`#LIST#*`, `#PERSON#*` and `#EMAIL#*` in voc-participants; for its members' conversations Query (keys
only) and BatchWriteItem on `WS#{one id}#CONVERSANTS` and `#USER#*` in voc-conversations; for its agents and
workflows Query (keys only) and BatchWriteItem on `WS#{one id}#AGENT_REGISTRY`, `#AGENT#*`, `#WORKFLOW#*`
and `#RUN#*` in voc-agents (load: one keys-only Query a page per listed partition, then the registry); its feedback
boards, Radar rows, library, plans and the S3 import bucket's staged files under `ws/{one id}/` by their own sweeps
(the grants by sweep in `lib/utils/workspace-delete-grants.ts`); GetItem and UpdateItem of the migration lock's row
(`MIGRATION#lock`); for its MCP tokens and OAuth grants (8.00.00) a Query of voc-projects' `MCPGTOKEN` held to `pk`,
`sk`, `workspace`, `token_id` and `created_by` (never a `secret_hash`) and DeleteItem there, each row deleted only
while it names this workspace (`jobs/workspace_delete/mcp_tokens.py`; load: one pass of that partition per delete);
KMS; invoke itself; (8.00.00) SendMessage on the processing queue alone (a cancelled delete's
held messages replayed, `lambda/jobs/workspace_delete/held_replay.py`, their `WS#{ws}` / `HELD#…` rows deleted with
the control rows' DeleteItem). No Scan, with one exception: with the engineering agents (on unless
`-c engineeringAgents=false`; every workspace has its own since 8.00.00, `lambda/shared/engineering_scope.py`
`scope_of`), a keys-only Scan of voc-engineering and BatchWriteItem of `WS#{one id}#*` (LeadingKeys binds the write,
not the Scan; the code's prefix filter and per-key check hold it to the deleted workspace's keys), the version deletes
under `ws/{one id}/*` of voc-eng-workspace, and the workspace's own voc-agents families (`CONNECTIONS#{ws}…`,
`ISSUE_RUN#{ws}`, …) and engineering credentials parameters (sweeps `engineering` and `engineering_agents`), for every
deleted workspace.

Not behind API Gateway (Processing stack): `voc-workspace-export` — `lambda/jobs/workspace_export/handler.py`
(docs/multi-workspace.md "Export and delete"; `lib/stacks/workspace-export-worker.ts`), async invoke by
name from `POST /me/workspaces/current/export` (env `EXPORT_FUNCTION` on the workspaces API) with
`{export_id, workspace_id}`; a claim needs a fresh row (generation 0 created, or the last one moved, within the
hour) and an event older than 40 minutes (throttling retries) is dropped (`maxEventAge`: with the 15-minute
timeout it stays inside the lock's hour). A dropped invoke is never silent: a start dropped unrun shows failed,
"The export did not start", past the hour; a hand-over throttled past the event age ends the export failed, "The
export stopped before it finished", once its row is stale (an hour after its last progress, its lock stale too, so
a new start works). Writes one workspace's data as JSONL
per entity, then every current object under `ws/{ws}/` but its exports as `objects/<key without ws/{ws}/>`
(`objects.py`: whole, DEFLATE, or STORE for images, the zip family and gzip; one over 3 GiB, too slow for one
invocation at its kind's measured rate, gone (a 403 checked by a one-key listing) or whose key a zip cannot name is
listed in the manifest instead; checkpointed by the last key; the central directory streamed per generation), plus `manifest.json` into one streaming ZIP64
(`zip_stream.py`) in one S3 multipart upload under
`ws/{ws}/exports/{export_id}/`, claiming each generation on its job row (`WS#{ws}#JOB#export`, one live export per
workspace by its `LOCK`), handing over to itself before its 15-minute timeout, cancelling when the workspace begins
deleting, and ending with a job notice (`workspace_export`) when it writes its outcome. 1,769 MB, reserved
concurrency 10 (free; about five workspaces export at once before throttling; with the delete's 2, the MCP
endpoint's 20 and Lambda's unreserved floor of 100, the account's concurrency quota must be at least 132, 130 with
`-c workspaceHardDelete=false`, docs/deployment.md), no async retry. Permissions: feedback Query of `gsi1-by-date` only, on `WS#{one id}#DATE#*`; aggregates GetItem + Query on
`WS#{one id}#*` and UpdateItem on `WS#{one id}#JOB#export`; voc-memory Query only, on the table for
`WS#{one id}#MEM#company`, `#MEMEVT#*` and `#MEMIMPORT`, and only with `dynamodb:Select` `COUNT` on
`#MEMCURSOR` and on `gsi1-by-memory-status` for `WS#{one id}#MEMSTATUS#personal#*` (`memory.py`: the company memory
exported, events per company memory id, no person's hash or chat session id in any row; personal memories and
cursors are their owners' and only counted); voc-conversations Query only, of `WS#{one id}#CONVERSANTS`
projected to its key alone (`dynamodb:Attributes` `pk` and `sk`, `dynamodb:Select` `SPECIFIC_ATTRIBUTES`; the code asks for `sk`) and, only with
`dynamodb:Select` `COUNT`, of `WS#{one id}#USER#*` (`conversations.py`: the members' conversations are theirs, never
exported; one `Limit` 1 count per owner, so the manifest gives only how many people have any); voc-projects
Query only, of `WS#{one id}#PROJECT_IDS`, `#PROJECT#*`, `#DOCUMENT_VERSIONS#PROJECT#*`, `#DCOMMENTS#*`,
`#DOCSHARE_IDS` and `#DOCSHARE#*`, and voc-jobs and voc-participants Query only, of `WS#{one id}#PROJECT#*` (since 8.00.00 voc-participants also of `WS#{one id}#SETTINGS`, `#PARTICIPANTS`, `#PERSON#*`, `#LIST#*` and `#ASK#*`, never `#EMAIL#*`: `participants.py`; the board, `WS#{one id}#PRIORITIZATION`, under the aggregates read: `prioritization.py`)
(`{one id}` any one workspace id: only the workspace layer holds an export to its own; `projects.py`: the projects
through the registry, no row of a deleted one exported, each entity's listed or classified fields only, never a
review link's id or a reviewer's email digest); voc-agents Query only, of `WS#{one id}#AGENT_REGISTRY`,
`#AGENT#*`, `#RUN#*` (a run's journal), `#WORKFLOW#*`, `#SETTINGS#engineering` and `#SETTINGS#engineering_setup` on
the table (`agents.py`: the agents and workflows through the registry, each row kind's listed fields only; load: one
Query per 100 registry rows and two per agent and per workflow, the workspace's own partitions, read once an export,
none hot), GetItem and Query of `PLAN#*` (7.617.00: every plan's rows, the deployment's and every workspace's, IAM
cannot key them to a workspace; only the code, which reads a plan's rows once its `META` names the export's workspace,
`plans_store.workspace_plan`, holds an export to its own: a D8 boundary held in code, not IAM; since 8.00.00 a
workspace's plans are keyed in its layer, so the same read on `WS#{one id}#PLAN#*`, `PLAN#*` staying for those it
approved before), and with the engineering agents a Query of `CONNECTIONS#{one id}`, `#CI#*`, `ISSUE_RUN#{one id}` and
`ISSUE_TRIAGE#{one id}`; workspaces Query on `WS#{one id}` and
`AUDIT#WS#{one id}` only; raw bucket `s3:PutObject`, `PutObjectTagging`, `GetObject`, `AbortMultipartUpload`,
`ListMultipartUploadParts` under `ws/{one id}/exports/*` only, and `s3:DeleteObject` on its own work objects
(`ws/{one id}/exports/*/work/*`) only; read-only on the workspace's own objects: `s3:ListBucket` with `s3:prefix`
`ws/{one id}/*` and `s3:GetObject` on `ws/{one id}/*` (`lambda/shared/ws_repo.py` `WorkspaceObjects` lists and
reads the event's workspace only, never its exports); KMS; invoke itself; the `jobs` publish policy. No Scan but one (with
the engineering agents, on unless `-c engineeringAgents=false`, for every workspace's export since 8.00.00: a keys-only Scan of voc-engineering (`pk`, `sk`,
`SPECIFIC_ATTRIBUTES`), which IAM can't hold to a partition, held by the code's filter on `WS#{ws}#` and its row check to
the exported workspace's keys, the `default` scope's and other workspaces' keys in its reach too, its rows then read
by BatchGetItem of `WS#{one id}#*` only (the 8.00.00 review), and `s3:ListBucket` of voc-eng-workspace with `s3:prefix` `ws/{one id}/*`), no other delete, no
DynamoDB delete, no SSM or Secrets Manager (credentials are never exported). The raw bucket expires objects tagged
`voc-export=true` after 10 days and denies that tag, and a copy of an export object, outside `ws/{one id}/exports/*`
(`lib/stacks/core-buckets.ts`).

Not behind API Gateway (Processing stack): `voc-retention` —
`lambda/jobs/retention/handler.py`, daily schedule at 04:15 UTC (mode `retention`) + async
invoke from `POST /settings/erasure` (mode `erase`, env `RETENTION_FUNCTION` on
the settings Lambda) + (8.00.00, the review's cdk-iam-06) the Silver rewrite queue `voc-pii-silver-rewrite` (+DLQ,
KMS), the processor's only way to ask it (`sqs:SendMessage` there, no invoke), from which it runs mode
`pii_silver_rewrite` alone (`lambda/jobs/retention/rewrite_queue.py`, `lib/stacks/retention-rewrite-queue.ts`). The ONLY role with a customer-data delete; does nothing
unless a source profile sets `retention_days` or an erasure is requested, each
with a legal basis (`shared/legal_basis.py`; `legal_basis` required on the
route, `retention_legal_basis` on a profile with a period). Every deleted item
first gets a tombstone (`AUDIT#tombstone#{source}` / `{feedback_id}`, no ttl).
Every run of the deployment's scope holds the migration lock (`MIGRATION#lock`, `jobs/retention/migration_hold.py`).
Phases, in order (`handler.py` `_phases`): `voc-feedback` items, `voc-radar` reviews (+ markers), the feedback
boards, the workspace memberships, (an erasure by email without a source) the addresses in every
listed workspace's projects (`lambda/jobs/retention/project_people.py`: link audiences first, then a reviewer's
threads, name fields that are the address, a `META`'s owner and member addresses, persona research notes'
authors de-identified, each change recorded before and after in `AUDIT#tombstone#workspace_projects`; product
documents whose filename or text holds the address listed for review, those it cannot judge listed apart; load: about
4 Queries per project plus 1 per series and 1 per link, at most one GetObject per product document (none for an
image), and per changed row one UpdateItem and two PutItems, across every workspace, once per erasure by email; the
listing one Query per 100 workspaces, and at its end one filtered, strongly consistent Query of it per re-walk pass,
one when nothing moved, plus the walk again of each workspace renamed or created meanwhile:
`lambda/jobs/retention/workspaces.py`; the deployment's job first walks the deployment's own projects
the same way, recorded in `AUDIT#tombstone#deployment_projects`: its links, commented series and projects from its
registries `DOCSHARE_IDS`, `COMMENT_SERIES_IDS` and `PROJECT_IDS` by Query, trusted only once the run's
`registries` phase (`lambda/jobs/retention/registries.py`, first in every run naming no workspace that can delete or replay: the backfill's
marker, then every live project on `gsi1-by-type` looked up in `PROJECT_IDS`, one index Query and one BatchGetItem per
100, keys only) found them complete, else this erasure fails there by name before it deletes anything
(`ReviewRegistriesNotBackfilled`, `ReviewRegistriesIncomplete`; no Scan; the check cannot see an unlisted review link,
an unlisted series or an unlisted deleted project), and its persona library; load: the phase's, one per 100 links
and one per link, one per 100 series and one per thread page of 100, one per
100 projects and about 3 per project, at most one GetObject per product document (its extracted text), the same
writes per changed row; the three registries are single partitions (one hot key each), `PROJECT_IDS`
written once per project create, `DOCSHARE_IDS` once per link create, `COMMENT_SERIES_IDS` read once per new thread
(once per persona review, however many threads it files) and written once per first thread of a series (a
single-partition write), far below a partition's limit), (the same erasures) the participants (`lambda/jobs/retention/participants.py`:
the address, normalised as the guard is, looked up in the deployment's guard and people index and each listed
workspace's, a workspace's own job its own; a workspace's exports closed first; each person found saved first in the
job's partition, `PARTICIPANTS#{guard hash}` (its `ttl` 30 days after its last save; removed by the table's TTL,
usually within a few days after its `ttl`), then erased by `shared/participants_erasure.py` `erase_person` (a person
found gone has a cut erasure's tail finished, `finish_erasure`), a refusal that does not clear within the run or a
guard's index row kept with no guard back left saved and counted (`participants_complete` false; a
malformed guard, index or saved row skipped and counted, `participant_guards_malformed`, too), any other error
failing the job; without voc-workspaces the deployment's job reads its own scope only and says
`participants_walked: false`; load: three reads per listed workspace (the guard's GetItem, one people-index Query, at
most 10 pages, the GetItem of its saved row), two for the deployment, the listing walked again (one Query per 100
workspaces plus its re-walk), one UpdateItem per page that finds anyone and one or two per person erased, the
participant erasure's own reads and writes per person, and one GetItem of the job's saved row at the end), (with the engineering agents, on unless `-c engineeringAgents=false`; the deployment's job in its own scopes and then every listed workspace's, a workspace's own job in its own scope alone, `lambda/jobs/retention/engineering_scopes.py`) the engineering agents' memory
(`lambda/jobs/retention/agent_memory.py`: the address resolved to its account's `sub` in the user pool, a verified
email only; the subs saved first in the job's partition, `AGENT_MEMORY#{address hash}`, 30-day `ttl`; each erased by
`lambda/engineering/agent_memory/erasure.py` `erase_person_rows`; load: one `AdminGetUser` by the address (two on a
case-sensitive user pool, the second lower-cased), once per erasure job, one GetItem and one UpdateItem of the saved
row, then per person the erasure's own: a strongly
consistent Query of their whole partition and of each partition their `REF#` rows name, two PutItems, one write per
row naming them elsewhere, one DeleteItem per row of theirs; their partition is unbounded across connections (about
12,500 rows per connection at the store's caps), so since 8.00.00 one step does one page of it (the count, at most
1,000 keys; or at most 100 rows de-identified or deleted) and the cursor carries where the next resumes,
`engineering/agent_memory/erasure.py` `erase_person_page`), the
whole-source raw sweep, then (an erasure only) the
exports of every workspace whose item it deleted, membership it de-identified or project row it changed, a derived
copy (`lambda/jobs/retention/exports.py`:
the export lock taken, its export jobs marked `erased`, its open uploads aborted, every version under
`ws/{ws}/exports/` deleted, swept twice, the lock freed), then lineage (the deployment's artifacts in `voc-projects`
citing an erased id lose it and get `erased_evidence`; its projects through their registry,
`PROJECT_IDS`, and its persona library, each project's partition by filtered Query pages of 100: one Query per 100
projects, one Query per 100 rows of each project and, a page, one BatchGetItem per 100 keys of its distinct ids
times the run's sources (and the sources owed beside its own, up to 1,000 more: a replay of many owed sources
reads that many more keys a page); no Scan, and only
once the run's `registries` phase found the registries complete: otherwise the run, which deleted as usual, owes the
pass in one row (`JOB#retention` / `LINEAGE_OWED`: the sources owed, the latest 50 runs; a GetItem and a conditional
PutItem), and the next run with complete registries replays it beside its own sources, deleting anything or not, and
clears the row on the version it read; a run whose owed row could not be written still says `lineage_owed`, its reason
that no later run makes the marks; a run that owes prints `RetentionLineageOwed`, every failure the handler sees
`RetentionRunFailed`, which alerting's `retention-runs` alarm sums with the worker's own Lambda `Errors` and
`AsyncEventsDropped` (8.00.00: a timeout, an out-of-memory, a killed invocation or a dropped hand-over prints nothing of
its own; such an invocation or event also leaves a record in its on-failure queue `voc-retention-failures`, kept one
hour, counted on the logs page and never shown: an erasure's event carries the erased value; `lib/stacks/retention-invoke.ts`); the marker is read again at each invocation's
start), then (with the engineering agents, on unless `-c engineeringAgents=false`; every erasure, and a retention window once it deleted an item
a walked scope's runs may cite; the deployment's job in its own scopes and then every other workspace's, a workspace's own job
in its own scope alone, `lambda/jobs/retention/engineering_scopes.py`) `engineering_lineage`
(`lambda/jobs/retention/engineering_lineage.py`: an erased review's id removed from an engineering run's `META`
`feedback.ids` and from an `ISSUE_RUN#` claim's `feedback_id`, each marked; load: an erasure reads the retention
audit's sources once per job (the Query of `AUDIT#retention`, one row per run, its pages limited to 1 MB of whole
rows; the sources then carried in the cursor), then, in each scope walked (`default` or a workspace id), one Query per 100 claims of its
one `ISSUE_RUN#<scope>` partition (every issue that ever started a run there: a whole-partition read,
bounded by the claims), one Query per 100 rows of each month's runs list since 2026-11 (one partition a month) and
one Query per listed run for its `META` (a hot row of the run's board and router, read once and updated only where
an erased id is cited, conditionally, read again and tried again at most 3 times), one BatchGetItem per 100 keys of
ids times sources, one UpdateItem per marked row), then `workspace_lineage` (each workspace whose item it deleted, up to 500, or every listed workspace once it
de-identified a board request or passed 500, the listing walked as for the addresses: its projects through its
registry and its persona library, by Query, a
review's tombstones its own, a board request's the deployment's, writes through `ws_table`; since 8.00.00 (G81) the
exports' workspace list is rows of the run's own job partition, `RUNLIST#{run_id}#exports#{ws}` with a 30-day `ttl`
(`lambda/jobs/retention/run_lists.py`: one conditional PutItem per workspace and run, one strongly consistent Query
per 100 while the phase clears them), so a hand-over carries only its flags and cursors, whatever the deployment's
workspace count; every list it still carries is capped, the participants phase's cursor at 500 people to erase and
500 refused, so a payload with every one full stays near 200 KB, under the 256 KB limit). A workspace's exports are already closed
(the lock taken, every export marked `erased`, so no link is signed) when the run first meets the workspace, before
its item goes, its membership or a project row changes, and closed again at each hand-over (the lock renewed, any
export that slipped in marked; since 8.00.00 at most 200 workspaces a hand-over, rotating, so every lock stays fresh
while at most 800 are pending, and past that the exports phase closes a stale one again before it sweeps); a job that names one workspace closes them at its start (so it deletes them even
when it matches nothing) and walks the items, (by email) its projects' addresses and its participants, the exports and its projects'
lineage only. The deployment's runs (an erasure, the retention window) log each step inside one
workspace as that workspace's (`workspaces.py` `inside`, the shared logger's `workspace_id`: no extra call). Whole-file uploads (`raw/csv_upload/*`,
`raw/json_upload/*`) are deleted only by a whole-source erasure of their source,
else listed as `files_needing_review`. A whole-source erasure (`field: 'source'`) scans by
`source_platform`, then sweeps `raw/{source}/` (every version), writing progress
to the job row. Permissions (the voc-projects, product-document and participants' read grants below,
reads and updates that delete nothing, are in the walks' own managed policy, `RetentionWalksPolicy`, so the inline
policy that keeps every delete and audit put stays under its size quota): feedback Get/Query/Scan/DeleteItem (the table only),
aggregates Get/Put/Update/Query + BatchGet (jobs, `AUDIT#retention`, tombstones one PutItem each; no BatchWrite, which would allow deletes),
radar Scan/DeleteItem + the `SETTINGS#radar` version bump, projects: no Scan, Query of `gsi1-by-type`'s `TYPE#PROJECT` for `pk`, `sk`, `gsi1pk` and `gsi1sk` only
(`SPECIFIC_ATTRIBUTES` required) and BatchGetItem of `PROJECT_IDS` for `pk` and `sk` only (the registries check), and UpdateItem in two statements
(`dynamodb:Attributes`): the lineage marks' id lists and `erased_evidence` on the deployment's and one workspace id's
`PROJECT#*` only (8.00.00, Q6: and a saved revision's `content` and `erased_evidence` on the deployment's and one
workspace id's `DOCUMENT_VERSIONS#PROJECT#*`, whose Query the walks join; Q7: and a persona's `quotes` on `PROJECT#*`,
and a persona revision's `persona` in the version partitions), and the de-identification's attributes on the deployment's
and one workspace id's `PROJECT#*`, `DCOMMENTS#*` and `DOCSHARE#*` only; and
Query of one workspace id's `PROJECT_IDS`, `PROJECT#*`, `DCOMMENTS#*`, `DOCSHARE_IDS` and `DOCSHARE#*` partitions,
of the deployment's `PROJECT#*`, `DCOMMENTS#*`, `DOCSHARE#*`, `PROJECT_IDS`, `DOCSHARE_IDS` and
`COMMENT_SERIES_IDS` (of the attributes its reads project only, `dynamodb:Select` `SPECIFIC_ATTRIBUTES` required; no other index),
GetObject of `ws/{one id}/projects/*/product_docs/raw/*.md`, `ws/{one id}/projects/*/product_docs/raw/*.txt`,
`ws/{one id}/projects/*/product_docs/extracted/*` and `projects/*/product_docs/extracted/*` only,
workspaces Scan + UpdateItem
pinned to `WS#*` and the attributes `email` and `name` (an erasure by email without a source
de-identifies the person's `MEMBER#` rows, `lambda/jobs/retention/members.py`), GetItem of a `META`'s status and
Query of the `WORKSPACES` listing only, participants: the participant erasure's
statements (`PARTICIPANT_ACCESS`), each pinned by `dynamodb:LeadingKeys` to the deployment's and one workspace id's
partitions it names (the pattern matches any one workspace id; only the code holds a job to its own: GetItem, Query
and ConditionCheckItem of `EMAIL#*`, `PERSON#*`; the people index `gsi1`'s Query of `PEOPLE` and
`WS#{one id}#PEOPLE`, of `pk`, `gsi1pk`, `gsi1sk` only, `SPECIFIC_ATTRIBUTES` required; GetItem of
`AUDIT#tombstone#participant` (the workspace layer's tombstone put asks for a taken key's row); PutItem `AUDIT#tombstone#participant` and `AUDIT#delete` only, its audit-row guard held to
those two; UpdateItem of `list_ids`, `member_count`, `response_token_hash` and `error` on `PERSON#*`, `LIST#*` and the
deployment's `ASK#*`; DeleteItem `EMAIL#*`, `PERSON#*`, `LIST#*` and a workspace's `PARTICIPANTS`; BatchWriteItem the
deployment's `TOKEN#*` and both scopes' `PROJECT#*` and `PERSON#*`, which IAM would let put there too: the code sends
deletes only), (with the engineering agents only, on unless `-c engineeringAgents=false`; the reads and updates in a customer-managed
policy of their own, `RetentionEngineeringPolicy`, attached to this role alone; each partition below under every scope the
erasure names, `<scope>` = `default` and any one workspace id, `lib/utils/migration-default.ts` `erasureScopesOf`) voc-agents
Query and UpdateItem of `ISSUE_RUN#<scope>`, of `pk`, `sk`, `feedback_id`, `engineering_run_id`, `erased_evidence` only;
voc-engineering Query of `WS#<scope>#RUNLIST#*` and `WS#<scope>#RUN#*` and UpdateItem of `WS#<scope>#RUN#*`, of `pk`,
`sk`, `feedback`, `erased_evidence` only (`SPECIFIC_ATTRIBUTES`, no returned values), Query of `WS#<scope>#AMEM#*` and
UpdateItem there of `author`, `prov_person`, `approved_by`, `by` only, `cognito-idp:AdminGetUser` on the user pool; (in
the role's own policy) PutItem of `AUDIT#tombstone#agent_memory_person` and `AUDIT#delete`, PutItem of
`WS#<scope>#AMEM#*` of a confirmation row's attributes only, DeleteItem of `WS#<scope>#AMEM#*`; voc-engineering under
the audit-row guard;
(every build) the boards' reads and update, the memberships' Scan, update and listing Query, the
participants' update and a keys-only Query of a workspace's `gsi1-by-date` and `gsi4-by-feedback-id` partitions
(`WS#{one id}#DATE#*`, `WS#{one id}#FEEDBACK#*`: a workspace's erasure finds its items there), none a delete or a
put, in a customer-managed policy of their own, `RetentionReadsPolicy`, attached to this role alone, so the role's
inline policy stays under its 10,240-character quota with the engineering agents'
puts and delete too; the bundle carries `engineering/__init__.py`, `engineering/rows.py` and
`engineering/agent_memory/{__init__,erasure}.py` of that tree, raw bucket
`s3:DeleteObject`/`DeleteObjectVersion` on `raw/*`, `silver/*` and (an erasure by email and a
retention window reach a workspace's items, tombstoned `AUDIT#tombstone#{source}` / `{ws}#{feedback_id}`) each
workspace's `ws/{ws}/raw/*` and `ws/{ws}/silver/*` and `ws/{ws}/exports/*` (one workspace id per
pattern), `ListBucketVersions` on those prefixes, `AbortMultipartUpload` and `ListBucketMultipartUploads` for its
exports, and an explicit Deny of any delete under `ws/{ws}/raw/s3_import/*` (`DenyWorkspaceImportOriginalDeletes`,
`lib/stacks/retention-worker.ts`: import originals are listed for review), KMS,
invoke itself; (8.00.00, G113) the layout backfills (`lambda/jobs/retention/layout_backfills.py`, started by every
daily window while a mark is missing, in their own invocation: the counters' `ws_counter` through the keys-only Scan
of voc-aggregates it holds, the plans' registry by a Scan of voc-agents for `pk`, `sk`, `workspace_id` and the index
keys alone, in its migration policy, and a create-only PutItem there held to `WS#{one id}#AGENT_REGISTRY` and
`PLAN#registry_backfill`, its marks, `lib/stacks/retention-layout-backfills.ts`; until they are written a
workspace's export and hard delete refuse by name); an erasure job's end notice to its starter (VocCoreStack's `jobs` publish managed policy,
`appsync:EventPublish` on `jobs` only; docs/realtime.md). Ingestion-side Lambdas (plugins, webhooks, manual import,
feedback forms, data explorer) apply the source policy before archive/SQS and
hold `comprehend:DetectPiiEntities` (docs/source-policies.md).

Not behind API Gateway (Processing stack), the scheduled rollups and the trials (EventBridge rules, pay per use, no
reserved concurrency, no Bedrock; each role pinned statement by statement by its `*.test.ts`):

| Lambda | Handler | Schedule | Permissions |
|--------|---------|----------|-------------|
| `voc-cost-rollup` | `lambda/jobs/cost_rollup/handler.py` (`lib/stacks/cost-rollup-worker.ts`) | 02:15 UTC: yesterday and the day before from the `bedrock_usage` log lines; an async invoke `{"days": [...]}` backfills up to 29 days | Logs Insights on the deployment's `voc-*` Lambda log groups; voc-aggregates PutItem only, on `WS#{one id}#COST`, `DEPLOYMENT#COST`, `UNATTRIBUTED#COST`, and (8.00.00) GetItem on `WS#{one id}#COST` and `DEPLOYMENT#COST` (a no-longer-active workspace's own row of the day; the freeze's days left, `DAYS_LEFT`); voc-workspaces a `META`'s status and the migration's freeze row; KMS. `GET /platform/costs` reads the rows (docs/multi-workspace.md → Cost per workspace) |
| `voc-adoption-rollup` | `lambda/jobs/adoption_rollup/handler.py` (`lib/stacks/adoption-rollup-worker.ts`) | 03:05 UTC: the last 24 months, for the deployment and every active workspace; an invocation past its deadline hands the remaining scopes over to a new one (8.00.00) | Queries only, each held to its partitions and projected attributes: the `WORKSPACES` listing, the project registries and partitions (`PROJECT#*`, `WS#{one id}#PROJECT#*`), a count of assistant conversations, the agents listing; two GetItems of the migration's freeze and mark rows; voc-aggregates PutItem only, on `ADOPTION#ROLLUP` and `WS#{one id}#ADOPTION#ROLLUP`; lambda:InvokeFunction on itself only; no feedback; KMS (docs/leadership-view.md) |
| `voc-trial-expiry` | `lambda/jobs/trial_expiry/handler.py` (`lib/stacks/trial-expiry.ts`) | Hourly: pauses each due trial (its plugins disabled, its live forms off, audited) | voc-workspaces Query of `WORKSPACES`, GetItem on `WS#*`, `PLUGIN#*`, `AUDIT#WS#*`, UpdateItem of `trial` alone, PutItem of `AUDIT#WS#*`, ConditionCheckItem on `WS#*`, DeleteItem on `PLUGIN#*` only (a plugin's disable); voc-aggregates Query and UpdateItem of `WS#{one id}#FEEDBACK_FORM` (`enabled` and its bookkeeping); KMS; nothing else deleted (docs/multi-workspace.md → Trial workspaces) |

The engineering agents (on unless `-c engineeringAgents=false`; docs/autonomous-engineering.md) add their own
Lambdas to VocProcessingStack (`lib/stacks/processing-engineering.ts`): the connector broker, the bus and inbox
router, `voc-engineering-board` (the board API), the report builder, the runtime, its supervisor, delivery, reactions
and cache functions, `voc-engineering-start`, `voc-engineering-app-tokens` (GitHub App keys), the cross-run Learn
(`-c engineeringCrossRunLearn`, `weekly` by default, `lib/stacks/engineering-cross-run.ts`), the Fable retention and price custom resources (`voc-fable-retention`, `voc-fable-price`;
`-c engineeringFableRetention`, on by default, `false` keeps the retention to reads) and, with the `github_issues` plugin,
`voc-engineering-issues-config`; each has a role of its own, pinned by its test.

**Benefits:**
- Each role stays under IAM's policy size quotas (10,240 characters inline, 6,144 per managed policy)
- Faster cold starts (smaller deployment packages)
- Independent scaling per endpoint type
- Easier to reason about permissions

### Code Style

```python
from aws_lambda_powertools import Logger, Tracer, Metrics

logger = Logger()
tracer = Tracer()
metrics = Metrics()

@logger.inject_lambda_context
@tracer.capture_lambda_handler
@metrics.log_metrics(capture_cold_start_metric=True)
def lambda_handler(event, context):
    pass
```

## Frontend (React)

### Stack

| Tool | Version | Purpose |
|------|---------|---------|
| React | ^19.3.1 | UI framework |
| Vite | ^8.4.5 | Build tool |
| Tailwind CSS | ^4.3.5 | Styling |
| Zustand | ^5.1.1 | State management (persisted) |
| TanStack Query | ^5.108.9 | Data fetching/caching |
| React Router | ^7.18.8 | Routing (react-router-dom) |
| Recharts | ^3.11.3 | Charts (Line, Bar, Pie) |
| Lucide React | ^1.96.0 | Icons |
| date-fns | ^4.4.0 | Date formatting |
| clsx | ^2.1.1 | Conditional classes |
| react-markdown | ^10.1.0 | Markdown rendering |
| remark-gfm | ^4.0.1 | GitHub Flavored Markdown |
| aws-amplify | ^6.22.3 | Cognito sign-in for the app user pool (`aws-amplify/auth`); the board pool uses plain Cognito calls (`services/boardAuth.ts`, `services/boardSession.ts`) |
| Zod | 4.6.7 | Runtime validation (frontend) |
| TypeScript | 6.0.3 | Type safety |
| Vitest | 5.1.2 | Testing framework (frontend) |

### Pages

The main pages (a selection: `frontend/src/pages/` has 31 page folders; the router is `src/routes.tsx`):

| Page | Route | Features |
|------|-------|----------|
| Login | `/login` | Cognito authentication |
| Home | `/` | Morning brief |
| Dashboard | `/dashboard` | Charts, metrics, social feed, urgent issues |
| Feedback Detail | `/feedback/:id` | Single item with similar feedback |
| Categories | `/categories` | Category breakdown, feedback list (All/search/urgent), filters |
| Problem Analysis | `/problems` | Problem analysis dashboard |
| Prioritization | `/prioritization` | Issue prioritization |
| AI Chat | `/chat` | Full-width view of the unified AI assistant: conversation sidebar (open conversations, which can run at the same time, plus saved history) beside the chat; also a floating bubble on every protected page |
| Projects | `/projects` | Research projects list |
| Project Detail | `/projects/:id` | Personas, PRDs, PR/FAQs (the AI assistant is page-aware here) |
| Data Explorer | `/data-explorer` | S3 raw data and DynamoDB browser |
| Data sources (code: `pages/Scrapers`) | `/scrapers` | Every feedback source: web scrapers, app/review pages, imports; CSS/JSON-LD selectors behind Advanced |
| Feedback Forms | `/feedback-forms` | Embeddable form management |
| Library | `/library` | The Documents Library: uploaded files, their extracted text, tags (docs/documents-library.md) |
| Leadership | `/leadership` | The leadership view: method use, decisions, cycle times and an estimate of the time saved (docs/leadership-view.md) |
| Agents | `/agents` (tabs `/agents/runs`, `/agents/spend`, `/agents/workflows`, `/agents/connections`) | Agents, automations, the engineering agents' runs and Spend (docs/autonomous-agents.md, docs/autonomous-engineering.md) |
| Settings | `/admin` (`/settings` redirects) | Software settings (admins) in eight tabs: General, Sources, Taxonomy, Privacy & access, AI models, Workspaces, Engineering agents, System, each section at its own path (`/admin/<tab>/<section>`, a card at `#<card>`; `/admin/system/version`: build version/commit/time + CHANGELOG; `pages/Settings/adminTabs.ts`, `adminPaths.ts`); older addresses (`/admin/<tab>#<section>`, `/admin/people/…`, …) lead to their new path, and `/settings/…` to `/admin/…`. Workspaces → All workspaces (`/admin/workspaces/all`) is the platform console and Workspaces → Costs (`/admin/workspaces/costs`) the cost per workspace, both for platform admins only, beside the deployment's default brand (`/admin/workspaces/deployment-brand`, a request without `X-Workspace-Id`, `fetchApi(…, 'deployment')`). Personal preferences live on `/account` (docs/account-vs-admin.md) |
| Members | `/members` (inside a workspace: `/workspace/{slug}/members`) | The current workspace's members: everyone reads; workspace admins add by email, change roles, remove; any member leaves (docs/multi-workspace.md). "Page not found" outside a workspace |
| Workspace settings (code: `pages/WorkspaceSettings`) | `/workspace-settings` (inside a workspace: `/workspace/{slug}/workspace-settings`) | The current workspace's brand (its admins save it, also outside `admins`; everyone else reads) and the plugins the deployment offers with whether the workspace enabled each (its admins get Enable and Disable; an enabled plugin runs in the workspace on its schedule and through Run now, docs/multi-workspace.md). "Page not found" outside a workspace |

Note: Each page is organized in its own folder under `frontend/src/pages/` with an index.tsx entry point.

Workspaces (docs/multi-workspace.md): inside a workspace every route above lives under `/workspace/{slug}/`
(the router's `basename`, read once at load by `src/workspace/workspacePath.ts`), so links stay written as
`/dashboard`; code that reads `window.location.pathname` compares `appPathname()` instead, and a plain `href` or a
copied link uses `pageHref()`. The signed-in routes pass through `WorkspaceGate` (picker, first run, not-found, or the
app; with no workspace the app runs deployment-wide, unless the deployment keeps its projects in workspaces only,
`src/workspace/workspacesRequired.ts`); the public routes do not. The header's workspace menu opens
`/members` and `/workspace-settings`, and a platform admin's Enter in the platform console records the workspace for the gate
(`src/workspace/platformEntry.ts`), which opens a workspace outside the caller's list only once
`GET /me/workspaces/current` answers it.

### Code Style

```typescript
import { useQuery } from '@tanstack/react-query'
import { api, getDaysFromRange } from '../api/client'
import { useConfigStore } from '../store/configStore'
import { useAuthStore } from '../store/authStore'
import type { FeedbackItem } from '../api/client'

export default function Dashboard() {
  const { timeRange, customDateRange, config } = useConfigStore()
  const { isAuthenticated } = useAuthStore()
  const days = getDaysFromRange(timeRange, customDateRange)

  const { data, isLoading } = useQuery({
    queryKey: ['summary', days],
    queryFn: () => api.getSummary(days),
    enabled: isAuthenticated && !!config.apiEndpoint,
  })
  
  if (!isAuthenticated) return <Navigate to="/login" />
  if (isLoading) return <Loading />
  
  return <div className="space-y-6">...</div>
}
```

## Common Commands

```bash
# CDK Infrastructure
cd voc-datalake
npm install && npm run build
npm run deploy   # cdk deploy --all, then scripts/refresh-api-stage.sh (a bare `npx cdk deploy --all` must be followed by it)
# Region: a new deployment goes to us-east-1; an existing one stays where its VocCoreStack is; -c region=<r> confirms
# another, equal to the credentials' region (lib/utils/deploy-region.ts, docs/deployment.md → Region).
# workspacesNative is detected (lib/utils/workspaces-native-detect.ts): a -c wins; else the deployed SSM record saying
# true turns it on; else a new deployment is on and an existing one stays off, with a note in the deploy output.
# Nothing migrates an existing deployment automatically (docs/deployment.md → workspacesNative).
# The engineering agents, voice personas (in VOICE_REGIONS) and workspace hard delete deploy by default;
# -c engineeringAgents=false, -c voicePersonas=false and -c workspaceHardDelete=false leave them out.

# Lambda Layers (build with Docker for ARM64)
./scripts/build-layers.sh

# Frontend
cd frontend
npm install
npm run dev    # Dev server at localhost:5173
npm run mock   # Mock API at localhost:3001

# Configuration Generation
npm run generate:config   # Generate plugin manifests + menu config
npm run generate:manifests  # Generate plugin manifests only
npm run generate:menu       # Generate menu config only
```

### Mock-only local dev notes

- Without Cognito configured, DEV builds treat the session as an admin
  (mirrors the ProtectedRoute/AdminRoute bypass; production fails closed) —
  Settings, Users tab, and the AI Models card are all reachable locally.
- The mock serves stateful fixtures for the full app surface, including
  project detail (`/projects/proj_1`), the Product tab (context, docs upload,
  report jobs), user admin, scrapers, and feedback forms.
  Several fixtures are deliberately sparse (legacy-shaped records) so the
  Zod boundary normalizers stay exercised in dev — don't "fix" them to be
  complete.
- Wire-shape rule: components never trust runtime data to match declared
  types. Every list/query boundary normalizes through a lenient Zod schema
  (`formSchema.ts`, `scrapersSchema.ts`, `categoriesSchema.ts` are the
  precedents), and crash-prone render sites carry belt-and-braces guards.
  Route-level errors are contained by `RouteErrorBoundary` (one bad page
  never blanks the app).
- **Every frontend API call must be mocked (gated).** When a feature adds or
  changes a `fetchApi(...)` call (or a raw `` fetch(`${getBaseUrl()}…`) `` of a
  public route), in the same change:
  1. Mock the route in the dev mock with the real handler's wire shape
     (envelope, field names, error statuses), stateful for the process
     lifetime. Small additions go in `mock-server.js`. A new domain gets its
     own `frontend/mock-<domain>.js`, wired in `handleDomainModules`. Domain
     modules claim only their own routes and get shared fixtures through
     `shared`; they never import back from `mock-server.js`. Unlike
     `mock-server.js`, `mock-*.js` files are linted.
  2. Add the call site to `frontend/mock-coverage.json` with a concrete probe
     (real fixture ids, a minimal valid body).
  3. Run `npm run check:mock`. It is a `validate.sh` step and part of
     `npm run check`. It fails when a call site has no entry, an entry is
     stale, or a probe gets the mock's generic `{"error":"Not found"}`, a 405
     or a 5xx.
  Then open the page against the mock (`npm run dev`) and make sure it shows
  data, not an empty state.

## Secrets Manager Structure

The deployment's shared secret (a workspace's credentials are SSM parameters instead, above):

```json
{
  "webscraper_configs": "[]"
}
```

## Security & Cost Best Practices

- **Authentication**: Cognito User Pool with `admins`/`users` groups and `platform-admins`; inside a workspace the
  caller's role there (`viewer`, `editor`, `admin`) decides, read by `lambda/shared/workspace.py`
- **Workspace isolation** (docs/multi-workspace.md): a request names its workspace in `X-Workspace-Id`; the API
  resolves it with `resolve_workspace` (the caller's membership, or a platform admin's audited entry) before it reads
  or writes, and answers the same 404 for another workspace as for one that does not exist. Data keys go through
  the workspace layer (`lambda/shared/ws_repo.py`): `WS#{ws}#…` in DynamoDB, `ws/{ws}/…` in S3, and IAM grants name
  one workspace id per pattern (`WS#<one id>#…`)
- **API Protection**: per-method API Gateway throttling (`lib/stacks/api-gateway.ts`); no WAF by default (a fixed monthly cost); opt in with `-c enableWaf=true` (`lib/utils/waf.ts`, also on with `-c performanceTier=true`), recommended for production. IAM: no CDK grant wildcards (`lib/utils/exact-grants.ts`), per-function log grants (`lib/utils/lambda-log-grants.ts`), Claude grants in AWS's cross-Region shape (`lib/utils/claude-model-grant.ts`); exact DynamoDB writes per role,
  a delete only where the code deletes, operational deletes pinned by `dynamodb:LeadingKeys`
  (`lib/utils/table-write-grants.ts`, inventory `lib/customer-data-deletes.test.ts`); an explicit Deny on `AUDIT#*`
  rows for every writer but the named ones (`AUDIT_WRITERS` in `lib/utils/audit-row-guard.ts`); workspace deleters remove every S3 version
  on their own prefixes (`lib/utils/workspace-object-deletes.ts`); the processor and the aggregator have a role each
  (`lib/stacks/processing-roles.ts`); Cognito Plus is opt-in (`-c cognitoPlus=true`, `lib/utils/cognito-plus.ts`)
- **Encryption**: TLS in transit; at rest, the deployment's ONE customer-managed key (VocCoreStack `VocKmsKey`) for the
  customer data stores (DynamoDB tables, the raw, import and engineering buckets, SQS, SNS, SSM SecureStrings). No
  other key is created. CloudWatch Logs log groups and the ECR repositories keep AWS-managed encryption by the owner's
  decision (2026-12-28): no customer-managed key where it is not strictly needed (checkov CKV_AWS_158 / CKV_AWS_136
  are by design)
- **IAM**: Least-privilege per Lambda
- **Secrets**: Never hardcode; the deployment's in Secrets Manager, a workspace's in its SSM SecureString parameters
- **DynamoDB**: On-demand billing, TTL for old data
- **S3**: Raw data archival, partitioned for cost-effective querying
- **Lambda**: ARM64 (Graviton), right-size memory, reserved concurrency
- **Bedrock**: resolve models via `shared/model_config.py` (never hardcode ids); batch when possible
- **Caching** (docs/caching.md): reads key on version counters (`shared/data_version.py`) bumped once per
  write batch; warm-container memo on metrics/Radar GETs; ETag/304 on API GETs, `no-store` for per-user
  live state (`http_cache.NO_STORE_PATTERNS`); SPA per-family query defaults (`api/queryPolicies.ts`) and
  `invalidateFeedbackData` after writes that move feedback
