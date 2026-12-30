# Production e2e suite (Playwright)

Drives a deployed VoC site as two real Cognito users and records evidence for each step. That covers every route and URL tab, each modal that can be opened without data, the safe write flows, a GET of every API endpoint, axe-core and design-system audits, and a cleanup that proves nothing was left behind.

It is a separate package (`e2e/package.json`: `@playwright/test` 1.66.1, `@axe-core/playwright` 4.14.1, pinned) so it never enters the app's dependency tree, vitest run, knip, or ESLint profile. ESLint ignores `e2e/**`. Type-check it with `npx tsc -p e2e/tsconfig.json`.

## Run

```bash
cd voc-datalake/frontend
bash e2e/scripts/e2e-users.sh create              # once per deployment: the two test users, disabled (idempotent)
bash e2e/scripts/e2e-users.sh enable              # test users on, env file at ~/.config/voc-e2e/suite.env
set -a; . ~/.config/voc-e2e/suite.env; set +a     # never commit this file
npm run e2e:prod                                  # npm ci in e2e/, then playwright test
# subsets: cd e2e && npx playwright test -c playwright.config.ts --project=admin tests/writes.spec.ts
bash e2e/scripts/e2e-users.sh disable             # test users off, signed out, env file deleted
```

`e2e/scripts/e2e-users.sh create|enable|disable` uses the operator's AWS credentials and reads the deployment from the
stack outputs (`UserPoolId`, `WebsiteURL`, `ApiEndpoint`; `E2E_STACK_PREFIX` for a deployment made with `-c deploymentPrefix`). `create`
makes each test user that does not exist yet (its email from `E2E_ADMIN_EMAIL` / `E2E_USER_EMAIL`, marked verified; no
invitation is sent and no password is printed), disables it until `enable`, and puts both in their groups (`e2e-admin`
in `admins`, `e2e-viewer` in `users`, both in `e2e`); a user that exists is left as it is, so running it again changes
nothing. `enable`
adds both test users (they must exist: `E2E_ADMIN_USER`, default `e2e-admin`, in `admins`; `E2E_USER_USER`, default
`e2e-viewer`, in `users`) to the `e2e` group, enables them, sets new random passwords and writes the env file
(`E2E_ENV_FILE`, mode 600; a path inside a git work tree is refused). Passwords are never printed. `disable`
disables both, signs them out everywhere and deletes the file.

Chromium revision 1260 must be present (`npx --prefix e2e playwright install chromium` if it is not).

### Sharded run (~30 min)

A serial run of the whole suite takes hours. `npm run e2e:prod:sharded -- 6` (or `bash e2e/scripts/run-sharded.sh 6 [playwright args]`) starts 6 Playwright shards in parallel, each with 2 workers for the writing specs (`E2E_SHARD_WRITE_WORKERS`) and 2 for the read-only ones (`E2E_SHARD_READ_WORKERS`; total `E2E_SHARD_WORKERS`, default their sum; see "Workers" below), which finishes the full production suite in about 30 minutes. Each shard has its own `E2E_OUT` (`<base>/shard<i>`, base `E2E_SHARD_OUT`, default `e2e/e2e-output/sharded-<epoch s>`), so its own saved sessions, run id, ledger and cleanup teardown: no shard reads or deletes another's data. When all shards end, their blob reports are merged (`playwright merge-reports`) into one list on the console, `<base>/results.json` and `<base>/html/`; the exit code is 1 when any shard failed. Logs per shard: `<base>/shard<i>/run.log`.

`--groups <file>` (`npm run e2e:prod:sharded -- --groups e2e/shard-groups.txt`) starts one shard per named group
instead: each line is `<name> [workers=<n>] [--<playwright flag>...] <spec file>...`. Playwright's `--shard=i/N`
balances by test count, so the long specs (design-screens, s3) land together; `e2e/shard-groups.txt` splits the suite
into 8 balanced groups, each under 25 min with all 8 in parallel. `workers=<n>` gives that shard n workers for both
the writing and the read-only specs; a one-file spec spreads over them only with `--fully-parallel`.
`unit/shard-groups.spec.ts` fails when a spec is in no group or in two (the QA-track, mock-only and teardown specs
are listed there with their reason).

| Env var | Meaning |
|---|---|
| `E2E_SITE` | CloudFront URL of the SPA |
| `E2E_API` | API Gateway stage URL (`…/v1`) |
| `E2E_ADMIN_USER` / `E2E_ADMIN_PASSWORD` | A user in the `admins` group **and** the `e2e` group (see "Models: the `e2e` group") |
| `E2E_USER_USER` / `E2E_USER_PASSWORD` | A user in the `users` group **and** the `e2e` group |
| `E2E_ALLOW_FULL_MODELS=1` (optional) | Run even when a test user is not in `e2e` (setup then only warns; its model calls use the admin's models) |
| `E2E_READ_WORKERS` / `E2E_WRITE_WORKERS` (optional) | Workers for the read-only projects (default 4) and for the writing ones (default 1); see "Workers" |
| `E2E_OUT` (optional) | Evidence directory (default `e2e/e2e-output`) |
| `E2E_AUTH_DIR` (optional) | Saved sessions (default `$E2E_OUT/.auth`, or `e2e/.auth` without `E2E_OUT`) |
| `E2E_KEEP_AUTH=1` (optional) | Keep the saved sessions after the run (default: the cleanup deletes the run's own `.auth` folder) |
| `E2E_SCREENS` (optional) | Screenshot directory (default `$E2E_OUT/screens`) |
| `E2E_SHOTS` (optional) | `feedback-forms-v2.spec.ts`'s full-page screenshot of every screen and state, `<nnn>-<step>.png` in the order taken (default `$E2E_SCREENS/feedback-forms-v2`) |
| `E2E_TRACK` (optional) | QA track tag (`s1`…). Run ids become `<track>-<epoch ms>`; the opt-in leftover sweep then reaches only `e2e-<track>-…` names |
| `E2E_RAW_BUCKET` (optional) | The raw-data bucket for the s3 avatar sweep proof; default: the `RawDataBucketName` output of `E2E_CORE_STACK` (default `VocCoreStack`), read with a read-only `describe-stacks`. Without either, s3 step 12 still deletes the project but skips the S3 proof and says why |
| `E2E_CORE_STACK` (optional) | The core stack name for that lookup (`<prefix>-VocCoreStack` for a prefixed deployment) |
| `E2E_SWEEP_LEFTOVERS` (optional) | `1`: cleanup also deletes leftovers of earlier aborted runs (default: only this run's ledger entries) |
| `E2E_WORKSPACE` (optional) | A deployment born on workspaces (8.00.00: nothing opens outside one): the slug of the workspace the run acts in, of which both test users are members. Every `apiCall` then names it (`X-Workspace-Id`, read from each user's own `GET /me/workspaces`; a call that names another, or `workspace: null`, keeps its own) and `site()` opens the app's pages inside it (`/workspace/<slug>/…`, `lib/env.ts` `inWorkspace`; sign-in, public pages and files stay where they are). `e2e-users.sh enable` writes it to the env file when it is set. Unset: the run acts outside any workspace, as on a deployment from before workspaces |
| `E2E_WORKSPACE_LIFECYCLE` (optional) | `1`: run `workspace-lifecycle.spec.ts` (alone; see "Workspace lifecycle on a deployment") |
| `E2E_WORKSPACE_KEEP` (optional) | `1`: let that spec run on a deployment without `features.workspaceDelete` (made with `-c workspaceHardDelete=false`), where its workspace can never be removed |
| `E2E_AWS_REGION` / `E2E_AWS_ACCOUNT` (optional) | The deployment's region (else `AWS_REGION`, else `AWS_DEFAULT_REGION`, else `us-east-1`, where a new deployment goes; set it for a deployment in another region, as a us-west-2 one) and account (else one STS call) for the read-only AWS CLI calls of `lib/aws.ts` |

Credentials are read from the environment only. Sessions are saved to `$E2E_OUT/.auth/` (`e2e/.auth/` without `E2E_OUT`; `E2E_AUTH_DIR` overrides) in a mode-700 directory, each file mode 600, and are gitignored, because they hold tokens. Following `E2E_OUT` keeps parallel runs from overwriting each other's sessions. When the run's cleanup ends (pass or fail) it deletes that `.auth` folder, unless `E2E_AUTH_DIR` named it or `E2E_KEEP_AUTH=1` is set, so no token stays on disk after a run; the working-tree secret scan (`scripts/gitleaks-tree.sh`) skips `.auth/` like the other gitignored folders. Nothing prints a password or a token.

### Test traffic tag (5.38)

Every request the suite sends carries the User-Agent token `voc-e2e/<run tag>` (`lib/trafficTag.ts`): browser contexts send Desktop Chrome's User-Agent plus the token (`use.userAgent`, set in `lib/runConfig.ts` and in each config that does not use it), and every Node-side call goes through `e2eFetch` (`apiCall`, `mcpToolsList`; `unit/trafficTag.spec.ts` fails on a bare `fetch(`). A User-Agent needs no CORS change. The run tag is `E2E_TAG_RUN_ID` (`[A-Za-z0-9._-]{1,64}`), pinned once in the config process and inherited by every worker; unset it is the run id (`E2E_RUN_ID`), else `<epoch ms>`. `run-sharded.sh` sets ONE tag for all its shards (`e2e-[<track>-]<UTC yyyymmddThhmmssZ>`, printed at start) while each shard keeps its own run id for entity names. The API Gateway access log has a `userAgent` field and the Lambda logs a `test_run` key on every line of a tagged request (`lambda/shared/e2e_tag.py`), so a sweep can exclude the ~1,000 deliberate 4xx calls of a run (lines from before 5.38 cannot be told apart):

```
# API access log (/aws/apigateway/…): real traffic only, or one run only
filter userAgent not like /voc-e2e\//
filter userAgent like /voc-e2e\/e2e-20261010T080000Z/
# Lambda logs (/aws/lambda/voc-*)
filter not ispresent(test_run)
filter test_run = 'e2e-20261010T080000Z'
```

The access log also carries `resourcePath` (the route template, never the real path: that carries bearer ids), `integrationStatus` and `errorMessage`. The TypeScript `voc-chat-stream` and `voc-plan-step` Lambdas add `test_run` too (`lambda/stream/src/lib/log-tags.ts`). A plan the suite approves carries its run tag: `POST /agents/plans` stores it on the plan (from the User-Agent, never the body), and the plan conductor's lines and every `voc-plan-step` line of that plan carry it.

**Expected refusals.** A call the suite MEANS to be refused declares the status it expects, as a second User-Agent
token `voc-e2e-expect/<status>[,<status>]` (4xx only): `apiCall(role, method, path, body, { expect: [403] })`,
`e2eFetch(url, init, { expect: [404] })`, and for a request the page sends, `expectRefusal(page, { method, path },
[409], action)` (`lib/expectedRefusal.ts`). The log sweep (`scripts/ops/log_sweep.py`) counts an e2e 4xx with its
status declared and lists every other one, so a 4xx a test did not ask for is a finding. Declare only the statuses the
test asserts; `unit/expectedStatus.spec.ts` fails when a call followed by a 4xx assertion declares nothing.

### Models: the `e2e` group

Both test users must be members of the Cognito group `e2e` (VocCoreStack creates it). For a member, every model call the app makes for that user, on every AI surface but the chat (the assistant's plan steps, every API route, the research, persona, document, prototype, merge and manual-import jobs the user starts, and agent runs the user starts), resolves to Claude Haiku 5.5 (`global.anthropic.claude-haiku-5-5`; `eu.` with `-c inferenceScope=eu`), whatever an admin picked; the capacity fallback stays on Haiku. The chat (the assistant's own answers) runs on the deployment's chat model for them too, with the personas it asks, so a live run's chat turns cost about 10 to 20 times what they did on Haiku (docs/deployment.md). Real users keep their models, and the admin model picker is untouched. The profile comes only from the verified token's `cognito:groups` (or a job record a verified request wrote); nothing in a request body can turn it on. The image model (persona avatars) is not changed. Not covered (they have no verified caller to read the group from): the background memory extraction of finished sessions (Haiku 5.5 by default anyway), the product-document extraction that runs on an upload, scheduled agent runs, and calls made with a global MCP token (its synthetic claims carry no groups). API Lambda log lines of a profiled model call show `model_profile=e2e`; `voc-plan-step` logs one `model profile applied` line per run (the chat, unprofiled, logs none).

Membership is admin-only and set once, outside CI (the suite never needs AWS write access):

```bash
aws cognito-idp admin-add-user-to-group --user-pool-id <UserPoolId> --username '<e2e user>' --group-name e2e
```

`setup` reads each user's `cognito:groups` from the ID token after login and **fails** when `e2e` is missing, printing that command (`lib/modelProfile.ts`). `E2E_ALLOW_FULL_MODELS=1` turns the failure into a loud warning. A token minted before the user joined the group lacks it: sign in again.

### Workers

The specs that only read and depend on no data a write can change (`lib/parallel.ts`: `request-counts`, `error-states`, `workflow-custom-arrows`) run in the projects `admin-read` and `user-read`, fully parallel, with up to `E2E_READ_WORKERS` workers (default 4). Every spec that writes (creates entities, changes the caller's own settings or memory, or runs the assistant) stays in `admin` / `user`, `E2E_WRITE_WORKERS` workers (default 1, so they run one at a time as before). `unit/parallel.spec.ts` fails when a listed spec gains a write call.

A read-only spec runs beside the writing ones on the same deployment and users, so it is listed only when no concurrent write can change what it asserts: no deployment-wide counts or lists, and no entity picked from a list (the newest is often a write spec's own `e2e-<run id>-*` item, deleted mid-run). `screens`, `api-sweep`, `dashboard-data` and `prioritization-requests` read such data, so they stay in `admin` / `user`. When in doubt, a spec stays out of the list.

`run-sharded.sh` takes its per-shard counts from `shardWorkerPlan` (`lib/parallel.ts`): `E2E_SHARD_WRITE_WORKERS` (default 2) + `E2E_SHARD_READ_WORKERS` (default 2). With only `E2E_SHARD_WORKERS` set, the writing specs get at most 2 and the read-only ones the rest; a cap above `E2E_SHARD_WORKERS` is refused before any shard starts.

### One conversation per spec

Each model call sees the whole conversation, so the assistant specs never continue one across specs: lib/context.ts strips the persisted assistant state (the active thread) once per spec file, and every test page is a fresh context. Inside a spec, `lib/assistant.ts` counts the runs (sends, approvals, declines) of the page's conversation and throws past `MAX_RUNS_PER_CONVERSATION` (8) unless `newChat(page)` started a new one, which keeps each call's context far below 100k tokens. `unit/conversation-cap.spec.ts` pins both, and that every spec driving the assistant uses those helpers.

## Projects (in order)

1. `setup`: real login through `/login` for both roles; fails when a user is not in the `e2e` group (above).
   `admin-read` / `user-read` run the read-only specs listed under "Workers" beside step 2.
2. `admin` and `user` run every other spec under `tests/` (`user` leaves out `writes.spec.ts`); a spec gated by an
   opt-in variable or by `E2E_MOCK` skips there and says why. The main ones:
   - `screens.spec.ts`: every route and tab from `lib/inventory.ts`, in dark and light for admin and in dark for user. Admin-only routes must redirect the user; the admin lands on each Administration place's own address (`/settings` and `/admin` open `/admin/general`).
   - `modals.spec.ts`: opens each modal, audits it, closes it the designed way, and proves it closed. The scraper and import dialogs are admin-only: as e2e-user their tiles must be disabled with "Admin access required".
   - `api-sweep.spec.ts`: GETs every endpoint and writes `api-sweep-<role>.json` (status, ms, bytes; bodies are never written).
   - `home-onboarding.spec.ts`: the Home onboarding buddy. Each step is checked iff the APIs say so; Ready / Skip; Skip
     or Don't show again survives a new browser with the local cache removed; Account brings it back; Hide is a
     server-side snooze. It writes only the caller's own `/settings/my-onboarding` and restores the state it found.
   - `writes.spec.ts`: admin only, and only on `e2e-<run id>-*` data.
     - Create a project, open its modals, send one assistant message, reload mid-answer ("Still generating…", then the full answer), then delete it in the UI.
     - Create a feedback form in the forms builder (New form → the Blank form template → Use this template → Rename the form → Save, the `POST`), open its Results from its card, turn it Live with the card's switch, check the public `config` and `iframe` routes, then delete it from the card's "More actions for <name>" menu. It does **not** submit, because the feedback table has no delete route.
     - Run scraper `analyze-url` on https://example.com, save it as "Manual only" so it is never scheduled or run, then delete it.
   - `projects-mcp-removed.spec.ts`: both roles, on one public `e2e-<run id>-mcp-removed` project (made through the admin API, ledger-recorded). Checks that there is no Export / MCP tab, that `/projects/<id>/mcp` is rewritten to Overview, and that the header's **Connect via MCP** opens `/connect?project=<id>` showing `/mcp/global`. As admin it also checks that the retired per-project token routes and `GET /projects/{id}/autoseed` answer 404.
   - `workflow-custom-arrows.spec.ts`: both roles, read-only (`POST /workflows/validate` stores nothing). A `pass` / `fail` arrow out of a custom step is refused with the error pinned to that step; the plain arrow validates.
   - `projects-edit.spec.ts`: on three private `e2e-<run id>-edit*` projects (`lib/projects.ts`: admin API create, `inviteMember`).
     - Admin: Edit is in the card's "Actions for <name>" menu. Escape and Cancel close the Edit dialog without a PUT; an edit of name, description and visibility shows on the card, in `GET /projects/{id}` and on the detail page.
     - User, invited as a viewer: no actions menu on the card, an unshared private project is not listed, and a forced `PUT` gets a 403.
   - `sharing.spec.ts`: admin only, driving e2e-user in a second context, on two private `e2e-<run id>-share-*` projects. The Share dialog sets one Public (e2e-user lists it); invites e2e-user as a viewer (view-only banner, no Edit / Import / Generate / New Document, a forced `PUT` is a 403); then removes them (their `GET` is a 404).
   - `memory.spec.ts`: the caller's OWN personal memory: add (`e2e-<run id>-memory-<role>…`; a personal memory offers no +1), Forget (with its confirm), Restore from the Archived filter. An injected 500 on `GET /memory/review` shows the alert with Retry; a 403 is silent.
   - `connect.spec.ts`: a read global MCP token minted on /connect (shortest expiry offered), `POST /mcp/global` `tools/list` → 200, revoked in the UI → 401 with a Bearer challenge; and a 1-day token (`expires_in_days: 1`, API) the same way. The secret is never logged or written.
   - `error-states.spec.ts`: Dashboard, Categories, Projects, Data sources (`/scrapers`), Prioritization, Administration → General (`/admin/general`, admin only) and Memory with their load injected to fail (500, 403, timeout; `lib/inject.ts`): the screen's own error state, never its empty state, a blank page or the route error boundary.
   - `request-counts.spec.ts`: one `GET /sources/status` on `/admin/sources/plugins` (admin only), one `GET /feedback-forms?include=stats` and no per-card stats on `/feedback-forms`, one `GET /feedback/entities` on `/categories` (`/prioritization`'s batched project reads are `prioritization-requests.spec.ts`).
   - `prioritization-requests.spec.ts`: both roles, read-only. Loading `/prioritization` sends one `GET /projects?ids=…` per 200 listed projects (naming each once) and no per-project `GET /projects/{id}`. Also runs against the dev mock (`E2E_MOCK=1`).
   - `dashboard-data.spec.ts`: also holds the dashboard UI to the data on a 30-day window (never the "workspace is empty" welcome when there is feedback), and shows the welcome for an injected all-zero summary.
   - `modals.spec.ts` also checks that Add Data Source offers only the plugins the deployment enables (`GET /sources/status` keys), each tile opening with no API 4xx; `writes.spec.ts` also parses one undated review in Manual Import, sees the date gate disable Import, and cancels at the preview (no confirm call).
3. `cleanup` (teardown of `setup`): deletes only the entities THIS run recorded in `created.json` (entries carry the run id), then lists each collection again. Kinds without a delete route are retired the product's way, from the ledger only: agents then workflows archived, global MCP tokens revoked and memories forgotten, each as its owner. Workspaces and the review pages saved in them (`workspace-lifecycle.spec.ts`) are retired from the ledger too, as the admin with each workspace's `X-Workspace-Id`: a review page is deleted unless its workspace already answers 404; a workspace still open is deleted with its slug and the reason "e2e cleanup" when `/config.json` has `features.workspaceDelete`, else its other members are removed, its plugins turned off and it is reported kept (`finding`). Proof goes to `cleanup-proof.json`. `E2E_SWEEP_LEFTOVERS=1` also sweeps leftovers of earlier aborted runs (`e2e-<digits>-*`, or with `E2E_TRACK` only `e2e-<track>-<digits>-*`). It never touches a name that does not match.

## Local dev mock (`E2E_MOCK=1`)

`E2E_MOCK=1` (`MOCK` in `lib/env.ts`) is the suite's one mock switch, and `playwright.config.ts` its one runner: under it the config runs only the specs listed in `MOCK_SPEC_NAMES` (`lib/mock-specs.ts`, re-exported by `lib/env.ts`), as the admin, with no login (a DEV build without Cognito is an admin session), no saved session, no setup / cleanup and API calls without a token (`apiCall`); e2e-user steps skip. That list holds the specs below marked as running on the mock too, and the mock-only ones (each says why in its header; `COVERAGE.md` maps every page to its spec); `unit/helpers.spec.ts` fails when a spec branches on `MOCK` without being listed, or when anything else reads `E2E_MOCK`. Use private ports and kill only the PIDs you started:

```bash
cd voc-datalake/frontend
PORT=3417 node mock-server.js &   VITE_ENABLE_WORKSPACE_DELETE=true VITE_ENABLE_ENGINEERING=true VITE_API_ENDPOINT=http://localhost:3417 npx vite --port 5417 --strictPort &
cd e2e && E2E_MOCK=1 E2E_SITE=http://localhost:5417 E2E_API=http://localhost:3417 E2E_OUT=/tmp/e2e-mock \
  npx playwright test -c playwright.config.ts --grep-invert '@switched( |$)'   # or name spec files to run only those
```

(the script's first pass; its second pass, the `@switched` tests on a Vite built as after the projects' switch, is
below)

The same run as one command: `bash scripts/mock-e2e.sh` from the repo root starts the mock and Vite on
ports the OS hands out on 127.0.0.1, runs every mock spec, and stops what it started (`--plan` prints what it would
run). It is also validate.sh's `e2e: dev mock` step (lane `e2e`, group `e2e-mock`), opt-in and not in CI:
`bash scripts/validate.sh --only e2e-mock`. Since 8.00.00 it runs in three shards side by side by default, each with
its own mock, Vite and `playwright test --shard=<i>/3`, so no two shards share the mock's state; each shard's output is
under `<MOCK_E2E_OUT>/shard-<i>`. Measured on ten specs (83 tests): 530 s on one shard, 233 s on three, the same
results; peak memory about 2.5 GB on one shard and about 6 GB (5.9 GB) on three. On a smaller machine run one shard:
`MOCK_E2E_SHARDS=1 bash scripts/mock-e2e.sh` (or `MOCK_E2E_SHARDS=1 bash scripts/validate.sh --only e2e-mock`), which
takes about 70 minutes for the full run on its one worker; `MOCK_E2E_SHARDS=<n>` picks another count. Fixed ports
(`MOCK_E2E_API_PORT`, `MOCK_E2E_SITE_PORT`) need `MOCK_E2E_SHARDS=1`: shards side by side would collide on them.

It runs in two passes. A test tagged `@switched` (`test('…', { tag: '@switched' }, …)`: a page as it is after the
projects' switch) is left out of the first pass and runs in the second, against a second Vite built with
`VITE_PROJECTS_PER_WORKSPACE=true`, beside the same mock. The SPA reads that flag once, when Vite starts, so one pass
can't show a page both ways. The spec sets the mock's own side itself (`PUT /__mock/workspaces {"enabled": true, "resolve": true}`).
With no test tagged, the second pass passes. By hand, beside a running mock: start Vite with
`VITE_ENABLE_WORKSPACE_DELETE=true VITE_ENABLE_ENGINEERING=true VITE_PROJECTS_PER_WORKSPACE=true
VITE_API_ENDPOINT=http://127.0.0.1:<MP> npx vite --host 127.0.0.1 --port <VP> --strictPort` (the script's own
second Vite), then
`E2E_MOCK=1 E2E_SITE=http://127.0.0.1:<VP> E2E_API=http://127.0.0.1:<MP> npx playwright test -c playwright.config.ts --grep '@switched( |$)'`.

`sharing.spec.ts` skips there (it needs two real users), as does the `/mcp/global` call of `connect.spec.ts` (the mock does not serve it).

`workspaces.spec.ts` ([docs/multi-workspace.md](../../../docs/multi-workspace.md)) runs ONLY there: it turns on the mock's two workspaces (`PUT /__mock/workspaces`, `mock-workspaces.js`; off again afterwards, so the other mock specs keep the app without workspaces), then checks that `/` shows the picker with both, that choosing Acme Outfitters from `/dashboard` lands on `/workspace/acme/dashboard` with acme's id in every call's `X-Workspace-Id`, that the header's workspace menu switches to `/workspace/juniper/dashboard` with a full page load and juniper's id, and that an unknown slug shows "Workspace not found". It also checks a deployment whose data moved into the `default` workspace (the mock's `moved: true`): `/agents` shows the picker, never the app. It needs the mock's two fictional workspaces, which a deployment does not have.

`workspace-admin.spec.ts` runs ONLY there too, on the same switch (on for the spec, off again afterwards; each switch starts the mock's workspaces afresh). The mock has no sign-in, so the spec stores the mock caller's identity (`voc-auth`, its `sub`) for each page: the members page finds the caller's own row by it.
- The platform console (Administration → Workspaces → All workspaces, `/workspace/acme/admin/workspaces/all`) creates a workspace and enters it with a full page load to `/workspace/acme-field/`. With the slug field empty, the name "Café Field Ops" offers "Use it" ("Suggested: cafe-field-ops"), which fills and focuses the field; a slug typed before the name gets no suggestion. The reserved slug `default` is refused before anything is sent.
- The members page of acme adds `editor@example.com` as an Editor, makes them a Viewer and shows the last-admin refusal when the caller demotes themselves. In juniper (an editor there) the list is read-only, and Leave workspace, confirmed, loads `/` without it. The console then enters juniper, which the caller is no longer a member of, as admin, every call naming juniper.
- Workspace settings in acme saves acme's brand (not the deployment's) and turns a plugin on and off for acme; the console's Deployment brand tab saves the deployment's brand with no `X-Workspace-Id`.
- Rename: a blank name cannot be saved, a name past 80 characters never fits the field, a tab is refused in the dialog, none of them sending anything; a good name is one `PUT /me/workspaces/current` with acme's `X-Workspace-Id`, and the address stays `/workspace/acme/`. The old name is put back.
- Delete workspace, on a workspace the spec creates (`acme-popup`): Delete stays disabled until the slug is typed exactly, a reason is given and "I understand" is ticked; "Go to my workspaces" loads `/` without it, and `/workspace/acme-popup/` is "Workspace not found". This step needs Vite started with `VITE_ENABLE_WORKSPACE_DELETE=true` (as above; the repo root's `scripts/dev-with-mock.mjs` sets it).
- The S3 import explorer follows its place: an upload in acme is listed in acme only, a second workspace (`acme-depot`) lists none of acme's files, and the deployment view inside acme (`?scope=deployment`) reads with no header. The Data Explorer in acme sends acme's `X-Workspace-Id` on every listing and shows only acme's own `raw/`; the deployment's root lists no `ws/`.

The deployment's side of create, rename, members and delete is `workspace-lifecycle.spec.ts` (below).

`cross-workspace.spec.ts` runs ONLY there too: it turns on the switch with the caller a member of acme only (`PUT /__mock/workspaces {"enabled": true, "member": "acme"}`, which also makes the caller no platform admin to the workspace routes; off again afterwards) and checks that the address `/workspace/juniper/members` shows "Workspace not found" with acme as a link and no app. The API's side of the same rule, route by route, is `lambda/api/test/test_cross_workspace_routes.py`.

`agents-own-workspace.spec.ts` runs ONLY there too: it turns on the switch with `"ownData": true`
(every workspace holds its own agents: acme one, juniper none; off again
afterwards) and checks that Agents in acme lists acme's agent and none of the deployment's, every list call naming acme
in `X-Workspace-Id`, that Run now on acme's agent sends that header too, and that juniper lists neither.

`workspace-tabs.spec.ts` (`@switched`) turns `"ownData": true` on as well, with `"resolve": true` and
`"adminEverywhere": true`: every mock store a tab reads is then the workspace's own (`mock-own-data.js`, empty until
something is made there), so every tab of `e2e/lib/workspaceTabs.json` is `scoped` and asserted on the mock (A acme,
B juniper). The live walk (`E2E_TABS_A` / `E2E_TABS_B`) asserts the same against a deployment.

`workspace-first-run.spec.ts` (the first run of a deployment born on workspaces) runs ONLY there too: it creates a
workspace and needs callers who belong to none.
Each of its four parts sets the mock's switch as such a deployment (`PUT /__mock/workspaces {"enabled": true,
"required": true}`: `GET /me/workspaces` says `workspaces_required: true`, the caller is a member of neither workspace,
and `/projects` naming no workspace answers the 409 `workspace_required`), and turns it off again afterwards. A platform
admin from `/projects` gets "Choose a workspace or create one" with Enter for both, and Enter on Juniper Trail Co. lands
on `/workspace/juniper/` with juniper's id in every call; with `"empty": true` "Create your first workspace" creates
`field-team` through its form and lands inside it; with `"platformAdmin": false` a member of `users` only reads "You
don't belong to a workspace yet" at `/projects`, `/dashboard` and `/admin/workspaces/all`, with Sign out alone and no
projects request; with `"required": "refusal"` (the list does not say so) the Projects page's `GET /projects` is
refused and the gate shows the choice. The member's session is not the mock's: a DEV build without Cognito is a
platform admin's, so that part serves `/config.json` with a fake app pool and answers Cognito's token refresh in the
browser with an unsigned token of the `users` group (as `board.spec.ts` answers its sign-up); nothing reaches AWS.

`setup-guide-reviews.spec.ts` (the engineering agents' setup guide) runs ONLY there, with Vite started with `VITE_ENABLE_ENGINEERING=true` (the command above and the repo root's `scripts/dev-with-mock.mjs` set it; without it the guide is not available and the spec FAILS, "engineering mock not enabled", never skips): `/agents/setup` shows Understand the repository and Tenets done, "x of 6 steps done" and no "Arrives in"; the Tenets step's accepted v1 reads "Decided by Demo Admin" and the pack's approved v1 "Approved by Demo Admin", never the mock admin's sub (the routes answer the name beside the sub, read at answer time and never stored).

`csv-dataset-update.spec.ts` ([docs/csv-import.md](../../../docs/csv-import.md)) runs ONLY there: a CSV upload under a dataset name is previewed and imported, then the corrected file is previewed (one row to update, its before / after text) and confirmed with `apply_updates`; the API refuses an unconfirmed change (409) and `GET /feedback` holds the corrected text once. On a deployment it would write feedback, which has no delete route.

`assistant-workspace-plan.spec.ts` runs ONLY there: the owner's request ("Import the … reviews and make a project …") on the dashboard's assistant is one plan card with the project's create on it, with the mock's workspaces off and in Acme Outfitters alike, and no sentence says the workspace shares the deployment's data (8.00.00: the stream refuses or reduces no plan for sharing). The scripted assistant copies the stream's answer (`mock-assistant-plans.js`, pinned by `scripts/mock-assistant-plans.test.mjs`).

`radar-workspace-brands.spec.ts` (a workspace's own Radar brands) runs ONLY there: with the mock's workspaces on, acme's own Radar brand list is set to Rival Co. (`PUT /radar/brands` with acme's `X-Workspace-Id`; `mock-radar-brands.js` keeps each workspace's list by its header); `GET /radar/brands` there lists it alone, never the deployment's Globex; in `/workspace/acme/scrapers` a CSS-selector scraper with the Radar source ticked offers Rival Co. and not Globex, and its save is one `POST /scrapers` naming acme and `radar_brand: 'rival-co'` (200, listed). Through the API in acme a scraper, an app connector and a CSV upload naming `globex` are each a 400 with the server's text ("This workspace's Radar has no brand with this key. …"); the same scraper without the header saves, as before. It deletes its scrapers and empties acme's list afterwards.

`radar-workspace-exa.spec.ts` (a workspace's own Radar Exa key) runs ONLY there too: with the mock's workspaces on, acme's Administration → Sources → Radar Exa card says the key is the workspace's own; Save key sends one `PUT /radar/settings/exa-key` with acme's `X-Workspace-Id` (`mock-radar.js` keeps each scope's key by its header), acme's `GET /radar` then says `exa_configured: true` while the deployment's stays as it was, and Remove key, confirmed, sends acme's `DELETE`. With the workspaces off for one test, the deployment-wide card says nothing of a workspace. It removes acme's key afterwards.

`workflow-plan-check.spec.ts` (the plan check) runs ONLY there: read-only (`POST /workflows/validate` stores nothing), it opens the mock's seeded Feature builder workflow (`/agents/workflows/wf_fe4b1d2c3a5e`, the built-in feature flow) in English and in German and checks its `check` step: drawn as a gate (`data-kind`), with the plan check's glyph and its label in the node, and the flow valid in the server's check.

`workspace-category-access.spec.ts` (Members → Category access) runs ONLY there: with the mock's workspaces on, the admin opens Vic Viewer's Category access on `/workspace/acme/members`, limits Vic to the first category and saves; the `PUT /users/sub-viewer-demo/category-access` (Vic by sub) names acme in `X-Workspace-Id` (`mock-server.js` `accessRows` keeps each workspace's rows on it), the page says it saved, and opening the dialog again reads the one category back. The deployment's row for Vic (`GET /users/viewer-demo/category-access`, no header) still reads every category. The mock's switch-off afterwards drops the workspace's rows.

`connector-app-names.spec.ts` runs ONLY there: on `/scrapers`, New source → iPhone app (App Store) → Add App, the name "Example #1" is refused by the save (400, `mock-app-names.js`, the API's rule copied; `scripts/mock-app-names.test.mjs` pins it), the form says why above its button and nothing is saved; the same app under a plain name saves and the save answers `source_platform` (`<name>_iOS`). The spec deletes the app it saved. On a deployment the save would create a connector that imports reviews on its schedule.

`document-canvas.spec.ts` (the document canvas; helpers in `lib/canvas.ts`) runs ONLY there, on documents
it creates itself in `proj_1` (`e2e-<run id>-canvas …`): edit in place (the `## ` shortcut, "/" → To-do list, the
format bar's Bold), Save as one PUT with the loaded `expected_revision` ("Saved · v2", kept after a reload), Discard
(nothing sent), the two-page conflict (409, the banner, Load the latest), the leave guard, comments on a PR/FAQ
(Comment from the format bar, reply, resolve, Show resolved, the Comments | Evidence tabs), Share for review (create,
Copy, Turn off link), History (Restore v1 → v3 on the canvas), the outline, the read-only canvas of `proj_2`, a
keyboard-only save (Tab, Ctrl+S) and widths 360 / 390 / 768 / 1024 / 1440 with no sideways scroll.

`document-canvas-a11y.spec.ts` (the same page's accessibility and widths; checks in `lib/a11y.ts`) runs ONLY there too,
on a PR/FAQ and a research note it creates in `proj_1`, with reduced motion; each state passes axe (WCAG 2.2 AA and best
practice) with no serious or critical finding and scrolls nothing sideways. At 1440 / 1024 / 768 / 390 / 360 in dark
and light: reading, the File menu (inside the window), History, Share for review, the Evidence tab, a reply box and
Full screen (opening with the page's header on screen). At 360 dark: Escape out of History and Share back to File,
Escape closing an empty reply box (focus back on Reply), Ctrl+Enter posting a reply, and the Revise from comments
outcome (Close on its heading's line). The stale-save banner at 1440 and 360 in both themes; the read-only page of
`proj_2` at 1440 and 390 in light. The editor's own menus are `document-canvas`'s.

`document-sections.spec.ts` (the Documents tab's list in its four sections, docs/prototype-builder.md Part 4; checks in
`lib/a11y.ts`) runs ONLY there too, on `proj_1` with reduced motion, creating nothing: at 1440 the four sections (PRD,
PR/FAQ, Prototypes, Documents) in order with the counts of the project read (each document's `section`), all open,
each section's New, Enter and Space folding and unfolding PR/FAQ (its rows gone and back, Tab on to its New), every
section open again after a reload, and the Prototypes New opening the build dialog (Escape closes it, nothing built);
at 390 the row of section buttons above the strip, the first section with documents open, Enter on Documents putting
its rows in the strip, the row inside the window. Each state passes axe with no serious or critical finding and
scrolls nothing sideways. `lib/canvas.ts` `revealDocumentRow` opens a row's section below 1280 px for the specs that
open a document there.

`document-canvas-perf.spec.ts` (the canvas on long documents) runs ONLY there too: it creates a 60,000- and a 200,000-character document in
`proj_1` (`e2e-<run id>-canvas perf …`), types three bursts with pauses into a paragraph with a citation, and reads the
browser's Event Timing and Long Tasks: no main-thread task over 200 ms (the slowest keystroke is reported but held to no bar:
a loaded machine stretches keystrokes, and no keystroke number told the old code from the new; the numbers go to `$E2E_OUT/canvas-perf-<size>.json`).

`prototype-feedback.spec.ts` (the prototype Feedback view, docs/prototype-builder.md Part 3; checks in `lib/a11y.ts`) runs
ONLY there too: it builds two versions of one prototype in `proj_1` (`e2e-<run id>-feedback prototype …`; the mock seeds
each version with the same pins, so every item folds two testers), opens v2's Feedback at 1440 and 360 with reduced
motion: the anonymity note, a folded item ("2 testers said this", v1, v2), its checkbox ("1 selected, 2 pins", the
count `aria-live`), Select all in this group, and Escape back to Feedback; each state passes axe with no serious or
critical finding and scrolls nothing sideways. On a deployment it would build prototypes (an LLM job).

## Workspace lifecycle on a deployment (`E2E_WORKSPACE_LIFECYCLE=1`, run alone)

`tests/workspace-lifecycle.spec.ts` drives one workspace through its life as the admin test user, who must
be a platform admin (the `platform-admins` Cognito group: `GET /platform/workspaces` answers 200, else the spec skips
and says so): create `e2e-<run id>-workspace` at the slug `e2e-<run id>` and enter it, rename it (the caller's
`GET /me/workspaces` and `GET /platform/workspaces` read the new name, the slug unchanged), add e2e-user as a viewer
(by their id token's email; they list and enter it, a rename is a 403) and remove them again. Then web_reviews, which
a new workspace starts with on: turned off, Run now is the declared 409 "Enable this plugin for the workspace first"
(never a 500); turned on again, one review page (https://example.com/, 1 page, Manual only) is saved in the workspace
(listed there, not in the deployment's list) and run (never a 500; a 409 is accepted only with its reason). It looks at
`/workspace/<slug>/workspace-settings` (the name card, and the delete card exactly when `/config.json` has
`features.workspaceDelete`), then deletes the workspace with its slug and "e2e cleanup" (`GET /me/workspaces/current`
the declared 404, the platform list `deleting`). `features.workspaceDelete` is on unless the deployment was made with
`-c workspaceHardDelete=false`; without it the spec turns the plugin off and leaves the workspace to the cleanup, and
it runs at all there only with `E2E_WORKSPACE_KEEP=1`: such a workspace can never be removed. The workspace and its
review page are in the ledger the moment their ids are known (kinds `workspace` and `review-page`), so the cleanup
retires them whatever fails.

It is opt-in and runs ALONE (no shard group; `unit/shard-groups.spec.ts`): the creator stays the workspace's admin
member until the delete job removes its rows (its fence is about 21 minutes after the delete), and `GET /me/workspaces`
lists it until then, so the workspace gate sends the admin test user's every page outside `/workspace/` into it (one
workspace) or to the picker (several). Start no other run against the deployment before `GET /platform/workspaces`
no longer lists it.

```bash
E2E_WORKSPACE_LIFECYCLE=1 npx playwright test -c playwright.config.ts --project=admin tests/workspace-lifecycle.spec.ts
```

## QA track s1 (`E2E_TRACK=s1` only)

`tests/s1-a-data.spec.ts` and `tests/s1-b-assistant.spec.ts` skip unless `E2E_TRACK=s1`, because they write feedback that cannot be deleted:

- S1-T1/T2: a web scraper via Analyze URL, saved Manual only; every Add Data Source tile opened and closed with no write.
- S1-T3: exactly ten `[e2e-qa]` comments through Manual Import (paste, AI parse, preview, confirm), source channel `e2e-qa`. Guarded by `importAttemptedAt` in `$E2E_OUT/s1-state.json` (set before the click) and by a search for existing `[e2e-qa]` items: it never imports twice.
- S1-T4: polls until all ten are enriched, then finds them on the feedback detail page, Categories and Data Explorer.
- S1-T5…T8: the assistant (floating and /chat) judged by the tool calls and results in its SSE stream (`lib/sse.ts` taps `fetch`), a project created through an approval card, a project and settings read back, reload mid-stream and after completion, history in a fresh context, and the `e2e-user` write-tool permissions.
- S1-T9: Lambda `REPORT` lines for every step window (`lib/cloudwatch.ts`, read-only `aws logs filter-log-events` with the operator's own credentials) go to `lambda-reports.json`.

## QA track s2 (autonomous agents)

`tests/s2-agents.spec.ts` (QA track s2, autonomous agents) runs ALONE, without the shared setup/teardown: `npx playwright test -c playwright.config.ts --project=admin --no-deps tests/s2-agents.spec.ts`. It signs both roles in itself; it covers the assistant creating and editing an agent, the drag-and-drop workflow editor (native HTML5 drag, handle-to-handle connects, round-trip), Run now / Cancel with Step Functions history and Lambda `REPORT` lines (`lib/aws.ts`, read-only AWS CLI calls), duplicate/export, enable/disable, and e2e-user refusals. Its own `s2-99` cleanup archives the agent, forgets the memories its runs made, deletes the conversations it started and any project its runs created (each run's journal is read again: `lib/agentRuns.ts`), then archives this run's workflows from the Workflow library on `/agents/workflows` (`lib/workflows.ts`: Archive → "Archive this workflow?" → `DELETE /workflows/{id}`), and checks the built-in has no Archive and answers 409; runs have no delete route and stay (named `e2e-<run id>-*`). Like every spec that cleans up after itself, it takes only the ledger entries its own tests recorded (`specLedger()` in `lib/ledger.ts`: each entry carries the `spec` file that recorded it): in a sharded run other specs share the shard's ledger and their entities are still in use. Only the shared teardown (`tests/cleanup.spec.ts`) takes the whole run (`runLedger()`).

`tests/s2-workflow-rebuild.spec.ts` (same gating: `--project=admin --no-deps`, signs both roles itself) rebuilds the
built-in workflow from a cleared canvas using only the palette and the side panel (steps, arrows with conditions,
loops opened by clicking their frame), saves it as an e2e-named workflow, diffs `GET /workflows/{new}` with
`GET /workflows/wf_default` (ids and positions aside), checks e2e-user's read-only view, and in `s2wr-99` archives
the agent, then its workflows from the Workflow library (`lib/workflows.ts`; the built-in has no Archive and `wf_default` answers 409). It also runs against the local dev
mock (`E2E_MOCK=1`, no login, user step skipped); the header comment has the commands.

## QA track s3 (personas and documents)

`tests/s3-personas-documents.spec.ts` (QA track s3) is a long, admin-only scenario. It generates personas and checks each avatar `<img>`, the signed CDN URL and the S3 object. It imports a persona and regenerates an avatar, then edits the imported persona (03c, Edit Persona → Save Changes) and deletes it through "Delete Persona?" (Cancel first keeps it), consults personas and asks the assistant about a document. It generates a PRD and PR-FAQ (wizard and assistant), edits them (editor and assistant approval), then runs remix, Markdown/TXT/PDF export, research and a prototype smoke test. Finally it deletes the project and proves the avatars were swept: every object under `avatars/{persona_id}/` (plus the legacy flat keys) is listed before and after, and the "before" listing must contain every key a persona's `avatar_url` names. It also deletes every conversation the run started (from the ledger, by kind). Run it with `--project=admin --no-deps`; the spec deletes and proves its own project. Its helpers are:
- `lib/jobs.ts`: follows a job and records each poll, queue-to-start and total.
- `lib/cloudwatch.ts` and `lib/assistant.ts` (shared with s1 and s2, see below).

## QA track design (read-only audit)

`playwright.design.config.ts` runs `tests/design-*.spec.ts`: every screen and overlay as both roles at 1440 and 390 widths, in both themes, with the deep audit (`lib/deepAudit.ts`, `lib/designRun.ts`). It creates nothing, so it has no cleanup teardown. `E2E_MOCK=1` runs it against the local dev mock (admin projects only). Both runners share `lib/runConfig.ts`.

## Shared helpers (all tracks)

- App selector hooks: accessible names first — the sidebar's `<nav aria-label="Main">`, Personas-tab cards named by the persona, Home's agent-decision `article` named "<agent> needs your decision", the empty assistant's region "How can I help?". Where no natural name exists, a `data-testid`: `fr-card-<id>`, `fr-status-badge`, `persona-avatar` (the image only; the initials fallback has none), `platform-version`, `prioritization-row-toggle`, `memory-card`, `room-vote-panel`, `radar-release`, and `data-revision="<n>"` on workflow History rows. Prefer these over CSS classes or DOM shape.
- `lib/test.ts`: every spec imports `test` from here. Its contexts strip persisted UI state (`voc-assistant-ui`, `voc-manual-import`, `voc-assistant-bubble`, and a workspace's own `voc-assistant-ui:w/{slug}` and the like; `PERSISTED_UI_KEYS` in `lib/context.ts`) from both saved sessions once per spec file, and record every conversation a run starts (the `threadId` of each `POST /chat/stream`) in the ledger as the context's role, so cleanup never misses one whose save was refused. They also record every entity a browser create call makes (`POST /projects`, `/feedback-forms`, `/agents` with its workflow copy, `/workflows`, `…/duplicate`; `lib/context.ts` `browserCreated`): the assistant's approved writes run in the SPA, so an entity the model named reaches the ledger too. Such an entry is labelled under the run prefix when its own name is not an e2e name. A spec that calls `browser.newContext` itself wraps it, in the same statement, in `prepareContext(context, role)` (`lib/test.ts`; `unit/helpers.spec.ts` fails otherwise); one that writes its session back uses `saveSession` (`lib/context.ts`), which drops the UI state too.
- `lib/agentRuns.ts`: `runTargetProblems` (before any Run now: the agent runs this run's e2e workflow, and the workflow has only `start` / `aggregate_reviews` / `custom_llm` / `end` steps) and `recordRunProjects` (projects a run created, read from its journal: `node_finished` "Created project {id}" with the same `ref.project_id`, recorded in the ledger; a reused project is returned, never recorded). `lib/runCleanup.ts`: ledger-driven conversation and project deletes with proof, by kind and run (never by label). `lib/avatars.ts`: avatar keys in both layouts (`avatars/{persona_id}/{hash}.{ext}`, legacy `avatars/{persona_id}.{ext}`).
- `lib/dialogs.ts`: `dialogNamed(page, name)`. Find dialogs by accessible name, never `getByRole('dialog').last()`: the floating assistant panel is a dialog as well.
- Offline checks of these helpers: `npx playwright test -c playwright.unit.config.ts` (no deployment, no credentials).
- `lib/assistant.ts`: one assistant driver. `ask` / `approve` / `decline` judge a run from the SSE tap (`lib/sse.ts`, s1); `askAssistant` drives the UI without the tap, approves up to `approveMax` cards and measures `/chat/stream` headers, TTFB and total (s3). `openFloating` opens the panel from the bubble or a project's "Ask the assistant" (s2 uses it).
- `lib/cloudwatch.ts`: Lambda `REPORT` lines, `statsOf`, log lines (scrubbed) and step windows, by Lambda base name (`voc-chat-stream`). Pad a window's end with `LOG_LAG_PAD_MS` when reading right after a step.
- `lib/aws.ts`: the one AWS CLI runner (read-only), account/region, physical names, Step Functions execution timings.
- `lib/recorder.ts` stores `durationMs` and `ttfbMs` per call.
- `lib/inject.ts`: `injectFailure(page, { method, path, query?, failure })` answers matching API calls in the browser (a status with the API's JSON error body and CORS headers, any status and body, or a timeout); `withoutInjected(problems, …specs)` drops exactly the problems it caused from a `runStep` verdict.
- `lib/api.ts` `apiCall(role, method, path, body, { workspace })` sends `X-Workspace-Id` as the SPA does inside `/workspace/{slug}/`; `lib/workspaces.ts`: a run's workspace slug, the site's `features`, the paged platform list and lenient reads of the workspace routes' answers.
- `lib/mcp.ts`: `mcpToolsList(token)` calls `/mcp/global` as an assistant does. `lib/workflows.ts`: archive from the Workflow library (the API instead when a name is not unique).

## Ops checks (read-only, `E2E_OPS=1` only)

`playwright.ops.config.ts` runs `tests/ops-capacity.spec.ts`, `tests/ops-postdeploy.spec.ts` and `tests/ops-workspace-orphans.spec.ts` with the operator's ambient AWS credentials (no browser login, no writes, nothing to clean up): list/describe/get calls and Logs Insights queries only, through `lib/aws.ts` and `lib/ops.ts`. Window: `E2E_OPS_SINCE=<ISO time>` (e.g. the deploy) to now, else the last `E2E_OPS_HOURS` hours (default 24).

```bash
E2E_OPS=1 E2E_OPS_SINCE=2026-10-07T08:00:00Z npx playwright test -c playwright.ops.config.ts
```

- `ops-capacity`: every `voc-*` Lambda within the sizing policy (peak memory ≤ 60 % of MemorySize; CPU, the worse of the weighted and the p95 share over calls ≥ 100 ms, ≤ 60 %; fewer than 20 such calls is "insufficient data", and a size pinned by Power Tuning waives the CPU rule), using the same evaluator as `voc-datalake/scripts/capacity/capacity-query.sh` (`voc-datalake/lib/sizing/capacity.ts`). Unmeasured functions are printed and attached as an annotation. Evidence: `ops-capacity.json`.
- `ops-postdeploy`: failure queues empty, `voc-*` alarms OK, the feedback processor's event-source mapping at 10 records / 5 s and enabled, 0 ERROR lines from the memory workers, the custom metrics `FlexFallback`, `ModelFallback` and `AssistantSessionWriteFailed` at 0, and the API stage serving exactly the API definition's methods (a retired route not served; it reads `E2E_API` for the API id and stage). One test per check. Evidence: `ops-postdeploy-*.json`.
- `ops-workspace-orphans` (8.00.00, G109; only with `E2E_ORPHAN_WORKSPACE=<ws id>`, a workspace whose hard delete completed): every table and bucket the delete worker names (`voc-workspace-delete`'s `*_TABLE` and `*_BUCKET`) and its credentials path hold nothing of the workspace but what the delete keeps by design (its audit trail and tombstones, the job row, the slug guard, the inbox claim, the MCP audit trails). It Scans every swept table once (filtered, keys only). Evidence: the attachment `workspace-orphans.txt`.

See docs/lambda-sizing.md for the policy.

## Latency budgets

`lib/budgets.ts` holds a p95 budget per screen and per API endpoint, each with a `source` naming the production measurement it came from (the VERIFY sweep and step records, the PERF Lambda reports). Two specs assert them:

- `screens.spec.ts`: each screen's navigation DOMContentLoaded (default 1.5 s, `login` 3.5 s) and the slowest API call it makes while loading, excluding the `/chat/stream` SSE (default 4.5 s; `admin-system-logs` 8 s).
- `api-sweep.spec.ts`: each direct GET (default 3 s; slower routes such as `/sources/status`, `/logs/*`, `/users`, `/memory`, `/projects/{id}` have their own number).

`E2E_BUDGETS` picks the mode. `hard` (the default) fails the test on a breach. `soft` records each breach as a `budget` annotation and lets the run continue, which is how to measure a new deployment. `off` skips the check. The functional assertions run first, so a budget never hides a real failure. Change a number only with new evidence, and update its `source` in the same change.

## Security probes

`tests/security-probes.spec.ts` checks the API directly, with no browser:

- a bad or missing form id on the public `iframe` route answers a JSON 404 that reflects nothing, and a real form's page carries CSP, `nosniff` and `no-referrer`;
- a gateway 401 names the site's CORS origin, varies on Origin and Authorization, and challenges with `Bearer`;
- `POST /scrapers/analyze-url` and `POST /scrapers` are a 403 for e2e-user. For the admin, analyze-url refuses the metadata IP, localhost, loopback and `file://` (400), and refuses a public URL that redirects to the metadata IP (override the redirector with `E2E_SSRF_REDIRECT_URL`): analyze-url is an assist job, so the 202's job is polled (`GET /scrapers/jobs/{id}`) until it ends `failed` with "Redirect refused". A malformed body (invalid JSON, or JSON that is not an object) gets a 400 (a 403 for e2e-user), never a gateway 502;
- a junk `days` falls back to the route's default window instead of failing (`validate_days` never raises, so this is a 200, not a 400);
- e2e-user `DELETE /logs/validation/{source}` is a 403 (the admin is never sent it);
- error bodies are short and carry no exception text, traceback or path.

Its only write is an e2e-named feedback form, created only when no form exists. That form goes in the ledger and is deleted in `afterAll`. Run it alone with `npx playwright test -c playwright.config.ts tests/security-probes.spec.ts`.

## P3 specs (production and the local dev mock)

These run in the default production run (both roles; writes are admin-only and e2e-named) AND against the local dev mock (`E2E_MOCK=1`, see [Local dev mock](#local-dev-mock-e2e_mock1): no login, the mock API without auth; steps the mock cannot model skip and say why).

- `prioritization.spec.ts`: the board, and the public `/vote/:sessionId` in a fresh context with no session (an unknown id says so; its submit is a 404). The room vote end to end (any open vote of the row closed first, open on the board after its confirm, a phone ballot, close, refusal with a 409, then a capped session refusing the next device with a 429) runs on the mock only, because ballots have no TTL and no delete route.
- `account.spec.ts`: the caller's own "My objectives & KPIs" (`/settings/my-context`) saved through the UI, then the original objectives put back (also in `afterAll`) and proven equal. Also checks that Company's **My objectives** link opens that same section (`/account/objectives`).
- `in-page-tabs.spec.ts`: the forms builder's 8 tabs on an unsaved Blank form (left through its back link with Discard, nothing is written) and the 3 Admin logs sub-tabs, which must show no text block longer than 200 characters (no customer data in the logs).
- `i18n-smoke.spec.ts`: 9 locales × 5 screens, with the language set through `voc-language`. Checks `<html lang>`, that no raw key is on screen (it matches exact English key paths and `ns:key` references), and that nothing overflows horizontally.
- `network.spec.ts`: slow 3G (CDP), a dropped list request (`route.abort`) and `context.setOffline` on /projects, /feedback-forms and /agents, followed by recovery. It also cuts `/chat/stream` after the first answer bytes (`lib/network.ts`), then reloads: the page shows "Still generating…" and then the server's answer.
- `concurrency.spec.ts`: two tabs on one user.
  - Workflow: the stale save gets the 409 conflict UI and the server keeps the first save. In production it uses an e2e agent and an e2e workflow, archived and deleted in `afterAll`.
  - Document: the stale save carries the revision it loaded and gets the 409 conflict UI ("Load the latest" / "Save mine anyway"). The server keeps the first save, and the stale one makes no version.
  - Assistant: two conversations answer at once.
- `auth-session.spec.ts`: production only, each case in its own context; it never writes the saved session back.
  - Expired tokens in storage: a silent refresh on boot.
  - Expired tokens with no refresh token: `/login/expired` with "Session expired".
  - One 401: a refresh and a retry.
- `assistant-notifications.spec.ts`: `Notification` is replaced by a recorder and the tab is made to look hidden. A reply notifies only while the tab is hidden, and the notification uses generic words.
- `flows-matrix.spec.ts`: the main flows in dark and light, and the project flow at 390 px with no horizontal overflow.
- `prototype-enlarge.spec.ts`: Escape inside a prototype frame rewritten with `document.open()` closes the Enlarge overlay and returns focus to the button (the prototype's pin widget forwards Escape out of the opaque-origin frame; the mock prototype carries the real widget, and production skips that case for a prototype built before 5.35). It also opens the tester pins panel. Production is read-only here: it uses an existing prototype or skips.
- `design-screens.spec.ts`, the palette check: no app-coloured solid background off the Kiro palette, and no `rgb(59, 130, 246)`, on 5 screens in both themes (`offPaletteFills` in `lib/design.ts`). Inline user colours, such as a customer's form theme, are only annotated, except on a new form's theme (the forms builder's Settings tab, judged within the builder).

## Feedback Forms v2 (production and the local dev mock)

`feedback-forms-v2.spec.ts` is the owner's test plan for the form builder ([docs/feedback-forms.md](../../../docs/feedback-forms.md)), as the admin, with the e2e viewer in its own context for the permission steps. Run it alone after a deploy, with the env file sourced:

```bash
cd voc-datalake/frontend/e2e
E2E_SHOTS=/tmp/forms-shots npx playwright test -c playwright.config.ts --project=admin tests/feedback-forms-v2.spec.ts
```

1. Create: four templates (NPS, Cancellation / churn, Switching back to the old interface, Bug report), each saved; Describe your form (the AI draft opens unsaved and nothing is saved; a second draft is stopped with Stop → "Stop drafting?", and nothing opens once its job ends); Blank.
2. The builder, on the Blank form: every tab; one question of each of the ten types (a single choice with Other shown as a dropdown, a multiple choice with Other, None, chips and 1 to 2 answers); a second ending, a logic jump to it from the NPS question, a hidden field and Polish; Save; a stale save from a second page gets the 409 banner (Compare, then Reload theirs).
3. Test mode: the test link, opened with `hf_<id>=` and `lang=`, every question answered (by keyboard, so no pick moves on by itself) at 1280 and at 390 px under the TEST strip; the two test responses are on the Test tab and `response_count` stays 0.
4. Live: Publish, three real responses (one takes the logic jump; the first open answer of each starts with `=`, `+` or `@`), polled until the API lists them (a deployment processes them first), then Results per question, the Drop-off funnel, the Responses table, and the CSV: labels and ids as two header rows, one row per response, no cell starting with a formula character.
5. Deleting test responses: the e2e viewer on the admin's form is a 403 `test_responses_admin_or_creator` with words that say who may, and its Test tab offers no Delete all; on a form the viewer creates (its API create is in the ledger, the admin issues its test link) the viewer deletes as the creator and the admin as an admin; the admin then deletes on its own form, the real responses untouched.

Every form is e2e-named, in the ledger and deleted in `afterAll`. On the dev mock the viewer's steps skip, the funnel check skips (the mock counts no open for a new form), and the second draft carries the mock's `#slow` marker (`mock-forms-draft.js`), so Stop meets a draft still being written.

## Coverage specs (production and the local dev mock)

`COVERAGE.md` maps every page, tab, dialog and flow to its spec. These specs cover feedback boards, participants, Radar, decisions, workflow history, personas and the URL-addressed surfaces. Unless marked "dev mock only", each runs in the default production run and against the dev mock, and keeps the safety model (e2e names, own cleanup with a 404 proof for kinds the ledger does not hold, no email, no third-party fetch, no feedback written):

- `participants.spec.ts`: lists create / rename / delete, a person added to an e2e list (`e2e-<run id>-…@example.com`), found, opened and erased; a project's Participants tab links and unlinks a list with its reach; the ask composer's validation and Send disabled while email is off (`POST /participants/asks` is intercepted, 0 hits). A real ask goes only to the mock's fixture list. e2e-user: no delete controls, forced deletes 403.
- `unsubscribe.spec.ts`: the public page with no token and with a garbage token: no POST on load, one POST on confirm, the generic answer, nothing leaked.
- `feedback-boards.spec.ts`: the "Feedback boards" nav item, the board list `/feature-requests` and its seeded Sales card opening `/feature-requests/sales-feature-requests`; for the admin the Edit link and the gear to `/admin/boards[/<id>]`, that tab (its h1 and current navigation link, the boards, company domains, one board's editor and back); e2e-user sees no board admin controls. Read-only.
- `feature-requests.spec.ts`: the Sales board `/feature-requests/sales-feature-requests`: create, +1 with a customer in USD, search / status filter / sort, the `/feature-requests/sales-feature-requests/<id>` deep link, status Planned, delete (404 proof); e2e-user sees no admin controls and a forced status PUT is a 403.
- `board.spec.ts`: `/board` and `/board/sales-feature-requests` with the app session; `/board/login` renders and refuses an `example.org` address server-side (only `SignUp` reaches Cognito, every other call is aborted, so no code is emailed). Production runs the sign-in steps only when `/config.json` has a `board` pool and `example.org` is not an allowed domain.
- `product-interview.spec.ts`: "Fill with AI assistant" opens the assistant with the interview draft and sends nothing; the send runs in production only with `E2E_ASSISTANT_SEND=1` (`lib/optIn.ts`).
- `product-sources.spec.ts`: the Product tab's Sources card, Extract, the review and the gaps panel. On the dev mock: a Markdown file, a PDF and a link reach Ready, Extract, accept one field, Accept all proposed, a typed answer, Extract again, and the read-only project offers no write. In production the e2e-user viewer of a private e2e project sees the tab read-only, and the billed part (one Markdown source, Extract, accept one field, as the admin) runs only with `E2E_PRODUCT_EXTRACT=1`.
- `source-default-pii.spec.ts` (dev mock only, as the admin): Source policies' Sources without a profile on a deployment with no stored default (Keep as received, the hint that new deployments redact by default), a profile added at Redact, the default switched to Redact and saved with the profiles (the PUT carries `default_pii: "redact"`), saved after a reload without the hint; then the NPS form's contact question shows that contact answers will not be kept as typed, linking to Source policies. Never in production: the save changes a live deployment's privacy default.
- `erasure-board-ballots.spec.ts` (dev mock only, as the admin): Source policies' "Erase one person's feedback", an erasure by email of the mock's verified account (`mock-dimensions.js` `BALLOT_ACCOUNTS`) reads "Completed" with "Prioritization ballots erased: 2" and no follow-up; one of the account holding its address unverified reads "Completed: check the account in Users" with the follow-up saying what to do; and one of the account that started an ended engineering run reads "Completed" with "Engineering run files deleted, every version of each (a run that named the person): 12" (each the newest row of its address). Never in production: an erasure deletes a person's data for good.
- `workflow-history.spec.ts`: History on the built-in (read-only) and on an e2e workflow with two revisions; an old revision opens read-only, closing keeps the current one.
- `radar.spec.ts`: brands, compare, releases, the reviews dialog and a review's details; any `POST /radar/scan` fails the test.
- `decisions.spec.ts`: a decision created, edited (the card updates without a reload, also on a second edit) and deleted on an e2e project (verdict Park, no Bedrock). The project delete sweeps the decision.
- `persona-avatars.spec.ts` (`lib/personaAvatars.ts`): every persona has an `avatar_url` and its card's image answers 200 with `naturalWidth > 0` (the initials fallback fails). Generating personas in production needs `E2E_PERSONA_GENERATE=1`; agent-made personas are checked when this run's ledger has an agent-run project (agent-made personas get portraits by default). s3 step 02 and s2 (soft) call the same helper.
- `surfaces.spec.ts`: the five Account tabs; Administration's home (`/admin` opens General) and every tab, section and card at its own address (the tab selected in the tab row, the section in its switch, the card's heading; Version shows an `X.YY.ZZ` platform version; an older address is replaced by its new one; e2e-user is redirected off `/admin`); Company tabs, the Agents views, the Home brief, the review window deep link (Escape, no prev / next), and German on Participants and Feature requests.

## Evidence (`$E2E_OUT`)

- `steps/<role>-<theme>-<step>.json`: each step's network calls (method, path, status, duration), console errors and warnings, page errors, navigation timing, axe violations by impact, the design audit (off-palette colours, fonts, emojis, focus indicator), notes, and the screenshot path.
- `api-sweep-admin.json`, `api-sweep-user.json`, `created.json`, `cleanup-proof.json`, `playwright-results.json`.
- `node e2e/summarize.mjs "$E2E_OUT"` prints per-step pass/fail, API latency p50/p95 per endpoint, and axe totals.
- `node e2e/summarize-design.mjs "$E2E_OUT"` scores each screen of a design run (`tests/design-*.spec.ts`) from 0 to 100 and writes `design-summary.json` and `design-summary.md` next to the input.
- `playwright.ops-mock.config.ts` runs only `tests/ops-visual-check.spec.ts` against the local dev mock, without production auth (usage in the file header).
