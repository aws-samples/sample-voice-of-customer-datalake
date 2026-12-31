# Plugin Architecture for Data Source Connectors

Every feedback source that the platform polls, receives by webhook or reads from an S3 upload is a
**plugin**: a folder under `voc-datalake/plugins/` with a `manifest.json` and the Python code of its
Lambda functions. The manifest drives both the infrastructure CDK deploys and the settings card the
web app shows. This document is the reference for plugin authors and operators: the manifest
schema, what CDK builds, the base classes, the message contract with the processing queue, secrets,
runtime controls and observability. For a step-by-step walkthrough, start with
[Getting Started with Data Source Plugins](getting-started-plugins.md).

Not every source is a plugin. Manual paste and CSV/JSON import, feedback forms, the email inbox and
Radar scans have their own handlers and write to the same processing queue.

## How it works

```
plugins/<id>/manifest.json ──► lib/plugin-loader.ts (Zod validation, cross-plugin checks)
                                   │
          ┌────────────────────────┼─────────────────────────────┐
          ▼                        ▼                             ▼
  VocIngestionStack           VocApiStack                 scripts/generate-manifests.ts
  ingestor Lambda,            webhook Lambda +            frontend/src/plugins/manifests.json
  schedule (disabled),        POST /webhooks/<id>         (UI fields + enabled flag)
  S3 trigger, shared secret
          │                        │
          └──────────┬─────────────┘
                     ▼
     raw/<id>/… in the raw bucket  +  voc-processing-queue  ──►  processor (docs/processing-pipeline.md)
```

1. **Synth time.** `loadPlugins()` reads every folder under `plugins/` that does not start with `_`,
   validates its manifest and fails the synth on any error. `pluginStatus` in `cdk.context.json`
   decides which plugins get AWS resources.
2. **Deploy time.** CDK creates the ingestor Lambda, its EventBridge schedule (created **disabled**),
   the webhook route and the S3 trigger that the manifest declares. Every plugin's declared secret
   keys seed one shared Secrets Manager secret.
3. **Build time.** `npm run generate:manifests` writes the UI-relevant part of each manifest, plus an
   `enabled` flag from `pluginStatus`, to `frontend/src/plugins/manifests.json`. The SPA's
   `prebuild` runs it.
4. **Run time.** An administrator saves credentials and turns the schedule on in
   **Administration → Sources → Source settings** (`/admin/sources/plugins`). The ingestor fetches items, archives each raw
   item to S3 and sends normalized messages to the processing queue.

Adding a plugin, or changing which plugins are enabled, needs a deploy. Turning a deployed
plugin's schedule on or off does not.

## Folder layout

```
voc-datalake/plugins/
├── _shared/              # Code bundled into every plugin Lambda (base classes, secrets, archive, queue)
├── _template/            # Starter plugin: manifest.json, ingestor/handler.py, README.md
├── conftest.py           # pytest setup for plugin tests (paths, fake environment, no AWS calls)
└── <plugin_id>/
    ├── manifest.json     # Required
    ├── ingestor/         # Polling or S3-triggered Lambda: handler.py (+ any modules it imports)
    ├── webhook/          # Webhook Lambda: handler.py
    └── test/             # pytest tests (optional; pruned from the deployed bundle)
```

Folders starting with `_` are never loaded as plugins. A plugin folder without `manifest.json` is
skipped with a warning.

### Bundled plugins

| Plugin id | Kind | Default schedule | Extras | Guide |
|-----------|------|------------------|--------|-------|
| `webscraper` | Ingestor | `rate(15 minutes)` | | [scrapers.md](scrapers.md) |
| `app_reviews_ios` | Ingestor | `rate(30 minutes)` | Continues long runs in a new invocation of its own function | [mobile-app-reviews.md](mobile-app-reviews.md) |
| `app_reviews_android` | Ingestor | `rate(30 minutes)` | Same as iOS | [mobile-app-reviews.md](mobile-app-reviews.md) |
| `github_issues` | Ingestor + webhook | `rate(30 minutes)` | Signed webhook `POST /webhooks/github_issues`; `updatesItems` | [github-issues.md](github-issues.md) |
| `web_reviews` | Ingestor | `rate(15 minutes)` | `bedrock`, `browser` and `webSearch` capabilities | [web-reviews.md](web-reviews.md) |
| `s3_import` | S3-triggered ingestor | none | `.csv`, `.json`, `.jsonl` uploads to the import bucket; `jobNotices` | [data-lake-structure.md](data-lake-structure.md) |
| `synthetic_reviews` | On-demand ingestor | none | `bedrock` capability; category `synthetic` | [README](../voc-datalake/plugins/synthetic_reviews/README.md) |

All seven are enabled in the committed `cdk.context.json`. A plugin with no credentials or targets
configured runs and finds nothing.

## The manifest

`lib/plugin-loader.ts` defines the schema (`ManifestSchema`). The template's manifest is a
complete minimal example:

```json
{
  "id": "my_source",
  "name": "My Source",
  "icon": "Plugin",
  "description": "Template for creating new plugins",
  "category": "reviews",
  "version": "1.0.0",

  "infrastructure": {
    "ingestor": {
      "enabled": true,
      "schedule": "rate(15 minutes)",
      "timeout": 120,
      "memory": 256
    }
  },

  "config": [
    { "key": "api_key", "label": "API Key", "type": "password", "required": true, "secret": true }
  ],

  "setup": {
    "title": "My Source Setup",
    "color": "blue",
    "steps": ["Go to My Source developer portal", "Create an API key", "Paste the key above"]
  },

  "secrets": {
    "api_key": ""
  }
}
```

### Top-level fields

| Field | Required | Rules | Purpose |
|-------|----------|-------|---------|
| `id` | Yes | 1-32 chars, `^[a-z][a-z0-9_]*$`, equal to the folder name | Names the Lambda, schedule, log group, raw prefix, secret namespace and `source_platform` |
| `name` | Yes | Safe string (below) | English fallback for the card title |
| `icon` | Yes | ≤ 64 chars | Icon word (see [Icons](#icons-and-translations)) |
| `description` | No | Safe string | English fallback for the card description |
| `category` | No | `reviews`, `social`, `import`, `search`, `scraper`, `synthetic` | Grouping; `synthetic` plugins are offered as on-demand generators |
| `infrastructure` | Yes | Object, below | What CDK deploys |
| `config` | No (default `[]`) | ≤ 20 fields | Fields of the settings form |
| `webhooks` | No | ≤ 5 entries `{name, events (≤ 10), docUrl?}` | Webhook information shown on the card |
| `setup` | No | `{title, color?, steps (≤ 15)}`; color `blue`, `orange`, `green` or `gray` | Setup instructions on the card |
| `secrets` | Yes in practice | Keys match `^[a-z][a-z0-9_]*$` (≤ 64), values are strings | Keys and default values seeded into the shared secret ([Secrets](#secrets)) |
| `version` | No | `X.Y.Z` | Shown in the UI manifest |
| `minPlatformVersion` | No | `X.Y.Z` | The platform release the plugin needs: a manifest that names a later one than the repo-root `package.json` `version` fails the load, so the synth stops (each part compared as a number, `8.00.00` = `8.0.0`) |
| `integrity` | No | `{ingestor?, webhook?}` as `sha256-<hex>` | Code hashes, verified on every load when recorded ([Tooling](#tooling)) |
| `capabilities` | No | `{updatesItems?, issueAnalytics?, scraperConfigs?, connectors?}`, no other key (a misspelt one fails the load) | What the platform does differently for this source's records ([Capabilities](#capabilities)) |

A **safe string** is at most 256 characters, has no control characters and does not contain
`<script`, `javascript:` or `data:`. Labels, placeholders, setup steps and webhook names follow the
same rule.

### `infrastructure.ingestor`

| Field | Default | Rules | Effect |
|-------|---------|-------|--------|
| `enabled` | (required) | boolean | Creates the ingestor Lambda |
| `schedule` | none | `rate(<n> minute(s)\|hour(s)\|day(s))` or `cron(...)` | Creates an EventBridge rule, disabled at deploy; the role may invoke its own function (the tick's per-workspace fan-out, an app-review run's next part) |
| `timeout` | 120 | 1-900 seconds | Lambda timeout |
| `memory` | 256 | 128-1024 MB | Lambda memory |
| `bedrock` | false | boolean | Dedicated role with `bedrock:InvokeModel` on the curated model allowlist |
| `browser` | false | boolean | Dedicated role with sessions of the deployment's AgentCore browser (its Web Bot Auth browser and profile, or `aws.browser.v1` with `-c webReviewsBotAuth=false`; [web-reviews.md](web-reviews.md)) |
| `webSearch` | false | boolean | Dedicated role that may read a page through Amazon Bedrock web search and AgentCore Web Search ([Roles](#ingestor-vocingestionstack)). The GPT model is the `web_reviews_search` surface's (Administration → AI models). While such a plugin is enabled and `-c inferenceScope=eu` is not set, the deploy requests its GPT models' agreements in us-east-1 |
| `githubAppSignIn` | false | boolean | With the engineering agents on, a dedicated role that may invoke the GitHub App token function; its webhook's deliveries are checked with an App's secret; one plugin at most ([Capabilities](#capabilities)) |
| `jobNotices` | false | boolean | A run the API started tells its starter when it ends ([realtime.md](realtime.md)): a dedicated role carrying VocCoreStack's `jobs` publish policy (`appsync:EventPublish` on `jobs`) and the Event API's host |
| `selfInvoke` | - | refused | A manifest that sets it fails the load: every scheduled ingestor may invoke its own function, and an unscheduled one may not |

The `cron(...)` pattern admits only digits, spaces and `, - * /`. EventBridge cron expressions need
`?` in one of the day fields, so in practice use `rate(...)`. Without `schedule` the ingestor runs
only when invoked: by **Run now**, by an S3 trigger, or by the API (`s3_import` reprocess,
`synthetic_reviews` generation).

### `infrastructure.webhook`

| Field | Default | Rules |
|-------|---------|-------|
| `enabled` | (required) | boolean |
| `path` | (required) | ≤ 128 chars, starts with `/`, lowercase letters, digits, `-`, `_`, `/`; no `..` or `//` |
| `methods` | `["POST"]` | Up to 4 of `GET`, `POST`, `PUT`, `DELETE` |
| `signatureHeader` | none | `[A-Za-z0-9-]+`, ≤ 64 chars |
| `signatureMethod` | none | `[a-z_]+`, ≤ 32 chars |
| `memory` | 256 | 128-1024 MB: the receiver's Lambda memory (pin it in `lib/sizing/policy.ts` too) |

The route is always `/webhooks/<id>`, whatever `path` says. `signatureHeader` and
`signatureMethod` are informational, by design: CDK never acts on them, because the handler verifies
the request ([Writing a webhook](#writing-a-webhook)) and a signature scheme is more than a header
name; they stay accepted so a manifest that names them keeps loading. Set `path` to `/webhooks/<id>`
so the manifest matches the route.

### `infrastructure.s3Trigger`

| Field | Rules | Effect |
|-------|-------|--------|
| `enabled` | boolean | Invokes the plugin's ingestor on `ObjectCreated` in the S3 import bucket |
| `suffixes` | Up to 5, each `^\.[a-z0-9]+$` and ≤ 10 chars | One event notification per suffix |

The trigger needs an enabled ingestor. The ingestor gets read access to the import bucket and
`S3_IMPORT_BUCKET`, and must ignore records for any other bucket.

### Capabilities

Platform code never branches on a plugin id (TENETS.md tenet 5): a source that needs different
handling declares it in its manifest, and the platform finds the plugin by the declaration. Since
8.00.00 the manifest generator (`npm run generate:manifests`, `scripts/generate-manifests.ts`) writes
every plugin's capabilities (`lib/plugin-capabilities.ts`) to `lambda/shared/plugin_capabilities.json`
(the Python Lambdas, `lambda/shared/plugin_capabilities.py`), `lambda/stream/src/plugin-capabilities.json`
(the assistant, and the web app's assistant cards through `@stream/plugin-capabilities`) and each entry's
`capabilities` in `frontend/src/plugins/manifests.json` (`frontend/src/plugins/capabilities.ts`);
`lib/plugin-capabilities.test.ts` fails when one differs from the manifests (regenerate and commit). The
stacks read the manifests themselves. Two guards fail on a string literal whose whole text is a bundled
plugin's id anywhere in deployed code: `lib/no-plugin-id-branches.test.ts` (the stacks, the CDK app, the
web app, the assistant) and `lambda/shared/test/test_no_plugin_id_branches.py` (`lambda/` and
`plugins/_shared/`). A plugin's own folder and tests may name ids.

| Declaration | Read by | Effect | Declared by |
|-------------|---------|--------|-------------|
| `capabilities.updatesItems` | the feedback processor (`UPDATE_CAPABLE_SOURCES` env, `lambda/shared/source_updates.py`) | A record from the source that carries `issue_attributes` is refreshed in place when a newer copy arrives, instead of being skipped as a duplicate | `github_issues` |
| `infrastructure.ingestor.jobNotices` | `ingestion-stack.ts`, `ingestion-roles.ts` | Dedicated role + the `jobs` publish policy and host; a reprocess run's end reaches its starter (docs/realtime.md) | `s3_import` |
| `infrastructure.ingestor.bedrock` / `browser` / `webSearch` | `ingestion-roles.ts` | Dedicated role with the Bedrock / browser / web search grants | `bedrock`: `web_reviews`, `synthetic_reviews`; `browser`, `webSearch`: `web_reviews` |
| `infrastructure.webhook.memory` | `api-stack.ts` | Receiver MemorySize | `github_issues` (512) |
| `capabilities.issueAnalytics` | `GET /metrics/github` (`lambda/shared/github_metrics.py` `ISSUE_SOURCE`), the release watch, the engineering agents' issue triggers, the assistant's `get_metrics` issues metric, the dashboard's issues panel | Its records are issues with releases and labels (`issue_attributes`), which the issue analytics read | `github_issues` |
| `capabilities.scraperConfigs` | the scrapers and integrations APIs (`/scrapers`, the `configs` checks), the Source policies page, the source picker | Its settings are a list of scrapers, each checked by the scraper rules and the URL policy; its reviews carry each scraper's name, never the plugin's id | `webscraper` |
| `capabilities.connectors` `{identityField, kind, sourceSuffix?}` | `/integrations/{source}/apps` and `GET /scrapers/connectors`, the assistant's `create_app_connector`, the Data sources page | A multi-instance plugin: `kind` `app_store` / `google_play` (an app, its reviews under `<app_name><sourceSuffix>`) or `review_page` (a target the route checks and mints a source id for); `identityField` names the same app or page twice | `app_reviews_ios` (`app_id`, `app_store`, `_iOS`), `app_reviews_android` (`package_name`, `google_play`, `_Android`), `web_reviews` (`url`, `review_page`) |
| `infrastructure.ingestor.githubAppSignIn` | `ingestion-roles.ts`, `engineering-app-tokens.ts`, the engineering agents' issues source | With the engineering agents on: a dedicated role that may invoke the GitHub App token function, its name in `ENGINEERING_APP_TOKENS_FUNCTION`, the webhook's App secrets; one plugin at most | `github_issues` |
| `infrastructure.s3Trigger` | the S3 import API (`lib/stacks/api-s3-import-lambda.ts`), the integrations API (Run now refused in a workspace), the source picker (admin-only) | The S3 import: one plugin exactly | `s3_import` |
| `infrastructure.ingestor.browser` | the design capture (`lib/stacks/design-capture.ts`), which reuses its browser modules | One plugin exactly | `web_reviews` |

Every declaration is off by default. `updatesItems` is read from every loaded plugin, enabled or
not (`processing-stack-consolidated.ts`).

### `config` fields

| Property | Rules | Purpose |
|----------|-------|---------|
| `key` | `^[a-z][a-z0-9_]*$`, ≤ 64 | Stored as `<id>_<key>` in the shared secret |
| `label` | Safe string | Field label |
| `type` | `text`, `password`, `textarea`, `select` | Input type (`password` is masked with show/hide) |
| `required` | default false | Shown as required |
| `placeholder` | Safe string | Placeholder text |
| `secret` | default false | Write-only once saved: `GET /integrations/<source>/credentials` never returns its value |
| `options` | `[{value, label}]` | Choices of a `select` |

`PUT /integrations/<source>/credentials` saves every config value to the shared secret as
`<id>_<key>` (in a workspace, to its credentials parameter of the plugin), whether or not it is
`secret`. Declare in `secrets` the keys your code reads, with their defaults, so the namespace exists
from the first deploy.

### Cross-plugin rules

- The folder name must equal `id`.
- No plugin id may be a prefix of another followed by `_` (`app_reviews` next to `app_reviews_ios`
  fails the synth). Secret keys are namespaced `<id>_<key>`, so the shorter id would also receive
  the longer one's keys.
- Keep scheduled plugin ids short. The schedule rule is named
  `[<prefix>-]voc-ingest-<id>-schedule-<account>-<region>` and EventBridge allows 64 characters.
  In us-east-1 that leaves 21 characters for the id with no deployment prefix. The synth reports
  the budget when a name does not fit ([deployment.md](deployment.md)).

## What CDK builds

Physical names go through the stack's `uniqueName()`: `[<deploymentPrefix>-]<base>-<account>-<region>`.
The bases are listed below.

### Ingestor (VocIngestionStack)

| Resource | Base name / value |
|----------|-------------------|
| Lambda | `voc-ingestor-<id>`, Python 3.15, arm64, handler `handler.lambda_handler`, manifest timeout and memory, the `ingestion-deps` layer (`requests`, `aws-lambda-powertools`, `beautifulsoup4`, app-review scrapers) |
| Bundle | `plugins/<id>/ingestor/*` at the root, plus `plugins/_shared/` as `_shared` and `lambda/shared/` as `shared`; tests and caches pruned |
| Log group | `/aws/lambda/voc-ingestor-<id>`, 30-day retention |
| Schedule | `voc-ingest-<id>-schedule`, created disabled; 2 delivery retries, events older than 1 hour dropped to `voc-ingest-schedule-dlq` |
| Environment | `WATERMARKS_TABLE`, `PROCESSING_QUEUE_URL`, `RAW_DATA_BUCKET`, `SECRETS_ARN`, `WORKSPACE_PARAMETER_PREFIX`, `BRAND_NAME`, `SOURCE_PLATFORM` (= id), `PLUGIN_VERSION` (the manifest `version`), `AGGREGATES_TABLE`, `WORKSPACES_TABLE`, PII-redaction settings; scheduled plugins also `INGEST_SCHEDULE_RULE_NAME` and `IDEMPOTENCY_TABLE`; a `browser` plugin its browser and profile; an `s3Trigger` plugin `S3_IMPORT_BUCKET` |

The schedule retries cover delivery only (a throttled or unreachable function). A failure inside
the ingestor is handled by the [circuit breaker](#circuit-breaker).

**Workspaces** ([multi-workspace.md](multi-workspace.md)). `run_in_workspace` in
`plugins/_shared/base_ingestor.py` routes each event:

- **No `workspace_id`** (a **Run now** or a scraper run sent without `X-Workspace-Id`, an S3 reprocess
  without it, an upload outside `ws/{ws}/`, the scheduled tick's own run): a deployment-wide run, with the
  keys, the shared secret and `raw/` this page describes.
- **A valid `workspace_id`**: a run in that workspace, with its keys (`WS#{ws}#…`), its credentials
  parameter of the plugin (`/voc/ws/{ws}/credentials/<id>`), its config row (`WS#{ws}#PLUGIN_CONFIG` /
  `<id>` in voc-aggregates) and its raw objects (`ws/{ws}/raw/…`). The API sets it from the request's
  resolved `X-Workspace-Id`, never from a body field, and only for the workspace's admins. A workspace
  that is not `active` is refused (`IngestorWorkspaceNotActive`), and a manual run's row ends `error`.
- **A malformed `workspace_id`**: refused (`IngestorEventRefused`), never run deployment-wide.

The scheduled tick first fans out, at most once per tick: it claims its EventBridge event id in
`voc-idempotency`, so a retried delivery fans out no second time, then invokes the function once per
active workspace that enabled the plugin (`PLUGIN#<id>` rows in `voc-workspaces`,
`lambda/shared/workspace_plugins.py`) with `{"workspace_id": ws}`. A new workspace starts with every
plugin the deployment offers enabled, and a workspace's admins turn plugins on and off in **Workspace
settings → Plugins**. A workspace's scheduled run with nothing saved for the plugin is skipped
(`IngestorNotConfigured`), not failed. A failed claim, list read or invoke is logged and metered
(`IngestFanOutFailures`) and does not change the deployment-wide run; the next tick tries again. Then the
tick runs the deployment-wide run.

Once the deployment has been moved into a workspace with the migration scripts
([multi-workspace.md](multi-workspace.md)), the tick's deployment-wide run is skipped while the
migration's freeze is set and after the move (`IngestorDeploymentFrozen`), and any other deployment-wide
run is refused after the move (`IngestorDeploymentMoved`). A freeze row or mark that cannot be read fails
the run.

**Roles** (`lib/stacks/ingestion-roles.ts`). Every plugin's ingestor runs as a role of its own
(`IngestorRole<Plugin>`; since 8.00.00 no plugins share a role). Every ingestor role gets the same base grants:

- read/write on the watermarks table, and read plus `PutItem`/`UpdateItem` on the aggregates table
  (`DeleteItem` only on the breaker's `CIRCUIT#*` and `WS#ws_??????????????????????????#CIRCUIT#*` rows);
- `sqs:SendMessage` on the processing queue;
- `s3:PutObject` under `raw/*` and `ws/ws_??????????????????????????/raw/*` of the raw bucket, with no read
  and no delete (the workspace segment is one id, `ws_` and 26 `?`, because IAM's `*` also matches `/`
  and `#`);
- KMS encrypt/decrypt;
- read of the shared secret (no other secret), on a deployment not on workspaces only: on workspaces there is
  none to read (8.00.00, [Secrets](#secrets));
- `ssm:GetParameter` on its own plugin's credentials parameter of one workspace id
  (`voc/ws/ws_<26 ?>/credentials/<id>`), with `kms:Decrypt` through SSM for that name. The role's
  unconditioned KMS grant makes that no second layer; the GetParameter resource keeps each plugin to its own;
- `GetItem` on `voc-workspaces`: a workspace `META`'s `pk`, `sk` and `status` (a workspace that is not
  active gets no new data), and the migration's freeze row and mark;
- `comprehend:DetectPiiEntities`.

On top of the base grants, a plugin's role (every plugin has its own since 8.00.00) also holds, for:

- a schedule: for the tick's fan-out, `dynamodb:PutItem` on `voc-idempotency` for its own
  claim keys (`ingestor#fanout#<id>#*`) only, `dynamodb:Query` on `voc-workspaces` for its own
  `PLUGIN#<id>` partition only, and `lambda:InvokeFunction` on its own function (which the app-review
  continuation parts use too); no `events:` action (since 8.00.00 the circuit breaker disables no rule);
- `bedrock: true`: `bedrock:InvokeModel` on the allowlisted models (call them through
  `shared/converse.py`, which resolves the model per surface);
- `browser: true`: `bedrock-agentcore:StartBrowserSession` / `StopBrowserSession` /
  `SaveBrowserSessionProfile` on the deployment's browser (`browser-custom/<id>`, or `aws.browser.v1`
  with `-c webReviewsBotAuth=false`), Start and the save on its browser profile, and
  `ConnectBrowserAutomationStream` on `*` (that action has no resource type);
- `webSearch: true`: `bedrock-mantle:CreateInference` on `project/default` and
  `bedrock-websearch:InvokeSearch` / `InvokeFetch` on `*` held by `aws:RequestedRegion`, both in us-east-1
  (`WEB_SEARCH_REGION`) whatever the app region, and neither under `-c inferenceScope=eu`; never
  `bedrock-websearch:ExternalWebAccess`, so a fetch reads Amazon's cache only. Also
  `bedrock-agentcore:InvokeWebSearch` on the app region's AWS-managed tool (`aws:tool/web-search.v1`),
  under every inference scope;
- `jobNotices: true`: the `jobs` publish policy.

- `githubAppSignIn: true` (since 8.00.00 a declaration, no longer keyed on the plugin's id): with the
  engineering agents on (the default; `-c engineeringAgents=false` opts out), its own role with
  `lambda:InvokeFunction` on the GitHub App token function (`voc-engineering-app-tokens`) and its name in
  `ENGINEERING_APP_TOKENS_FUNCTION` ([github-issues.md](github-issues.md)); the same grant as before, for
  `github_issues`.

An app-review run (`app_reviews_ios`, `app_reviews_android`) continues a long run in a new invocation
of its own function, with the grant its schedule brings; each part of a run in a workspace carries its
`workspace_id`.

A plugin cannot declare IAM policies, tables, buckets, VPC settings or raw CloudFormation. Anything
beyond the capabilities above needs a change to the stack code.

### Webhook (VocApiStack)

| Resource | Value |
|----------|-------|
| Lambda | `voc-webhook-<id>`, Python 3.15, arm64, 30-second timeout, the manifest's `infrastructure.webhook.memory` (default 256 MB; `github_issues` 512 MB), the API layer |
| Bundle | `plugins/<id>/webhook/*` plus `_shared` and `shared`, like an ingestor |
| Route | `/webhooks/<id>` and `/webhooks/<id>/{ws}` (a workspace's endpoint, below) for each manifest method, no authorizer, no CORS preflight |
| Throttle | 10 requests per second, burst 20, per route (the `{ws}` route is one more bucket, shared by every workspace) |
| Environment | `PROCESSING_QUEUE_URL`, `SECRETS_ARN`, `BRAND_NAME`, `SOURCE_PLATFORM`, `PLUGIN_VERSION`, `RAW_DATA_BUCKET`, `AGGREGATES_TABLE`, `WORKSPACES_TABLE`, `WORKSPACE_PARAMETER_PREFIX`, PII-redaction settings |

All webhook Lambdas share one role:

- KMS, `sqs:SendMessage` on the processing queue and Comprehend PII detection;
- `secretsmanager:GetSecretValue` on the shared secret;
- `ssm:GetParameter` on the webhook plugins' credentials parameters of one workspace id
  (`voc/ws/ws_<26 ?>/credentials/<id>`), with `kms:Decrypt` through SSM for those names;
- `dynamodb:GetItem` on the aggregates table (the source profile);
- on `voc-workspaces`, `GetItem` of a workspace `META`'s `pk`, `sk` and `status`, of a `PLUGIN#*` row's
  key, and of the migration's freeze row, mark and the `default` slug's guard; no write;
- `s3:PutObject` on `raw/<id>/*` and `ws/{one workspace id}/raw/<id>/*` for each enabled webhook plugin;
- with the engineering agents on (the default), `ssm:GetParameter` on the GitHub Apps' webhook secrets
  (`/[<prefix>-]voc/engineering/_github-app/*/webhook`), for the `github_issues` receiver (8.00.00: on a
  workspace's route only for an App that is the workspace's own, its App row in `voc-agents`).
- with the engineering agents on, `dynamodb:GetItem` on voc-agents' `CONNECTIONS#ws_<26 ?>` rows, of their keys and
  `removed` only (8.00.00, a workspace's App ownership; env `ENGINEERING_CONNECTIONS_TABLE`).

Webhooks have no feedback-table access.

<a id="a-workspaces-webhook-endpoint-since-70600"></a>

### A workspace's webhook endpoint

`POST /webhooks/<id>/{ws}` is a workspace's own endpoint
([multi-workspace.md](multi-workspace.md#per-workspace-configuration)). The `{ws}` value is only the key
of that workspace's stored row: it must be the well-formed id of an active workspace that has enabled
the plugin (its `PLUGIN#<id>` / `WS#{ws}` row, **Workspace settings → Plugins**). The webhook secret and
the plugin's settings (for `github_issues`: the repositories and labels) then come from that
workspace's own parameter of the plugin, `/voc/ws/{ws}/credentials/<id>`, never from the shared secret.
A verified delivery is archived under `ws/{ws}/raw/<id>/` and queued with that workspace.

Every failure gets the same answer as a bad signature (`github_issues`: 401, after the body checks), so
the answer does not say whether a workspace exists or uses the plugin: a malformed or unknown id, a
workspace being deleted, a workspace that has not enabled the plugin, a parameter that is missing or
holds no webhook secret, a signature made with another workspace's secret and an unsigned delivery. Since
8.00.00 the signature check does the same work on every path: with no secret to check, the HMAC over the body is
still computed (with a random key of the container's) and compared, then refused, so a large body costs the same
whether the workspace routes or not. What still differs is the stored reads: a workspace that routes also costs
its plugin row and, at most once a minute per container, its parameter. This difference stays by design (the
owner's decision of 2026-12-28): equalising it would add a DynamoDB read to every delivery that routes nowhere, a
cost the platform pays per forged request (tenet 7), and what it leaks is small: one item read and, at most once a
minute, one parameter read, close to a delivery's own network jitter.

A warm Lambda container keeps a workspace's secret for 60 seconds and then reads it again, so a
rotated webhook secret takes effect in every container within 60 s, and a flood of forged deliveries
costs no extra secret read.

Load: the `{ws}` route has one stage throttle for every workspace together (API Gateway keys a method
setting by resource path, not by the path's value), so a busy or hostile sender to one workspace's
endpoint can push other workspaces' deliveries into 429s, never the deployment's route. The plugin's
scheduled ingestor then fills the gap. This stays by design (8.00.00): the throttle refuses before any
Lambda runs, so a counter per workspace in DynamoDB could not keep one workspace's deliveries from
another's 429s (it would only add a write to every delivery); a throttle per workspace would need a usage
plan or a WAF rule per workspace, a fixed cost (tenet 7). A delivery's volume is the sender's own events,
and each one is signed with the workspace's own secret.

`/webhooks/<id>` stays deployment-wide; once the deployment has been moved into a workspace with the
migration, its deliveries go to that workspace. The source card in the web app shows the address of its scope
(8.00.00): in a workspace's scope that workspace's own `<api>/webhooks/<id>/<workspace id>`, in the deployment's
(`?scope=deployment`, or outside every workspace) `<api>/webhooks/<id>`. A workspace's webhook secret is saved with the integrations API's credentials
route in that workspace.

### S3 trigger and the shared secret

- **S3 trigger:** `ObjectCreated` notifications on the import bucket `voc-import` for each suffix.
  The bucket is versioned, KMS-encrypted and expires staged files after 90 days: it is an inbox. The
  ingestor keeps each file's original in the raw lake (`raw/s3_import/…`; `ws/{ws}/raw/s3_import/…`
  for a run in a workspace, `plugins/_shared/raw_original.py`) when the `s3_import` profile keeps
  whole files, and a reprocess needs the staged file
  ([data-lake-structure.md](data-lake-structure.md#every-ingested-source-has-a-raw-copy)). An
  upload's trigger names no workspace: an upload under `ws/{ws}/` runs in that workspace
  (read from its key), every other upload deployment-wide
  ([multi-workspace.md](multi-workspace.md)).
- **Shared secret:** `voc-datalake/api-credentials` (with the account/region suffix), seeded with
  every loaded plugin's `secrets` as `<id>_<key>`, plus `webscraper_configs: "[]"`. The API saves
  plugin credentials, app connectors and scraper configs there for a request without
  `X-Workspace-Id`. The webhooks and the ingestors' deployment-wide runs read it. A run in a workspace
  reads that workspace's own settings of its plugin instead: the SSM Parameter Store SecureString
  `/voc/ws/{ws}/credentials/{plugin}` (standard tier, at most 4 KB) and its config list's voc-aggregates
  row `WS#{ws}#PLUGIN_CONFIG` / `{plugin}`. The integrations and scrapers APIs write those for a request
  sent with that workspace's `X-Workspace-Id`, the names built from the resolved workspace and the
  route's plugin only; nothing saved yet reads as nothing configured. The ingestion stack outputs
  `ApiSecretsArn`, `LoadedPlugins` and `EnabledPlugins`.

## Writing an ingestor

An ingestor subclasses `BaseIngestor` (`plugins/_shared/base_ingestor.py`) and implements one
generator, `fetch_new_items()`:

```python
import os
import sys
from collections.abc import Generator

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from _shared.base_ingestor import BaseIngestor, logger, metrics, run_in_workspace, tracer
from shared.invocation_cost import measure_invocation_cost
from shared.ws_repo import WorkspaceScope


class MySourceIngestor(BaseIngestor):
    def __init__(self, scope: WorkspaceScope | None, execution_id: str | None = None):
        super().__init__(scope, execution_id=execution_id)
        self.api_key = self.secrets.get("api_key", "")  # bare key, prefix stripped

    def fetch_new_items(self) -> Generator[dict, None, None]:
        if not self.api_key:
            logger.warning("No API key configured for My Source")
            return
        last_id = self.get_watermark("last_id")
        ...  # call the source's API and yield one dict per item


@logger.inject_lambda_context
@tracer.capture_lambda_handler
@metrics.log_metrics(capture_cold_start_metric=True)
@measure_invocation_cost
def lambda_handler(event, context):
    execution_id = event.get("execution_id") if isinstance(event, dict) else None
    return run_in_workspace(event, lambda scope: MySourceIngestor(scope, execution_id=execution_id).run())
```

The scope comes from the event, through `run_in_workspace`: a valid `workspace_id` runs in that workspace, an
event that names none runs deployment-wide (`scope` is `None`), a malformed one is refused, and the scheduled tick
also fans out to the workspaces that enabled the plugin. Never build the scope yourself.

Pass `execution_id` into the constructor. On a manual run the constructor clears the cached secret
before reading it, so credentials saved a moment earlier are used. Assigning `execution_id` after
construction skips that, and `plugins/test_manual_run_guard.py` fails on it.

### What `BaseIngestor` provides

| Member | Behaviour |
|--------|-----------|
| `self.scope` | The run's workspace (`WorkspaceScope`) from its event, or `None` for a deployment-wide run. Pass it as the constructor's first argument |
| `self.secrets` | This plugin's keys: from the shared secret, prefix stripped (a deployment-wide run), or from the workspace's credentials parameter of the plugin, `/voc/ws/{ws}/credentials/<id>`, with `configs` from its config row, read fresh (a run in a workspace). Read in `__init__` |
| `self.source_platform` | The plugin id (`SOURCE_PLATFORM`) |
| `get_watermark(key, default=None)` / `set_watermark(key, value)` | String values in the watermarks table under `<id>#<key>` (`WS#{ws}#<id>#<key>` in a workspace). A read or write error is logged, not raised |
| `normalize_item(item)` | Archives the raw item and builds the queue message (below) |
| `send_to_queue(items)` | Applies the source policy, sends in batches, retries failed entries and raises if any item could not be queued. Returns the confirmed count |
| `run()` | The whole run, below |

`run()` does the following:

1. Returns `{"status": "skipped", "reason": "circuit_breaker_open"}` when the breaker is open.
2. On a scheduled run (no execution id), records the run first: it puts `SCHEDULED_RUN#<id>` /
   `<started_at>#<run id>` (`running`, a day's `ttl`) in the aggregates table, `WS#{ws}#SCHEDULED_RUN#<id>` in a
   workspace (since 8.00.00). The deployment's row lets the migration into a workspace see a run under way: if that
   put fails, the run returns `{"status": "skipped", "reason": "run_not_recorded"}` with the
   `IngestorRunNotRecorded` metric and a `plugin.skipped` audit event, fetching nothing; the next tick runs it. A
   workspace's row is what `GET /sources/status` answers its admins (`scheduled_run`, with the run's `errors`): if
   that put fails, the run goes on and counts `ScheduledRunNotRecorded`.
3. On a manual run, writes `status: running` to the `SOURCE_RUN#<id>` row (`WS#{ws}#SOURCE_RUN#<id>` in a workspace).
   The steps below write the run's end to that row, or to the scheduled run's own.
4. Iterates `fetch_new_items()`, normalizes each item and sends a batch to SQS every 100 items. Every
   watermark the fetch writes (`set_watermark`) is staged meanwhile, and read back as written
   (`get_watermark`), so the run sees its own.
5. Sets the `last_id` watermark to the id of the **last item yielded**. Order your items, or manage
   your own watermark keys, if "last" is not "newest" for your source. Once every batch was sent, the
   staged watermarks are written. A run that fails (a send, or an exception from a later step) writes
   none of them, so the next run reads those items again and the processor's duplicate check
   (`check_duplicate`) skips the ones that did reach the queue. That includes a source's own
   `<…>_last_run`, so a source whose run fails is due again at its next tick, whatever its frequency.
   Outside `run()` a watermark is written at once.

   A run the Lambda's timeout ends is a failed run too, so an ingestor whose run can outlast it ends
   itself first:
   - web reviews and GitHub keep a reserve;
   - app reviews checks its budget between apps and, inside an app, between its storefronts and pages,
     keeping time to send what it holds (a collection cut short moves none of the app's dated watermarks,
     and its first storefront is always started); since 8.00.00 it keeps where it stopped as the app's backfill
     cursor (`plugins/_shared/backfill_cursor.py`, [mobile-app-reviews.md](mobile-app-reviews.md)) and the app's
     next collection goes on from there;
   - the webscraper starts no page with less than `RESERVE_SECONDS` (90 s) left. The scraper it stops
     in keeps its `last_run` and its place (`scraper_<id>_resume`), and the ones after it wait for the
     next run. That run takes the longest-waiting scrapers first, and a scraper with a place reads its
     first page (the newest on a listing, 8.00.00), then on from the place to its end (a pass that ends
     clears it).

   Web reviews gives a resumed read's page up after three failed reads of it in a row
   (`MAX_FAILED_RUNS`), or six that lost the browser (`MAX_LOST_RUNS`, counted apart).

   **A message SQS refuses as malformed is set aside.** This applies when every failure of a send is
   an entry SQS refused with `SenderFault` and a code that means the message itself is bad
   (`_shared/sqs_utils.py` `MESSAGE_FAULT_CODES`: `InvalidMessageContents`, `InvalidParameterValue`,
   `MessageTooLong`, `MessageTooLarge`, `InvalidAttributeName`, `InvalidAttributeValue`), or a message
   is over the processing queue's 1 MiB (`MAX_MESSAGE_BYTES`, equal to
   `PROCESSING_QUEUE_MAX_MESSAGE_BYTES` in `lib/stacks/ingestion-processing-queue.ts`; refused as
   `MessageTooLong` before any call). Batches are split by bytes too, so a batch of valid messages is
   never refused whole.
   - An item whose message names its raw object (`s3_raw_uri`) is set aside and the run goes on: its
     watermarks move. It is counted (`IngestSetAside`, dimension `source`) and named on the run's row,
     `<id>: set aside, SQS refused it (<code>); its raw object: <key>` (the key as Data explorer shows it).
   - An item whose source's policy keeps no raw copy (redact, summary-only) can never be replayed. It
     holds the watermarks back for two runs and is dropped on its third in a row (`MAX_REFUSED_RUNS`):
     counted (`IngestSetAside` with `outcome=dropped`), named on the completed run's row,
     `<id>: dropped, SQS refused it (<code>) on <n> runs in a row; no raw copy was kept by the source's
     policy (<source>)`, and the watermarks move. Since 8.00.00 a **redact** source's message is first
     kept in quarantine (`lambda/shared/quarantine.py`), as the policy left it (redacted), and the line
     ends `; its redacted message is kept at <key>`: `quarantine/<source>/<YYYY>/<MM>/<DD>/<stem>/<sha16>.json`,
     or the same under a workspace's `ws/<ws>/` for a run in one. The object is write-once (a message
     dropped again maps to the same key) and never expires: only voc-retention deletes it (a source's
     retention window, an erasure by any field, a whole-source erasure:
     `lambda/jobs/retention/quarantine.py`), and a workspace's hard delete with the rest of `ws/<ws>/`; a
     workspace's export carries it. Data explorer shows it read-only. A quarantine write that fails, or no
     `RAW_DATA_BUCKET`, fails the run (its watermarks stay back), so nothing is dropped unkept. A
     **summary-only** source's message is never kept, by design: that policy stores derived fields only. Counts are of each try, so an item dropped on a run
     that then fails for another cause is counted again on the next. A completed run marks the item
     dropped, so the same item read again is dropped at once and only logged. Its runs in a row are
     counted by item id under the source's `refused_runs` watermark, written at once (a failed run keeps
     it; the newest 200 items kept). A run that completes ends the count of each item it handed on and
     did not drop, and only theirs, so a run in parts (app reviews) keeps the other parts' counts. An
     item whose id changes every run never reaches its own bound, so the source's runs in a row held
     back by such items are counted too, under its `refused_held_runs` watermark (8.00.00): on the
     source's third the run drops every such item it holds back, named
     `<id>: dropped, SQS refused it (<code>) while its source was held back 2 runs in a row by refused
     items; …` and counted the same way, and its watermarks move. A completed run that did so marks the
     source, so the next run drops such an item at once (named and counted: its id is new); a completed
     run with no such item ends the count.
   - Anything else holds the watermarks back and counts no refused run: a throttle, a timeout, access
     denied, a KMS key's error, a code not listed, a response that does not account for its entries, a
     refused item with no raw object for another cause (no `RAW_DATA_BUCKET`, a raw write that failed),
     one with no id, and a profile or a count that cannot be read.

   **To replay an item set aside:** open its raw key in **Data explorer** (the raw-data bucket; a
   workspace's admins in their workspace). The object's `raw_item` is the item as the ingestor
   yielded it. Save a new object under `raw/<source>/` (any new name: `raw/` is write-once) whose
   content is the processor's message for it (`shared/ingest_schemas.py` `IngestMessage`: `id`,
   `source_platform` (the source the key names), `text` and `created_at` required, the optional
   fields it lists, no other field). Take its values from `raw_item` (`created_at` its date, else the
   object's `ingested_at`), fix what SQS refused (most often its size: trim the text), and turn
   **Sync to DynamoDB** on (`PUT /data-explorer/s3`, `sync_to_dynamo: true`). The route queues it under
   the source's PII policy, and the processor's duplicate check keeps it from being stored twice.
6. On success: clears the circuit breaker, writes `completed` with `items_found`, returns
   `{"status": "success", "items_processed": n}`.
7. On an exception: emits `IngestionErrors`, writes `error` with the exception **type** only
   (the run row is visible to every signed-in user; the full message stays in the logs), records a
   circuit-breaker failure and re-raises.

A construction failure (for example, no secret key under the plugin's prefix) is reported the same
way before it propagates. See [Secrets](#secrets).

### Item fields

`fetch_new_items()` yields plain dicts:

| Field | Required | Notes |
|-------|----------|-------|
| `id` | Yes | Stable id from the source, ≤ 256 chars. The processor de-duplicates on `source_platform` + `id` |
| `text` | Yes | The feedback, ≤ 50,000 chars. A message without text fails validation and is dead-lettered |
| `created_at` | Recommended | ISO 8601. Missing or unparseable values fall back to the ingestion time. More than one day in the future is refused |
| `rating` | No | Number from 1 to 10 |
| `url` | No | `http://` or `https://`, ≤ 4,096 chars. Stored as the item's `source_url` |
| `channel` | No | Sub-channel such as `review` or `comment` (default `unknown`), ≤ 128 chars |
| `author` | No | Trimmed, cut at 256 chars |
| `title` | No | Trimmed, cut at 500 chars |
| `brand_handles_matched` | No | Up to 10 strings |
| `dimensions` / `tags` | No | Values the source already knows; the processor keeps only what the dimensions config admits ([dimensions.md](dimensions.md)) |
| `issue_attributes` | No | Issue-tracker fields (`github_issues`) |
| `refresh_only` | No | `True` with `issue_attributes`: a refresh of the stored copy alone, never a new item (8.00.00) |
| `radar_brand_key` | No | The Radar brand the source's config names; its reviews go to Radar, not to feedback ([radar.md](radar.md)) |
| `source_platform_override` | No | Archive and send under a different source id |

A `url` that still contains a control character, an invisible format character or a Unicode
line/paragraph separator after trimming fails validation and dead-letters the item. Percent-encoded
characters such as `%0A` are fine.

### Normalization, archive and source policy

`normalize_item()` produces the message the processor validates: `id`, `source_platform`,
`source_channel`, `url`, `text`, `rating`, `created_at`, `ingested_at`, `brand_name`,
`brand_handles_matched`, the optional fields above, and `s3_raw_uri`; for a run in a workspace
`send_to_queue` adds its `workspace_id` last, so no item field can set it. `brand_name` is the deployment's
`brandName` for a deployment-wide run and the workspace's own brand (or none) for a run in a workspace, never part of
the stored item's key (8.00.00, `lambda/shared/workspace_brand.py`). It first writes the raw item
to `raw/<id>/<yyyy>/<mm>/<dd>/<item stem>/<sha16>.json` (`ws/{ws}/raw/<id>/…` for a run in a workspace), partitioned by the item's own `created_at`
date: one folder per item, one write-once object per distinct content (`<sha16>` hashes
`raw_content` + `raw_item`, never a timestamp). A re-ingest of unchanged content writes nothing (S3
answers 412 to the `If-None-Match: *` put and the existing URI is used); changed content is a new
object next to the old one, never an overwrite ([data-lake-structure.md](data-lake-structure.md)). The
object carries S3 metadata `connector` (the plugin id; `webhook_<id>` from a webhook) and
`connector-version` (the manifest `version`, env `PLUGIN_VERSION`), and the JSON envelope a
`connector` field with both. If the S3 write fails, the item is sent inline in `raw_data`
instead, so the feedback is not lost.

Before archiving and before queueing, the source's profile applies its PII policy (`allow`, `redact`
or `summary_only`, [source-policies.md](source-policies.md)). A `redact` or `summary_only` source
keeps no raw copy. If the profiles cannot be read, the run fails and is retried rather than
archiving under the default.

## Writing a webhook

A webhook subclasses `BaseWebhook` (`plugins/_shared/base_webhook.py`) and implements
`parse_webhook_payload(body, headers) -> list[dict]`, returning items in the same shape as an
ingestor yields. `handle(event, context)` decodes the body, calls the parser, normalizes
(`source_channel` defaults to `webhook`, `is_webhook: true`) and queues the items. The base
`normalize_item()` archives each item with `archive_raw_item()` (`_shared/raw_archive.py`, connector
`webhook_<id>`), under `raw/<id>/` or the routed workspace's `ws/{ws}/raw/<id>/`, as an ingestor does.

`handle()` performs **no authentication**. The route is public, so the plugin's `lambda_handler`
must verify the request before calling it. The handler must first route the delivery with
`delivery_workspace(event)` and build the webhook with its result: `handle()` answers 401, and
handles nothing, for a delivery on a workspace's route (`/webhooks/<id>/{ws}`) that was not routed to
a workspace. A routing read that fails is the plugin's 500. `github_issues` is the reference
implementation (`plugins/github_issues/webhook/handler.py`):

- no `webhook_secret` configured: 503, every delivery refused (on the deployment's route; on a
  workspace's route this is the 401 below);
- a body that cannot be decoded: 400;
- body over 1,000,000 bytes: 413;
- `X-Hub-Signature-256` missing or not equal, under `hmac.compare_digest`, to
  `sha256=` + HMAC-SHA256 of the exact body: 401. A delivery from the source's own GitHub App
  is checked against that App's webhook secret instead: on the deployment's route, and (8.00.00) on a
  workspace's route for the workspace's own App only ([github-issues.md](github-issues.md)).

Each refusal emits a `webhook.rejected` audit event and the `WebhookRejected` metric. A verified
delivery answers 200, an invalid JSON body 400, an unreadable source policy 503 and any other
failure 500. While the migration's freeze is set ([multi-workspace.md](multi-workspace.md)), a verified
delivery to the deployment's route answers a retryable 503 with `Retry-After`, before anything is
archived or queued.

A webhook has no manual run, and providers stop retrying after a while. While its secret is
missing or mis-prefixed, every delivery fails with a 5xx. Pair a webhook with a scheduled ingestor
that polls the same items, as `github_issues` does, so the processor's de-duplication fills any gap.

## The queue message contract

The processor validates every message against `IngestMessage` in `lambda/shared/ingest_schemas.py`
(Pydantic, unknown fields forbidden). Since 8.00.00 a producer never sends one: the source policy every
producer calls first folds each top-level field `IngestMessage` does not declare into `metadata`
(`lambda/shared/message_fold.py`: at most 20 fields and 16 KiB, flat values only, a string cut to 1,000 characters,
never over a metadata key the message has or one the schema declares; a field left out is logged by name), so the
policy's redaction covers it. A rating of 0 is read as no rating (the field left out), never as a 0 score. A message that fails is logged to the `LOGS#validation#<source>`
rows read by `GET /logs/validation`, counted in `ValidationFailures` and goes to
`voc-processing-dlq` after three receives.

| Limit | Value |
|-------|-------|
| `id` | 1-256 chars, not blank after control characters are stripped |
| `source_platform` | 1-256 chars |
| `text` | 1-50,000 chars; control characters removed, 3+ newlines collapsed to 2 |
| `rating` | 1-10 |
| `url`, `source_url` | ≤ 4,096 chars, `http(s)://` only |
| `source_channel` / `channel` | ≤ 128 chars |
| `language` | `xx` or `xx-XX` |
| `brand_handles_matched` | ≤ 10 entries |
| `dimensions` | ≤ 10 entries; keys ≤ 32, values ≤ 64 chars |
| `metadata` | Typed keys (`MessageMetadata`) and other flat keys: keys ≤ 64 chars, primitive values ≤ 1,000 chars; ≤ 192 KiB in all as UTF-8 JSON (`MAX_METADATA_BYTES`) |
| `s3_raw_uri` | ≤ 512 chars |
| `issue_attributes` | Issue-tracker sources only (`IssueAttributes`: kind, repo, number, labels, …) |
| `refresh_only` | With `issue_attributes` only: refreshes the stored item in place and never stores a new one (an issue that left its source's filter, 8.00.00) |
| The whole message | What the item stores of it (every field but an inline `raw_data`, as UTF-8 JSON) ≤ 340 KiB (`MAX_STORED_MESSAGE_BYTES`: DynamoDB's 400 KB item less 60 KiB for the enrichment), refused before any model call; the widest a real source sends is about 330 KB |

The base classes build conforming messages. Code that builds messages by hand must stay inside
these limits.

## Secrets

A run or a delivery in a workspace reads that workspace's own SSM SecureString of its plugin,
`/voc/ws/{ws}/credentials/{plugin}` ([multi-workspace.md](multi-workspace.md#credentials)), and IAM keeps each
plugin's role to its own plugin's parameter. A deployment on workspaces (`-c workspacesNative`, every new
deployment since 8.00.00, and an existing one once migrated) has nothing else: no shared secret is read or
written there, no Lambda is told `SECRETS_ARN`, an ingestor run naming no workspace is refused, and a delivery to
`/webhooks/{plugin}` is either the moved workspace's (a deployment migrated into `default`: once the move's mark is
there and its freeze row is gone, it is `default`'s, checked with `default`'s credentials parameter, while `default` is
active and enabled the plugin; `plugins/_shared/base_webhook.py` `_marked_delivery`, [A workspace's webhook endpoint](#a-workspaces-webhook-endpoint)) or, on a
deployment created on workspaces (no mark), finds no secret to verify it with and is refused. The integrations and scrapers APIs
answer a plugin-settings request naming no workspace with 409 `workspace_required`.

A deployment not yet on workspaces (an existing one before its migration) keeps its deployment-wide path: all
plugins share one Secrets Manager secret. Every ingestor role and the webhook role can read the whole secret, so
the namespace is the boundary between plugins:

- CDK stores each manifest key as `<id>_<key>`. Declare keys by their **bare** name; a key written
  pre-prefixed in the manifest is stored twice-prefixed and never found.
- `filter_plugin_secrets()` (`_shared/plugin_secrets.py`) returns only the keys that start with
  `<id>_`, with the prefix removed. Both base classes reach it from `__init__` through
  `_load_secrets()`, which calls the one shared reader `load_plugin_secrets()` in the same module
  (it reads `SECRETS_ARN` and evicts a cached failed read before filtering).
- It **fails closed**. A missing or malformed plugin identity, a secret that is not a JSON object,
  or no key under the prefix raises `ConfigurationError`. The error names the plugin and the
  expected prefix, never a value or another plugin's keys. The log line starts with
  `Refusing to load plugin secrets`. A delivery to a workspace's webhook endpoint reads that
  workspace's own credentials parameter of the plugin instead; there a parameter that is missing,
  unreadable or not a JSON object is refused like a bad signature, not raised.

Consequences for plugin authors:

- **Declare at least one key in `secrets`.** A plugin with none cannot construct.
  `plugins/_shared/test/test_plugin_secret_isolation.py` fails on such a manifest. If a plugin
  needs no configuration, declare one key anyway, or override `_load_secrets()` to return `{}`.
  Not reading `self.secrets` does not help: the read happens in `__init__`.
- **An empty secret payload is treated as a read failure.** `get_secret` swallows client errors
  into `{}`, so the base classes evict the cached value and raise `SecretUnreadableError`. That
  error is reported (run row, `plugin.failed` audit event) but not counted by the circuit breaker,
  so a few Secrets Manager throttles cannot disable a healthy plugin's schedule. Misconfigurations
  are counted.
- **A scheduled run's secret problem leaves no run row:** the secret is read when the ingestor is
  built, before a scheduled run records its own row. Since 8.00.00 every such failure is counted
  (`PluginSecretsRefused`, by the `voc-ingestion` service and the deployment), and alerting's
  `plugin-secrets-refused` alarm pages on it once an admin turns alerting on (docs/deployment.md); the log line
  `Refusing to load plugin secrets` and the `plugin.failed` audit event say which plugin and why. A workspace's
  nothing-saved is not counted (a scheduled run then skips, a manual one ends its run row in error).

Two guards stop one plugin from reading another's keys through a prefix collision. The loader
refuses a manifest id that is a prefix of another. The integrations API accepts only the
manifest-derived plugin ids as `<source>` on every route, so a request cannot store
`app_reviews_ios_app_id` by addressing an invented source `app_reviews`. Neither guard removes keys
stored before an upgrade: `scripts/plugins/orphan_secret_keys.py` (8.00.00, from `voc-datalake/`, a dry
run first, then `--apply`) lists the shared secret's keys under no loaded plugin's prefix (the
ingestion stack's `LoadedPlugins` output, enabled or not; names only, never a value) and removes them.
`--apply` writes through the integrations and scrapers APIs' own save path, so the script and an API save
never overwrite each other: it takes the secret's lease (`LEASE#shared_secret` in voc-aggregates,
`lambda/shared/leases.py`), reads the secret again under it and lists the orphan keys again from that
read, writes with `lambda/shared/shared_secret_writes.py` (which keeps a save made outside the lease, the
engineering issues config, key by key), then gives the lease back. While another save holds the lease
the run stops with nothing written (the API answers the same case 409; a holder that died frees it
within 180 s), as it does when the secret kept changing during the write: run it again. The dry run takes
no lease and reads no table. The previous version stays as `AWSPREVIOUS`. A key stored under a real
plugin's prefix through another source reads as that plugin's own and is not listed: check such a
plugin's saved values in its settings.

The operator's credentials need, for the dry run: `cloudformation:DescribeStacks` on the ingestion stack
(not with `--secret-arn` and `--plugins`), `secretsmanager:GetSecretValue` on the secret and `kms:Decrypt`
on the deployment's key (it encrypts the secret since 8.00.00). `--apply` also needs
`secretsmanager:DescribeSecret` and `secretsmanager:PutSecretValue` on the secret,
`dynamodb:PutItem` on voc-aggregates (the lease row only: condition `dynamodb:LeadingKeys` =
`LEASE#shared_secret`), `kms:GenerateDataKey*` and `kms:Encrypt` on the same key (Secrets Manager and
DynamoDB call it on the operator's behalf; `kms:ViaService` may hold it to those two services), and
`cloudformation:DescribeStacks` on the core stack (not with `--aggregates-table`).

### Routes that touch plugin resources

`<source>` reaches a secret key, an ingestor function name and a schedule rule name. Writes are
admin-only because they change a shared secret, spend a third-party API's quota or stop ingestion.

| Route | Admin | Purpose |
|-------|-------|---------|
| `GET /integrations/status` | Yes | Which sources have credentials |
| `GET`/`PUT /integrations/<source>/credentials` | Yes | Read (secret fields omitted) and save config values |
| `GET /integrations/<source>/apps` | No | List app/page configs of a multi-target source (public ids and display names only) |
| `POST /integrations/<source>/apps`, `DELETE /integrations/<source>/apps/<app_id>` | Yes | Add or remove one target |
| `GET /integrations/web_reviews/methods` | No | The web_reviews plugin's learned method per review site, the request's workspace's ([web-reviews.md](web-reviews.md#learning-which-method-works)) |
| `DELETE /integrations/web_reviews/methods/<domain>` | Yes | "Re-check methods": clear one site's learned record (audited in a workspace) |
| `POST /sources/<source>/run` | Yes | **Run now**: async invoke with `{execution_id}` (and `app_id` when given) |
| `GET /sources/status` | No | Schedule state and `circuit` per source (`last_error` for admins only), and in a workspace `scheduled_run` (its newest scheduled run there); `?run_status=<source>` its latest run, with `&app_id=` one app's newest run, with `&execution_id=` one run |
| `PUT /sources/<source>/enable` | Yes | Close a tripped breaker, then enable the schedule (400 for a plugin without a schedule) |
| `PUT /sources/<source>/disable` | Yes | Disable the schedule (400 for a plugin without a schedule) |
| `POST /sources/<source>/reset` | Yes | Close a tripped breaker without enabling the schedule |

`POST /sources/<source>/run` writes the `SOURCE_RUN#<source>` row (`status: running`, and the
body's `app_id` when it names one) before it invokes the ingestor; the settings card polls it until
`completed` or `error`. Each app or review page card on the **Data sources** page reads its own
app's newest run (`?run_status=<source>&app_id=<app>`) when it loads, so a reload still shows the last
result, and polls its own run every 2 s while it runs; several pages run at once each show their own.
A plugin whose manifest declares no `schedule` (`s3_import`, `synthetic_reviews`) has no rule: its
card in Administration shows how it runs ("Runs on upload", "Runs on demand") instead of a switch.
Scraper writes (`POST`/`DELETE /scrapers`, `POST /scrapers/{id}/run`, `POST /scrapers/analyze-url`)
are admin-only for the same reasons ([scrapers.md](scrapers.md)).

**In a workspace** ([multi-workspace.md](multi-workspace.md)): a request that sends `X-Workspace-Id`
acts in that workspace (a non-member gets the one 404). "Admin" is then the caller's role there (a
workspace admin, or a platform admin who entered; an editor or a viewer gets 403, and the deployment's
`admins` group grants nothing); the other routes are for any member.

- The credentials routes, `GET /integrations/status`, the app connector routes and the scrapers API's
  list, save, delete and connectors read and write the workspace's own credentials parameter and config
  row ([multi-workspace.md](multi-workspace.md#credentials)). Nothing saved reads as empty. A save whose
  credentials would pass one parameter's 4096 bytes, or whose list would pass the shared secret's own
  limits, answers 400.
- **Run now** runs only a plugin the workspace enabled (409 "Enable this plugin for the workspace
  first" otherwise, before anything is written or invoked). It invokes the ingestor with
  `{execution_id, app_id?, workspace_id}`, `workspace_id` being the resolved workspace (never a body
  field), and writes and reads `WS#{ws}#SOURCE_RUN#<source>`. A **Run now** with nothing saved for the
  plugin ends `error` on its run row, naming `WorkspaceCredentialsNotSet`, and does not count against
  the workspace's [circuit breaker](#circuit-breaker).
- `GET /sources/status` reports the shared schedule rule, the workspace's breaker and, as `scheduled_run`, each
  plugin's newest scheduled run there (since 8.00.00: its status, times, count and `errors`, from
  `WS#{ws}#SCHEDULED_RUN#<id>`, one Query per source asked; `never_run` without one in the last day); **Reset**
  clears the workspace's breaker only.
- **enable** and **disable** answer 400, because the schedule rule serves every workspace. Which
  plugins a workspace runs is set by its `PLUGIN#` rows, which its admins turn on and off in
  **Workspace settings → Plugins**.
- Also refused (400): an app connector or a review page that names a `radar_brand` not on the
  workspace's own Radar brand list; a `configs` key on `PUT /integrations/<source>/credentials` (save the
  lists through `POST /scrapers` and `POST /integrations/<source>/apps`, which check each entry); and a
  **Run now** of `s3_import` (a workspace's S3 import runs from its upload or reprocess, through the S3
  import API).

Without the header, everything is as above.

## Circuit breaker

`plugins/_shared/circuit_breaker.py` stops a plugin that keeps failing: deployment-wide for a run whose
event names no workspace, and per workspace for a run in one ([multi-workspace.md](multi-workspace.md)).

- **Trip:** 5 counted failures within 15 minutes. State lives in the aggregates table: one
  `FAILURES#<id>` / `<iso timestamp>` row per failure (24-hour TTL) and, while tripped,
  `CIRCUIT#<id>` / `TRIPPED` with `tripped_at`, `failure_count` and `last_error` (≤ 500 chars); a
  run in a workspace keeps its own, `WS#{ws}#FAILURES#<id>` and `WS#{ws}#CIRCUIT#<id>`.
- **On trip,** independent steps run, each logged and metered on failure without skipping the
  other: write the `TRIPPED` row, emit a `plugin.disabled` audit event (naming the workspace for a run
  in one). Failure metric: `CircuitBreakerTripRecordFailed`.
- **One rule, every workspace:** the plugin's schedule rule is also what fans its tick out to every
  workspace, so no trip touches it (since 8.00.00, the deployment-wide one included): the tick fans out
  before the deployment-wide run reads its breaker, so a deployment-wide trip stops only the
  deployment-wide runs and a workspace's trip only that workspace's. Only `PUT /sources/<source>/disable`
  turns the rule off.
- **While tripped,** every run of that breaker returns `skipped` at once. A successful run deletes the row.
- **Recovery:** the source card in **Administration → Sources → Source settings** (paused cards first) shows "Paused
  after repeated failures" with the time, count and reason, and that every run is skipped until the source is reset:
  no trip turns the schedule off, so **Reset** (`POST /sources/<source>/reset`) is the way back and only closes the
  breaker. Turning a source whose schedule was turned off by hand back on (`PUT /sources/<source>/enable`) closes the
  breaker too and enables the schedule. Those routes read and clear the
  deployment-wide `CIRCUIT#<id>` row (`lambda/shared/plugin_circuit.py`); with `X-Workspace-Id`, the
  status and **Reset** read and clear that workspace's `WS#{ws}#CIRCUIT#<id>` / `TRIPPED` row only
  (enable is refused there, above). Failure rows are kept on both paths, so a plugin that is still
  broken trips again on its next failure.

## Observability

**Logs.** Each Lambda logs JSON through Powertools to its own log group, including one
`invocation_cost` line per invocation from `measure_invocation_cost`.

**Audit events.** `_shared/audit.py` writes each event as one log line with the message `AUDIT` and
an `audit_event` object (`timestamp`, `action`, `plugin_id`, `success`, `details`). The base classes
emit `plugin.invoked`, `message.ingested` (per item), `plugin.completed`, `plugin.failed`,
`plugin.skipped` (a scheduled run whose own row could not be written), `plugin.disabled` (circuit
breaker), `webhook.received` and `webhook.rejected`. A run in a workspace adds its `workspace_id` to
`details`. Example Logs Insights queries:

```
# Failed runs of every plugin in the selected log groups
fields @timestamp, audit_event.plugin_id, audit_event.details.error_type
| filter message = "AUDIT" and audit_event.action = "plugin.failed"
| sort @timestamp desc

# Rejected webhook deliveries by reason
fields @timestamp, audit_event.details.reason
| filter message = "AUDIT" and audit_event.action = "webhook.rejected"
| stats count() by audit_event.details.reason
```

**Metrics** (CloudWatch namespace `VoC`):

- runs: `ItemsIngested`, `IngestionErrors`, `IngestSetAside` (dimension `source`, plus
  `outcome=dropped`), `IngestorRunNotRecorded`, `WatermarkNotListed`;
- routing: `IngestFanOutFailures`, `IngestFanOutSkipped`, `IngestorEventRefused`,
  `IngestorWorkspaceNotActive`, `IngestorNotConfigured`, `IngestorDeploymentFrozen`,
  `IngestorDeploymentMoved`;
- webhooks: `WebhookItemsIngested`, `WebhookErrors`, `WebhookRejected`, `WebhookDeploymentMoving`,
  `WorkspaceCredentialsMalformed`;
- the two circuit-breaker metrics above.

**Alarms.** No alarm is deployed by CDK. An administrator turns alerting on in
**Administration → System → Logs → Alerts**; the logs API then creates alarms on ingestor errors,
the processing DLQ and the schedule DLQ, among others, and sends them to one SNS topic
([deployment.md](deployment.md)). Per-request diagnosis is under
**Administration → System → Logs → System errors**.

## Frontend

`scripts/generate-manifests.ts` writes, for every loaded plugin: `id`, `name`, `icon`,
`description`, `category`, `config`, `webhooks`, `setup`, `version`, `hasIngestor`, `hasWebhook`,
`hasS3Trigger` and `enabled` (from `pluginStatus`). `frontend/src/plugins/index.ts` validates the
file with Zod at load and exposes `getPluginManifests()`, `getEnabledPlugins()` and
`getSyntheticPlugins()`.

The UI is driven by the manifest; a plugin cannot ship its own components. Enabled plugins appear
as cards in **Administration → Sources → Source settings** (`/admin/sources/plugins`; `SourceCard`, one
opened at `/admin/sources/plugins/<id>`). Inside a workspace the page has two scopes, **This workspace**
and **Deployment** (`?scope=deployment`). A card shows the config form, the webhook URL
when `webhooks` is set (the scope's: `<api>/webhooks/<id>/<workspace id>` in a workspace's, `<api>/webhooks/<id>` in
the deployment's), setup steps, the schedule toggle, **Run now**, run
history and the circuit-breaker notice. In the **This workspace** scope (8.00.00) it also shows the source's last
scheduled run in the workspace (`scheduled_run` of `GET /sources/status`: its status, when it started and finished,
the items found and up to three of its errors, the rest counted; "No scheduled run here in the last day" without one;
`SourceScheduledRun.tsx`), since a workspace's admins read no system log. The **Data sources** page (`/scrapers`) lists sources too, and
offers `synthetic` plugins as generators.

### Icons and translations

`icon` is a word mapped to a lucide icon in `frontend/src/components/SourceIcon/sourceIcons.ts`:
`Web`, `iOS`, `Android`, `GitHub`, `Package`, `Synthetic` or `Plugin`. An unknown word falls back to
`Package` for `import` plugins and `Plug` otherwise. Emoji are not allowed
(`frontend/src/noEmoji.test.ts`).

The card shows the plugin's name and description from the locale files, not the manifest. Add
`pluginCopy.<camelCaseId>.name` and `.description` to `frontend/public/locales/<lang>/settings.json`
in all nine locales (`de`, `en`, `es`, `fr`, `ja`, `ko`, `pl`, `pt`, `zh`): `frontend/src/plugins/pluginCopy.ts`
builds the key from the id (since 8.00.00 no table lists the ids). `pluginCopy.test.tsx` fails for a
manifest without them. A plugin's own source (`source_platform` equal to its id) takes its manifest's icon.

## Tooling

Run these from the repository root (they forward to `voc-datalake/`):

| Command | What it does |
|---------|--------------|
| `npm run validate:plugins` | Loads and validates every manifest (the platform release each needs and every recorded hash included), prints a summary |
| `npm run generate:manifests` | Regenerates `frontend/src/plugins/manifests.json` |
| `npm run generate:config` | `generate:manifests` plus the menu config |
| `cd voc-datalake && npm run generate:integrity [-- <id>]` | Writes `integrity` hashes into manifests |

An integrity hash is the SHA-256 of every `.py` file under `ingestor/` or `webhook/` (sorted,
`__pycache__` excluded). Every load verifies a recorded hash, the synth's included, so a plugin whose
code changed after its hash was recorded fails the synth until `generate:integrity` records it again;
a manifest that records none is not checked, and no bundled manifest records one. Record them when you
review third-party plugin code and want later edits to stop the deploy.

Plugin tests are pytest files under the plugin folder. `plugins/conftest.py` sets fake environment
variables and blocks real AWS calls. Run one plugin's tests with
`cd voc-datalake && .venv/bin/python -m pytest plugins/<id> -q`.

## Security model

| Layer | Control |
|-------|---------|
| Manifest | Zod schema with identifier, path and string allowlists; timeout ≤ 900 s, memory ≤ 1,024 MB; schedule not more often than once a minute; id prefix collisions refused |
| IAM | Base grants only; Bedrock, browser, web search and the fan-out's Query and self-invoke only on a dedicated role; raw bucket write-only under `raw/` and `ws/{one workspace id}/raw/` |
| Secrets | `<id>_` namespace, fail-closed filter, admin-only writes, `secret` fields write-only |
| Webhooks | Public route with a 10 rps / 20 burst throttle; signature verified in the handler before parsing |
| Queue | Pydantic validation of every message; invalid messages logged and dead-lettered |
| Data | Source PII policy applied before archive and queue; only `voc-retention` and a workspace's hard delete (`voc-workspace-delete`) delete customer data |
| Runtime | Circuit breaker, audit log lines, runtime-created alarms |

Review a community plugin's code before you enable it. On a deployment not yet on workspaces every ingestor
role can read the whole shared secret, so there the namespace filter protects against mistakes, not against code
written to read other plugins' keys. In a workspace IAM keeps a role to its own plugin's parameter, but not to
one workspace: it may read those parameters of any workspace, and only the name built from the run's
verified workspace keeps it to its own (soft isolation, [multi-workspace.md](multi-workspace.md#decisions)).

## FAQ

**Do I need to redeploy to add a plugin?** Yes. A deploy creates its Lambda, schedule and secret
keys. Turning an existing schedule on or off does not need a deploy.

**Can a plugin have no Lambda?** A plugin needs an ingestor or a webhook to receive data. A
manifest without either loads, but nothing ingests for it.

**Where are credentials stored?** In the `voc-datalake/api-credentials-<account>-<region>` secret
(prefixed when you deploy with `deploymentPrefix`). The `ApiSecretsArn` output of the ingestion
stack names it. A workspace's credentials are its own SSM parameters,
`/[<prefix>-]voc/ws/{ws}/credentials/<id>`.

**How do I disable a plugin completely?** Set it to `false` in `pluginStatus` and deploy. Its
Lambda and schedule are removed and its card is hidden; its secret keys stay. To stop a plugin in
one workspace only, its admins disable it in **Workspace settings → Plugins**.
