# Deployment Guide

This guide is for the person who deploys and runs the VoC Data Lake in an AWS account. It covers the
prerequisites, Bedrock model access, the five CDK stacks and their deploy options, production data
protection, the frontend deployment, diagnostics, and troubleshooting.

## Prerequisites

- **AWS CLI** configured with credentials for the target account
- **Node.js** 26 (26.13 or later, below 27) and npm (root `package.json` `engines`; CI runs 26.13.1, pinned in `.nvmrc`
  and `.node-version`; the Node Lambdas run `nodejs26.x`, whose patch level Lambda picks)
- **Python** 3.12+ for the local lint and tests (the Lambdas run Python 3.15, which CI tests on through
  `.python-version`; their code and layers are built in containers)
- **Docker or Finch** for the Lambda layers and CDK asset bundling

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
# Install the Node dependencies (root, CDK, frontend), and the AI assistant Lambda's
npm run install:all
npm install --prefix voc-datalake/lambda/stream

# Python environment for the backend lint and tests (npm run check uses it)
cd voc-datalake
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt \
  -r lambda/layers/ingestion-deps/requirements.txt \
  -r lambda/layers/processing-deps/requirements.txt \
  -r lambda/layers/signing-deps/requirements.txt \
  -r lambda/layers/email-intake-deps/requirements.txt \
  -r lambda/layers/engineering-ci-deps/requirements.txt \
  -r lambda/layers/bedrock-sdk-deps/requirements.txt
cd ..

# Build Lambda layers (requires Docker; Finch users: CDK_DOCKER=finch npm run build:layers).
# Unchanged layers are skipped; FORCE_LAYER_BUILD=1 rebuilds them all (see "Faster deploys" below).
npm run build:layers

# A new deployment goes to us-east-1, the recommended region (see "Region" below)
export AWS_REGION=us-east-1

# Bootstrap CDK (first time per account and region; without the app, see below)
npm run cdk:bootstrap

# Run the quality checks, deploy every stack, then the frontend
npm run deploy:all
```

`npm run deploy:all` is `npm run check && npm run deploy:infra && npm run deploy:frontend`. To deploy without
running the checks, build the frontend first (the API stack uploads `frontend/dist`, see
[Frontend Build Freshness Guard](#frontend-build-freshness-guard)) and run `npm run build && npm run deploy:infra`.

Before the first deploy, read [Anthropic Model Access](#anthropic-model-access-first-time-setup). Web search is on by
default and deploys a stack to us-east-1, so a deployment in another region also needs us-east-1 bootstrapped: `npm
run cdk:bootstrap -- aws://unknown-account/us-east-1` ([Web Search](#web-search-amazon-bedrock-agentcore)). `npm run
cdk:bootstrap` runs `cdk bootstrap --app= aws://unknown-account/unknown-region`: the account and region of your
credentials, and no app, so the bootstrap never synthesizes it (a CLI synth reads the deployment's SSM record, which
needs the bootstrap's own parameter to confirm the account, so it would refuse an account not bootstrapped yet).
Customer data is
kept when the stacks are deleted ([`protectData`](#production-protectdata) is on by default); a demo that should
leave nothing behind deploys with `-c protectData=false`.

> **The deploy changes an account-wide Bedrock setting.** With the engineering agents (on by default) and outside
> `-c inferenceScope=eu`, the deployment sets Amazon Bedrock's data retention in its region to `aws_review` for the
> whole AWS account, so that the agents' model, Claude Fable 5.2, can run on Amazon Bedrock, and accepts Fable 5.2's
> model agreement.
> Under `aws_review`, AWS may review prompts and responses for abuse and keep Fable 5.2's request data for up to 30
> days, and Bedrock in that region invokes only models that support the mode, for every application in the account.
> The deploy never lowers the setting and leaves it as it is when the stacks are removed. To leave it alone, deploy
> with `-c engineeringFableRetention=false`, or without the agents (`-c engineeringAgents=false`). The setting and the
> switch concern Fable on Amazon Bedrock (the native harness) only: a role on Kiro runs Fable wherever the Kiro key's
> listing names it, under Kiro's terms, whatever the setting. Every model the
> deployment grants was checked live under `aws_review` in us-west-2 or us-east-1; the synth warns of what was not
> (a deployment region other than those two):
> [`engineeringFableRetention`](#engineeringfableretention).

## Region

us-east-1 is the recommended region and the default for a new deployment: every feature runs there. An existing
deployment never moves, and the app never deploys to a region nobody named. The app deploys in your credentials' region
(the profile's region or `AWS_REGION`; the CDK CLI overwrites `CDK_DEFAULT_REGION`, so exporting that has no effect),
the region every repo script (`scripts/refresh-api-stage.sh`, `frontend/scripts/deploy.sh`, `scripts/update-env.sh`,
`scripts/test-api.sh`) reads the stacks in. Before it builds any stack, a CDK CLI synth with an account checks
(`lib/utils/deploy-region.ts`):

- **`-c region=<r>` given:** `<r>` must be an AWS region name and your credentials' region, else the synth stops and
  says to run with `AWS_REGION=<r>`.
- **No flag, and `[<prefix>-]VocCoreStack` exists in that region** (CloudFormation `DescribeStacks`, the same read the
  [`workspacesNative`](#workspacesnative) detection makes, once per synth): the deployment stays there. No flag is
  needed and nothing is printed.
- **No flag, and no such stack (a new deployment):** in us-east-1 the synth goes on. In any other region it stops: run
  with `AWS_REGION=us-east-1`, or deploy there with `-c region=<that region>`. After the first deploy the stack exists,
  so later deploys need no flag.
- **The stack read fails or cannot be trusted** (no credentials, a denial, another account's answer, a first create not
  settled): the synth stops rather than guess. The deploying credentials need `cloudformation:DescribeStacks`.

A synth the CDK CLI does not run (the unit tests, `npx ts-node bin/voc-datalake.ts`, a packaging synth), or one with
no account, checks nothing and builds in `CDK_DEFAULT_REGION`, else us-east-1.

What runs in each region (checked 2026-12-23 with the Bedrock list calls):

| Region | Voice personas (Nova Sonic) | Claude and Fable (`global.` profiles) | Documents Library embedder (Titan Text Embeddings V2) |
|---|---|---|---|
| us-east-1 | yes | yes | yes |
| us-west-2 | yes | yes | yes |
| eu-north-1, ap-northeast-1 | yes | yes | yes |
| us-east-2, eu-west-1, eu-west-2, eu-central-1, ca-central-1, sa-east-1, ap-southeast-2, ap-south-1 | no | yes | yes |
| ap-southeast-1 | no | yes | no |

Pinned whatever the app region:

- `VocWebSearchStack` deploys to us-east-1 ([Web Search](#web-search-amazon-bedrock-agentcore)), so an app outside
  us-east-1 also needs a us-east-1 CDK bootstrap: `npm run cdk:bootstrap -- aws://unknown-account/us-east-1`.
- The persona avatars' image model runs in us-west-2
  ([Image Generation](#image-generation-persona-avatars-in-administration--ai-models)).
- The review pages' web search GPT models are called in us-east-1, from every region; off under
  `-c inferenceScope=eu` ([Review Pages: Bedrock Web Search](#review-pages-bedrock-web-search-openai-gpt-in-administration--ai-models)).
- The Anthropic use-case submission (opt-in, [Submit the form from CDK](#submit-the-form-from-cdk-instead-opt-in)) and
  the engineering agents' Fable price read (the Price List Query API) run in us-east-1.

## Deploy Options Reference

Every option is a CDK context key: pass it as `-c <key>=<value>` on each deploy (`npm run deploy:infra -- -c key=value`)
or set it in `voc-datalake/cdk.context.json`. An invalid value fails the synth.

| Key | Default | Effect |
|-----|---------|--------|
| `pluginStatus` | every built-in plugin on (committed file) | Which data source plugins deploy ([Configuration](#configuration)) |
| `menuStatus` | every menu item on (committed file) | Which pages the menu shows ([Configuration](#configuration)) |
| `protectData` | `true` | Keeps data resources on stack deletion and adds deletion and termination protection; `false` (demos) deletes them with the stacks ([Production: protectData](#production-protectdata)) |
| `region` | none | A new deployment outside us-east-1: the region to deploy in, which must be the credentials' region (`AWS_REGION`). Not needed in us-east-1 or for an existing deployment ([Region](#region)) |
| `inferenceScope` | `global` | `eu` keeps Bedrock inference in EU regions ([eu-deployment.md](eu-deployment.md)) |
| `workspacesNative` | detected | Projects per workspace, nothing open outside one. Not given, a CDK CLI run decides: on for a new deployment (VocCoreStack not there yet) or one whose deployed record says on; off, with an info line, for an existing deployment that has not migrated. `true` or `false` (`-c`, or the per-prefix record) wins, guarded so it cannot be turned off by mistake. Nothing migrates an existing deployment by itself ([details](#workspacesnative)) |
| `engineeringWorkspace` | none (the scope `default`) | The engineering agents' scope after the migration's cut-over: the default workspace's id, set only with the deploy that opens writes, and guarded like `workspacesNative` ([details](#engineeringworkspace)) |
| `discardWorkspace` | none | M4's discard of the migration's default with the engineering agents on: default's id, for the discard only ([details](#discardworkspace)) |
| `migrationDefault` | none | The migration's default for the erasure before the cut-over's step 7: default's id, deployed from M2's `create-default` until the step 7 deploy ([details](#migrationdefault)) |
| `enableWebSearch` | `true` | `false` removes the web search gateway and its us-east-1 stack ([Web Search](#web-search-amazon-bedrock-agentcore)) |
| `anthropicUseCase` | none | Your own Anthropic use-case form, filed by the deploy ([Submit the form from CDK](#submit-the-form-from-cdk-instead-opt-in)) |
| `skipUseCaseSubmission` | `false` | `true` validates an `anthropicUseCase` block but does not submit it |
| `modelAgreementRetry` | none | A new value re-attempts every Bedrock model agreement ([Model agreements](#model-agreements-every-deploy-in-the-app-region-best-effort)); with the engineering agents it also re-reads the account's Bedrock data retention and Fable 5.2's price ([details](#modelagreementretry-and-the-fable-retention-resource)) |
| `defaultModelId` | none | Pins every AI surface but the product extract to one allowlisted model ([Pinning All AI Surfaces](#pinning-all-ai-surfaces-to-one-model)) |
| `modelCheckEnforce` | `true` | `false` keeps the model check running and shown but lets no call or picker read it: the escape hatch for a wrong lasting verdict ([The model check](#testing-a-model-before-saving-it-administration--ai-models)) |
| `boardSelfSignUp` | `false` | `true` lets people from outside the company create their own feedback board or review account (still only an address a board audience or an active review link admits); `false` makes the board pool admin-create only ([Board self sign-up](#board-self-sign-up--c-boardselfsignup)) |
| `emailFrom` | none | Sender address for participant asks and board sign-in codes through SES ([Participant email](#participant-email-and-feedback-boards--c-emailfrom)) |
| `inboundEmailDomain` (+ `inboundEmailHostedZoneId`, `inboundEmailHostedZoneName`, `inboundEmailRuleSet`, `inboundEmailCreateIdentity`) | none | Receives feedback by email through SES ([email-intake.md](email-intake.md)) |
| `deploymentPrefix` | none | Namespaces a second copy in the same account and region ([Two Deployments](#two-deployments-in-one-account-and-region)) |
| `webReviewsBotAuth` | `true` | With the Web Reviews plugin enabled, its browser is the deployment's own AgentCore browser with Web Bot Auth signing (Preview; `voc_web_reviews`, its execution role has a trust policy and no permission; billed per session like the managed browser, nothing idle); `false` keeps the AWS-managed `aws.browser.v1`, which does not sign. Changing it replaces the browser, which holds no data ([web-reviews.md](web-reviews.md#blocked-sites)) |
| `webReviewsBrowserProfile` | `true` | With the Web Reviews plugin enabled, its browser sessions start from one AgentCore browser profile and are saved into it, so the review sites' cookies and local storage carry over between runs (stored at S3 Standard rates, kilobytes); `false` starts every run with no cookies ([web-reviews.md](web-reviews.md#sessions-and-profiles)) |
| `mcpReservedConcurrency` | `20` | Reserved concurrency of the MCP endpoint ([below](#reserved-concurrency-of-the-mcp-endpoint--c-mcpreservedconcurrency)) |
| `performanceTier` | `false` | `true` turns on every paid optimisation at once: the fixed-cost performance features (`snapStart`) and the paid security features (`enableWaf`, `cognitoPlus`); a feature's own flag set to `false` leaves it out (e.g. `-c performanceTier=true -c cognitoPlus=false`); for a deployment that runs as a managed service rather than a sample ([lambda-sizing.md](lambda-sizing.md#the-performance-tier--c-performancetier)) |
| `enableWaf` | `false` | `true` puts AWS WAF in front of the SPA distribution and the API stage, each logging its traffic to CloudWatch Logs with the credential headers, the path and the query string redacted (a fixed monthly cost, about $20 plus $0.60 per million requests, and the logs per GB; off by default per [TENETS.md](../TENETS.md), tenet 7) ([below](#aws-waf-and-cognito-plus-opt-in)) |
| `cognitoPlus` | `false` | `true` moves both user pools to the Cognito Plus plan with threat protection in audit mode ($0.020 per monthly active user, no free tier) ([below](#aws-waf-and-cognito-plus-opt-in)) |
| `requireMfa` | `false` | `true` requires an authenticator-app code (TOTP) at every sign-in to the app; each person sets up their app at their next sign-in; passkeys are off with it; no cost; the board pool is unchanged ([Required MFA](#required-mfa--c-requiremfa)) |
| `snapStart` | `false` | `true` turns on Lambda SnapStart for the four cold-start-bound APIs (a fixed monthly cache charge, about $20; off by default per [TENETS.md](../TENETS.md), tenet 7) ([lambda-sizing.md](lambda-sizing.md#snapstart-off-by-default)) |
| `mcpTokenMinting`, `mcpOAuthCursorCallbacks`, `mcpOAuthWebCallbacks`, `mcpOAuthResourceIndicator` | see [mcp.md](mcp.md) | MCP token minting and OAuth client settings |
| `brandName` | `MyBrand` (`VoC Analytics` in the committed file) | Brand name stamped on feedback forms and their submissions |
| `primaryLanguage` | `en` | Language that enrichment translates feedback into |
| `environment` | `production` | `dev` opens the API and raw bucket to `localhost` origins (CORS `*`); never use it for a shared deployment |
| `skipFrontendBuildCheck` | `false` | Skips the frontend freshness guard ([below](#frontend-build-freshness-guard)) |
| `omitUserPoolUsernameConfiguration` | `false` | Compatibility flag for old user pools ([Troubleshooting](#voccorestack-fails-updates-are-not-allowed-for-property---usernameconfiguration)) |
| `skipFeedbackFormItemRoutes` | `false` | One-time upgrade step for old API stages ([Troubleshooting](#vocapistack-fails-a-sibling-proxy-of-this-resource-already-has-a-variable-path-part)) |
| `engineeringAgents` | `true` | Deploys the engineering agents: the connector broker, the bus, the runtime on AgentCore Runtime, their table and bucket, and the Agents API's engineering routes; no fixed cost. `false` leaves them out ([details](#engineeringagents)) |
| `engineeringKeptStores` | `false` | `true` imports the `voc-engineering` table and `voc-eng-workspace` bucket a deployment kept when its engineering agents were turned off under `protectData`, instead of creating them ([turning it on again](#engineeringagents)) |
| `engineeringImages` | `{}` | The image each language's agents run, a tag or a digest per language; with none, every launch is refused ([details](#engineeringimages)) |
| `engineeringAgentNetwork` | none | The VPC and subnets the agents' sessions run in; its NAT gateway, a fixed cost of that network's, is yours ([details](#engineeringagentnetwork)) |
| `engineeringBuildMemoryMiB` | `0` | `8192` adds a build runtime per language (2 vCPU and 8 GB, bursting to 8 vCPU and 32 GB); `0` makes none ([details](#engineeringbuildmemorymib)) |
| `engineeringBuildRoles` | `["gate-runner"]` | The agent roles that run on the build runtimes, as a JSON list of roles |
| `engineeringHarness` | `native` | `kiro` or `kiro:<role>,<role>` runs roles on Kiro CLI over ACP; needs rebuilt images, a stored Kiro API key and the sessions' way out to Kiro ([details](#engineeringharness)) |
| `engineeringSessionRates` | AgentCore's V2 rates | The AgentCore rates, in USD per hour, the runtime prices each session's CPU and memory at ([details](#engineeringsessionrates)) |
| `engineeringModelPrices` | `{}` (the runtime's list prices) | Each model's token prices, in USD per million tokens, over the runtime's defaults; also which models a role may be given ([details](#engineeringmodelprices)) |
| `engineeringKiroRegion` | `us-east-1` | The Kiro region of the stored Kiro API key: its sessions reach that region's two Kiro hosts ([details](#engineeringkiroregion)) |
| `engineeringKiroCreditPrice` | `0.04` | What one Kiro credit costs, in USD, for the runs' cost caps ([details](#engineeringkirocreditprice)) |
| `engineeringRunCapUsd` | `50` | Every engineering run's cost cap, in USD (dollars and cents); the hard cap, when on, lowers it to what is left of the flow's month |
| `engineeringRunTokenCap` | `10000000` | Every engineering run's cap on model tokens (a whole number) |
| `engineeringTranscriptDays` | `365` | With the engineering agents: how many days after a run ends voc-retention deletes its agents' transcripts from `voc-eng-workspace`, a whole number from 1 to 36,500; anything else fails the synth ([details](#engineeringagents)) |
| `engineeringFableRetention` | `true` | **Sets the account's Amazon Bedrock data retention in the deployment's region to `aws_review`**, for the whole account: AWS may review prompts and responses for abuse and keep Claude Fable 5.2's request data for up to 30 days, so that Fable 5.2 can run on Amazon Bedrock (the native harness). `false` leaves the account's setting alone, and native Fable is then refused unless the account is already set; Fable on Kiro does not depend on this flag or the mode: it follows the Kiro key's listing ([details](#engineeringfableretention)) |
| `engineeringMaxSessions` | `5000` | How many agent sessions this deployment runs at once, 101 to 5,000 ([details](#engineeringmaxsessions)) |
| `engineeringReactionsDelayDays` | `3` | How many days after a run ends its reactions schedule reads people's reactions on the host, 1 to 30 ([details](#engineeringreactionsdelaydays)) |
| `engineeringCrossRunLearn` | `weekly` | The scheduled cross-run Learn pass: one weekly schedule, created enabled; `off` creates it disabled ([details](#engineeringcrossrunlearn)) |
| `engineeringSupervisorAlarm` | off | `true` adds a CloudWatch alarm on the engineering supervisor's errors (3 in 5 minutes); an alarm bills monthly, so it is a second opt-in (the supervisor's undelivered ticks are already watched through `voc-engineering-dlq`) |
| `engineeringBusDrain` | `false` | Step 1 of a two-deploy upgrade, only for a deployment whose engineering bus has one policy statement per agent role: deploy once with `true`, then without it ([details](#engineeringbusdrain)) |
| `voicePersonas` | on in us-east-1, us-west-2, eu-north-1 and ap-northeast-1; off elsewhere | A project's personas can be talked to by voice through Amazon Nova Sonic, billed per session, no fixed cost; `false` leaves it out, and `true` elsewhere fails the synth ([details](#voicepersonas)) |
| `voiceModelId` | `amazon.nova-2-5-sonic` | With the voice personas: `amazon.nova-2-sonic-v1:0` pins Nova 2 Sonic; anything else, or a profile id, fails the synth. This and the three below fail the synth when the voice personas are off |
| `voiceMonthlyMinutes` | `3000` | With the voice personas: the deployment's voice minutes a month (1 to 1,000,000), checked at a session's start and by the relay every minute, a hard stop |
| `voiceSessionMinutes` | `15` | With the voice personas: one session's limit, 1 to 15 |
| `voiceMaxConcurrent` | `8` | With the voice personas: live sessions at once, 1 to 20 (Nova Sonic allows 20 streams per account and Region) |
| `workspaceHardDelete` | `true` | A workspace's admins can delete it for good (Workspace settings → Delete workspace; `POST /me/workspaces/current/delete`, the slug typed and a reason): the `voc-workspace-delete` job sweeps everything of the workspace, its members' assistant conversations and personal memories included, which its export does not hold. It cannot be undone; until the job begins (about 21 minutes later) a platform admin can still cancel it with `POST /platform/workspaces/{ws}/delete/cancel` ([multi-workspace.md](multi-workspace.md#export-and-delete)). `false` turns it off: the request answers 403 |
| `workspaceDailyTokens` | off | A whole number (1,000 to 1,000,000,000,000): the Bedrock tokens each workspace may use a UTC day; a call made for a workspace at its cap is refused (429 `workspace_token_cap`, the assistant says so) until midnight UTC. The deployment's own calls are never capped. No fixed cost: two on-demand DynamoDB requests per workspace model call; off, nothing is read, written or granted ([multi-workspace.md](multi-workspace.md#a-daily-token-cap-per-workspace)) |
| `enableProjectsTtl` | on for a new deployment, off for an existing one (8.00.00) | DynamoDB TTL for voc-projects (expired review links, their routing, registry and rate rows and their series' pointers, verification fixtures), each removal recorded in `AUDIT#delete` by `voc-projects-ttl-audit` (8.00.00); an existing deployment turns it on with `-c enableProjectsTtl=true` after `scan_projects_ttl.py`, before M3's first run; recorded per deployment ([details](#enableprojectsttl)) |
| `keepRetiredSecrets` | on for an existing deployment, off for a new one (8.00.00) | The two Secrets Manager secrets 8.00.00 retires (the CDN signing key's and the design tools' tokens', about $0.40 a month each), kept one release for an existing deployment's upgrade copy and its VocApiStack's imports; a new deployment builds neither; recorded per deployment ([details](#upgrading-to-80000-secrets-to-ssm)) |
| `workshop` | `false` | `true` builds a fresh AWS Workshop Studio deployment: leaves out what exists only to carry an earlier deployment across an upgrade, and names the workshop organizer in the invitation email when no brand is set; needs `-c protectData=false`, and `npm run generate:workshop-artifacts` passes it ([details](#workshop-studio-artifacts)) |
| `enableVerificationFixtureProvider`, `verificationFixtureInvokerArn` | off | Test-only fixture Lambda, never on production ([below](#verification-fixture-provider-opt-in-never-on-production)) |

### Workspaces and the migration

The workspace switches and the migration's settings ([multi-workspace.md](multi-workspace.md)).

#### `workspacesNative`

Default: detected. No flag is needed.

| The deployment | No `-c`, no record for its prefix |
|---|---|
| New: `[<prefix>-]VocCoreStack` is not in the account and region (or is `REVIEW_IN_PROGRESS`, deleted, or `ROLLBACK_COMPLETE` after a failed first create) | On: it is born on workspaces, and writes the SSM record that keeps it on |
| Its SSM record `/[<prefix>-]voc/projects/workspaces-native` says `true` | On |
| Existing, with no SSM record (it has not migrated) | Off. The synth says so in one info line on VocCoreStack that links [the migration into `default`](multi-workspace.md#the-migration-into-default-3h-m0-to-m4), the operator's manual steps that turn it on; nothing migrates it by itself |

Only a run of the CDK CLI with the deployment's account detects it: it reads the SSM record (below) and, when that is absent, CloudFormation `DescribeStacks` on VocCoreStack (`@aws-sdk/client-cloudformation`), with the same credentials and account checks. A stack whose first create is still running or failed to roll back, another account's stack, missing credentials (`cloudformation:DescribeStacks` is needed beside `ssm:GetParameter`) and a failed read all stop the synth: guessing "new" over an existing stack would strand its projects. Every other run builds the switch off: a CLI synth with no account (it says so), and runners that are not the CDK CLI (`npx ts-node bin/voc-datalake.ts`, the unit tests, the audit's synth), so their templates keep one shape (lib/utils/workspaces-native-detect.ts).

`-c workspacesNative=true|false`, or this prefix's key in the record below, wins over detection. `true` over an existing deployment is the migration's cut-over path only: such a deployment still holds its own projects and turns the switch on through the cut-over, never by detection. `false` over a deployment whose SSM record says `true` stops the synth (below).

`true` turns the projects' switch on ([multi-workspace.md](multi-workspace.md#the-slices-of-3h-re-planned-2026-11-28)): `PROJECTS_RESOLVE=true` on every Lambda, so the projects API and the MCP pin resolve the request's workspace; every project route is per workspace (`api/projects_handler.py` `NOT_YET` is empty). It splits the projects only: the other stores the deployment once shared (participants, a board request's Promote, the automations and plans, the morning brief) are split per workspace on every deployment, with the switch on or off (8.00.00), so a request that names a workspace reads and writes that workspace's rows and one that names none the deployment's.

Record it per deployment prefix in `voc-datalake/cdk.context.json`, `"workspacesNative": {"b": true}` (`"(no prefix)"` for the deployment without one): every deploy from that checkout reads it, a `-c` that contradicts this prefix's key fails the synth (edit or remove the key instead), and `-c` alone gets a warning. The record is a local, uncommitted edit: never commit it. With detection it is optional; it still pins the switch for runs that read nothing.

Deployed, the switch records itself outside the checkout too: with it on, VocCoreStack writes the SSM parameter `/voc/projects/workspaces-native` (`/<prefix>-voc/projects/workspaces-native` on a prefixed deployment; String, standard tier, no charge) = `true`, kept on a stack delete exactly when the tables are (`protectData`). A synth that the CDK CLI runs (`cdk synth`, `diff`, `deploy`, `destroy`, `ls`, and a `cdk bootstrap` run with the app, which `npm run cdk:bootstrap` is not) reads it directly, before building any stack and writing any of the assembly (SSM `GetParameter`, `@aws-sdk/client-ssm`, nothing cached), unless the switch is given on. The read uses the app's own credentials, the AWS SDK's default chain (`AWS_PROFILE`, the environment's keys, an instance or container role), never the CLI's `--profile`, which the CLI keeps to itself: deploy with `AWS_PROFILE` set to the deploying account's profile. "Not found" counts only from the deployment's own account, confirmed by an ARN (the CDK bootstrap's version parameter's, `/cdk-bootstrap/<qualifier>/version`, whose absence means the answering account is not bootstrapped, whatever the credentials claim) or, only when that parameter could not be read, the account id the credentials carry (SSO, an assumed role, `AWS_ACCOUNT_ID`).

The synth stops, writing no assembly and removing a `manifest.json` an earlier synth left in `cdk.out` (the CLI never clears it), when the parameter says on and the switch is given off (a `-c workspacesNative=false`, or a record saying `false`), when it holds anything else, when another account answers (credentials of another account), when the app finds no usable credentials while the CLI has the account (none, an expired SSO session, an MFA profile it cannot prompt for, a failed instance metadata read), and when the read fails (access denied: set `AWS_PROFILE` or grant `ssm:GetParameter`; credentials refused, as an expired token: refresh them or set `AWS_PROFILE`; throttling, the network: retry). An answering account nothing confirms (no account id on the credentials) stops it too: with the default synthesizer, which these stacks use, a deploy, diff or synth needs the target account bootstrapped, so the deploying account's own credentials find the bootstrap's parameter and its ARN confirms them. That premise does not hold for the first bootstrap, before the parameter exists, which is why `npm run cdk:bootstrap` runs without the app. The bootstrap's parameter not there: bootstrap with `npm run cdk:bootstrap`, or set `AWS_PROFILE` (the credentials may be another account's); not readable: set `AWS_PROFILE` to the deployment's account, grant `ssm:GetParameter` on `/cdk-bootstrap/*` and the record, or put the bootstrap qualifier in context (`@aws-cdk/core:bootstrapQualifier`).

**Turning it off on purpose** is the operator's act, and strands every project already in a workspace: delete the parameter (`aws ssm delete-parameter --name /[<prefix>-]voc/projects/workspaces-native`), edit or remove the record, then deploy without the `-c` (detection then finds an existing deployment with no record: off).

**What it does not guard**, where the local record is the only guard: a CLI synth with no account (no credentials: the synth says so, as UNKNOWN or not detected); a "not found" confirmed only by the account id the credentials carry, when the bootstrap's parameter could not be read (a stray `AWS_ACCOUNT_ID` naming the deployment's account beside another account's keys, with that read denied, passes); and any runner that is not the CDK CLI (`npx ts-node bin/voc-datalake.ts`, the unit tests, the audit's synth: they read nothing, by design, so a direct run never reaches AWS, and with no switch given they build it off), as when an assembly synthesized that way is deployed later with `cdk deploy --app cdk.out`.

With it on, every projects request that names no workspace answers `409 workspace_required` (the Documents Library and the reviewer routes excepted): the project nodes of an agent or workflow run outside a workspace, the assistant chat's project tools outside a workspace, the web app's project pages outside a workspace and Settings' voice usage, deployment-wide MCP credentials and header-less scripts all get it, so such a deployment is usable only inside a workspace: the web app opens nothing outside one (the picker, or the first run, where a platform admin enters a workspace or creates the first one). An agent's or workflow's calls name the run's workspace as their `X-Workspace-Id` (`agents/principal.py` `call`), so a workspace's agents, which run in that workspace, are served there.

The switch changes nothing in the retention windows: a deployment not born on workspaces (its source profiles still holding windows) still needs `scripts/retention/move_windows.py` before its retention run and ingestion read the platform row (`PLATFORM#retention`); until then they refuse by name. A stack created with it on gets the platform's retention defaults empty at its creation (VocCoreStack's `Custom::RetentionDefaultsBorn`, Lambda `voc-retention-defaults-seed`), so it needs no `move_windows.py` (unless a profile holds a window; its log says).

Anything but `true` or `false` fails the synth.

#### `engineeringWorkspace`

Default: none (the scope `default`).

The deployment's own engineering scope, the one a request or run that names no workspace acts in ([multi-workspace.md](multi-workspace.md)). Since 8.00.00 every workspace has its own engineering agents keyed by its id whatever this flag (`lambda/shared/engineering_scope.py` `scope_of`), so every engineering grant names `default` and any one workspace id's shape (`lib/stacks/core-buckets.ts` `engineeringGrantScopesOf`). Set to the default workspace's id (`ws_` and 26 characters), every Lambda gets `ENGINEERING_WORKSPACE`, the agents' sessions get it at their start, the deployment's own rows are `WS#<id>#…`, `ws/<id>/…`, `ISSUE_RUN#<id>`, and the grants name the shape alone (each Deny names `default` and the shape, so the rows left under `default` stay write-denied).

Set it only at the migration's cut-over, with the deploy that opens writes (M3 prints the id): after M2 has copied the engineering rows and objects into the workspace, with no engineering run in flight, and after the four agent images are rebuilt from this release (an older image refuses every start with it). Without it nothing in any template moves. Anything but a workspace id fails the synth.

Guarded like `workspacesNative`: record it per deployment prefix in `voc-datalake/cdk.context.json`, `"engineeringWorkspace": {"b": "ws_…"}` (a local edit, never committed; a contradicting `-c` fails the synth, `-c` alone warns), and with it VocCoreStack writes the SSM parameter `/[<prefix>-]voc/migration/engineering-workspace` = the id (kept on a stack delete as the tables are). Every synth the CDK CLI runs reads it back, the flag given or not, and stops when it names an id and the synth has none or another (or the read cannot be trusted, as for `workspacesNative`). Changing it on purpose: delete the parameter, edit the record, deploy.

#### `discardWorkspace`

Default: none.

M4's discard of the migration's default with the engineering agents on (`lib/utils/discard-workspace.ts`): set to default's id (`ws_` and 26 characters) for the discard only, with the hard delete on (`workspaceHardDelete`, the default) and before any cut-over (refused beside `engineeringWorkspace`). The delete job's engineering grants reach every workspace id's shape since 8.00.00 (each workspace has its own engineering agents; its keys-only Scan of voc-engineering reads every key: IAM cannot bind a Scan, the code filters it); the flag gives it `DISCARD_ENGINEERING_WORKSPACE`, which its engineering sweeps take for that workspace's discard only (the code deletes no credential in a discard: the copies name only the deployment's own credentials, which the discard keeps). Without it, `migrate_discard.py` refuses `engineering_copies_unreached` while the agents are on. Deploy without it once the discard has ended.

#### `migrationDefault`

Default: none.

The migration's default for the erasure before the cut-over's step 7 (TENETS.md D5; `lib/utils/migration-default.ts`): set to default's id (`ws_` and 26 characters) with the engineering agents, deployed after M2's `create-default` and before its `engineering` and `engineering-agents` steps, which refuse `erasure_not_ready` until voc-retention carries it. Deploy it right after `create-default --apply` and keep it on every deploy until the step 7 deploy: without it, while default migrates, every deployment erasure (any field) fails, and a retention window fails as it reaches the engineering marks, its last phase, its deletions and other marks made (`EngineeringCopiesUnreached`), instead of missing the copies.

A value that is not a workspace id fails the synth with the engineering agents or without; one set on the function by hand is logged and read as unset, so while default migrates the jobs fail as without the flag. voc-retention alone gets `MIGRATION_DEFAULT_WORKSPACE` (its engineering erasure's grants name `default` and any one workspace id's shape whatever the flag since 8.00.00, `lib/utils/migration-default.ts` `erasureScopesOf`: the issue claims, the runs' lists, META and actors, the agents' memory), so an erasure by email walks the copies M2 writes under the id as the deployment's while the engineering scope is still `default`. Refused beside `engineeringWorkspace`: drop it at the step 7 deploy, which gives the erasure the same two scopes. Without the engineering agents it adds nothing.

#### `enableProjectsTtl`

Default (8.00.00, G123): on for a new deployment, off for an existing one until it turns it on.

On, DynamoDB TTL runs on voc-projects (TENETS.md D5): expired review links (30 days past their expiry, their audience's addresses with them), their routing rows, their registry rows (a month after them), their series' `SHARE` pointers (at their expiry: since 8.00.00 a pointer holds its active link's id, [document-review.md](document-review.md#how-a-links-id-is-stored)), reviewers' daily rate rows (`DCRATE#`) and verification fixtures' rows then go on their `ttl`, within DynamoDB's sweep delay.

<a id="projects-ttl"></a>**How a deploy decides it.** `-c enableProjectsTtl=true` or `=false` (or the key in `voc-datalake/cdk.context.json`) decides alone; any other value fails the synth. Without one, a synth the CDK CLI runs with an account decides before any stack is built (`lib/utils/projects-ttl-detect.ts`), the way it detects `workspacesNative` ([above](#workspacesnative)), with the same reads and the same trust:

- VocCoreStack's deployed record, the SSM parameter `/[<prefix>-]voc/projects/ttl`, says `"true"` or `"false"`: that, what the last deploy built;
- no record and no VocCoreStack in the account and region: on, a new deployment;
- no record and VocCoreStack there: off, an existing deployment, with an info line saying how to turn it on.

Every deploy then writes the record with what it built (`lib/utils/projects-ttl.ts`, kept on a stack delete exactly when the tables are, `protectData`), so a later deploy without the `-c` keeps it: a new deployment's TTL stays on, and an existing deployment's stays off until one deploy with `-c enableProjectsTtl=true`, which records `"true"`. To turn it off, deploy with `-c enableProjectsTtl=false` (recorded too). A read that cannot be trusted (no usable credentials, another account, a failed read, a record that holds anything but `"true"` or `"false"`) stops the synth; a run that reads nothing (outside the CDK CLI, or with no account) builds it off. The workshop artifacts give `-c enableProjectsTtl=true`, as a fresh deployment resolves it.

Since 8.00.00 every row the TTL removes is recorded (TENETS.md D4, D5): the flag also gives voc-projects a stream of its keys alone (`KEYS_ONLY`) and VocProcessingStack the function `voc-projects-ttl-audit` (`lib/stacks/projects-ttl-audit.ts`, `lambda/jobs/projects_ttl_audit/handler.py`). An event filter passes it only TTL's own removals (a `REMOVE` whose `userIdentity` is `dynamodb.amazonaws.com` / `Service`), and it writes one `AUDIT#delete` row in voc-projects for each: kind `ttl_expired`, actor `{sub: dynamodb.amazonaws.com, kind: system}`, reason `ttl`, and a target of ids only, the row's family (`review_link`, `reviewer_rate`, `project_row` or `other`), the SHA-256 of its key (never a link id or a reviewer's digest in clear) and a workspace's id for a workspace's row. Its key is `ttl_expired#{digest}`, put only if absent, so a retried batch records a removal once. A batch that fails is retried three times with partial responses and bisected, then its shard range goes to `voc-projects-ttl-audit-failures` (14 days; nothing consumes it): records left there can be replayed from the stream within its 24 hours. No fixed cost: the stream's reads by Lambda are free and the function runs only when the TTL removes a row. Without the flag there is no stream, no function and no queue.

Upgrade note (8.00.00): turning the flag on now also adds the stream and the function in the same deploy; a deployment that turned it on before 8.00.00 gets them with its next deploy, and the rows its TTL removed before have no record (8.00.00 cannot reconstruct them).

On an existing deployment, only after `scripts/projects/scan_projects_ttl.py` on the live table, and before M3's first real run: M1's dry run refuses until it reads `ENABLED` on `ttl` (`projects_ttl_on`; the operator needs `dynamodb:DescribeTimeToLive` on voc-projects). During M3's hold the TTL must stay on: since 8.00.00 its record keeps it on for a deploy without the flag, once a deploy with it has run; a deploy that turns it off makes a deploy with the flag fail its update for about an hour (DynamoDB's one TTL change an hour). A begun step 7 and M4's rollback name the TTL off (`ttl_warning`) and go on, so no way out of the freeze is closed (during that hour the rollback's redeploy without the switch, or a begun step 7's redeploy with it, leaves the flag out); `resume` before step 7 refuses `projects_ttl_on` until, after the hour, a redeploy with the flag and `describe-time-to-live` reading `ENABLED` (docs/multi-workspace.md's runbook, in order).

Turning it off restores nothing already swept (only a point-in-time restore does). DynamoDB allows one TTL change an hour on a table. Upgrade note (8.00.00): a deployment that turned the TTL on before 8.00.00 has no record yet, so its first 8.00.00 deploy must still give `-c enableProjectsTtl=true` (as every deploy did before): without it the detection finds VocCoreStack and no record and turns the TTL off. After that deploy the record keeps it.

### The engineering agents' options

The engineering agents deploy by default ([autonomous-engineering.md](autonomous-engineering.md)); every setting below applies only with them, and `-c engineeringAgents=false` leaves them all out.

#### `engineeringAgents`

Default: `true`.

The engineering agents deploy by default; `-c engineeringAgents=false` leaves them out. They are the connector broker, a Lambda behind an IAM-authenticated function URL that reads a run's record, the board's GO ledger, the agents' submitted patches and gate records and the run starter's way of working (reads only: the runs' partitions of `voc-engineering`, the `USERFLAGS#` partitions of the aggregates table, the connections' CI attestations in `voc-agents`' `CONNECTIONS#*#CI#*` partitions, the workspace's `_patches/` and `_gate/` keys; its one write, a write's claim row), and whose every permitted operation answers 503 until a connection is stored ([autonomous-engineering.md](autonomous-engineering.md#repository-connectors)).

Their bus ([How the agents work together](autonomous-engineering.md#how-the-agents-work-together)): the `voc-engineering` EventBridge custom bus (no archive; its policy lets only the board API's role, the runtime's supervisor and delivery roles, the agent roles and the Agents API's role publish, each with its own source only; the Agents API's role is then named `[<prefix>-]voc-agents-api-<account>-<region>` so the policy can name it, and its grant holds it to a person's steering and answers and an administrator's skill decisions, `skill.accepted` and `skill.rolled_back`) with one rule to the inbox router Lambda (`voc-engineering-router`), the board API Lambda (`voc-engineering-board`) behind an IAM-authenticated function URL, one dead-letter queue (`voc-engineering-dlq`: the rule's undelivered events, the router's and the delivery function's failed invocations, the report builder's failed builds, the supervisor's undelivered ticks; watched by alerting like the other failure queues), all KMS-encrypted, and the `voc-engineering` DynamoDB table in VocCoreStack (on demand, KMS, point-in-time recovery, kept like `voc-agents`); the report builder Lambda (`voc-engineering-reports`, invoked asynchronously by the runtime's supervisor role alone, by name: a run's commit, pull request and goal reports at its end, the goal report again after each lesson) and the `voc-eng-workspace` S3 bucket in VocCoreStack (KMS, versioned, access-logged, kept under `protectData` like the raw bucket; nothing in it expires but the agents' transcripts: since 8.00.00 voc-retention deletes an ended run's after 365 days, or `-c engineeringTranscriptDays=<n>`, once a day, each delete recorded first, [autonomous-engineering.md](autonomous-engineering.md#how-the-agents-work-together)).

The agents API's administrators-only `/agents/engineering/<run_id>…` routes (the run monitor, the board, the conversation, the reports, and the monitor's signals, through `voc-engineering-start`'s `signal_run`, and answers and steering, on the bus, and a person's go on a run (the one board action a person takes), which the Agents API hands to the board API Lambda by a direct invoke, `ENGINEERING_BOARD_FUNCTION`, so its own role only reads the `voc-engineering` table; 403 for anyone else, no MCP tool) `GET /agents/engineering/spend` (a month's spend from the spend ledger, the web app's Agents → Spend) and `GET`/`PUT /agents/engineering/settings` (the administrators' hard cap on engineering runs, one `SETTINGS#engineering` row in `voc-agents` with its history rows, off by default), and `GET /agents/engineering/connections` and `PUT`/`DELETE /agents/engineering/connections/<id>` (the repository connections, the web app's Agents → Connections: a row and its create-only audit rows in `voc-agents`'s `CONNECTIONS#<scope>` partition (`<scope>` is `default` for the deployment's own engineering agents, or the workspace's id: since 8.00.00 every workspace has its own, `lambda/shared/engineering_scope.py`), and the GitHub App credential, or a GitLab project access token (on gitlab.com, or the self-managed GitLab instance the connection names when it is created, since 8.00.00: a public DNS name resolved to public addresses only, reached on the Lambdas' own internet access, no VPC, NAT or fixed cost; the Agents API checks it once against the project at each save, the Lambda's one call outside AWS), in the SSM SecureString `/[<prefix>-]voc/engineering/<id>` (a workspace's under its own segment, `/[<prefix>-]voc/engineering/ws/<ws>/<id>`, `lambda/shared/engineering_parameters.py`) the broker reads, standard tier under the stack's key, no monthly charge; the Agents API's role may put and delete exactly those parameters and encrypt for them only through SSM, never read one), and `POST`/`DELETE /agents/engineering/connections/<id>/ci-attestation` (an administrator's attestation that the repository's CI meets the setup guide, create-only version rows in `CONNECTIONS#<scope>#CI#<id>` with an audit row each; the broker refuses every push and pull request on a connection until one holds, and checks the host's branch rules itself, GitLab's too; a self-managed GitLab instance is the connection's own (8.00.00, [autonomous-engineering.md](autonomous-engineering.md#repository-connectors)), and a sparse fill of the checkout cache is deferred (the agents' clones are sparse already; [autonomous-engineering.md](autonomous-engineering.md#status-and-known-gaps) says why)), and `GET /agents/engineering/skills`, `GET /agents/engineering/skills/<role>/versions[/<version>]` and `GET /agents/engineering/scorecards/<role>` (the agents' skill versions, their history a page at a time with each version's diff, and their scorecards, read only, the web app's Agents → Skills; read with the GetItem and Query the run views already have on `voc-engineering`, so no new grant), `GET /agents/engineering/skill-library` and `GET /agents/engineering/skill-library/<name>` (the engineering agents' skills library and one skill's SKILL.md or reference file, read from the orchestration bundle the Lambda ships, so no grant), and `POST /agents/engineering/skills/<role>/versions/<version>/accept`, `…/reject`, `…/rollback` and `…/benchmark` (an administrator's actions on a skill version, the skills store's own transactions; the Agents API's role may put, update and condition-check items of the skills' `WS#<scope>#SKILL#*` partitions only (and the Registry cards' `WS#<scope>#AGENTCARD#*`, `<scope>` `default` or one workspace id: [autonomous-agents.md](autonomous-agents.md#registry)), never delete; it also puts and updates (never condition-checks or deletes) items of the repositories' `WS#<scope>#REPO#*` partitions, under each scope a grant names (`default` and any one workspace id, `lib/stacks/core-buckets.ts` `engineeringGrantScopesOf`; never the agent memory's `WS#<scope>#AMEM#REPO#*`), a knowledge pack version's approval and a tenets version's decision, and reads the knowledge packs' objects (`ws/<scope>/knowledge/*`: [autonomous-engineering.md](autonomous-engineering.md#the-knowledge-docs-pull-request-75200)); their `skill.accepted` and `skill.rolled_back` announcements are kept on the version's log row and said on the bus, from the Agents API's source, to the run the changed version came from; a version no run made is said nowhere), and `POST /agents/engineering/<run_id>/reactions` (an administrator's hand trigger of an ended run's reactions read, at most once in 60 minutes per run; the Agents API hands it to `voc-engineering-start`'s `ask_reactions`, the one function it already invokes for a run, which claims the run's ask (released again when the hand-on fails) and hands the read on to the runtime: no new grant on the Agents API's role), and `GET /agents/engineering/github-apps`, `POST …/github-apps/manifest`, `…/conversions`, `…/installations`, `…/github-apps/<app_id>/install`, `…/<app_id>/check` and `DELETE …/github-apps/<app_id>` (the in-app GitHub connect flow, [autonomous-engineering.md](autonomous-engineering.md#a-github-app-in-two-clicks-74500); an App's key and webhook secret go from GitHub's answer to SSM under `/[<prefix>-]voc/engineering/_github-app/<app_id>/`, which the Agents API's existing put and delete grant covers; the Agents API may invoke the GitHub Apps' token function `voc-engineering-app-tokens` in VocProcessingStack, whose own role reads the Apps' keys and nothing else; where the github_issues plugin is deployed too, it may also invoke `voc-engineering-issues-config` in VocProcessingStack, the one function whose role reads and writes the shared API-credentials secret (that secret's ARN only: the GitHub Issues source's settings for the connections) and describes and enables the github_issues schedule rule, [github-issues.md](github-issues.md#configured-by-your-github-connection-75002); the github_issues ingestor's role may invoke it too, and the webhook role may read the Apps' `…/webhook` secrets where that webhook is deployed; the web app's `form-action` gains `https://github.com`, [below](#the-web-apps-form-action-74500); voc-agents gets its TTL on `ttl`), and `GET /agents/engineering/readiness` (whether an engineering agent or a default flow can run here, check by check, and the same required checks at Engineering Enable, [autonomous-engineering.md](autonomous-engineering.md#readiness-75000); the Agents API's role gains `bedrock:GetFoundationModelAvailability` and `servicequotas:GetServiceQuota` on AgentCore's active sessions quota, `dynamodb:GetItem` of `voc-watermarks`' `github_issues#repo#*` keys and `s3:PutObject` of `voc-eng-workspace`'s `ws/<scope>/_readiness/*` only, the probe's one create-only object), and any public GitHub repository's routes (`GET /agents/engineering/public-repositories`, `POST …/public-connections`, `POST …/connections/<id>/fork`, `PUT …/connections/<id>/upstream` (its owner's acknowledgement of a changed upstream licence): [autonomous-engineering.md](autonomous-engineering.md#any-public-repository-75700); no new grant: a run's upstream pull request is one click away, which the person opens on GitHub), and a public repository connected with a fine-grained personal access token limited to it (`POST /agents/engineering/token-connections`, `PUT …/connections/<id>/token`: [autonomous-engineering.md](autonomous-engineering.md#a-fine-grained-token-76000); the Agents API checks the token against api.github.com once at each save; the token is kept in the SSM SecureString `/[<prefix>-]voc/engineering-token/<id>`, standard tier under the stack's key, no monthly charge, beside the connections' `/[<prefix>-]voc/engineering/` and never under it: the Agents API's role may put and delete those parameters and encrypt for them only through SSM, never read one, and only the broker's role reads them (`ssm:GetParameter`, `kms:Decrypt` through SSM for those names, `ENGINEERING_TOKEN_PARAMETER_PREFIX`); no agent role, the runtime, the checkout cache's writer or any other role reaches them; statements on existing roles only), which answer 404 without the engineering agents.

Their runtime on Amazon Bedrock AgentCore Runtime, platform version V2, one session (its own microVM) per agent ([Runtime](autonomous-engineering.md#runtime-one-agentcore-session-per-agent); not yet run against AWS: name its images and network, `engineeringImages` and `engineeringAgentNetwork`, only in a test account until it has been; without them no runtime is made and every launch is refused): the supervisor Lambda (`voc-engineering-runtime`) and the delivery Lambda on its code with a role of its own (`voc-engineering-delivery`: a message for an agent recorded in its run's inbox, the agent woken; the inbox router invokes it for each message to an agent, the conductor or a role (a posted task); only the runs' rows, the sessions' wake and continue calls (`bedrock-agentcore:InvokeAgentRuntime` and `StopRuntimeSession`, no command), the checkpoints, its DLQ and the agent roles' AssumeRole, no rule switch and no delete), the two roles being the launchers (only they assume and tag the agent roles' 15-minute sessions), the supervisor's budget work (a flow's month total read by GetItem from the spend ledger, its budget alerts in their own `WS#<scope>#BUDGET#` partitions, which the board, router and reports roles are denied writes to, as they are to the ledger, and the hard cap's one row read by GetItem from `voc-agents` at a budgeted run's first start, `ENGINEERING_SETTINGS_TABLE`), the supervisor's EventBridge rule (`voc-engineering-supervisor`, every minute, created disabled and switched on only while a run is active), and one IAM execution role per agent role (14, `[<prefix>-]voc-eng-<role>-<account>-<region>`, trusted only by the two launchers).

People's reactions on the host ([autonomous-engineering.md](autonomous-engineering.md#peoples-reactions-on-the-host)): one EventBridge Scheduler schedule group (`voc-engineering-reactions`, no cost), one one-time schedule per ended run with a pull request (`voc-eng-reactions-<run>`, created by the runtime at the run's end for `engineeringReactionsDelayDays` later, deleting itself once it has run: billed per invocation, nothing standing), the scheduler's own role (assumed by EventBridge Scheduler for that group only; it may invoke `voc-engineering-runtime` and nothing else), on the runtime's role `scheduler:CreateSchedule` on that group's `voc-eng-reactions-*` names only, `iam:PassRole` on that role to the scheduler only, the broker's function URL (as the agent roles call it) and `dynamodb:GetItem` and `dynamodb:Query` of the runs' writes' partitions (whether a run keeps a pull request), on the broker's role one `dynamodb:Query` of the runs' writes' partitions (the run's recorded pull request), and the broker's environment naming the runtime's role and function, the one caller besides the agents it admits, for its `reactions` operation alone.

The checkout cache's writer (`voc-engineering-cache`: a container-image Lambda for arm64 that CDK builds from `voc-datalake/engineering-cache/Dockerfile` as a Docker image asset and pushes to the bootstrap's asset repository, so the deploy needs Docker or Finch as the layers do; the supervisor invokes it and waits before a run's coordinator is launched; its own role writes only the raw bucket's `engineering/cache/*`, reads only the entries' `READY` markers and the connections' SSM parameters, and its claim rows in `voc-engineering`'s `WS#<scope>#CACHE#*` partitions (`default` and one workspace id); the supervisor's role invokes only it, reads only the `READY` markers and a fill's claim (its lease's end), and the delivery function's role reads the `READY` markers too, for a wake's continuation; a commit whose entry is over 1 GB is refused saying so, and one whose depth-1 fetch does not finish in its budget (at most 150 s) fails saying so, a failure a later try may not meet; [autonomous-engineering.md](autonomous-engineering.md#runtime-one-agentcore-session-per-agent), "The checkout cache").

One ECR repository per language image (`[<prefix>-]voc-eng-<language>-<account>-<region>`, scanned on push, tags immutable, the newest 10 kept; the images are built from `templates/orchestration/images/` and pushed by hand, below), and, once an image is named (`engineeringImages`) and the sessions have a network (`engineeringAgentNetwork`), the AgentCore runtimes, their security group (nothing in, TCP 443 out) and their execution role (it pulls the images and writes the runtimes' logs, nothing else); and one expiry rule on the raw bucket, the repository caches (`engineering/cache/*`) at 30 days (their noncurrent versions a day later); a run's objects (the workspace bucket's) are kept until an expiry that writes its `AUDIT#delete` row exists (planned, [autonomous-engineering.md](autonomous-engineering.md#how-the-agents-work-together)); no fixed cost.

Every stack reads this flag strictly: anything but `true` or `false` fails the synth.

**Turning it off after it was on:** VocProcessingStack and VocApiStack import the table, the bucket and the Agents API's engineering managed policies (`AgentsApiEngineeringPolicy`, `AgentsApiKiroKeyWrites`, `DenyKiroListingWritesPolicy`, held by VocCoreStack so VocApiStack stays under its resource and policy-size ceilings) from VocCoreStack, so deploy those two first (`npx cdk deploy VocProcessingStack VocApiStack --exclusively -c engineeringAgents=false`, `<prefix>-VocProcessingStack` and `<prefix>-VocApiStack` on a prefixed deployment), then the rest; VocCoreStack first fails with "Export ... cannot be deleted as it is in use".

**Turning it on again** after that, with `protectData` on: the kept `voc-engineering` table and `voc-eng-workspace` bucket keep their fixed names, so the stack cannot create them again. Deploy with `-c engineeringKeptStores=true` (8.00.00, `lib/stacks/core-engineering-stores.ts`): VocCoreStack then imports the two by their names, on the stack's key, and creates neither, so the agents work on the record they kept; it writes the bucket's policy again (TLS only, create-only writes), the one part of the bucket the stack dropped with it. Keep the flag on for every later deploy of that deployment (off again, the stack would try to create them once more); without the engineering agents it does nothing, and anything but `true` or `false` fails the synth. If the deploy says the bucket's policy already exists, remove the kept one first (`aws s3api delete-bucket-policy --bucket <the voc-eng-workspace bucket>`) and deploy again.

The Agents API's role also gets `cognito-idp:ListUsers` on the deployment's user pool, and nothing else of Cognito, with the pool's id as `APPROVER_NAMES_USER_POOL_ID` (set only beside the grant: `lib/stacks/api-approver-names.ts`), to answer who approved a knowledge pack or decided a tenets version by name, read at answer time and never stored; `ListUsers` reaches every account of the pool, and the code asks only by the stored sub.

#### `engineeringImages`

Default: `{}`.

The image each language's agents run, as JSON: `-c engineeringImages='{"python":"sha256:…","rust":"v7"}'` (only `java`, `node`, `python`, `rust`; each value a tag or a `sha256:` digest of an image pushed to that language's repository; anything else fails the synth). Build each image for linux/arm64 (AgentCore Runtime V2 runs arm64; give `MOUNTPOINT_SHA256` of the arm64 `.deb`) from `voc-datalake/` and push it to its repository (`voc-eng-<language>-<account>-<region>`, `<prefix>-voc-eng-<language>-<account>-<region>` on a prefixed deployment; the stack output `EngineeringImageRepository<Language>` names it), then deploy with its digest (a digest pins exactly what runs; only untagged images expire, past the newest 10, and tags cannot be overwritten, so give each build a new tag).

One command does it, from the repository root: `npm run images:build -- <language> <tag>` builds a local image only (`voc-eng-<language>:<tag>`, loaded into Docker, no AWS call), and `AWS_PROFILE=<profile> npm run images:build -- <language> <tag> --push` (with `PROCESSING_STACK=<prefix>-VocProcessingStack` on a prefixed deployment) takes the account from `aws sts get-caller-identity` and the repository from the stack output `EngineeringImageRepository<Language>` (refusing a repository of another account), logs Docker in to it, builds and pushes, and prints the pushed digest (`voc-datalake/scripts/images-build.mjs`). Its build arguments default to the ones every image so far was built with (Mountpoint 1.25.0 and the sha256 of its arm64 `.deb`, boto3 1.43.124), each overridden by an environment variable of its name (`MOUNTPOINT_VERSION`, `MOUNTPOINT_SHA256`, `BOTO3_VERSION`; a `BOTO3_VERSION` must be the boto3 of the images' hashed lock file, `templates/orchestration/images/common/harness-requirements.txt`, or the build fails: a new boto3 is a new lock); `--dry-run` prints the commands and runs none.

By hand, for each of `python`, `node`, `rust` and `java`: `aws ecr get-login-password --region <region> | docker login --username AWS --password-stdin <account>.dkr.ecr.<region>.amazonaws.com`, then `docker buildx build --platform linux/arm64 -f templates/orchestration/images/<language>/Dockerfile --build-arg MOUNTPOINT_VERSION=<x.y.z> --build-arg MOUNTPOINT_SHA256=<sha256 of mount-s3-<x.y.z>-arm64.deb> --build-arg BOTO3_VERSION=<x.y.z> -t <account>.dkr.ecr.<region>.amazonaws.com/<repository>:<tag> --push .`, where `<repository>` is the language's repository name above, then read its digest: `aws ecr describe-images --region <region> --repository-name <repository> --image-ids imageTag=<tag> --query 'imageDetails[0].imageDigest' --output text`; then redeploy VocProcessingStack with every digest, `-c engineeringImages='{"python":"sha256:…","node":"sha256:…","rust":"sha256:…","java":"sha256:…"}'` (with the deployment's other `-c` settings).

The images pin their toolchains to the gate packs' `[image]` versions (`voc-datalake/templates/orchestration/gates/<pack>/manifest.toml`; today Python 3.15.3, Node 26.13.1, Rust 1.99.1, Temurin 25.0.5+8 with Maven 3.9.16 and Gradle 9.8.0, each checked against its published checksum; the Python and Rust images add Node for a repository's TypeScript half; since 8.00.00 a repository under test on the python image builds with Python 3.15, `python:3.15.3-slim-bookworm`, 3.12 before) and ship the deterministic gate (the gate modules, the orchestration bundle and the packs at `/opt/voc/gates`), which the gate runner's `run_gate` runs: rebuild and push all four after an upgrade. Every image also installs the harness's own Python, CPython 3.15.3 at `/opt/voc/python` (8.00.00: python-build-standalone's `20261215` aarch64 `install_only_stripped` build, pinned with its sha256 inside the Dockerfiles, as kiro-cli is, so it takes no build argument; `templates/orchestration/images/common/install-python.sh` checks it against the release's SHA256SUMS and fails the build otherwise), on which the runner, the harness, boto3 and the code knowledge base's indexer run; no image installs its distribution's `python3` any more. A runtime keeps running the image its digest names: until the new digests are deployed, its sessions run the old image.

The images' entry point chooses its walls (`templates/orchestration/images/common/walls.sh`): the iptables egress firewall where the container may set it up, else a user and network namespace of its own for every command of the agent's and of repository code's, which AgentCore Runtime allows and its refused iptables does not ([Runtime](autonomous-engineering.md#runtime-one-agentcore-session-per-agent)); VocProcessingStack's runtime records each session's walls, and readiness's `sandbox` check reads them (unknown until the first session). Each image installs the pinned kiro-cli, 3.12.0 (the musl build for arm64, its sha256 as Kiro's release index lists it, pinned in the Dockerfiles: `templates/orchestration/images/common/install-kiro.sh`), even on the native harness, and ships the compiled Kiro agent configs; the runner reports the image's kiro-cli version, which readiness's `kiro` check reads, and the harness refuses any other version, so a Kiro session on an image with another kiro-cli stops at its start. Rebuild and push all four after an upgrade that changes the images.

A language with no image has no runtime: its launches are refused, so with the default `{}` every launch is. Needs `engineeringAgentNetwork`.

#### `engineeringAgentNetwork`

Default: none.

Where the agents' sessions run (network mode VPC): `-c engineeringAgentNetwork='{"vpcId":"vpc-…","subnetIds":["subnet-…","subnet-…"]}'` (1 to 16 subnets of that VPC). The stack adds a security group that lets nothing in and only TCP 443 out, and each session's runner holds each of its users to its own allowlist through a proxy of its own: the agent to Bedrock, its two buckets and the board's function URL (never a registry), the dependency step to its language's registries and the extra hosts (never Bedrock, a bucket or the board).

The subnets' way out is yours, outside the stacks: a **NAT gateway is required** (the package registries and the board's function URL, which has no VPC endpoint); add an S3 gateway endpoint (free) and, recommended, a Bedrock runtime interface endpoint (`com.amazonaws.<region>.bedrock-runtime`, private DNS on) whose endpoint policy allows the model calls only for principals of this account (`aws:PrincipalAccount`); an egress firewall in front of the NAT gateway that admits only the registries, the extra hosts and the board's host is the strongest.

Rough us-east-1 prices, per Availability Zone, billed by the hour whether or not a run is under way: NAT gateway about $0.045 an hour (about $33 a month) plus about $0.045 per GB processed; an interface endpoint about $0.01 an hour (about $7 a month) plus about $0.01 per GB; a network firewall endpoint about $0.395 an hour (about $290 a month) plus about $0.065 per GB (check the current pricing for your region). A fixed cost of that network's, which only a deployment that turns the agents on pays (TENETS.md tenet 7). Without it no runtime is made.

#### `engineeringBuildMemoryMiB`

Default: `0`.

The resource configuration of the build runtimes, which run the roles that build and test (`engineeringBuildRoles`). `0` (the default) makes no build runtime: every role at the default 2 vCPU and 8 GB. `8192` adds a build runtime per language (2 vCPU and 8 GB committed, bursting to 8 vCPU and 32 GB with a 32 GB disk) through the runtime's `ResourceConfigurations`, which CloudFormation is rolling out region by region: on 2026-11-15 us-east-2's `AWS::BedrockAgentCore::Runtime` had it and us-east-1, us-west-2, eu-west-1, eu-central-1 and ap-northeast-1 did not, and a deploy where it has not arrived fails early validation ("Unsupported property [ResourceConfigurations]") before any change. Check your region with `aws cloudformation describe-type --type RESOURCE --type-name AWS::BedrockAgentCore::Runtime` (the schema's `properties`). 4096 is refused: its 1 vCPU and 4 GB baseline is below the 2 vCPU and 8 GB floor.

#### `engineeringHarness`

Default: `native`.

Which harness the agents run on: `native` (every role on its skill's own adapter, the Bedrock Converse loop: nothing changes), `kiro` (every launchable role as Kiro CLI over ACP, [The Kiro harness](autonomous-engineering.md#the-kiro-harness-75300)), or `kiro:<role>,<role>` (only those roles, e.g. `-c engineeringHarness=kiro:fixer`); anything else fails the synth. Keep `native` until a live run on Kiro has been checked in a test account.

A role on Kiro needs, before its first launch: **(1) the images rebuilt** from this release (every image installs the pinned kiro-cli, 3.12.0, its archive checked against the sha256 Kiro publishes, and the compiled Kiro configs; see `engineeringImages`); **(2) the Kiro API key stored** by an operator, once, as a SecureString on its own path (no stack or function writes it; beside the connections' `/voc/engineering/`, never under it, so no reader or writer of the connections reaches it): `aws ssm put-parameter --region <region> --name /voc/engineering-kiro/api-key --type SecureString --key-id alias/<the deployment's voc-datalake-key alias> --value "file://<a file holding only the key>"` (`/<prefix>-voc/engineering-kiro/api-key` on a prefixed deployment; find the alias with `aws kms list-aliases --query "Aliases[?contains(AliasName,'voc-datalake-key')].AliasName"`; a Kiro Pro, Pro+ or Power API key, whose usage bills to that Kiro account's credits; to replace it, the same command with `--overwrite`); **(3) the sessions' way out** (`engineeringAgentNetwork`'s NAT, and any egress firewall in front of it) admitting `runtime.<kiro region>.kiro.dev`, `management.<kiro region>.kiro.dev` (`us-east-1` unless `engineeringKiroRegion` names another) and `ssm.<region>.amazonaws.com` (or an SSM interface endpoint) on 443; nothing else of Kiro's is needed.

What it adds: on each role on Kiro, `ssm:GetParameter` on exactly that parameter and `kms:Decrypt` of the stack's key only through SSM for that parameter (`kms:EncryptionContext:PARAMETER_ARN`); `ENGINEERING_HARNESS`, `ENGINEERING_KIRO_KEY_PARAMETER` and `ENGINEERING_KIRO_REGION` on the runtime and the start function; on the Agents API, `ssm:DescribeParameters` (it takes no resource) for readiness's `kiro` check, which reads the key's type only, never its value. A run started on one harness keeps it across continuations; switching back to `native` needs only a redeploy.

#### `engineeringSessionRates`

Default: AgentCore's V2 rates.

The AgentCore rates the runtime prices each session's CPU and memory at, in USD per hour: `-c engineeringSessionRates='{"vcpuHour":"0.1276","gbHour":"0.0169","baselineVcpuHour":"0.0997","baselineGbHour":"0.0132"}'` (the default: the published V2 rates in us-east-1 and us-west-2, checked 2026-11-13; set your region's). Each 0 to 10, at most 12 digits after the point; 0 leaves that part unpriced. The priced time goes to each agent's `cost_usd`, so a run's cost cap counts it, and to the spend ledger (Agents → Spend), so a flow's budget alerts and, with the hard cap on, a run's first start count it. It is an upper bound of the bill (every vCPU counted while the agent runs): about $0.39 an hour for a standard session, $1.48 for a build one; a rate set later applies from then on.

#### `engineeringModelPrices`

Default: `{}` (the runtime's list prices).

The price of each model's tokens, in USD per million tokens, over the runtime's defaults (`voc-datalake/lambda/engineering/runtime/caps.py` `DEFAULT_TOKEN_PRICES`, built since 8.00.00 from `voc-datalake/lambda/shared/model_prices.py`, the same figures the cost estimate uses: the AWS Price List API's us-west-2 figures for the global inference profiles, standard tier, in / out per million tokens: Haiku 5.5 $0.10 / $0.50, Sonnet 5.5 $2 / $10 and Opus 5.5 $4 / $20, read 2026-11-16; the agents' own Fable 5.2 $8 / $40, read 2026-12-17; Opus 5 and Opus 4.8 $5 / $25, Sonnet 5 $2 / $10, Sonnet 4.6 $3 / $15 and Haiku 4.5 $1 / $5, read 2026-12-26, when the earlier rows read the same again (the `us.` in-region rows are 10% more; a new release's deploy (or one with a new `-c modelAgreementRetry`), where a native role is granted Fable, reads Fable's price from the Price List in the stack's region and raises the default to it where that is higher, never lower: [Its price read at deploy](autonomous-engineering.md#fable-52-and-the-data-retention-761400); a row here for Fable wins over that read, and readiness's `fable_price` pass names the list price where it is below the read on input or output: set it to a price the account pays, or to the region's list price while the read cannot work, removed once it does), with their cache prices): `-c engineeringModelPrices='{"global.anthropic.claude-sonnet-5-5":{"input":"2.2","output":"11"}}'` (input and output required, `cacheRead` and `cacheWrite` optional: since 8.00.00, when the native harness caches its prompts, a cache read left out is priced at the row's input and a cache write at 1.25 times it, never at nothing; each 0 to 1,000, at most 12 digits after the point; anything else fails the synth).

Long context (8.00.00): a model with a long-context tier in that table is priced by call. A call whose input exceeds the tier's threshold is priced at the tier's figures, by the same rule as the cost estimate ([Cost per workspace](multi-workspace.md)). Only Haiku 5.5 has one: $0.50 / $2.50 per million, with cache read $0.05 and cache write $0.625, for a call of more than 100,000 input tokens (the threshold from its [Amazon Bedrock model card](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-anthropic-claude-haiku-5-5.html), read 2026-12-26; a call of up to 100,000 costs its standard figures). The native harness judges each model call by that rule on the call's whole prompt (its input, cache read and cache write tokens) and reports, beside a model's tokens, those of its calls within the threshold (`standard_in`, `standard_out` on the session row's tokens; never on a ledger row). The runtime prices those at the standard figures and the rest, the long calls only, at the long-context ones, so a session write is exact: twenty Haiku 5.5 calls of 10,000 tokens cost the standard figures. Where only totals are known (Kiro, whose turns report credits, priced per credit below; a harness from before 8.00.00), the tokens since a session's last write are priced by their sum against the threshold. That is an upper bound, never below: a sum of up to 100,000 means every call was, and is exact; a sum over it is priced at the long-context figures, which overstates calls that were each under it (for Haiku 5.5, five times what AWS bills). A row here replaces a model's standard figures only. Its long-context figures stay the listed ones, each raised to at least the row's own, so a long call never costs less than a short one. The fallback for a model with no price (the dearest figure of each part) includes the long-context figures.

Each model it names replaces that model's default. A model with no price at all (an `eu.` profile's id in an EU deployment, a model a harness reports by another name, a new id) is priced at the dearest figure of each part among the priced models, each part on its own (today Fable 5.2's $8 input, $40 output and $10 cache write, and Opus 5's $0.50 cache read): an upper bound, never below any priced model's figure. Before 8.00.00 the defaults priced Haiku, Sonnet and Opus 5.5 and Fable 5.2 alone, so a run on another allowlisted model counted at their dearest, whose cache read ($0.20) is below Opus 5's. The tokens' dollars go to each agent's `cost_usd` and the spend ledger, beside the session time, so a run's cost cap (`-c engineeringRunCapUsd`, 50 USD by default), its flow's budget alerts and the hard cap count model spend; the token cap (`-c engineeringRunTokenCap`, 10 million by default) still bounds the tokens themselves: for a first run on a small sandbox repository, `-c engineeringRunTokenCap=3000000` keeps it well under the run cap. Priced from the deploy on; earlier tokens stay unpriced.

It also says which Bedrock models a role or a run may be given on the native harness (Agents → Registry → a role's **Model**, Run now's **Model for this run**): only a model of the agents' Claude allowlist (`voc-datalake/lambda/shared/model_config.py` `ALLOWED_MODEL_IDS`, the one their roles are granted) that this setting or the defaults price (since 8.00.00 the defaults price every allowlisted model, so every one may be given with no setting; that includes one that does not think adaptively, such as Claude Sonnet 4.6 or Haiku 4.5: the harness asks only an adaptive model for its thinking); any other is refused when it is saved and at the run's start ("‹id› isn't enabled in this deployment"), so to enable an allowlisted model a later release adds before its price is read, price it here (`-c engineeringModelPrices='{"<model id>":{"input":"<USD per million>","output":"<USD per million>"}}'`, its list prices from the AWS Price List), and the Agents API gets the same setting; a model outside the allowlist needs a release that grants it ([Choosing the model](autonomous-engineering.md#choosing-the-model-75800))

#### `engineeringKiroRegion`

Default: `us-east-1`.

The Kiro region of the stored Kiro API key (8.00.00): `-c engineeringKiroRegion=eu-central-1` for a key of a Kiro profile in that region. A session on Kiro (`engineeringHarness`) then reaches `management.<kiro region>.kiro.dev` and `runtime.<kiro region>.kiro.dev` instead of us-east-1's pair (`lambda/engineering/runtime/egress.py` `kiro_service_hosts`); the sessions' way out must admit that pair. A value off a region name's shape fails the synth. The runtime and the start function get it as `ENGINEERING_KIRO_REGION`, only where a role runs on Kiro. It names Kiro's region, never the deployment's AWS region: SSM is still reached in the deployment's own.

#### `engineeringKiroCreditPrice`

Default: `0.04`.

What one Kiro credit costs, in USD: `-c engineeringKiroCreditPrice=0.04` (0 to 10, at most 12 digits after the point; anything else fails the synth; 0 counts the credits and prices none). The default is Kiro's price for a credit past a plan's own (its add-on credits, kiro.dev/pricing, read 2026-11-20). A role on Kiro (`engineeringHarness`) reports each turn's credits as kiro-cli sends them, and the runtime ledgers them at this price as the session's model spend (`kiro:<model>`), so a run's cost cap, its flow's budget alerts and the hard cap count them, as they count Bedrock tokens. A plan's included credits are not modelled: the cap counts every credit at this price, a conservative upper bound. The runtime, the start function and the Agents API get it as `ENGINEERING_KIRO_CREDIT_PRICE` (the run page and Agents → Spend show the credits and their cost; the Registry's **Model** of a Kiro role says the price) ([Choosing the model](autonomous-engineering.md#choosing-the-model-75800))

#### `engineeringFableRetention`

Default: `true`.

On by default with the engineering agents. The deploy output says, with the deployment's region in place of `<region>`: This deployment sets Amazon Bedrock's data retention in <region> to aws_review for the whole account, which lets AWS review prompts and responses for abuse and keep Claude Fable 5.2's request data (its inputs and outputs) within AWS for up to 30 days, so that Fable 5.2 can run. It also accepts Fable 5.2's model agreement. It never lowers the setting and leaves it as it is on removal. To leave the account's setting alone, deploy with -c engineeringFableRetention=false (Fable on Amazon Bedrock is then refused by name unless the account is already set; Fable on Kiro does not depend on it).

**Fable on Kiro.** This flag, the account's mode and the record readiness shows concern Fable on Amazon Bedrock (the native harness) only. A role on Kiro with a Fable choice, and a judgement seat on Kiro, run the Fable model the Kiro key's listing names, under Kiro's terms, outside this account's Bedrock data retention mode: with the flag `false`, or the mode anything but `aws_review`, they still run it wherever the listing names one, and are refused only while it names none ([Fable 5.2 and the data retention](autonomous-engineering.md#fable-52-and-the-data-retention-761400)). With every role on Kiro the resource below is not deployed at all.

How: where some native role is granted Fable, a custom resource in VocProcessingStack reads the account's mode in the deployment's region when it is created and whenever one of its properties changes (this switch, a new `-c modelAgreementRetry=<value>`, which runs it again, or a release that changes the deploy sentence, its `notice` property); from `inherit` or `default` it puts `aws_review`; `aws_review`, `none` (an owner's choice of no retention), `provider_data_share` and any mode it does not know are left as found; it reads the mode back (an AccessDenied after five tries 2, 4, 8 and 16 s apart, no wait and no call starting under the run's last 30 s; its client times out at 3 s to connect and 10 s to read, botocore's standard retries, 2 tries in all, its function at 5 minutes; after the property checks nothing fails the deploy, on a Create as on an Update, the lead's ruling of 12-18: a deploy never fails for an optional model, Fable stays refused by name and the notice says why, only what is known, the call named: a put refused with `AccessDeniedException` (the role's policy, an SCP or a permissions boundary denies it) or `ValidationException` (the region or account refused aws_review), also when denied and not tried again for time, records the mode found and the code, `putRefused`, its notice "Not set: the put was refused (‹code›): ‹cause›; left as found: ‹mode›. Fable stays refused: set it yourself, then re-read; or deploy with -c engineeringFableRetention=false to stop the attempt. Run your usual full deploy (…)" (the switch off never makes Fable run; readiness's failing `bedrock_models` fix then always says to choose another model) (or "the put was denied (‹code›) and not tried again (‹N› s left)"); any other failure of a put that was sent may have taken effect, `put` `unknown`, "Outcome unknown: the put of aws_review failed (the put: ‹why›) and may have taken effect; recorded as unknown. Fable stays refused until a re-read records aws_review: …"; a put not sent "Not done (the put was not tried: …) …"; after a put, a read-back that gave another mode "aws_review was set; the read-back gave ‹mode› (‹why›); recorded as ‹mode›. Fable stays refused: …", one that did not complete "aws_review was set; the read-back did not complete (‹why›); recorded as unknown. …"; a missing SDK operation "Not done (the SDK has no ‹operation›); recorded as unknown. Fable stays refused: ship a boto3 and botocore that know it (lambda/layers/bedrock-sdk-deps/README.md)."; any other failure "Not done (the ‹read / read-back / client›: ‹why›); recorded as ‹mode›. …", or, when the last read was aws_review, "…recorded as aws_review, as last read: Fable runs. …"; it records `unknown` unless the read-back completed or the last read was aws_review, so each notice is true of what readers decide; each of these with `agreement` `NOT_TRIED`; so a rollback never sticks in UPDATE_ROLLBACK_FAILED) and, where the mode is `aws_review`, accepts Fable 5.2's model agreement when it is not accepted (best effort: a failed agreement is reported, never a failed deploy); with `false` it only reads (a read that fails records `unknown`, never a failed deploy), and its role holds the two reads alone; a stack delete changes nothing, and a rolled-back deploy keeps the mode it set (CloudTrail's `PutAccountDataRetention` event is the lasting record of the change); a deploy that turns the switch off and then rolls back runs it again with the switch on (an Update), which puts aws_review from inherit or default, or, if that fails, records what the rule above says instead of failing the rollback.

AWS's extra retention and review apply only to Fable's calls; but under aws_review Bedrock invokes only models that support the mode (botocore's own words: "A model must support this mode to be invoked under it."), so every model invoked in the account and region, by any application, must support it: of this deployment's, the Claude models, Fable 5.2, the image model and the embedder were checked in us-west-2 on 2026-12-18; the web search surface's GPT models (granted while the web reviews plugin is enabled, which it is by default) were checked in us-west-2 on 2026-12-23 (openai.gpt-5.6-luna, gpt-5.6-terra and gpt-5.4 on bedrock-mantle's Responses API; gpt-5.5 and gpt-5.6-sol, which bedrock-mantle does not serve in us-west-2, on Converse); Nova Sonic (the voice personas) was checked in us-east-1 on 2026-12-23, where the Claude models, Fable 5.2 and the embedder answered too (all answered; the checks are `AWS_REVIEW_CHECKED` in voc-datalake/lib/stacks/engineering-fable-retention.ts, which, with AWS_REVIEW_NOT_CHECKED, a test holds to every model the deployment grants; AWS_REVIEW_NOT_CHECKED is empty since; a model counts as checked by its check, and as the mode is per account and region the synth warns, `voc:awsReviewUnchecked:region`, wherever the deployment's region is no check's region). Not checked: other applications' models, and a model added to a feature's list before its own check; wherever the retention resource is, switched on or off, the synth warns of each such feature it deploys (`voc:awsReviewUnchecked:webSearch`, `:voicePersonas`).

Until such a model is checked, the safe choices are, for the web search surface, the web reviews plugin disabled (`pluginStatus.web_reviews` false in cdk.context.json), and `-c voicePersonas=false` for the voice personas. `-c engineeringFableRetention=false` only stops this deployment setting the mode (Fable on Amazon Bedrock is then refused by name unless the account is already set; Fable on Kiro does not depend on it): an account already at aws_review (set by an earlier deploy with the switch on, by hand, or by another deployment or application) keeps it, and its unchecked models may be refused there. Turning the switch off later leaves aws_review as it is; so does turning the engineering agents off, or every role to Kiro, which removes the resource (a stack's delete changes nothing) and its warning: the way back below applies.

To set it back: only where this deployment set it, which the run that set it says (its `FableRetentionPut` output `true`, its `FableRetentionNotice` the sentence above), never where the account's owner chose aws_review; and first check the other applications' and deployments' models in the account and region, since the mode is account-wide in the region: Fable then stops for every deployment there (one whose record still says aws_review has its Fable calls refused by Bedrock until it re-reads, then refuses Fable by name). The mode it had is `inherit` or `default` (the resource puts aws_review from those alone): the `modeFound` of the "Data retention in ‹region›: {…}" line in the retention function's log group (its name contains `FableRetentionLambdaLogs`) of the run that set it, kept one month (and, with `-c protectData=false`, deleted with the stack); `FableRetentionModeFound` shows it only until a later deploy runs the resource again, which then shows what that run found; past both, which of the two to put is the owner's choice. Put it with Bedrock's `PutAccountDataRetention` (whether it takes `inherit` is not checked yet: a refusal leaves aws_review), then re-read with the switch off: your usual full deploy (`npm run deploy:infra` with the same `-c` flags) with a new `-c modelAgreementRetry=<value>` and `-c engineeringFableRetention=false`, and keep `-c engineeringFableRetention=false` on every later deploy (switched on, the next deploy puts aws_review again). CloudTrail's `PutAccountDataRetention` event dates the change. The effect of `aws_review`: [Fable 5.2 and the data retention](autonomous-engineering.md#fable-52-and-the-data-retention-761400).

The mode recorded is the one read at the resource's last run (changed by hand since, it is not seen until it runs again: run your usual full deploy, `npm run deploy:infra` with the same `-c` flags, with a new `-c modelAgreementRetry=<value>` (letters, digits, `.`, `_`, `-`; e.g. 20261218); with the switch on, `inherit` or `default` is set to `aws_review`, so add `-c engineeringFableRetention=false` to only read it): the stack outputs `FableRetentionMode`, `FableRetentionModeFound`, `FableRetentionPut` (`unknown` when a sent put may have taken effect) and `FableRetentionAgreement` (`UNAVAILABLE`: the agreement step failed; `NOT_TRIED`: a run that did not set and read back the mode tried none) (and `FableRetentionNotice`, switched on or off: the sentence above when it set the mode, "Left as found: aws_review." when it found that, each followed by what the agreement step did (a create sent and returned: "Fable 5.2's model agreement accepted." when found at aws_review, nothing more after the sentence, or, its status not `AVAILABLE`, "Fable 5.2's model agreement accepted (‹status›: it may take a few minutes); re-read to confirm."; a create that raised with a code that does not show it took no effect, or a failure after the create: "Fable 5.2's model agreement may have been accepted (the create: ‹why› or the read-back: ‹why›); re-read to confirm."; no offer token, a failure before the create, a create not sent for time, or one refused with `AccessDeniedException` or `ValidationException`: "Fable 5.2's model agreement was not accepted (‹status›): accept it in the Bedrock console, then re-read."), "Left as found: ‹mode›. Fable stays refused unless it is aws_review: set it yourself, then re-read (…)" when it left another mode, switched on or off, "The read failed (‹why›); recorded as unknown. Fable stays refused." when switched off and the read failed, or on a run that could not finish one of "Not set: …", "Outcome unknown: …", "aws_review was set; …" and "Not done …", above); the runtime gets it as `ENGINEERING_FABLE_RETENTION`, and the Agents API reads its SSM parameter `/voc/engineering-fable/retention-mode` (which after a refused put also holds `;put-refused=<code>`; `/<prefix>-voc/…` on a prefixed deployment) at request time (`ssm:GetParameter` on that one parameter, cached up to 60 s in each warm function, so a new mode reaches it within a minute of VocProcessingStack's deploy (within three after a throttle), whatever the deploy mode; a parameter it cannot read, missing or denied, is the unreadable record, `unreadable;code=<code>`: the Agents API refuses Fable choices on the native harness (a role's model, a run's model, Enable of a flow whose role picks Fable) until it can read it, while flows already enabled run on the record the runtime got at its last deploy; readiness's `fable_retention` warns "the Agents API could not read the data retention record (‹code›)" with what to check (the deployment's own parameter exists, or, with every role moved to Kiro or under `-c inferenceScope=eu`, deploy VocApiStack, which then stops reading it; the role's `FableRetentionRecordRead` statement, in `AgentsApiEngineeringPolicy`; after a throttle, a timeout or a malformed answer, wait a minute: it reads again within a minute) and `bedrock_models` names the same cause, the Registry shows the mode `unknown`; any other failure (a throttle, a timeout, a connection error, and also a credential or validation error) keeps the last value read for one more minute, once, and only if it was read within the two minutes before, else it is the unreadable record too; logged once a minute per warm function, the first read at the first request that needs it, not at the cold start); readiness's own `fable_retention` check (advice, never holding Enable; each automation's Set up drawer, "Before it can run") warns while the recorded mode is `inherit`, `default`, `unknown` or a mode the resource does not know, left as found (after a refused put, with the notice's fix, as `bedrock_models` then gives it too; Fable runs only where the record is exactly `aws_review`; at `none`, `provider_data_share` or switched off it passes, saying Fable on the native harness is refused here; for a flow with a Fable role on Kiro each of its answers adds that Fable on Kiro does not depend on the mode; at `aws_review` it passes, recorded at the last deploy, with the re-read), and when a flow's role picks Fable, `bedrock_models` says "Fable 5.2: data retention is ‹mode›, needs aws_review" until it is set; once it is, where Bedrock answers Fable `not_subscribed` because its model agreement is not `AVAILABLE`, it says "Fable 5.2's model agreement is ‹status›", its fix `PENDING`: wait a few minutes and open the check again (still `PENDING` later: Model access in the Bedrock console); otherwise accept it in the Bedrock console (Model access) or, switched on, your usual full deploy (`npm run deploy:infra` with the same `-c` flags) with a new `-c modelAgreementRetry=<value>` (letters, digits, `.`, `_`, `-`; e.g. 20261218; a value off that shape is ignored); switched off, the console alone. The Registry greys Fable with that mode and how to read it again; the run and start dialogs grey it too, with the same note.

What it adds: the resource's own function and role, the only role with `bedrock:GetAccountDataRetention` and `bedrock:PutAccountDataRetention` (account-level, resource `*`, held to the deployment's region); the three agreement actions (in the region too) and `aws-marketplace:ViewSubscriptions`/`Subscribe`, which VocCoreStack's model agreements also hold; and its own layer, boto3 and botocore with their closure pinned exactly (`voc-datalake/lambda/layers/bedrock-sdk-deps`), since the Lambda runtime's SDK may not know the retention calls; and the Agents API's `ssm:GetParameter` on the record's one parameter (a String, no key; in a customer-managed statement `FableRetentionRecordRead` of the Agents API's managed policy `AgentsApiEngineeringPolicy`, which VocCoreStack holds; at most one call per warm function a minute); nothing always on. Under `inferenceScope=eu` (no Fable there), or with every role on Kiro, there is no resource and the account is never read.

#### `engineeringMaxSessions`

Default: `5000`.

How many agent sessions this deployment runs at once (101 to 5,000: at least one run the Agents API starts, its 100 tasks and its coordinator; at most the account's AgentCore quota of active sessions in us-east-1 and us-west-2; there is no memory quota to raise). A run whose agents at once (its coordinator and one per task) are more than this is refused before it starts; when the service itself has no room for a new session (its quota, or its throttle), a launch is refused in those words and a continuation waits for room. Lower it to keep room for other work in the account.

#### `engineeringReactionsDelayDays`

Default: `3`.

How many days after an engineering run ends its one reactions schedule reads people's reactions on the host to its pull request (reviews and comments by people with write access, a revert, people's commits after the merge; [autonomous-engineering.md](autonomous-engineering.md#peoples-reactions-on-the-host)): a whole number from 1 to 30, anything else fails the synth. The run's end reads nothing; it makes the schedule only when the run keeps a pull request, and an administrator may read them by hand at most once in 60 minutes (the run monitor). Each run's schedule runs once and deletes itself: no fixed cost.

#### `engineeringCrossRunLearn`

Default: `weekly`.

`weekly`, the default, creates the scheduled cross-run Learn pass's one EventBridge Scheduler schedule enabled (`voc-eng-cross-run-learn` in the default group, Mondays 06:00 UTC; `off` creates it disabled), which invokes `voc-engineering-runtime` with `{"action":"learn_cross_run"}` through a role of its own that may invoke that function and nothing else, never retried.

The runtime hands each flow of the transcripts' index on to an invocation of its own; for each flow, once per ISO week, it reads the flow's runs of the last 28 days (at most 50), counts their recurring failures, step times and costs by rule, and makes at most one model call on Learn's model within Learn's `budget_share` of the flow's monthly budget (booked as `learn-<flow>-<week>`; skipped, and recorded, when the month is spent). What it proposes is only proposed: lessons as drafts an administrator approves, skill additions as proposed versions that wait for the benchmark gate and an administrator's accept. The record is `ws/<scope>/learn/<flow>/<week>/v1.json` in `voc-eng-workspace` (`<scope>`: `default` or a workspace id), read by `GET /agents/engineering/learn` ([autonomous-engineering.md](autonomous-engineering.md#the-scheduled-cross-run-learn-pass-75300)).

The runtime's role gains `s3:ListBucket` held to the index's prefix, `s3:GetObject` on the runs' manifests, `s3:PutObject` on `ws/<scope>/learn/*` (create-only) and GetItem, PutItem and UpdateItem on the `WS#<scope>#LEARN#*` partitions (`default` and one workspace id); the Agents API's role `s3:GetObject` and a listing on `ws/<scope>/learn/*` (each under `default` and any one workspace id); both whether or not the schedule is enabled. `off` leaves it disabled; anything but `weekly` or `off` fails the synth. No fixed cost: a disabled schedule is free, and an enabled one is one invocation a week plus one per flow.

#### `engineeringBusDrain`

Default: `false`.

`true` makes no agent role a publisher on the engineering bus: the bus's policy then denies every agent role every `PutEvents`; nothing else in any stack changes. It is the first of two deploys for a deployment whose bus policy still holds one statement per agent role (an engineering bus deployed from a build before this release): that policy and the current one, which shares one statement among the agent roles, together pass EventBridge's 10,240 characters. Deploy once with `-c engineeringBusDrain=true` and the deployment's other `-c` settings, with no engineering run in flight, then deploy again without it. A deployment upgraded from 7.09.05 or earlier, or a new one, never needs it. Anything but `true` or `false` fails the synth.

#### `modelAgreementRetry` and the Fable retention resource

A new value re-attempts every Bedrock model agreement ([Model agreements](#model-agreements-every-deploy-in-the-app-region-best-effort)); where the deployment has the Fable retention resource (some native role granted Fable, not under `-c inferenceScope=eu`), it also re-reads the mode (and, with `engineeringFableRetention` on, sets `aws_review` where it reads `inherit` or `default`: the whole account's data retention in this region, which lets AWS review prompts and responses for abuse and keep Claude Fable 5.2's request data within AWS for up to 30 days, and under which Bedrock there invokes only models that support `aws_review`; then, at `aws_review`, it accepts Fable 5.2's agreement offer if it is not `AVAILABLE`; to have it only read them, keep `-c engineeringFableRetention=false` on this deploy and every later one: the switch is one of its properties) and Fable 5.2's Price List price (`FablePriceNotice` says what it read).

### `voicePersonas`

Default: on where Nova Sonic runs (us-east-1, us-west-2, eu-north-1 and ap-northeast-1), off in any other Region.

With it, a project's personas can be talked to by voice through Amazon Nova Sonic ([voice-personas.md](voice-personas.md)): one AgentCore Runtime in VocProcessingStack (`voc_persona_voice`, direct Node code from the CDK assets bucket, PUBLIC network mode, sessions end after 2 idle minutes and at 20; billed per session, no fixed cost: no ECR, VPC or NAT), its execution role (the one Nova Sonic model, the session's own `VOICE#` rows, the `VOICEUSE#` usage rows and a session's own scratch files, `scratch/voice/<session>/` or a workspace's `ws/<id>/scratch/voice/<session>/`, only, its writes tagged), statements on the projects API's existing role (`bedrock-agentcore:InvokeAgentRuntimeWithWebSocketStream` and `StopRuntimeSession` on that runtime, `scratch/voice/*` and `ws/<id>/scratch/voice/*`) and its `VOICE_PERSONAS` setting, and, on VocCoreStack's SPA headers, `microphone=(self)` and the AgentCore `wss://` host in `connect-src`. Off by default in any other Region, where `-c voicePersonas=true` fails the synth (Nova Sonic is in-Region only): an EU deployment in eu-central-1 or eu-west-1 has no voice. `-c voicePersonas=false` leaves all of it out; its companion settings (`voiceModelId`, `voiceMonthlyMinutes`, `voiceSessionMinutes`, `voiceMaxConcurrent`) are then refused.


## Quality Checks

The full gate is `npm run validate` (`scripts/validate.sh`): every check below plus ruff, vulture, pyright,
knip, jscpd, the i18n audit, the mock-coverage check, a gitleaks scan of the working tree and the code-audit
detectors ([Code audit → In the gate](code-audit.md#in-the-gate)), run in parallel
lanes with a per-step timing table at the end. CI runs it on every pull request. When and how to run it is in
[CONTRIBUTING.md](../CONTRIBUTING.md#quality-gates).

The narrower npm scripts are for iterating on one area:

```bash
# From project root
npm run lint         # frontend + stream ESLint, and ruff over lambda/ + plugins/ + scripts/ + templates/orchestration/images/
npm run typecheck    # frontend TypeScript only
npm run test         # frontend Vitest only

# Or run all at once
npm run check        # lint + typecheck:all + test + check:mock + check:i18n + build + test:cdk + test:stream + test:backend
```

### What Each Check Does

| Command | Covers |
|---------|--------|
| `npm run lint` | `lint:cdk` + `lint:frontend` + `lint:stream` + `lint:gates` (ESLint; `lint:gates` lints `eslint-rules/` itself) + `lint:python` (ruff over `lambda/`, `plugins/`, `scripts/` and `templates/orchestration/images/`) |
| `npm run typecheck` | Frontend only; use `typecheck:all` for frontend + CDK + stream |
| `npm run test` | Frontend Vitest only |
| `npm run check:mock` | Every `fetchApi` call site (and every raw `fetch` of the API base, `` fetch(`${getBaseUrl()}…`) ``) is listed in `frontend/mock-coverage.json` and its probes reach a real mock route |
| `npm run check:i18n` | The i18n audit (`frontend/scripts/i18n-check.mjs`, after its own regression tests): every key the source uses exists in English, and no locale has missing, extra or empty keys (untranslated values and unused keys only warn). It never writes files. The frontend's `i18n:validate` / `i18n:extract` run `i18next-cli extract`, which REWRITES the locale files (re-sorted, new keys empty), so they are an authoring tool, not a gate |
| `npm run test:cdk` | CDK Vitest (`voc-datalake`) |
| `npm run test:stream` | AI assistant stream Lambda Vitest |
| `npm run test:backend` | Python pytest via `.venv/bin/python` |
| `npm run check` | All of the above, chained with `&&`; it runs `npm run build` (the SPA) before `test:cdk`, whose synth needs `frontend/dist` |
| `npm run test:coverage` | Frontend tests with coverage report |

Two things to know about the gate:

- **`check` chains with `&&`, so the first failure hides every later step.** If
  `lint:python` fails you never find out whether the CDK or backend tests pass.
  When triaging, run the individual scripts rather than inferring from `check`.
- **`test:cdk` alone needs a built SPA.** The API stack deploys `frontend/dist`; without
  it the synth fails with `CannotFindAsset`. Run `npm run build` first (`check` does).

### Python Lambda Tests

Lambda handlers have their own test suite using pytest, run from the virtual environment of the
[Quick Start](#quick-start):

```bash
cd voc-datalake

# Run all Lambda tests (in parallel: pytest-xdist is in requirements-dev.txt)
.venv/bin/python -m pytest -n auto

# Run with coverage report
.venv/bin/python -m pytest --cov=lambda --cov-report=html:coverage_html

# Run specific handler tests
.venv/bin/python -m pytest lambda/processor/test/
.venv/bin/python -m pytest lambda/aggregator/test/
.venv/bin/python -m pytest lambda/api/test/
```

Test coverage reports are generated in `voc-datalake/coverage_html/`.

## Anthropic Model Access (First-Time Setup)

Two separate things stand between a new AWS account and Claude on Amazon Bedrock:

1. **Anthropic's use-case form**, required once per account (or once at the
   organization's management account). It states who you are, so you file it
   yourself. The deploy does **not** file it unless you pass your own details.
2. **A model agreement per model** (the EULA and Marketplace subscription). The
   deploy creates these for you in the app's region, once: on the first deploy that
   includes them. A later deploy retries a refused one only when asked (see below).

### File the use-case form in the Bedrock console (recommended)

Do this once, before or after the first deploy:

1. Open the Amazon Bedrock console in the region you deploy to.
2. Open **Model catalog** and choose any Anthropic model (for example Claude Sonnet).
3. Choose **Submit use case details**, fill in your company's details, and submit.

Access is granted shortly after a successful submission. The console route keeps
your company details out of CloudFormation entirely.

**Do you need it at all?** Per the Bedrock guide
([Request access to models](https://docs.aws.amazon.com/bedrock/latest/userguide/model-access.html)),
a submission made at the organization's management account is inherited by the
other accounts in the organization; it must be repeated in opt-in Regions. To check
an account, run
`aws bedrock get-foundation-model-availability --model-id <claude model id> --region <app region>`
and look at `authorizationStatus` / `agreementAvailability.status`.

### Model agreements: every deploy, in the app region, best effort

`VocCoreStack` carries the agreements (`BedrockModelAgreements` in
`lib/stacks/bedrock-access-stack.ts`, construct id `ImageModelAccess`): one custom
resource per allowlisted Claude model (`lib/utils/model-allowlist.ts`), created in
the app's region, plus one for the persona-avatar image model
(`stability.stable-image-core-v1:1`, in us-west-2 whatever the app region), and, while the
`web_reviews` plugin is enabled (any plugin whose manifest declares
`infrastructure.ingestor.webSearch`; never under `-c inferenceScope=eu`), one per OpenAI GPT model of the web search surface
(`lib/utils/web-search-models.ts`: `openai.gpt-5.6-luna`, `-terra`, `-sol`, `openai.gpt-5.5`,
`openai.gpt-5.4`, `WebSearchModelAgreement0`-`4`, in us-east-1 whatever the app region, where every web search
request goes), so nobody accepts their Marketplace offers by hand. Each runs `GetFoundationModelAvailability`, then
`ListFoundationModelAgreementOffers` + `CreateFoundationModelAgreement`; a model already
`AVAILABLE` is skipped. A model with no offer in its region is reported `NO_OFFERS`, best effort like the rest.

Why the deploy does this: Bedrock enables a serverless third-party model the first
time it is invoked, but only when the caller holds `aws-marketplace:Subscribe` /
`ViewSubscriptions`, and this platform's runtime Lambda roles do not hold them for
the Claude listings (the only API-stack Marketplace grant is scoped to the image
model, `lib/stacks/api-marketplace.ts`). Without the agreements, a new account's
first enrichment call would fail.

**Best effort.** Any failure (a Private Marketplace refusal, a model not offered in
the region, a missing use-case form, throttling, a dropped connection, even an
AccessDenied on the agreement role) is logged as a warning in the
`ModelAgreementLambda` log group and reported as `UNAVAILABLE`. It never fails or
rolls back the deploy. Each resource runs when it is created, and a later deploy
does not repeat it on its own. Administration → AI models shows which models answer
(each row's **Test** button, below).

**See a missing agreement.** Administration → AI models lists every Claude model the account
cannot call yet under **Model agreements** (a GPT model of the web search surface is checked with
its row's **Test**, which answers **No access** without its agreement), with what is missing (no agreement, no access, not
offered in the region), what to do, and a **Test** button. `GET /settings/model/capacity` reads
each model's live state with `GetFoundationModelAvailability` in the app region
(`lambda/shared/model_agreements.py`, cached 5 minutes, the same read as the image model's row),
so an agreement accepted later in the Bedrock console clears the notice without a redeploy.

**Retry a refused agreement.** After filing the use-case form in the console, or fixing
what refused it (a Private Marketplace rule, a missing permission), deploy once with a
new value of `-c modelAgreementRetry` (for example the date:
`npm run deploy:infra -- -c modelAgreementRetry=2026-11-01`). Every agreement then runs
again, best effort as before; the value only needs to differ from the last one used.
You can also accept a missing agreement in the Bedrock console, or invoke the model once
from the console playground.

### Submit the form from CDK instead (opt-in)

You can have the deploy file the form by passing your own `anthropicUseCase` block.
The committed `cdk.context.json` carries none. The block must be a
JSON object, so put it in a context file that you do not commit, or in the deploy
job of your pipeline; a plain `-c anthropicUseCase=…` arrives as a string and is
skipped with a warning.

```json
{
  "anthropicUseCase": {
    "companyName": "Example Air",
    "companyWebsite": "https://example.com",
    "intendedUsers": "0",
    "industryOption": "Technology",
    "useCases": "Analyzing customer feedback to identify product improvement opportunities, sentiment analysis, and generating insights from voice of customer data."
  }
}
```

| Field | Required | Description |
|-------|----------|-------------|
| `companyName` | Yes | Your company or organization name |
| `companyWebsite` | Yes | Your company website URL |
| `intendedUsers` | No (default `"0"`) | An index: `"0"` internal users, `"1"` external customers, `"2"` both |
| `industryOption` | No (default `Technology`) | One of `Technology`, `Healthcare`, `Financial Services`, `Retail`, `Manufacturing`, `Media & Entertainment`, `Education`, `Government`, `Other` |
| `useCases` | Yes | How you will use the models (at least 10 characters) |
| `otherIndustryOption` | No | Your industry when `industryOption` is `Other` |

The submission is made in us-east-1 by `VocWebSearchStack`, so a deployment with a
block always has that stack, even with `-c enableWebSearch=false`, and
`VocCoreStack` waits for it (the form goes in before the agreements are attempted).
An account that already has access rejects the call; that is treated as a
no-op. Permission and throttling errors on the submission still fail the deploy.

`skipUseCaseSubmission: true` (or `--context skipUseCaseSubmission=true`) keeps a
block from being submitted. With it, the block is still validated but nothing is
submitted and the block alone no longer creates `VocWebSearchStack`.

**The form values end up in the template.** The stack passes them to the
`PutUseCaseForModelAccess` custom resource as properties, so every field is a
literal in the synthesized `VocWebSearchStack` template (`cdk.out/`, and the
template CloudFormation stores), and `companyName` is also a stack output
(`CompanyName`). Treat them as public: don't commit them, or a `cdk.out/` built
with them, to a public repository, and drop the block once the submission has been
accepted.

How the switches combine:

| Context | Use-case submission | Model agreements | Stack in us-east-1 | Form values in a template |
|---|---|---|---|---|
| no `anthropicUseCase` (the committed default) | no: file it in the console | yes, in `VocCoreStack`, app region | only with web search on | none |
| no `anthropicUseCase`, `-c enableWebSearch=false` | no: file it in the console | yes, in `VocCoreStack`, app region | **none**: nothing is deployed to, or names, us-east-1 | none |
| `anthropicUseCase` + `skipUseCaseSubmission` | no | yes, in `VocCoreStack`, app region | only with web search on | none |
| `anthropicUseCase` | yes, in us-east-1 | yes, in `VocCoreStack`, app region (after the submission) | yes | every field |

## CDK Stacks

The platform consists of 4 core stacks plus 1 AI-enablement stack.

> **Keep to five stacks.** Some packaging targets for this sample, such as AWS Workshop Studio, accept at most
> five CloudFormation templates, and the app has exactly five. A sixth stack breaks that packaging, and the
> failure does not show at `cdk synth`. Fold new infrastructure into an existing stack. Nested stacks do not
> help here: they inherit the parent's region, and `VocWebSearchStack` must stay in us-east-1.
>
> **Upgrading from a release that had a separate `BedrockAccessStack`:** run `cdk deploy --all`, then delete
> the old stack with `cdk destroy BedrockAccessStack`. CDK does not remove a stack that was dropped from the
> app. Bedrock agreements persist per account, so nothing is lost.

| Stack | Description | Dependencies |
|-------|-------------|--------------|
| `VocCoreStack` | DynamoDB tables (incl. `voc-memory`, `voc-agents`), KMS, S3 buckets, Cognito, CloudFront, the CDN signing key pair and the design-tool tokens (SSM SecureStrings since 8.00.00; their two retired secrets one release, [Upgrading to 8.00.00](#upgrading-to-80000-secrets-to-ssm)), the Bedrock model agreements (every deploy, best effort) | `VocWebSearchStack` only with the opt-in WAF (`-c enableWaf=true`: the CloudFront web ACL's ARN, a cross-region reference outside us-east-1) or when an `anthropicUseCase` form is submitted (the form goes in before the agreements) |
| `VocIngestionStack` | Plugin Lambdas, EventBridge schedules, SQS, Secrets | Core |
| `VocProcessingStack` | Processor, Aggregator, Step Functions (research, `voc-agent-run`), category reprocess worker, memory workers (scanner, `voc-memory-extract` queue + extractor, retention), agent heartbeat / conductor / persona panel, Bedrock | Core, Ingestion |
| `VocApiStack` | API Gateway, domain-specific API Lambdas (incl. `voc-memory-api`, `voc-agents-api`), Webhooks | Core, Ingestion, Processing |
| `VocWebSearchStack` (AI enablement) | **Two independently switchable halves in one us-east-1 stack:** (a) the AgentCore Gateway for public web search, on by default, opt out with `enableWebSearch: false`; (b) the Anthropic use-case form submission, only when you pass your own `anthropicUseCase` block and `skipUseCaseSubmission` is not set. With the opt-in WAF (`-c enableWaf=true`) it also holds the CloudFront web ACL, which must live in us-east-1. The model agreements are in `VocCoreStack`, not here. The stack is not created when all three are off, and then nothing deploys to us-east-1. It always deploys to us-east-1 because the web-search connector exists only there. A deployment in another region must bootstrap us-east-1 once (`npm run cdk:bootstrap -- aws://unknown-account/us-east-1`) or set the opt-out flag | None |

### Deploy All Stacks

```bash
npm run deploy:infra    # Deploy all CDK stacks, then refresh the API stage
```

> **After the first deploy over a deployment not born on workspaces** (a stack of 7.09.05 or earlier, or one created
> with `-c workspacesNative=false`): run the retention windows' upgrade step once,
> `cd voc-datalake && .venv/bin/python scripts/retention/move_windows.py --apply` (a dry run without `--apply`; about 20
> minutes). Until it has run, the daily retention run fails by name and deletes nothing, uploads, form imports and plugin
> runs of sources that keep personal data are refused (their callers retry), and the retention windows cannot be edited.
> A new deployment (born on workspaces, the default) needs no step: VocCoreStack writes the row at its creation.
> Details: [The retention windows' move to the platform](#source-policies-and-the-retention-worker).

> **Upgrading an existing deployment from 7.09.05 or earlier (multi-workspace):** this release re-keys the feedback table's
> `gsi4-by-feedback-id` and `gsi5-by-channel` onto `gsi4pk` / `gsi5pk`. CloudFormation cannot change an index's key
> in one update, and items stored before carry neither attribute, so lookups by id and channel filters would miss
> them. Multi-workspace starts on a fresh deployment: do not deploy this onto an existing stack, or re-key in steps
> and backfill as [Multi-workspace → Upgrading](multi-workspace.md#upgrading) describes. The same section adds the
> review-date index (`gsi6-by-review-date`) in a deploy of its own. An existing deployment then runs
> `cd voc-datalake && .venv/bin/python scripts/retention/backfill_review_dates.py --apply` once (a dry run without
> `--apply`): until then review-date windows walk the processing days, as before
> ([data-lake-structure.md](data-lake-structure.md#feedback-table-indexes)). A new deployment's creation writes the
> backfill's mark itself (`Custom::ReviewIndexBorn`): it has nothing to backfill.

### Faster deploys: skip what did not change

Two ways a deploy avoids redoing work:

- **Layer builds skip unchanged layers.** `npm run build:layers` writes a stamp
  (`lambda/layers/<layer>/.build-stamp`, gitignored) holding a SHA-256 of the
  layer's `requirements*.txt`, the install recipe, the build image and the
  platform. When the hash matches and the layer's `python/` dir exists, the layer
  is skipped with one log line. A missing or unreadable stamp rebuilds it, and so
  does a stamp older than 7 days (`LAYER_STAMP_MAX_AGE_DAYS=<days>` changes the
  limit): a requirement without an exact pin (`>=`) is re-resolved at least once a
  week instead of keeping the version of the first build.
  `FORCE_LAYER_BUILD=1 npm run build:layers` (or `build-layers.sh --force`)
  rebuilds every layer; do that after pulling a new build image, because the
  `:latest` tag can move without the hash changing.
- **Deploy only the stacks that changed (opt-in).**
  `CDK_DEPLOY_CHANGED=1 npm run deploy:infra -- -c inferenceScope=eu`
  runs `cdk diff --all` once (with the `-c`/`--context` and `--profile`
  arguments), then `cdk deploy --exclusively <changed stacks>`; CDK orders them
  by dependency. The stage refresh (next section) then ALWAYS runs, also when
  VocApiStack had no differences or no stack differs (nothing is deployed then):
  an earlier deploy whose refresh never ran would otherwise keep removed routes
  live until VocApiStack next changes. When `cdk diff` fails
  or its output cannot be read with certainty (`scripts/cdk-changed-stacks.mjs`
  cross-checks the per-stack results against the diff's own "Number of stacks
  with differences"), the script falls back to the full deploy and the refresh.
  Use it for whole-app deploys only: `--all` is replaced by the changed list, so
  do not name stacks in the arguments. `cdk diff` reads the deployed templates,
  so it needs the same read access as `cdk deploy`. The default (no variable)
  is the full deploy.

### Refresh the API stage after every deploy (removed routes)

Every deploy command (`npm run deploy:infra` at the root, `npm run deploy` and
`npm run deploy:api` in `voc-datalake/`) runs `voc-datalake/scripts/cdk-deploy.sh`:
`cdk deploy <args>` and then `scripts/refresh-api-stage.sh`, which creates a fresh
deployment of the `v1` stage. Arguments pass through
(`npm run deploy:infra -- -c protectData=false`).

Why: when a route is removed from `lib/stacks/api-routes.ts`, CloudFormation
creates the new `AWS::ApiGateway::Deployment` (a snapshot of the API) during the
update phase but deletes the removed methods only in the **cleanup** phase,
afterwards. The snapshot still holds them, so without the refresh the stage keeps
serving the removed routes, typically answering 500.
Nothing inside the stack can run after its own cleanup phase, so the refresh is a
deploy step. It is idempotent, keeps the stage's settings, and makes one write
(`apigateway create-deployment`).

**If you run `cdk deploy` directly**, or deploy the synthesized templates with
CloudFormation, run the refresh yourself once the stack update is complete:

```bash
bash voc-datalake/scripts/refresh-api-stage.sh                           # default deployment
API_STACK=b-VocApiStack bash voc-datalake/scripts/refresh-api-stage.sh   # -c deploymentPrefix=b
```

The post-deploy ops check in the end-to-end suite (`voc-datalake/frontend/e2e/tests/ops-postdeploy.spec.ts`, run
with `E2E_OPS=1` and `E2E_API=<api url>`) fails when the stage serves a method the API definition no longer has.

### Deploy Individual Stacks

```bash
cd voc-datalake

# Deploy specific stack (npx uses the CDK CLI pinned in voc-datalake/package.json)
npx cdk deploy VocCoreStack
npx cdk deploy VocIngestionStack
npx cdk deploy VocProcessingStack
npm run deploy:api            # VocApiStack + the stage refresh (or: npx cdk deploy VocApiStack && bash scripts/refresh-api-stage.sh)

# Deploy multiple stacks
npx cdk deploy VocCoreStack VocIngestionStack

# Deploy with auto-approve (no confirmation prompts), then refresh the stage
npx cdk deploy --all --require-approval never && bash scripts/refresh-api-stage.sh
```

A clean `cdk synth`/`cdk deploy` prints **zero warnings**. Treat a new warning as something to investigate.

**The review registries' backfill (required when upgrading from 7.09.05 or earlier).** The deployment's erasure
by email finds the deployment's projects, review links and commented series only through registries that the
projects API keeps. Every run of the retention worker that names no workspace starts with
its `registries` phase: the backfill's marker (`voc-datalake/scripts/projects/backfill_review_registries.py`), then a
check that `PROJECT_IDS` lists every live project on `gsi1-by-type`. Without both:

- an erasure by email of the deployment fails by name before it deletes anything (`ReviewRegistriesNotBackfilled`;
  its job row asks the admin to have the deployment's operator run the backfill with `--apply`, then to run the
  erasure again);
- every other run (the daily retention window, an erasure by author, source or id) deletes as usual and owes its
  lineage marks (its row says `lineage_owed: true`; one row in voc-aggregates, `JOB#retention` / `LINEAGE_OWED`,
  holds the sources owed), which the first run after the backfill makes on its own; a run that fails after it deleted
  owes them too, and a run whose owed row could not be written (more than 1,000 sources, or the row kept changing, or
  an AWS error) still says `lineage_owed: true`, with a reason saying no later run makes them and that its audit row
  lists its sources. Since 8.00.00 it also queues a retry of that write (`lineage_owe_retry_queued` on its rows;
  `lambda/jobs/retention/lineage_reowe.py`: up to six tries, the wait doubling from 2 seconds to at most a minute):
  once the owed row holds its sources, an erasure job's row gives the owe's own reason, and the first run with
  complete registries makes the marks, each naming the run that owed it (`erased_evidence.owed_by`); when every try
  fails, the `RetentionLineageOwed` metric says `reowe_failed`;
- either way the run prints the `RetentionRunFailed` or `RetentionLineageOwed` metric, which alerting's
  `retention-runs` alarm watches (Settings, Logs, Alerts).

Administration's erasure panels ([multi-workspace.md](multi-workspace.md)) show owed lineage: while the
registries are not complete (or the owe could not be recorded) the job's badge reads **Completed: needs the operator**
(so does every completed job that owes lineage: the worker writes `failed_before_marks` only on a failed run), else
**Completed: lineage owed** (a failed job keeps **Failed**), and its follow-up list says why, in the admin's
language, from the rows' `lineage_owed_reason` code (with the operator's command). A later run that replayed the
marks says so, and an older job's owed lineage then reads as made by that later run, only when its code is not `owe_failed` and the later run is a completed one of the same scope started
after it ended. Since 8.00.00 the API decides it (`GET /settings/erasure`, each job's `report`,
`lambda/shared/erasure_outcome.py`) over the page and up to 50 jobs either side of it, and also from the deployment's
owed lineage row (`JOB#retention` / `LINEAGE_OWED`): a deployment job the row no longer lists had its marks made, a
daily retention window's replay included, which writes no erasure job (while the row keeps every run it lists; past
its 50 it says `runs_more` and proves nothing). The answer's `lineage` says what the row owes now. Owed lineage also
shows in
the `retention-runs` alarm (when alerting is on), the job row (`GET /settings/erasure`) and the `AUDIT#retention`
rows in voc-aggregates.

A workspace's own erasure is not affected. When the marker exists: once an applied backfill wrote it (after every
writer ran a release later than 7.09.05 and drained), or once a new deployment's first deploy found no project and
wrote it (the marker's seed, `lib/stacks/review-registries-marker.ts`); and only until something deletes it: a full
deploy that adds the marker's reset (in VocCoreStack: an upgrade from 7.09.05 or earlier, a full rollback to 7.09.05 or
earlier, and a new deployment's, which the seed follows) or the backfill's `--unmark`. The backfill's dry run says, on its last line, whether the
marker is there and complete, incomplete or absent. So:

- **Upgrading from 7.09.05 or earlier:** deploy, wait for the drain the script names (the longer of the
  projects API's and its assist twin's timeouts plus 5 minutes after their last update), then run the backfill with
  `--apply`, even if the dry run says the marker is there: a deployment with no live project gets the seed's marker,
  and the backfill still has to list the threads of projects deleted before the upgrade (a deleted project is off the
  index, so the seed cannot see them).
- **A new deployment:** nothing to do. Its first deploy finds no project on `gsi1-by-type` and writes a complete
  marker (each count 0), so an erasure by email works from the start; the dry run says the marker is there and
  complete.

```bash
cd voc-datalake
.venv/bin/python scripts/projects/backfill_review_registries.py            # dry run: says whether the marker is there
.venv/bin/python scripts/projects/backfill_review_registries.py --apply    # lists, then writes the marker
```

**After upgrading from 7.09.05 or earlier, check the new reads on the live site.** Start an erasure by email of an address nobody has
(Administration, Privacy & access, Source policies, the erasure panel) and confirm its job row reads `completed` with
`review_registries: complete`: that run read the marker, the project index and the registry under the worker's new
grants. A row that reads `failed (AccessDeniedException)` means the walks' policy did not deploy: deploy
VocProcessingStack again.

When upgrading from 7.09.05 or earlier, deploy while no erasure of the deployment and no retention window is running (the
window starts at 04:15 UTC): a run handed over from before the upgrade reads the marker alone at its next invocation, without the gap check.

A live project on `gsi1-by-type` that `PROJECT_IDS` does not list makes the result `incomplete`: an erasure by email
fails by name (`ReviewRegistriesIncomplete`) and every other run owes; run the backfill with `--unmark`, then
`--apply`, then the erasure again (a verification fixture's project, `proj_vf_` and 24 hex, is not a gap). The check
cannot see an unlisted review link, an unlisted comment series or an unlisted deleted project (none is on the index).
This stays by design (8.00.00, G109): the registries are the source of truth, since every writer later than 7.09.05
lists what it creates in its registry, so only a legacy writer (7.09.05 or earlier, or a VocApiStack-only rollback to
one) can leave an unlisted row; the marker check and the backfill close that gap, and the rules below still hold. The marker is read again at each invocation's start, so an `--unmark` during a run is
seen.

**The switch's upgrade check.** Before the deployment's projects may move into a workspace, this check must pass:
it is the first step of the migration into `default`, which runs it as a dry run
([multi-workspace.md](multi-workspace.md#the-migration-into-default-3h-m0-to-m4)), and the operator can run it with
their own credentials, as they run the backfill.
It reads the backfill's marker, the switch row, the API stack's writers of
links, threads and projects (as the backfill reads them), then walks every live project on `gsi1-by-type` and looks
each up in `PROJECT_IDS`, to the end (at most 100,000 steps of 100 projects), then reads the writers again. A dry run
by default; `--apply` writes the switch row (voc-projects `PROJECTS_SWITCH` / `MIGRATION#projects-switch`) when the
check passes, conditioned on the marker being the one it read. The row records when, the oldest writer's release, the
projects looked up and the steps, the marker it was checked against (`marker_at`), the check's version (`check`) and
who applied it (`applied_by`: for an assumed role its account and role, the session name and any role path dropped,
since a session name may be a person's address; for a federated user its account only, the caller-chosen name
dropped; for an IAM user its account only, its name dropped: no recorded form keeps a person's name, since no
erasure reaches the row). A rerun for the same
marker, dry or applied, answers `already_switched` and changes nothing.

What a passed check proves, at that moment and nothing more:

- the backfill's marker was complete;
- every live deployment project on `gsi1-by-type` was listed in the project registry; a malformed project id was
  counted and skipped, and the persona library and the verification fixtures' projects were skipped;
- every writer in the API stack (the projects API and its assist twin) ran a release later than 7.09.05, settled and drained, both
  before and after the walk.

What it does not cover: a workspace's projects; a writer outside the API stack; a review link or comment series that
an older writer left unlisted (no index names them: only the backfill's `--unmark` and a new `--apply` cover those);
a project bundle imported after the check; and anything after the switch, which is never re-checked.

Every refusal writes nothing and says what to do next:

- `not_backfilled`: no complete marker (reported before any other reason). Run the backfill with `--apply`, then
  the check again.
- `switch_row_malformed`: a switch row is there but does not say it all. Delete it, then run the check again.
- `writers_not_ready`: not exactly one projects API and one assist twin, or one runs 7.09.05 or earlier, its
  last update is not `Successful`, it was updated less than its drain ago, or a writer changed during the walk (a
  deploy). Deploy or wait, then run it again.
- `incomplete`: a live project is missing from the project registry. Run the backfill's `--unmark`, then its
  `--apply`, then the check again.
- `too_many_steps`: more than 10 million live projects; the switch is refused rather than made unchecked.
- `marker_changed`: the marker changed between the read and the write (a backfill, an `--unmark` or a reset). Run
  the check again.
- `switch_row_changed`: the stale row it was replacing was removed meanwhile. Run the check again.

A check that loses a race to another writer reads the row it left: `already_switched` when it is current,
`switch_row_changed` when there is none, `switch_row_malformed` otherwise.

Exit status: 0 passed (or already switched), 1 refused, 2 any AWS error (a permission, a throttle, an expired
session), an unreadable registry, a writer configuration it cannot read, or a stack that names no table, printed with
its code. After an error during the write, run the check again: it answers `already_switched` if the write landed. Your credentials need, on voc-projects, GetItem, Query and BatchGetItem, plus PutItem and
ConditionCheckItem with `--apply`; `cloudformation:ListStackResources` and `lambda:GetFunctionConfiguration` for the
writers, `cloudformation:DescribeStacks` when the table is not named, and `sts:GetCallerIdentity`.

```bash
cd voc-datalake
.venv/bin/python scripts/projects/switch_projects.py            # dry run: the check, nothing written
.venv/bin/python scripts/projects/switch_projects.py --apply    # the check, then the switch row
```

The switch is on only while its row names the backfill's current, complete marker (`marker_at` equal to the
marker's `completed_at`). So the backfill's `--unmark`, the marker's reset on a full rollback to 7.09.05 or earlier, a restore
that brings back no marker or another one, and a re-backfill all switch the projects off, and they stay off until
this check runs again: a new marker is never the one the row names (a restore to after the switch brings the row and
its marker back together, and stays switched on). The backfill says so after an `--unmark` or an `--apply` when a
switch row exists. A rerun then replaces the stale row (its put conditioned on the old row's `marker_at`, so a row
another check wrote meanwhile stays), and prints the earlier row's `switched_at`, `release` and `applied_by` first:
the replaced row is not kept.

**Rolling back one stack to 7.09.05 or earlier, or importing a bundle from an older checkout (the review registries' marker).**
A writer of 7.09.05 or earlier keeps none of the registries. Rolling the whole release back (every stack from the older
checkout) deletes the marker by itself (VocCoreStack's reset), but deploying an older VocApiStack alone does not, nor
does a project bundle imported from an older checkout (the reset stays in VocCoreStack: VocApiStack is at its
resource gate): before either, run
`.venv/bin/python scripts/projects/backfill_review_registries.py --unmark` from `voc-datalake/`, so the erasures by
email fail by name, and the other runs owe, rather than trust the registries (the `--unmark` also
switches the projects off, if they had switched); then run the backfill again: after the
next upgrade, for a rollback; right after the import, for an import (docs/project-export.md). Without it an erasure
trusts registries that miss what the older writer made meanwhile: an imported project whole, with its links' and
series' threads (the registries check catches a live project the older writer made, never its review links, its
series or a deleted one).

### Two Deployments in One Account and Region

Every physical name is `{base}-{account}-{region}`, which keeps two AWS accounts
apart but **not** two deployments inside one account and region: those resolve
to identical names, so a second deploy would update the first deployment's
stacks. `-c deploymentPrefix=<prefix>` supplies the missing dimension, so a
staging copy can sit beside a demo copy in one account:

```bash
# the original deployment: unchanged, no flag, nothing to migrate
npm run deploy:infra

# a second, fully independent copy (API_STACK points the stage refresh at its API)
API_STACK=b-VocApiStack npm run deploy:infra -- -c deploymentPrefix=b
```

The prefix reaches stack names (`b-VocCoreStack`), every physical resource name
(`b-voc-feedback-<account>-<region>`), all CloudFormation exports, and the IAM
wildcards that would otherwise let one copy invoke the other's ingestors. Pass
the same flag on **every** command for that deployment: `cdk deploy`,
`cdk diff`, `cdk destroy`.

The two frontend shell scripts cannot see CDK context, so they take the stack
names as environment variables instead. **Both** need them. Forgetting them
on `deploy:frontend` is the costly mistake: the script then resolves the *unprefixed*
deployment's bucket and CloudFront distribution and syncs this build over that
site without any error.

```bash
# frontend of the prefixed deployment (build + S3 sync + invalidation),
# from the repository root
CORE_STACK=b-VocCoreStack API_STACK=b-VocApiStack npm run deploy:frontend

# local .env pointed at the prefixed deployment, from voc-datalake/frontend/
cd voc-datalake/frontend
CORE_STACK=b-VocCoreStack API_STACK=b-VocApiStack bash scripts/update-env.sh
```

There is no limit of two: the prefix is a namespace, so any number of copies can
coexist. Copies with different prefixes share no stack name, physical resource name,
export name or IAM policy ARN. What they do share is listed under
"Known limitations" below.

Three things to know before using it:

- **The prefix must start with a lowercase letter.** It reaches CloudFormation
  *stack* names, which must match `/^[A-Za-z][A-Za-z0-9-]*$/`, so a leading digit
  is rejected at synth. Combined with the one-character budget below, that makes 26
  usable prefixes on the committed defaults, plus the unprefixed deployment.
- **It is opt-in, and it must stay that way for an existing deployment.**
  Renaming a DynamoDB table, S3 bucket or Cognito user pool is a
  CloudFormation *replacement*, not a rename: adding the flag to a deployment
  that was created without it would leave the old data behind in orphaned
  resources. For that reason `cdk.context.json` has no `deploymentPrefix`;
  it is a per-deployment CLI flag. With no flag the synthesized templates are
  the same as without the feature (`lib/app-baseline.test.ts` checks this).
- **On the committed defaults the prefix has to be ONE character.** That is why
  the example above is `b` and not `stg`. Lambda function, IAM role and
  EventBridge rule names cap at 64 characters, and with the `pluginStatus` in
  `cdk.context.json` the longest name the app generates
  (`voc-ingest-app_reviews_android-schedule` plus `-<account>-<region>`) already
  uses 62 of them in `us-east-1`. So `-c deploymentPrefix=stg` does not
  synthesize until you widen the budget by disabling a plugin with a long id.
  A longer region name costs more still. Synth fails immediately, naming the
  offending resource and the remaining budget:

  ```
  [staging-VocIngestionStack] deploymentPrefix "staging" makes
  "staging-voc-ingest-app_reviews_android-schedule-<account>-<region>" 70
  characters, over the 64-character limit for Lambda function, IAM role and
  EventBridge rule names. Use a prefix of at most 1 character, or shorten the
  resource name (e.g. disable the plugin that owns it).
  ```

  Disabling unused plugins in `pluginStatus` widens the budget: each character
  removed from the longest plugin id buys one for the prefix. S3 bucket names
  and the Cognito hosted-UI domain prefix are checked against **63** characters
  rather than 64, since both must be a single DNS label.

#### Known limitations of a prefixed deployment

Neither is a resource collision, and nothing shared can cause data loss,
but both are worth knowing before running several copies:

- **CloudWatch metric names are shared; the series are not.** The Lambdas publish EMF metrics to a
  fixed namespace (`Metrics(namespace="VoC")` in `lambda/shared/logging.py`)
  with a `service` dimension from `POWERTOOLS_SERVICE_NAME`, the same literal in every deployment
  (`voc-metrics-api`, `voc-processor`, …). Since 8.00.00 every Python function's Powertools metric, and every
  count an alarm reads, also carries a `Deployment` dimension: the deployment's aggregates table name
  (`lambda/shared/model_pick.py` `deployment_of`; a function that names no aggregates table tells the same name by
  its own, `[<prefix>-]<service>-<account>-<region>`, which `lib/stacks/dlq-alarms-deployment.test.ts` holds). Each copy's alarms read its own `Deployment` only, so
  two copies in one account and region never fire each other's (before 8.00.00 they did). A dashboard should
  filter on `Deployment` too. **Logs are not affected**: log group names carry the prefix, so each deployment's
  logs stay separate.
- **API Gateway authorizer names are shared** (`voc-cognito-authorizer`, `voc-board-authorizer`,
  `voc-mcp-token-authorizer`). Those names only have to be unique
  inside their own RestApi, and each deployment has its own, so prefixing them
  would add churn without preventing a collision.

### Verification fixture provider (opt-in, never on production)

`.abca/fixture-manifest.json` at the repository root is this repo's contract with
[ABCA](https://github.com/aws-samples/sample-autonomous-cloud-coding-agents), an
autonomous coding-agent harness that deploys a pull request to a throwaway slot
and verifies it. The manifest is **declaration only**: it states which fixture
capability the repo offers, the shape of the records, and a protocol version. It
carries no ARN, IAM, secret, table name or write recipe, so a commit cannot grant
itself privileged access by editing it.

The half that *has* authority is a private Lambda, `voc-fixture-provider`
(`lambda/api/verification_fixture_provider.py`), which seeds and removes a
deterministic prioritization baseline. It can **write and delete rows in the live
Projects and Aggregates tables**, so it is created only when *both* of these hold:

```bash
API_STACK=b-VocApiStack npm run deploy:infra -- -c deploymentPrefix=b -c enableVerificationFixtureProvider=true
```

- `deploymentPrefix`: a throwaway side-by-side copy, never the primary deployment.
- `enableVerificationFixtureProvider`: explicit intent. Accepts only `true` or
  `"true"`; `TRUE`, `1`, `yes` and anything else mean off.

**Never set `enableVerificationFixtureProvider` on a production deployment.** The
prefix alone is not a safeguard: a production copy can also be prefixed, which is
why the flag exists as a second, independent condition. Omit it and the function,
its role, its table and KMS grants, its log group and its ARN output do not exist
at all (`lib/app-baseline.test.ts` checks that a default synth is unchanged).

The provider has no API Gateway route, Function URL, Cognito authorizer, frontend
configuration or model access; it is reachable only by direct
`lambda:InvokeFunction`. By default that is governed by identity policies alone,
which for a same-account caller means any principal holding that permission on the
ARN. To pin it to exactly one caller, pass its role ARN and a resource-based
policy is attached:

```bash
API_STACK=b-VocApiStack npm run deploy:infra -- -c deploymentPrefix=b -c enableVerificationFixtureProvider=true \
  -c verificationFixtureInvokerArn=arn:aws:iam::111122223333:role/my-verification-role
```

The value must be an IAM role or user ARN; anything else fails at synth rather
than deploying a policy that grants nobody. Fixture rows are indexed like ordinary projects
on purpose, so the fixture exercises the real read paths, and they are excluded
from the project list *and* from the one read that enumerates the prioritization
partition, by the `verification_fixture_id` marker (`is_verification_fixture` in
`lambda/shared/project_writes.py`). Every other access to that partition is by
exact key (voting sessions and ballot writes name a single row), so those are
unaffected.

Cleanup is an explicit teardown call, and TTL its backstop: the provider stamps a
`ttl` attribute on every record. Aggregates expires on it, so the prioritization
row goes on its own; Projects does only with its TTL on (`enableProjectsTtl`, above: a new deployment's by default),
and without it an abandoned fixture's project and document rows need the
teardown. `lib/stacks/core-stack.test.ts` pins Aggregates' TTL, and Projects' off
when built off and on with the flag; `lib/app-projects-ttl.test.ts` pins bin/'s default.

### Stack Deployment Order

Due to dependencies, stacks should be deployed in this order:

1. `VocWebSearchStack` (no dependencies, but it must come **before** Processing
   and Api, which import its gateway exports when web search is enabled)
2. `VocCoreStack` (no dependencies)
3. `VocIngestionStack`
4. `VocProcessingStack`
5. `VocApiStack`

The `cdk deploy --all` command handles this automatically.

### EU deployment (`-c inferenceScope=eu`)

`-c inferenceScope=eu` keeps Bedrock inference in the EU. Bedrock calls use `eu.` inference
profiles, and IAM grants only those profiles. Web search is never deployed; an explicit
`enableWebSearch=true` fails the synth. Persona avatars are disabled. The default is
`global`. Model availability, region choice and the PII language limits are covered in
[eu-deployment.md](eu-deployment.md).

### Source policies and the retention worker

`voc-retention` (VocProcessingStack) runs daily at 04:15 UTC. It deletes data only for
sources that have a retention window (`retention_days`, in the platform's row below), and for erasure
requests an admin starts. It is the only role with a delete permission on customer data. Sources without a window
are kept forever. See
[source-policies.md](source-policies.md) and [dimensions.md](dimensions.md).

**Radar's person fields.** An erasure by email takes the person off Radar's settings
`updated_by` and latest scan `requested_by` in every scope
([source-policies.md](source-policies.md#retention-and-erasure)). The worker's role gains one managed policy,
`RetentionPeopleFieldsPolicy`, with two grants on voc-radar, both pinned by `dynamodb:LeadingKeys` to `SETTINGS#radar`,
`RADARSCAN` and one workspace id's `WS#ws_<26 ?>#SETTINGS#radar` and `WS#ws_<26 ?>#RADARSCAN`:
- `dynamodb:GetItem` of those rows;
- `dynamodb:UpdateItem` touching `pk`, `sk`, `updated_by` and `requested_by` only, asking for no returned values: it
  cannot rewrite a brand list, the scan settings or a scan's outcome.

When upgrading from 7.09.05 or earlier, run again every erasure by email that finished, or was under way, before the upgrade.

**The agents' and workflows' person fields.** The worker is handed voc-agents
(`AGENTS_TABLE`) in every build, and `RetentionPeopleFieldsPolicy` gains:
- `dynamodb:Query` of voc-agents' listing index (`gsi1-by-agents-listing`), its `AGENTS` and `WORKFLOWS` partitions and
  one workspace id's, for the ids and the index's keys only;
- `dynamodb:Query` of `AGENT#*` and `WORKFLOW#*` (and their `WS#ws_<26 ?>#…` forms), for the keys, the people
  fields and a run's `decision` only, `SPECIFIC_ATTRIBUTES` required (billed, as every Query, on each row's whole
  size);
- `dynamodb:UpdateItem` there touching those fields only, asking for no returned values. IAM cannot hold it to the
  erased person's fields; the code's conditioned writes do (TENETS.md's tenet 6 gap row).

When upgrading from 7.09.05 or earlier, the rerun above covers these fields too.

**The prioritization ballots.** An erasure by email deletes the person's prioritization ballots
([source-policies.md](source-policies.md#retention-and-erasure)), which gives the worker's role two grants:
- `cognito-idp:AdminGetUser` on the user pool, in its `RetentionReadsPolicy`, in every build: an erasure by email resolves its
  address to the person's account, one account by the address, at most two calls (as typed, then lower-cased), never a listing. IAM cannot hold it to the erased address; the code
  asks only for that one. Its environment gains `USER_POOL_ID`.
- `dynamodb:DeleteItem` in voc-aggregates' `PRIORITIZATION_BALLOTS` and `WS#ws_<26 ?>#PRIORITIZATION_BALLOTS`
  partitions (8.00.00: the ballots' own, which hold ballots only; IAM cannot pin the sort key, so it reaches every
  ballot of a board and the code deletes the erased person's only) and, in 8.00.00 only, in the boards' own
  `PRIORITIZATION` and `WS#ws_<26 ?>#PRIORITIZATION` for the ballots not moved yet ([Move the prioritization
  ballots](#move-the-prioritization-ballots-800)), a delete that reaches every row of a board in IAM; the release after
  8.00.00 drops it.

**The default PII policy.** A source without a profile gets its scope's default PII policy
([source-policies.md → Sources without a profile](source-policies.md#sources-without-a-profile)). A **new
deployment** redacts by default: on its first deploy only, VocCoreStack's seed (`Custom::SourcePolicyDefaultSeed`,
`lib/stacks/source-policy-default-seed.ts`, Lambda `voc-source-policy-seed`) puts the deployment's source profiles row
(`SETTINGS#sources` / `config` in voc-aggregates: no profiles, `default_pii: redact`, `updated_by: deployment` and
the release, and `default_pii_set` naming the deployment), conditional on no row being there. It writes only while
VocCoreStack is `CREATE_IN_PROGRESS`: an upgrade (`UPDATE_IN_PROGRESS`) writes nothing, and Update and Delete do
nothing. (It also leaves alone a table older than the stack: a create that adopts a retained table of the same
name, `cdk deploy --import-existing-resources`, runs `CREATE_IN_PROGRESS` over it.) If it cannot read
its stack or the table, the first deploy fails rather than leave a new deployment keeping personal data. An
**existing deployment** keeps `allow` for its sources without a profile until an admin switches it (Administration →
Privacy & access → Source policies → Sources without a profile → Redact → Save); new profiles start at Redact on
every deployment. Redacting calls Amazon Comprehend once per text field of an item, pay per use (about $5 per 10,000 reviews of 500
characters at the rate published when this was written: the cost note in source-policies.md).

**The retention windows' move to the platform.** A source's window and its legal
basis live in one platform row, `PLATFORM#retention` / `config` in voc-aggregates
(`lambda/shared/retention_defaults.py`), which every scope's items take: the deployment's and every workspace's.
Until that row exists no reader reads "no row" as "no window": the daily run fails (`RetentionWindowsNotMoved`, the
`RetentionRunFailed` alarm), an upload, a form import or a plugin run of a source that allows personal data answers
503 and is retried (its archive mode depends on the window), the raw-copy writers keep no raw copy, and
Administration → Source policies shows the windows as unavailable (the profiles stay editable). So, right after upgrading
an existing stack from 7.09.05 or earlier, the operator runs the upgrade step with their own credentials, a dry run first:

```bash
cd voc-datalake
.venv/bin/python scripts/retention/move_windows.py                    # dry run: says what it would do
.venv/bin/python scripts/retention/move_windows.py --apply            # about 20 minutes
```

In order, and refusing any other order: it checks that every function reading voc-aggregates runs a release later than 7.09.05
with its last update applied (`code_not_live` otherwise); writes the platform row from the deployment's current
windows and bases (only if absent); waits the longest function timeout plus the profiles' cache (15 + 5 minutes,
counted from the row's write or the newest function's update), so no invocation of the older code, which reads the
windows from `SETTINGS#sources`, is still running; checks again (a deploy or a changed window during the wait refuses:
run it again, it rewrites the row and waits again); then strips `retention_days` and `retention_legal_basis` from
`SETTINGS#sources` and marks the row `stripped`, in one transaction. It is idempotent (a second run resumes or answers
`already_moved`) and never deletes a row. Until it has finished, a change of a window is refused (503, "the
retention windows are moving"); a save of the source profiles still works and keeps each stored window for the older
code. Exit status: 0 done or a dry run that could go ahead, 1 refused, 2 an AWS error. Its permissions: GetItem,
PutItem, UpdateItem (TransactWriteItems) on voc-aggregates, `lambda:ListFunctions`, `lambda:GetFunctionConfiguration`,
`sts:GetCallerIdentity`, and `cloudformation:DescribeStacks` when the table is not named. A deployment born on
workspaces (a new one, by default) needs no step: VocCoreStack's
`Custom::RetentionDefaultsBorn` (`lib/stacks/retention-defaults-seed.ts`, Lambda `voc-retention-defaults-seed`)
writes the row at the stack's creation, `stripped` with no window, when no source profile holds one. It writes
nothing on an update, over a row already there, over a table older than the stack (`cdk deploy
--import-existing-resources`) or when a profile holds a window, and logs why: those run the step, as does a new
stack created with `-c workspacesNative=false`.

### Invitation email

When an admin adds a user (Administration → Users), or a workspace admin adds a new email to a workspace
(Members), Cognito emails an invitation with a temporary password. The app pool's custom-message trigger
(`lambda/auth/user_messages.py`) writes it so that someone who has never heard of "VoC" can tell it is genuine:

- **Who and where:** the inviting admin's name (from their sign-in token; their email address is never
  sent) and the workspace: "the *Acme* VoC Analytics workspace running on AWS" once Administration → Brand
  has a name. An invitation into a workspace names that workspace's own brand (Workspace settings → Brand), or
  its name when it set none, never the deployment's brand (TENETS.md D8).
- **Look:** the accent colour of Company → Design system (the `primary`, `brand` or `accent` hex colour
  token, as prototypes use it) on the header, and on the link and the password when it is readable on
  the light body (WCAG AA, otherwise near-black), with header text that stays readable on a light colour;
  the app's indigo without one. Inside a workspace, its own design system. The uploaded logo sits in the
  header on a white plate. It is a CloudFront-signed link valid as long as the temporary password (7 days):
  Cognito caps the message at 20,000 characters, too small for an inline image. The logo paths
  (`/company-context/design/logo_<id>.<ext>`, and `/ws/<workspace>/company-context/design/logo_<id>.<ext>` for a
  workspace's) refuse a request without a valid signature, like `/avatars/*`, so anyone holding the email can
  see the logo until the link expires, and nothing else. Mail clients may hold back images from an external
  sender until the reader allows them.
- **What it is:** one sentence on what VoC Analytics does.
- **What to do:** the sign-in link, the temporary password, how long it works (7 days, the pool's policy),
  and whom to ask if the invitation was unexpected: "your VoC Analytics administrator", or, on a workshop
  deployment (`-c workshop=true`) with no brand set, the workshop organizer.

The trigger reads only the brand and design-system rows of the invitation's scope (the deployment's, or one
workspace's, for the attributes it shows) and the CDN signing key's SSM parameter. The sender stays Cognito's
`no-reply@verificationemail.com` (at most 50 emails a day per account). Recipients' mail systems usually still
mark it external. The invitation carries a "Support reference", the user's internal id: Cognito only sends a
custom invitation that contains it, and otherwise falls back to the plain template in `lib/stacks/core-auth.ts`.

<a id="participant-email-and-the-feature-request-board--c-emailfrom"></a>

### Participant email and feedback boards (`-c emailFrom`)

Participants (people, lists, project links) and feedback boards always
deploy: two tables in VocCoreStack (`voc-participants`, `voc-feature-requests`; KMS, PITR,
`-c protectData` like every data table) and one API Lambda, `voc-engagement-api`
(`/participants/*`, `/feature-requests/*`, the public `POST /unsubscribe`, with its own stage throttle in
`voc-datalake/lib/stacks/api-gateway.ts`).
Without the flag below nobody can be emailed (`POST /participants/asks` answers 409
`email_not_configured`, `config.json` ships `features.email: false`).

**The board pool exists on every deployment.** `voc-board-user-pool` (VocCoreStack) and
its authorizer (VocApiStack, on `/feature-requests/*` and the document review links' `/review/*`)
are created with or without the flag; `config.json` always carries
`board: {userPoolId, clientId, signIn, selfSignUp}` and the stack outputs `BoardUserPoolId`,
`BoardUserPoolClientId`, `BoardSignInMode` and `BoardSelfSignUp`. Without `-c emailFrom` the pool sends its codes with
Cognito's own sender (`no-reply@verificationemail.com`, **50 emails a day per AWS account**, may
land in spam): a new person confirms the sign-up with the emailed code, a returning one gets a
password-reset code and the SPA sets a random password it never keeps (`signIn: code`, account
recovery by email). With the flag it sends through SES with Email OTP (`signIn: email_otp`); an
existing `-c emailFrom` pool is updated in place, never replaced. Sign-ups are never auto-confirmed:
the emailed code proves the person owns the inbox. Accounts that a release before 5.45.00 confirmed itself: run
`scripts/ops/board_legacy_accounts.py` once after upgrading
([feature-requests.md](feature-requests.md#sign-in-a-separate-user-pool)). See [document-review.md](document-review.md).
With the flag, `config.json` carries `features.email: true`, written by the CDK deploy and, from the
`EmailAvailable` (VocApiStack) output, by `npm run deploy:frontend` too.

`-c emailFrom=noreply@voc.example.com` (or `"emailFrom"` in `cdk.context.json`) turns on four
email features:

- **Asks:** `voc-engagement-api` may `ses:SendEmail` only with that From address
  (`ses:FromAddress` condition) on the SES identity of its domain (or of the address itself).
  Each ask carries `List-Unsubscribe` / one-click headers.
- **Workspace member notices:** when a workspace admin adds an email that already has an account
  to a workspace, `voc-workspaces-api` emails that account once, in plain English, from
  "VoC Analytics" at the same address: the workspace's name, the role, and the link to
  `https://<frontend>/workspace/<slug>/`. It gets the same `ses:SendEmail` grant (same
  `ses:FromAddress` condition) and the `EMAIL_FROM` and `FRONTEND_URL` variables; without the flag
  it has neither and sends nothing. At most one notice per workspace and account per 24 hours; the
  send is best effort (a failure never undoes the add, the members page says whether it went). A
  new email still gets only Cognito's own invitation. See
  [multi-workspace.md](multi-workspace.md#invites).
- **Agent decision emails** (8.00.00): VocProcessingStack builds `voc-agent-decision-mail`, which emails a person,
  once per run and at most 10 a day, when an agent run waits for a decision they see on Home, if they turned it on in
  Account → Preferences (off by default). Same `ses:SendEmail` grant and `ses:FromAddress` condition; the conductor
  may invoke exactly that function, and the settings API is told the setting exists (`AGENT_DECISION_MAIL`). Without
  the flag neither the function nor the setting exists. See
  [autonomous-agents.md](autonomous-agents.md#email-when-a-run-waits-80000-g258).
- **The board's own sign-in** (`/board`, for people without an app account): the board pool sends
  its codes through SES and signs returning people in with an emailed one-time code and a link
  (`EMAIL_OTP`, no password to remember, no account recovery). The pool and its authorizer exist
  without the flag too (above); the authorizer accepts the app pool AND the board pool on
  `/feature-requests/*` and `/review/*` only; a board token reaches no other route. Self sign-up
  is off unless `-c boardSelfSignUp=true` ([below](#board-self-sign-up--c-boardselfsignup)); with it,
  the PreSignUp trigger refuses any email that no board audience (see
  **Administration → Privacy & access → Boards → Company domains**) and no active review link admits. The pool runs on
  the Cognito **Essentials** feature plan, billed per monthly active user; the app's own pool is
  unchanged.

### Board self sign-up (`-c boardSelfSignUp`)

Off by default: the board pool is **admin-create only**. People signed in to the app use the
boards and review links with their app session, as before. Someone from outside the company signs in only
with a board account an administrator created for an address a board audience, the company domains or an active
review link admits (the PreSignUp trigger checks an administrator's account the same way). Two commands create
it confirmed, so the board's sign-in treats the person as returning and emails them a code:

```bash
aws cognito-idp admin-create-user --user-pool-id <BoardUserPoolId> --username <email> \
  --user-attributes Name=email,Value=<email> Name=email_verified,Value=true --message-action SUPPRESS
# a random password nobody keeps: it only confirms the account (the sign-in replaces it each time)
aws cognito-idp admin-set-user-password --user-pool-id <BoardUserPoolId> --username <email> --permanent \
  --password 'Aa1!'"$(openssl rand -base64 24)"  # (the ! in single quotes: no history expansion)
```

For a reviewer admitted only by a review link, add `--client-metadata share_id=<share id>` (the `shr_…` id at the
end of the link) to `admin-create-user`: the trigger checks that link. Nobody is emailed until they sign in. The board's sign-in page says sign-in is by invitation, because
an address without an account gets no code (the pool does not reveal which addresses exist).

Deploy with `-c boardSelfSignUp=true` (or `"boardSelfSignUp": true` in `cdk.context.json`, kept on every
deploy) when a board or a review link invites people from outside: then anyone may ask the pool for an
account, and the PreSignUp trigger admits only an address that a non-archived board's audience, the company
domains or an active review link admits. Why off by default: a pool that accepts sign-ups at all is what
automated account security checks flag, and some switch self sign-up off on their own, which leaves the
deployment drifted from its template. Flipping the flag updates the pool in place; nothing is replaced, and
existing board accounts keep working either way.

The address is validated at synth (a plain `local@domain`, no display name). Before deploying:

1. **Verify the SES domain identity** of the address (`voc.example.com` above) in the
   deployment's region, with its DKIM records published. CDK neither creates nor verifies it.
2. **Leave the SES sandbox** (request production access). In the sandbox SES delivers only to
   verified recipients, so neither participants, board users nor added workspace members would get mail.
3. Check the account's SES sending quota against your **daily send cap** (Participants →
   Settings, default 500 per day).

Bounces and complaints are handled by the SES **account-level suppression list**: turn it on
for both reasons (SES console → Configuration → Suppression list). An address on it is not
mailed again. A recipient's unsubscribe link marks the person `unsubscribed`, and every later
ask skips them.

Turning the flag off later keeps the board pool and its users: the pool is updated in place and goes back to
Cognito's own sender and code sign-in (`signIn: code`), and the asks, member notices and agent decision emails stop.

<a id="system-errors-administration--system--logs--system-errors"></a>

### System errors (Administration → System → Logs → System errors)

The default tab of the Logs page is built so that someone **without access to the AWS
account** (a developer reading the page, or its JSON download) can tell what failed and
why. Nothing needs a deploy flag or a debug mode: every source below is on by default.

It lists every ERROR / CRITICAL line (with "Errors and warnings", also WARNING) that this
deployment wrote in the last 1, 7 or 30 days, grouped, newest first. An API Lambda logs a
4xx it answers on purpose at INFO, not WARNING: a refused authorization ("Admin access
required", "You do not have permission to …"), a 400 validation error, a 404, a 409 conflict,
a 413 and a 429 quota (`_EXCEPTION_ANSWERS` in `lambda/shared/api.py`), so warnings mode shows
faults and degraded paths only; a 5xx is ERROR. Each group carries `source`:

| `source` | Log groups read | What becomes a group |
|----------|-----------------|----------------------|
| `lambda` | `/aws/lambda/[<prefix>-]voc-*-<account>-<region>` (env `SYSTEM_LOG_GROUP_PATTERN`), plus VocCoreStack's own Lambdas whose log group CloudFormation named (product-doc extractor, Cognito custom message, admin bootstrap, CDN signing keys, the two board-pool triggers; env `SYSTEM_EXTRA_LOG_GROUPS`, `<function>=<stack>-<construct id>` name prefixes) | Powertools / Node ERROR, CRITICAL, FATAL (+ WARNING / WARN); Lambda's own lines (`Task timed out`, `Runtime.*Error`, a `REPORT` with `Status: timeout` or `error`) as `PLATFORM` |
| `workflow` | `/aws/stepfunctions/[<prefix>-]voc-*-<account>-<region>` (env `SYSTEM_WORKFLOW_LOG_GROUP_PATTERN`): agent runs, research, documents | `ExecutionFailed`, `ExecutionTimedOut`, `ExecutionAborted`, `TaskFailed`, `TaskTimedOut`, `LambdaFunctionFailed`, `LambdaFunctionTimedOut` as `ERROR`; function = the state machine (`agent-run`); message = type, error and cause (≤ 2,000); `request_id` = the execution name |
| `api` | the stage access log `/aws/apigateway/[<prefix>-]voc-analytics-api-<account>-<region>` (env `SYSTEM_API_ACCESS_LOG_GROUP`) | every 5xx as `HTTP`; with warnings also every 4xx except 401 / 403 / 404 / 409 / 410 (a signed-out caller, a refusal, a missing record, a conflict, an expired or closed link; 400 and 429 stay) as `WARNING`; message `<METHOD> <path, ids as {id}> → <status> <gateway error or integration status>`; requests with a `voc-e2e/` User-Agent (the e2e suite) are left out; the caller IP is never read |

**Not covered:** the CDK provider and custom-resource handlers (`*Provider*`, bucket
notifications, auto-delete, BucketDeployment), which are framework code, not the app. The
Bedrock model-agreement Lambda is in `VocCoreStack` and is covered, under the function
name `image-model-access` (its construct id; it also handles the Claude agreements): a refused
or failed agreement shows there as a warning.

- **No workspace's content** (TENETS.md D8; `lambda/shared/system_log_scope.py`): these routes span
  every workspace and are read by the deployment's `admins`, whose group grants nothing inside a workspace, so they
  show the deployment's own lines only. Every line of the shared logger carries `workspace_id`
  (`lambda/shared/usage_meter.py`): the workspace the code resolved, as the Bedrock meter counts it (`DEPLOYMENT`
  once a request or message resolved none through `request_workspace` or `message_scope`, the workspace's id once
  one of them or `resolve_workspace` resolved one, `UNATTRIBUTED` before either; reset at each invocation's start), never a
  header's word. A line that names a workspace (a workspace id or a `WS#` key) is left out and counted
  (`withheld_workspace_lines`); a Lambda line tagged `DEPLOYMENT`, an access-log row and Lambda's own fixed lines
  (START, END, REPORT, `Task timed out after …`, matched by their whole shape) read as before; every other line (a
  job or a public route that resolved nothing, a text line, a crash line, one written by 7.09.05 or earlier) shows its
  time, function, level and error type only (`withheld`: its message the exception's name or '', its sample empty;
  the page adds a note in the reader's language), and a state machine's failure its type and error, never its
  cause. A request's lines are withheld whole when any names a workspace. A failure queue shows a body only when it
  parses as JSON, names no workspace and holds no long encoded run; the others are counted in `withheld`. The page,
  and the JSON download, say how many were not shown. **A workspace's own System errors (8.00.00):** `GET /logs/system`
  with `X-Workspace-Id` is that workspace's admins' (a member admin, or a platform admin who entered it, live-checked
  and audited; the one 404 for anyone else), in Workspace settings → Logs → System errors: it shows only the lines
  tagged with that workspace's id, whole and redacted as every line; one of them that also names another workspace is
  left out and counted (`withheld_workspace_lines`); the deployment's lines and every other workspace's are not shown
  there. The failure queues, the environment, a request's whole lines and the download stay the deployment's. The
  deployment's `admins` see, without the header, what they saw before (the Administration page asks for the
  deployment's view also from a workspace's path); a platform admin reads a workspace's lines by entering it. The erasure by email and the retention window
  (voc-retention) tag each step inside one workspace with that workspace's id (`lambda/jobs/retention/workspaces.py`
  `inside`), so those lines are held back here; a retention window's own lines read `DEPLOYMENT`. So does each
  scope's pass of a scheduled fan-out (8.00.00): the memory scanner and memory retention, the brief dispatch, the
  agent heartbeat, the trial expiry and the plugin tick tag each workspace's pass with its id and the deployment's
  with `DEPLOYMENT` (`usage_meter.attributed`); and a public form, a room vote, a review link, an accepted webhook
  delivery and a global MCP credential tag the rest of their request with the workspace their stored row names.
  The stream Lambdas (`voc-chat-stream`, `voc-plan-step`) write every console line as JSON with its `workspace_id`
  (`lambda/stream/src/lib/log-tags.ts`; UNATTRIBUTED until the run reads its claims). Still `UNATTRIBUTED`: a line
  written before an entry point resolves its workspace, and one the erasure writes between two workspace steps. Anyone with CloudWatch access in the account still reads
  every line there: this holds the app's view, not the account's. A platform admin who needs a workspace's details
  enters that workspace (live-checked and audited); these routes are no way round that.
- **Routes** (all admin-only, 403 otherwise, `Cache-Control: no-store`, every returned
  text through the regex PII redaction, results never logged):
  - `GET /logs/system?days=1|7|30&level=error|warning[&query_id=…]` — the groups
    (`lambda/shared/system_logs.py`; sources `system_log_sources.py`, rows
    `system_log_rows.py`, grouping `system_log_groups.py`). One Logs Insights query per
    ≤ 50 Lambda groups (at most 4), one for the state machines, one for the access log,
    started and read concurrently and polled for up to 18 s (the first two reads 0.5 s apart, then 1 s; a
    finished query is not read again); a slower search answers `running` with up to 6 comma-separated
    `query_id`s and the page polls again. The log groups are listed once per 5 minutes per warm
    Lambda (`DISCOVERY_TTL_SECONDS`), so a poll does not list them again. Each group: `source`, `function`, `level`,
    `message` (≤ 300, ids / times / numbers / quoted values replaced), `sample` (the newest
    full line with its stack trace, ≤ 6,000), `count`, `first_seen`, `last_seen`,
    `request_id`, `withheld`. At most 200 groups; `truncated` = a query hit Insights' 10,000-row cap;
    `log_groups_by_source` counts what was searched; `withheld_workspace_lines` the lines left out.
  - `GET /logs/system/request?function=<short>&request_id=<id>&at=<iso>[&query_id=…]` —
    every line of that one invocation, any level (INFO included), oldest first, ≤ 500
    (`truncated` beyond), each `{timestamp, level, message ≤ 4,000, withheld}`
    (`system_request_log.py`; a withheld line's message is empty); `withheld_workspace_lines` counts a request's lines
    when they are withheld whole (it names a workspace). The function's ONE log group, `at` ± 20 minutes, matched on
    `@requestId`, Powertools `function_request_id` or the id in a Node line; a state
    machine on its execution name. 404 for an unknown function and for `api` (an access
    log line has no invocation lines). Same `running` / `query_id` contract.
  - `GET /logs/system/queues` — every dead-letter / failure queue alerting watches
    (`OPS_ALERTS_QUEUES`, the table below): `{name, messages, oldest_age_seconds?,
    sample: [≤ 3 bodies, ≤ 2,000 each], sample_sent_at, withheld}` (`system_queues.py`). A queue
    that cannot be read answers `messages: null` with `error`. The peek is
    `ReceiveMessage` with `VisibilityTimeout=0`: nothing is deleted and the messages stay
    visible, but each look raises their receive count by one (these queues have no
    further redrive, so that moves nothing). The age is the larger of CloudWatch's
    `ApproximateAgeOfOldestMessage` and the oldest sampled message's send time: once a
    message has been received three times, CloudWatch's age points at the second-oldest
    message, so on a peeked dead-letter queue it alone can read hours for a message days
    old. Omitted when neither is known. The peek waits up to 1 s (a short poll often
    answers nothing for a queue holding one message).
  - `GET /logs/system/environment` — region, the account's last four digits, the
    deployment prefix, enabled sources, web search on/off, inference scope, the avatar
    image model `{id, region, avatars_enabled}`, the model in force per AI surface and the
    admin overrides, alerting `{configured, enabled, alarms: [{name, state}], in_alarm}`,
    the sources whose circuit breaker is open (`last_error` redacted) and `log_coverage`
    (what the search can read) (`system_environment.py`). A section that cannot be read
    answers `{"unavailable": true}`. The platform version is the SPA's build constant
    (Administration → System → Version), not a Lambda variable (it would change every template each release).
- **IAM** (`lib/stacks/api-logs-diagnostics.ts`): `logs:DescribeLogGroups` on
  `log-group:*`; `logs:StartQuery` on the three name patterns above (+ `:*`) and the
  VocCoreStack name prefixes only; `logs:GetQueryResults` / `logs:StopQuery` and
  `cloudwatch:GetMetricData` on `*` (no resource type); `sqs:GetQueueUrl`,
  `sqs:GetQueueAttributes`, `sqs:ReceiveMessage` on exactly the failure queues (no delete), but for
  `voc-retention-failures`, counted only (8.00.00: `sqs:GetQueueUrl` and `sqs:GetQueueAttributes`, never a receive:
  its records may hold an erased value);
  `kms:Decrypt` conditioned on `kms:ViaService` = SQS and the SQS encryption context of
  exactly the queues it receives from (every queue uses the Core key, the deployment's one customer-managed key;
  no key ARN crosses a stack). No new resource and no cross-stack export.
- **Cost:** Logs Insights bills per GB scanned (check CloudWatch pricing); each page load
  or refresh runs one search over the chosen window (30 days on a busy deployment scans
  the most), and each "Show the whole request" a 40-minute search of one group. Lines
  older than a log group's retention (30 days) are gone.

<a id="operational-alerts-administration--system--logs--alerts"></a>

### Operational alerts (Administration → System → Logs → Alerts)

No CloudWatch alarm is deployed by CDK: an alarm is billed every hour it exists,
and one nobody is subscribed to notifies nobody. A platform admin turns alerting on in
**Administration → System → Logs → Alerts** (the alarms watch the deployment's own Lambdas and their recipients hear
about every workspace, so the writes are platform admins' only, checked live; the deployment's
administrators still read the status, [Multi-workspace](multi-workspace.md#per-workspace-configuration)); the logs API (`voc-logs-api`,
`lambda/shared/ops_alerts.py`) then creates the alarms with `PutMetricAlarm`, and
turning it off deletes them. Turning it on twice is harmless (an alarm is
overwritten), and turning it off deletes exactly the alarms under this
deployment's reserved prefix, `voc-alerts-<account>-<region>-` (with a
`deploymentPrefix`, `<prefix>-voc-alerts-…`). The on/off state, who changed it
and when are kept in the aggregates table (`SETTINGS#alerts`); when that row is
missing, the alarms themselves say whether alerting is on.

| Alarm (`voc-alerts-<account>-<region>-…`) | Watches | Fires when |
|-------|---------|------------|
| `processing-dlq` | `voc-processing-dlq` (Ingestion): feedback the processor failed 3 times | Max of `ApproximateNumberOfMessagesVisible` > 0 over one 5-minute period |
| `ingest-schedule-dlq` (only when an enabled plugin is scheduled) | `voc-ingest-schedule-dlq`: schedule ticks EventBridge could not deliver | same |
| `aggregator-stream-failures` | `voc-aggregator-stream-failures` (Processing): stream ranges the aggregator gave up on | same |
| `memory-extract-dlq` | `voc-memory-extract-dlq` (Processing): memory-extraction messages that failed 3 times | same |
| `api-async-failures` | `voc-api-async-failures` (Core): failed/expired async invocations of API-stack Lambdas | same |
| `retention-failures` (8.00.00) | `voc-retention-failures` (Processing): voc-retention's invocations that died (a timeout, an out-of-memory, a kill) or events it dropped past its 40-minute `maxEventAge`. A record holds the failed event, and an erasure's event carries the erased value, so the queue keeps it one hour only and Administration → System → Logs counts its messages, never shows one (the logs API may not receive from it); read the erasure job and the worker's logs instead | same |
| `pii-silver-rewrite-dlq` (8.00.00) | `voc-pii-silver-rewrite-dlq` (Processing): Silver rewrite requests (a passed `pii_check` recheck's ask to redact the versions kept while the item was marked) that voc-retention failed on 5 times (a throttled delivery counts). A message names the item, its window and the changed fields, never a text ([Data lake structure → Silver history](data-lake-structure.md#silver-history-silver)). A request is safe to run again: once the cause is fixed, send the messages back with a DLQ redrive (SQS console → the queue → Start DLQ redrive, or `aws sqs start-message-move-task --source-arn <the DLQ's ARN>`, which returns them to `voc-pii-silver-rewrite`) | same |
| `briefing-dlq` | `voc-briefing-dlq` (Processing): morning-brief builds that failed 3 times ([docs/briefing.md](briefing.md)) | same |
| `email-intake-dlq` | `voc-email-intake-dlq` (Ingestion, only with `-c inboundEmailDomain`): received emails that failed 9 times ([docs/email-intake.md](email-intake.md)) | same |
| `email-intake-age` (only with `-c inboundEmailDomain`; one more alarm metric) | `voc-email-intake` (Ingestion): the intake queue's oldest message | Max of `ApproximateAgeOfOldestMessage` > 36 hours over one 5-minute period: mail waiting past a day, as an intake consumer that no longer receives (its event source mapping disabled or deleted, as M3's manual hold leaves it if not resumed) leaves it; check the mapping is `Enabled`. SQS leaves out a message received three times or more, so mail the intake receives and fails, or defers (a spent model budget; M3's freeze), drops out of it; `email-intake-dlq` covers that path. Like every alert it exists only while alerting is on |
| `processor-errors` | `voc-feedback-processor` Lambda `Errors` | Sum > 0 over 5 minutes |
| `model-refused` (and `model-refused-2`, ten surfaces an alarm) | `VoC` `ModelRefused` by this deployment's `Deployment` over every surface a call can name: the model check refused a call, or on the data path found no model of its walk passing, where the call is still made and Bedrock judges it (docs: the model check section) | Sum > 0 over 5 minutes |
| `aggregator-errors` | `voc-aggregation-processor` Lambda `Errors` | Sum > 0 over 5 minutes |
| `aggregator-iterator-age` | `voc-aggregation-processor` `IteratorAge` | Max > 15 minutes for 3 consecutive 5-minute periods (dashboard metrics going stale) |
| `ingestor-errors` | every enabled plugin ingestor's `Errors`, one metric-math `SUM` | Sum > 0 over 5 minutes (more than 10 ingestors split into `ingestor-errors-2`, …) |
| `mcp-auth-denied`, `mcp-tool-denied`, `mcp-tool-failed`, `mcp-rate-limited` | `VoC-MCP-Global` metrics of `/mcp/global` | Sum over 5 minutes > 50 / 20 / 5 / 30 ([docs/mcp.md](mcp.md#alarms-and-concurrency)) |
| `engineering-dlq` (only with the engineering agents) | `voc-engineering-dlq` (Processing): the engineering bus rule's undelivered events, the router's, the delivery function's and the report builder's failed invocations, the supervisor's undelivered ticks | Max of `ApproximateNumberOfMessagesVisible` > 0 over one 5-minute period |
| `engineering-denied-reads` (only with the engineering agents) | `VoC` `EngineeringWorkspaceDeniedReads` of the engineering workspace's readers (`voc-agents-api`, `voc-engineering-board`, `voc-engineering-reports`, `voc-engineering-runtime`: a run's retrospective reading its gate records), one metric-math `SUM`: reads S3 denied that they took as missing | Sum over 5 minutes > 20 (a plain missing object counts too; a broken bucket or KMS key policy shows well above that) |
| `workspace-delete-needs-operator` (with the hard delete, on by default; one more alarm metric) | `VoC` `WorkspaceDeleteNeedsOperator` of `voc-workspace-delete`: a workspace's hard delete with no resume left (10 resumes used), M4's discard of the migration's default among them: printed by the job when it ends `failed`, and by the resume route when it refuses a stopped delete (one that died without ending failed is seen there) or its last resume's invoke fails | Sum > 0 over 5 minutes; then [A delete that needs an operator](#a-delete-that-needs-an-operator) |
| `migration-hold-past-max` (with the retention worker's; one more alarm metric) | `VoC` `MigrationHoldPastMax` of `voc-retention`: M3's hold past its end (the migration into default, stopped at step 6 with its freeze and mark standing), printed by the worker's check that the hold's one-time schedule invokes at its end, only while that hold still stands; `error_type` `hold_unread` when the check could not read it. Also `freeze_left_standing`: M3's freeze standing with no hold recorded and no run holding the migration lock, printed by the freeze check a cut-over run pushes forward while it renews its hold (it fires once a dead run's lock has gone stale: docs/multi-workspace.md (j)); `freeze_unread` when that check could not read it | Sum > 0 over 5 minutes; then [A hold past its end](#a-hold-past-its-end) or [A freeze left standing](#a-freeze-left-standing) |
| `retention-runs` (five alarm metrics; two before 8.00.00) | `VoC` `RetentionRunFailed`, `RetentionLineageOwed` and (8.00.00) `RetentionUnscopedRowsSkipped` of `voc-retention`, and (8.00.00) the worker's own `AWS/Lambda` `Errors` and `AsyncEventsDropped`, one metric-math `SUM`: a retention window or an erasure that failed (a named failure, an unexpected error, too many hand-overs, or one that printed nothing: a timeout, an out-of-memory, a killed run, a dropped hand-over), that owes its lineage marks, or that skipped a row whose `WS#` key names no workspace | Sum > 0 over 5 minutes; the erasure job or `AUDIT#retention` row's `error`, `incomplete_reason` or `unscoped_rows_skipped` says what to run ([source-policies.md](source-policies.md), the runbook for a row naming no workspace); a job that stopped moving reads failed, and starting it again continues it |
| `deployment-freeze-unreadable` (one metric per function, more than 10 split into `-2`, …) | `VoC` `DeploymentFreezeUnreadable` of every function that refuses a write under M3's freeze (the API Lambdas, the enabled plugins' webhooks and, with the engineering agents, the board and the broker), one metric-math `SUM`: the freeze row, the cut-over's mark or the default slug's guard could not be read, so writes answered 503 `deployment_moving`; also a mark that names no workspace | Sum > 0 over 5 minutes. Outside a migration it is a fault: check the function's `WORKSPACES_TABLE` and its GetItems of `MIGRATION#freeze`, `MIGRATION#mark` and `SLUG#default` in voc-workspaces |
| `engineering-pull-request-unrecorded` (8.00.00, only with the engineering agents; one more alarm metric) | `VoC` `EngineeringPullRequestUnrecorded` of `voc-engineering-broker`: a run's pull request the broker could not record on the run (the readers take it from the write's done claim meanwhile, [docs/autonomous-engineering.md](autonomous-engineering.md), "The run's issue and pull request") | Sum > 0 over 5 minutes; the broker's log line "broker pull request not recorded" names the run and the number |
| `aggregates-mismatch` (8.00.00, every build; one more alarm metric) | `VoC` `AggregatesMismatch` of `voc-aggregates-check`: the daily aggregates reconciliation found counters that do not match yesterday's stored items ([docs/processing-pipeline.md](processing-pipeline.md#the-daily-aggregates-reconciliation)) | Sum > 0 over 5 minutes; the day's `AGGREGATES_CHECK` / `<day>` row (or `WS#<workspace id>#AGGREGATES_CHECK`) names the counters; replay `voc-aggregator-stream-failures` first (`scripts/retention/replay_stream_failures.py`), then rebuild the day (Administration → Taxonomy → Rebuild the counters, or `scripts/retention/rebuild_aggregates.py`) |
| `plugin-secrets-refused` (8.00.00, with any enabled ingestor; one more alarm metric) | `VoC` `PluginSecretsRefused` of `voc-ingestion`: a run that could not read or use its plugin's credentials (a scheduled run leaves no run row, [docs/plugin-architecture.md](plugin-architecture.md)); a workspace's nothing-saved is not counted | Sum > 0 over 5 minutes; search the ingestor's logs for "Refusing to load plugin secrets" |
| `api-4xx-rate` (8.00.00; two alarm metrics) | `AWS/ApiGateway` `4XXError` over `Count` of the deployment's REST API (by its name): the gateway's throttles (429) and the routes' refusals | the 4XX share over 5 minutes > 25 %, once at least 100 requests were made; the API access log's `status`, `resourcePath` and `userAgent` say which |

Every alarm above that reads a function's `service` reads the deployment's `Deployment` dimension beside it (8.00.00),
so a `deploymentPrefix` deployment in the same account and region never fires it (see "CloudWatch metric names are
shared; the series are not"). A deployment whose alerting was already on gets the new alarms and dimensions when an
admin saves alerting again; until then its old alarms read the old series, which no function writes any more.

Missing data is never breaching, so an idle queue or function stays OK.

#### A hold past its end

The `migration-hold-past-max` alarm means M3's cut-over is held at step 6 (its freeze and mark standing, default
read-only) past the hold's end (`--hold-max`, an hour by default, four at most). From then on erasures and retention
windows run again (an erasure by email reaches step 5's saved review link rows too, while the freeze stands: TENETS.md
D5's row). Act at once:

1. Read the freeze row (voc-workspaces `MIGRATION#freeze` / `freeze`: `holder`, `held_at`, `hold_until`,
   `opening_begun_at`) and the run's record. With `error_type` `hold_unread` the check could not read it: read it
   yourself.
2. Past the end the way back is M4's rollback (docs/multi-workspace.md): `resume` refuses then (`hold_past_max`),
   except when step 7 had already begun (`opening_begun_at` on the row), which `resume` finishes (a dry run first).
3. Resume or roll back before the hold's end next time: the alarm is the late warning, not the plan.

#### A freeze left standing

`migration-hold-past-max` with `error_type` `freeze_left_standing` means a cut-over run died with its
freeze row standing and no hold recorded: every write in the deployment's scope and in default's workspace answers
503 until an operator acts. Act at once:

1. Read the freeze row (`holder`, `frozen_at`) and the mark (voc-workspaces `MIGRATION#mark`), and the run's record
   and report. With `freeze_unread` the check could not read them: read them yourself.
2. **No mark:** `unfreeze` (a dry run first, then `--apply`) lifts the row; nothing else is undone. Run the cut-over
   again when ready.
3. **A mark:** the deployment has moved and the run stopped before its hold: M4's rollback is the way back
   (docs/multi-workspace.md, "The rollback"; a dry run first). `resume` refuses (`not_held`).
4. Find why the run died before running it again (its report, the operator's session).

#### The members default opens with

Before `run --apply --hold`, read the groups. The cut-over's delta settles default's members to the deployment's
`users` and `admins` groups as they are then:

- **Who is removed:** an account no group lists is removed from default. If that person did not really leave (a group
  move whose add failed, a console edit), put the account back in its group first.
- **Roles:** a role the groups changed is set.
- **The run's report names each one by sub:** `members_removed`, `members_roles_set`, and every new admin, raised
  or added since M2, first, on its own line (`members_raised_to_admin`).
- **`members_no_admin`:** the groups name no enabled admin now: none at all, or every admin they name is a disabled
  account. Put an admin back in `admins`, or enable one, before running again.
- **`membership_rows_inconsistent`:** default's membership rows disagree. Checked before any write: a membership row
  (`MEMBER#<sub>`) with no role a workspace knows, or with no "my workspaces" row (`USER#<sub>` / `WS#<id>`); no
  membership row is written. Found as it writes: an account the groups list that is to be added has a leftover "my
  workspaces" row with no usable `MEMBER#<sub>` row behind it (the pass's other adds are
  kept, each audited, and the members are not settled); or a member's "my workspaces" row is gone when its role is
  set (the settling stops at that member: what it removed or set before is kept, audited and named on the report).
  Repair the rows before running again.
- **Check every new admin** before you let default open. The names are on the report of the run that settled
  them. A later run of the same freeze finds nothing more to settle and names none, so keep that report; default's
  audit rows (`AUDIT#WS#<id>`, `via` `migration`: `member_added`, `member_role_changed`, `member_removed`) hold each
  change too, and are the record to read when a run died with an exception and printed no report. A
  `member_role_changed` or `member_removed` row stands only with its change (one transaction); a `member_added` row
  records the attempt, written before the add as an admin's add is, so check the member is there (`MEMBER#<sub>`).
- **`members_changed`:** a member changed while the run held the migration lock. Nothing but the migration writes a
  `migrating` default, so find out why before running again.

#### The verify's objects: their cost and their stops

Inside the freeze, before the mark, M3's verify reads **every copied object back whole**
(scripts/workspaces/migration_readback.py `verify_objects`). That means a GET of every object under default's
`ws/{d}/raw/`, `silver/` and `memory-imports/` in the raw data bucket, under `ws/{d}/processed/` in the import bucket
and, with the engineering agents, under `ws/{d}/` in their bucket, plus one GetObjectTagging per copy. So plan the
freeze for one full read of the raw data bucket's copied bytes: S3's GET and request charges, and the time at eight
reads at once, a listing page (1,000 keys, or 1 GiB) at a time. The operator's machine holds one tally entry per
copied object of a step while it compares (about 250 bytes each: some 2.5 GB at ten million objects), as the rows'
verify does. One object that takes longer than the hold's hour to read stops the verify: the hold is renewed per
page. Before it, delta-gone's object half lists the same copies beside their sources (listings only, about one List
per 1,000 objects). A delta walk not done is refused (`delta_not_done`) before any byte is read.

- **The read stops** (the hold lost, the run killed): run again under the same freeze. Every walk a stopped run left
  part read resumes at its next page (several may, each left by the run that was reading it), trusting the pages
  read before, so a hand write to one of those copies between the stop and the resume is not seen (nothing but the
  migration writes a `migrating` default). Every walk read to its end, by a stopped run or a finished one, is read
  again: each run's answer is its own read.
- **`objects_differ`** (by family, counts of missing and extra): a copy's bytes, headers or tags are not what the
  delta copied, or a copy is gone or one more. Nothing writes a `migrating` default but the migration, so find the
  cause before running again. The next run, under the same freeze, reads every copy again. M3 stops before its
  mark.
- **`object_read_not_wired`**: the run's store has no object reader. That is a bug in the script, not in the data.
- **`delta_source_gone` with `objects_gone`** (delta-gone, by family and source key, `objects_gone_named`; every key
  is in the walk's records): a copy in default whose source the deployment no longer holds (an erasure that missed
  it, or a hand delete). The migration deletes none. Each named key says why it went (`kind`, shared/gone_labels.py):
  `erased` when a deployment erasure's or retention window's tombstone covers its item and was made after default's
  copy's newest version (a copy made after the erasure, or a time unknown, is not that erasure's), or a completed
  whole-source erasure of its source started after every version of default's copy was made; else `gone (no
  tombstone)`: no tombstone or run covers it. A tombstone row may still exist then: one older than default's copy,
  one with no time, or one whose copy is already gone from default (no versions left, or a delete marker after the
  erasure: a copy voc-retention's `erase_gone_copies` or a hand delete removed since). It is always so for a
  memory-imports, processed or engineering key (the label never reads those) and for a raw or Silver copy with an
  undated version, so it may still be an erasure's. A label read
  that fails names every key `gone (no tombstone)` and says so (`objects_gone_labels: unread`), and why
  (`objects_gone_labels_fault`): `aws:<code>` (a throttle clears on a rerun; an `AccessDenied` needs the operator's
  reads of voc-aggregates and of the raw bucket's versions), `too_many_runs` (more than 1,000 whole-source erasure
  runs, the read's cap: it never clears by itself), `tombstones_unread` (the tombstone read left keys unread after
  its retries: rerun), `aws` (a fault with no AWS error code, a connection one most often: rerun, and check the
  operator's credentials if it repeats), or `not_wired` (a bug in the script).
  **The copies an erasure covers go through the erasure path**
  by the owner's hand, between this run and the next:
  1. `python3 scripts/workspaces/erase_gone_copies.py erase-gone-copies --delta <freeze_holder>` (the
     `freeze_holder` this run's report names; add `--prefix`, `--region`). A dry run: per family, the gone keys and
     `would_erase` (those a deployment tombstone, an erasure's or a retention window's, covers; the job deletes
     each only when the tombstone is newer than every version of its copy),
     `would_erase_if_copied_before_its_run` (those only a whole-source erasure's run covers: the job deletes each
     only when every version of its copy predates that run), `gone_not_erased` and `gone_unlabelled`. It
     refuses `frozen` (the freeze row still stands: M3's run has not ended), `no_default`, `default_not_migrating`,
     `bad_delta` or `delta_not_recorded` (no M3 run recorded that pass: check `--delta` against the `freeze_holder`
     its stopped run's report names).
  2. The same with `--apply --legal-basis "<why>"` (a case or ticket number, never a name or an address: it is kept
     on the job row and every tombstone; `no_legal_basis` otherwise). It refuses `retention_too_old` until
     voc-retention runs a release later than 7.09.05. It puts a job row (`WS#{d}#JOB#erasure`, `eg_<12 hex>`, in the report's
     `job_id`) and starts voc-retention's `erase_gone_copies`, which deletes each covered copy after its own tombstone
     and records its counts on that row and one `AUDIT#retention` row.
     `invoke_failed`: with `job_failed: true` the row reads `failed`: apply again. With `job_failed: false` the
     worker may have taken the event: read the job (step 3) first, and apply again only once it reads `failed`.
  3. Read the job: `python3 scripts/workspaces/erase_gone_copies.py erase-gone-status --job <job_id>` (read only)
     until it reads `completed`, or `failed` with its error:
     - `Stopped: frozen`, `Stopped: migration_lock_held` or `Stopped: not_the_migrating_default` (the worker refused,
       at its start or at a hand-over: wait for the lock's holder, or settle the migration, then apply again);
     - `Stopped: unreadable` (the freeze or default could not be read at a hand-over: apply again);
     - `Stopped: job_mismatch` (the row names another pass or workspace than its event: apply again);
     - `Stopped: waited_too_long` (it yielded the lock to an erasure and waited for it back past its cap: apply again
       once the migration lock is free);
     - `Stopped after too many hand-overs` (500: start a new job, and tell the maintainers);
     - `Run failed (<error type>)` (start a new job).
     While it waits for the lock back from an erasure, the row stays `running`. Still `queued` minutes after the
     apply: the worker never ran it (check its version and its log).
  4. Run M3 again. The copies left (`gone_not_erased`, `gone_unlabelled`) still stop it: the owner decides each one,
     never the migration.

  A `processed/` copy the import bucket's own rule expired is only a note (`objects_expired`): the expiry runner
  (`expire_processed.py`) deletes it after the cut-over.
- **`objects_bucket_missing`** (by family): the stacks hold no raw or import bucket. Check `--prefix` and the
  credentials. Never run on without them.

#### Step 7's last check: what it carries and its stops

After the mark, under the run's one hold, before writes open, M3 reads the deployment's side again
(scripts/workspaces/migration_last_check.py, run through scripts/workspaces/migration_m3_checks.py): every copy step's tables in full a second time (Scan pages, the hold
renewed before each; no object is read), against the delta's records, and default's members against the groups;
and the MCP tokens and OAuth grants against step 5's record of them (scripts/workspaces/migration_last_check_tokens.py:
a paged Query of the tokens' partition, their routing fields only, and of the route's record).
Plan the freeze for it as for the delta's table reads: about one more read of every table that moves, plus two
GetItems for each source that differs (default's copy, a carry's record), one for each review link step 5 routed,
and one Scan of default's copies in a table where a recorded copy's source is gone; for the tokens, one GetItem of
their route's closing record. It writes nothing but its carries (each a record, a put and a read-back).

**A rows stop here is not lifted by running again.** After the mark there is no new delta pass, so the delta's
records are fixed: a late write stops every run the same way. Writes stay frozen under the mark and the hold's alarm.
**Never put back a row an erasure, a retention window or DynamoDB's sweep removed** (TENETS D5): a waiting erasure
and the next window run while a stopped run's hold has ended. Only a late write the deployment's people made in error
(a `changed` or `new` row, never an erasure's) may be undone by hand, and only once you know who made it; otherwise
the way back is M4's
rollback. A recorded copy gone from both sides (an erasure or a window reaches default's copy too, and the sweep
takes both) and a copy default already holds as its source now is are notes, never stops (`gone_both_sides`,
`matched_in_default`, by family).

- **Carried, never a stop: a one-click unsubscribe since the delta.** The person's copy in default is re-copied,
  read back and named on the report (`carried`: kind `unsubscribe`, table, source key). Each carry first leaves a
  contentless record in default's control partition (`MIGRATION#voc-participants#last-check#<freeze>#carry#…`), so a
  run stopped later in step 7 and taken again finds it: named again (`carried_earlier`), carried again when it was
  cut short or the person unsubscribed once more.
- **Kept as it is, never a stop:** a member of default whose membership ended during the freeze, its newest audit row
  saying so, named (`members_removed_in_default`). While default is `migrating` its member routes answer 404, so this
  is in practice a user's delete whose memberships went and whose account's delete did not (`member_removed`, `via`
  `user_deleted`); that row is written before its change and records the attempt. The account's delete did not
  finish, so finish it; or, if that delete was refused and the membership removed by hand afterwards, decide whether
  the access comes back (never by re-adding the member under the hold). Also kept: a review link step 5 routed
  (judged by the link it saved); a source DynamoDB's sweep took whose copy in default is past its `ttl`.
- **Read again right before the mark: the participants** (`reread`, scripts/workspaces/migration_m3_checks.py
  `reread_participants`). The last check walks every table, so a one-click unsubscribe can land after its person's
  row was walked; the participants' table alone is walked again right before step 7 marks itself begun, an
  unsubscribe since carried as above and named, anything else a stop (`reread_refused`, at `reread`, its own reason
  as `step_reason`), before the mark, so M4's rollback is still the way back (unless an earlier run already began
  step 7: then `resume` again).
- **The seconds left:** the unsubscribe route writes the scope its token names. From step 5 on, every token the
  deployment held names default (the `participant-tokens` route), so an opt-out by it writes default's copy, the one
  that serves after the move. Only a token put after step 5's walk passed it still names no workspace: an opt-out by
  such a token that lands once the re-read has begun (its walk can pass a row before the person unsubscribes) reaches
  the deployment's row and no copy. The run's report
  says how long that window was through the close (`opening.reread_seconds`, from the re-read's start to the close's
  end) and what the re-read itself carried (`opening.reread_carried`).
- **`last_check_differs`** (by table and family: how many sources changed, are new, are gone): a write landed on the
  deployment's side after the delta, other than an unsubscribe (an unsubscribe beside any other change of the same
  row included); `gone` is a source the deployment lost while default still holds its copy (an erasure or a window
  that missed default's copy, or a hand delete), and a `changed` row may be an erasure's de-identification that
  missed default's copy: never undo either. An erasure run again would reach default's copy too (while default is
  `migrating` and once the mark names it: shared/retention.py), but an erasure of the deployment waits while M3's
  hold stands (jobs/retention/migration_hold.py), and a run stopped here is resumed only while the hold stands (the
  last check comes before step 7 marks itself begun, so `resume` past the hold's end refuses `hold_past_max`). So
  under the mark the way back is M4's rollback, a window's miss included: the waiting erasure runs once the hold ends
  or the rollback lifts the freeze, whichever comes first (it may have run already when you roll back: its audit row
  says when), and the next cut-over walks the deployment as it is. For a window nobody starts anything: the
  next daily window, once the freeze is gone, reaches default's copy too. Nothing is carried: the check is judged
  whole first. See "A rows stop here" above.
- **`last_check_row_refused`** (table, family, the rule's code): a source the copy's own rules refuse, written after
  the delta. See "A rows stop here" above.
- **`last_check_carry_failed`** (table, family): default's copy changed between the check's read and its carry, or
  did not read back as put. Default takes no writes until they open: find out why.
- **`last_check_members_differ`** (`not_listed`, `missing`, `role_differs`: counts): a member default holds whom no
  group lists, one it lost with no audit row of its membership ending, or a role that differs. The freeze refuses
  group changes in the app and a user's delete removes default's membership too, so each is a hand change (the
  console, a hand edit of a row). Nothing is written. Find out who made the change and why before anything else:
  **never give back access someone removed on purpose** (a group change made to take someone's access away is the
  owner's call: M4's rollback, or the owner's ruling); put back only a change made in error, then run again.

The MCP tokens and OAuth grants (every one step 5 moved to default; another workspace's are not compared):

Only their routing fields are compared (`TOKEN_ROUTING_FIELDS`, scripts/workspaces/migration_routes.py: what routes
a request and decides what it may do), the fields step 5 recorded; any other field (a token's name) is neither
recorded nor seen.

- **Passes, never a stop:** a token's or grant's use under the freeze. What a use writes is one closed list, none of
  it a routing field (`TOKEN_STAMP_FIELDS`: the last use, the rate and engineering windows, a grant's sign-in chain;
  a test holds the update expressions of these rows' writers, the MCP server, the grant store and the token's
  revoke, to it).
- **Carried, never a stop: a token's or grant's revoke during the freeze** (`DELETE /connect/tokens/<id>`,
  `DELETE /connect/oauth/grants/<id>`): re-recorded under step 5's record of the tokens
  (`MIGRATION#serving#tokens#revoked#…`, contentless: the row's digests), read back and named on the report
  (`carried`: kind `revoke`, family `token` or `grant`, its id), so the revoke is on record before writes open; a
  run taken again names it again (`carried_earlier`). M4's rollback does not need it (below). The revoke stands:
  nothing gives the access back.
  `POST /oauth/revoke` and a platform admin's revoke are the sign-in service's alone: no row moves, nothing to carry.
- **`last_check_tokens_differ`** (`unrecorded`, `unrouted`, `gone`: counts, never an id): a token or grant naming
  default that step 5 did not record (a scope or client changed, a grant added or consented again), one naming no
  workspace (minted after step 5's route), or one step 5 recorded that no row matches now. The freeze refuses every
  cause in the app, a person's own act included: approving their assistant's sign-in again from another workspace
  they belong to (`POST /connect/oauth/consent` with that workspace's header) would replace a grant naming default
  or the deployment, so while the freeze stands it refuses with the freeze's retryable 503 and the grant stays (a
  consent that replaces nothing, or another workspace's grant, goes through). So it is a hand change or a bug: find
  out who made it before anything else. Nothing is written. The way
  back is M4's rollback, as for the rows: it accepts a token or grant revoked during the hold whether or not this
  check carried it (a revoke before step 7 ran, one beside this stop, or one after the check: its report counts it,
  `revoked_in_hold`, and the revoke stands; it judges each from step 5's own record and reads no carry record), and
  it leaves a grant that names another workspace as it is.
- **`carry_record_malformed`**: a record under step 5's record of the tokens' `revoked#` rows holds no single digest
  and the one it replaced. Only this check writes them, so it is a hand edit or a bug: find out which.
- **`tokens_route_not_done`**: step 5's record of the tokens has no closing record saying done. A run whose route
  did not finish stops there, before its hold, and `resume` runs no route again, so this is a record changed by hand
  or a bug: find out which; the way back is M4's rollback (it undoes the route as far as its record goes).
- **`last_check_carry_failed`** (route `tokens`): a revoke's record did not read back as put. Run again.

#### M4's rollback: what it compares

Before it undoes step 5's routes, M4's rollback (scripts/workspaces/migrate_rollback.py) asks whether rolling back
loses anything written in default since M3's record (scripts/workspaces/migration_rollback_compare.py), under its own
hold, reading only; a refusal is `compare_refused` with the part (`compare_step`), its own reason
(`compare_reason`) and counts; an AWS error in a part is the run's own error (`status: error`, `compare_error`, its
code in `compare_reason`), never a difference: rerun. Plan the hold for it as for step 7's last check: one more read
of every table that moves on the deployment's side, and one of default's copies of them (the verify's read):

- **projects**: default's registry holds the deployment's ids, each claim names default (`projects_differ`).
- **members**: default's members against the groups; a member removed from default during the hold, its newest audit
  row saying so, is kept so and named on the report (`compared`, `members_removed_in_default`, and how many,
  `members_to_finish`: check it after every rollback): after the rollback default keeps the removal, but the
  deployment serves again from the groups, where that account still is (in practice a user's delete whose account's
  delete did not finish): finish that delete, or the next cut-over adds the member back from the groups. Anything else refuses
  (`last_check_members_differ`), as at step 7's last check.
- **settings**: default's plugin values, design tools and Exa key against the delta pass's records
  (`settings_differ`).
- **rows** (`rollback_rows`, two-sided): each copy step's table, default's copies against the copies the
  deployment's sources make now and the delta's records. Notes, never a stop (`compared`, `erased_in_default`, by
  family and count): an erasure's de-identification on both sides or step 7's carry (`matched_in_default`), a copy
  gone from both sides (`gone_both_sides`), a one-click unsubscribe in the deployment (`unsubscribed_in_deployment`:
  the deployment keeps its own row, the next cut-over copies it), a one-click unsubscribe in default during the hold
  (`unsubscribed_in_default`: from step 5's `participant-tokens` route on, an opt-out writes default's copy; the
  rollback writes it back, below), step 5's `deleted_at` on a project registry row (`deleted_marked`). Anything a rollback would lose refuses (`rollback_rows_differ`, by table, family and kind,
  counts only): `changed` (a copy changed in default alone, or a change the deployment alone took that is no
  removal), `removed_in_default` (a removal the deployment still has), `new_in_deployment` (a row the deployment
  took alone after the delta), `new_in_default` (a copy no source makes),
  `gone_in_deployment` (default still holds a copy whose source is gone: an erasure or a hand delete that missed
  default). A copy past its `ttl` on both sides is the sweep's; past it on one side only is `changed` (their `ttl`
  differ). A second copy in default naming one source is `new_in_default`; step 5's `deleted_at` counts only as its
  route recorded it. Find who made the change before anything else;
  never put back what an erasure removed. `rollback --apply` runs this comparison from the command line.

**The opt-outs made during the hold are written back.** Until step 5's routes are undone,
and for a while after (an unsubscribe already running; a request that starts later reads its token strongly
consistent and sees no stamp), an opt-out lands in default's copy. So after the undo the rollback waits as it does
before lifting the freeze (the longest function timeout plus twice a reader's cache, renewing its hold), then reads the participants again and writes each opt-out
made in default to the person's deployment row: `mark_unsubscribed`'s fields only (`status`, `unsubscribed_at` if it
has none, `updated_at`: the opt-out's own times), only while the row exists and is not unsubscribed already, each
with an audit row of its own, put only if new (voc-participants `AUDIT#migration_unsubscribe`, the time and the
run's holder, no address, the person's key only as the migration key's HMAC). These audit rows are kept for good, as
every `AUDIT#` row of the table is: no erasure finds them (they name no address), and nothing can link one to a
person without the migration key. The report counts them, on every later stop too (`unsubscribes_written_back`;
`unsubscribes_already`, a row unsubscribed already or gone from the deployment, left as it is). Both sides
unsubscribed, differing in the unsubscribe's own fields only, is a note (`unsubscribed_both_sides`). A read that is
not ready stops the rollback after the undo and before the unmark (`rollback_reread_refused`, its reason in
`compare_reason` and its counts; an AWS error is `rollback_reread_error`), as do a lost hold during the wait or
the write-back (`lock_lost`) and an AWS error or a lost connection in the write-back (`write_back_error`, its code,
the counts so far): the mark
stands and the routes stay undone, so rerun the rollback (its comparison then finds those rows as they are). The
rollback now waits twice, here and before it lifts the freeze, each the longest function timeout plus twice a
reader's cache (about 16 minutes each at 900 s): plan the hold for both.

**It does not read the objects back:** step 3's verify read every byte of default's copies
under the same freeze, the freeze refuses every other writer of them, and an erasure's removal of one is right to keep.

#### A delete that needs an operator

The `workspace-delete-needs-operator` alarm, or a resume refused with "The delete was resumed 10 times and did not
finish", means a workspace's hard delete stopped and no platform admin can resume it again. Until an operator acts,
the workspace stays `deleting`: its members are answered the one 404, and for M4's discard of the migration's
`default` no erasure and no retention window reaches the copies left (TENETS.md D5's named window). The manual step:

1. Read the job row, voc-workspaces `WSDELETE` / `<workspace id>`: `error`, `phase`, `checkpoint`, `counts`,
   `resumes`, and for a discard `discard`, `reviewer` and `report_sha256`. Read the job's logs
   (`/aws/lambda/voc-workspace-delete-…`) around `progress_at` for the error that repeats.
2. Fix the cause in the deployment, never in the row's data: a missing grant, a throttled table, a row of another
   workspace in the way. A code fault is fixed by a reviewed release.
3. Have a second person review what you found and the one change you will make to the job row: `resumes` set back
   to 0 (UpdateItem, conditioned on `resumes = 10` and on the job being stopped: `status = failed`, or `waiting` or
   `running` with `progress_at` more than an hour old, a job that died without ending failed), recorded in the
   review's ticket.
4. Make that change, then resume the delete from the platform console (or `POST
   /platform/workspaces/<id>/delete/resume`). The job goes on from its checkpoint; nothing is swept twice.
5. The resume writes its own audit rows (`resumed`, who and when); the ticket keeps the reset's why and its
   reviewer. A discard's run record stays its `MIGRATION#runs` row (scripts/workspaces/migrate_discard.py).

A delete is never cancelled back to `active` past its fence, and a discard never at all.

**Recipients.** All alarms notify ONE SNS topic, `voc-ops-alarms-<account>-<region>`,
created in VocCoreStack (encrypted with the Core KMS key, whose policy lets CloudWatch
use it only for this deployment's `voc-*` alarms in this account; TLS-only
publishes). Add or remove email addresses on the same card (at most 10). AWS mails
each address a confirmation link; the card shows **Pending confirmation** until it
is clicked, and nothing is delivered before then. A pending address added on the
card can be removed again; one added elsewhere (console, CLI) cannot be cancelled
until it is confirmed, and SNS deletes an unconfirmed subscription on its own. For
other channels (Slack via AWS Chatbot, PagerDuty, …) subscribe them to the topic
yourself; the card lists email recipients only.

**Permissions.** The logs API role may `PutMetricAlarm` / `DeleteAlarms` /
`DescribeAlarms` only on `arn:aws:cloudwatch:<region>:<account>:alarm:voc-alerts-<account>-<region>-*`,
and `Subscribe` / `Unsubscribe` / `ListSubscriptionsByTopic` only on the topic ARN.
Every route is admin-only. Addresses are never logged.

**Cost.** CloudWatch bills $0.10 per standard alarm metric per month (us-east-1, at the time of writing), and the
first 10 alarm metrics in an account each month are free. A metric-math alarm is billed per metric it reads, so the
one ingestor `SUM` costs the same as one alarm per ingestor, but notifies once. With the committed plugins (7
ingestors, 1 webhook) and the defaults (the engineering agents and the hard delete on), alerting reads 74 alarm
metrics, about $7.40 a month before the free tier: 8 queue alarms (8.00.00: the retention worker's failure record),
3 for the processor and the aggregator, 7 ingestors, 4 MCP, 4 engineering denied reads, 5 retention runs (8.00.00: a
skipped row naming no workspace, the worker's Lambda `Errors` and `AsyncEventsDropped`), 1 migration hold, 1 workspace delete, 23 for the freeze (one per function that refuses a write under it: 20 APIs, the
webhook and the engineering board and broker), 13 for the model refusals (one per surface), and since 8.00.00 1
aggregates mismatch, 1 unrecorded pull request, 1 refused plugin secret and 2 for the API's 4XX share. Without the
engineering agents it is 66. The topic adds no KMS key (it uses the Core key, the deployment's one customer-managed
key); SNS email delivery is free at alarm volumes. Check current CloudWatch and KMS pricing for your region.

**Upgrading from a release that deployed the alarms with CDK (before 5.00.00).** The next deploy deletes the
five `…-messages-visible` alarms and any `-c alarmEmail` subscription; the
`alarmEmail` context key is no longer read (remove it from `cdk.context.json`). Turn
alerting on in Administration → System → Logs → Alerts and add the addresses there.
<a id="failure-queue-alarms-alarmemail"></a>

**VocApiStack resource budget (for contributors).** A CloudFormation template holds at most 500 resources, and
VocApiStack is the largest. Each Lambda behind API Gateway therefore gets ONE invoke permission scoped to this
RestApi rather than CDK's default of two per method (`frugalIntegration` in `lib/stacks/api-routes.ts`), CORS
preflights exist only on resources that serve a browser method, and several route families sit behind a
`{proxy+}`. Never put a `{proxy+}` beside an existing `{param}` (or the reverse): API Gateway allows one variable
path part per level, and CloudFormation creates before it deletes, so the update fails.
`lib/stacks/api-stack-cors-preflight.test.ts`, `api-stack-snapstart.test.ts` (at least 75 resources of headroom,
measured in the largest shape: every plugin on and `-c snapStart=true`, which adds a version and an alias for each of
four functions) and `api-stack-invoke-permissions.test.ts` check these rules.

**No fixed cost by default (for contributors).** `lib/fixed-cost-guard.test.ts` synthesizes every stack, in the default
and the all-features shape, and fails on any resource or setting that bills whether or not the platform is used: WAF,
SnapStart, provisioned concurrency, NAT gateways, Elastic IPs, interface VPC endpoints, EC2 instances, ECS services,
RDS, ElastiCache, DAX, OpenSearch, MSK, Redshift, DocumentDB, Neptune, Global Accelerator, PROVISIONED DynamoDB or Kinesis capacity, an API Gateway cache cluster, a CloudFront dedicated IP, or a hosted zone
the app creates ([TENETS.md](../TENETS.md), tenet 7). Such a feature goes behind an opt-in context flag, listed in
`OPT_IN_FIXED_COSTS` (`lib/test-support/fixed-cost-rules.ts`) with exactly what it adds (today: `snapStart`, `enableWaf`, and `performanceTier`, which turns both on).
A new paid feature reads `enabledByOwnFlagOrTier` (`lib/utils/performance-tier.ts`) for its own flag and the tier. Lambda reserved concurrency costs nothing
and is allowed. The same gate counts the resources billed per resource per month (`COUNTED_FIXED_COSTS`): the default
synth and the all-features synth each hold exactly one customer-managed KMS key (the Core key; reuse it, with a narrow
key-policy statement for a service principal) and the known baseline of three Secrets Manager secrets (8.00.00: two of them retired for one release, [Upgrading to 8.00.00](#upgrading-to-80000-secrets-to-ssm); the release after lowers it). Both shapes share ONE baseline on purpose, so no context-gated feature may add a
key or a secret either. A count above its baseline fails; a count below it fails too, until the baseline is lowered.
Keys and secrets made at RUN time are not in any template, so the gate also refuses every grant of
`kms:CreateKey` or `secretsmanager:CreateSecret` in the app (`runtimeFixedCostFindings`, same file). A workspace's
credentials are SSM Parameter Store SecureStrings, standard tier, with no monthly fee (decision 19 of
[multi-workspace.md](multi-workspace.md#credentials)), so a workspace adds no fixed cost.

### Lambda sizing and post-deploy capacity check

Every function's MemorySize follows the sizing policy in [lambda-sizing.md](lambda-sizing.md): peak memory
≤ 70 % (≤ 60 % for variable-payload functions) and CPU ≤ 70 % of the function's share. After a deploy that
had traffic, run the read-only check (`voc-datalake/scripts/capacity/capacity-query.sh --hours 24`, or the
`E2E_OPS=1` ops specs in `frontend/e2e`). For a function the check flags, AWS Lambda Power Tuning is the next
step; the runbook is in [lambda-sizing.md](lambda-sizing.md).

### Log sweep after a deploy

`voc-datalake/scripts/ops/log_sweep.py` is a read-only Logs Insights sweep of one deployment, in two parts:

- **Lambda and workflow logs:** every `[<prefix>-]voc-*` Lambda's real log group, the Step Functions groups and the
  stacks' own groups (custom resources, Cognito triggers). Every ERROR / WARNING / CRITICAL line, traceback, timeout
  and access denial is listed, newest first, **e2e test traffic included** (marked `[e2e <run>]`): a test run never
  hides a server-side error.
- **API access log:** requests by status class (2xx, 3xx, 4xx, 5xx) for real and for e2e traffic. Every 5xx is
  listed. Every 4xx is listed except an e2e request that declared that exact status as expected: the suite marks
  each call it means to be refused (a permission gate, a fake id, a GET after a DELETE) with the User-Agent token
  `voc-e2e-expect/<status>[,<status>]` ([frontend/e2e/README.md → Test traffic tag](../voc-datalake/frontend/e2e/README.md#test-traffic-tag-538)).
  Those are counted, not listed; a 5xx is never treated as expected.

Exit code 1 means it found an error / warning line, a 5xx, or an e2e 4xx nobody declared; 0 means clean; 2 an AWS
error, no log groups or no API access log. Real traffic's 4xx (an expired session's 401) are listed but do not fail the sweep.

```bash
cd voc-datalake
.venv/bin/python scripts/ops/log_sweep.py --hours 2                  # since the deploy
.venv/bin/python scripts/ops/log_sweep.py --hours 24 --prefix acme   # a prefixed deployment
.venv/bin/python scripts/ops/log_sweep.py --hours 1 --pattern '/Task timed out/'
```

One known line is expected: the board PreSignUp trigger logs `SignUpRefusedError: domain_not_allowed` as an
ERROR when it refuses a sign-up by design.

### Reserved concurrency of the MCP endpoint (`-c mcpReservedConcurrency`)

`voc-mcp-global-api` reserves 20 concurrent executions by default, and the workspace export job
(`voc-workspace-export`, VocProcessingStack) reserves 10, and with the hard delete (on by default) the workspace
delete job (`voc-workspace-delete`) reserves 2 more, all taken from the account's unreserved Lambda pool, which must
stay at 100 or more: an account whose concurrency quota is under 130 (132 with the hard delete on) fails the deploy
(the stack that makes the reservation that no longer fits). Either raise the quota first, or deploy with
`-c mcpReservedConcurrency=<n>` (a whole number; the quota must then be at least `n` + 110, or `n` + 112 with the
hard delete on) or `-c mcpReservedConcurrency=0` (no reservation: the
endpoint shares the unreserved pool). Anything else fails the synth. The workshop artifacts
(`npm run generate:workshop-artifacts`, for accounts with 110 unreserved executions) pass both
`-c mcpReservedConcurrency=0` and `-c workspaceHardDelete=false`. See
[mcp.md → Alarms and concurrency](mcp.md#alarms-and-concurrency).

### SSM Parameter Store limits (a workspace's credentials)

A workspace's plugin credentials are standard-tier SSM SecureStrings, one per plugin namespace
([multi-workspace.md → Credentials](multi-workspace.md#credentials)). Two account-and-region limits apply, shared
by every deployment in the account and region (prefixed copies included) and by anything else there that uses
Parameter Store:

- **Throughput.** GetParameter and GetParametersByPath default to about 40 transactions a second per account and
  region (the standard throughput). Each ingestor run in a workspace makes one GetParameter; a webhook delivery at
  most one per workspace and plugin every 60 s in a warm container; the operator routes one or two per request; and
  (with the engineering agents, where the Fable retention record is made) the Agents API at most one a
  minute per warm function for the record, the first at the first request that needs it, one attempt (1 s connect,
  2 s read): a throttle keeps the last value read for that minute if it was read within the two minutes before, or,
  with none, refuses Fable for it. The bound is per warm function: a burst of cold starts can pass it for a minute.
  An ingestor's SSM client retries a throttle adaptively (up to 10 attempts, `shared/aws.py` `get_ssm_run_client`);
  the APIs' and the webhooks' (`get_ssm_client`) make 2 attempts (standard mode) with 2 s connect and 4 s read
  timeouts, so a credentials save (a read then a write) answers within API Gateway's 29 s even when throttled. A
  deployment whose scheduled fan-out or webhook traffic needs more raises it with the higher-throughput setting
  (`ssm update-service-setting`, `/ssm/parameter-store/high-throughput-enabled`), which is billed per API call.
- **Count.** At most 10,000 standard parameters per account and region: one per plugin with saved credentials in
  each workspace, across every deployment there.

### What a Python Lambda bundle contains

Every Python function's code asset is built by one helper, `pythonLambdaAsset` in
`voc-datalake/lib/utils/python-lambda-asset.ts`. Docker bundling mounts the source tree unfiltered as
`/asset-input`, so the staging `exclude` lists (`lambda-asset-excludes.ts`) decide only the asset hash; what
ships is what the bundling command copies, and every command ends by deleting `test/`, `tests/`,
`__pycache__/`, `.pytest_cache/`, `test_*.py`, `*_test.py`, `conftest.py`, `*.pyc` and `.env*` from the
output. A local `cdk synth` with Docker writes the bundles to `voc-datalake/cdk.out/asset.*` if you want to
inspect one. `lib/utils/python-lambda-asset.test.ts` checks every bundling command, and (when Docker and the
`public.ecr.aws/sam/build-python3.15` image are present locally) builds one bundle and checks its contents.

### Workshop Studio artifacts

`npm run generate:workshop-artifacts` (in `voc-datalake/`) synthesizes the five templates an AWS Workshop Studio
event deploys, with `-c protectData=false -c mcpReservedConcurrency=0 -c workspaceHardDelete=false -c workshop=true
-c engineeringAgents=false -c voicePersonas=false -c workspacesNative=true` and the workshop's model pin, then
`scripts/convert-template.mjs` makes them portable (asset bucket and prefix as parameters, the synth's region and
account as pseudo parameters) and writes them to the generated (gitignored) Workshop folder, under static/cfn.
`scripts/workshop-artifacts.test.ts` pins
those flags. The engineering agents and the voice personas stay out of a workshop: the agents' cache is a
container image in the CDK bootstrap image repository (and their harness images are pushed by an operator), the voice
relay reads its code from the CDK bootstrap bucket, and a Workshop account is not CDK-bootstrapped.
`-c workspacesNative=true` is given because the synth runs without AWS credentials, where the switch would resolve
off; a fresh deployment resolves it on.

CloudFormation refuses a template over 1,000,000 bytes, so the converter writes compact JSON, refuses a template past
the limit (and warns at 90%), and runs `scripts/compact-template.mjs` last: rewrites that mean exactly the same to
CloudFormation (an `Fn::Join` as one `Fn::Sub`, a `DependsOn` the properties already imply dropped, a
`Delete`/`Delete` deletion-policy pair dropped as the default, the CDK's cross-stack export names shortened to
`<Stack>:x<hash>`, template `Metadata` other than `AWS::CloudFormation::Interface` removed). Descriptions are never
rewritten. `scripts/convert-template.test.ts` holds each rewrite.

**`-c workshop=true`** (`lib/utils/fresh-workshop.ts` `isFreshWorkshop`; it needs `-c protectData=false`). A Workshop
event is always a fresh deployment into an empty account, deleted with the event: no upgrade, no migration, no data
from an earlier release. So the synth leaves out what exists only to carry an earlier deployment across an upgrade
(`lib/stacks/fresh-workshop.test.ts`), and nothing else:

| Left out | Why a fresh deployment never needs it |
|---|---|
| The retired `CdnSigningKeySecret` and `DesignIntegrationsSecret` (VocCoreStack), their exports, and the CDN signing custom resource's read of them | They exist so the 8.00.00 upgrade copies the old values into SSM ([Upgrading to 8.00.00](#upgrading-to-80000-secrets-to-ssm)); a fresh deployment's secrets would be empty, and the custom resource mints the key pair either way |
| The Cognito identity pool `VocIdentityPool` and its export | Read by nothing since 5.64.00; kept only because a deployed 7.x VocApiStack imports its id |
| `ReviewRegistriesMarkerReset` (and CDK's AwsCustomResource provider) | It deletes a review registries marker left by an older release; a fresh table holds none, and the stack's delete removes the table. The seed that writes a new deployment's marker stays |
| The retired shared plugin-credentials secret (VocIngestionStack), on workspaces only | Read by nothing on workspaces; kept only for the deployed stacks that import its ARN. Off workspaces it is the plugins' secret and stays |
| M3's hold-alarm schedule group and scheduler role (VocProcessingStack) | Used only by `scripts/workspaces/migrate_cutover.py run --hold`, the migration of an existing deployment |

Without the flag (every other deployment) the templates are as before.

<a id="data-retention-nothing-is-ever-deleted"></a>

## Data Retention: nothing is deleted while the platform runs

A VoC data lake reads and interprets customer feedback; while it runs it does not
delete it (apart from the opt-in per-source retention and erasure of
[Source policies](source-policies.md)). The platform enforces that at two layers;
deleting the stacks is the one way to remove everything:

- **No expiry.** Feedback items in `voc-feedback` carry no `ttl` (TTL is
  disabled on that table), and the aggregator writes its `METRIC#…` rows in
  `voc-aggregates` without one. `voc-aggregates` keeps TTL *enabled* because its
  operational rows (processor logs, voting sessions, fixtures) still expire.
  Every window accepts `days` from 0 to 9999, and `days=0` means all time.
- **No delete path.** The Data Explorer has no delete route
  (`/data-explorer/{proxy+}` carries GET and PUT only), its role holds no
  `s3:DeleteObject*` or `dynamodb:DeleteItem`, and `PUT /data-explorer/s3`
  refuses to overwrite an existing object under `raw/`. Category corrections and
  reprocessing update items in place.
- **Kept when the stacks are deleted.** `protectData` is on by default: the data tables, the
  raw-data bucket (`voc-raw-data-…`) and the KMS key that encrypts them stay in the account.
  Only a deployment with `-c protectData=false` deletes them with the stacks: see
  [Teardown](#teardown-with--c-protectdatafalse-back-up-first).

### Upgrading to 8.00.00: secrets to SSM

8.00.00 moves the deployment's own credentials out of Secrets Manager (about $0.40 a month per secret) into SSM
Parameter Store SecureStrings, standard tier (no monthly fee, 4 KB each), encrypted with the deployment's KMS key
(`lib/utils/deployment-parameters.ts`):

| What | Before | From 8.00.00 |
|------|--------|--------------|
| CloudFront URL-signing key pair | secret `voc-cdn-signing-key-<account>-<region>` | `/voc/cdn/signing-key` |
| Design-tool tokens (Figma, GitHub) | secret `voc/design-integrations-<account>-<region>` | `/voc/design/integrations` |
| Plugin credentials (deployment-wide) | secret `voc-datalake/api-credentials-<account>-<region>` | each workspace's `/voc/ws/{ws}/credentials/{plugin}` |

(On a prefixed deployment each name has its prefix: `/<prefix>-voc/…`, `<prefix>-voc-cdn-signing-key-…`.)

The two old secrets stay one release, read only by that copy, and only on a deployment that existed before 8.00.00: a
new deployment never gets them (`keepRetiredSecrets`, `lib/utils/retired-secrets.ts`, tenet 7). Without
`-c keepRetiredSecrets=true|false` a synth the CDK CLI runs decides the way it does [`enableProjectsTtl`](#projects-ttl):
the record `/[<prefix>-]voc/upgrade/retired-secrets` (`"true"` or `"false"`, written by every deploy, deleted with
VocCoreStack) decides, else they are built when VocCoreStack already exists and not when it does not. A read that
cannot be trusted stops the synth; a CLI run with no account does not build them (an existing deployment's deploy then
fails safe: CloudFormation refuses to drop an export its VocApiStack still imports). When the release after 8.00.00
removes them, the key
pair's secret is deleted (its value lives on in the parameter, so keeping it would only leave a private key behind),
and the tokens' secret follows `-c protectData` like the deployment's data (kept by default, for an operator to delete).

**Nothing to run.** The deploy is the upgrade step: VocCoreStack's `CdnSigningKeys` custom resource copies each old
secret's value into its parameter once, when the parameter does not exist yet, and never overwrites one that does.
The key pair keeps its public key, so no signed URL already handed out breaks; the tokens keep working without a
re-save. A read of an old secret that fails (other than "not there") stops the deploy rather than mint a new key.

**The plugin credentials.** A deployment not yet on workspaces (`-c workspacesNative` off: an existing deployment
before its migration) keeps the shared secret for its deployment-wide path, as before. A deployment on workspaces
reads every plugin's credentials from its workspaces' parameters only: no Lambda is told the secret, no role may
read or write it, and a plugin-settings request naming no workspace is a 409 `workspace_required`. The migration
into `default` ([multi-workspace.md](multi-workspace.md)) copies the shared secret's values into default's
parameters before the cut-over turns the switch on.

**The old secrets stay one release.** The deployed VocApiStack and VocProcessingStack import their ARNs, and
VocCoreStack and VocIngestionStack deploy first, so CloudFormation would refuse to drop an export still in use.
8.00.00 keeps them, retired: read by nothing but the one-time copy, their ARNs exported, and their removal policy now
the data's (`protectData`). The release after 8.00.00 removes them from the stacks: the key pair's secret is deleted
then, and under `protectData` (the default) the tokens' secret stays in the account; once you have checked the
parameters, delete what is left (with no recovery window, so check first):

```bash
aws ssm get-parameter --name /voc/cdn/signing-key --with-decryption --query Parameter.Name   # present
aws ssm get-parameter --name /voc/design/integrations --with-decryption --query Parameter.Name   # present once tokens were set
aws secretsmanager delete-secret --secret-id voc-cdn-signing-key-<account>-<region> --force-delete-without-recovery
aws secretsmanager delete-secret --secret-id voc/design-integrations-<account>-<region> --force-delete-without-recovery
# on workspaces, after the migration copied it into default:
aws secretsmanager delete-secret --secret-id voc-datalake/api-credentials-<account>-<region> --force-delete-without-recovery
```

Omit `--force-delete-without-recovery` for Secrets Manager's default 30-day recovery window (`restore-secret` undoes
the delete meanwhile). With `-c protectData=false` the release that removes them deletes them, and deleting the
stacks also removes the two SecureStrings (the custom resource's delete).

### The digest key (8.00.00)

A few short-lived rows are keyed by a person's address without storing it: a review link's reviewer counters
(`DCRATE#{share}#{digest}`), an `anyone` board's poster counters (`RATE#{board}#{digest}#{day}`) and, in a +1's
delete record, the +1's reference. Since 8.00.00 each digest is an HMAC-SHA256 of the trimmed, lower-cased address
under the deployment's own digest key, so no one who reads a table and knows an address can recompute it
(`lambda/shared/deployment_digest.py`). The key is 32 random bytes, hex, in the SSM SecureString
`/[<prefix>-]voc/digest/key` (standard tier, no monthly fee, the deployment's KMS key), minted once at deploy by
VocCoreStack's `CdnSigningKeys` custom resource and never replaced. The projects API and the engagement API read it
(`ssm:GetParameter` on that one name, the key's Decrypt through SSM for it alone); voc-retention does not (a +1
record it re-keys takes the erasure's own secret).

**Nothing to run.** The counters written before the upgrade keep their bare SHA-256 key and expire with their
`ttl` (two days); a reviewer or poster counted under the old key that day starts again under the new one, so the
day of the upgrade allows at most twice the daily budget once. Deleting the parameter and redeploying mints a new
key: every counter starts again, which is harmless. `-c protectData=false` removes the parameter with the stack.

### Move the prioritization ballots (8.00)

Since 8.00.00 every prioritization ballot is written to its board's own ballot partition (`PRIORITIZATION_BALLOTS`, a
workspace's `WS#{ws}#PRIORITIZATION_BALLOTS`), so voc-retention's and the row delete's grants there reach no row and
no scoring setup ([prioritization.md](prioritization.md#storage), TENETS.md tenet 6). The ballots written before
stay readable where they are until you move them; every reader and deleter reaches both partitions until a board's
done marker exists. **Move every board before you deploy the release after 8.00.00**: it drops the deletes on the
boards' own partitions and the readers' second partition, and a ballot left there would no longer be read, erased or
deleted with its row.

After the 8.00.00 deploy, from `voc-datalake/` with the operator's credentials (the core stack's
`AggregatesTableName` names voc-aggregates; voc-workspaces has no output: its name is the core stack's
`WorkspacesTable…` resource):

```bash
# 1. The dry run: how many ballots each board still holds in its own partition. Writes nothing.
.venv/bin/python scripts/projects/move_ballots.py --all --workspaces-table <prefix->voc-workspaces-<account>-<region>
# 2. The move: each ballot copied, read back, its removal recorded (AUDIT#delete, kind prioritization_ballot,
#    reason "moved: copy verified"; a workspace's record also in its AUDIT#WS#{ws}), the old one deleted only if
#    unchanged; then each board marked moved.
.venv/bin/python scripts/projects/move_ballots.py --all --workspaces-table <prefix->voc-workspaces-<account>-<region> \
  --apply --operator <your role name or user sub>
# 3. Again, until every board says "already moved" (a ballot saved or erased between the steps is left for the next run).
```

`--workspace ws_…` moves one workspace's board, and no option the deployment's alone. The run reads each board
strongly consistent and makes about six requests per ballot (three strongly consistent reads: the copy, its row and
the copy read back; then the copy's conditional put in a transaction with its row, the record and its workspace copy,
and the conditional delete): a few thousand ballots take minutes and cost cents. A row delete or a ballot saved during the run is safe (the copy moves the row's fence, and a changed ballot
is left), so the app may stay up; do not run it while the workspace migration's board step runs
(`scripts/workspaces/migrate_copy.py board`). The point-in-time recovery of voc-aggregates keeps the removed copies for
up to 35 days, as for every delete.

### Upgrading to 8.00.00: the legacy methodology backfill

A research report, PR/FAQ, PRD or prototype made before 6.04.00 stores no methodology block, so the project page shows
no gap for it. Run the one-off backfill once after deploying 8.00.00 (from `voc-datalake/`, with credentials for the
target account): it gives each such document the legacy block (`legacy: true`, nothing skipped, evidence unknown, a
`legacy_document` warning; [project-workspace.md](project-workspace.md#methodology)). It costs one Scan of voc-projects
(keys and whether a block is there) and one conditional UpdateItem per document it marks:

```bash
# Dry run (default): counts the documents without a block, by kind. Writes nothing.
.venv/bin/python scripts/projects/backfill_legacy_methodology.py --region us-east-1

# Apply: set the block on each, only while the row is there and still has none.
.venv/bin/python scripts/projects/backfill_legacy_methodology.py --region us-east-1 --apply --operator <your id>
```

It adds that one attribute and changes nothing else (no content, version or id; no delete), a block written meanwhile
is left, and a second `--apply` marks none. The table is the core stack's `ProjectsTableName` output, or
`--projects-table`.

### Upgrading to 8.00.00: the avatar thumbnails backfill

Since 8.00.00 a new persona avatar is stored with a 256 px WebP copy that the app shows
([project-workspace.md](project-workspace.md), "Thumbnails"); an avatar made earlier still names its 1536 px original.
Run the one-off backfill once after deploying 8.00.00 (from `voc-datalake/`, with credentials for the target account;
it needs Pillow, `pip install -r lambda/layers/signing-deps/requirements.txt`). It finds every persona row, a project's
and a company persona's, of the deployment and of every workspace, whose `avatar_url` names an original under the
persona's own prefix and no thumbnail, makes the thumbnail with the generator's function (`shared/avatar.py`
`store_thumbnail`) beside the original with the original's owner stamp, and sets the row's `avatar_url` to it only
while the row still names that original:

```bash
# Dry run (default): counts the personas without a thumbnail and why the others are left. Writes nothing.
.venv/bin/python scripts/projects/backfill_avatar_thumbnails.py --region us-east-1

# Apply: store each thumbnail, then point its row at it (conditional on the row naming the same original).
.venv/bin/python scripts/projects/backfill_avatar_thumbnails.py --region us-east-1 --apply --operator <your id>
```

`--workspace ws_…` takes one workspace's personas only. The original is never overwritten or deleted, and nothing is
deleted. A persona regenerated or edited meanwhile is left (its new avatar has its own thumbnail); the copy made for it
stays beside its original until the next regeneration's or the persona's delete sweeps them. It leaves, counted, an
avatar on a legacy flat key (`avatars/{id}.png`), an original gone or without an owner stamp, or stamped for another
container: those keep their original until regenerated. Safe to interrupt and re-run: a thumbnail an earlier run
stored is reused, and a second `--apply` changes nothing. It costs one Scan of voc-projects (persona rows' keys and
avatars), a HEAD per candidate, and per persona it points one GetObject (1-2 MB), one PutObject (about 10 KB) and one
conditional UpdateItem. The table is the core stack's `ProjectsTableName` output, or `--projects-table`; the bucket
its `RawDataBucketName`, or `--bucket`.

### Upgrading from 7.09.05 or earlier: the workspace counters' and the plans' registry backfills

Since 8.00.00 no operator step is needed: voc-retention runs both backfills itself
(`lambda/jobs/retention/layout_backfills.py`). Every daily retention window starts them, in their own invocation,
while a mark is missing:

- **The counters' `ws_counter`.** Each counter the aggregator writes for a workspace carries `ws_counter`, which a
  keys-only index (`gsi2-by-workspace-counter`) lists, so a workspace's hard delete removes every counter of it
  whatever its items. Rows written before 7.616.00 carry none: the step sets it on each (one keys-only Scan of
  voc-aggregates, one conditional UpdateItem per row it sets; a deployment's own `METRIC#…` rows and every other row
  are left as they are).
- **The plans' registry.** A plan approved in a workspace is listed in that workspace's agents registry, where the
  workspace's export and hard delete find it. Plans approved before 7.617.00 are listed nowhere: the step lists each
  (one Scan of voc-agents for the plans' `META` rows, three attributes read, one create-only PutItem per plan).

Each step writes its mark (voc-agents, `PLAN#registry_backfill` / `WS_COUNTER` and `MARK`,
`shared/plans_store.py`) only after a full pass that started at least 12 hours after its first: the first pass fixes
what is there, the second, a later day's, what code older than the release (still running while it deployed) wrote
meanwhile. So both marks are written within a day or two of the upgrade. Until then a workspace's export and hard
delete refuse by name instead of missing rows: the export fails with "Plans approved in this workspace before
7.617.00 are not all listed yet…" (export again later), the delete fails resumable in its counters or plans sweep
(`CountersBackfillPending`, `PlansBackfillPending`; resume it once the mark is there). A deployment born on
workspaces has the plans' mark from its creation (`born`), which stands for the counters' too. Progress is one row per
step in voc-aggregates, `LAYOUTBACKFILL` / `ws_counter` and `plans_registry`. New grants: the retention role's Scan
of voc-agents (the plans' keys and `workspace_id` alone, in its migration policy) and its PutItem there, held to a
workspace's agents registry and the marks' partition (`lib/stacks/retention-layout-backfills.ts`); no fixed cost.

The scripts stay as a manual fallback (from `voc-datalake/`, with credentials for the target account), for an
operator who wants the marks before the job has written them; a mark they write is taken as done:

```bash
# Dry runs (default): count the rows still in the old layout. Write nothing.
.venv/bin/python scripts/retention/backfill_ws_counter.py --stack VocCoreStack --region us-east-1
.venv/bin/python scripts/workspaces/plans_registry_backfill.py --agents-table <voc-agents table> --region us-east-1

# Apply: fix them (conditional and create-only, so safe to re-run or interrupt).
.venv/bin/python scripts/retention/backfill_ws_counter.py --stack VocCoreStack --region us-east-1 --apply
.venv/bin/python scripts/workspaces/plans_registry_backfill.py --agents-table <voc-agents table> --region us-east-1 --apply
```

The plans script writes its mark at the end of its first full `--apply`; the counters script writes none (the job's
counters step marks after its own passes).

### Upgrading from a release with a 90-day TTL (before 2.03.00)

Older releases stamped a `ttl` on feedback items and `METRIC#` rows, and releases before 5.76.00 on the import
history (`IMPORT_RUN`, `IMPORT_RUN#{run_id}`) and the MCP token audit (`MCPAUDIT#{token_id}` in voc-jobs). Current
code writes none, but items written before the upgrade still carry it, and those rows would
keep expiring because the aggregates and jobs tables keep TTL enabled (the last audit rows around 2027-01-31). Run the
migration once, promptly after deploying (from `voc-datalake/`, with credentials for the target account):

```bash
# Dry run (default): scans and reports what it would change. Writes nothing.
.venv/bin/python scripts/retention/remove_ttl.py --stack VocCoreStack --region us-east-1

# Apply: REMOVE ttl from feedback items, METRIC# rows, the import history and the MCP token audit, and lower the
# earliest-data watermark (METRIC#meta / earliest_date) to the oldest feedback date.
.venv/bin/python scripts/retention/remove_ttl.py --stack VocCoreStack --region us-east-1 --apply

# Explicit table names instead of reading them from the stack outputs
.venv/bin/python scripts/retention/remove_ttl.py \
  --feedback-table <voc-feedback-name> --aggregates-table <voc-aggregates-name> --jobs-table <voc-jobs-name> --apply
```

Every write is conditional and idempotent, so the script is safe to interrupt
and re-run. It never deletes anything. Without the watermark, `days=0` falls
back to a 365-day window until the aggregator records a new earliest date.

### Memory and autonomous agents: model requirement

Memory dedup and recall use the Titan Text Embeddings V2 model (`amazon.titan-embed-text-v2:0`), which must be
available in the deployment region. Both features start empty: no agent runs until an admin creates and enables
one, and the memory scanner starts learning from assistant sessions that have been idle for 30 minutes on its
15-minute tick. See [Memory](memory.md), [Autonomous agents](autonomous-agents.md) and
[Company context](company-context.md).

### Teardown with -c protectData=false: back up first

By default (`protectData` on, [below](#production-protectdata)) deleting the stacks
leaves the customer data in the account. A deployment that should leave nothing
behind (a demo, a workshop) runs with `-c protectData=false`, and **that value must
be deployed BEFORE the stacks are deleted**: CloudFormation applies the deletion
policies of the template it last deployed, so a `cdk destroy` of a stack deployed
with the default keeps its tables, the raw-data bucket, the user pool and the KMS
key, whatever `-c` the destroy itself gets:

```bash
npm run deploy:infra -- -c protectData=false   # switches the deletion policies, replaces nothing
npm run destroy                                # now a full cleanup
```

Deleting the stacks (`npm run destroy`, `cdk destroy --all`, or deleting them in
the CloudFormation console) after such a deploy is a **full cleanup**: no customer
data is left behind in the account. With the Core stack go the customer-data tables
(`voc-feedback`, `voc-aggregates`, `voc-projects`, `voc-memory`, `voc-agents`, `voc-conversations`, `voc-radar`,
`voc-participants`, `voc-feature-requests`, `voc-workspaces`, and with the engineering agents `voc-engineering`), the operational tables, the design-tool tokens and the CDN signing key pair (SSM SecureStrings, removed by the custom resource that wrote them; and in 8.00.00 their two retired secrets), every bucket and
the KMS key, and with VocApiStack the deployment's Radar Exa key parameter (8.00.00, [radar.md](radar.md)):

- **Buckets are emptied first.** The raw-data bucket (`voc-raw-data-…`) is
  versioned; its `autoDeleteObjects` custom resource deletes every object
  version and delete marker, then CloudFormation deletes the bucket.
- **A replacement never deletes data.** Only deleting the stack does: the data
  tables, the raw bucket, the KMS key and the Cognito user pool carry
  `UpdateReplacePolicy: Retain`, so a change that forces CloudFormation to
  replace one leaves the old resource for you to migrate or remove. One caveat:
  the raw bucket's `autoDeleteObjects` provider still empties the OLD bucket
  when the bucket's name changes, so never change `deploymentPrefix` (or the
  account/region suffix) of a live deployment.
- **Tables have no deletion protection** (it would block the teardown) and keep
  point-in-time recovery on. DynamoDB keeps a **system backup** of each deleted
  PITR table for 35 days.
- **The KMS key is scheduled for deletion with a 30-day pending window** (the
  maximum KMS allows). Until the window ends the deletion can be cancelled with
  `aws kms cancel-key-deletion --key-id <key id>`; afterwards anything still
  encrypted with that key, including those system backups and any on-demand
  `create-backup` backup you took, can no longer be restored. Keep your copy
  outside the key (below).
- A redeploy into the same account and region starts with empty tables and
  buckets.

To keep a copy, back up **before** deleting, into a bucket that is not part of
the platform (from any shell with credentials for the account; replace the
placeholders):

```bash
BACKUP_BUCKET=<your-backup-bucket>   # created outside the VoC stacks
ACCOUNT=<account id>; REGION=<region>

# Raw data lake (current object versions); with the engineering agents, their workspace bucket too
aws s3 sync "s3://voc-raw-data-${ACCOUNT}-${REGION}" "s3://${BACKUP_BUCKET}/voc-raw-data/"
aws s3 sync "s3://voc-eng-workspace-${ACCOUNT}-${REGION}" "s3://${BACKUP_BUCKET}/voc-eng-workspace/"

# Every customer-data table, exported from point-in-time recovery to S3. Exports run
# asynchronously and read from PITR, so they do not consume table capacity.
# (Drop voc-engineering from the list on a deployment with -c engineeringAgents=false.)
for table in voc-feedback voc-aggregates voc-projects voc-memory voc-agents voc-conversations voc-radar voc-participants voc-feature-requests voc-workspaces voc-engineering; do
  aws dynamodb export-table-to-point-in-time \
    --table-arn "arn:aws:dynamodb:${REGION}:${ACCOUNT}:table/${table}-${ACCOUNT}-${REGION}" \
    --s3-bucket "${BACKUP_BUCKET}" --s3-prefix "voc-dynamodb/${table}" \
    --export-format DYNAMODB_JSON --s3-sse-algorithm AES256 \
    --region "${REGION}"
done

# Wait until every export reports COMPLETED before deleting the stacks
aws dynamodb list-exports --region "${REGION}" \
  --query 'ExportSummaries[].[ExportArn,ExportStatus]' --output table
```

Under a deployment prefix the names carry it (`<prefix>-voc-feedback-…`); the
exact names are the `VocCoreStack` resources (`aws cloudformation
list-stack-resources --stack-name VocCoreStack`). `--s3-sse-algorithm AES256`
keeps the export readable after the platform's KMS key is gone. An export can be
loaded into a new table with `aws dynamodb import-table`.

**Upgrading from a release before 5.00.00** changes only the
`DeletionPolicy` of those resources (and sets the KMS key's pending window); the
next deploy deletes and replaces nothing. Data is removed only when the stacks
are deleted. Releases before 5.00.00 retained the customer-data resources, so a
stack deleted earlier may have left them in the account: delete those by hand
once you no longer need them.

`lib/stacks/core-stack-teardown.test.ts` checks these policies, with `protectData` on (the default) and off.

### Production: protectData

**`protectData` is on by default.** Every deployment keeps its data
whatever happens to the stacks; only a demo, workshop or temporary environment
turns it off:

```bash
npm run deploy:infra                             # protected (the default)
npm run deploy:infra -- -c protectData=false     # a demo: data is deleted with the stacks
# or in voc-datalake/cdk.context.json: { "protectData": false }
```

With it on (lib/utils/data-protection.ts):

- the data tables, the raw-data bucket, the KMS key, the secrets 8.00.00 retires
  (`voc/design-integrations`, `voc-cdn-signing-key`, and the shared plugin-credentials secret) and the Cognito user
  pool use CloudFormation's `RetainExceptOnCreate`; the design-tool tokens' and the CDN key pair's SecureStrings are
  never removed with the stack:
  deleting the stacks, or a change that replaces one of them, leaves the
  resource and its data in the account (a failed FIRST deploy still cleans up);
  so does the projects' switch's record, the SSM parameter
  `/[<prefix>-]voc/projects/workspaces-native` (only where `workspacesNative` is
  on, [above](#deploy-options-reference)), which says where those tables keep
  their projects;
- every DynamoDB table and the user pool get **deletion protection**, which also
  blocks a delete from the console, the CLI or an SDK;
- the raw-data bucket has **no auto-delete provider**, so neither a teardown nor
  a rename (a changed `deploymentPrefix`) can empty it;
- every Lambda, API Gateway and Step Functions log group is **retained** on stack
  deletion, and the S3 server access-log bucket is kept too. Every log keeps
  **30 days** in every deployment (one retention for
  every operational log; audit evidence lives in DynamoDB audit rows such as
  `AUDIT#retention` and the MCP token audit, not in logs); an unprotected
  deployment deletes its log groups with the stacks. Compliance checks that expect
  a year, such as the AWS Config rule `cw-loggroup-retention-period-check` and the
  Security Hub control `CloudWatch.16`, report these log groups as non-compliant
  by design; a deployment that must pass them raises `LOG_RETENTION`;
- every stack gets CloudFormation **termination protection**.

Only the value `true` or `false` is accepted; anything else (a typo) fails the
synth rather than guessing. Switching an existing deployment either way changes
deletion policies and protection only, nothing is replaced.

To tear down a protected deployment on purpose, deploy once with
`-c protectData=false` (or remove deletion protection by hand), turn termination
protection off (`aws cloudformation update-termination-protection
--no-enable-termination-protection --stack-name <stack>`), then delete the
stacks. The website bucket and the operational queues hold no customer data and are
always deleted with their stacks.

**A redeploy after a protected teardown.** If the stacks were deleted while
protected, the retained resources stay under their fixed names (tables, the
raw-data and access-log buckets, the user pool, the KMS key alias, the
retired secrets (above), the log groups (the two SecureStrings stay too and are reused), and on a deployment born on
workspaces the switch's SSM parameter: a new deploy with the switch on fails on
its fixed name ("already exists") and one with it off is refused by its read,
so delete it with the tables, `aws ssm delete-parameter --name
/[<prefix>-]voc/projects/workspaces-native`). A new deploy into the same
account and region then fails while they exist ("already exists"). Either delete
them by hand once you no longer need them (turn off DynamoDB and Cognito deletion
protection first; the KMS key is scheduled for deletion with
`aws kms schedule-key-deletion`), or deploy the new copy with a different
`-c deploymentPrefix=<prefix>`, which gives every resource a new name.

### App sign-in flows

The web app client (`lib/stacks/core-auth.ts`) allows `ALLOW_USER_SRP_AUTH` (the password sign-in, Amplify's
default), `ALLOW_USER_AUTH` (choice-based sign-in, which passkeys use) and `ALLOW_REFRESH_TOKEN_AUTH`. Since 8.00.00 it
no longer allows the plain-password `ALLOW_USER_PASSWORD_AUTH`: SRP proves the password without sending it, and AWS
recommends it over the plain flow
([Cognito: authentication flows](https://docs.aws.amazon.com/cognito/latest/developerguide/amazon-cognito-user-pools-authentication-flow-methods.html)).
`aws cognito-idp initiate-auth --auth-flow USER_PASSWORD_AUTH` is therefore refused; a script that needs an id token
runs `node frontend/scripts/cognito-id-token.mjs <UserPoolId> <UserPoolClientId> <username>` with the password in
`VOC_TEST_PASS` (Amplify's SRP in Node; `scripts/test-api.sh` does this). The pool's `PASSWORD` first factor covers
both the plain and the SRP challenge of `USER_AUTH`, and Cognito cannot allow one without the other.

**Password policy.** Since 8.00.00 an app pool password has at least **15 characters** (it was 8), with an uppercase
letter, a lowercase letter, a digit and a symbol, with or without `-c requireMfa=true`
(`lib/utils/app-password-policy.ts`). NIST SP 800-63B-4 requires 15 characters for a password that is the only factor
([§3.1.1.2](https://pages.nist.gov/800-63-4/sp800-63b.html)), which it is while MFA is off (the default), and the
bootstrapped `admin` is also a platform admin. With MFA required the same rule stays, so a deployment never gets a
weaker rule by turning MFA on. The sign-in page's new-password step and **Account → Change password** check the same
length before they call Cognito. Cognito checks the policy only when a password is set or changed: an existing
shorter password keeps working until its owner changes it, or an administrator resets it. The admin bootstrap's
temporary password (16 characters) and the e2e users' passwords (`e2e-users.sh`, 32) already meet it, and Cognito's
own temporary passwords (a user added from **Users**) follow the policy. The board pool keeps its 16 characters.

### Passkeys

The app user pool offers **opt-in passkeys** (WebAuthn): after sign-in the app
asks each person once whether to add one, **Account → Profile → Passkey** lists
theirs, adds one later and removes one (a lost or replaced device; Amplify
`deleteWebAuthnCredential`, the person's own token), and **Login** has *Sign in with a passkey* (type the username or email
first). The password keeps working and MFA is not enforced. In the stack
(`lib/stacks/core-auth.ts`): the pool is on the **Essentials** plan, allows
`PASSWORD` and `WEB_AUTHN` as first factors with user verification required, and
its relying party is the site's own CloudFront domain; the web client has the
`USER_AUTH` flow. `config.json`
carries `features.passkey: true`, and the SPA offers nothing in a browser
without WebAuthn. Essentials bills about $0.015 per monthly active user after the
first 10,000, which are free. A passkey is bound to the domain: moving the site
to another domain means everyone adds a new one.

**MFA is not required by default, and passkeys do not change that for cdk-nag.** cdk-nag's `AwsSolutions-COG2`
passes only when a pool's `MfaConfiguration` is `ON` (required): it stays acknowledged on the board pool, and on the
app pool unless the deployment requires MFA ([below](#required-mfa--c-requiremfa)). In Cognito a passkey is a
FIRST factor and cannot be a second factor after a password. With MFA required, a passkey with user verification
counts as multi-factor only when the pool's WebAuthn `FactorConfiguration` is `MULTI_FACTOR_WITH_USER_VERIFICATION`,
and every person who still signs in with a password must also set up TOTP, SMS or email MFA
([Cognito: things to know about MFA](https://docs.aws.amazon.com/cognito/latest/developerguide/user-pool-settings-mfa.html)).
The board pool signs in with an emailed code, and Cognito refuses required MFA in a pool that allows `EMAIL_OTP`.

### Required MFA (`-c requireMfa`)

Off by default. Deploy with `-c requireMfa=true` (or `"requireMfa": true` in `cdk.context.json`, kept on every later
deploy; `lib/utils/require-mfa.ts`) and the app user pool requires a second factor at every sign-in: a code from an
authenticator app (TOTP software token). It is the only second factor: no SMS (a per-message charge and an SNS role)
and no email codes, so the flag adds no cost.

- **Nobody is locked out.** Cognito answers a person who has no authenticator app yet, every existing user included,
  with a setup step at their next sign-in, after their password (and after the first-login new password): the sign-in
  page shows a QR code and the same key as text, and the person signs in with the app's first code. Every later
  sign-in asks for the app's current code. The MCP OAuth consent page signs in through Cognito's hosted UI, which
  runs the same setup itself.
- **Passkeys are off with it.** Cognito refuses a passkey as the first factor in a pool that requires MFA (unless
  passkeys count as multi-factor and each person turns that on for themselves), so the pool allows the password alone,
  `PasskeyAvailable` and config.json `features.passkey` are `false`, and the app offers no passkey sign-in, prompt or
  Account → Passkey section. Registered passkeys stay stored, and work again if the flag is turned off.
- **A lost phone.** An administrator turns the person's authenticator off, and Cognito asks them to set up a new one
  at their next sign-in:
  `aws cognito-idp admin-set-user-mfa-preference --user-pool-id <UserPoolId> --username <username> --software-token-mfa-settings Enabled=false,PreferredMfa=false`.
  Check this once on your deployment before you rely on it: Cognito documents that people cannot turn a factor off
  themselves while MFA is required, and the administrator's call is the recovery path. Turning the flag off and
  deploying is the fallback that always works.
- **Scripted sign-ins.** `scripts/test-api.sh` (SRP, through `frontend/scripts/cognito-id-token.mjs`) and the
  production e2e suite (the sign-in page) sign in with a password alone, so they cannot sign in to a deployment that
  requires MFA.
- **The board pool is unchanged** (an emailed code; Cognito refuses required MFA there), and so is everything a board
  or review-link visitor sees.
- cdk-nag's `AwsSolutions-COG2` passes on the app pool, so its acknowledgement is withdrawn there with the flag on.

Turning it on or off is an in-place update of the pool (no replacement, no lost user). Turned off again, sign-in asks
for no code, and the authenticator apps people set up stay registered for the next time.

### AWS WAF and Cognito Plus (opt-in)

Both are off by default and turned on per deployment, each with its own flag, or together with
`-c performanceTier=true` (the one switch for every paid optimisation).

**AWS WAF (`-c enableWaf=true`, `lib/utils/waf.ts`).** Two web ACLs, each allowing by default and holding the AWS
managed rule groups Amazon IP reputation list, Known bad inputs and the Core rule set (CRS), plus a per-IP rate-based
rule (5-minute window):

| Web ACL | Where | Protects | Rate limit per IP |
|---|---|---|---|
| `FrontendWebAcl` (scope `CLOUDFRONT`) | `VocWebSearchStack`, us-east-1 (CloudFront requires it there) | the SPA distribution, incl. `/avatars/*` and `/prototypes/*` | 10,000 requests |
| `ApiWebAcl` (scope `REGIONAL`) | `VocApiStack`, the app region | the API `v1` stage (the per-method throttles stay) | 5,000 requests |

The rate limit counts requests per source IP over 5 minutes, so a team behind one egress IP (an office NAT, a VPN)
shares it: on the API, 5,000 requests is about 16 a second for everyone together, and the SPA polls while assist jobs
and chat sessions run. A blocked caller gets a bare 403 that names no limit. The production e2e suite runs from ONE runner IP and makes
thousands of API calls (about 1,000 of them deliberate 4xx), so against a WAF deployment it can hit the limit too.
Raise `WAF_RATE_LIMIT_PER_5_MIN` in `voc-datalake/lib/utils/waf.ts` for a large team or before an e2e run.

On the API seven CRS rules are overridden to **count**, because signed-in callers legitimately send what they block:
`GenericRFI_QUERYARGUMENTS` (an MCP client's RFC 8252 loopback callback, `redirect_uri=http://127.0.0.1:<port>/…`),
`SizeRestrictions_QUERYSTRING` (query strings over 2 KB: `GET /projects?ids=` takes up to 200 ids),
`SizeRestrictions_BODY` (bodies over 8 KB: CSV and JSON imports, conversation saves, documents),
`GenericLFI_BODY`, `GenericRFI_BODY` and `EC2MetaDataSSRF_BODY` (`../`, URLs with an IPv4 host and
`169.254.169.254` inside stored text, which the chat resends on every turn) and `CrossSiteScripting_BODY` (stored
documents, prototypes, reviews and assistant answers contain HTML). A counted rule still labels the request, and a
fifth rule after the CRS, `BlockCountedCrsOnPublicRoutes`, **blocks** a request carrying one of those labels on an
unauthenticated route, so the full CRS applies there. The exceptions a legitimate public request needs stay counted:

| Public route (with or without the `/v1` stage prefix) | Still counted there | Why |
|---|---|---|
| `POST /feedback-forms/{id}/submit` | the five body rules | feedback text up to 10,000 characters plus custom fields, or a prototype pin up to 24,000 bytes; and a customer's own words (`<div>`, `src/../lib`, a pasted stack trace, a link to an IPv4 host) are feedback, stored as data |
| `POST /voting-sessions/{id}/submit` | the five body rules | a ballot's `notes`, up to 2,000 characters of free text (2,000 characters outside the BMP are 8,000 bytes of UTF-8, over the size rule's 8 KB) |
| `POST /webhooks/{plugin}` | the five body rules | a GitHub issue payload is over 8 KB and carries HTML, paths and URLs; the handler checks the HMAC signature first |
| `GET /oauth/authorize` | `GenericRFI_QUERYARGUMENTS` | the loopback `redirect_uri` |
| `POST /oauth/register`, `POST /oauth/token` | `GenericRFI_BODY` | the loopback `redirect_uris` / `redirect_uri` in the body |
| every other public route (`/feedback-forms/{id}/config`, `/iframe` and `POST …/events`, `/voting-sessions/{id}/config`, `POST /unsubscribe`, `/.well-known/*`, `GET /oauth/callback`, `POST /oauth/revoke`) | nothing | small bodies and short queries only |

Cognito- and MCP-token-authorized routes keep all seven exceptions. The route list is
`PUBLIC_API_ROUTES` in `voc-datalake/lib/utils/waf-crs-scope.ts`; `lib/waf-public-routes.test.ts` fails when an
unauthenticated API method is missing from it or an authorized one matches it. The matcher URL-decodes the path
first, and a `{param}` matches one or more decoded segments (API Gateway routes `a%2Fb` to one parameter, which the
decode turns into `a/b`). On the CloudFront ACL only `GenericRFI_QUERYARGUMENTS` counts, and its fifth rule,
`BlockQueryRfiOutsideOAuthConsent`, blocks it on every path except the SPA's consent page `/oauth/authorize`.

**Check the scope rule once after turning WAF on.** Its label keys are copied from the AWS rule group page, and no
offline test can prove a label string. Send one request that trips a counted rule on a public route, e.g.
`curl -X POST "$API/unsubscribe" -H 'Content-Type: application/json' -d '{"token":"<script>alert(1)</script>"}'`:
it must answer 403 (blocked by WAF, not the handler's 200), and the blocked sample must name the
`BlockCountedCrsOnPublicRoutes` rule (the web ACL's sampled requests, or that rule's `BlockedRequests` metric in
`AWS/WAFV2`). A 403 from another rule, e.g. Known bad inputs, proves nothing about the scope rule: try another body.
Capacity: 986 WCU on the API ACL and 941 on the CloudFront ACL, under the 1,500 a web ACL includes.

**WAF logs (part of the WAF opt-in, `lib/utils/waf-logging.ts`).** Each web ACL logs its traffic to its own
CloudWatch Logs group, beside its metrics and sampled requests: `aws-waf-logs-[<prefix>-]voc-api-waf-<account>-<region>`
in the app region (`VocCoreStack`, since 8.00.00: the API ACL and its logging configuration stay in `VocApiStack`) and
`aws-waf-logs-[<prefix>-]voc-frontend-waf-<account>-us-east-1`
(`VocWebSearchStack`, since WAF delivers only to a group in the web ACL's own region). A record holds the action, the
terminating and non-terminating rules, the labels, the client IP and country, the method and the request headers,
never the body. Written as `REDACTED`: the `Authorization` and `Cookie` headers, so no Cognito or MCP token reaches a
log, and (8.00.00) the URI path, the query string and the `Referer` header, because several of them are bearer ids: a
ballot's session id (`/voting-sessions/{id}/…`, the SPA's `/vote/{id}`), a review link's id (`/review/{id}`), an
OAuth code, the unsubscribe and email tokens. The trade-off: a WAF record does not say which route a request hit; the
rule, the labels and the client say why it was blocked, and the API access log gives the route (without its ids, for
the same reason). The groups keep the operational retention (30 days, like every log of the app) and are deleted with
their stack. With `-c inferenceScope=eu` the CloudFront ACL logs nothing (its group would be in us-east-1,
[eu-deployment.md](eu-deployment.md)); the API ACL logs in the EU app region. Read a blocked request with Logs
Insights on the group, e.g. `filter action = "BLOCK" | fields @timestamp, terminatingRuleId, httpRequest.clientIp`.
The first deploy with WAF on adds the CloudWatch Logs resource policy that lets WAF's log delivery write (CDK's
CloudFormation execution role holds the permission); if the logs stay empty, check that policy
(`aws logs describe-resource-policies`). With WAF on, `VocWebSearchStack` is created even when web search is off and no use-case
form is filed, and `VocCoreStack` reads the CloudFront ACL's ARN from it: a CloudFormation export when the app region
is us-east-1, CDK's SSM-backed cross-region reference otherwise (the same mechanism the API and processing stacks use
for the web-search gateway; the account needs a us-east-1 bootstrap). To turn WAF off again, deploy `VocCoreStack`
first (it stops reading the ARN), then the rest; a single `--all` run can stop on "export in use".
If `VocWebSearchStack` existed only for the web ACL (web search off with `-c enableWebSearch=false`, no use-case
form, or an `inferenceScope=eu` deployment), the app no longer builds it once WAF is off, so `cdk deploy --all`
leaves it, and its paid ACL, in place: delete it yourself afterwards,
`aws cloudformation delete-stack --region us-east-1 --stack-name <prefix->VocWebSearchStack`.

Price ([AWS WAF pricing](https://aws.amazon.com/waf/pricing/)): $5.00 per web ACL and $1.00 per rule or managed rule
group per month (prorated hourly), plus $0.60 per million requests. Each ACL holds five billed rules (three managed
rule groups, the rate-based rule and the scope rule), so about $10 a month each, **$20 a month for both**, plus the
requests (10 million a month adds $6). The managed rule groups
used here carry no extra subscription fee. The WAF logs have no fixed charge: CloudWatch Logs bills them as vended
log delivery per GB, plus storage for the 30 days
([WAF logging pricing](https://docs.aws.amazon.com/waf/latest/developerguide/logging-pricing.html),
[CloudWatch pricing](https://aws.amazon.com/cloudwatch/pricing/) → Logs → Vended Logs).

**Cognito Plus (`-c cognitoPlus=true`, `lib/utils/cognito-plus.ts`).** Both user pools move from Essentials to Plus,
with threat protection (compromised-credential detection, adaptive authentication) in **audit** mode: every sign-in
is scored and its risk recorded, nothing is blocked, so it cannot lock anyone out. Review the risk events, then switch
to full function in the console or in code if you want enforcement. Passkeys and the board's email codes keep working
(Plus includes Essentials). Price ([Cognito pricing](https://aws.amazon.com/cognito/pricing/)): $0.020 per monthly
active user with no free tier, against Essentials' $0.015 after 10,000 free; 1,000 active users cost $20 a month on
Plus and nothing on Essentials. Usage-based, so no fixed cost.

## Frontend Deployment

### Option 1: Via CDK

`VocApiStack` uploads the built frontend (`voc-datalake/frontend/dist`) and writes its `config.json`. CDK does not
build the frontend, so build it first:

```bash
npm run build                 # from the repository root
cd voc-datalake && npm run deploy:api
```

### Option 2: Direct Deployment (Faster for Updates)

For frontend-only changes, use the direct deployment script:

```bash
npm run deploy:frontend
```

This script:
1. Fetches environment config from CloudFormation
2. Builds the frontend (`npm run build`)
3. Syncs to S3
4. Invalidates CloudFront cache

### Frontend Caching Model

The caching rules make sure a returning browser never mixes a new app with old locale files:

- **Hashed assets** (`dist/assets/*`) upload with
  `Cache-Control: public,max-age=31536000,immutable`. Content-hashed
  names change on every code change, so they can cache forever.
- **Stable-name files** (`index.html`, `config.json`, `locales/**`,
  manifests) upload with `Cache-Control: no-cache`, so browsers revalidate
  with ETags (cheap 304s) and never serve a stale copy. Without this header,
  browsers apply *heuristic* caching (about 10 % of the object's age) and can serve
  old locale files for days, whatever CloudFront invalidations run.
- **Locale URLs are version-stamped** (`/locales/en/common.json?v=<git-sha>`
  via `import.meta.env.APP_VERSION`, injected at build): each new bundle
  requests URLs that no old cache entry can match.
- The assets sync does **not** `--delete`: visitors holding a
  previously cached `index.html` still reference the previous deploy's
  chunks, and deleting them would turn a stale but working page into 404s.

### The web app's form-action (7.45.00)

The SPA's Content-Security-Policy (`voc-datalake/lib/stacks/core-cdn.ts`, the CloudFront response headers policy)
lets its forms post to the app itself (`form-action 'self'`) and, with the engineering agents (on by default), to one more
origin, `https://github.com` (`spaFormActions`): the in-app GitHub connect flow posts the server's App manifest to
GitHub's "new GitHub App" page (Agents → Connections, **Create the App on GitHub**). No other origin, and no wildcard:
GitHub's subdomains are not admitted. The referrer policy stays `same-origin`, so the page GitHub sends the browser
back to (with the App's one-hour code in its address) sends no referrer to another origin, and the page takes the
code and the state out of its address as it reads them (a replace, so no history entry keeps them) and exchanges the code at once. The
address with the code is a request to CloudFront like any other: where CloudFront's access logs are on, they keep
its query; the code is single-use and spent within seconds. With `-c engineeringAgents=false` the form-action is `'self'` alone.

### Frontend Build Process

```bash
cd voc-datalake/frontend

# Generate plugin manifests and menu config
npm run prebuild

# Build for production
npm run build

# Output in dist/ folder
```

### Frontend Build Freshness Guard

`VocApiStack` deploys the frontend by packaging `voc-datalake/frontend/dist`
as-is (`s3deploy.Source.asset('frontend/dist')`). **CDK does not rebuild the
frontend**: whatever is in `dist` at synth time is what ships.

To prevent shipping a stale UI (a common mistake after switching branches or
editing `src/` without rebuilding), a synth-time guard runs at the top of the
`VocApiStack` constructor. It fails `cdk synth`/`diff`/`deploy` if:

- `frontend/dist/index.html` is missing (frontend never built), or
- any source input (`src/`, `public/`, `index.html`, `vite.config.ts`,
  `tsconfig*.json`, `package.json`) is newer than the built `dist/index.html`.

The error names the offending file and tells you to rebuild:

```bash
cd voc-datalake/frontend && npm run build
```

Always run `npm run deploy:frontend` (which builds, syncs, and invalidates) or
rebuild `dist` before `cdk deploy`. The guard is a safety net, not a substitute
for building.

> ### Never `aws s3 sync --delete` the website bucket
>
> **The build does not produce `config.json`.** It is generated at deploy time
> (`s3deploy.Source.data('config.json', …)` in `api-stack.ts`, and by
> `scripts/deploy.sh`), so a hand-rolled
> `aws s3 sync frontend/dist s3://<bucket> --delete` after a plain build **deletes it** and the app
> loses every Cognito value: the login screen reads "Cognito not configured".
>
> **A `curl` of the deleted path returns 200, not 404**: CloudFront serves the
> SPA's `index.html` fallback, so the site looks healthy from the shell while
> being broken in the browser. Check the app, or assert the body parses as JSON.
>
> Deploy the frontend with `npm run deploy:frontend` or `npm run deploy:api`.
> If you must sync by hand, omit `--delete`. To recover, run
> `npx cdk deploy VocApiStack --exclusively` (from `voc-datalake/`), which regenerates the file from the
> stack. Do not write it by hand: a missing user pool or client id makes
> `RuntimeConfigSchema` blank every Cognito value and reproduces the same
> symptom (see "Environment Variables" below).

**Bypass** (rare, intentional cases only):

```bash
npx cdk deploy VocApiStack -c skipFrontendBuildCheck=true
# or
SKIP_FRONTEND_BUILD_CHECK=1 npx cdk deploy VocApiStack
```

## Configuration

### Plugin Status

Enable/disable plugins in `voc-datalake/cdk.context.json`. The committed file enables all seven built-in plugins
(`webscraper`, `web_reviews`, `app_reviews_ios`, `app_reviews_android`, `github_issues`, `s3_import`,
`synthetic_reviews`); a disabled plugin's ingestor Lambda and schedule are not deployed.

```json
{
  "pluginStatus": {
    "webscraper": true,
    "synthetic_reviews": false
  }
}
```

### Menu Configuration

Enable/disable menu items in `voc-datalake/cdk.context.json`. The keys are `home`, `dashboard`, `categories`,
`problems`, `radar`, `chat`, `projects`, `prioritization`, `data-explorer`, `scrapers`, `feedback-forms`,
`participants`, `feature-requests`, `memory`, `agents`, `company`, `connect` and `settings`; all are on in the
committed file. Turning a menu item off hides the page but leaves its API and workers deployed: the memory
scanner and the agent heartbeat still run (an agent only runs when an admin enabled it).

```json
{
  "menuStatus": {
    "dashboard": true,
    "radar": false,
    "scrapers": true
  }
}
```

After changing either, regenerate the frontend config and deploy:

```bash
npm run generate:config   # Regenerate manifests and menu
npm run deploy:all        # a plugin change (new Lambda) + frontend; a menu-only change needs only npm run deploy:frontend
```

### Web Search (Amazon Bedrock AgentCore)

AI Chat, Projects research and agent research steps can ground answers with public web
results via the AWS-managed [Web Search Tool connector](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/gateway-target-connector-web-search-tool.html)
behind an AgentCore Gateway (`VocWebSearchStack`). Queries are served
entirely within AWS and are billed per search ($7 per 1,000 at the time of writing; check AgentCore
pricing). The gateway itself has no standing cost. In the UI, search is opt-in per request
(chat toggle, research wizard checkbox).

The connector only exists in **us-east-1**, so the stack always deploys
there. Deployment is **on by default**:

- App deployed to us-east-1: nothing else needed.
- App deployed to any other region: a us-east-1 bootstrap
  (`npm run cdk:bootstrap -- aws://unknown-account/us-east-1`); CDK cross-region references
  carry the gateway URL/ARN to the app region.

To opt out (for example when a us-east-1 bootstrap isn't possible), set
`"enableWebSearch": false` in `cdk.context.json` or deploy with
`-c enableWebSearch=false`. The UI then hides the web-search controls
(the deployment reports `WebSearchAvailable=false` and
`config.json` ships `features.webSearch: false`). Under `-c inferenceScope=eu` web search is never deployed.

> **Setting the app region:** see [Region](#region). `VocWebSearchStack` is the only region-pinned stack, so it is
> the only one whose region can differ from the app's, and that difference is what triggers the cross-region wiring
> above.

**Data residency note:** search queries are processed by the connector in
us-east-1 regardless of where the app is deployed, and so are the pages the Web Reviews plugin reads with the
OpenAI GPT models ([Review Pages](#review-pages-bedrock-web-search-openai-gpt-in-administration--ai-models)). Queries are derived from
user input (the research question is sent as-is, and in chat the model
composes queries from the conversation), so deployments with regional
data-handling requirements should factor this in, or opt out.

The frontend discovers availability through the `features.webSearch` flag in
`config.json` (set by CDK and by `scripts/deploy.sh` from the
`WebSearchAvailable` stack output). For local development against the mock,
set `VITE_ENABLE_WEB_SEARCH=true`; `npm run dev` already sets `VITE_ENABLE_ENGINEERING`, `VITE_ENABLE_WORKSPACE_DELETE`
and `VITE_ENABLE_VOICE` to `true` (`scripts/dev-with-mock.mjs`; `=false` hides each). `update-env.sh` writes none
of them.

### Pinning All AI Surfaces to One Model

Each AI surface has its own default model: Claude Sonnet 5.5 for the AI
assistant (chat), documents, utilities, agent workers and the persona panel;
Claude Opus 5.5 for prototypes and the agent conductor and final reviewer;
Claude Haiku 5.5 for enrichment and memory. Some accounts cannot invoke all of them: Bedrock model access
is granted per account, and organizations behind an AWS Private Marketplace are
often restricted to a subset. When a surface's model is unavailable, the
request falls back to the next model of that surface's chain (see
[Model Capacity Fallback](#model-capacity-fallback)). Pin a model when you want
a predictable choice rather than a per-request fallback.

To pin every surface to one known-available model at deploy time:

```bash
npm run deploy:infra -- -c defaultModelId=global.anthropic.claude-sonnet-4-6
```

This creates a `Custom::ModelPin` resource in `VocCoreStack` that writes
`model_id` to the deployment's default-model item, `SETTINGS#model_default`
(its own row, not the administrators' picks in `SETTINGS#model`: since 8.00.00 a workspace's picks are its own,
`WS#{ws}#SETTINGS#model`, above the deployment's floor, while the default stays the deployment's).
Behaviour worth knowing:

- **Write-once.** The value is only set if absent, so a redeploy never changes
  it. It is a floor, not a lock: every choice in Administration → AI models
  (per surface, or for all surfaces) takes precedence.
- **Every surface except the product extract** (`product_extract`, the
  Product tab's Extract), which keeps its own default (Claude Sonnet 5.5) unless
  it is picked for itself in Administration → AI models; the pick for all
  surfaces does not replace it either, and its Automatic says so.
- **Upgrading.** A deployment pinned before this row existed keeps its pin in
  `SETTINGS#model` (`model_id`), where it still applies to every surface left on
  Automatic; nothing needs to move (the custom resource runs again only when
  `defaultModelId` changes, and then writes the new row, which that pin
  outranks).
- **Validated at synth.** The id must be in `ALLOWED_MODEL_IDS`
  (`lib/utils/model-allowlist.ts`); an unrecognized value fails the synth rather
  than being discarded at read time.
- **Absent flag creates nothing**: no Lambda, no custom resource, no log group.

To check which models an account can actually invoke, call Converse. Agreement
and availability APIs can report a model as available when inference still
returns `AccessDeniedException`:

```bash
aws bedrock-runtime converse --region us-east-1 \
  --model-id global.anthropic.claude-sonnet-4-6 \
  --messages '[{"role":"user","content":[{"text":"say ok"}]}]' \
  --inference-config '{"maxTokens":5}'
```

### E2E Test Users Run on Haiku 5.5 (the `e2e` Cognito group)

VocCoreStack creates a Cognito group `e2e` next to `admins` and `users`. For a member, every model
call the app makes on that user's behalf resolves to Claude Haiku 5.5 (`global.anthropic.claude-haiku-5-5`,
mapped to `eu.` under `-c inferenceScope=eu`) on every surface but the chat (below), whatever is picked in
Administration → AI models, and the capacity fallback stays on Haiku (then Haiku 4.5). It keeps an end-to-end test suite
that runs against a deployment from spending on the larger models outside the chat; real users and the admin picker are
unaffected, and the image model (persona avatars) is not part of it. The group grants no permission.

**The chat is the exception:** a member's chat (`voc-chat-stream`) runs, and falls
back, on the deployment's chat model as anyone's does, so a live check of the assistant judges the model
users get. That includes the answers the chat asks of personas (`consult_personas`, an @mention, a focus
group), which take the chat's model. Everything else keeps Haiku 5.5: the assistant's plan steps
(`voc-plan-step`) and every API route the chat's tools call (they forward the caller's groups). Sonnet 5.5
costs 20 times Haiku 5.5 per input, output and cache-write token, and 10 times per cache read
(`lambda/stream/src/evals/prices.ts`), so the chat turns of a live run cost about 10 to 20 times what they did. (A
Haiku 5.5 call whose prompt, its input plus cache reads and writes, exceeds 100,000 tokens is billed at Haiku's
long-context figures, five times its standard ones; the eval harness prices each call so since 8.00.00.)

The profile is read only from verified data: the Cognito authorizer's `cognito:groups`, the claims the
assistant stream forwards, the approver's groups the plan conductor re-reads in Cognito, and a
`model_profile` field that a verified request stamped on a job (project jobs, assist jobs, agent runs,
manual-import queue messages). A request body cannot set it. Logs: `[BEDROCK] Starting converse call
… model_profile=e2e` in the Python Lambdas, `model profile applied` in `voc-plan-step` (the chat, unprofiled,
writes none).
Not covered: background memory extraction, product-document extraction on upload, scheduled agent runs
and global MCP token calls (no verified caller groups there).

Add a test user once (admin only; the e2e suite's setup fails when a user is missing from the group):

```bash
aws cognito-idp admin-add-user-to-group --user-pool-id <UserPoolId> --username '<e2e user>' --group-name e2e
```

Or let `bash e2e/scripts/e2e-users.sh create` (from `voc-datalake/frontend`) make both test users when they
are missing (`E2E_ADMIN_EMAIL` and `E2E_USER_EMAIL` give their emails), each in its groups, disabled until `enable`;
it prints no password and changes nothing when run again.

For a run, `bash voc-datalake/frontend/e2e/scripts/e2e-users.sh enable` (from `voc-datalake/frontend`: `bash
e2e/scripts/e2e-users.sh enable`) does this for both test users, enables them with new random passwords and
writes the suite's env file outside the repository; `disable` turns them off again
([frontend/e2e/README.md → Run](../voc-datalake/frontend/e2e/README.md#run)).

<a id="testing-a-model-before-saving-it-settings--ai-models"></a>

### Testing a Model Before Saving It (Administration → AI models)

The AI models card edits a **draft**: changing a surface's select does not save
it. Each row has a **Test** button that sends ONE minimal Converse request
("Reply with OK", `maxTokens` 16) to exactly the model the draft resolves to,
Automatic included, shaped like every other request to that model
(`shared/converse.py::build_single_turn_request`: no `temperature` or thinking
budget where the model rejects them, no Flex, the `eu.` profile under
`-c inferenceScope=eu`). There is **no fallback and no retry**: a test of model X
is never answered by model Y. **Save** / **Discard** appear while the draft
differs from what is stored; saving a model whose last test was not *Available*
(or that was never tested) asks for confirmation but is allowed. **Test all
models** runs the test for every allowlisted model one at a time and shows a
table with each model's status, latency and tokens-per-minute quota (the quota
column is filled before any test from `GET /settings/model/capacity`, which reads
Service Quotas and calls no model). `POST /settings/model/test` also takes `probe: basic | json | tools` (basic by
default; json and tools for a Claude model), answered `probe_failed` when the model replies but not as asked. Check
tools of a model that may serve chat (every Claude model) is sent through ConverseStream, as the assistant sends tools, so the
Settings API's role holds `bedrock:InvokeModelWithResponseStream` beside `bedrock:InvokeModel` on every model it may
test.

| Status | Meaning | What to do |
|---|---|---|
| Available | The model answered (latency and tokens/min shown) | Nothing |
| No access | `AccessDeniedException`, or a validation error about model access / use case / agreement | Fix model access ([Anthropic Model Access](#anthropic-model-access-first-time-setup)) |
| No capacity | Throttled AND the account's tokens-per-minute quota for this profile is **0** | The model is subscribed but has no capacity in this account. Use another model (the fallback below does this per request), and request a quota increase in Service Quotas when the account is eligible |
| Throttled | Throttled with a non-zero or unknown quota | Retry in a moment |
| Not in this region | `ResourceNotFoundException` / unknown profile | Use a region or scope that offers it |
| Not ready / Unavailable | `ModelNotReadyException` / `ServiceUnavailableException`, `ModelTimeoutException` | Retry later |
| Error | Anything else (only the error code is shown) | Check the settings Lambda log |

**The model check.** Which models the deployment can call is kept as one stored check
(`shared/model_check.py`, aggregates `SETTINGS#model_check`), which the pickers read: they show only the models that
pass, the newest that passes as each default (below). A Claude model passes when its access
reads `available` (the agreement, as the capacity column reads it) and its tokens-per-minute quota is above 0, so no
model call is made for it; Fable 5.2 is checked the same way, on top of its data retention gate. Each check reads both
afresh: the stored quotas are re-read from Service Quotas first (when that fails, every quota is read as not read,
never the stored values as fresh, and the row says the quotas were not read; when it succeeds, a model Service Quotas
lists no quota for reads "not listed": lasting, but a call may still run it, since a missing quota name is no evidence
it cannot be called, and the pickers show it), and the cached access reads are forgotten. A GPT model of the web
search surface, only while a plugin reads with it, passes on one probe each (the Test above: 16 output tokens, no
tool; five models today). A read that says nothing lasting (access or the quota not read, a quota served stale, a
throttle, the probe's no capacity, a model not ready, an error) keeps the model's last lasting verdict once, then
fails open (usable; Bedrock judges the call; the page says so and keeps the last lasting failure, with its time, as
history), and a check holding one is read again after an hour: a Claude model's access and quota every hour while one
stays transient (no model call), a transient GPT model's probe once (a retry keeps every other GPT verdict). The check
runs in the `voc-settings-assist` twin, never on a request (the twin's async retries are off): when an admin asks
(`POST /settings/model/check`, recorded in `AUDIT#model_check` before the check is handed over: a record that cannot
be written starts nothing), and on the first read of the stored check once it is stale: none yet, another release's, a
check of other models than those offered now (an inference scope or a web search plugin changed), a full check 24 h
old (hourly retries never put it off: the row keeps the last full check's time), or an hour old with a transient read
in it (`GET /settings/model/check`, an admin's read, and every picker load, `GET /settings/model`,
any signed-in reader's; the row and its log lines keep the starter's kind, `admin` or `member`, never who: since
8.00.00 no person's id is in them, and an admin's ask names its admin in its audit row only). So a check's probes run at
most once a day, once per release, per change of the offered models and per admin's ask, and once more for a transient
GPT model; a Claude model's reads also every hour while one stays transient. One runs at a time per deployment (a
15-minute claim on the row), a read never starts one over a check that landed after it read the row, and the twin runs
only an event of its own release whose claim still stands, under its cap, before it reads anything (an event that
waited past its claim, or one delivered again after its check landed, pays nothing; during a rolling deploy an event
of the other release is skipped and its claim ends at its cap). A check that fails keeps its claim to the cap, so it
is tried again at most once every 15 minutes. The answer lists the models in the order they are offered, and says when
the row is past its day (`expired`) and whether its quotas were read (`quotas_read`). A deploy of the same release
with a new `-c modelAgreementRetry` does not start one: ask for the check after it.

**The pickers read it (`shared/model_pick.py`).** `GET /settings/model` lists only the models a call may
run: one that passes, one whose quota is not listed, or one whose read was transient (access or the quota not read, a
throttle, an agreement still pending: the check could not read it, which says nothing lasting); with no check yet (no
row at all, or a row another release stored, by its own release stamp: as on the call path), every model, as before. A
lasting failure (no access, not subscribed, not in the region, no quota) leaves the model out, and a pick of it is
refused (while enforced; with the row unread, by the verdicts this container last read). A surface's Automatic is what
its calls run (`default_id`: the legacy global pick, the pinned default or its own default, as its calls resolve it,
walked by the check; `default_usable: false` when none of its walk passes; under a model profile, the profile's
model). Each model has a `line` (Opus, Sonnet, Haiku, Fable, GPT) and a `rank` in it (1 the oldest; a new model takes
the next: `shared/model_config.py`); a pick that stopped passing falls to its surface default's line, newest first, so
enrichment stays on a Haiku and the prototype on an Opus, then to the capacity fallback's usable models; the answer
says what it falls to (`fallback`, and the check's words to an administrator only; a legacy global pick's or the
pinned default's `to` is the default surface's, each surface's own its `default_id`).

Every model resolution (`get_active_model_id`; a job that sends its own request, the persona importer's, say,
resolves with `call=True`, so its fall, and with nothing usable its refusal, is counted once per call) and every `converse()` call read the check with their model
settings (one more row on the same cache; a failed read keeps the verdicts this container last read; a container that
has read none yet runs every model until a read works, each failed read logged with its error, so a missing grant
shows as one). While every model passes, the capacity fallback is as it was, but for enrichment, whose call now names
its surface: a throttled enrichment pick falls to its own line's Haiku 5.5 first; a model profile, the web search surface and the product extract never leave their own models;
a fall is logged once per container, and the call names the model it asked for (`requested_model_id`, enrichment's
`requested_model`); a `converse()` call none of whose models passes is refused with "No model is available for this
right now: check Administration -> AI models (GET /settings/model lists what can run)." A check past its day keeps its
passes and fails what it says failed.

Every call the check fails is refused, whether its verdict is right (no access to any model of the walk) or wrong (a
wrong lasting verdict stands until Check again reads right, or the flag below is deployed; one a fresh check reads
again, an access read gone wrong say, lasts until a person deploys the flag), except on the data path, which is
never refused by the check, only re-ordered and counted: Bedrock is the judge there. The data path is ingestion: the
processor's enrichment, the web reviews ingestor's reads, email intake's attachment summaries and a person's manual
import. Each makes one walk that is never cut: the models the check passes, in its order (home line first; a passing
model in cooldown still before every failed one), then every other model of the capacity chain. So every record ends as it would without the check, whatever the verdict, a partly wrong one included (a
wrongly failed model still serves when the passing ones cannot): enriched when a model serves it, stored as a failed
call when Bedrock refuses it (its text kept, `enrichment_mode` `defaults`; a summary-only one withheld, `[withheld]`),
retried by SQS when Bedrock throttles it (a failed model's own error never replaces that throttle). A new review, an
edited issue's re-enrichment, a CSV correction, a Radar review, a review read off the web, an email's attachments and
an imported file alike: a verdict loses none of them. (A web reviews target whose later page
fails to be read, a throttle or a model error, keeps the reviews of the pages before it, and its next browser read
starts at that page.) A walk none of whose models passes is
counted (`ModelRefused`, the alarm stands), and a call a model the check fails serves is counted `ModelCheckOverruled`
with the model that served and logged once per container: the verdict is wrong, so Check again. Email intake's relevance gate stays
refused and keeps the reply. A right lasting verdict costs what it did before the check: each call makes one walk of
Bedrock calls refused for access (no tokens billed, not retried), which uses the account's Bedrock request quota.
Nothing is copied or kept anywhere. The category reprocess job ends `partial` at its first refused review, the check's
words as its error and its place kept (every later one is refused alike): after Check again, resume it, and it starts
at the review it stopped on, rewriting none already rewritten (refused at its very first review, it has no place to
resume from and ends `failed`: start it again). The other jobs and runs that call a model fail. When a
whole line fails (enrichment's Haiku line, say),
its calls run on the capacity fallback's models, a Sonnet, until the check reads right or the flag is deployed:
several times the cost per item, logged once per container with its from and to, and counted by deployment and surface
(`ModelCheckFall`). On the web search surface, whose walk is a price order, a wrong verdict on Luna alone moves every
web reviews call to Terra, about ten times its price per token.

Read off the data path too (8.00.00): the product doc extractor (its own Lambda, which cannot import the shared code)
reads the check's row itself (`SETTINGS#model_check`, its release stamp and verdicts only) before an image description,
with the same rules (`shared/model_pick.py`, which its bundle ships): the resolved `documents` model while the check
lets it run, else that surface's default, else the document fails in the check's words (counted `ModelRefused`, a fall
`ModelCheckFall`) with no model call. It walks no line (its bundle has the allowlist's ids, not their lines), so where
the page names a line-mate as the surface's `fallback.to` the extractor takes the surface default instead. Every
`converse_blocks` call off the data path (the persona importer, the logo pick, the design references' and design
vision's image reads, the library worker) is judged by the check before any model call: a fallen pick's substitute, or,
with no model usable, `NoModelAvailable` in the check's words (counted `ModelRefused`), which the persona import job,
the library item and the design reference record as their error; the logo pick falls to its rules. The AI models page
shows each verdict ("not confirmed", "not checked"), the check's age and whether enforcement is off
(`pages/Settings/ModelCheckStatus.tsx`).

**The streaming assistant reads it too.** The stream Lambda reads the check's row with its model settings, on
the same cache, by the same rules (`lambda/stream/src/bedrock/model-pick.ts`, which runs the shared cases
`lambda/shared/test/model_pick_cases.json` as the Python suite does): no row or another release's is no check yet, a
failed read keeps the verdicts the container last read, and `-c modelCheckEnforce=false` reads none. A chat is a run:
its walk takes only the models that pass, a pick that stopped passing moves to the chat default's line, newest first,
then the capacity fallback's (counted `ModelCheckFall`); with no model of its walk passing, the run is refused before
any model call, in the check's words, as a `RUN_ERROR` with the code `model_unavailable` (counted `ModelRefused` under
the `chat` surface, the alarms' own count). The chat shows its own words for it and, to an administrator, a link to
Administration -> AI models. The chat's sub-calls (the personas' consult, a persona round, a focus group) run on the
model the turn settled on, with no walk of their own. No grant changes: both functions already read the aggregates
table.

**The agents read it too.** The plan step (the agents' worker, `agent_worker`) walks the check like the
chat: the model it sends (an e2e user's profile applied) runs when it passes, a pick that stopped passing runs on
`agent_worker`'s default line, newest first, then the chat's capacity order (counted `ModelCheckFall`), and with
nothing usable a step that calls a model fails, final (a retry would meet the same check), before any model call, in
the check's words (counted `ModelRefused`). The engineering agents' pickers (Agents -> Registry, a role's model; Run now's and Restart's model)
list a model the check fails greyed, with why at the field; the Registry's Save and a run dialog's Start are blocked on
it, and the API refuses a choice of it (400, in the check's words: the Registry says it at the field). **A run keeps
the model its start chose:** a run's start (voc-engineering-start) judges once each model its native-harness roles
will run (the run's choice, a role's own, else its card's model, `auto`'s too); a failing one falls to the newest model
of its family that passes and this deployment grants and prices, recorded as that role's own and logged (a run's
choice, which covers every role, is then cleared into each role's own, so a role on Kiro keeps exactly what was
chosen); nothing of a role's family passing refuses the start, in the check's words, before anything is written. A
start with no native role reads no check. Its launches read no check (the supervisor has no grant on the aggregates
table), and the calls inside a started run (its coach, its quality gate's reviewers, the knowledge mapper, the
benchmark) run on the models its start judged, Bedrock the judge. A restart keeps its parent's models, as its start
chose them; a model it names for every role is judged as a start's. Kiro's roles are not Bedrock's: Kiro checks its
model when its session starts. The grant: voc-engineering-start's one GetItem on the check's row's partition
(`SETTINGS#model_check`), with `AGGREGATES_TABLE` in its environment alone. A start's read of the row that fails, in a
container that has read none, judges nothing (logged): Bedrock is the judge for that run.

**Counted and alarmed.** Three EMF counts, namespace VoC, by `Deployment` and `Surface`, each once per call:
`ModelRefused` for a call the check refuses (on the data path, a walk none of whose models passes), `ModelCheckFall`
for a call the check moves off the model it asked for, and `ModelCheckOverruled` for a data-path call that a model the
check fails serves. One call can record both a fall and an overrule (moved off its pick, then served by a model the
check fails). `Deployment` is
the deployment's aggregates table name (an internal name, already in the account's own CloudWatch, unique per
deployment), so each deployment's alarms read only its own counts, a prefixed deployment beside another in the same
account and region included. While alerting is on (Administration -> System -> Logs -> Alerts), two alarms sum the refusals
over every surface, above 0 in 5 minutes, to the alerting topic; a deployment that refuses nothing never alarms. They
are made when alerting is turned on or saved: after upgrading a deployment of 7.09.05 or earlier whose alerting is already on,
save Alerts once more to add them (the Alerts card says when the alarms set up are fewer than it makes,
with "Add the missing alarms"). **After the deploy, open Administration -> AI models (or Check again).** The page says
the check's state (when it ran, past its day, none of this release yet, turned off) and, under each surface, a saved
pick, or Automatic's pin (the legacy global pick, the deployment's default), that stopped passing and what runs
instead, Automatic passing nothing, a model not confirmed (kept on a transient read) or not checked (one of your own);
a saved pick the check fails stays its option, said so. Until then
the row an earlier release stored is no check yet, so calls and pickers run as before the check and Bedrock is the
judge; only a page or picker read starts this release's check, and its row is enforced once it lands (`GET
/settings/model`'s `model_check.this_release` says whether the stored row is this release's yet). Their cost: the
counts are custom metrics, up to three per surface per deployment (39 for the 13 surfaces), each billed only in a
month it is written, and the two alarms' 13 metrics only while alerting is on. Since 8.00.00 the repo's other alarms
that read a Powertools `service` dimension (the freeze's, retention's, MCP's, the engineering denied reads', …) read
the same `Deployment` beside it, so deployments sharing an account and region no longer fire each other's.

**The escape hatch: `-c modelCheckEnforce=false`.** If the check ever holds a wrong lasting verdict (an access read
gone wrong, say), deploy with `-c modelCheckEnforce=false`: the check still runs and is shown (`GET /settings/model`
says `model_check.enforced: false`, and the AI models page says enforcement is off), and no call and no list reads it.
Remove the flag on the next deploy once Check again reads right.

The quota is matched by name in `servicequotas:ListServiceQuotas` (service code
`bedrock`): `Global cross-region model inference tokens per minute for Anthropic
<model>` for `global.` profiles, `Cross-region model inference tokens per minute for
Anthropic <model>` for `eu.` / `us.` profiles. Listing all ~1,050 Bedrock quotas takes
10-15 s, so it runs once: the Anthropic token quotas and their quota codes are kept in
the aggregates table (`SETTINGS#model_quotas` / `current`, `shared/model_quota_store.py`)
and in each container's memory for 10 minutes. The stored reading is used as-is for an
hour. After that, or when a model was added to the allowlist since the reading, the request
still answers at once with the stored values marked `"stale": true`, and async-invokes the
settings worker twin (`voc-settings-assist`, event `{"action": "model_quota_refresh"}`; one
per two minutes, a `refresh_requested_at` mark on the row), which re-reads each model's quota
by its code with `GetServiceQuota`, at most three at a time, or runs the full listing when a
model was added or a by-code read fails. Only a deployment's very first reading (nothing
stored yet) is read while the screen waits. Service Quotas is rate limited per
account: its client retries adaptively (botocore `adaptive` mode, 3 retries), and when a
refresh or listing is still throttled (`TooManyRequestsException`) or fails while a reading
is stored, that reading answers with `"stale": true` on the quota (the table marks it "Last
stored reading") and is retried after two minutes. With nothing stored, a denied or failed
lookup shows the quota as unknown and the test still runs. Both routes are admin-only; the
settings Lambda role holds the read-only `servicequotas:ListServiceQuotas` (on `*`, the
API has no resource-level permission) and `servicequotas:GetServiceQuota` on this
account and region's `bedrock/*` quotas, and already holds `bedrock:InvokeModel` on every
allowlisted profile.

### Image Generation (Persona Avatars) in Administration → AI models

Below the surface rows, a read-only **Image generation (persona avatars)** row shows the
image model that `lambda/api/prompts/avatar-generation.json` names (not a picker
choice), its region, the account's access, its requests-per-minute quota and a **Test**
button (`lambda/shared/image_model_status.py`):

- `GET /settings/model` carries `image_model: {id, label, region, avatars_enabled}`.
- `GET /settings/model/capacity` carries `image: {id, label, region, avatars_enabled,
  access, quota, quota_state}`. `access` comes from `bedrock:GetFoundationModelAvailability`
  in the image region (cached 5 minutes) and maps to `available`, `no_access` (authorization
  `NOT_AUTHORIZED`: IAM, SCP), `not_subscribed` (agreement or Marketplace entitlement
  missing), `not_in_region` or `unknown` (unreadable). `quota` is
  `{name, value, unit: 'requests_per_minute'}`, matched in ListServiceQuotas of the IMAGE
  region by the name `On-demand model inference requests per minute for Stability.ai
  <model>` (`shared/image_model_quota.py`). That listing takes 10-15 s, so it runs on the
  settings worker twin: the reading is kept in the aggregates table
  (`SETTINGS#image_model_quota` / `current`) for an hour and in memory for 10 minutes;
  an older or missing reading answers at once (`quota_state` `stale` or `pending`) while
  the twin re-reads it (at most once per two minutes).
- `POST /settings/model/test {model_id: <image model id>}` (admin) generates ONE small
  image from a fixed prompt, keeps nothing (no S3 write) and answers in the same shape and
  status vocabulary as a text-model test; the error is classified like an avatar failure
  (`shared/avatar_failure.py`). It costs a few US cents per click, so **Test all models**
  does not include it.

The settings role holds `bedrock:InvokeModel` on the image model ARN only,
`bedrock:GetFoundationModelAvailability` (no resource-level permission) and the
Marketplace subscription grant of `lib/stacks/api-marketplace.ts` (the first call of a
Marketplace model subscribes as the caller). Under `-c inferenceScope=eu` avatars are off;
the row says so and the model is not used.

### Review Pages: Bedrock Web Search (OpenAI GPT) in Administration → AI models

The last row, **Review pages: Bedrock web search** (surface `web_reviews_search`), chooses the model that reads a
Web Reviews page whose method is `bedrock_web_search` ([web-reviews.md → Methods](web-reviews.md#methods)). It is
listed only while the `web_reviews` plugin is enabled (the settings Lambda's `WEB_SEARCH_MODELS_OFFERED`, set from
the manifests' `infrastructure.ingestor.webSearch`).

- **Its own allowlist.** It picks from `web_search_models` (`GET /settings/model`; each surface names its list in
  `allowlist`: `claude` or `web_search`), the OpenAI GPT models on the `bedrock-mantle` Responses API:
  `openai.gpt-5.6-luna` (Automatic), `openai.gpt-5.6-terra`, `openai.gpt-5.6-sol`, `openai.gpt-5.5`,
  `openai.gpt-5.4` (`lambda/shared/model_config.py` `WEB_SEARCH_MODELS`, in lockstep with
  `lib/utils/web-search-models.ts`). `PUT /settings/model` refuses a Claude model for it, and a GPT model for any
  other surface or for all surfaces (400 naming the surface's models). The pick for all surfaces and the
  deployment's default (`-c defaultModelId`) are Claude models and never reach it, so its Automatic is always Luna.
- **Test** sends ONE Responses request to exactly the model the draft resolves to
  (`lambda/shared/web_search_model_probe.py`): `"Reply with OK"`, `max_output_tokens` 16, no tool (no web search
  is billed), SigV4 for `bedrock-mantle` in us-east-1 (`WEB_SEARCH_REGION`, whatever the app region), 20 s at most, no fallback and no retry. The status is
  read from the HTTP answer: 200 **Available**; 401 / 403 **No access** (the role, an SCP, or the model's
  agreement); 429 **No capacity** when the answer names capacity or a quota, else **Throttled**; 404 or an unknown
  model **Not in this region**; 503 naming capacity **No capacity**, another 5xx or no answer **Unavailable**;
  another 4xx naming model access, a use case, an agreement or a subscription **No access**; any other refusal
  **Error**. No tokens-per-minute quota is read for these models, so **Test all models** (the Claude
  table) does not include them.
- **Fallback.** A read whose model cannot serve moves down the surface's own chain
  ([Model Capacity Fallback](#model-capacity-fallback)).
- **Where.** Every web search request goes to us-east-1 (`WEB_SEARCH_REGION`, `lib/utils/web-search-models.ts` and
  `lambda/shared/mantle_responses.py`, held equal by a test), like the avatar model goes to us-west-2: bedrock-mantle's
  catalogue is per region, and on 2026-12-23 us-east-1 served all five models, us-west-2 three (no `gpt-5.6-sol`, no
  `gpt-5.5`) and the EU and Asia Pacific regions none. The deploy accepts their agreements there. Under
  `-c inferenceScope=eu` the surface is not offered and no role may call it: the page text would leave the EU.
- **IAM.** The settings role holds `bedrock-mantle:CreateInference` on
  `arn:aws:bedrock-mantle:us-east-1:<account>:project/default` only, and only while the plugin is enabled
  (`lib/stacks/api-marketplace.ts` `grantWebSearchModelProbe`); nothing of `bedrock-websearch:*`.

### Model Capacity Fallback

Access is not capacity. Bedrock can grant an account a model and still give it
**zero capacity** for it, and a young account cannot request a quota increase
until it has some history. Such a model passes every access check and then
throttles every call. So when the model a surface resolved cannot serve right
now, the request is re-run on the next model of one ordered chain:

1. the surface's resolved model (admin per-surface pin › legacy global pin ›
   the deployment's default (`SETTINGS#model_default`, `-c defaultModelId`) ›
   built-in default, or an explicit `model_id=`),
2. the surface's built-in default, when different,
3. then `MODEL_FALLBACK_ORDER`: **Sonnet 5.5 → Sonnet 5 → Sonnet 4.6 → Haiku 5.5 → Haiku 4.5**.

The product extract (`product_extract`) resolves to its own pick, else its default, and falls back from
its resolved model to **Sonnet 5.5 → Sonnet 5** only, never to a Haiku (`lambda/shared/model_config.py`
`_OWN_DEFAULT_SURFACES`).

The web search surface (`web_reviews_search`, OpenAI GPT models) has a chain of its own, never mixed with
this one: its resolved model, then its default, then `WEB_SEARCH_FALLBACK_ORDER`: **GPT-5.6 Luna → GPT-5.6
Terra → GPT-5.6 Sol → GPT-5.5 → GPT-5.4**. It steps on HTTP 429 or 503 from the Responses API, or a 400 / 403 /
404 whose answer names the model's availability (a 404 "The model … does not exist" included; `lambda/shared/mantle_responses.py` `cannot_serve`), with the same
cooldown, record and metric (`run_with_fallback`, `Surface` `web_reviews_search`).

Opus is only ever reached as the configured or default model of a surface
(prototype, agent conductor/reviewer), never as a stand-in. This is separate
from Bedrock's own Opus **safety fallback**: Opus 5.5 re-runs a request its
classifiers decline on Opus 5, and Opus 5 on Opus 4.8, which is why both older
Opus models stay allowlisted (and so granted and agreed). The chain is defined
in `lambda/shared/model_config.py` (`MODEL_FALLBACK_ORDER`, `fallback_chain`) and
mirrored for the streaming assistant in `lambda/stream/src/bedrock/model-fallback.ts`;
`test_model_fallback_lockstep.py` fails the build on drift.

What falls back (`shared/model_fallback.py::is_model_unavailable`): a
`ThrottlingException` or `ServiceUnavailableException` that outlasted the
existing retry budget (5 attempts with backoff in `converse()`, the SDK's 3 in
the stream), `ModelNotReadyException`, `ServiceQuotaExceededException`,
`ResourceNotFoundException`, and an `AccessDeniedException` /
`ValidationException` whose message names model availability (no access to the
model, not enabled, on-demand throughput not supported, invalid model
identifier, end of life, not authorized to invoke). **Input errors never fall
back** (context too long, bad request shape, guardrail): they would fail on
every model.

Behaviour worth knowing:

- **Cooldown.** A model that failed for capacity is tried last for 5 minutes in
  that Lambda container, so a burst pays the failed attempt once. When every
  model is cooling, all are still tried, so a request never fails untried.
- **Whole request.** `converse()` re-runs the whole call (continuations
  included) on the next model, with the request rebuilt for it (temperature and
  thinking differ per model). When every model fails, the FIRST model's error is
  raised.
- **Stream: before the first token only.** The assistant falls back only while
  nothing of the turn has reached the browser; once text streamed, the error is
  shown. Later tool rounds and `consult_personas` stay on the model that served.
- **Provenance.** `ConverseResult.model_id` is the model that answered and
  `requested_model_id` the one asked for (`model_fallback` is true when they
  differ); the stream's `RUN_FINISHED` usage names the serving model.
- **Observability.** Each fallback logs a warning and emits the `ModelFallback`
  metric (namespace `VoC` for the stream, the Lambda's Powertools namespace
  otherwise) with dimensions `Surface`, `From`, `To`; a cooldown skip is counted
  too. Alarm on it to learn that a model has lost capacity.
- **Cost.** A Haiku 5.5 surface (enrichment, memory) falls back to Sonnet 5.5, which
  costs more per token. That is deliberate (availability first), and bounded by
  the 5-minute re-probe.

## Environment Variables

The frontend reads its configuration at runtime from `config.json`, which is generated at deploy time (by
`VocApiStack` and by `npm run deploy:frontend`) from the CloudFormation outputs: the API endpoint, the Cognito
user pool and client ids, the board pool, the region, and feature flags (`features.webSearch`, `features.email`,
`features.passkey`, `features.engineering` (the engineering agents, VocApiStack's `EngineeringAvailable` output: the
workflow library offers New engineering flow only then), `features.workspaceDelete` (the hard delete),
`features.voice` (the voice personas) and `features.projectsPerWorkspace` (`workspacesNative`)). The frontend build
(`npm run build`) does not produce it.

For local development, `voc-datalake/frontend/scripts/update-env.sh` writes a `.env` from the same outputs
(`VITE_API_ENDPOINT`, `VITE_COGNITO_USER_POOL_ID`, `VITE_COGNITO_CLIENT_ID`, `VITE_COGNITO_REGION`). A dev server on
`localhost` cannot call a deployed API, because the API only allows the site's own origin (CORS); use the mock
(`npm run dev`) for local work.

## Deployment Workflow

### For Infrastructure Changes

```bash
# 1. Make changes to CDK stacks
# 2. Run checks
npm run check

# 3. Preview changes
npm run cdk:diff

# 4. Deploy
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

Example GitHub Actions workflow:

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
        # The check gate needs the venv: test:backend runs
        # .venv/bin/python -m pytest and lint:python runs
        # .venv/bin/python -m ruff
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

If deploying to a new AWS account or region, bootstrap it first. `npm run cdk:bootstrap` bootstraps the account and
region of your credentials without synthesizing the app ([Quick Start](#quick-start)); add more environments after
`--`, as `npm run cdk:bootstrap -- aws://unknown-account/us-east-1`:


```bash
npm run cdk:bootstrap
```

### Stack Stuck in UPDATE_ROLLBACK

```bash
aws cloudformation continue-update-rollback --stack-name STACK_NAME
```

### VocCoreStack fails: "Updates are not allowed for property - UsernameConfiguration"

User pools created by very early releases (before 0.2.0) predate case-insensitive sign-in
(`signInCaseSensitive: false`), and Cognito treats `UsernameConfiguration` as create-only. Any
stack update that introduces it on an existing pool is rejected and the
whole VocCoreStack update rolls back. (A secondary
`Invalid AttributeDataType` error on the same update is a symptom of the
same rejected pool update.)

Deploy with the compatibility flag to leave the existing pool untouched:

```bash
npm run deploy:infra -- -c omitUserPoolUsernameConfiguration=true
```

Add the flag to every later deploy of that environment (or to a
local, uncommitted context override). New deployments should NOT set it:
new pools get case-insensitive sign-in by default.

### VocApiStack fails: "A sibling ({proxy+}) of this resource already has a variable path part"

This affects only environments deployed **before** the `/feedback-forms` item
routes were declared one by one. Those routes used to sit behind a `{proxy+}`
catch-all, so the deploy has to
create `/feedback-forms/{form_id}` and delete `/feedback-forms/{proxy+}`.
CloudFormation creates new resources before deleting old ones inside a single
update, so both variable path parts exist for a moment and API Gateway rejects
the pair. The stack rolls back cleanly and the API keeps serving.

**New deployments are unaffected**: there is no proxy to remove.

Upgrade an existing environment in two deploys, using the transitional flag
(no source edits are involved), from `voc-datalake/`:

```bash
# 1. Retire the old {proxy+}. The per-form routes are not created yet.
npx cdk deploy VocApiStack --exclusively -c skipFeedbackFormItemRoutes=true

# 2. Create the explicit per-form routes, then refresh the stage.
npx cdk deploy VocApiStack --exclusively && bash scripts/refresh-api-stage.sh
```

`skipFeedbackFormItemRoutes` is a no-op when absent, so the second command is
a normal deploy. Step 1 prints a warning naming itself as the first of two deploys.
**Never leave the flag set**: while it is on, `/feedback-forms/{form_id}/*` does not exist.

Between the two deploys the per-form routes are unavailable, so the embeddable
widget stops working until the second deploy finishes. They fail closed (no data
is served, and nothing is left unauthenticated), and the window is one deploy
long. Schedule it accordingly if forms are live.

### An old feedback widget snippet stopped working

Two embeds are supported: the iframe page `/feedback-forms/{form_id}/iframe`, which the feedback-form Lambda
renders with the widget script inlined (`lambda/api/static/feedback-widget.js`), and, since 7.04.00, the script
embed, which loads the same file from the app's own CloudFront at `https://<distribution>/widget/feedback-widget.js`
(the `/widget/*` behavior, `lib/stacks/core-cdn.ts`; deploy VocCoreStack with the frontend). See
[Feedback Forms](feedback-forms.md) for both snippets. The API serves no widget file.

Older releases also published a copy at `https://<distribution>/feedback-widget.js` (the site's root, not
`/widget/`) that called retired `/feedback-form/*` (singular) routes. If an integration still points there,
repoint it at the iframe embed or at the Share tab's script embed. The failure does not look like a missing file:

| Old snippet points at | Response | Why |
|---|---|---|
| the website's root (`https://<distribution>/feedback-widget.js`) | **`200` + `index.html`** | the distribution answers every missing path with `index.html` so app deep links work; a `<script src>` then fails with `Uncaught SyntaxError: Unexpected token '<'` (the `/widget/*` policy's `nosniff` makes a mistyped `/widget/…` address fail the same way) |
| an API path (`/feedback-forms/{form_id}/widget.js`) | **`401 Unauthorized`** | a Cognito `{proxy+}` under `{form_id}` serves signed-in GETs since 7.04.00, so the authorizer refuses an anonymous request before any code runs; another missing API path answers `403 Missing Authentication Token` |

Shortly after the deploy that removed the copy, the CDN may still serve the old script for a while. It then shows
`Failed to load form.` inside the embed, because its configuration request goes to a retired route.

When you delete a file from `frontend/public/`, rebuild `dist` before a CDK deploy (`npm run build`, or use
`npm run deploy:frontend`). The freshness guard compares modification times, and a deletion changes none, so a
stale `dist` would publish the removed file again.

### CloudFront Cache

If changes don't appear after deployment:

```bash
aws cloudfront create-invalidation \
  --distribution-id DISTRIBUTION_ID \
  --paths '/*'
```

### Log retention of CDK's own provider Lambdas

Every log group keeps 30 days (`LOG_RETENTION` in `lib/utils/log-retention.ts`, pinned by
`lib/utils/log-retention.test.ts`): every Lambda, including the functions CDK creates for you (S3 auto-delete, bucket
notifications, the website `BucketDeployment`), the API Gateway access log and the Step Functions logs. The S3
server access-log bucket expires its objects (and their noncurrent versions) after 30 days too. The cross-region
export reader and writer (`crossRegionReferences`, a deployment outside us-east-1 with web search or WAF), which CDK
adds after the retention aspect ran, get their stack-owned group too since 8.00.00 (from a validation the aspect
registers on each stack; `lib/utils/log-retention.ts`). One kind needs a manual step:

- **Groups left by an earlier release**: a deployment from before 8.00.00 outside us-east-1 keeps the
  `/aws/lambda/<Stack>-CustomCrossRegionExport…` groups Lambda made (the functions now log to the new stack-owned
  groups). Give them a retention (`aws logs put-retention-policy --log-group-name <group> --retention-in-days 30`)
  or delete them.
- **Deployments from before 5.25.04**: the provider functions logged to groups Lambda created, with no retention.
  After this release they log to the new stack-owned groups; the old `/aws/lambda/<Stack>-Custom…`,
  `-BucketNotificationsHandler…` and `-CustomCDKBucketDeployment…` groups are left behind. Give them a retention (as
  above) or delete them.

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
| `npm run build:layers` | Build Lambda layers with Docker (ARM64); honors `CONTAINER_CMD`/`CDK_DOCKER` (e.g. `finch`) |
| `npm run cdk:bootstrap` | Bootstrap CDK in the account and region of your credentials, without synthesizing the app (`-- aws://unknown-account/us-east-1` adds us-east-1) |
| `npm run check` | Lint, type checks, every test suite and the frontend build |
| `npm run deploy:all` | Quality checks, then every stack, then the frontend |
| `npm run deploy:infra` | Deploy CDK stacks only (+ the API stage refresh) |
| `npm run deploy:frontend` | Deploy frontend only |
| `npm run generate:config` | Regenerate plugin/menu config |
| `npm run dev` | Start the mock API (`localhost:3001`, sample data) and the frontend dev server (`localhost:5173`) together; Ctrl+C stops both. An already-running mock is reused |
| `npm run dev:frontend` | Start only the frontend dev server (no mock) |
| `npm run cdk:diff` | Preview infrastructure changes |
| `npm run cdk:synth` | Generate CloudFormation templates |
| `npm run destroy` | Destroy all stacks; customer data is kept unless the last deploy used `-c protectData=false` (then it is deleted: back up first, see [Teardown](#teardown-with--c-protectdatafalse-back-up-first)) |
