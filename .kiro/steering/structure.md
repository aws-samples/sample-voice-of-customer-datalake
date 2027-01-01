# VoC Data Lake - Project Structure

## Repository Layout

```
voice-of-customer-datalake/       # Root repository
├── docs/                         # Documentation (one file per topic; README links every one)
│   ├── deployment.md             # Deployment guide
│   ├── …                         # agents, memory, mcp, categories, dimensions, plugins, pipeline, …
│   └── images/                   # README architecture diagram (architecture.drawio + PNG) and screenshots
├── scripts/                      # Repo-wide tooling
│   ├── validate.sh               # Every quality gate, in lanes (CI's quality-gates workflow runs one job per lane); validate-affected.sh = changed paths only
│   ├── pr-checks/                # The "PR description" check (check-pr-body.mjs: the `## Tenets` line, tenets.mjs, the CHANGELOG)
│   ├── check-version.mjs         # CHANGELOG ↔ package.json version check
│   ├── ai-review/                # Local AI reviews in validate.sh (tenets, whole change) via kiro-cli or claude
│   ├── dev-with-mock.mjs         # `npm run dev`: mock API + Vite
│   ├── dev-npm.mjs               # how dev-with-mock starts npm (npm's CLI under `npm run`: no shell on Windows)
│   ├── codeql*.{sh,mjs,yml}, gitleaks-tree.sh, knip-production.mjs, quality-baseline.sh
│   ├── audit/                    # The code-audit detectors (dead code, renamed clones, re-implemented helpers, doc_contract.py; docs/code-audit.md)
│   ├── mutation-*                # Per-module mutation programme (planner, rounds, done lists, brief)
│   └── git-hooks/                # pre-push (optional Kiro CLI AI review) and pre-commit (the review gate's record); install: CONTRIBUTING.md
├── eslint-rules/                 # Shared ESLint gate rules (human-owned)
├── tools/kiro-acp-bridge/        # Browser → local kiro-cli bridge (docs/kiro-acp-browser-bridge.md)
├── tools/ai-review-ci/           # The AWS role the pull request AI review uses (development tooling, deployed on its own)
├── package.json                  # Root scripts (shortcuts)
└── voc-datalake/                 # Main CDK project
    ├── bin/
    │   └── voc-datalake.ts           # CDK app entry point - defines all stacks
    ├── lib/stacks/                   # CDK stack definitions (TypeScript) - 5 stacks (VocWebSearchStack, VocCoreStack, VocIngestionStack, VocProcessingStack, VocApiStack) and the builders they compose
    │   ├── api-stack.ts              # VocApiStack: composes the api-*.ts builders, webhooks, frontend deploy, outputs
    │   ├── api-*.ts                  # Its builders (resources created ON the stack, logical ids unchanged): api-context, api-data-lambdas, api-engagement-lambdas, api-projects-lambda, api-fixture-provider, api-job-lambdas, api-document-workflow, api-assistant-lambdas, api-gateway (stage, throttles, CORS, authorizer), api-routes, api-mcp, api-mcp-oauth, api-workspaces-lambda (the workspaces API), api-workspace-export, api-workspace-delete, api-voice-sessions, api-engineering-*
    │   ├── api-core-policies.ts      # VocApiStack roles' customer-managed policies made in VocCoreStack's scope (the Agents and workspaces APIs' engineering policies), attached from the role's side
    │   ├── web-search-stack.ts       # VocWebSearchStack (always us-east-1): the web-search gateway, the opt-in Anthropic use-case form and the opt-in CloudFront web ACL
    │   ├── bedrock-access-stack.ts   # Constructs, not a stack: the Anthropic use-case form (in VocWebSearchStack) and the Bedrock model agreements (in VocCoreStack, the app region)
    │   ├── core-stack.ts             # Core infrastructure (DynamoDB, KMS, the model agreements, product-doc extractor; composes core-buckets/core-cdn/core-auth/core-board-auth/core-realtime)
    │   ├── core-buckets.ts           # S3 buckets (versioned + bounded lifecycle; WORKSPACE_ID_PATTERN for the `ws/{ws}/` grants)
    │   ├── core-cdn.ts               # CloudFront; core-cdn-signing.ts: URL-signing key pair + design tokens (SSM SecureStrings, 8.00.00)
    │   ├── core-auth.ts              # Cognito user pool (groups admins, users, platform-admins), admin bootstrap, model pin; the identity pool (no role since 8.00.00, kept only for its export until the next release)
    │   ├── core-board-auth.ts        # The feedback boards' and review links' own user pool
    │   ├── core-realtime.ts          # AppSync Events API (push notices), its logs, one publish managed policy per namespace (docs/realtime.md)
    │   ├── ingestion-stack.ts        # Plugin Lambdas, EventBridge schedules, SQS, Secrets
    │   ├── processing-stack-consolidated.ts # Processing + Research (Bedrock, Step Functions)
    │   ├── processing-research-workflow.ts  # Research state machine
    │   ├── processing-engineering.ts # The engineering agents' part of VocProcessingStack (broker, bus, board API, runtime; engineering-*.ts), on unless -c engineeringAgents=false
    │   ├── workspace-export-worker.ts, workspace-delete-worker.ts # A workspace's export and hard delete workers
    │   ├── cost-rollup-worker.ts, adoption-rollup-worker.ts, trial-expiry.ts # Cost per workspace, the leadership view's rollup, trial pauses
    │   └── voice-relay.ts            # The voice personas' AgentCore relay (on by default where Nova Sonic runs; -c voicePersonas=false leaves it out)
    ├── lambda/                       # Python Lambda functions
    │   ├── processor/handler.py      # SQS consumer - Bedrock/Comprehend enrichment
    │   ├── aggregator/handler.py     # DynamoDB Streams consumer - real-time metrics
    │   ├── research/
    │   │   └── research_step_handler.py  # Step Functions task handler
    │   ├── jobs/category_reprocess/handler.py # Category reprocess worker (VocProcessingStack, self re-invoking; the deployment's or one workspace's job)
    │   ├── jobs/retention/handler.py # voc-retention: retention + erasure deletes (VocProcessingStack, docs/source-policies.md)
    │   ├── jobs/workspace_export/    # voc-workspace-export: a workspace's export zip (VocProcessingStack, self re-invoking; handler.py, entities.py, objects.py (the workspace's own objects), memory.py (its memory), conversations.py (how many of its members have conversations, counted only), pages.py, zip_stream.py; docs/multi-workspace.md)
    │   ├── jobs/workspace_delete/    # voc-workspace-delete: a workspace's hard delete (VocProcessingStack, self re-invoking; handler.py (claim, fence, verify), sweeps.py (the registry SWEEPS, kept equal to lib/utils/workspace-delete-grants.ts); docs/multi-workspace.md "Export and delete")
    │   ├── jobs/{cost_rollup,adoption_rollup,trial_expiry}/ # Cost per workspace, the leadership view's rollup, trial pauses (VocProcessingStack, scheduled)
    │   ├── jobs/{document_generator,document_merger,persona_generator,persona_importer,radar_scan}/ # Project job workers and the Radar scan
    │   ├── engineering/              # The engineering agents (board, bus, connectors, runtime, knowledge, the code knowledge base `codekb/`; docs/autonomous-engineering.md)
    │   ├── briefing/, design_capture/, email_intake/, product_doc_extractor/ # The morning brief, website design capture, inbound email (opt-in), product-doc text extraction
    │   ├── auth/board_triggers.py    # The board pool's Cognito triggers
    │   ├── auth/user_messages.py, logo_signing.py # The app pool's message trigger: the branded invitation (a workspace's own brand and logo), reset and code emails (docs/deployment.md "Invitation email")
    │   ├── custom_resources/         # Deploy-time custom resources (admin bootstrap, model pin, CDN signing keys, seeds)
    │   ├── memory/{extractor,scanner,retention}/handler.py # Memory workers (VocProcessingStack, docs/memory.md)
    │   ├── agents/{heartbeat,conductor,persona_panel}/handler.py # Agent runtime (VocProcessingStack, docs/autonomous-agents.md)
    │   ├── shared/                   # Shared utilities across Lambdas (a selection — see the directory)
    │   │   ├── __init__.py
    │   │   ├── api.py                # API response helpers; require_admin, the caller's subject
    │   │   ├── avatar.py             # Avatar generation utilities
    │   │   ├── aws.py                # AWS client helpers
    │   │   ├── converse.py           # Bedrock conversation utilities
    │   │   ├── ws_repo.py            # The workspace layer: every data key through it (`WS#{ws}#…`, `ws/{ws}/…`; the raw-access guard, test_ws_raw_access.py)
    │   │   ├── workspace.py          # resolve_workspace: X-Workspace-Id → the caller's membership and role (viewer, editor, admin), a platform admin's audited entry, the one 404
    │   │   ├── request_workspace.py, workspace_request.py # The domain APIs' use of the resolver (a route that keeps the deployment's row without the header)
    │   │   ├── workspace_members.py, platform_workspaces.py, platform_admin.py, trials.py, platform_costs.py # Members, workspace creation and listing, the live platform-admin check, trials, cost per workspace
    │   │   ├── workspace_credentials.py # A workspace's plugin credentials (SSM SecureStrings, decision 19)
    │   │   ├── enabled_sources.py    # Source ids an unfiltered /sources/status or /logs listing covers (#256)
    │   │   ├── dimension_config.py   # Dimensions config, tags, `dims` param (docs/dimensions.md)
    │   │   ├── item_filters.py       # channel / dims / tag item matching (metrics + reprocess)
    │   │   ├── source_profiles.py    # Source profiles (PII policy, retention, restricted), cached lookup
    │   │   ├── source_policy.py      # apply_source_policy: redaction before archive/SQS
    │   │   ├── pii_redaction.py      # Regex + Comprehend PII redaction
    │   │   ├── feedback.py           # Feedback data utilities
    │   │   ├── http_utils.py         # HTTP utilities (retries for external calls)
    │   │   ├── data_version.py       # Data/config/Radar version counters the read caches key on (docs/caching.md)
    │   │   ├── response_cache.py     # Opt-in warm-container memo for read-only GETs (metrics, Radar)
    │   │   ├── http_cache.py         # ETag/304 on API GETs; NO_STORE_PATTERNS for per-user live state
    │   │   ├── idempotency.py        # Idempotency helpers
    │   │   ├── ingest_schemas.py     # Pydantic schemas validating every processing-queue message
    │   │   ├── logging.py            # Logging utilities
    │   │   ├── prompts.py            # Prompt management utilities
    │   │   ├── scraper_run_errors.py # Read-time redaction of stored scraper-run errors
    │   │   ├── url_policy.py         # Outbound URL policy for scraper fetches (SSRF guard, #244)
    │   │   ├── realtime.py           # AppSync Events publisher (SigV4, best effort; docs/realtime.md)
    │   │   ├── job_notices.py        # Job-end notices on /jobs/<starter sub> (project jobs, reprocess, erasure, imports, brief)
    │   │   ├── usefulness.py         # Heuristic usefulness band low|medium|high (processor, reprocess; docs/data-quality.md)
    │   │   └── data_quality.py       # Per-source band distribution for GET /metrics/data-quality
    │   ├── api/                      # Split into domain-specific Lambdas (IAM policy size quotas) - 21 handlers
    │   │   ├── metrics_handler.py        # /feedback/*, /metrics/* (read-only queries)
    │   │   ├── feedback_edit_handler.py  # PUT /feedback/{id}/category and /dimensions (the only feedback write routes)
    │   │   ├── memory_handler.py         # /memory/* (company + personal memory)
    │   │   ├── agents_handler.py         # /agents/*, /workflows/* (autonomous agents)
    │   │   ├── mcp_global_handler.py     # POST /mcp/global (one MCP server for the whole app, docs/mcp.md)
    │   │   ├── mcp_tokens_handler.py     # /connect/tokens (mint / list / revoke global MCP tokens, audit)
    │   │   ├── chat_handler.py           # /chat/* (conversations)
    │   │   ├── integrations_handler.py   # /integrations/*, /sources/* (credentials, schedules)
    │   │   ├── scrapers_handler.py       # /scrapers/* (web scraper management)
    │   │   ├── settings_handler.py       # /settings/* (brand, categories config)
    │   │   ├── projects_handler.py       # /projects/* (research projects, personas)
    │   │   ├── users_handler.py          # /users/* (Cognito user administration)
    │   │   ├── feedback_form_handler.py  # /feedback-forms/* (embeddable forms)
    │   │   ├── data_explorer_handler.py  # /data-explorer/* (admin-only S3 raw data & DynamoDB browser, no deletes)
    │   │   ├── logs_handler.py           # /logs/* (system logs)
    │   │   ├── manual_import_handler.py  # /scrapers/manual/* (admin-only paste/CSV/JSON import, the import wizard's detect)
    │   │   ├── s3_import_handler.py      # /s3-import/* (admin-only S3 import bucket explorer)
    │   │   ├── engagement_handler.py     # /participants/*, /feature-requests/* (feedback boards), POST /unsubscribe (routers in shared/*_routes.py)
    │   │   ├── ballots_handler.py        # /voting-sessions/* (room votes on a Prioritization row; config + submit are public)
    │   │   ├── radar_handler.py          # /radar/* (other brands' reviews, docs/radar.md)
    │   │   ├── workspaces_handler.py     # /me/* (the caller's workspaces, a workspace's members, plugins, export, delete), /platform/* (create and list workspaces, trials, a delete's cancel and resume, cost per workspace; platform admins), docs/multi-workspace.md
    │   │   ├── manual_import_processor.py # Manual import processing logic
    │   │   ├── projects.py               # Projects business logic (shared)
    │   │   └── prompts/                  # LLM prompt templates (6 templates)
    │   │       ├── avatar-generation.json
    │   │       ├── persona-generation.json
    │   │       ├── persona-import.json
    │   │       ├── prd-generation.json
    │   │       ├── prfaq-generation.json
    │   │       └── research-analysis.json
    │   ├── stream/                   # Unified AI assistant Lambda (TypeScript, esbuild) — AG-UI 1.0 SSE at /chat/stream via API Gateway
    │   └── layers/
    │       ├── ingestion-deps/       # Layer: requests, aws-lambda-powertools, beautifulsoup4, app-review scrapers
    │       ├── processing-deps/      # Layer (ApiDepsLayer + ProcessingDepsLayer): aws-lambda-powertools, pydantic, requests
    │       ├── signing-deps/         # Layer: cryptography, only for ProjectsApi + ProjectsAssistWorker (they sign CloudFront URLs) and the MCP endpoint (it verifies OAuth tokens); also pypdf, for the Documents Library's PDF text layer (the projects API's assist twin extracts it)
    │       ├── email-intake-deps/    # Layer: lxml, only for the (opt-in) inbound-email intake
    │       ├── engineering-ci-deps/  # Layer: PyYAML, only for the engineering broker (its reader of GitLab CI files; with the engineering agents)
    │       └── bedrock-sdk-deps/     # Layer: boto3 + botocore pinned together, only for the Bedrock data retention resource (`engineeringFableRetention`, lib/stacks/engineering-fable-retention.ts)
    ├── plugins/                      # Data source plugins
    │   ├── _shared/                  # Shared plugin utilities
    │   ├── _template/                # Template for new plugins
    │   ├── app_reviews_ios/, app_reviews_android/ # App Store and Google Play reviews, one connector per app (30 min tick)
    │   ├── s3_import/                # S3 bulk import: CSV, JSON, JSONL files dropped in the import bucket (S3 trigger)
    │   ├── synthetic_reviews/        # Bedrock-generated synthetic reviews for demos and tests (manual run)
    │   ├── github_issues/            # GitHub Issues: ingestor (30 min) + signed webhook, version/label enrichment (docs/github-issues.md; enabled, idle until a token + repos are saved)
    │   ├── web_reviews/              # Generic review pages read automatically (the AgentCore managed browser over CDP, then Bedrock web search (OpenAI GPT models on bedrock-mantle, always called in us-east-1), then AgentCore Web Search excerpts, learned per workspace), JSON-LD / LLM extraction, source web_<site>_<app_name> (stored source_id), blocked sites reported (docs/web-reviews.md; enabled, idle until a page is added)
    │   └── webscraper/               # Configurable web scraper
    ├── frontend/                     # React dashboard (Vite + Tailwind)
    │   ├── src/
    │   │   ├── api/
    │   │   │   ├── client.ts         # API client, fetch helpers
    │   │   │   ├── types.ts          # API type definitions
    │   │   │   ├── projectsApi.ts    # Projects API (lazy-loaded)
    │   │   │   └── projectQueryKeys.ts # Query keys shared across features
    │   │   ├── assistant/            # Unified AI assistant (AG-UI client, thread reducer, sessions, approvals, panel UI)
    │   │   ├── workspace/            # Multi-workspace (docs/multi-workspace.md): /workspace/{slug} base path, current workspace + X-Workspace-Id, the gate (picker, not-found, a platform admin's entry from the console), the header menu (Members), the refusals of the members and platform writes
    │   │   ├── services/auth.ts      # Cognito authentication service
    │   │   ├── realtime/             # Push notices (AppSync Events via aws-amplify events): connection, hub, Zod notices, jobRefresh (job views; docs/realtime.md)
    │   │   ├── components/           # Each component in its own folder (91 folders; a selection below)
    │   │   │   ├── AdminRoute/           # Admin-only route wrapper
    │   │   │   ├── Breadcrumbs/          # Navigation breadcrumbs
    │   │   │   ├── CategoriesManager/    # Category management UI
    │   │   │   ├── ConfirmModal/         # Confirmation dialog
    │   │   │   ├── DataSourceWizard/     # Data source setup wizard
    │   │   │   ├── DocumentExportMenu/   # Export documents
    │   │   │   ├── FeedbackCard/         # Feedback item display
    │   │   │   ├── Layout/               # Main layout with sidebar (reads menu-config.json)
    │   │   │   ├── MetricCard/           # Dashboard metric card
    │   │   │   ├── PageLoader/           # Page loading indicator
    │   │   │   ├── PersonaExportMenu/    # Export personas
    │   │   │   ├── ProtectedRoute/       # Auth-protected route wrapper
    │   │   │   ├── S3ImportExplorer/     # S3 file browser
    │   │   │   ├── SentimentBadge/       # Sentiment indicator
    │   │   │   ├── SocialFeed/           # Live social media feed
    │   │   │   ├── TimeRangeSelector/    # Date range picker
    │   │   │   ├── UserAdmin/            # User administration (platform admins: grant and revoke platform admin)
    │   │   │   └── ProfileMenu/          # The account menu at the top right of the header
    │   │   ├── pages/                # Each page in its own folder (31 folders; a selection below)
    │   │   │   ├── Agents/           # Agents, automations, engineering flows and Spend (docs/autonomous-agents.md)
    │   │   │   │   └── RunWorkspace/ # An engineering run's page: canvas with lanes, threads, steering, inspector; Agents → Runs
    │   │   │   ├── Categories/       # Category breakdown and analysis
    │   │   │   ├── Chat/             # Full-page view of the unified AI assistant
    │   │   │   ├── Dashboard/        # Overview with charts and social feed
    │   │   │   ├── DataExplorer/     # S3 raw data and DynamoDB browser
    │   │   │   ├── FeedbackDetail/   # Single feedback item view
    │   │   │   ├── FeedbackForms/    # Feedback form management
    │   │   │   ├── Login/            # Cognito login page
    │   │   │   ├── Members/          # The current workspace's members (/workspace/{slug}/members; docs/multi-workspace.md)
    │   │   │   ├── WorkspaceSettings/ # The current workspace's brand, plugins, categories, dimensions and source policies (/workspace/{slug}/workspace-settings)
    │   │   │   ├── Prioritization/   # Issue prioritization
    │   │   │   ├── ProblemAnalysis/  # Problem analysis dashboard
    │   │   │   ├── ProjectDetail/    # Single project view
    │   │   │   ├── Projects/         # Research projects list
    │   │   │   ├── Scrapers/         # The "Data sources" page (web scrapers, app/review pages, imports)
    │   │   │   └── Settings/         # Configuration and integrations (uses getEnabledPlugins); the platform console (Privacy & access → Workspaces)
    │   │   ├── store/
    │   │   │   ├── configStore.ts    # Zustand state (config, time range, custom dates)
    │   │   │   ├── authStore.ts      # Authentication state
    │   │   │   └── manualImportStore.ts # Manual import state
    │   │   ├── plugins/              # Frontend plugin system
    │   │   │   ├── index.ts          # Plugin loader (getEnabledPlugins, getPluginManifests)
    │   │   │   ├── types.ts          # Plugin type definitions (with enabled field)
    │   │   │   └── manifests.json    # Generated plugin manifests
    │   │   ├── config/
    │   │   │   └── menu-config.json  # Generated menu visibility config
    │   │   ├── constants/
    │   │   │   └── filters.ts        # Filter constants and options
    │   │   └── utils/
    │   │       └── dateUtils.ts      # Date utility functions
    │   ├── package.json
    │   └── vite.config.ts
    ├── schemas/
    │   └── persona.schema.json       # Canonical persona shape (shared/persona_context.py, stream allowlists)
    ├── templates/orchestration/      # The engineering agents' skills, role agents, flows, gates and language images (docs/autonomous-engineering.md)
    ├── scripts/
    │   ├── workspaces/               # Operator scripts: the migration into `default` (migrate_*.py), backfills, rebuilds (docs/multi-workspace.md)
    │   ├── build-layers.sh           # Build Lambda layers with Docker (ARM64)
    │   ├── cdk-deploy.sh             # `deploy:infra`: cdk deploy, then refresh-api-stage.sh
    │   ├── test-api.sh               # API validation script
    │   ├── generate-manifests.ts     # Generate plugin manifests with enabled status
    │   ├── generate-menu-config.ts   # Generate menu config from cdk.context.json
    │   ├── generate-integrity.ts     # Generate plugin integrity hashes
    │   └── validate-plugins.ts       # Validate plugin configurations (plugin loader tests: lib/plugin-loader.test.ts)
    ├── cdk.json
    ├── tsconfig.json
    └── package.json
```

## Storage

One deployment holds many workspaces in the same tables and bucket (the pool model, docs/multi-workspace.md). A
workspace's rows take its id as a key prefix, `WS#{ws}#…` (`WS#{ws}#SOURCE#webscraper`, `WS#{ws}#METRIC#…`), and its
objects live under `ws/{ws}/` (`ws/{ws}/raw/…`, `ws/{ws}/silver/…`, `ws/{ws}/exports/…`); the deployment's own rows and
objects keep the keys below without a prefix. Only the workspace layer, `lambda/shared/ws_repo.py`, builds these keys
(the raw-access guard, `lambda/shared/test/test_ws_raw_access.py`), and IAM grants name one workspace id per pattern
(`WS#<one id>#…`, `ws/<one id>/…`). The control plane (workspaces, members, slugs, enabled plugins) is its own table,
`voc-workspaces`.

### S3 Raw Data Lake

| Bucket | Structure | Purpose |
|--------|-----------|---------|
| `voc-raw-data-{account}-{region}` | `raw/{source}/{year}/{month}/{day}/{id}/{sha16}.json` (legacy objects: `…/{day}/{id}.json`, left in place) | Raw scraped/ingested data archival (bronze) — write-once (`If-None-Match`, enforced by the bucket policy; `lambda/shared/raw_versions.py`): an item received again with different content is a new object in its folder, nothing under `raw/` is overwritten or expires; objects carry `connector` / `connector-version` metadata; never deleted except by `voc-retention` (both layouts, every version); bucket deleted with the stack only under `-c protectData=false` (docs/data-lake-structure.md) |
| `voc-raw-data-{account}-{region}` | `avatars/{persona_id}/{digest}.{ext}` (a workspace's under `ws/{ws}/avatars/`; legacy objects: `avatars/{persona_id}.{ext}`) | AI-generated persona avatars, a new key per image (`shared/avatar.py` `avatar_object_key`) |
| `voc-raw-data-{account}-{region}` | `silver/{source}/{feedback_id}/{YYYYMMDDTHHMMSSffffffZ}-{sha8}.json` | Silver history: a processed feedback item as it was, kept before each in-place change is tried (since 8.00.00 first: a change whose version cannot be written is not made, and one its condition then refuses leaves its version; `shared/silver_provenance.py`), write-once like `raw/` (bucket policy), deleted only by `voc-retention` with its item (docs/data-lake-structure.md) |
| `voc-raw-data-{account}-{region}` | `ws/{ws}/exports/{export_id}/workspace-export.zip` (+ `work/tail-{gen}`, `work/cd-{gen}`) | A workspace's export (JSONL per entity, its company memory included (its members' conversations never exported, only how many people have any counted), the workspace's own current objects under `objects/`, + `manifest.json`, one streaming ZIP64; `lambda/jobs/workspace_export/`), written only by `voc-workspace-export`, downloaded through a 15-minute presigned link the workspaces API signs (`POST …/export/link`), deleted with every version by `voc-retention` once an erasure reaches the workspace (a derived copy, D5); every object tagged `voc-export=true` and expired by that tag after 10 days (the bucket policy denies the tag outside `ws/{one id}/exports/*`, so it never reaches `raw/` or `silver/`) |
| `voc-raw-data-{account}-{region}` | `ws/{ws}/raw/…`, `ws/{ws}/silver/…`, `ws/{ws}/avatars/…`, `ws/{ws}/library/…`, `ws/{ws}/prototypes/…` | A workspace's own objects, the same layouts as the deployment's under its prefix (`lambda/shared/ws_repo.py` `WorkspaceObjects`) |
| `voc-eng-workspace-{account}-{region}` | runs' findings, gate records, reports (`lambda/engineering/workspace/`) | The engineering agents' bucket (with the engineering agents, on unless `-c engineeringAgents=false`): private, KMS, versioned, create-only writes (`If-None-Match`), nothing expires; kept under `-c protectData` like customer data (`lib/stacks/core-buckets.ts` `createEngineeringWorkspaceBucket`) |

### DynamoDB Tables

| Table | PK | SK | Purpose |
|-------|----|----|---------|
| `voc-feedback` | `SOURCE#{source_platform}` (8.00.00: never the brand; older items until `scripts/retention/rekey_feedback.py` copies them, docs/data-lake-structure.md → The feedback key) | `FEEDBACK#{id}` | Processed feedback with GSIs for date, category, urgency; optional `author`, `title`, `metadata`, `dimensions`, `dimension_sources`, `tags`, `pii_policy`, `usefulness` (`low\|medium\|high` heuristic band, absent = unrated, docs/data-quality.md), `csv_dataset` + `csv_content_hash` (a CSV dataset row, docs/csv-import.md) — kept while the platform runs (no TTL), deleted with the stack only under `-c protectData=false`; only `voc-retention` deletes at runtime (opt-in per source profile) |
| `voc-aggregates` | `METRIC#{type}` | `{date}` | Pre-computed metrics (no TTL), the Prioritization board `PRIORITIZATION` / `WS#{ws}#PRIORITIZATION` (rows, setup, legacy scores) and, since 8.00.00 (G164), its ballots' own partition `PRIORITIZATION_BALLOTS` / `WS#{ws}#PRIORITIZATION_BALLOTS` (every ballot, and the move's done marker `MOVED`; until it exists every reader and deleter reaches both, `lambda/shared/prioritization_ballots.py`; `scripts/projects/move_ballots.py` moves the earlier ballots, each removal recorded in `AUDIT#delete`; docs/prioritization.md "Storage"), brand config, category config, `CATEGORY_ACCESS`/`USER#{sub}` (+ `sources`; a workspace's own `WS#{ws}#CATEGORY_ACCESS`, `lambda/shared/category_access.py`), `SETTINGS#dimensions`/`SETTINGS#sources` `config`, `METRIC#daily_dim…`/`METRIC#daily_tag#…`/`METRIC#daily_usefulness#<source>#<band>` (docs/data-quality.md), `METRIC#daily_source_category_sentiment#<source>#<category>#<label>` (8.00.00: the Radar comparison's "us" side per visible source, `lambda/shared/radar_ours.py`, and a threshold trigger over `scope.sources`, `agents/heartbeat/sourced_threshold.py`; complete from `METRIC#meta`/`source_counters_from`, `lambda/shared/source_counters_from.py`), `METRIC#daily_source_subcategory#<source>#<category>#<subcategory>` (8.00.00: one row per review with a subcategory, no sentiment split, for a threshold trigger over `scope.sources` per subcategory; complete from the same `source_counters_from` row), `JOB#erasure`/`er_…` (+ `SRCLOCK#{source}`, the whole-source erasure lock), a workspace's erasure jobs `WS#{ws}#JOB#erasure`/`er_…` (+ `LOCK`, one live erasure per workspace; `lambda/shared/erasure_jobs.py`), a workspace's category reprocess jobs `WS#{ws}#JOB#category_reprocess`/`rp_…` (+ `LOCK`, one live job per workspace; `lambda/shared/reprocess_jobs.py`), a workspace's export jobs `WS#{ws}#JOB#export`/`ex_…` (+ `LOCK`, one live export per workspace; `lambda/shared/export_jobs.py`), a workspace's plugin config lists `WS#{ws}#PLUGIN_CONFIG`/`{plugin}` (`configs`: its scrapers or connectors, decision 19, + `updated_at`, `updated_by`; `lambda/shared/plugin_configs.py`) and every list a save replaced `WS#{ws}#PLUGIN_CONFIG#HISTORY`/`{plugin}#{iso}#{random}` (+ `superseded_at`, `superseded_by_sub`; no `ttl`, kept), a workspace's watermark directory `WS#{ws}#WATERMARK_KEYS`/`{plugin}#{key}` (the key alone, put before each watermark is set, so the hard delete finds the workspace's `voc-watermarks` rows without a Scan; `plugins/_shared/base_ingestor.py` `_list_watermark`), `AUDIT#retention`, `AUDIT#platform-admins`/`{iso}#{random}` (a platform-admin grant or revoke, written only by `voc-users-api`), `JOB#category_reprocess`/`rp_…`, `METRIC#meta`/`earliest_date`, `data_version`, `config_version` (cache version counters, docs/caching.md), `IMPORT_RUN`/`{started_at}#{run_id}` + `IMPORT_RUN#{run_id}`/`RUN` (import history, no `ttl`: an audit trail is kept; rows from earlier releases keep their 90-day `ttl`, docs/import-history.md), form configs, cost per workspace `WS#{ws}#COST`, `DEPLOYMENT#COST` and `UNATTRIBUTED#COST` / `YYYY-MM-DD` (one whole row a day, no TTL, written by `voc-cost-rollup`, read by `GET /platform/costs`; `lambda/shared/platform_costs.py`), the leadership view's rollup `ADOPTION#ROLLUP` and `WS#{ws}#ADOPTION#ROLLUP` / `latest` (`voc-adoption-rollup`) — METRIC# rows kept while the platform runs (no TTL), deleted with the stack only under `-c protectData=false` |
| `voc-watermarks` | `{source}` | - | Ingestion state tracking; the inbound email intake's thread and dedupe rows expire on `ttl` (`lambda/email_intake/state.py`) |
| `voc-projects` | `PROJECT#{id}`, `WS#{ws}#PROJECT#{id}` (inside a workspace); `WS#{ws}#PROJECT_IDS`, `PROJECT_ID#{id}`; `DOCUMENT_VERSIONS#PROJECT#{id}`, `WS#{ws}#DOCUMENT_VERSIONS#PROJECT#{id}` (inside a workspace) | `META\|PERSONA#{id}\|PRD#{id}\|PRFAQ#{id}`; `{id}`; `CLAIM`; `{TYPE}#{title hash}\|ALLOCATION#…\|LEGACY_ASSIGNMENT#…\|REVISION#{doc}#{n}` (a project's document-version rows, `lambda/shared/project_keys.py` `version_partition_key`) | Projects with personas, PRDs, PR/FAQs — kept while the platform runs (no `ttl` on these rows), deleted with the stack only under `-c protectData=false`; with `-c enableProjectsTtl=true` the table expires the rows that carry a `ttl` (each removal recorded in `AUDIT#delete`, `ttl_expired`, ids only, by `voc-projects-ttl-audit` from its `KEYS_ONLY` stream since 8.00.00): review links 30 days past their expiry and their routing rows, reviewers' daily rate rows (`DCRATE#`), verification fixtures; the project routes act in a workspace once the projects' switch `workspacesNative` is on (an explicit `-c workspacesNative` wins; else the deployed SSM record; else on for a new deployment and off for an existing one, `lib/utils/workspaces-native-detect.ts`; an existing deployment turns it on with the operator's migration into `default`; `lambda/shared/project_request_scope.py` `RESOLVE`); a project made in a workspace is listed in the workspace's registry `WS#{ws}#PROJECT_IDS` / `{id}` (`created_at`, `lambda/shared/project_keys.py` `project_registry_key`) and claims its id deployment-wide, `PROJECT_ID#{id}` / `CLAIM` (`workspace_id`, `claimed_at`), written in the same transaction as its `META` and registry row; built, read and released only by `lambda/shared/ws_repo.py` `claim_project_id` / `project_claim` / `release_project_claim` (docs/multi-workspace.md) |
| `voc-jobs` | `PROJECT#{id}` (`WS#{ws}#PROJECT#{id}` inside a workspace); `ASSIST#{sub}` (`WS#{ws}#ASSIST#{sub}`) | `JOB#{id}` | Long-running async jobs (research, persona generation) and assist jobs outside a project (`lambda/shared/assist_jobs.py`, `ttl` a day on); index `gsi1-by-status` |
| `voc-conversations` | `USER#{id}`, `WS#{ws}#USER#{id}` (inside a workspace); `WS#{ws}#CONVERSANTS` | `CONV#{id}`, `RUNCANCEL#{id}` (a Stop's marker, `ttl` a day); `{sub}` | AI chat conversation history; assistant items also carry `run_id`/`run_status`/`revision`, written by the stream Lambda while a run streams; `WS#{ws}#CONVERSANTS` / `{sub}` (`first_at`) lists who has conversations in a workspace, put if absent by both writers before the conversation (`lambda/shared/conversations.py` `record_conversant`, `assistant/session/store.ts`), never removed, for the workspace's export and delete; index `gsi1-by-kind-updated-at` (`kind` + `updated_at`, projects `message_count`) is the memory scanner's window read (docs/memory.md); since 8.00.00 an assistant conversation carries `scope_kind` (`assistant` / `WS#{ws}#assistant`, `lambda/shared/conversations.py` `scope_kind`, both writers), the key of the sparse, keys-only `gsi2-by-scope-kind-updated-at` (+ `updated_at`), the adoption rollup's per-scope count (docs/leadership-view.md) |
| `voc-idempotency` | `{id}` | - | Lambda Powertools idempotency tracking |
| `voc-memory` | `MEM#company\|MEM#user#{sub}`, `MEMEVT#{id}`, `MEMCURSOR`, `MEMIMPORT` (a workspace's: the same keys with its `WS#{ws}#` prefix, `lambda/shared/memory_store.py`) | `MEM#{id}`, `{iso}#{n}`, `SESSION#{id}`, `{import_id}` | Memories (index `gsi1-by-memory-status`), audit, extraction cursors, imports — kept while the platform runs (no TTL), deleted with the stack only under `-c protectData=false` (docs/memory.md) |
| `voc-agents` | `AGENT#{id}`, `WORKFLOW#{id}`, `RUN#{run_id}`, `PLAN#{plan_id}` (a workspace's agents, workflows, runs and, since 8.00.00, plans: the same keys with its `WS#{ws}#` prefix, plus its registry `WS#{ws}#AGENT_REGISTRY`, `lambda/shared/agents_store.py`, `plans_store.py`; a plan a workspace approved before 8.00.00 stays at `PLAN#{plan_id}`, its `META` naming the workspace); with the engineering agents also `CONNECTIONS#{scope}`, `ISSUE_RUN#{scope}`, `ISSUE_TRIAGE#{scope}` | `META\|RUN#{run_id}`, `REV#{n}\|CURRENT`, `EVT#{seq}\|MATE#{role}#{seq}`, `META\|STEP#{id}\|EVT#{seq}` | Agents, versioned workflows, runs + journal, approved assistant plans + steps (index `gsi1-by-agents-listing`, plans under `PLANS#{approver_sub}`, a workspace's under `WS#{ws}#PLANS#{approver_sub}`), the engineering agents' repository connections and issue runs — kept while the platform runs, deleted with the stack only under `-c protectData=false`; only the GitHub App flow's single-use setup states carry `ttl` (a day) (docs/autonomous-agents.md) |
| `voc-radar` | `SETTINGS#radar`, `RELEASE#{brand}`, `RADAR#{brand}#…` (a workspace's Radar: the same keys with its `WS#{ws}#` prefix, plus its owner list `WS#{ws}#RADAR_OWNED`, `lambda/shared/radar_keys.py`) | `brands` (the brand list `{brands: [{label, domains}]}`), `config` (scan settings), … | OTHER brands' reviews, counters and releases, kept out of our numbers (layout `lambda/shared/radar_store.py`, docs/radar.md) |
| `voc-engineering` | `WS#{ws}#RUN#{run}`, `WS#{ws}#REPO#{connection}` (`WS#default#…` for the deployment's runs) | `META`, `TASK#{id}`, `MSG#{seq}`, `TASKLOG#…`, `AGENT#{agent}`, `REPORT#…`; `KPACK#{package}[#{version}]`, `KPACKLOG#…` | The engineering agents' run boards and conversations (append-only) and knowledge packs (with the engineering agents, on unless `-c engineeringAgents=false`; layout `lambda/engineering/board/store.py`, `conversation/store.py`, `knowledge/store.py`; docs/autonomous-engineering.md) |
| `voc-participants` | `PERSON#{id}`, `EMAIL#{sha}`, `LIST#{id}`, `PROJECT#{id}`, `ASK#{id}`, `TOKEN#{sha}`, `SETTINGS`, `SENDCOUNT#{day}` | `META`, `LIST#…`, `MEMBER#…`, `RCPT#…`, `RESPONSE\|UNSUB`, `engagement`, `COUNT` | People to ask for feedback, lists, project links, asks + recipients, email tokens (sha256 only), engagement settings (company domains); inside a workspace the same keys with its `WS#{ws}#` prefix (8.00.00; `TOKEN#` deployment-wide, naming the workspace; one `SENDCOUNT#` per deployment) — layout `lambda/shared/participants_*.py`, docs/participants.md |
| `voc-feature-requests` | `BOARD#{id}`, `SLUG#{slug}`, `FR#{id}`, `RATE#{board}#{hash}#{day}` (a workspace's boards and requests: the same keys with its `WS#{ws}#` prefix, listings `WS#{ws}#BOARDS` / `WS#{ws}#FRS`, `lambda/shared/feature_requests_store.py`) | `META`, `BOARD`, `META\|SUP#{id}`, `COUNT` | Feedback boards (template, fields, statuses, audience; gsi1pk `BOARDS`), slug guards, requests (`board_id` absent = seeded `brd_sales`; `fields`, totals per template, status, promoted project; gsi1pk `FRS`) and supports (+1 field values), `anyone`-board rate counters (`ttl`) — docs/feature-requests.md |
| `voc-workspaces` | `WS#{ws}`, `USER#{sub}`, `SLUG#{slug}`, `WORKSPACES`, `PLUGIN#{plugin}`, `FORM#{id}`, `AUDIT#WS#{ws}` | `META\|MEMBER#{sub}\|INVITE#{id}`, `WS#{ws}`, `META`, `{name}#{ws}`, `WS#{ws}`, `META`, `{iso}#{random}` | The multi-workspace control plane: workspaces (`META`: name, slug, status; a row written before 8.00.00 may still hold `secret_status`, read by nothing), members (`MEMBER#`: role, invited_by, joined_at, and email and name when added through the members routes), `INVITE#` rows (none written: a membership is immediate), a member notice's flood guard (`WS#{ws}` / `NOTICE#{sub}`, `lambda/shared/member_notice.py`; with `INVITE#` the only rows allowed `ttl`), "my workspaces" rows, slug guards, the platform console's listing, each workspace's enabled plugins (`PLUGIN#{plugin}` / `WS#{ws}`, `lambda/shared/workspace_plugin_settings.py`), a workspace form's lookup row (`FORM#{id}` / `META`: `workspace_id`, `created_at`; put conditionally before the form and deleted with it by `voc-feedback-form-api`, read by its public config, iframe and submit routes, `lambda/shared/workspace_routing.py`; routing configuration, not customer data), audit — read and written by `voc-workspaces-api` (`/me/*`, `/platform/*`; with `voc-users-api` and `voc-retention` as narrower writers, and the settings API, below): a workspace's creation is one transaction (`lambda/shared/platform_workspaces.py`), a member's add, role change or removal an audit row then one transaction of the `MEMBER#` and `USER#` rows (`lambda/shared/workspace_members.py`), plus a platform-admin entry's audit row; PutItem scoped to `AUDIT#WS#*`, `PLUGIN#*` (a plugin enabled), `SLUG#*`, `USER#*`, `WORKSPACES`, `WS#*`, UpdateItem to `WS#*` and `USER#*` (`role`), DeleteItem to `PLUGIN#*` (a plugin disabled), `WS#*` and `USER#*` (a member's removal), ConditionCheckItem to `WS#*`; the audit-row guard (`lib/utils/audit-row-guard.ts`) names it the table's audit writer, so no role changes or removes one. Two more roles write it: `voc-users-api` (a deleted user's memberships, before the account goes: their `AUDIT#WS#*` rows, the only audit partitions the guard lets it put, then their `MEMBER#` and `USER#` rows deleted, `plan_user_removal`/`remove_user_memberships`) and `voc-retention` (an erasure by email removes `email` and `name` from the person's `MEMBER#` rows, UpdateItem pinned to `WS#*` and those attributes, after a tombstone; `lambda/jobs/retention/members.py`). `voc-memory-retention` Queries the `WORKSPACES` listing only (to sweep each workspace's memories). The settings, memory, projects, Radar and users APIs, which resolve a workspace with `grantWorkspaceResolution`, read `WS#*` (the caller's `MEMBER#` row and `META`) and `AUDIT#WS#*` (an entry row read back after a retried put) and put only a platform admin's entry audit row in `AUDIT#WS#*` (`lambda/shared/request_workspace.py`), through the stack's one workspace-resolution managed policy (`lib/utils/workspace-resolution-grants.ts`; the audit-row guard guards a managed policy in itself and names this one a writer of `AUDIT#WS#*` only) (docs/multi-workspace.md). The other APIs that resolve `X-Workspace-Id` (`lambda/shared/workspace_request.py`: the metrics API, the feedback edits, the integrations, scrapers, manual import, S3 import, data explorer, logs, engagement and feedback form APIs) attach the same policy (`grantRequestWorkspace`). `voc-feedback-form-api` attaches that policy too and, from its own, gets, puts and deletes `FORM#*` rows only (a workspace form's `form_deleted` audit row goes in `AUDIT#WS#*`, the guard naming the role a writer of that partition only). The settings API's erasure routes read a membership through that policy too, for a member admin only (no platform-admin entry, `lambda/shared/erasure_scope.py`), with the resolver's projections (a member's role and the `META`'s status, name and slug: never a member's email). The webhooks GetItem a workspace's `META` (`WS#*`, named attributes only, `grantWorkspaceAttributeRead`) to route a delivery, and each plugin ingestor's scheduled tick Queries its own `PLUGIN#{plugin}` partition to fan out (docs/multi-workspace.md); every writer of a workspace's data (each plugin ingestor, the feedback processor, the aggregator) GetItem a workspace's `META` before it writes, held to `pk`, `sk` and `status` (`grantWorkspaceStatusRead`; `lambda/shared/ws_repo.py` `workspace_is_active`, cached per container 300 s when active, 30 s when not), and stops for one that is not `active`. A workspace's hard delete (`lambda/shared/workspace_deletes.py`): its job row `WSDELETE` / `{ws}` (status, phase, generation, checkpoint, counts, the request's who, when and basis, `counters_rebuild` after a cancel; kept for good; since 8.00.00 beside it `{ws}#STALE`, the days the aggregator skipped while the workspace was not active, written by the aggregator and taken out by `voc-aggregates-rebuild` as rebuilt) and the platform's `AUDIT#workspace-deletes` / `{iso}#{random}` rows (requested, cancelled, resumed, completed: counts, never a row's content), written by `voc-workspaces-api` (the request, cancel and resume: PutItem and UpdateItem of the job row, PutItem of the audit rows, UpdateItem of `status` and `deleting_at` on `WS#{one id}` and `WORKSPACES`) and by `voc-workspace-delete` (UpdateItem of its job row, PutItem of the `completed` row, DeleteItem of the workspace's control rows, `SLUG#*` marked `deleted_at`). The migration into `default` keeps its own rows here: the freeze `MIGRATION#freeze` / `freeze` (its presence is the freeze; `shared/migration_freeze.py`) and the mark `MIGRATION#mark` / `mark` (`migrated_to`: the deployment has moved), written only by the operator scripts in `scripts/workspaces/` (docs/multi-workspace.md → The migration into `default`) |

## API Endpoints

### Unauthenticated routes (all of them)

Every other route carries an authorizer: the Cognito app pool, the board authorizer (app pool + board pool:
`/feature-requests/*`, `/review/*`) or the MCP token authorizer (`/mcp/global`). The lists below are the review gate
(`INTENTIONALLY_PUBLIC_ROUTES`, `INTENTIONALLY_PUBLIC_OAUTH_ROUTES` and `INTENTIONALLY_PUBLIC_WEBHOOK_ROUTES` in
`lib/test-support/api-stack-template.ts`; a route left off fails `api-stack.test.ts`).

| Routes | Called by | What holds them | CORS preflight |
|--------|-----------|-----------------|----------------|
| `GET /feedback-forms/{id}/config`, `GET …/iframe`, `POST …/submit`, `POST …/events` | the feedback widget on customers' own sites; a prototype's pin widget (`Origin: null`) | the form id, per-method throttles, the gateway's body models (Feedback Forms below) | `*` (`PUBLIC_WIDGET_ORIGIN`) |
| `GET /voting-sessions/{session_id}/config`, `POST …/submit` | the SPA's ballot page (`/vote/:sessionId`) | the unguessable session, its cap and expiry, 20 rps / 40 | the site's origin |
| `POST /unsubscribe` | the SPA's `/unsubscribe` page | the emailed token (hash only stored), 5 rps / 10 | the site's origin |
| `POST /webhooks/{plugin}`, `POST /webhooks/{plugin}/{ws}` (only for an enabled plugin with a webhook: `github_issues`) | the provider's servers | the provider's signature (HMAC), 10 rps / 20 | none |
| `GET /.well-known/oauth-protected-resource` (+ `/mcp/global`), `GET /.well-known/oauth-authorization-server`, `GET /.well-known/openid-configuration`, `POST /oauth/register`, `GET /oauth/authorize`, `GET /oauth/callback`, `POST /oauth/token`, `POST /oauth/revoke` | native MCP clients (Kiro, Claude Code, Cursor); a browser reaches `authorize` and `callback` only by navigation | per-method throttles; nothing stored but single-use relay rows; a token counts only after the person's consent (`lib/stacks/api-mcp-oauth.ts`, docs/mcp.md → OAuth sign-in, Global MCP below) | none |

Since 8.00.00 every other preflight answers the site's origin (`https://<frontend>`, `*` only under
`-c environment=dev`, the API Lambdas' `ALLOWED_ORIGIN`) with `Vary: Origin` (`browserPreflight`,
`lib/stacks/api-gateway.ts`; `lib/stacks/api-stack-cors-origins.test.ts`).

### Metrics (metrics_handler.py)
| Method | Path | Description |
|--------|------|-------------|
| GET | `/feedback` | List feedback with filters (days, source, category, sentiment) |
| GET | `/feedback/{id}` | Get single feedback item (an in-app micro-feedback answer only with `?form=<its form id>`, its form's own pages; else 404, 8.00.00) |
| GET | `/feedback/{id}/similar` | Get similar feedback items |
| GET | `/feedback/access` | The caller's scope `{all, categories, sources_all, sources, source_rule: all\|allow\|deny, sources_denied}` |
| GET | `/feedback/catalogue` | What every stored attribute of a feedback item means `{version, table, steps, policy_effects, fields: [{name, type, meaning, set_by, always_present, key, pii, under_redact, under_summary_only, values?}]}` (any signed-in user, no table read, ETag; `shared/feedback_catalogue.py`, docs/data-catalogue.md); `?dataset=projects\|documents\|aggregates` (8.00.00, `shared/data_catalogue.py`): the same shape for a project's `META` row, its document rows or the Gold `METRIC#` rows (400 for another dataset) |
| GET | `/feedback/urgent` | Get high-urgency items |
| GET | `/feedback/search` | Text search `?q=` (at least 2 characters, else 400; blank answers no items) with the usual filters, and the matches' entities |
| GET | `/feedback/problems` | The Problem Analysis tree over the whole window (docs/problem-analysis.md): the header's `days` + `date_basis` like every route; ≤ 100,000 slim rows, ≤ 1,000 problems listed (`problems_truncated`); answers `window` + `type_counts` |
| GET | `/feedback/entities` | Keywords, categories, issues, `channels`, `tags`, `dimensions` for filters |
| GET | `/metrics/summary` | Dashboard summary metrics |
| GET | `/metrics/sentiment` | Sentiment breakdown |
| GET | `/metrics/categories` | Category breakdown |
| GET | `/metrics/sources` | Source breakdown |
| GET | `/metrics/personas` | Persona breakdown |
| GET | `/metrics/dimensions` | `?key=<dim>`: per-value counts + sentiment split, `unassigned` (docs/dimensions.md) |
| GET | `/metrics/data-quality` | Per-source usefulness distribution `{sources: [{source, low, medium, high, unrated, total}], overall}` (counters `METRIC#daily_usefulness#<source>#<band>`; restricted callers / review basis count the items; docs/data-quality.md) |
| GET | `/metrics/adoption` | The leadership view `?from=YYYY-MM&to=YYYY-MM&grain=month\|quarter` `{scope, grain, from, to, as_of, complete, covered_from, agent_runs_counted, periods, totals, time_saved}`: counts only, the time saved an estimate with its baselines and assumptions; the scope's admins (a workspace's admins in one; the deployment's `admins` and live-checked platform admins without), a delegated caller only through `insights_get_adoption` (inside a workspace while the person it acts for is still that workspace's admin) (`shared/adoption_metrics_routes.py`) — docs/leadership-view.md |
| GET | `/metrics/github` | GitHub Issues per release and per label (counts, 👍 weight, sentiment, top complaints, new since the last release); `/feedback` also takes `version` and `label` filters |
| GET | `/metrics/release-watch` | Feedback before and after a release (a GitHub version the github_issues plugin saw, or a dated launch `launched_at` + `label`): each side's volume, negative items, sentiment and top categories, the growing complaints and a regression flag, computed in code with no model call, `days` (default 90, at most 365), `window` (1–60, default 14) and the usual filters (`lambda/shared/release_watch.py`, docs/decisions-and-release-watch.md) |

`days` is 0–9999 everywhere; `0` = all time. The routes the Categories page reads (`/feedback`, `/feedback/urgent`, `/feedback/search`, `/feedback/entities`, `/metrics/categories`, `/metrics/sentiment`) also take `until=YYYY-MM-DD` (8.00.00): the window ends on that day, import date only (400 with `date_basis=review` or elsewhere; `lambda/shared/window_end.py`, docs/categories.md → A date range). A review-date window's cutoff is the REQUESTED window
(none for all time), never the import history the walk is clamped to. Every answer's `period_days` is the days it
covers: the requested `days` held to the scope's data history (its earliest-data watermark, inclusive;
`shared/api.py` `effective_window_days`), so a workspace whose first reviews arrived today answers `period_days: 1`
to `days=30`, and all time answers the history's length. `source`, `category`, `subcategory`,
`sentiment` and `usefulness` (`low|medium|high`, `unrated` = no stored band) take one value or a comma list
meaning any of them (`shared/item_facets.py`; ≤ 50 values of ≤ 128 chars, an unknown sentiment or band is a 400;
sources pushed down as `=` / `IN`; `/feedback/problems` leaves `category` / `subcategory` to its tree;
docs/categories.md → Filtering by several values). Every route that takes `source` also
takes `channel`, `dims=key:value,…` (400 when malformed; `key:a|b` = either value, `~unset` = no value), `tag`, `rating_min`/`rating_max` and `urgent=1`
(only high-urgency items; the Categories page's breakdowns send its rating and urgent filters). Every route enforces the caller's
category access (no `CATEGORY_ACCESS` row = all; admins and a category's owners
always see it) AND source access (no `sources` = every non-`restricted` source;
a hidden source forces the item path); `/feedback/{id}` and `/similar` answer 404 when forbidden.
Per-day walks stop on a time budget and say so (`is_partial`, `partial_reason:
'time_budget'`, `scanned_through`). See `docs/categories.md`.

### Feedback Edit (feedback_edit_handler.py, `voc-feedback-edit-api`)
| Method | Path | Description |
|--------|------|-------------|
| PUT | `/feedback/{id}/category` | Correct a review's category `{category, subcategory?}` in place (`category_source='manual'`); 400 unknown category, 404 not found/not visible, 409 concurrent change |
| PUT | `/feedback/{id}/dimensions` | Set `{dimensions?: {key: value\|null}, tags?}` (`dimension_sources[key]='manual'`); 400 unknown key/value, 404, 409 |

### Chat (chat_handler.py)
| Method | Path | Description |
|--------|------|-------------|
| GET | `/chat/conversations/_list[?kind=assistant\|chat]` | Caller's sessions, newest `updatedAt` first, ≤100, no message bodies |
| GET | `/chat/conversations/{id}` | Get session (`messages`, `page`, `pendingInterrupts` decoded) |
| POST | `/chat/conversations/{id}` | Save session; body `kind:'assistant'` (+ `baseRevision`) → validated JSON blobs, 400 on bad/mismatched id, 409 while the server run is live or its revision is newer, 413 over ~350 KB (no `kind` = legacy save) |
| DELETE | `/chat/conversations/{id}` | Delete conversation |
| PUT | `/chat/conversations/{id}/title` | Rename (title only; `custom_title` survives later saves and runs; 409 while a run is live) |
| POST | `/chat/conversations/{id}/cancel` | Stop `{runId}`: writes the `RUNCANCEL#{id}` marker (TTL 1 day) the running stream Lambda polls; it stops generating and saves the partial answer as `stopped` |

Every route is scoped to `USER#{cognito sub}` (`WS#{ws}#USER#{cognito sub}` for a request inside a workspace the
caller is a member of; docs/multi-workspace.md). The assistant itself streams at
`POST /chat/stream` (`voc-chat-stream`, TypeScript): AG-UI `RunAgentInput` in,
AG-UI events out; read-only server tools, human-approved client-tool writes. A persona focus group
(`forwardedProps.focusGroup`, `runtime/focus-group.ts`) replaces the model's own turn on a project page:
rounds of `consult_personas` calls (`focus_r{n}_…`), the moderator's follow-ups, a synthesis and CUSTOM
`assistant.focus_group` (docs/project-workspace.md → Persona focus groups).

**Server-side session persistence.** While a run streams, `voc-chat-stream` saves the
conversation (user turn + the in-progress answer, tool calls/results trimmed) to the
SAME assistant item, in the caller's own `USER#{verified sub}` partition (or theirs inside the workspace they are a
verified member of; enforced in
code: `lambda/stream/src/assistant/session/`), adding `run_id`, `run_status`
(`running|finished|failed|interrupted|stopped`) and `revision` (grows only). Writes are
throttled (every 2 s / 2,000 chars, at tool boundaries, at the end), ordered,
fire-and-forget, capped at ~350 KB, and the run completes without a client. GET/list
return `runStatus`/`runId`/`revision`; a `running` record older than
`STALE_RUN_SECONDS` (960) is dead. The SPA shows a reloaded running session as
"still generating" and polls GET until it ends. The server owns the answer: a POST
carries `baseRevision` (from the stream's `assistant.session` event or a GET) and is
refused **409** while the run is live or when the stored revision is newer; the SPA
then adopts the server copy. **Stop**: the browser's abort does not end the stream Lambda, so Stop
also calls `POST .../cancel {runId}`; the run polls that marker (`session/cancel.ts`, every 1.5 s),
aborts its Bedrock stream, starts no further turn and saves `stopped` with `metadata.voc.stopped` on
the answer (the SPA shows a Stopped marker, also after a reload). The last answer of a settled thread
has **Regenerate** (drops it and re-runs the question), also when the turn ends on a tool call; after Stop
the SPA sends no save of its own (it would be refused 409) and adopts the server's `stopped` copy. Every
user turn's `<context>` block names the page it was sent from. The assistant's page context carries the
Categories / Problem Analysis URL filters as `page.filters` (`PAGE_FILTER_KEYS`; values in the
`<context>` data block), and `search_feedback` takes an explicit `days`.
**Filter floor + chat scope** (docs/assistant-chat-scope.md): a /chat run also carries
`forwardedProps.scope = {filters?: <PAGE_FILTER_KEYS → string>, limit?: 1–1000}` (`chatScopeSchema`,
lockstepped; the SPA sends it from /chat only, from the filter panel above the composer). `page.filters`
and `scope.filters` intersect into a floor (`tools/server/feedback-floor.ts`) that `search_feedback`,
`list_feedback`, `get_urgent_feedback`, `get_entities` and `get_metrics` cannot widen: a model argument
outside it matches nothing, a filter a route cannot apply is refused; `limit` (default 1000) caps the
reviews one read uses. The panel's live count reads `GET /metrics/sentiment`.
**Mentions** (docs/assistant-mentions.md): on a project page the composer's `@` / `#` lists put
`forwardedProps.mentions = {personas?: [ids] | 'all', documents?: [{document_id, version?}], library?: [{item_id}]}`
(≤ 6 / ≤ 3 / ≤ 3, `mentionsSchema` in `lambda/stream/src/assistant/contract.ts`; a Documents Library `#slug` works on
every page, `runtime/library-mentions.ts`). Before the model's turn the stream runs a persona
round (`runtime/persona-round.ts`; with no project on the page it answers that there is none): one `consult_personas` call per persona (ids `mention_…`, one assistant
message, review only, grounded on the tagged documents), then a `<mentions>` data block for a short synthesis.
`consult_personas` takes `document_ids` (≤ 3). Persona results are stored JSON-safe (32,000 chars,
`session/persona-result.ts`, which the SPA imports through `@stream`), so the cards survive a reload.

### Integrations (integrations_handler.py)
| Method | Path | Description |
|--------|------|-------------|
| GET | `/integrations/status` | Integration status (admin) |
| GET | `/integrations/{source}/credentials` | The saved configuration values for the Settings form, `?keys=` (admin); a key the manifest marks `secret` is never returned |
| PUT | `/integrations/{source}/credentials` | Update credentials |
| GET, POST | `/integrations/{source}/apps` | A multi-instance plugin's app connectors (any signed-in user) / add or update one (admin; `mode`, `base_etag`, as `POST /scrapers`) |
| DELETE | `/integrations/{source}/apps/{app_id}` | Delete an app connector (admin) |
| GET | `/integrations/{source}/methods` | The reading method each review site was learned with, in the request's workspace (any member) |
| DELETE | `/integrations/{source}/methods/{domain}` | "Re-check methods" (admin): forget one site's method, so its next run tries the methods again |
| GET | `/sources/status` | Source schedule status |
| POST | `/sources/{source}/run` | Run a source's ingestor now (admin) |
| PUT | `/sources/{source}/enable` | Enable source (also closes a tripped circuit breaker) |
| PUT | `/sources/{source}/disable` | Disable source |
| POST | `/sources/{source}/reset` | Close a tripped circuit breaker without enabling the schedule (admin) |

`GET /sources/status` carries `circuit {tripped, tripped_at, failure_count, last_error (admins only)}` per source; the
breaker's state lives in voc-aggregates (`CIRCUIT#<plugin>` / `TRIPPED`). With `X-Workspace-Id` (8.00.00) each plugin
also carries `scheduled_run {status, started_at, completed_at, items_found, errors}`, its newest scheduled run in the
workspace (`WS#{ws}#SCHEDULED_RUN#<plugin>`, written by the ingestor, a day's `ttl`; `{status: never_run}` without one).
No breaker trip disables a schedule rule (8.00.00): only `PUT /sources/{source}/disable` does.

### Scrapers (scrapers_handler.py)
| Method | Path | Description |
|--------|------|-------------|
| GET | `/scrapers` | List scraper configs |
| POST | `/scrapers` | Save scraper config (admin); optional `radar_brand` (a Radar brand key) makes it a Radar source; `mode: create\|update`, required since 8.00.00 (400 `mode is required: 'create' or 'update'` without it; 409 an existing id / 404 a missing one) and an optional `base_etag` (409 stale; `GET /scrapers` adds a computed `etag`), the same on `POST /integrations/{source}/apps` (`shared/config_write_guard.py`, docs/scrapers.md → Write rules) |
| DELETE | `/scrapers/{id}` | Delete scraper (admin) |
| GET | `/scrapers/templates` | Get scraper templates |
| GET | `/scrapers/review-methods` | What the request's workspace learned of each review site: the method that reads it (`shared/web_review_methods.py`) |
| GET | `/scrapers/connectors` | iOS / Android app connectors and Web Reviews pages with their `radar_brand` (read-only, any signed-in user; the assistant's `list_scrapers` reads it, docs/radar.md) |
| POST | `/scrapers/{id}/run` | Trigger scraper run (admin) |
| GET | `/scrapers/{id}/status` | Latest run (errors redacted) |
| POST | `/scrapers/analyze-url` | AI selector detection (admin) → 202 `{success, job_id, status:'pending'}` (assist job, below) |
| GET | `/scrapers/jobs/{job_id}` | Poll an analyze-url assist job (its starter only; 404 otherwise) |

Every scraper write and analyze-url is admin-only (they write the
shared API-credentials secret, drive scheduled scraping and spend Bedrock); the reads stay open to
every signed-in user. MCP tokens and agents are never admin. See `docs/scrapers.md`.

**Assist jobs.** No model call sits on a 29 s REST path (the one-shot `POST /settings/model/test` aside). A
model-backed route does its 4xx checks
synchronously, then writes a pending row in voc-jobs (`lambda/shared/assist_jobs.py`, TTL 1 day),
async-invokes its API Lambda's 15-minute twin (`voc-projects-assist`, `voc-settings-assist`,
`voc-scrapers-assist`: same code and role, `lib/stacks/api-assist-workers.ts`) and answers **202**
`{success, job_id, status:'pending'}`. Poll until `status` is `completed` (`result`) or `failed` (`error`), for example:
`POST /settings/categories/generate` → `GET /settings/jobs/{job_id}`; `POST /scrapers/analyze-url` →
`GET /scrapers/jobs/{job_id}` (both owner-only, pk `ASSIST#{sub}`, `WS#{ws}#ASSIST#{sub}` in a workspace); and a
project's assists (`POST /projects/{id}/prfaq-autofill`,
`/documents/suggest-brief`, `/research/suggest-questions`, `/personas/{pid}/regenerate-avatar`,
`/documents/{doc}/persona-review`, `/documents/{doc}/revise-from-comments`, the prototype drafts and walkthrough
drafts, the Validate step's jobs) → `GET /projects/{id}/jobs/{job_id}` (pk `PROJECT#{id}`, view access;
`GET /projects/{id}/jobs` hides `assist_*`). The SPA polls via `frontend/src/api/assistJobs.ts`.

AI assistant on `/scrapers` (page kind `scrapers`, pack `scrapers`; all ADMIN-ONLY, dropped for non-admins
and refused before any card): read `analyze_scraper_url` (the stream's one read POST here,
`READ_POSTS` in `lambda/stream/src/assistant/tools/internal-api.ts`; it starts the assist job and polls
`GET /scrapers/jobs/{job_id}`, `tools/server/assist-job.ts`), client writes `create_scraper` /
`update_scraper` (→ `POST /scrapers`) and `create_app_connector` (→ `POST /integrations/{source}/apps`),
next to `run_scraper`. Deterministic approval cards (`frontend/src/assistant/approvals/previews/ScraperPreviews.tsx`).
A create never overwrites, and a stale update is refused. Bounds are lockstepped by `scraperSchemas.lockstep.test.ts`.
These tools are NOT on `/mcp/global`. Details: `docs/scrapers.md` → "With the AI assistant".
Plan mode adds to the `scrapers` pack: client write `run_source` (admin; → `POST /sources/{source}/run`,
`source` ∈ the plugins with a manual run), reads `get_source_run` (admin; the `SOURCE_RUN#{source}` row) and
`find_app_store_app` (Apple iTunes Search API; Google Play package names via web search); to the project pack `build_prototype`
(→ `POST /projects/{id}/build-prototype`, the route's own body names) and in `core` the reads
`plan_catalogue` / `plan_lookup` / `get_plan` and the client tools `propose_plan` (its card is the plan card; approve →
`POST /agents/plans`) and `cancel_plan`. None of them is on `/mcp/global`. See docs/assistant-plan-mode.md.

### Settings (settings_handler.py)
| Method | Path | Description |
|--------|------|-------------|
| GET | `/settings/brand` | The brand: with `X-Workspace-Id` the workspace's (`WS#{ws}#SETTINGS#brand`, any member); without it the deployment's (`SETTINGS#brand`, any signed-in user) |
| PUT | `/settings/brand` | Save it — with `X-Workspace-Id` the workspace's admins only (`require_settings_admin`, `shared/request_workspace.py`; the `admins` group grants nothing there); without it the deployment's `admins` (#242); the Admin page's brand form is read-only for non-admins |
| GET | `/settings/appearance` | The deployment's start theme `{default_theme}` (any signed-in user; no row or an unknown stored id = `kiro`; `shared/appearance_routes.py`, ids in `shared/appearance.py` mirror `frontend/src/theme/themeCatalog.ts`) |
| PUT | `/settings/appearance` | Set it `{default_theme}` — platform admins only, checked live (`shared/platform_admin_gate.py`; 403 for a plain admin); 400 unless one of `kiro\|nord\|dracula\|highcontrast\|quick`; answers `{success, settings: {default_theme}}` (aggregates `SETTINGS#appearance`/`config`; no `config_version` bump: no read depends on it). A person's own pick lives in the browser (`/account` → Preferences) |
| GET | `/settings/resolved-problems` | The problems marked resolved `{resolved: {key: {resolved_at}}}`, only those under the categories the caller may see. With `X-Workspace-Id`: the workspace's (`WS#{ws}#SETTINGS#resolved_problems`, any member; `shared/request_workspace.py`: the one 404 for a non-member); without it: the deployment's (`SETTINGS#resolved_problems`) |
| PUT | `/settings/resolved-problems` | Mark one `{key, resolved}`: with `X-Workspace-Id`, an editor or admin of the workspace (403 for a viewer; the role read fresh from the table); without it, any signed-in user on the deployment's row |
| GET | `/settings/model` | Per-surface model overrides (with `X-Workspace-Id` the workspace's own picks, `WS#{ws}#SETTINGS#model`, 8.00.00; without it the deployment's `SETTINGS#model`) + allowlist + `deployment_default` (the model pinned at deploy, `SETTINGS#model_default`, below every pick; null when unset) + `image_model: {id, label, region, avatars_enabled}` (the fixed persona-avatar model, `shared/image_model_status.py`) (any signed-in user — the agent detail Models tab reads it; NOT admin-gated, so that read keeps working for non-admins; the model check, `shared/model_pick.py`: each listed model carries its `line` and `rank` (1 the oldest of its line, the newest the highest); the lists hold only the usable models (a pass, a transient read or a quota not listed; with no check yet, another release's row, enforcement off or a cold container's unread row, every model); each surface's `default_id` is its Automatic as its calls resolve it (the legacy global pick, the pinned default or its own default, walked by the check) with `default_usable`; a pick that stopped passing has `fallback: {from, to, why}` (`why` for an admin only), and a legacy global pick or the pinned default that did `model_id_fallback` / `deployment_default_fallback` (their `to` the default surface's); `model_check: {read, enforced, this_release, checked_at, expired, under_way}`; the read starts a stale check for any reader with a worker twin, logged, and then says `under_way`; a PUT of a model the check fails lastingly is a 400 in its words, while enforced (the row unread: the verdicts this container last read decide)) |
| PUT | `/settings/model` | Set or clear one surface's model `{surface, model_id \| null}`, or the legacy global pick `{model_id \| null}` (admin; an allowlisted model; with `X-Workspace-Id` the workspace's admins acting for themselves, `require_settings_admin`, on its own picks; `shared/model_picks.py`) |
| POST | `/settings/model/test` | Test one model `{model_id, probe?: basic\|json\|tools}` (admin; 400 unless allowlisted or the image model; json and tools for a Claude model only): ONE minimal Converse to exactly that model, no fallback (the image model: ONE small image, nothing stored, a few cents) → `{model_id, invoked_id, probe, status: available\|no_access\|not_in_region\|no_capacity\|throttled\|not_ready\|unavailable\|probe_failed\|error, ok, latency_ms, message, quota, checked_at}` (`shared/model_capacity.py`; `probe_failed`: the answer was not the object `{"ok": true}` or no call of the probe's tool) |
| GET | `/settings/model/capacity` | Every allowlisted model's tokens-per-minute quota from Service Quotas `{models: [{model_id, label, quota, access}], image: {…image_model, access: {status: available\|no_access\|not_subscribed\|not_in_region\|unknown, …}, quota: {name, value, unit: 'requests_per_minute'}\|null, quota_state: fresh\|stale\|pending\|unknown}}` (admin; no model call; each model's `access` = its agreement, read live with GetFoundationModelAvailability in the app region like the image row's, `shared/model_agreements.py`; stored in aggregates `SETTINGS#model_quotas`, 10 min in memory; older than 1 h it answers at once with `quota.stale: true` while the `voc-settings-assist` twin re-reads it by quota code (async `model_quota_refresh`); also stale on a Service Quotas throttle; the image quota lives in `SETTINGS#image_model_quota`, refreshed by the twin via `image_model_quota_refresh` — docs/deployment.md) |
| GET | `/settings/model/check` | Which models this deployment can call `{checked_at, release, under_way, expired, quotas_read, models: [{model_id, family: claude\|agent\|web_search (empty for a malformed stored entry, status malformed), passes, status, why, carried, last_failure: {status, why, at}\|null}]}` (the offered models' order; `passes`: a call may run the model (a transient read, a second in a row too, and a quota not listed pass; a transient entry's `why` says it is usable meanwhile); `last_failure`: the last lasting failure kept as history over a transient read; `expired`: the last full check is past its day and the claim's cap) (admin; `shared/model_check.py`; one row, aggregates `SETTINGS#model_check`; a Claude model passes with access `available` and a tokens-per-minute quota above 0, a GPT model of the web search surface on its probe's `ok`; each check re-reads the quotas and the access first; a stale check (none yet, another release's, one of other models than those offered now, a full check 24 h old (`full_at`, which a retry keeps), or 1 h old holding a transient read: a Claude model's every hour, a GPT model's probe once) read here or by any picker load (`GET /settings/model`) starts a new one in the `voc-settings-assist` twin (async `model_check`, the event naming the starter's release and claim: the twin runs only its own release's), its reader's kind (`admin` or `member`, never their id) kept as the starter, one at a time per deployment and never over a check that landed after the read) |
| POST | `/settings/model/check` | Check again: start the model check now → 202 `{status: started}`, 409 `{status: under_way, reason}`, 503 `{status: not_started, reason}` (admin; each ask an `AUDIT#model_check` row: who, when, the release, the outcome; a start's is written before the check is handed over, and a failed hand-over adds a `not_started` row) |
| GET | `/settings/categories` | Get category configuration. With `X-Workspace-Id`: the workspace's own (`WS#{ws}#SETTINGS#categories`, any member; owners in full for its admins only; none until it saves some, never the deployment's; the one 404 for a non-member); without it: the deployment's |
| PUT | `/settings/categories` | Save category configuration — admin-only (with `X-Workspace-Id` the workspace's admins, `require_settings_admin`, onto its own row; without it the deployment's `admins`); categories carry `product` + `owners` |
| POST | `/settings/categories/generate` | AI-generate categories — admin-only (Bedrock spend, #242); the AI panel is hidden for non-admins. 202 + assist job (see Scrapers → Assist jobs) |
| GET | `/settings/jobs/{job_id}` | Poll a categories assist job (its starter only; 404 otherwise) |
| POST | `/settings/form-drafts` | Start a feedback form's AI draft `{description, language, channel, base_form?, instruction?, retired_ids?}` → 202 assist job (any signed-in user; with `X-Workspace-Id` the workspace's editors and admins, the job its own; 20 per person per hour). Served here, not by the forms Lambda (it serves the public widget routes) — docs/feedback-forms.md "AI drafts" |
| GET | `/settings/form-drafts/{job_id}` | Poll one of the caller's AI drafts, in the scope it was started in (404 otherwise; the job notice wakes it) |
| POST | `/settings/form-reports` | Start a form report's AI summary `{form_id, filters?}` (8.00.00: an older client's `answers` and `last_response_at` are ignored; any other field is a 400; `shared/forms_v2_report_ai.py` `validate_start`) → 202 assist job (gated as Results: with `X-Workspace-Id` the workspace's editors and admins, only one of its forms; 20 per person per hour); the worker reads the stored answers through the forms API as the starter (`shared/forms_report_answers.py`, the settings role's invoke of `voc-feedback-form-api`) and stores `FORMREPORT#{form_id}#{report_id}` (labels and ids only) — docs/feedback-forms.md "The AI summary" |
| GET | `/settings/form-reports/{job_id}` | Poll one of the caller's AI summaries, in the scope it was started in (404 otherwise) |
| GET | `/settings/app-feedback` | In-app micro-feedback's settings `{enabled, form_id, actions, updated_at, tag, form, active}` (any member; any signed-in user without a workspace; off by default; `shared/app_feedback_routes.py`) — docs/micro-feedback.md |
| GET | `/settings/adoption` | The leadership view's time-saved baselines `{baselines: {type: {hours, saved}}, defaults, note, updated_at, max_hours, max_note_chars}` (the scope's admins, never a delegated caller; `shared/adoption_routes.py`) — docs/leadership-view.md |
| PUT | `/settings/adoption` | Set them `{baselines?: {personas\|research\|prfaq\|prd\|prototype: 0-200 hours \| null}, note?}` (`require_settings_admin`, never a delegated caller); `SETTINGS#adoption` / `WS#{ws}#SETTINGS#adoption` `config` with `updated_by`, `updated_at`, `reason` |
| PUT | `/settings/app-feedback` | Choose the form and the actions `{enabled?, form_id?, actions?}` (`require_settings_admin`, never a delegated caller): the form must be the scope's (404) and fit, made from the In-app micro-feedback template (400 `app_feedback_form_unfit` with `problems`); on needs a form (400 `app_feedback_form_required`); `SETTINGS#app_feedback` / `WS#{ws}#SETTINGS#app_feedback` `config` |
| POST | `/settings/categories/reprocess` | Start a reprocess job `{mode: processed\|raw\|dimensions, days \| date_from/date_to, date_basis?, sources?, categories?, include_manual?}` (≤ 50 sources / categories; a source slice is a Scan filtered on `source_platform`) or resume one `{resume: <job_id>}` (a `partial` job, from its cursor, one resumer at a time; a failed or cancelled resumer hands it back) (admin) → 202 `{job}`, 409 if one is active or the job is not resumable, 404 unknown job (docs/categories.md). With `X-Workspace-Id`: the workspace's own job (`require_settings_admin`: its admins, never a delegated caller; the one 404 for a non-member), its row and lock in `WS#{ws}#JOB#category_reprocess`, one per workspace, replaying its reviews only with its own categories and dimensions; without it the deployment's |
| GET | `/settings/categories/reprocess` | Latest reprocess job (`resumable`, `resumed_from` / `resumed_by`, `config`, `raw_fallback_sources`; the `resume_from` cursor stays server-side; a cancelled / failed resumer also names `resumable_job_id`), and (8.00.00) `sources`, the scope's known source ids a slice may name (`null` when unread). With `X-Workspace-Id` the workspace's own latest job and sources, for its admins or a platform admin who entered it |
| POST | `/settings/categories/reprocess/{job_id}/cancel` | Cancel a reprocess job (with `X-Workspace-Id` only one of that workspace's: another workspace's id is the 404 of an unknown one) |
| GET/PUT | `/settings/dimensions` | Dimensions config (GET any user, PUT admin; with `X-Workspace-Id` the workspace's own row, any member reads, its admins write); the built-in `feedback_type` (`shared/feedback_types.py`) is listed first with `builtin: true` and never stored — docs/dimensions.md |
| GET/PUT | `/settings/sources` | Source profiles (admin full; others `{id, label, restricted}`; PUT admin; with `X-Workspace-Id` the workspace's own row for its admins, and a workspace profile sets no `retention_days` or `radar_brand`, 400) — docs/source-policies.md |
| POST/GET | `/settings/erasure` | Start an erasure `{field, value, source?, legal_basis}` → 202 `{job}` (async `voc-retention`; value only hashed; `legal_basis` required, ≤ 300 chars, 400 otherwise, kept on the job, audit row and tombstones) / list `{jobs, sources}` (admin; a job shows `legal_basis`, `deleted_radar_items`, `artifacts_marked`, `files_needing_review` and `files_not_checked`, each `{count, keys, more}`). `field: 'source'` = delete all data from one source: `{value: <source id>, confirm: <same id>}`, 400 on a confirm mismatch or an unknown source (not a profile and no `METRIC#daily_source#` row), 409 while an erasure of that source is live (conditional `SRCLOCK#{source}` lock row, released by the worker); deletes its items by `source_platform`, its Radar reviews, its whole-file uploads and everything under `raw/{source}/` (docs/source-policies.md → Delete all data from a source) |
| POST | `/settings/erasure/{job_id}/resolve-participants` | Resolve a completed erasure's unfinished participants part `{reason}` (8.00.00; admin, in a workspace its member admins, never a delegated caller; the reason under the legal basis's rules) → `{success, job_id, participants_resolution: {by, at, reason}}`: recorded first (`AUDIT#erasure_resolutions` / `{job_id}`, a workspace's `AUDIT#WS#{ws}`), the job's legal basis kept; 404 another scope's job, 409 `already_resolved` / `not_resolvable` (`lambda/shared/erasure_resolution.py`) |
| POST | `/settings/erasure/agent-memory-lift` | Lift a person's refusal to the engineering agents' memory `{email, reason}` (8.00.00; the deployment's admins its deployment-wide tombstone, in a workspace its member admins its own; never a delegated caller) → `{success, lift}`: recorded first (`AUDIT#erasure_resolutions`, a workspace's `AUDIT#WS#{ws}`), then one create-only row `AUDIT#tombstone_lift#agent_memory_person` in voc-engineering; no tombstone changes, a later erasure refuses again; 404 no verified account / no refusal / no engineering agents, 409 `already_lifted` (`lambda/shared/erasure_lift.py`, `agent_memory_lifts.py`) |
| GET | `/settings/my-onboarding` | The caller's onboarding-buddy preference `{state, hidden_until, visible, start_page, guide, subscribe_prompt, dismissed_decision_runs, playbook, playbook_done}` + first-run `signals` and the chosen role playbook's server signals (`objectives_set`, `feedback_form_configured`, `form_test_response`; whether the brief is on, `brief_subscribed`, is the browser's own evidence), in the request's scope (self only; it resolves `X-Workspace-Id`: a workspace's own partitions, the deployment's without it), but for `objectives_set`, which reads the row `PUT /settings/my-context` writes (the person's `WS#{ws}#USERCTX#{sub}` once the projects' switch is on, else their deployment `USERCTX#{sub}`, in a workspace too; `shared/onboarding.py`) — docs/playbooks.md |
| PUT | `/settings/my-onboarding` | Set `{state?: active\|hidden\|dismissed\|skipped, start_page?: home\|dashboard, guide?: open\|skipped, subscribe_prompt?: shown\|dismissed, dismiss_decision_run?: <run id>, playbook?: product\|scrum_master\|qa\|engineering\|null, playbook_done?: [step ids]}` (`subscribe_prompt` and `dismiss_decision_run` close Home's subscribe and agent-decision cards; `playbook_done` is the full list of the steps ticked by hand, which replaces the stored one) — only the named fields change (`hidden` = one-day snooze, server clock; `skipped` = the checklist stays on Home collapsed; `guide: skipped` = "How it works" starts collapsed; `start_page: dashboard` = opening the app lands on the dashboard) |
| GET | `/settings/my-decision-email` | The caller's own agent decision email `{available, enabled, language, updated_at}` (8.00.00, G258; `shared/agent_decision_mail_routes.py`): in the request's scope (`X-Workspace-Id`: the workspace's `WS#{ws}#AGENTMAIL` / `USER#{sub}`; without it the deployment's `AGENTMAIL`); `available` false without `-c emailFrom`; never a delegated caller (403) — docs/autonomous-agents.md "Email when a run waits" |
| PUT | `/settings/my-decision-email` | Set `{enabled?, language?}` (one of the 9 UI languages): self only, 403 without `-c emailFrom` or for a delegated caller; off by default, turning it off keeps the row. Who is emailed is decided at each send by the Home card's rule (the scope's admins, else the agent's owner), re-checked in Cognito, once per run, at most 10 a day (`voc-agent-decision-mail`) |
| GET/PUT | `/settings/company-context` | The company vision and objectives (GET every signed-in user, PUT admin); in a workspace its own row once the projects' switch is on (`CONTEXT_ROUTES`, `_context_scope`), the deployment's before — docs/company-context.md |
| GET/PUT | `/settings/my-context` | The caller's own objectives and KPIs (self only; in a workspace, their own there once the projects' switch is on) |
| GET/PUT | `/settings/design-system` | Tokens, guidelines, references and integration status (GET every signed-in user) / replace tokens, guidelines and logo (admin; in a workspace its admins, its own row once the projects' switch is on) |
| POST | `/settings/design-system/logo` | A logo upload: `{content_type, size_bytes}` → 201 `{upload}`, a presigned PUT (admin) |
| PUT | `/settings/design-system/integrations` | Set or clear the Figma and GitHub tokens (admin, write-only) |
| POST | `/settings/design-system/references` | Add a reference, an upload (201 with a presigned PUT) or a website (admin) |
| DELETE | `/settings/design-system/references/{ref_id}` | Remove a reference (admin) |
| POST | `/settings/design-system/references/{ref_id}/refresh` | Read and summarise it again in the background → 202 (admin); an upload's upload-complete call (after its presigned PUT), `409` `not_uploaded` with the reference failed when its file is not in the bucket |
| POST | `/settings/design-system/references/{ref_id}/apply` | The design system merged with a reference's extracted design, as a draft: nothing is saved (admin) |
| POST | `/settings/design-system/references/{ref_id}/logo` | A reference's logo candidate put into the draft `{logo_id, logo_url}`: nothing is saved (admin) |
| GET/PUT | `/settings/my-briefing` (+ `GET …/brief`, `POST …/refresh`, `PUT …/cards`) | The caller's morning brief: preferences (email only to their own verified address), the newest brief, a rebuild now, cards marked seen / dismissed / acted (self only); with `X-Workspace-Id` the caller's rows in that workspace (`WS#{ws}#BRIEF`, any member, 8.00.00), without it the deployment's |
| GET/PUT | `/settings/email-inbox` | The inbound email intake: deployed or not, its addresses, caps and today's counters / set the caps `{daily_cap, sender_daily_cap, daily_model_calls}` and, in a workspace, `address_enabled` (admin; in a workspace its admins) |
| GET/PUT | `/settings/retention-windows` | The platform's retention windows `{windows: [{id, retention_days, retention_legal_basis}]}`, which every scope's items take (the deployment's admins, and for the PUT once any workspace exists a live platform admin too; 400 with `X-Workspace-Id`, 403 for a delegated caller; 503 `RetentionDefaultsMissing` before its upgrade step wrote the row, 503 `WindowsMoving` while it moves them; `shared/retention_windows_routes.py`) |

Every mutating route in `lambda/api/*_handler.py` is listed as ADMIN_ONLY (structurally gated by
`require_admin`, a helper reaching it, or an admin middleware) or OPEN_BY_DECISION (with its reason) in
`lambda/api/test/test_route_admin_gates.py`; a new unclassified route fails that test (#242). Its
PLATFORM_ADMIN_ONLY table pins the routes that also call `require_platform_admin` (`shared/platform_admin.py`,
which also holds the live check, `is_live_platform_admin`): `PUT /users/{username}/platform-admin`,
`POST /platform/workspaces` and `GET /platform/workspaces` (the last in ADMIN_ONLY_READS),
`POST /platform/workspaces/{ws}/delete/cancel` and `…/delete/resume`, `GET /platform/workspaces/{ws}/delete` (8.00.00, in
ADMIN_ONLY_READS), `GET /platform/costs`, a trial's `POST /platform/workspaces/{ws}/trial/extend`
and `…/trial/convert`, and the writes of what every
workspace shares, `PUT /settings/appearance` and the three alert writes, whose live check is
`require_live_platform_admin` (`shared/platform_admin_gate.py`). Its WORKSPACE_ADMIN_ONLY
table pins the routes gated by the caller's role in the workspace (`require_workspace_admin`, `shared/workspace.py`):
`POST /me/workspaces/current/members`, `PUT /me/workspaces/current/members/{sub}`,
`PUT /me/workspaces/current/plugins/{plugin_id}`, `PUT /me/workspaces/current` (the rename), `POST /me/workspaces/current/delete`, `POST /me/workspaces/current/export` and `POST /me/workspaces/current/export/link` (the delete's and the export's, each
resolving the role from the table, never the warm cache); its WORKSPACE_ADMIN_ONLY_READS table pins
`GET /me/workspaces/current/export` (the same gate, the role from the warm 30 s membership cache, as the other
reads); the member `DELETE` is OPEN_BY_DECISION (a member leaves; removing
someone else calls the gate first), and so is `PUT /settings/resolved-problems` (an editor or admin of the
workspace, `require_workspace_writer` in `shared/request_workspace.py`; without a workspace, every signed-in user).
Every route of the API is in exactly one table of `lambda/api/test/test_cross_workspace_routes.py`: workspace-scoped (it resolves the workspace first, with its
two-workspace case in `cross_workspace_worlds.py`, and the suite expects the one 404 for another workspace's ids),
by design, or behind the projects switch (`cross_workspace_pending.py`, whose cases with the switch on are
`test_cross_workspace_switch_on.py`'s). A route anywhere in `lambda/` (on any router) that reaches
`resolve_workspace` through helpers in any module must be workspace-scoped; an unclassified route fails the suite.

### Users (users_handler.py)
| Method | Path | Description |
|--------|------|-------------|
| GET | `/users` | List Cognito users (each with `groups` and `platform_admin`) |
| POST | `/users` | Create user |
| PUT | `/users/{username}` | Update user |
| PUT | `/users/{username}/group` | Set the role `{group: admins\|users}` (admin) |
| PUT | `/users/{username}/enable`, `/users/{username}/disable` | Enable / disable the account (admin) |
| DELETE | `/users/{username}` | Delete user (409 own account / the last enabled admin / the last enabled platform admin, like `PUT …/group` to non-admin and `PUT …/disable`: `shared/user_admin_guard.py`, docs/account-vs-admin.md → Users). On a platform admin, this, `PUT …/group`, `…/enable`, `…/disable` and `POST …/reset-password` are 403 unless the caller is a platform admin; a demotion to `users` also revokes `platform-admins`, and a demotion or delete of a platform admin is audited as a revoke. A delete first removes the user's workspace memberships (each audited, one transaction per workspace), before the Cognito account; 409 when the user is the last admin of a workspace, unless the caller is a platform admin (docs/multi-workspace.md → Invites) |
| POST | `/users/{username}/reset-password` | Reset password |
| PUT | `/users/{username}/platform-admin` | Grant or revoke `platform-admins`: `{platform_admin: true\|false}` (platform admins only, 403 for a plain admin; a grant only to an admin, else 400; a revoke that would leave no enabled platform admin, the caller's own included, 409; unchanged = no write). Each grant and revoke first writes `AUDIT#platform-admins` / `{iso}#{random}` in `voc-aggregates` (docs/multi-workspace.md → Control plane) |
| GET | `/users/{username}/category-access` | A user's category access (admin; with `X-Workspace-Id` a member's in that workspace, its admins acting for themselves, `require_settings_admin`, the row `WS#{ws}#CATEGORY_ACCESS`) |
| PUT | `/users/{username}/category-access` | Set it: `{categories: ['*'] \| [names], sources?: ['*'] \| [ids] \| null}` (admin, or with `X-Workspace-Id` the workspace's admins on its own row; omitted = unchanged, null = default rule) |
| PUT | `/users/{username}/flags` | `{fallback_owner?, memory_reviewer?, ai_mode?: human_driven\|ai_assisted\|ai_driven, ai_writing_prfaq?, ai_writing_prd?}` (admin; the way of working is its own row `USERFLAGS#{sub}`/`ai_mode`, docs/ways-of-working.md) |
| GET | `/users/me/ai-mode` | The caller's own way of working `{mode, ai_writing_prfaq, ai_writing_prd}` (any signed-in user, no-store; no row = `ai_driven`) |
| PUT | `/users/me/ai-mode` | `{ai_mode}`: an administrator sets their own way of working (admin acting as themselves; the unlocks kept as stored) |

AI assistant on `/settings` (page kind `settings`, pack `settings` — an ADMIN-ONLY pack, dropped for a caller who
administers neither the request's scope nor the user directory; every tool below is also on the per-tool admin lists
and refused before any card, the user directory's (`list_users`, `create_user(s)`, `update_user`) by the `admins`
group in every scope, `get_user_access` by the scope's admin, `set_user_access` by both: `holdsAdminFor` in
`lambda/stream/src/assistant/contract.ts`): reads
`list_users` (→ `GET /users`; no `sub`, no flags reach the model) and `get_user_access`
(→ `GET /users/{username}/category-access`), client writes `create_user` (→ `POST /users`; Cognito emails
the temporary password), `update_user` (name → `PUT /users/{u}`, role → `PUT /users/{u}/group`, enabled →
`PUT /users/{u}/enable|disable`, applied in that order and stopped at the first failure) and
`set_user_access` (→ `PUT /users/{u}/category-access`). The stream Lambda invokes `voc-users-api` as the
caller (env `USERS_FUNCTION`), so the routes' `require_admin` holds for the reads too. Refused before a card: a
duplicate email, an unknown username, the caller's own role or enabled state, an access rule for an
administrator, an unconfigured category or source; the SPA re-checks on approve (duplicate email, a user or
grant that changed since the card was shown — fingerprints on the shown record). NOT tools: deleting a user,
password resets, user flags → Administration → Privacy & access → Users. Not on `/mcp/global`. Deterministic cards in
`frontend/src/assistant/approvals/previews/UserPreviews.tsx`; bounds lockstepped by `userSchemas.lockstep.test.ts`.

### Feedback Forms (feedback_form_handler.py)

Every route requires Cognito **except** the four marked public, which the
embeddable widget calls from the customer's own site.

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/feedback-forms` | Cognito | List all forms; also the MCP tool `forms_list` |
| GET | `/feedback-forms/{id}` | Cognito | One form, as the list shows it, with its `response_count` and `can_delete_test_responses`; also the MCP tool `forms_get` |
| POST | `/feedback-forms` | Cognito | Create form (`imported: {from, at, filename}`: an imported form, Off for good, no public link) |
| PUT | `/feedback-forms/{id}` | Cognito | Update form (`expected_write_count`; `removes` on an answered form; an old client's `expected_revision` ignored) |
| DELETE | `/feedback-forms/{id}` | Cognito | Delete form |
| GET | `/feedback-forms/{id}/submissions` | Cognito | Read submitted feedback |
| GET | `/feedback-forms/{id}/stats` | Cognito | Submission count + average rating |
| GET | `/feedback-forms/{id}/results` | Cognito | Per-question results and the drop-off funnel, with the Results filters; no segments (the report's `group_by`); also the MCP tool `forms_get_results` |
| GET | `/feedback-forms/{id}/responses` | Cognito | The responses, paged, or as CSV (`format=csv`; `include_test=only` for the Test tab); also the MCP tool `forms_get_responses` (JSON only, never the CSV) |
| DELETE | `/feedback-forms/{id}/responses?test=true` | Cognito | Delete the form's test responses (an admin or the form's creator; recorded first) |
| POST | `/feedback-forms/{id}/test-link` | Cognito | Issue or rotate the test link and set its `link_enabled` / `record` (admins; the only answer with the token) |
| POST | `/feedback-forms/{id}/daily-limit` | Cognito | Raise the form's daily response cap `{daily_limit: 10000–100000 \| null}` (admins acting as themselves; 8.00.00, `shared/form_submission_cap.py`); every signed-in form read shows `daily_limit` |
| POST | `/feedback-forms/{id}/import` | Cognito | An imported form's rows `{rows (≤ 5,000), mapping, date_order?, offset?, dry_run?, file \| file_key}` → `{accepted, refused, refused_count, run_id, raw_s3_key}`: types and ranges checked, never the logic path; queued as responses with their own dates; the file kept write-once (admins acting as themselves; docs/import-wizard.md) |
| GET | `/feedback-forms/{id}/report` | Cognito | The form's report: KPIs, heatmaps, segments, themes with real quotes, the AI summary (every member reads it, as Results; 8.00.00); also the MCP tool `forms_get_report` (the AI summary only on its own view) |
| GET | `/feedback-forms/{id}/compare` | Cognito | The form beside up to 10 of the scope's forms (`with`), each split by `by=hidden.<id>` when asked (as Results; `by` without `with` is a 400) |
| GET | `/feedback-forms/{id}/config` | **public** | Form config for the widget |
| POST | `/feedback-forms/{id}/submit` | **public** | Submit feedback |
| POST | `/feedback-forms/{id}/events` | **public** | The widget's funnel beacons (`opened`, `left`), apart from submit |
| GET | `/feedback-forms/{id}/iframe` | **public** | Iframe embed variant |

> **Rate limits on the four public routes** are stage method settings in
> `api-gateway.ts`, and are EXTERNALLY OBSERVABLE to anyone embedding the widget:
>
> <!-- LOCKSTEPPED against the stack by `the public feedback-form routes` in
>      voc-datalake/lib/stacks/api-stack.test.ts, which parses every line below
>      that names a route and states a rate. Write a pair as `<rate> rps / <burst>`
>      or `<rate> req/s, burst <burst>`; the burst must sit immediately after the
>      `/` or the `, burst `, so `(burst N)` will not parse. Prose about throughput
>      is not judged — only digits immediately before a per-second unit are. -->
>
> | Route | Rate / burst | Why |
> |---|---|---|
> | `POST /submit` | **20 rps / 40** | Each submission enqueues a record that drives Comprehend, Translate and a Bedrock invocation in the processor — a per-request model call against a shared quota. The in-app micro-feedback posts here too, so its thumbs share this budget with every form's respondents; a throttled answer is a 429, listed in Administration → System → Logs (warnings). Each form also takes at most 10,000 responses a UTC day, or the cap an admin raised it to (at most 100,000, `POST /feedback-forms/{id}/daily-limit`) (`lambda/shared/form_submission_cap.py`, 429 `form_daily_limit`, which the widget shows) |
> | `GET /config`, `GET /iframe` | **100 rps / 200** | Fetched on every page load of every embed; cheap (one `get_item`, and a static HTML render, respectively) |
> | `POST /events` | **100 rps / 200** | The widget's funnel beacons, at most two per visit: page-view demand, one or two `UpdateItem`s each, never a model call; a 429 costs one funnel count |
>
> The method-setting keys spell the variable `{form_id}` — the resource is created
> as `addResource('{form_id}')`, so that is the path to look for in the template,
> even though the table above uses `{id}` for brevity like the rest of this file.
>
> These six numbers are PINNED against the synthesized template by a lockstep case
> in `api-stack.test.ts`, so tuning them in `api-stack.ts` without updating this
> table fails the CDK suite. The stack is the source of truth.
>
> A method setting is keyed by PATH with that variable left as-is, so each ceiling is
> shared across **every form in the deployment and every caller** — not per form
> and not per client. 100 rps is therefore the aggregate widget page-view rate a
> deployment supports.
>
> Above it, **each of the first three fails differently and none names the limit**
> (a throttled `POST /events` beacon only costs a funnel count), so a
> busy embed is fixed by raising the number rather than widget-side: `GET /config`
> is asked again after 1, 3 and 9 seconds (with jitter; the gateway 429 carries the
> deployment's frontend origin, `*` only in dev, so the widget sees it as a failed
> fetch; init option `retryDelays`), then renders "Couldn't load this form.";
> `POST /submit` shows an inline "Failed to submit. Please try again."
> notice (an alert region beside the arrows; the API's own reason when it gave one)
> and is retryable with the typed feedback kept; `GET /iframe` runs no widget code at
> all (the browser navigates to it directly), so it is a raw API Gateway error page
> inside the customer's iframe; its 200 page is kept 5 minutes by the visitor's
> browser (`Cache-Control: private, max-age=300`), so reloads spend less of the
> ceiling. With alerting on, the `api-4xx-rate` alarm watches the API's 4XX share
> (a 429 is one; lambda/shared/ops_alerts.py).
> `GET /voting-sessions/{session_id}/config` carries 20 rps / 40 for a different
> reason (a room is bounded by `MAX_BALLOT_CAP`), and its sibling
> `POST /voting-sessions/{session_id}/submit` carries 20 rps / 40 on that same reasoning.
> `GET /voting-sessions?row_id=` (Cognito, VIEW on the row's project) returns a Prioritization row's
> one open room vote, or null; opening a vote while one runs returns that vote.

> There is no `/feedback-form/*` (singular) API. These routes are declared
> **explicitly** in `api-routes.ts` rather than behind a `{proxy+}`, so adding a
> route to the handler also requires wiring it there. That is deliberate: a
> proxy without `defaultMethodOptions` defaults to `AuthorizationType: NONE`,
> which is how form update/delete and submission reads were once public.
> `api-stack.test.ts` asserts the handler and stack stay in step, and that only
> the four public form routes are unauthenticated (the API's whole list: API Endpoints → Unauthenticated routes).

> **Who may do what** (8.00.00; docs/feedback-forms.md → Access to form management, tests in
> `lambda/api/test/test_feedback_form_access.py`): outside a workspace any signed-in user creates a form (and is its
> creator) and reads every form within their category and source access; the deployment's `admins` (acting as
> themselves) or the form's creator change or delete it. Inside a workspace any member reads, its editors and admins
> create and change, its admins or the creator delete. The test link and imports are admins'. A reader who may not
> change the form reads its responses' contact details through the `feedback_form` source's PII policy.

### Projects (projects_handler.py)

Per-project access (`lambda/shared/project_access.py`): `public` = every
signed-in user views + edits; `private` (the default for new projects) = owner,
invited `editor`/`viewer` members and `admins` only. Unowned legacy projects read
public; only admins manage them. A caller without view gets 404 (no existence
leak). Default level per route: GET = view, other methods = edit; the routes
marked manage are owner/admin only. Stream chat and MCP tokens act as the calling
user (tokens as their minter, never admin, capped at editor).

On a project the caller can only view, the assistant drops the project write
tools and refuses a project write aimed at it before any approval card; REST
re-checks edit on approval. Sharing/visibility/membership/ownership are never
assistant tools.

PR/FAQ and PRD AI writing also follows the person's way of working with AI
(Human-driven / AI-assisted / AI-driven, `shared/ai_writing.py`, docs/ways-of-working.md):
generate, pursue, merge into prfaq/prd, prfaq-autofill and suggest-brief are 403 unless
allowed; an agent / plan step / MCP token (autonomous) also needs AI-driven for the
project owner, and for PUT/restore of a PR/FAQ / PRD. The assistant coaches instead of
writing for a Human-driven person.

Owner and member `email` (and `owner_email`) appear in project list/get and
`GET /projects/{id}/members` only for `can_manage` callers (owner/admin).

| Method | Path | Description |
|--------|------|-------------|
| GET | `/projects` | List projects the caller can view; `?ids=a,b` (≤ 200) → `{details: [{project, documents}]}` for the viewable ones (Prioritization's one-call read; unviewable/missing ids are simply absent) |
| POST | `/projects` | Create project (caller becomes owner; default private) |
| GET | `/projects/{id}` | Get project with personas/documents and members; `methodology` = per-step missing upstream steps (`shared/methodology.py` overview, docs/project-workspace.md → Methodology) |
| PUT | `/projects/{id}` | Update project |
| DELETE | `/projects/{id}` | Delete project (manage) |
| POST | `/projects/{id}/personas/generate` | Generate personas from feedback; `keep_existing_personas: true` or absent adds next to the existing ones (name clashes dropped), only `false` replaces them (absent replaced before 8.00.00) (docs/persona-generation.md) |
| POST | `/projects/{id}/personas/{persona_id}/promote` | Copy a persona into the company library (edit + admin) → 201 `{success, persona}` |
| GET | `/projects/{id}/personas/copy-sources` | The company library + the OTHER projects the caller owns or is a member of, with personas (view) |
| POST | `/projects/{id}/personas/copy` | Copy `{source: {scope: company} \| {scope: project, project_id}, persona_ids: [1–20]}` in (edit) → 201 `{success, personas}`; notes never copied, avatars copied |
| POST | `/projects/{id}/feedback-preview` | The persona / research wizards' live count `{sources, categories, sentiments, days, date_basis, mode: estimate\|exact, purpose: personas\|research}` → `{matched, matched_is_lower_bound, estimated, sample_limit}`: exact = the generation's own read (20 s budget, then a lower bound), estimate = a scaled feedback-id-index sample; cached 5 min per project + selection + scope (`shared/persona_feedback_preview.py`, docs/project-workspace.md) |
| PUT | `/projects/{id}/personas/{persona_id}/protection` | `{protected: bool}` (400 otherwise, 404 unknown persona): a replace regeneration keeps a protected persona and tells the model about it (`shared/persona_replace.py`) |
| POST | `/projects/{id}/personas/evidence-pack` | A read (view; the stream's focus groups through their read-only invoker): `{persona_ids: [1–6], question?, limit?: 0–8}` → `{personas: [{persona_id, name, evidence: [{feedback_id, text, verbatim, source_platform, category, sentiment_label, date, origin: cited\|refreshed\|fresh}], fresh_since, fresh_capped}], missing_persona_ids, limit}`, every review admitted by the caller's category and source access, its stored text (the source's PII policy as applied at ingestion), never its author (`shared/persona_grounding.py`, docs/project-workspace.md → Persona focus groups) |
| GET | `/projects/{id}/personas/{persona_id}/evidence-freshness` | `{persona_id, since, count, count_is_lower_bound, refreshed_at, updates}`: the matching reviews since the persona was generated that it does not hold yet, of those the caller may see (view) |
| POST | `/projects/{id}/personas/{persona_id}/evidence/refresh` | Append the newest matching reviews (at most 8) to `evidence_updates` `{at, by: {sub, kind}, reason: manual_refresh, feedback_ids}` (at most 20 entries) and set `evidence_refreshed_at` (edit); nothing new writes nothing (`added: 0`); a concurrent refresh is 409; the persona's text is never rewritten |
| GET | `/projects/{id}/personas/{persona_id}/voice-sessions` | The voice offer (view; with the voice personas, on by default where Nova Sonic runs, `shared/voice_session_routes.py`, docs/voice-personas.md): `{enabled, voice_id, voice_gender, languages: {supported, unsupported}, session_minutes, minutes_left, sessions_left_today, estimated_cents_per_minute}`; `{enabled: false}` without the flag |
| POST | `/projects/{id}/personas/{persona_id}/voice-sessions` | Start a voice session (edit; a person acting for themselves, never an MCP credential or an agent) `{consent: true, language?}` → 201 `{session_id, connect_url (a SigV4-presigned wss:// URL to the relay runtime, 60 s, the session id and the project scope signed), expires_in: 60, minutes_left, session_minutes, voice_id, voice_gender, languages, estimated_cents_per_minute}`; 400 `consent_required`, 404 `voice_off`, 409 `budget_exhausted`, 429 `rate_limited` (3 a minute) / `daily_limit` (5 a day) / `busy` (`voiceMaxConcurrent`) |
| GET | `/projects/{id}/personas/{persona_id}/voice-sessions/{session_id}` | A session (view): `{session_id, persona_id, status: minted\|live\|ended\|finalizing\|finalized\|failed, seconds, cost_cents, end_reason, started_at, ended_at, transcript_document_id, job_id}`; its starter's read of an ended session starts its transcript job (`assist_voice_finalize`) |
| POST | `/projects/{id}/personas/{persona_id}/voice-sessions/{session_id}/end` | End (edit; its starter or an admin) → 202: the relay's session stopped (`bedrock-agentcore:StopRuntimeSession`), the row ended, the transcript job started (a `persona_interview` document, synthetic: `shared/voice_transcripts.py`) |
| GET | `/projects/voice/usage` | The voice sessions' month (admins acting as themselves; `voice` is never a project id): `{enabled, month, minutes_used, monthly_minutes, minutes_left, sessions, cost_cents, live_sessions, max_concurrent, session_minutes, daily_sessions, model_id}` |
| GET, POST | `/projects/{id}/product-interview/voice-sessions` (+ `/{session_id}`, `/{session_id}/end`) | The product interviewer (with the voice personas; docs/voice-personas.md → The product interviewer): the persona routes' offer, start, read and end for the project's product (session `kind` `product_interview`, no persona), the start taking `questions?: [{field, question ≤ 200}]` (a field named twice asked once, as first named); 400 `too_many_sources` when the project holds its 20 sources (the offer says so first, `sources_full: true`); its transcript is saved as one `interview` product source (past the cap, `over_source_cap`, if the project filled up meanwhile), never a document |
| GET | `/projects/{id}/product-context` | The product description (view): `{context}` (12 fields as text, `updated_at`), read by its one reader (`shared/product_proposals.py` `context_state`) |
| PUT | `/projects/{id}/product-context` | Save fields (edit): one writer, `write_context` (an accept of the values just read); `field_meta.{field}` `{by: person\|assistant, sub, at}`; an MCP client, agent or plan step writes only for people working AI-driven (403 `ai_writing_refused`, `product_proposal_routes.writer_of`) and never replaces a value a person typed (`person_value` conflicts beside `context`, 409 `conflict` when every field is one) |
| GET | `/projects/{id}/product-docs` | The product sources (view), each `doc_view` (`source_kind` file\|url\|interview, `injection_flag`, `method`, `pages`, `truncated`, `url`, `final_url`, `title`, `interview_mode`); a stalled read failed on this read |
| POST | `/projects/{id}/product-docs/upload-url` | A file's presigned PUT (edit): `{filename, content_type, size_bytes, sha256}` (`sha256` required for PDF/DOCX/PPTX, 400 `sha256_required`, signed as `ChecksumSHA256`, its `x-amz-checksum-sha256` in `headers`); a PDF, DOCX or PPTX in the product docs' source folder (read on the assist twin), the rest in its raw folder (the S3 extractor's); 400 `too_many_sources` (20, a working-set limit: `put_source`) |
| POST | `/projects/{id}/product-docs/{doc_id}/uploaded` | A PDF/DOCX/PPTX landed (edit): checked against its declaration, claimed and read on the assist twin → 202 `{doc}`; 409 `not_uploaded` / `upload_mismatch`; 429 `rate_limited` (60 file reads a person a day) |
| POST | `/projects/{id}/product-docs/urls` | A public https link as a source (edit) `{url}` → 201 `{doc}`, read on the twin (`shared/product_source_links.py`, `url_policy.require_public`, every hop judged, 5 MB, one page); 400 `url_not_allowed` / `too_many_sources` / `too_many_links` (10); 409 `duplicate`; 429 `rate_limited` (30 link reads a project and 60 a person a day, counted together; 503 `busy` when another request counts them at that moment) |
| POST | `/projects/{id}/product-docs/{doc_id}/refresh` | Read again (edit): a link, or a failed or stale PDF/DOCX/PPTX → 202 `{doc}`; 409 `not_refreshable` (md/txt/images, answers), `extracting`, `not_failed`, `not_uploaded`, `stale`; 429 `rate_limited`; a link's 503 `busy` as above |
| POST | `/projects/{id}/product-docs/answers` | Typed answers as one ready `interview` source (edit) `{mode: typed, proposal_id?, answers: [{field, question ≤ 200, answer ≤ 2,000}] (1-12)}` → 201 `{doc}`, redacted |
| DELETE | `/projects/{id}/product-docs/{doc_id}` | Delete a source (edit): its row, every version of its objects, the audit; its citations taken out of every product proposal (`forget_source`; an extract running meanwhile takes them out of its own once written), its values, notes and name kept, marked deleted |
| POST | `/projects/{id}/product-extract` | Extract the description from the ready sources (edit) `{response_language?, effort?: max\|xhigh}` → 202 `{job_id}` (a document-generator job, `doc_type` `product_extract`); 400 `no_ready_sources`, 409 `extract_running`, 429 `rate_limited` (1 a minute and 10 a day a project, 20 a day a person, counted together; 503 `busy` when another request counts them at that moment) |
| GET | `/projects/{id}/product-proposals/latest` | `{proposal \| null, context, field_meta, sources}` (view): the newest proposal (each field's value, citations with `verified`, confidence, note, `seen`, `current`, `changed_since`; its questions), the sources as `GET …/product-docs` lists them |
| POST | `/projects/{id}/product-proposals/{proposal_id}/accept` | Accept fields (edit) `{fields: {name: {seen, value?}}}` → `{applied, conflicts, status}`; one transaction, each field conditional on `seen`, the proposal on its `updated_at` (read again once, then 503 `busy`); an edited value recorded `by: person`; an autonomous caller only for people working AI-driven (403 `ai_writing_refused`) and never over a person's value (`person_value`); 409 `conflict` / `proposal_closed` |
| POST | `/projects/{id}/product-proposals/{proposal_id}/dismiss` | Dismiss an open proposal (edit) → `{proposal_id, status}`; 409 `proposal_closed` |
| GET | `/projects/{id}/validation` | The Validate step (edit, an override: its results quote testers): `{validation, form, synthetic, real, criteria, tasks, decision_prefill, methodology}`: the META's `validation` block, the card on the prototype's pin form (`{form_id, revision, open, questions, has_responses, stale}`), the latest synthetic run's figures (`synthetic: true`), the real testers' results read as the caller (category and source access) through `gsi5-by-channel`, each criterion's `outcome` `met` / `not_met` / `not_enough_data` on real testers only (at least 5 answers, its target or 4 of 5) with the synthetic figure beside it, and the decision prefill (`shared/project_validation_routes.py`, docs/project-workspace.md → Validate) |
| POST | `/projects/{id}/validation/criteria` | Parse the PRD's Success Metrics into criteria (edit; an assist job, one model call, saved to the block): `{prd_document_id?, replace?, response_language?}`; 409 `criteria_exist` once set unless `replace`; 400 without a PRD |
| PUT | `/projects/{id}/validation/criteria` | Save the criteria `[{id?, text, target?}]` (1–10, target 1–5) with `expected_revision` (409 `validation_changed` on a stale editor) |
| POST | `/projects/{id}/validation/plan` | The plan (`validation_plan` document): `mode: ai` (default; an assist job: the interview guide and test script from the criteria, personas, the newest prototype's outline and walkthrough) or `blank` (201: the hand-written template, `origin: human`); answers the `methodology` block of step `validation` |
| POST | `/projects/{id}/validation/synthetic` | Personas (up to 6) try the test script on the prototype's screens (an assist job; a `validation_run` document, always `synthetic: true`, never "met"); 400 without tasks, a prototype or personas |
| PUT | `/projects/{id}/validation/form` | `{tasks, open, language?, prototype_document_id?, expected_revision?}`: the tasks and the card on the prototype's own pin form, its next revision with its `FORMREV` snapshot (`shared/prototype_validation.py`); `card_in_prototype` says whether that version's widget draws it; the prototype's object and CSP are untouched |
| POST | `/projects/{id}/validation/report` | The report (an assist job; a `validation_report` document, each criterion at `results[i].outcome`, whose `input_feedback_ids` are the real answers it counted, no tester's text) with the decision prefill, read with the starter's category and source access |
| POST | `/projects/{id}/research` | Run research job (Step Functions); like `POST /document` and `POST /build-prototype` it answers a `methodology` block `{step, skipped, warnings, evidence}` (stored on the PR/FAQ / PRD / prototype); `build-prototype` with no PRD and no PR/FAQ is 409 before any job; PR/FAQ / PRD read feedback unless `data_sources.feedback: false` |
| POST | `/projects/{id}/documents` | Create a custom document, or a hand-written PR/FAQ / PRD from a blank template (`document_type: prfaq\|prd`, `{title, content?, create_id?}`, `origin: human`), or a saved persona focus group (`document_type: focus_group`, `{title, content, derivation: {persona_ids, feedback_ids, document_ids, library_item_ids, rounds}}`: always `synthetic: true`; the cited ids the caller may see become its `input_feedback_ids` and the stored derivation keeps `feedback_count`; a `[fb:<id>]` naming no kept review removed; `shared/focus_group_documents.py`) |
| POST | `/projects/{id}/documents/{document_id}/quote-check` | `{content}` → `{content, quotes}`: the text a save over the document would store, its quotations checked as an autonomous writer's (a PR/FAQ, PRD or custom document: against its own reviews the caller may see) and its citations kept to its lineage; writes nothing (edit level; the assistant's `update_document` card shows the answer, so the person approves the exact text their save stores; 8.00.00, Q5, docs/project-workspace.md → Lineage) |
| POST | `/projects/{id}/documents/quote-check` | `{content}` → `{project_id, content, quotes}`: the text a new custom document would be created with, checked as the create's own checks would store it (its citations kept to the reviews the caller may see, its quotations judged against them as an autonomous writer's); writes nothing (edit level; the assistant's `create_document` card shows the answer; REVIEW-3 documents-01) |
| — | (project chat) | The unified AI assistant at `POST /chat/stream` with `forwardedProps.page.projectId` |
| POST | `/projects/{id}/chat-context` | The project context the assistant preloads `{selected_document_ids}` (view) |
| PUT, DELETE | `/projects/{id}/personas/{persona_id}` (+ `POST …/notes`, `POST …/regenerate-avatar`, 202) | Edit or delete a persona, add a research note, redraw its avatar (edit) |
| POST | `/projects/{id}/personas/import` | Import a persona from an image, a PDF (its text read first, 8.00.00) or pasted text (edit; a background job) |
| POST | `/projects/{id}/document` | Generate a PR/FAQ or PRD (edit; a Step Functions document workflow, `lib/stacks/api-document-workflow.ts`; the `methodology` block) |
| PUT, DELETE | `/projects/{id}/documents/{doc}` | Edit (a new version) or delete a document (edit) |
| GET | `/projects/{id}/documents/{doc}/versions` (+ `POST …/versions/{version_id}/restore`) | Every version, newest first / restore one (view / edit) |
| POST | `/projects/{id}/documents/merge`, `/projects/{id}/documents/{doc}/duplicate` | Merge documents into one; copy a document into another project (edit) |
| POST | `/projects/{id}/product-report` | Generate the product description report (edit; a document-generator job) |
| PUT | `/projects/{id}/visibility` | Set public/private (manage) |
| GET | `/projects/{id}/members` | Owner, members, caller's access (view) |
| GET | `/projects/{id}/members/candidates` | Cognito user prefix search, `?q=` (manage) |
| POST | `/projects/{id}/members` | Invite member `{sub, role}` (manage) |
| PUT | `/projects/{id}/members/{sub}` | Change member role (manage) |
| DELETE | `/projects/{id}/members/{sub}` | Remove member (manage) or leave (self) |
| POST | `/projects/{id}/owner` | Transfer ownership (manage) |
| GET | `/projects/{id}/prototypes/{document_id}/pins` | Tester pins on a prototype, `?status=open\|addressed\|resolved`, a page of at most 200 with `truncated` and `next_cursor` (`?cursor=`) (edit) — docs/feedback-forms.md |
| POST | `/projects/{id}/prototypes/{document_id}/pins/{pin_id}/replies\|resolve\|reopen` | Pin thread reply / resolve / reopen (edit) |
| POST | `/projects/{id}/prototypes/{document_id}/pins/addressed\|resolve` | Batch: mark pins addressed by a revision / resolve addressed pins (edit; used by agents) |
| GET, PUT | `/projects/{id}/prototypes/{document_id}/walkthrough` (+ `POST …/walkthrough/draft`, 202 assist job) | A prototype version's walkthrough steps (view) / save them as a new version (edit) — docs/prototype-builder.md |
| GET | `/projects/{id}/prototypes/{document_id}/outline` | The version's screens `{document_id, version, title, screens: [{route, headings, text}], truncated}` (view) |
| POST | `/projects/{id}/prototypes/{document_id}/drafts` | A change to the prototype from an instruction or from tester pins (`{pin_ids}`, ≤ 50): 202 assist job, its result a draft (edit) |
| GET, DELETE | `/projects/{id}/prototypes/{document_id}/drafts/{draft_id}` (+ `POST …/apply`) | Read a draft, apply it as a new version, or discard it (edit) |
| GET | `/projects/{id}/prototypes/{document_id}/feedback` | Every tester item of the series, grouped, with status and marks (edit) |
| POST, PUT | `/projects/{id}/decisions` (+ `/{document_id}`, `/{document_id}/pursue`) | Decision records, a `decision` document (edit): create, update with `expected_revision` (409 stale), and a `pursue` decision's follow-up (202 job) — docs/decisions-and-release-watch.md |
| GET, PUT | `/projects/prioritization/config` | The scoring setup `{axes, config_version, …}` of the request's scope (a workspace's own board partition, `WS#{ws}#PRIORITIZATION`, inside one; GET any member, PUT its admin) — docs/prioritization.md |
| POST | `/projects/prioritization/rows/compose` | A row for another combination of one project's documents (any signed-in reviewer; at most `MAX_ROWS_PER_PROJECT` a project) |
| PUT | `/projects/prioritization/rows/{row_id}/lineage-ack` | "Keep both versions": mark / unmark a row's Crosses-generations label as intentional `{project_id, acknowledged, document_ids}` (edit on the row's project; 409 unless `document_ids` is the row's stored set); stored on the row as `lineage_ack` (aggregates `PRIORITIZATION`/`ROW#…`), lapses when the set changes — docs/prioritization.md |
| GET | `/projects/{id}/documents/{doc}/lineage` | A document's lineage (view; 8.00.00, `shared/document_lineage.py`): its sentences citing `[fb:<id>]` (or, citing none, its `input_feedback_ids`), each review resolved as the caller may see it to its Silver row's provenance and its raw bucket keys (Bronze versions, Silver history; keys only, under the review's own scope), the rest `unavailable`; 25 a call, `?ids=` for the rest (`pending_ids`); MCP `documents_get` with `lineage: true` — docs/project-workspace.md → Lineage |

### Company personas (`shared/company_personas_routes.py`, included by projects_handler.py) — docs/project-workspace.md → Company personas
Reads (`GET /company-personas` → `{personas, can_edit}`, `GET /company-personas/jobs`) for every signed-in user; admin writes:
`POST …/generate` (always additive), `POST …/import`, `GET …/jobs/{job_id}`, `PUT/DELETE …/{persona_id}`, `POST …/{persona_id}/notes`,
`POST …/{persona_id}/regenerate-avatar` (202). Stored in the reserved container `PROJECT#company_personas` (no `gsi1pk`);
behind the projects seam (`X-Workspace-Id`, once the projects' switch is on) a workspace has its own, `WS#{ws}#PROJECT#company_personas`,
read by its members and written by its admin role only (never the deployment's `admins`; `require_library_admin`), its
avatars under `ws/{ws}/avatars/`. Every `/projects/company_personas/...` route is 404, admins included. The
assistant never sees company personas.

### Documents Library (`shared/library_routes.py`, included by projects_handler.py) — docs/documents-library.md
On `/projects/{proxy+}` (`library` is a reserved segment, `NON_PROJECT_SEGMENTS`); workspace-scoped (`X-Workspace-Id`, a
member's own membership; every route in the cross-workspace suite); reads for every member, writes for editors and admins
(without a workspace: every signed-in user), a delete for an admin or the uploader.
| Method | Path | Description |
|--------|------|-------------|
| GET | `/projects/library?q=&tag=&project_id=&sort=&cursor=&limit=` | The library's items, filtered, sorted, paged, with every tag in use |
| GET | `/projects/library/suggest?q=` | At most 8 ready items, for the composer's `#` |
| POST | `/projects/library` | 201 `{item, upload}`: a pending item and a 15-minute presigned PUT (length, type, `If-None-Match: *`); 25 MB, images 3.75 MB |
| POST | `/projects/library/{id}/uploaded` | 202: the upload checked, the extraction started on the assist twin (`library_extract`) |
| POST | `/projects/library/{id}/retry` | 202: a failed item extracted again |
| GET | `/projects/library/{id}` | `{item, preview: {text_excerpt, text_parts, original_url}}` (a 5-minute presigned GET) |
| GET | `/projects/library/{id}/text?page=` | One page or part of the extracted text |
| PUT | `/projects/library/{id}` | Metadata with `expected_version` (409 `stale`, `slug_taken`) |
| DELETE | `/projects/library/{id}` | An admin or the uploader: row, slug, passages, every object version; `AUDIT#delete` / `AUDIT#WS#{ws}` |
| POST | `/projects/library/context` | The stream's and MCP's read: `{item_ids?, slugs?, query, native_slots?, budget?}` → native presigned GETs and passages |

### Document comments and review links (`shared/document_review_routes.py`, included by projects_handler.py) — docs/document-review.md
| Method | Path | Description |
|--------|------|-------------|
| GET/POST | `/projects/{id}/documents/{doc}/comments` | A PR/FAQ / PRD series' threads + its review link + `can_edit` / new thread `{text, anchor?}` (view: a viewer may comment) |
| POST/DELETE | `/projects/{id}/documents/{doc}/comments/{cid}[/replies\|/resolve\|/reopen]` | Reply (≤ 50), resolve, reopen (view); delete (author or edit) |
| POST | `/projects/{id}/documents/{doc}/comments/addressed` | Mark threads addressed by this version `{thread_ids: [≤ 50], addressed?}` (edit) |
| POST | `/projects/{id}/documents/{doc}/revise-from-comments` | `{thread_ids?: [≤ 50]}` → 202 assist job: a revision proposed from the open threads (edit) |
| GET/POST/DELETE | `/projects/{id}/documents/{doc}/share` | The series' review link (view) / create `{audience?, expires_in_days?}` (edit; one active per series) / turn off (edit) |
| POST | `/projects/{id}/documents/{doc}/persona-review` | `{persona_ids?: ≤6}` → 202 assist job `assist_persona_review` (edit; every way of working; one `documents` model call per persona; only verbatim quotes are filed); the project's personas, else (none) its own scope's company personas, the result's `persona_source` saying which; neither → 400 `no_personas` |
| GET | `/review/{share_id}` | BOARD authorizer, throttled 10 rps / 20: the newest version + the caller's own threads (the id hashed before any read, 8.00.00) |
| POST | `/review/{share_id}/comments[/{cid}/replies]` | BOARD authorizer, throttled 10 rps / 20: a comment / reply (40 writes a day per reviewer and link, 429 `rate_limited`; the id hashed before any read) |

Rows (projects table): `DCOMMENTS#{project}#{series}` / `C#{id}` (threads) and `SHARE`, `DOCSHARE#{stored id}` / `META`
(the link, `ttl`), `DCRATE#{stored id}#{email digest}` / `{day}` (the digest keyed by the deployment's digest key since 8.00.00, docs/deployment.md "The digest key"). Page `/review/:shareId` (outside `ProtectedRoute`).
Since 8.00.00 (G78) a link's id, the secret its URL carries, is stored only as a hash: every row of it (the link, its
routing row, the `DOCSHARE_IDS` registries, the counters, a reviewer's thread's `share_id`) is keyed by its stored id,
`shk_` + the id's SHA-256 (`shared/review_share_audience.py` `share_key_id`); only the series' `SHARE` pointer keeps the
id (`raw_share_id`), while the link is active (a revoke deletes the pointer, the first read after expiry removes the
id, the pointer's `ttl` is the link's expiry). The reviewer routes and the board pool's PreSignUp read the hashed key
first, then a pre-8.00.00 link's raw key (no migration: such a link works until it expires, at most 90 days after the
8.00.00 deploy); every reader of stored ids (erasure, export, the workspace delete, the scripts) takes both shapes.

### Ballots (ballots_handler.py, `voc-ballots-api`) — room votes on one Prioritization row
A phone's ballot is written to the board's ballots' own partition (`PRIORITIZATION_BALLOTS`, a workspace's
`WS#{ws}#PRIORITIZATION_BALLOTS`, since 8.00.00), its row's freeze mark and fence on the row in the board's partition.

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/voting-sessions` | Cognito | Open a vote for a row (edit on its project; an open vote of that row is returned instead) |
| GET | `/voting-sessions` | Cognito | `?row_id=`: the row's open vote, or null |
| GET | `/voting-sessions/{session_id}` | Cognito | Facilitator status (open, ballot count) |
| POST | `/voting-sessions/{session_id}/close` | Cognito | Close the vote (revokes the ballot link); an open and a close each leave one audit row (8.00.00, `shared/write_audit.py`: the actor's kind, never the session id) |
| GET | `/voting-sessions/{session_id}/config` | **public** | What the ballot page shows (20 rps / 40); 410 `gone` once its row or project is deleted |
| POST | `/voting-sessions/{session_id}/submit` | **public** | One anonymous ballot (20 rps / 40); 410 `gone` once its row or project is deleted |

### Radar (radar_handler.py, `voc-radar-api`) — all under `/radar/{proxy+}`, see docs/radar.md

Inside a workspace (`X-Workspace-Id`, decision 13) every route acts on that workspace's own Radar: its brand list,
settings, reviews, releases, scan state and Exa key (`lambda/shared/radar_keys.py`, `shared/radar_exa_routes.py`), its
admins writing (the deployment's `admins` group grants nothing there); without it the deployment's, as before.

| Method | Path | Description |
|--------|------|-------------|
| GET | `/radar/brands` | Effective brands `{brands: [{key, label, domains, origin: list\|profile, sources, fed_by, language, effective_language, feed_urls, search_terms, exclude_terms}]}` (the list ∪ legacy profile brands, by key) |
| PUT | `/radar/brands` | Replace the brand list `{brands: [{label, domains?, language?, feed_urls?, search_terms?, exclude_terms?}]}` (admin; ≤ 25, ≤ 10 domains, ≤ 3 feeds, ≤ 8 search / exclude terms of ≤ 60 chars each; never deletes reviews) |
| GET | `/radar/brands/{brand}/reviews/{feedback_id}` | One Radar review for the review modal `{brand: {key, label}, review}` (404 when absent / hidden) |
| GET | `/radar`, `/radar/all` | Every brand the caller may see with its 90-day totals, the last scan and the settings; the "All brands" view (totals, latest releases, one release feed over `days`) |
| GET | `/radar/brands/{brand}` (+ `/releases`, `/compare`, `/page`, `/reviews`) | One brand's totals, sentiment trend and themes; its releases (365 days by default); per category against ours; the Radar page's one read; its reviews, filtered and paged |
| GET/PUT | `/radar/settings` (+ `PUT`/`DELETE /radar/settings/exa-key`) | Cadence, `max_brands`, `query_cap`, `exa_configured` (PUT admin); the Exa key (admin) |
| POST | `/radar/scan` | Scan now, every brand or `{brand}`, ignoring the cadence → 202 (admin) |

Scrapers, Web Reviews targets, app connectors and CSV / JSON uploads take `radar_brand: <brand key>`; their
reviews go to `voc-radar`, never `voc-feedback`.

### Workspaces (workspaces_handler.py, `voc-workspaces-api`) — `GET`/`POST`/`PUT`/`DELETE /me/{proxy+}`, `GET`/`POST /platform/{proxy+}`, see docs/multi-workspace.md
| Method | Path | Description |
|--------|------|-------------|
| GET | `/me/workspaces` | The caller's own workspaces `{workspaces: [{id, name, slug, role}]}`, by name (their `USER#{sub}` rows in `voc-workspaces`); each `role` is the membership row's, `/current` answers the role the caller acts with |
| GET | `/me/workspaces/current` | The workspace `X-Workspace-Id` names `{workspace: {id, name, slug, role, platform_admin, trial, playbook}}` (`trial` is null or what every member reads of a trial, `{days, expires_at, paused_at, converted_at, paused: {plugins, forms} \| null}`, `lambda/shared/trial_state.py`; `playbook` the role playbook suggested to the caller when added, or null): 400 without the header, the same 404 for a malformed id, a missing or deleting workspace and a non-member; a platform admin who is not a member admin enters as `admin` once the live check confirms them (`lambda/shared/platform_admin.py`; else the member's own role, or the 404), audited by an `AUDIT#WS#{ws}` row (`lambda/shared/workspace.py`) |
| PUT | `/me/workspaces/current` | Rename (`lambda/shared/workspace_rename.py`): workspace admins only; `{name}` (the create's rules) → `{workspace}`; the slug stays. The audit row (no name), then one transaction of META and the listing row (moved to its new sort key), then every member's `USER#` row; 409 renamed or marked deleting meanwhile |
| GET | `/me/workspaces/current/members` | Any member of the workspace `X-Workspace-Id` names (resolved like `/current`: 400, the one 404): `{members: [{sub, role, email, name, invited_by, joined_at}], next_cursor}` by sub, `?limit=` (1–100, default 25) and `?cursor=`; one Query of its `MEMBER#` rows (email and name from the row, or Cognito's by sub for up to 5 rows a page that hold none) — `lambda/shared/workspace_members.py` |
| POST | `/me/workspaces/current/members` | Workspace admins only (`require_workspace_admin`: a member admin or an entered platform admin; 403 for an editor or a viewer): `{email, role, playbook?}` (400 for a bad one; `playbook`, a role playbook to suggest, stored on the `MEMBER#` row and offered first on their Home) → 201 `{member: {sub, role, email, name, invited_by, joined_at, playbook?, account: 'existing'\|'created', notified}}`. An email with a Cognito account is a member at once, then (with `-c emailFrom` only) gets one notice email naming the workspace, the role and its link, at most once a day per workspace (`WS#{ws}` / `NOTICE#{sub}`, with `ttl`), best effort after the add (`lambda/shared/member_notice.py`); `notified` says whether it went (always false for a created account); a new email first gets an account (`AdminCreateUser`, temporary password emailed), only for a caller in the deployment's `admins` group (403 for any other workspace admin: creating accounts stays with the people the users API lets do it). 409 for a member already there or an email two accounts share. An `AUDIT#WS#` row first, then one transaction: the `MEMBER#` and `USER#` puts and a check that `META` is `active` |
| PUT | `/me/workspaces/current/members/{sub}` | Workspace admins only: `{role}` → `{member: {sub, role}}` (unchanged = no write); 404 for a non-member, 409 for the last admin's demotion. An `AUDIT#WS#` row first, then one transaction updating `role` on the `MEMBER#` and `USER#` rows (and checking another admin is still admin) |
| DELETE | `/me/workspaces/current/members/{sub}` | Workspace admins, or the member themselves (leave) → `{removed: sub}`; 404 for a non-member, 409 for the last admin. An `AUDIT#WS#` row first (`member_removed` or `member_left`), then one transaction deleting the `MEMBER#` and `USER#` rows |
| GET | `/me/workspaces/current/plugins` | Any member → `{plugins: [{id, enabled, enabled_at?, enabled_by?}]}`: every plugin the deployment offers (`ENABLED_SOURCES`, the ceiling), in its order, with whether the workspace enabled it (`lambda/shared/workspace_plugin_settings.py`) |
| PUT | `/me/workspaces/current/plugins/{plugin_id}` | Workspace admins → `{plugin: {id, enabled, ...}}` from `{enabled}` (an enable writes the row the plugin's scheduled fan-out reads); 404 for a plugin the deployment does not offer, 403 for an editor or a viewer, 409 when the plugin changed meanwhile. An `AUDIT#WS#` row first (`plugin_enabled` or `plugin_disabled`), then one transaction putting or deleting `PLUGIN#{plugin_id}` / `WS#{ws}` (checks: the workspace active, a member admin still admin); asking for what holds changes nothing. In a paused trial an enable is 409 `trial_paused` (the check of `META` also needs `trial.paused_at` absent); a disable still works |
| POST | `/me/workspaces/current/export` | Workspace admins only (the role read from the table; 403 for an editor or a viewer, the one 404 for a non-member) → 202 `{export: {id, status: 'queued', created_at}}`: the workspace's one export lock (`WS#{ws}#JOB#export` / `LOCK`, 409 while another export is live, or "An erasure is running in this workspace" while an erasure holds it), an `export_requested` `AUDIT#WS#` row, the queued job row, then the async invoke of `voc-workspace-export` with the resolved workspace — `lambda/shared/export_jobs.py` |
| GET | `/me/workspaces/current/export` | Workspace admins only (a read: the role from the warm 30 s membership cache, as the other reads; a platform admin's polling writes no entry row per poll): the newest export's status only `{export: {id, status, created_at, completed_at?, expires_at?, erased_at?, counts?, size_bytes?, error?} \| null}` (`erased` once an erasure reached the workspace, `expired` past its 7 days, `failed` when it stopped moving for an hour, or "The export did not start" when its start never ran within the hour); no link, no write |
| POST | `/me/workspaces/current/export/link` | Workspace admins only (the role read from the table) → `{link: {id, url, expires_in, expires_at}}`: a fresh 15-minute presigned download of the newest export, only while it is completed and inside its 7 days (409 otherwise), recorded first in an `export_link_issued` `AUDIT#WS#` row |
| POST | `/me/workspaces/current/delete` | Without the hard delete (on by default; `-c workspaceHardDelete=false` turns it off), 403 "Deleting a workspace is not available in this deployment", before anything is read or written (`require_hard_delete`). Otherwise: workspace admins only (the role read from the table): `{confirm_slug, legal_basis}` (the slug exactly, a basis without personal data; 400 otherwise) → 202 `{delete: {job_id, workspace_id, status: 'waiting', phase: 'fence', requested_at, deleting_at, fence_at, progress_at, counts}}` (`job_id` is the workspace's id; from then on the workspace answers the one 404, so only a platform admin can act on it: cancel or resume, each answering the job, and since 8.00.00 read it, `GET /platform/workspaces/{ws}/delete`); 409 while an export or an erasure runs. The workspace's export and erasure locks for `delete-{ws}`, then one transaction: `META` and the listing row `deleting`, the job row `WSDELETE` / `{ws}`, the drop counter `WS#{ws}` / `WSDELETE_DROPS` at 0, an `AUDIT#WS#` and an `AUDIT#workspace-deletes` row; then the async invoke of `voc-workspace-delete` — `lambda/shared/workspace_deletes.py` |
| GET | `/platform/workspaces/{ws}/delete` | Platform admins only (token group and live check; 8.00.00): the delete's job as it is now → `{delete: {job_id, workspace_id, status, phase, requested_at, deleting_at, fence_at, started_at?, progress_at, completed_at?, cancelled_at?, counts, error?, counters_rebuild?}}` (`failed` with "The delete stopped before it finished" once it has not moved for an hour; never the requester's sub, the basis or the checkpoint); 404 for no delete; whatever the flag, a read (shared/workspace_deletes.py `read_delete`) |
| POST | `/platform/workspaces/{ws}/delete/cancel` | Platform admins only (token group and live check): a delete that has not begun deleting (normally its 21-minute fence) → `{delete}` (`cancelled`; the workspace `active` again, audited, the locks freed, the messages held meanwhile sent back to the processing queue by the delete job (8.00.00: `held_replay` on the row, `pending` → `completed`; a repeat asks again until it completes), its counters rebuilt automatically (8.00.00: `counters_rebuild` `{status: pending, requested_at}` in the answer and on the row, kept by a later request's row while still owed, and the `WorkspaceCountersRebuildRequired` metric; the aggregator records the days it skipped on `WSDELETE` / `{ws}#STALE`, and `voc-aggregates-rebuild`'s daily run, `lambda/jobs/aggregates_check/after_cancel.py`, rebuilds them once ended, its job id and outcome on the row); 409 once the job has begun deleting (a job that never began stays cancellable past its fence), 404 for no delete |
| POST | `/platform/workspaces/{ws}/delete/resume` | Without the hard delete, 403 "Deleting a workspace is not available in this deployment", nothing read or written. Otherwise: platform admins only: a failed delete, or one that has not moved for an hour → `{delete}`, invoked again from its checkpoint (audited `resumed`); 409 for one still moving or finished |
| POST | `/platform/workspaces/{ws}/trial/extend` | Platform admins only (token group and live check; `lambda/shared/trials.py`): `{days}` (14, 30 or 60; 400 otherwise) → `{trial}`: the end moved from the stored end (or from now once it ended), audited first (`trial_extended`), a paused trial's plugins and forms turned back on (`lambda/shared/trial_pause.py`; a form no longer publishable stays off, named in `resumed.skipped`), then `trial` written on `META` and the listing row (conditional on its `rev`); 404 "Trial not found" for a workspace that is no trial, 409 for a converted one, past 50 extensions or changed meanwhile. Deletes nothing |
| POST | `/platform/workspaces/{ws}/trial/convert` | Platform admins only (token group and live check): → `{trial}`: a regular workspace from now on, audited first (`trial_converted`), a paused trial resumed the same way; a converted one is answered as it is; 404 as above. Deletes nothing |
| POST | `/platform/workspaces` | Platform admins only (token group and live check, else 403): `{name, slug, trial?}` (400 for a bad one; `trial`: `{days?: 14\|30\|60, pack?: {forms, categories, playbooks}}`, 30 days by default) → 201 `{workspace: {id, name, slug, role: 'admin', trial}}`. A trial is written in the same transaction (nothing scheduled: `voc-trial-expiry`'s hourly tick reads its end from the listing row), with `trial` on `META` and the listing row and a `trial_created` audit row. One transaction writes `SLUG#`, `META`, the creator's `MEMBER#` and `USER#` rows, the `WORKSPACES` listing row and an `AUDIT#WS#` row (409 when the slug is taken); nothing else is made (decision 19: a plugin's credentials parameters come with its first save); no `secret_status` since 8.00.00 — `lambda/shared/platform_workspaces.py` |
| GET | `/platform/workspaces` | Platform admins only: every workspace `{workspaces: [{id, name, slug, status, created_at, trial}], next_cursor}` (`trial`: the listing row's copy, or null) by name, `?limit=` (1–100, default 25) and `?cursor=`; one Query of the `WORKSPACES` partition |
| GET | `/platform/costs` | Platform admins only (token group and live check): cost per workspace, an estimate from list prices, never a bill, `?from=&to=` (UTC days; `to` defaults to today, `from` to the first of its month; at most 92 days), `?limit=` (1–25, default 20) and `?cursor=` → `{estimate: true, label, currency, price_as_of, price_source, from, to, workspaces: [...], next_cursor}`, each workspace's `days` and `total` (`by_model`), and on the first page `deployment` and `unattributed` too; reads the daily rows `voc-cost-rollup` writes (`lambda/shared/platform_costs.py`; docs/multi-workspace.md → Cost per workspace) |

### Participants + feedback boards (`engagement_handler.py`, `voc-engagement-api`; routers in `lambda/shared/*_routes.py`)
| Method | Path | Description |
|--------|------|-------------|
| ANY | `/participants/{proxy+}` | Lists, people, project participants, asks (email via SES, async self-invoked sends), settings (Cognito app pool; list/person delete and settings PUT admin). With `X-Workspace-Id` (8.00.00) every route acts on that workspace's own rows, for its admins only (an entered platform admin included; editors and viewers 403, `shared/participants_access.py`; the settings read any member's) — docs/participants.md |
| POST | `/unsubscribe` | PUBLIC, always 200; the emailed token is the control (own stage throttle, `api-gateway.ts`) |
| GET/POST, ANY | `/feature-requests`, `/feature-requests/{proxy+}` | Feedback boards (`shared/feature_boards_routes.py` included before `feature_requests_routes.py`): `GET/POST /feature-requests/boards` (list, seeds `brd_sales` / `sales-feature-requests` when none; create admin, 409 `slug_taken`), `GET/PUT/DELETE /feature-requests/boards/{slug_or_id}` (PUT/DELETE admin; 409 `status_in_use` / `board_not_empty`; PUT `paused` = temporary read-only board, every request / +1 / edit write 409 `board_paused`, admins still triage; archive = the step before delete, the UI offers Delete only on an archived board; a request never changes board); `GET /feature-requests?board=` + `POST /feature-requests {board?, fields}` (no board = the seeded one), request/support/status/promote routes check the request's board (`board_access`, `shared/feature_boards_access.py`: app users every non-archived board, board-pool users per audience `company`/`list`/`anyone`; invisible = 404; with `X-Workspace-Id` the workspace's own boards, its admins the board admins, and Promote writes the workspace's participants, 8.00.00, `shared/feature_requests_promote.py`), statuses per board, fields per template (`shared/feature_board_fields.py`), `anyone` boards 429 `rate_limited`. BOARD authorizer = app pool + the board's own pool (`voc-board-user-pool`, on every deployment: SES + email OTP with `-c emailFrom`, else Cognito's default email + confirmation / reset codes; never auto-confirms; PreSignUp admits an email some non-archived board would admit, from `SETTINGS`/`board_audience` + company domains in voc-participants, a named active workspace's own `WS#{ws}#SETTINGS` rows (by its slug's guard), or an active review link `DOCSHARE#{stored id}`, the presented id hashed first) — docs/feature-requests.md |

Errors are `{success: false, error}`. Also behind the BOARD authorizer: `GET /feature-requests/search` (`?q=&board=&category=&status=&days=&limit=`,
most-supported first, never an email or a name) and `GET /feature-requests/insights` (counts per board, at most
`MAX_REQUESTS_LISTED` requests), with `POST /feature-requests/insights/enrich` (admin) queuing the requests' enrichment
(`shared/feature_requests_search_routes.py`, `feature_requests_insights_routes.py`; in a workspace, its own boards). A board-pool token is accepted by NO other route (the main authorizer knows only
the app pool). Assistant tools on `/participants` (pack `participants`, card-only writes): `list_participant_lists`,
`create_participant_list`, `add_participants` (≤ 200 rows).

### Webhooks
| Method | Path | Description |
|--------|------|-------------|
| POST | `/webhooks/{plugin}` | Plugin webhook receiver (public) |
| POST | `/webhooks/{plugin}/{ws}` | A workspace's own receiver of that plugin (public; the workspace's webhook secret; a verified delivery is ingested into the workspace) |

> A plugin's webhook routes exist only while the plugin is enabled (`POST /webhooks/github_issues` with
> `pluginStatus.github_issues`), each throttled 10 rps / 20 (both the deployment's and a workspace's path). The GitHub
> Issues receiver checks `X-Hub-Signature-256` (HMAC, constant-time) and caps bodies at 1,000,000 bytes (413).

### Logs (logs_handler.py)
| Method | Path | Description |
|--------|------|-------------|
| GET | `/logs/validation` | Validation failures |
| DELETE | `/logs/validation/{source}` | Clear one source's validation failures (inside a workspace its admins', audited; outside one the deployment's `admins`') |
| GET | `/logs/processing` | Processing errors |
| GET | `/logs/scraper/{scraper_id}` | One scraper's run log |
| GET | `/logs/summary` | Counts per source and log type |
| GET | `/logs/system` | System errors: this deployment's Lambda ERROR/CRITICAL (`level=warning`: + WARNING) and platform lines, Step Functions failure events and API 5xx (+ telling 4xx) via Logs Insights, grouped by `source` (`lambda`/`workflow`/`api`), redacted; `days` 1–30; `running` + `query_id` to poll (admin, no-store; docs/deployment.md → System errors) |
| GET | `/logs/system/request` | `?function=&request_id=&at=`: every line (any level) of one invocation, `at` ± 20 min, ≤ 500, oldest first; 404 for `api` / unknown; `running` + `query_id` (admin, no-store) |
| GET | `/logs/system/queues` | Every failure queue (`OPS_ALERTS_QUEUES`): count, oldest age, ≤ 3 redacted bodies peeked with `VisibilityTimeout=0`, never deleted (admin, no-store) |
| GET | `/logs/system/environment` | Region, account last 4, prefix, sources, web search, inference scope, image model, models per surface, alerting + alarm states, open circuits, log coverage — nothing secret (admin, no-store) |
| GET / PUT | `/logs/alerts` | Alerting status (admin) / turn the runtime CloudWatch alarms on or off (platform admins only, checked live) |
| POST | `/logs/alerts/recipients` | Add an SNS email recipient (platform admins only, checked live; pending until confirmed) |
| POST | `/logs/alerts/recipients/remove` | Remove an email recipient (platform admins only, checked live) |

### Manual Import (manual_import_handler.py) — ADMIN ONLY, every route (#242: importing writes customer data)
Every route acts in the workspace `X-Workspace-Id` names (its admins; raw copies under `ws/{ws}/raw/`, messages
stamped with its `workspace_id`, runs in `WS#{ws}#IMPORT_RUN`, a Radar brand refused), else deployment-wide
(docs/import-wizard.md, docs/multi-workspace.md).

| Method | Path | Description |
|--------|------|-------------|
| POST | `/scrapers/manual/detect` | The import wizard: `{format, sample ≤ 256 KB, delimiter?, truncated?, mapping?, values?, language?, target?, date_order?}` → each column's kind, confidence and reasons, `suggested: {target, mapping, date_order, form}` (an XLSX's rows too); deterministic, nothing stored (admin; docs/import-wizard.md) |
| POST | `/scrapers/manual/parse` | Start an LLM parse of pasted review text (admin) |
| GET | `/scrapers/manual/parse/{job_id}` | Poll a parse job (admin) |
| POST | `/scrapers/manual/confirm` | Import the parsed reviews (admin) |
| POST | `/scrapers/manual/csv-upload` | Import CSV rows (admin); the import wizard's `mapping` (`{header: kind \| dimension:<key>}`) with `delimiter`, `date_order`, `import_tag` instead of `column_map`; optional `dataset_name` keys rows with an id as `csv-row-v2` (dataset + id): `dry_run` answers `{counts: {new, changed, unchanged, v1_rows}, changed_rows (≤ 50), changed_rows_truncated}`, a real upload that changes stored rows is 409 without `apply_updates`; confirmed rows are queued with `csv_replace` and updated in place by the processor (`shared/csv_updates.py`, docs/csv-import.md) |
| POST | `/scrapers/manual/json-upload` | Import JSON items (admin) |
| GET | `/scrapers/manual/history` | Import runs, newest first, `?limit=` (1-100) `&cursor=` (admin; docs/import-history.md) |
| GET | `/scrapers/manual/history/{run_id}` | One import run with its warnings and errors (admin; 404 unknown/expired) |

Paste confirm, CSV and JSON upload (incl. the assistant's `import_reviews`, tagged `import_origin: 'assistant'`) and the
S3 import ingestor (one per file) write a run record through `lambda/shared/import_runs.py`; a failed write never
fails the import.

### S3 Import (s3_import_handler.py) — ADMIN ONLY, every route (module middleware, #242: importing writes customer data)

With `X-Workspace-Id` every route acts in that workspace, its admins only (a member admin or an entered platform admin;
`shared/workspace_request.py`), on its own `ws/{ws}/<source>/<file>` objects and its run rows; without it the
deployment's, as before (no source, upload or key may name `ws`).

| Method | Path | Description |
|--------|------|-------------|
| GET | `/s3-import/sources` | Source folders + bucket name (admin) |
| POST | `/s3-import/sources` | Create a source folder (admin) |
| GET | `/s3-import/files` | Staged files (admin) |
| POST | `/s3-import/upload-url` | Create-only presigned PUT (409 existing key; `If-None-Match: *` signed) (admin) |
| DELETE | `/s3-import/file/{key}` | Delete `<source>/<file>` only — 400 for `..`, leading `/`, `processed/` (admin) |
| POST | `/s3-import/reprocess` | Re-run one file `{key}` (`<source>/<file>` or `processed/<source>/<file>`) through the `s3_import` ingestor → 202 `{success, run}`; 404 missing file; 409 while a run of that file is `running` and younger than the ingestor timeout (300 s); the ingestor reads only its `S3_IMPORT_BUCKET` (admin; docs/data-lake-structure.md → Reprocessing a file) |
| GET | `/s3-import/reprocess/{run_id}` | One run: the `SOURCE_RUN#s3_import` / `<run id>` row the ingestor moves to completed / error (admin) |

### Memory (memory_handler.py, `voc-memory-api`) — all Cognito, see docs/memory.md
| Method | Path | Description |
|--------|------|-------------|
| GET/POST | `/memory` | List (`scope`, `status`, `kind`, `q`, `cursor`) / add (user_explicit; company by admin or memory reviewer, else `proposed`) |
| ANY | `/memory/{proxy+}` | `{id}/confirm\|forget\|restore`, `PUT {id}`, `merge`, `review`, `review/{id}/resolve`, `imports`, internal `retrieve` + `conflict-check` |

### Agents (agents_handler.py, `voc-agents-api`) — all Cognito, writes admin-only (in a workspace, its admins acting for themselves), see docs/autonomous-agents.md
| Method | Path | Description |
|--------|------|-------------|
| GET/POST | `/agents` | List / create |
| ANY | `/agents/{proxy+}` | `{id}` get/update/archive (a workspace's archived one deleted for good with `?permanent=true`, recorded first in its `AUDIT#WS#`, 8.00.00, `shared/agents_delete.py`), `enable\|disable`, `run` (202), `runs`, `runs/{run_id}[/events\|/cancel\|/decision]` (a `needs_human` decision); with the engineering agents an automation's `pause\|resume` |
| GET/POST | `/workflows` | List / create |
| ANY | `/workflows/{proxy+}` | `{id}` (+ revisions; `DELETE` archives, a workspace's archived one no agent names deleted for good with `?permanent=true`), `{id}/revisions/{revision}` (one revision with its definition, read like `{id}`; 400 bad number, 404 absent), `PUT {id}` (409 stale), `duplicate`, `rename`, `export`, `templates`, `validate` (answers `warnings` = methodology gaps of a valid graph, `shared/workflow_methodology.py`); with the engineering agents `{id}/expanded` (a flow's expansion, admin) |
| POST/GET | `/agents/plans` | Approve + start an assistant plan `{plan, conversation_id?, env?}` (`env`: the page's window, language, date basis, 8.00.00) → 202 `{plan_id, status}` (any signed-in user = approver; 400 lists `errors`; 409 at 3 active) / the caller's plans `?limit=` — NOT admin-only (docs/assistant-plan-mode.md) |
| GET | `/agents/plans/{plan_id}` | `{plan: PlanView}` (approver or admin, else 404) |
| POST | `/agents/plans/{plan_id}/cancel`, `/steps/{step_id}/approve\|decline` | Cancel (approver or admin) / resolve a paused step (approver only; 409 unless `needs_approval`) |
| DELETE | `/agents/plans/{plan_id}` | Remove a finished plan from the caller's list (approver or admin; kept with `hidden_at`, still readable by id; 409 while active) |
| ANY | `/agents/engineering/*` | The engineering agents' routes (on unless `-c engineeringAgents=false`; `shared/agents_engineering_*_routes.py`, docs/autonomous-engineering.md): repository connections (`connections`, `github-apps`, `token-connections`, `public-repositories`, `public-connections`, `issues-source`), the knowledge pack (`knowledge`, `docs`, `tenets`), the agent catalog and skills (`registry`, `skills`, `skill-library`, `templates`, `gates`), `settings`, `setup` and `readiness`, the Kiro harness (`kiro`, `kiro-key`), `requests`, `runs` and one run's routes (`{run_id}/…`: board, conversation and messages, each agent's thread, changes and gate, steer, go, stop, restart, signals, reactions, assertions, reports, retrospective), `spend`, `scorecards`, `learn`, `assertions`, `judgement-fable` (Fable for the judgement seats, off by default) |
| GET | `/agents/engineering/connections/{id}/benchmark-cases` | A repository connection's own `voc-bench/1` benchmark cases (8.00.00, `shared/agents_engineering_bench_routes.py`, `engineering/benchmark/connection_cases.py`; the engineering agents' administrators acting for themselves, 404 while the module is off): `{connection, cases: [{id, version, kind, title, retired, by, at}], max_live}` |
| PUT | `/agents/engineering/connections/{id}/benchmark-cases/{case}` | One of them saved (the same callers, 404 while the module is off): `{expected_version, case: {record, files}, reason?}` (a new version) or `{expected_version, retired: true, reason?}` (its retirement) → `{connection, case}`; 400 a case that does not load as the benchmark session loads it or past `max_live` (10) live cases, 404 retiring one not stored, 409 moved since read. Rows `WS#{ws}#BENCH#{connection}` (`HEAD#{case}`, create-only `CASE#{case}#V{n}`), nothing overwritten or deleted; PutItem on `WS#default#BENCH#*` and `WS#{one id}#BENCH#*` only. A coach's proposed version is measured on them beside the shipped cases by the platform's benchmark step (`engineering/runtime/benchmark_run.py`, an AgentCore session of its own, each check as `code` without network); an administrator still accepts (docs/autonomous-engineering.md → Evaluation) |

### Global MCP + Connect tokens (`mcp_global_handler.py` / `voc-mcp-global-api`, `mcp_tokens_handler.py` / `voc-mcp-tokens-api`) — see docs/mcp.md
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/mcp/global` | global MCP token or OAuth access token | JSON-RPC MCP server for the whole app (throttled 20 rps / 40; the endpoint's other methods answer 405 under the same ceiling); acts as the minting user — their project + category access, never admin, ≤ editor; tools named by area (`feedback_`, `projects_`, `documents_`, …; the names before 6.10.00 are unknown tools since 8.00.00) incl. `projects_generate` (personas, research, PR/FAQ, PRD, prototype; the methodology block), `projects_get_job`, `documents_revise_from_comments` / `documents_mark_comments_addressed`, `radar_read`, `feedback_edit`, `feedback_get_catalogue` (+ `sources: true`: source status), `prioritization_get`, `prioritization_score` (the minter's own ballot; not for a pinned token), `feature_requests_write` (post / +1 on a board), `product_get` / `product_write` (the Product tab: the form, its sources and the latest proposal; `add_url`, `answer`, `extract`, `accept`, every limit the route's; an accept only for people working AI-driven), the read-only forms tools (`forms_list`, `forms_get`, `forms_get_results`, `forms_get_responses`, `forms_get_report`: never the CSV, the test responses' delete or a write, not for a pinned token, not even its own project's validation form's Results; its `feedback_search` and `feedback_get` leave out exactly `metadata`'s `submitter_email`, `submitter_name` and `email`, the contact_info answers of `form_answers` and an inbox item's `author`, everything else as the source's PII policy stored it, the personal-data boundary); no import, source-switch, axes or board-status tool: those routes are admin-only (docs/mcp.md → Tools); `tools/list` about 9,810 of its 10,500 estimated tokens since 8.00.00 (`lambda/shared/test/test_mcp_global_tools_budget.py`; the write and id rules said once in the server's instructions, the pin tool `documents_update_prototype_pin`, restore as `documents_update` `restore_from`, the focus groups' reads as `projects_get` `persona_ids` / `fresh_for`, Refresh evidence as `projects_generate` `step: persona_evidence`, the design system and the minter's own objectives as `company_get_context` `design_system` / `my_objectives`), 50 tools (the engineering runs, the Documents Library and the leadership view's `insights_get_adoption` among them) |
| GET/POST | `/connect/tokens` | Cognito | List my tokens / mint one (`read` or `write` scope, expiry 1–90 days, optional project pin) |
| GET | `/connect/tokens/{token_id}` | Cognito | One token and its audit log (tool, time, project, outcome — never arguments) |
| DELETE | `/connect/tokens/{token_id}` | Cognito | Revoke (soft; the row is kept) |
| GET, POST | `/connect/oauth/consent` | Cognito | The OAuth consent page's read and the person's approve or deny (`shared/mcp_oauth_consent_routes.py`) |
| GET | `/connect/oauth/grants` | Cognito | The caller's OAuth grants |
| DELETE | `/connect/oauth/grants/{grant_id}` | Cognito | Revoke one |
| GET | `/.well-known/oauth-protected-resource` | **public** | OAuth discovery for MCP clients, as are `/.well-known/oauth-protected-resource/mcp/global`, `/.well-known/oauth-authorization-server` and `/.well-known/openid-configuration` (10 rps / 20 each) |
| POST | `/oauth/register` | **public** | Client registration, which stores nothing (5 rps / 10) |
| GET | `/oauth/authorize` | **public** | The OAuth facade over the user pool's PKCE app clients (Kiro, Claude Code, Cursor, and web with `-c mcpOAuthWebCallbacks`; `lib/stacks/api-mcp-oauth.ts`, `shared/mcp_oauth_routes.py`; docs/mcp.md → With OAuth sign-in): the sign-in's start (10 rps / 20) |
| GET | `/oauth/callback` | **public** | The relay callback of the desktop clients (10 rps / 20) |
| POST | `/oauth/token` | **public** | Forwarded to Cognito's token endpoint (10 rps / 20) |
| POST | `/oauth/revoke` | **public** | Token revocation (10 rps / 20) |

> Global tokens live in their own `MCPGTOKEN` partition. The per-project MCP server (`POST /mcp`,
> `/projects/{id}/api-tokens`) and `GET /projects/{id}/autoseed` were retired in 3.00.00; a leftover per-project
> (`MCPTOKEN`) token is a 401 at `/mcp/global`. The minter is re-checked in Cognito on every call, so a disabled or demoted user's
> tokens stop working at once. `agents_run` needs a write token minted by an admin, and admin membership is re-checked
> per call. The skill is a static file at `/voc-mcp-skill.md`, and the Connect page fills in the endpoint.

### Data Explorer (data_explorer_handler.py)

Admin-only on every route; with `X-Workspace-Id` the workspace's admins only, on that workspace's own objects
(`ws/{ws}/`, writes under `raw/` only) and feedback (`shared/workspace_request.py`), without it the deployment's.
Customer data is never deleted: there is **no**
`DELETE /data-explorer/s3` or `DELETE /data-explorer/feedback` (`/data-explorer/{proxy+}` in
`api-routes.ts` carries GET and PUT only, no ANY or DELETE; the role holds no delete permission).

| Method | Path | Description |
|--------|------|-------------|
| GET | `/data-explorer/buckets` | List logical buckets |
| GET | `/data-explorer/s3` | Browse S3 raw data bucket with folder navigation |
| GET | `/data-explorer/s3/preview` | Preview JSON file content from S3 |
| PUT | `/data-explorer/s3` | Create S3 file (409 when overwriting an existing `raw/` object) |
| PUT | `/data-explorer/feedback` | Update DynamoDB feedback record in place: changed fields only, validated and put through the source's PII policy (400 / 503), conditional on the record unchanged since read (409, 404 when gone); keeps the record as it was under `silver/` before the update is tried (a 409 leaves that version) and stamps `updated_by` / `updated_at` / `change_reason` (docs/data-lake-structure.md → Silver history) |

## Adding a New Data Source

The full walkthrough is `docs/getting-started-plugins.md`; in short:

1. Copy `plugins/_template/` to `plugins/{source}/` (folder name = manifest `id`, not a namespace prefix of another
   id) and edit `manifest.json`: `infrastructure` (ingestor schedule, timeout, memory; webhook; s3Trigger), `config`
   (the settings form), `secrets` (at least one bare key), and any capability the platform must honour —
   `capabilities.updatesItems`, `infrastructure.ingestor.selfInvoke` / `bedrock` / `browser`,
   `infrastructure.webhook.memory` (docs/plugin-architecture.md → Capabilities). Never branch on the plugin id in
   platform code (TENETS.md tenet 5).
2. Implement `ingestor/handler.py` (`BaseIngestor.fetch_new_items`) and/or `webhook/handler.py`; run
   `npm run validate:plugins`.
3. Register it: `pluginStatus.{source}: true` in `cdk.context.json`; its name + description in all nine
   `frontend/public/locales/*/settings.json` (`pluginCopy.<camelCaseId>.*`, `pluginCopy.test.tsx` fails without them);
   any platform behaviour it needs as a manifest capability (docs/plugin-architecture.md → Capabilities; platform code
   never names its id, `lib/no-plugin-id-branches.test.ts`); its Lambda memory in
   `lib/sizing/policy.ts` (`lib/lambda-memory.test.ts`).
4. `npm run generate:config` (frontend manifests + menu, and the capability tables
   `lambda/shared/plugin_capabilities.json` / `lambda/stream/src/plugin-capabilities.json`; commit them), then deploy (`npm run deploy:infra`, `npm run deploy:frontend`).
   No stack edit: `ingestion-stack.ts` / `api-stack.ts` create the Lambdas, schedules, webhook routes and secret keys
   from the manifest.

## CDK Stack Dependencies

Five stacks, the cap (a downstream packaging consumer accepts at most five templates; `.kiro/steering/deployment.md`):
fold new infrastructure into one of them, never a sixth stack. The four core stacks deploy to the credentials' region: an existing
deployment stays where its VocCoreStack is; a new one goes on in us-east-1, or in another region only when
`-c region=<r>` names it (`<r>` must be the credentials' region; `lib/utils/deploy-region.ts`, docs/deployment.md →
Region).

```
VocCoreStack (DynamoDB tables incl. voc-workspaces and, with the engineering agents, voc-engineering; S3 raw data bucket; KMS; Cognito app + board pools; CloudFront; AppSync Events; the Bedrock model agreements; VocApiStack roles' managed policies, api-core-policies.ts)
       │
       ├──▶ VocIngestionStack (Plugin Lambdas, EventBridge, SQS, Secrets)
       │           │
       │           └──▶ VocProcessingStack (Processor, Aggregator, Step Functions incl. voc-agent-run, category reprocess worker, voc-retention (the only customer-data delete role), voc-workspace-export, voc-workspace-delete (unless -c workspaceHardDelete=false), voc-cost-rollup, voc-adoption-rollup, voc-trial-expiry, memory workers + memory-extract queue, agent heartbeat/conductor/persona panel, the engineering agents (on unless -c engineeringAgents=false), the voice relay (where Nova Sonic runs, unless -c voicePersonas=false), Bedrock)
       │
       ├──▶ VocApiStack (API Gateway + per-method throttles, API Lambdas incl. voc-workspaces-api, Webhooks; WAF only with -c enableWaf=true)
       │           │
       │           └── Depends on: processingQueue, secretsArn, researchStateMachine, userPool

AI-enablement stack, NO dependency on the core chain (but Processing/Api import
its gateway exports, so it deploys first):
  VocWebSearchStack (always us-east-1) = web-search gateway (default-on, opt out
    with -c enableWebSearch=false; off under -c inferenceScope=eu) + the Anthropic
    use-case form (only when anthropicUseCase is set) + the CloudFront web ACL (only
    with -c enableWaf=true). Not created when all three are off. The Bedrock model
    agreements are VocCoreStack's, in the app region.
```
