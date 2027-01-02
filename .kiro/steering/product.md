# VoC Data Lake - Product Overview

Voice of the Customer (VoC) Data Lake is a **fully serverless** AWS platform for ingesting, processing, and analyzing customer feedback from multiple sources in near real-time.

## Core Capabilities

- **Multi-source feedback ingestion**: 
  - Custom web scrapers: Configurable scrapers for any website
  - Manual Import: Direct data import via UI, and the import wizard for CSV, TSV, JSON and Excel files (docs/import-wizard.md)
  - Feedback Forms: Embeddable forms for direct customer feedback
- **Plugin architecture**: Modular data source connectors with manifest-based configuration and enable/disable via `cdk.context.json`
- **Menu configuration**: Enable/disable dashboard menu items via `cdk.context.json`
- **Webhook support**: Real-time ingestion via webhooks for plugins that support it
- **LLM-powered analysis**: Amazon Bedrock (Claude; per-surface model picker — Claude 5.5 generation by default: Sonnet 5.5 for the AI assistant and documents, Opus 5.5 for prototypes and agent conductor/reviewer, Haiku 5.5 for enrichment and memory) for categorization, sentiment, persona inference, and root cause hypothesis
- **Per-surface AI model picker**: admins choose the model per AI surface in Administration → AI models (the assistant, documents, product extract, prototypes, enrichment, utilities, memory, the agent seats, and the web search review reads on OpenAI GPT models) over a curated allowlist, with a model check that moves a surface off a model the account cannot call
- **Public web search**: AgentCore Gateway connector for chat and research, deployed by default (opt out with `-c enableWebSearch=false`; the UI hides the toggle when absent)
- **Multi-language support**: Auto-detection via Comprehend, translation via Amazon Translate
- **Real-time aggregation**: DynamoDB Streams trigger instant metric updates
- **REST API**: Query feedback and analytics via API Gateway + Lambda
- **React dashboard**: Visualization, filtering, drill-down, AI chat, and live social feed
- **Cognito authentication**: One user pool for the deployment, with the `admins` and `users` groups and the `platform-admins` group
- **Embeddable feedback forms**: Collect feedback directly from customers via configurable forms
- **Workspaces (multi-tenant, docs/multi-workspace.md)**: one deployment holds many workspaces, each a team's or customer's whole copy of the product (feedback, settings, projects, memory, conversations, members, credentials, cost estimate). Data keys are prefixed `WS#{ws}#`, S3 objects live under `ws/{ws}/`, the API resolves `X-Workspace-Id` through `resolve_workspace` (`lambda/shared/workspace.py`), and the app's addresses are `/workspace/{slug}/…`. `workspacesNative` (`lib/utils/workspaces-native.ts`) makes the projects API act in the request's workspace and refuse a request that names none (409 `workspace_required`). Without `-c workspacesNative`, it is detected (`lib/utils/workspaces-native-detect.ts`): on when the deployed SSM record says `true`, on for a new deployment, off for an existing one (with a note in the deploy output). Nothing migrates an existing deployment's data automatically
- **Platform admins**: the Cognito group `platform-admins` creates workspaces (trial workspaces too), sees the platform console (Administration → Workspaces → All workspaces, Costs) and can enter any workspace as its admin, each entry audited; they also change what every workspace shares (the default theme, the operational alerts)
- **Per-workspace roles**: `viewer`, `editor` or `admin` in each workspace (`ROLES` in `lambda/shared/workspace.py`), one account in many workspaces with a different role in each; workspace admins and platform admins add members, and the deployment's `admins` group grants nothing inside a workspace
- **Engineering agents**: issue-to-pull-request agents on AgentCore Runtime, deployed by default (`-c engineeringAgents=false` leaves them out; docs/autonomous-engineering.md)
- **Voice personas**: spoken interviews with a project's personas and the product interviewer on Nova Sonic, deployed by default in `VOICE_REGIONS` (us-east-1, us-west-2, eu-north-1, ap-northeast-1; `lib/utils/voice-personas.ts`), 3,000 minutes a month by default (`-c voiceMonthlyMinutes`); `-c voicePersonas=false` leaves them out (docs/voice-personas.md)

## Key Concepts

| Concept | Description |
|---------|-------------|
| **Feedback Item** | Single piece of customer feedback with source metadata, text, sentiment, category, urgency, persona |
| **Watermark** | Tracks ingestion state per source for incremental fetching (stored in DynamoDB) |
| **Aggregates** | Pre-computed metrics updated in real-time (daily totals, sentiment averages, category counts) |
| **Persona** | LLM-inferred customer archetype (e.g., "Price-Sensitive Shopper", "Loyal Customer") |
| **Scraper** | Custom web scraper configuration with CSS selectors and scheduling |
| **Raw Data** | Original ingested content stored in S3 with `s3_raw_uri` reference |
| **Project** | Research project containing personas, PRDs, and PR/FAQs generated from feedback |
| **Job** | Long-running async task (research, persona generation) tracked via Step Functions |
| **Conversation** | AI chat conversation history with messages and context |
| **Feedback Form** | Embeddable form for collecting customer feedback directly |
| **Plugin** | Modular data source connector with manifest and handler |
| **Plugin Status** | Enable/disable plugins via `pluginStatus` in `cdk.context.json` (the ceiling: a workspace's admins turn on the plugins the deployment offers) |
| **Menu Status** | Enable/disable menu items via `menuStatus` in `cdk.context.json` |
| **Workspace** | A tenant: id `ws_<ulid>` and a fixed `slug`; its rows and objects carry `WS#{ws}#` and `ws/{ws}/`, its control rows live in `voc-workspaces` (`META`, `MEMBER#{sub}`, `USER#{sub}`, `AUDIT#WS#{ws}`) |
| **Member** | A Cognito user's membership of one workspace, with its role (`viewer`, `editor`, `admin`) |
| **Platform admin** | A member of the Cognito group `platform-admins`: creates workspaces, sees every one, enters any as admin (audited) |
| **Default workspace** | The reserved slug `default` (`RESERVED_WORKSPACE_SLUGS`, `lambda/shared/workspace_ids.py`), meant for an existing deployment's own data and people; no one can create a workspace with it, and nothing moves data there automatically |
| **Trial workspace** | A workspace a platform admin creates for 14, 30 or 60 days (`TRIAL_DAYS`, 30 by default); at its end its plugins and live forms pause, nothing is deleted |
| **Deployment scope** | What a request that names no workspace reads and writes, and what stays deployment-wide: the user pool, the default brand, the model allowlist and the model pinned at deploy (a workspace has its own model picks above them), quotas, alerts |

## Data Flow

```
┌─────────────────┐     ┌─────────────┐     ┌─────────────┐     ┌─────────────────┐     ┌─────────────┐
│  External APIs  │────▶│  Ingestor   │────▶│  S3 Raw     │────▶│   SQS Queue     │────▶│  Processor  │
│  Webhooks       │     │  Lambdas    │     │  Data Lake  │     │ (with S3 ref)   │     │   Lambda    │
│  Web Scrapers   │     │             │     │             │     │                 │     │             │
│  Feedback Forms │     │             │     │             │     │                 │     │             │
└─────────────────┘     └─────────────┘     └─────────────┘     └─────────────────┘     └──────┬──────┘
                              │                                                                │
                              ▼                                                                ▼
                        ┌─────────────┐                                               ┌─────────────┐
                        │  DynamoDB   │                                               │  DynamoDB   │
                        │ Watermarks  │                                               │  Feedback   │
                        └─────────────┘                                               └──────┬──────┘
                                                                                             │ Streams
                                                                                             ▼
                                                                                      ┌─────────────┐
                                                                                      │ Aggregator  │
                                                                                      │   Lambda    │
                                                                                      └──────┬──────┘
                                                                                             │
                                                                                             ▼
┌─────────────────┐     ┌─────────────┐     ┌─────────────────┐                      ┌─────────────┐
│  React Frontend │◀────│ API Gateway │◀────│   API Lambdas   │◀─────────────────────│  DynamoDB   │
│  (Dashboard)    │     │ + Cognito   │     │  (domain-split) │                      │ Aggregates  │
└─────────────────┘     └─────────────┘     └─────────────────┘                      └─────────────┘
```

Inside a workspace every step carries the workspace explicitly, never inferred from the caller. A plugin's scheduled
tick fans out over the workspaces that enabled it (`PLUGIN#{plugin}` in `voc-workspaces`), the raw object goes under
`ws/{ws}/raw/{source}/…`, the SQS message names its `workspace_id` (`ws_repo.message_scope` drops one that is not a
workspace id), the processor writes `WS#{ws}#SOURCE#{source}` / `FEEDBACK#{id}` with every GSI key prefixed
(`WS#{ws}#DATE#…`), the aggregator reads the workspace from the key prefix and updates `WS#{ws}#METRIC#…`, and the
API Lambdas read only the workspace `X-Workspace-Id` names, after the membership check. Each writer checks the
workspace is `active` first. The keys are built only by the workspace layer, `lambda/shared/ws_repo.py` (`ws_key` from `shared/workspace_ids.py`, `s3_key`, `ws_table`).

## Frontend Pages

Inside a workspace every signed-in route below lives under `/workspace/{slug}/` (the router's `basename`,
`frontend/src/workspace/workspacePath.ts`); the public routes do not. The source is `frontend/src/routes.tsx`.

| Page | Path | Description |
|------|------|-------------|
| Login | `/login` (`/login/expired`) | Cognito authentication |
| Workspace picker / first run | (no path; `WorkspaceGate`) | Before the app: the caller's workspaces to pick from, a not-found page, or, on a deployment born on workspaces, "Create your first workspace" for a platform admin and "You don't belong to a workspace yet" for anyone else |
| Home | `/` | The morning brief: what changed since the last visit; the onboarding checklist and role playbooks |
| Dashboard | `/dashboard` | Overview with charts, metrics, live social feed, urgent issues |
| Feedback Detail | `/feedback/:id` | Single feedback item with full details (`/feedback` redirects) |
| Categories | `/categories` | Category breakdown, analysis, and consolidated feedback list (All view, search, urgent filter) |
| Problem Analysis | `/problems` | Problem analysis dashboard |
| Radar | `/radar` | Other brands' reviews, news and releases, kept apart from your own feedback |
| AI Chat | `/chat` | Conversational interface for querying data |
| Projects | `/projects` | Research projects list |
| Project Detail | `/projects/:id/*` | Single project with its tabs (Overview, Personas, Focus groups, Product, Documents on the document canvas, Validation, Decisions, Participants); tab, document and version are path segments |
| Prioritization | `/prioritization` | Issue prioritization dashboard |
| Data Explorer | `/data-explorer/*` | Browse S3 raw data and DynamoDB processed records (admins) |
| Data sources | `/scrapers` | Every feedback source: web scrapers, app/review pages, imports |
| Import wizard | `/scrapers/import` | Import a file: columns detected, confirmed, imported (admins; in a workspace its admins) |
| Feedback Forms | `/feedback-forms/*` | Manage embeddable feedback forms: list, builder, preview, results |
| Participants | `/participants/*` | Lists of people to ask for feedback, people, asks (admins: in a workspace its admins) |
| Feedback boards | `/feature-requests`, `/feature-requests/insights`, `/feature-requests/requests/*`, `/feature-requests/:slug/*` | Boards, their insights, one board and a request open on it |
| Memory | `/memory/*` | Company and personal memory, review, imports |
| Company | `/company/*` | Company vision, design system, company personas |
| Documents Library | `/library` | Reports, transcripts and decks referenced in chat with `#slug` |
| Leadership | `/leadership` | Insights → Leadership: the scope's admins |
| Agent orchestration | `/agents` (Automations), `/agents/runs`, `/agents/skills`, `/agents/spend`, `/agents/workflows`, `/agents/registry`, `/agents/connections` | Agents, engineering runs, skills, spend, flows, the registry and repository connections |
| Engineering setup guide | `/agents/setup/*` | The engineering agents' setup steps |
| Agent Detail | `/agents/:id/*` | One agent and its tabs |
| Workflow | `/agents/workflows/:workflowId`, `/agents/workflows/templates/:templateId` | A library workflow, or a default engineering flow's unsaved copy |
| Engineering run | `/agents/engineering/:runId/*` | An engineering run's workspace: lanes, threads, steering, inspector |
| GitHub App callbacks | `/agents/connections/github/created`, `/agents/connections/github/installed` | Where GitHub returns an administrator after creating or installing the scope's GitHub App (the workspace's own inside one, `CONNECTIONS#{ws}`; the deployment's outside) |
| Connect | `/connect` | MCP endpoint and personal tokens |
| OAuth consent | `/oauth/authorize` | An MCP client's OAuth sign-in |
| Account | `/account/*` | Personal profile, preferences, briefing, objectives, access |
| Members | `/members` | The current workspace's members ("Page not found" outside a workspace) |
| Workspace settings | `/workspace-settings` | The current workspace's brand, plugins and configuration ("Page not found" outside a workspace) |
| Administration | `/admin/*` (`/settings/*` redirects) | Eight tabs: General, Sources, Taxonomy, Privacy & access, AI models, Workspaces, Engineering agents, System (admins) |
| Platform console | `/admin/workspaces/all`, `/admin/workspaces/costs`, `/admin/workspaces/deployment-brand` | Every workspace (create, trials), the cost estimate per workspace, the deployment's default brand (platform admins) |
| Ballot | `/vote/:sessionId` | Public: an anonymous room vote on a Prioritization row |
| Public boards | `/board/*` | Public: feedback boards for people outside the app, with their own sign-in (also `/board/:workspace/:board`) |
| Document review | `/review/:shareId` | Public: a PR/FAQ or PRD shared for review |
| Unsubscribe | `/unsubscribe` | Public: one-click unsubscribe from participant emails |

Note: Each page is organized in its own folder under `frontend/src/pages/` with component files and tests.

## Serverless Architecture Benefits

- **Zero servers to manage**: Compute is Lambda, Step Functions and AgentCore Runtime (the engineering agents, the voice relay, the managed browser), all billed per use
- **Pay-per-use**: DynamoDB on-demand, S3 storage, Lambda per-invocation
- **Auto-scaling**: Handles traffic spikes automatically
- **High availability**: Multi-AZ by default
- **Security**: KMS encryption, IAM least-privilege, Secrets Manager (and SSM Parameter Store for each workspace's credentials), Cognito auth, API Gateway per-method throttling (AWS WAF and Cognito Plus are opt-ins, `-c enableWaf=true` / `-c cognitoPlus=true`: off by default as a cost decision, recommended for production)
- **Data Lake**: S3 raw data archival with partitioned structure for analytics

## Use Cases

1. **Customer Experience Monitoring**: Track sentiment trends across channels
2. **Issue Detection**: Identify urgent problems requiring immediate attention
3. **Product Feedback Analysis**: Categorize and prioritize feature requests/complaints
4. **Web Scraping**: Monitor reviews and feedback from any website
5. **Direct Feedback Collection**: Embed forms in websites/apps to collect customer feedback
6. **Several teams or customers on one deployment**: Each in its own workspace, with its own data, settings and members
