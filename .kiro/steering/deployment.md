# Deployment Guide

How to deploy the VoC (Voice of Customer) platform: the CDK stacks and the frontend. The operator's full guide is
docs/deployment.md; this file must agree with it.

## Prerequisites

- **AWS CLI** configured with credentials for the target account
- **Node.js** 26 (26.13 or later, below 27) and npm (root `package.json` `engines`; CI runs 26.13.1, pinned in `.nvmrc`
  and `.node-version`; the Node Lambdas run `nodejs26.x`)
- **Python** 3.12+ for the local lint and tests (the Lambdas run Python 3.15, `.python-version`)
- **Docker or Finch** for the Lambda layers and CDK asset bundling
- The CDK CLI is a pinned devDependency of `voc-datalake/` (`npx cdk`, or the root `npm run cdk*` scripts); no global
  install is needed

## Project Structure

```
sample-voice-of-customer-datalake/
├── package.json              # Root scripts (shortcuts)
├── voc-datalake/
│   ├── package.json          # CDK infrastructure
│   ├── bin/voc-datalake.ts   # CDK app entry point
│   ├── lib/stacks/           # CDK stack definitions
│   ├── lambda/               # Python Lambdas; lambda/stream is the TypeScript AI assistant
│   ├── plugins/              # Data source plugins
│   └── frontend/
│       ├── package.json      # React frontend
│       └── scripts/deploy.sh # Frontend deployment script
```

## Quick Start

From the project root:

```bash
# Node dependencies (root, CDK, frontend) and the AI assistant Lambda's
npm run install:all
npm install --prefix voc-datalake/lambda/stream

# Python environment for the backend lint and tests (npm run check uses voc-datalake/.venv)
cd voc-datalake && python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt \
  -r lambda/layers/ingestion-deps/requirements.txt \
  -r lambda/layers/processing-deps/requirements.txt \
  -r lambda/layers/signing-deps/requirements.txt \
  -r lambda/layers/email-intake-deps/requirements.txt \
  -r lambda/layers/engineering-ci-deps/requirements.txt \
  -r lambda/layers/bedrock-sdk-deps/requirements.txt
cd ..

# Lambda layers (Docker; Finch: CDK_DOCKER=finch). Unchanged layers are skipped; FORCE_LAYER_BUILD=1 rebuilds all.
npm run build:layers

# A new deployment goes to us-east-1 (see "Region" below)
export AWS_REGION=us-east-1

# Bootstrap CDK (first time per account and region)
npm run cdk:bootstrap

# Quality checks, every stack, then the frontend
npm run deploy:all
```

`npm run deploy:all` is `npm run check && npm run deploy:infra && npm run deploy:frontend`. To deploy without the
checks, build the SPA first (the API stack uploads `frontend/dist`): `npm run build && npm run deploy:infra`.

## Region

Decided before any stack is built by `lib/utils/deploy-region.ts` (docs/deployment.md "Region"). The app deploys in
the credentials' region (the profile's region or `AWS_REGION`; exporting `CDK_DEFAULT_REGION` has no effect, the CDK
CLI overwrites it), and every repo script reads the stacks there.

- `-c region=<r>`: `<r>` must be an AWS region name and the credentials' region, else the synth stops.
- No flag, and `[<prefix>-]VocCoreStack` exists in that region: the deployment stays there.
- No flag, and no such stack (a new deployment): us-east-1 goes on; any other region stops the synth, naming
  `AWS_REGION=us-east-1` and `-c region=<that region>`.
- A stack read that fails or cannot be trusted stops the synth. The deploying credentials need
  `cloudformation:DescribeStacks`.

A synth the CDK CLI does not run (unit tests, `npx ts-node bin/voc-datalake.ts`, a packaging synth), or one with no
account, checks nothing and builds in `CDK_DEFAULT_REGION`, else us-east-1.

Pinned whatever the app region: `VocWebSearchStack` in us-east-1 (an app elsewhere also needs
`npm run cdk:bootstrap -- aws://unknown-account/us-east-1`); the persona avatars' image model in us-west-2; the
review pages' web search GPT models in us-east-1 (off under `-c inferenceScope=eu`). Voice personas run only in
`VOICE_REGIONS` (us-east-1, us-west-2, eu-north-1, ap-northeast-1; `lib/utils/voice-personas.ts`).

## Quality Checks

> **The gate process: validate ONCE per release.** Agents and track branches fix things WITHOUT the full gate: they
> run the single tool they need while iterating, `bash scripts/validate.sh --failed` (only the steps that did not pass
> last time) or `--incremental` (8.00.00: each suite's failed tests first, then only the tests a change since its last
> green run reaches, untraced, coverage gates not judged; unchanged CodeQL / audit steps skipped; local only,
> CONTRIBUTING.md → Incremental mode), and `bash scripts/validate-affected.sh [<base>]` (only the
> `validate.sh` steps for the paths they changed; `--explain` prints the mapping) before handing their branch on. The
> full `bash scripts/validate.sh` (`npm run validate`) runs ONCE, on the release branch (cut from `main`, see
> changelog.md → Branches and PRs), just before it is pushed for its PR; it is never skipped, and CI runs it again on
> the PR. It runs its steps in parallel lanes (CI: one job per lane, the synth-based audit steps as an `audit` job of
> their own, the pytest lane `py` as two shard jobs, `py1` and `py2`, and a `pycov` job that combines their coverage and runs the per-file gate on it; the CodeQL lane `sec` skips
> itself on GitHub Actions, where code scanning covers it), stops at the first failure (printing that step's log tail; full logs in
> `.cache/validate/logs/<run>/`) and ends with a per-step timing table. It needs gitleaks 8.30+
> (`brew install gitleaks`). Details: CONTRIBUTING.md → Quality gates.
>
> The code-audit detectors (`scripts/audit/`: dead code, renamed clones, re-implemented helpers) are gate steps
> (`audit: …`): fix a finding or allowlist it with a reason — [docs/code-audit.md → In the gate](../../docs/code-audit.md#in-the-gate).

The narrower npm scripts below are for iterating on one area:

```bash
# From the project root
npm run lint         # CDK, frontend, stream and eslint-rules ESLint, and ruff (lambda/, plugins/, scripts/, templates/orchestration/images/)
npm run typecheck    # frontend ONLY (use typecheck:all for frontend + CDK + stream)
npm run test         # frontend ONLY

npm run check:mock   # every frontend API call has a dev-mock route (starts the mock on a free port)
npm run check:i18n   # i18n audit: no missing/extra/empty locale keys, every source key exists (read-only)

npm run check        # lint && typecheck:all && test && check:mock && check:i18n && build && test:cdk && test:stream && test:backend
```

### What Each Check Does

| Command | Covers |
|---------|--------|
| `npm run lint` | `lint:cdk` + `lint:frontend` + `lint:stream` + `lint:gates` (ESLint; `lint:gates` lints `eslint-rules/` itself) + `lint:python` (ruff over `lambda/`, `plugins/`, `scripts/`, `templates/orchestration/images/`) |
| `npm run typecheck` | Frontend only |
| `npm run typecheck:all` | Frontend + CDK (`typecheck:cdk`) + stream |
| `npm run test` | Frontend Vitest |
| `npm run check:mock` | Every `fetchApi` call site (and every raw `fetch` of the API base, `` fetch(`${getBaseUrl()}…`) ``) is listed in `frontend/mock-coverage.json` and its probes reach a real mock route |
| `npm run check:i18n` | The i18n audit (`frontend/scripts/i18n-check.mjs`, after its own regression tests): every key the source uses exists in English, and no locale has missing, extra or empty keys (untranslated values and unused keys only warn). It never writes files. The frontend's `i18n:validate` / `i18n:extract` run `i18next-cli extract`, which REWRITES the locale files (re-sorted, new keys empty), so they are an authoring tool, not a gate |
| `npm run test:cdk` / `test:stream` / `test:backend` | CDK Vitest / stream Vitest / pytest via `voc-datalake/.venv/bin/python` |
| `npm run check` | All of the above, chained with `&&`; it runs `npm run build` (the SPA) before `test:cdk`, whose synth needs `frontend/dist` |

**Two traps when using `check` as a gate:**

- **It chains with `&&`, so the first failure hides every later step.** A
  `lint:python` failure means you never learn whether the CDK or backend tests
  pass. When triaging, run the individual scripts.
- **`test:cdk` alone needs a built SPA.** The API stack deploys `frontend/dist`; without
  it the synth fails with `CannotFindAsset`. Run `npm run build` first (`check` does).

## CDK Stacks

The platform consists of 4 core stacks plus 1 AI-enablement stack.

> ### ⚠️ The stack count is capped at 5 — adding a stack is not a free action
>
> A downstream packaging consumer of this repo (such as AWS Workshop Studio) accepts at most **five**
> CloudFormation templates, and the app is at exactly five. A sixth breaks
> packaging, and the failure appears only there — never at `cdk synth`. Fold new
> infrastructure into an existing stack, or drop one first.
>
> This is why the web-search gateway, the Anthropic use-case form and the opt-in CloudFront web ACL share
> `VocWebSearchStack`. Nested stacks are not an escape hatch: `NestedStackProps`
> has no `env`, so a nested stack inherits the parent region, and that stack must
> be pinned to us-east-1.

| Stack | Description | Dependencies |
|-------|-------------|--------------|
| `VocCoreStack` | DynamoDB tables, KMS, S3 buckets, Cognito, CloudFront, the Bedrock model agreements (every deploy, best effort) | `VocWebSearchStack` only with `-c enableWaf=true` (the CloudFront web ACL's ARN) |
| `VocIngestionStack` | Plugin Lambdas, EventBridge schedules, SQS, Secrets | Core |
| `VocProcessingStack` | Processor, Aggregator, Step Functions, workers, Bedrock | Core, Ingestion |
| `VocApiStack` | API Gateway (per-method throttles; a regional AWS WAF ACL only with `-c enableWaf=true`), API Lambdas, Webhooks, the frontend upload and its `config.json` | Core, Ingestion, Processing |
| `VocWebSearchStack` (always us-east-1) | The AgentCore web-search gateway (on by default, `-c enableWebSearch=false` opts out; never under `-c inferenceScope=eu`), the Anthropic use-case form (only when `anthropicUseCase` is set and `skipUseCaseSubmission` is not), and the CloudFront web ACL (only with `-c enableWaf=true`). Not created when none applies (`lib/utils/ai-enablement-default.ts`) | None |

### Deploy All Stacks

```bash
npm run deploy:infra    # Deploy all CDK stacks, then refresh the API stage
```

> **Upgrading a deployment of 7.09.05 or earlier:** read docs/deployment.md "Deploy All Stacks" and
> [Multi-workspace → Upgrading](../../docs/multi-workspace.md#upgrading) before deploying. This release re-keys two
> feedback-table indexes, and there is no automatic migration.

> ### ⚠️ Every deploy that can touch VocApiStack must end with the stage refresh
>
> `voc-datalake/scripts/cdk-deploy.sh` (behind `deploy:infra` at the root, `deploy` and `deploy:api` in
> `voc-datalake/`) runs `cdk deploy <args>` and then `scripts/refresh-api-stage.sh` (one
> `apigateway create-deployment` of stage `v1`). CloudFormation snapshots the new
> API Deployment BEFORE its cleanup phase deletes removed methods, so without the
> refresh a route removed from `api-routes.ts` stays live on the stage (typically
> answering 500). A bare `cdk deploy` must be followed by
> `bash scripts/refresh-api-stage.sh` (`API_STACK=<p>-VocApiStack` for a prefixed
> deployment). `lib/utils/deploy-scripts.test.ts` pins the wiring;
> `frontend/e2e/tests/ops-postdeploy.spec.ts` fails when the stage serves a method the API
> definition no longer has. `CDK_DEPLOY_CHANGED=1` deploys only the stacks that changed (whole-app deploys only).

### Deploy Individual Stacks

```bash
cd voc-datalake

# Deploy specific stack (npx uses the pinned CDK CLI)
npx cdk deploy VocCoreStack
npx cdk deploy VocIngestionStack
npm run deploy:api      # VocApiStack + the stage refresh

# Deploy multiple stacks
npx cdk deploy VocCoreStack VocIngestionStack

# Deploy with auto-approve (no confirmation prompts), then refresh the stage
npx cdk deploy --all --require-approval never && bash scripts/refresh-api-stage.sh
```

A clean `cdk synth`/`cdk deploy` prints zero warnings; treat a new one as something to investigate.

### Stack Deployment Order

Due to dependencies, stacks should be deployed in this order:

1. `VocWebSearchStack` (no dependencies, but must precede Processing/Api, which
   import its gateway exports when web search is enabled)
2. `VocCoreStack`
3. `VocIngestionStack`
4. `VocProcessingStack`
5. `VocApiStack`

The `cdk deploy --all` command handles this automatically.

## Frontend Deployment

### Option 1: Direct Deployment (Recommended)

For frontend changes, use the direct deployment script:

```bash
npm run deploy:frontend
```

This script (`voc-datalake/frontend/scripts/deploy.sh`; `CORE_STACK` / `API_STACK` for a prefixed deployment):
1. Fetches the stack outputs from CloudFormation
2. Builds the frontend (`npm run build`)
3. Writes `dist/config.json` from those outputs
4. Syncs to S3
5. Invalidates the CloudFront cache

### Option 2: Via CDK

`VocApiStack` uploads `frontend/dist` as it is and writes its `config.json`. CDK does not build the frontend, so
build it first; a synth-time freshness guard fails when `dist/index.html` is missing or older than a source file
(bypass: `-c skipFrontendBuildCheck=true`):

```bash
npm run build                 # from the repository root
cd voc-datalake && npm run deploy:api
```

Never `aws s3 sync --delete` the website bucket after a plain build: the build has no `config.json`, so the sync
deletes it and the login screen reads "Cognito not configured".

### Frontend Build Process

```bash
cd voc-datalake/frontend

# Generate plugin manifests and menu config
npm run prebuild

# Build for production
npm run build

# Output in dist/ folder
```

## Configuration

### Production data protection

Customer data is kept when the stacks are deleted, by default (`protectData` is on): data resources are kept on
stack deletion and replacement, tables and the user pool get deletion protection, and the raw bucket has no
auto-delete provider. **Demos and temporary environments deploy with `-c protectData=false`** (or
`"protectData": false` in `cdk.context.json`), and must deploy that value BEFORE `cdk destroy`, or the retained
resources stay (and block a redeploy of the same names). Back up first: that teardown deletes the data. See
docs/deployment.md "Production: protectData" (single source of truth: `lib/utils/data-protection.ts`).

### Modules on by default

Each one opts out with `=false`:

- `engineeringAgents` (`lib/stacks/engineering-broker.ts` `engineeringAgentsEnabled`). With an agent role on Claude
  Fable 5.2 and outside `-c inferenceScope=eu`, `engineeringFableRetention` (on) sets Amazon Bedrock's data retention
  in the region to `aws_review` for the WHOLE AWS account and accepts Fable 5.2's agreement; the deploy never lowers
  it. Tell the operator before a first deploy.
- `voicePersonas`: on in `VOICE_REGIONS` only (`voiceMonthlyMinutes` defaults to 3000).
- `workspaceHardDelete` (`lib/utils/workspace-hard-delete.ts`).
- `workspacesNative` (`lib/utils/workspaces-native-detect.ts`): an explicit `-c` wins; else the deployment's SSM
  record saying true turns it on; else a new deployment (no `[<prefix>-]VocCoreStack`) is on and an existing one off,
  with a deploy-output note. Nothing migrates an existing deployment automatically.

Every option is in docs/deployment.md "Deploy Options Reference".

### Plugin Status

Enable/disable plugins in `voc-datalake/cdk.context.json`:

```json
{
  "pluginStatus": {
    "webscraper": true
  }
}
```

### Menu Configuration

Enable/disable menu items in `voc-datalake/cdk.context.json`:

```json
{
  "menuStatus": {
    "dashboard": true,
    "radar": true,
    "scrapers": false
  }
}
```

After changing configuration:

```bash
npm run generate:config   # Regenerate manifests and menu
npm run deploy:frontend   # Deploy updated frontend
```

## Environment Variables

The deployed frontend reads its configuration at runtime from `config.json`, written at deploy time (by `VocApiStack`
and by `npm run deploy:frontend`) from the CloudFormation outputs: the API endpoint, the Cognito user pool and client
ids, the region, the board pool, realtime, and the `features` flags. The build does not produce it.

For local development, `voc-datalake/frontend/scripts/update-env.sh` writes `frontend/.env` from the same outputs:

- `VITE_API_ENDPOINT` - API Gateway URL
- `VITE_COGNITO_USER_POOL_ID` - Cognito User Pool ID
- `VITE_COGNITO_CLIENT_ID` - Cognito Client ID
- `VITE_COGNITO_REGION` - AWS Region (default us-east-1)
- `VITE_REALTIME_HTTP_DNS`, `VITE_REALTIME_DNS` - the AppSync Events hosts (optional; without both, polling only)

> These names must match `frontend/src/runtimeConfig.ts` exactly. The SPA falls back to them when `/config.json`
> is missing or invalid. The API endpoint, user pool id and client id are **required**: `RuntimeConfigSchema`
> rejects an empty one, and the fallback then blanks every Cognito value — the login screen shows
> "Cognito not configured". The SPA reads no identity pool (it uses no AWS credentials).

**Local dev cannot use the deployed API.** `ALLOWED_ORIGIN` on the deployed API
Lambdas is `https://<the CloudFront domain>` (`allowedOrigin = isDev ? '*' : ...` in
api-stack.ts; `-c environment=dev` sets `*`, never for a shared deployment), so a dev server on `localhost:5173` is
refused by CORS. For local work run `npm run dev` (the mock API on localhost:3001 and Vite) and accept that it
exercises the UI only; real UI-plus-API integration is testable only against the deployed site.

## Deployment Workflow

### For Infrastructure Changes

```bash
# 1. Make changes to CDK stacks
# 2. Run checks
npm run check

# 3. Preview changes
npm run cdk:diff

# 4. Deploy (includes the API stage refresh)
npm run deploy:infra
```

### For Frontend Changes

```bash
# 1. Make changes to frontend code
# 2. Run checks
npm run check

# 3. Deploy frontend only
npm run deploy:frontend
```

### For Plugin Changes

```bash
# 1. Create/modify plugin in plugins/
# 2. Update pluginStatus in cdk.context.json
# 3. Regenerate manifests
npm run generate:config

# 4. Deploy infrastructure (for new Lambda) + frontend
npm run deploy:all
```

## CI/CD Integration

Example GitHub Actions workflow (docs/deployment.md "CI/CD Integration"):

```yaml
name: Deploy
on:
  push:
    branches: [main]

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7

      - uses: actions/setup-node@v7
        with:
          node-version: '26.13.1'

      - uses: actions/setup-python@v7
        with:
          python-version-file: .python-version

      - name: Install dependencies
        run: |
          npm run install:all
          npm install --prefix voc-datalake/lambda/stream

      - name: Install Python dev dependencies
        # npm run check needs voc-datalake/.venv (test:backend, lint:python)
        run: |
          cd voc-datalake
          python -m venv .venv
          .venv/bin/pip install -r requirements-dev.txt \
            -r lambda/layers/ingestion-deps/requirements.txt \
            -r lambda/layers/processing-deps/requirements.txt \
            -r lambda/layers/signing-deps/requirements.txt \
            -r lambda/layers/email-intake-deps/requirements.txt \
            -r lambda/layers/engineering-ci-deps/requirements.txt \
            -r lambda/layers/bedrock-sdk-deps/requirements.txt

      - name: Build Lambda layers
        run: npm run build:layers

      - name: Quality checks
        run: npm run check

      - name: Deploy infrastructure
        run: npm run deploy:infra
        env:
          AWS_ACCESS_KEY_ID: ${{ secrets.AWS_ACCESS_KEY_ID }}
          AWS_SECRET_ACCESS_KEY: ${{ secrets.AWS_SECRET_ACCESS_KEY }}
          AWS_REGION: us-east-1

      - name: Deploy frontend
        run: npm run deploy:frontend
```

## Troubleshooting

### CDK Bootstrap

If deploying to a new AWS account/region (it bootstraps the account and region of your credentials without
synthesizing the app; add `-- aws://unknown-account/us-east-1` for web search from another region):

```bash
npm run cdk:bootstrap
```

### Stack Stuck in UPDATE_ROLLBACK

```bash
aws cloudformation continue-update-rollback --stack-name STACK_NAME
```

### CloudFront Cache

If changes don't appear after deployment:

```bash
aws cloudfront create-invalidation \
  --distribution-id DISTRIBUTION_ID \
  --paths '/*'
```

### View Stack Outputs

```bash
aws cloudformation describe-stacks \
  --stack-name VocApiStack \
  --query 'Stacks[0].Outputs'
```

## Useful Commands

| Command | Description |
|---------|-------------|
| `npm run install:all` | Install all dependencies (root + CDK + frontend) |
| `npm run build:layers` | Build the Lambda layers with Docker (ARM64) |
| `npm run check` | Lint, type checks, every test suite and the frontend build |
| `npm run deploy:all` | Quality checks, then every stack, then the frontend |
| `npm run deploy:infra` | Deploy CDK stacks only (+ the API stage refresh) |
| `npm run deploy:frontend` | Deploy frontend only |
| `npm run generate:config` | Regenerate plugin/menu config |
| `npm run dev` | Start the mock API (`localhost:3001`) and the frontend dev server (`localhost:5173`) together |
| `npm run dev:frontend` | Start only the frontend dev server (no mock) |
| `npm run cdk:diff` | Preview infrastructure changes |
| `npm run cdk:synth` | Generate CloudFormation templates |
| `npm run destroy` | Destroy all stacks; customer data is kept unless the last deploy used `-c protectData=false` |
