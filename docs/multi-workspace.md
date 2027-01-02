# Multi-workspace

One deployment of the platform (one set of tables, buckets and Lambdas) serves several separate teams or customers,
each in its own **workspace**. It is the pool model: every row and object carries its workspace, so a team only ever
sees its own data. The control plane, members, the per-workspace data path (ingestion, processing, retention, erasure,
export and hard delete), settings, Radar, memory, conversations, logs, MCP credentials, product agents, automations
and plans, participants, feedback boards (Promote included) and the morning brief are built.
Projects and everything behind the projects seam are per workspace with the projects' switch, `workspacesNative`
([Deployment Guide](deployment.md#workspacesnative)). A new deployment is born on workspaces: the deploy finds no
VocCoreStack and turns the switch on by itself, the web app opens nothing outside a workspace, and a platform admin
creates the first one. An existing deployment keeps it off until its migration, and a request that names no workspace
acts in the deployment's own scope, as before workspaces. The stores the deployment once shared with every workspace
(participants, a board request's Promote, the automations and plans, the morning brief) are split per workspace on
every deployment, whatever the projects' switch says (8.00.00): a request that names a workspace reads and writes that
workspace's rows, one that names none the deployment's.

> **Words.** Here a *workspace* is the tenant: a team's whole copy of the product. Older docs also say "workspace" for
> a deployment's shared content (TENETS.md D5's "workspace deletes"); all of that belongs to exactly one workspace.

An existing deployment moves its own data into `default`: [the migration](#the-migration-into-default-3h-m0-to-m4).

## Decisions

| # | Topic | Decision |
|---|---|---|
| 1 | Isolation | Soft isolation: enforced in code, not by per-workspace IAM roles |
| 2 | Platform admin | A top-level role. Sees every workspace and can enter one with full admin rights; every entry is audited. Settled in 8.00.00: under decision 25 the entry stays as an explicit grant, live-checked against the `platform-admins` group (`shared/platform_admin.py`) and audited per entry (`AUDIT#WS#{ws}`), the cross-workspace suite's one sanctioned way in |
| 3 | Membership | One Cognito user, many workspaces, a different role in each |
| 4 | Invites | Only workspace admins and platform admins invite. An invitee may already have an account |
| 5 | Creating workspaces | Only platform admins |
| 6 | Configuration | Everything per workspace: brand config, categories, dimensions, sources, models, plugins, menu, Radar |
| 7 | Branding | One logo and colour scheme for the whole deployment; no per-workspace chrome |
| 8 | Credentials | Per workspace, under the customer-managed KMS key; the store is decision 19's |
| 9 | Cost | Cost reported per workspace |
| 10 | Quotas | Workspaces share Bedrock capacity; an optional daily token cap per workspace, off by default (`-c workspaceDailyTokens=<n>`, 8.00.00: [below](#a-daily-token-cap-per-workspace)) |
| 11 | Delete | Hard delete of a whole workspace, after offering an export (the controller's own request, D5: [settled](#tenet-questions-settled-owner-2026-11-12)) |
| 12 | Existing deployments | Superseded in part by decision 25 (their data moves into `default`); still holds for what decision 21 names |
| 13 | Radar | Per workspace |
| 14 | Sharing (not in this release) | Workspaces stay separate. Not in 8.00.00: sharing would be a new feature, workspace B importing from A through a plugin that A approved ([below](#workspace-import-plugin-not-in-this-release)) |
| 15 | URL | `/workspace/{slug}/…`; the slug is fixed when the workspace is created |
| 16 | Repository | Superseded: a branch of this sample, keeping its version line and CHANGELOG rule |
| 17 | Workspace delete | The data controller's own request: stated basis, the slug typed, an audit row, a tombstone per deleted item, the export offered first ([settled](#tenet-questions-settled-owner-2026-11-12)) |
| 18 | Imports and erasure | An erasure in the source does not reach an importer's copy: each workspace is its own boundary (TENETS.md D8) |
| 19 | Credentials store | One SSM Parameter Store SecureString per plugin namespace, standard tier, under the customer-managed key (`/voc/ws/{ws}/credentials/{plugin}`), not a Secrets Manager secret per workspace ([Credentials](#credentials)); the deployment's shared secret is unchanged |
| 20 | Workspace audit rows | Their partition key starts with `AUDIT#` (`AUDIT#WS#{ws}`) |
| 21 | Rollout | Not migrated: the gsi4/gsi5 re-key and decision 19's store each have an upgrade note ([Upgrading](#upgrading)) |
| 22 | An unmark after the switch | The projects' switch row is on only while it names the backfill's current, complete marker (`lambda/shared/project_scope.py` `switch_row_current`; its Lambda reader `projects_switched` removed in 8.00.00, G277); "off after on" is a refusal by name, never a fallback. Superseded in part by decision 25: S0's check is the migration's precondition, and the cut-over's mark moves an existing deployment |
| 23 | The deployment's `public` and workspace-only accounts | Dropped: after the migration `public` means default's members; a new deployment has no deployment `public`. Before a deployment migrates its policy is unchanged (`shared/project_access.py` `_base_role`) |
| 24 | The deployment's projects inside a workspace | Dropped: no "Projects from before workspaces" list and no claim-or-deployment dual lookup; after the cut-over an id is looked up in its claim only |
| 25 | The default workspace ([the migration](#the-migration-into-default-3h-m0-to-m4)) | A new deployment is born on workspaces (the switch detected on); an existing one moves its own scope into `default`, its people becoming default's members, later ones by invitation; no access across workspaces unless explicitly granted (D8). **Four points**: (1) `default` is a normal workspace id named "Default" with the reserved slug `default`; (2) the deployment's admins become its admins, its users editors, a read-only person a viewer; the deployment's administrators keep their operator powers and get no bypass into a workspace; (3) the migration runs only through the operator's scripts, never a route; (4) the old keys stay read-only for 30 days after the cut-over, then a reviewed cleanup. **Three additions**: an erasure and a retention window reach both copies until the cleanup ends; a full rehearsal on a copy passes before a real deployment migrates, its result kept with the release's review; an object's copy keeps its content type, metadata and key, checked by digest. The retention windows become the platform's defaults. After writes open the migration is forward-only. **Waits for the maintainers**: running the windows' move, the copy or the cut-over on a real deployment, the cleanup's deletes and a discard (through `voc-retention`, D1, D5), and decision 2 |

## Upgrading

**The projects' switch (8.00.00).** Nothing to pass. A deploy run by the CDK CLI detects the switch when no
`-c workspacesNative` and no record for the prefix is given ([deployment.md](deployment.md#workspacesnative)):

- an existing deployment, whose VocCoreStack is there and whose SSM record `/[<prefix>-]voc/projects/workspaces-native`
  is absent, stays off and keeps working in its own scope, as before; the synth says so in one info line on
  VocCoreStack. It turns on only through [the migration into `default`](#the-migration-into-default-3h-m0-to-m4),
  whose cut-over deploys `-c workspacesNative=true` and so writes the record;
- a deployment whose record says `true` stays on;
- a new deployment (no VocCoreStack yet) is born on workspaces.

The detection reads SSM and CloudFormation (`DescribeStacks` on VocCoreStack) with the app's own credentials, so they
need `ssm:GetParameter` and `cloudformation:DescribeStacks`; a read it cannot trust stops the synth rather than guess.
A run the CDK CLI does not make (the unit tests, `npx ts-node bin/…`, `cdk deploy --app cdk.out` of such an assembly)
reads nothing and builds the switch off, and so does a CLI run with no credentials, which says so.
`-c workspacesNative=false` over a record saying `true` still stops the synth.

The [migration into `default`](#the-migration-into-default-3h-m0-to-m4) does not redo the steps below.

- **The gsi4/gsi5 re-key.** `gsi4-by-feedback-id` and `gsi5-by-channel` are keyed on `gsi4pk` and `gsi5pk`, not on
  `feedback_id` and `source_channel`. DynamoDB allows one index change per table update and items stored before carry
  neither key, so an older deployment re-keys in steps, one deploy each: remove gsi4; add gsi4 on `gsi4pk`; remove
  gsi5; add gsi5 on `gsi5pk` (pinning `lib/stacks/core-stack.ts` to each intermediate shape). Then it backfills every
  `FEEDBACK#` item with `gsi4pk = FEEDBACK#{feedback_id}` and, where `source_channel` is not empty,
  `gsi5pk = CHANNEL#{source_channel}` (a paged Scan and conditional updates; no script ships for it). Until the
  backfill ends, reads by id
  (`GET /feedback/{id}`, the edits, the Data Explorer, the assistant) and by channel miss the items not yet updated.
- **The review-date index (8.00.00).** `gsi6-by-review-date` (keys `gsi6pk` / `gsi6sk`, keys only) is one more index
  of voc-feedback, so an older deployment adds it in a deploy of its own, after the four above (pinning
  `lib/stacks/core-stack.ts` without it until then); this release's other new indexes are on other tables
  (voc-aggregates' `gsi2-by-workspace-counter`, voc-workspaces' `gsi1-listing-by-id`) and may go in the same deploy.
  Then run `scripts/retention/backfill_review_dates.py` (a dry run, then `--apply`), which keys the stored items and
  marks each scope; until a scope is marked its review-date windows walk the processing days, as before
  ([data-lake-structure.md](data-lake-structure.md#feedback-table-indexes)). The migration into `default` keys any copy
  the backfill had not reached and prefixes the others (`migrate_copy.py` `_filled_indexes`); default reads them once
  the deployment's mark says `all_scopes` (a full run before the migration) or the backfill has run for default.
- **Credentials (decision 19).** Credentials live in SSM (`/voc/ws/{ws}/credentials/{plugin}`), config lists in
  voc-aggregates (`WS#{ws}#PLUGIN_CONFIG`). Nothing reads the older per-workspace Secrets Manager secrets
  `voc/ws/{ws}/credentials`, and they are not migrated: save each workspace's credentials, app connectors and
  scrapers again in it, then delete the `voc/ws/*` secrets by hand (about $0.40 a month each until deleted).
- **Plans' registry.** Since 8.00.00 voc-retention lists any plan missing from its workspace's registry on its own
  and writes the mark (`plans_store.BACKFILL_MARK`; `lambda/jobs/retention/layout_backfills.py`, within a day or two
  of the upgrade, [deployment.md](deployment.md)); until then a workspace's export and hard delete refuse by name
  (`PlansBackfillPending`). `.venv/bin/python scripts/workspaces/plans_registry_backfill.py --agents-table
  <voc-agents> [--region R]` (a dry run, then `--apply`) stays as a manual fallback. A deployment born on workspaces
  skips this step: it holds no plan from before the registry, and VocCoreStack's creation writes the mark
  (`lambda/custom_resources/born_mark.py`, `PlansBackfillSeed`; only while the stack is being created on a
  voc-agents no older than it, never over a mark already there).
- **Retention windows.** A deployment not born on workspaces runs `scripts/retention/move_windows.py` before its
  retention run and ingestion read the platform row ([the windows](#the-retention-windows-platform-home)).

## Model

- **Workspace id**: `ws_<ulid>`, plus a unique, immutable `slug` for URLs.
- **DynamoDB**: every partition key inside a workspace is prefixed `WS#{ws}#…` (`WS#{ws}#SOURCE#webscraper`), and so
  is every GSI partition key (`WS#{ws}#DATE#2026-01-15`). No GSI is queried without the prefix.
- **S3**: `ws/{ws}/raw/{source}/{yyyy}/{mm}/{dd}/…`, `ws/{ws}/avatars/…`, `ws/{ws}/exports/…`, and so on for every
  prefix in [Data Lake Structure](data-lake-structure.md). The raw tier stays write-once (`If-None-Match`) and never
  expires under each workspace's prefix.
- **KMS**: the one customer-managed key (tenet 7); where the platform encrypts data itself it passes `workspace_id`
  as encryption context.

### Control plane

The `voc-workspaces` table is in `VocCoreStack`; its Lambdas are in `VocApiStack` (five stacks at most,
[Deployment Guide](deployment.md#cdk-stacks)).

| PK | SK | Holds |
|---|---|---|
| `WS#{ws}` | `META` | name, slug, status (`active`, `deleting`; `migrating` for default while the migration copies), created_by, created_at (a row written before 8.00.00 may still hold `secret_status`, read and answered by nothing), a trial's `trial` map ([Trial workspaces](#trial-workspaces)) |
| `WS#{ws}` | `MEMBER#{sub}` | role (`admin`, `editor`, `viewer`), invited_by, joined_at; the email and name Cognito had at the add (removed by an erasure by email); an optional `playbook` ([playbooks.md](playbooks.md)) |
| `USER#{sub}` | `WS#{ws}` | the inverse row behind "my workspaces" (name, slug, role), written in the same transaction as `MEMBER#` |
| `WS#{ws}` | `INVITE#{id}` | reserved, not written (an add is immediate): email, role, invited_by, expires_at, `ttl` |
| `WS#{ws}` | `NOTICE#{sub}` | the member notice's daily guard (`lambda/shared/member_notice.py`, `-c emailFrom` only): `sent_at`, `ttl` a day on, no address or name; with `INVITE#` the only row allowed `ttl` (`lambda/shared/test/test_platform_workspaces.py`); it outlives a deleted user's memberships until its `ttl` plus DynamoDB's TTL lag |
| `SLUG#{slug}` | `META` | slug → `workspace_id`, created_at; unique by a conditional put |
| `WORKSPACES` | `{name, case-folded}#{ws}` | the platform console's listing (workspace_id, name, slug, status, created_at, `renamed_at`): one partition, a paged Query, never a Scan; (8.00.00 W7b) its index `gsi1-listing-by-id` (`pk` + `workspace_id`, keys and `created_at`) pages it by id for voc-retention's walk of every workspace, which a rename never moves a workspace across (`lambda/jobs/retention/workspaces.py`) |
| `PLUGIN#{plugin_id}` | `WS#{ws}` | a plugin the workspace enabled (enabled_by, enabled_at); its scheduled ingestor fans out over this partition; deleted on disable |
| `AUDIT#WS#{ws}` | `{iso}#{random}` | creation, membership changes, platform-admin entries, export and delete, share grants, and (8.00.00) a `write` row per accepted write of an API in the workspace (every API since G139; a room vote's, the ballots API's own) (`lambda/shared/write_audit.py`: the route, the ids, the actor and the release; no content; [data-lake-structure.md](data-lake-structure.md#write-audit)); the audit-row guard (`voc-datalake/lib/utils/audit-row-guard.ts`) lets no role change or remove one |

`POST /platform/workspaces` (`lambda/shared/platform_workspaces.py`) writes the `SLUG#`, `META`, `MEMBER#`, `USER#`,
`WORKSPACES` and `AUDIT#WS#` rows in one transaction of conditional puts: a taken slug (409) writes nothing.

- **Platform admins** are the Cognito group `platform-admins`; the bootstrapped first admin is one
  ([README](../README.md#-initial-login)). Only they create workspaces and see the platform console.
- `PUT /users/{username}/platform-admin` (`{"platform_admin": true|false}`) grants or revokes it: platform admins only,
  to an administrator only, audited in `AUDIT#platform-admins`; the web app shows it in the person's editor
  (Administration → Privacy & access → Users).
- In the users API, demoting a user also revokes it; demoting, disabling, enabling, deleting or resetting a platform
  admin is for platform admins only (403); nothing may leave the deployment without an enabled platform admin (409).
  A demotion, a disable, a delete and a revoke hold one lease around these checks and their change (8.00.00,
  `lambda/shared/leases.py`, voc-aggregates `LEASE#admin_membership`), so two concurrent requests can no longer both
  pass them: the second answers 409 and changes nothing.
- **The live check** (`lambda/shared/platform_admin.py`: the token's group, the live Cognito membership, an enabled
  account) serves the users API, the `/platform` routes and a platform admin's entry, which runs it on each fill of
  the 30 s membership cache that would elevate the caller. A revoke or disable ends a cached entry within 30 s; a
  failed check enters with the member's own role, or the 404.
- The deployment's `admins` group grants nothing inside a workspace: a role there comes only from `MEMBER#`.

## Request flow

1. The web app calls `GET /me/workspaces`; with one workspace the picker is skipped. The picker and a no-workspace
   not-found page offer Create a workspace to whoever sees the platform console
   (`frontend/src/pages/Settings/CreateWorkspaceForm.tsx`); a page the person cannot open names who can add them. On a
   deployment born on workspaces nothing opens outside a workspace (`workspaces_required`; a `409 workspace_required`
   sends the app there): a platform admin gets "Create your first workspace", anyone else "You don't belong to a
   workspace yet". Otherwise a person with no workspace gets the app in the deployment's scope.
2. The URL holds the workspace (`/workspace/{slug}/…`) and every API call sends `X-Workspace-Id` (to a trusted origin
   only). A call for the deployment's row passes the request scope `'deployment'`.
3. `lambda/shared/workspace.py` `resolve_workspace` (behind `lambda/shared/request_workspace.py` in the domain APIs)
   puts `{ws, role}` on the request. A malformed id, a missing or `deleting` workspace and a non-member all get the
   same **404**. Reads use the warm `MembershipCache` (`MEMBERSHIP_TTL_SECONDS`, 30 s); writes read the table. A
   platform admin passes as admin after the live check, with an `AUDIT#WS#{ws}` entry row. The stream and plan-step
   Lambdas have a TypeScript twin.
4. Data access goes through `lambda/shared/ws_repo.py`: a verified `WorkspaceScope`, key builders over
   `ws_key(ws, …)`, `s3_key(scope, …)` and `ws_table(scope, table)`. `lambda/shared/test/test_ws_raw_access.py`
   counts every raw table or bucket call and unscoped key outside it, per module and kind, against an exact
   allowlist: the counts only shrink (a new raw access is built on the layer instead), and a removed one lowers its
   entry.
5. Gates: `require_workspace_admin` (`workspace.py`), `require_settings_admin`, `require_workspace_writer`
   (`request_workspace.py`). `lambda/api/test/test_route_admin_gates.py` classifies every route, and
   `lambda/api/test/test_cross_workspace_routes.py` puts each in one table (workspace-scoped, by design, behind the
   projects switch).

Asynchronous paths carry the workspace explicitly, never inferred from the caller: SQS messages, Step Functions
inputs, async payloads, Stream records (from the key prefix), memory extraction, agent runs, plan steps, assist jobs.
`ws_repo.message_scope` drops a message whose workspace is not a workspace id; every writer of a workspace's data
checks `ws_repo.workspace_is_active` before it writes.

- **The assistant** calls the domain Lambdas as the person (`lambda/stream/src/assistant/tools/internal-api.ts`) with
  their `X-Workspace-Id` as a header, never a claim. `search_feedback` and `get_source_run` read tables directly:
  a workspace's partitions (`lambda/stream/src/lib/workspace-keys.ts`, held to shared/'s builders by
  `schemas/stream-read-keys-cases.json`) only for a verified member (`assistant/tools/read-scope.ts`). Its admin-only
  packs (`settings`, `participants`) and tools follow the admin where the request acts (8.00.00): inside a workspace
  the person's own `admin` role there, read with the membership at the run's start
  (`assistant/session/workspace-member.ts` `resolveRunMember`), never the deployment's `admins` group; outside one,
  that group. The user directory's tools (`list_users`, `create_user`, `create_users`, `update_user`) stay the
  `admins` group's in every scope, as `/users` is, and `set_user_access` needs both (`assistant/contract.ts`
  `holdsAdminFor`; the approval card holds Approve by the same rule). A platform admin's entry makes no one an admin
  here: they use the pages. Plans keep the deployment's rule, as `POST /agents/plans` validates them.
- **Conversations** are at `WS#{ws}#USER#{sub}` inside a workspace, `USER#{sub}` outside (`CONV#{id}`,
  `RUNCANCEL#{id}`; `lambda/shared/conversations.py` `conversation_partition` and the stream's
  `assistant/session/record.ts` `callerPartition`, in lockstep). The chat routes (`elevate=False`) and the stream
  (`assistant/session/workspace-member.ts`, fresh per run) check the membership first; a service subject is refused.
  A non-member platform admin gets answers but nothing is kept; their Stop writes the run's marker in their own
  partition outside any workspace, `USER#{sub}` / `RUNCANCEL#{ws}#{id}` (`chat_handler.py` `entered_cancel_key`, the
  stream's `record.ts` `enteredCancelKey`, which the run polls), so nothing of theirs is written inside the workspace.
  `WS#{ws}#CONVERSANTS` / `{sub}` (`first_at`) lists every owner, put if absent first and never removed (`ws_repo.py`
  `conversants_pk`, `conversations.py` `record_conversant`, `record.ts` `conversantKey`; lockstep in
  `voc-datalake/schemas/conversation-keys-cases.json`). Older conversations show read-only as "Conversations from
  before workspaces". A deleted conversation's or product document's `AUDIT#delete` row (in the deployment's
  partition, naming the workspace) is copied into the workspace's own `AUDIT#WS#{ws}` since 8.00.00
  (`lambda/shared/delete_audit.py` `workspace_twin`), which its export carries and its hard delete keeps.
- **Memory** (`lambda/shared/memory_store.py`): `WS#{ws}#MEM#company`, `WS#{ws}#MEM#user#{sub}`,
  `WS#{ws}#MEMSTATUS#…` in `gsi1pk`, `WS#{ws}#MEMEVT#…`, `WS#{ws}#MEMCURSOR`, `WS#{ws}#MEMIMPORT`. The `/memory` routes
  resolve the workspace (`lambda/api/memory_handler.py`): its admins curate, a viewer reads only, imports go under
  `ws/{ws}/memory-imports/`. The extractor writes only while the workspace is active (`workspace.py` `is_active`) and
  the owner still writes there (`stored_role`). Retention sweeps each active workspace. An engineering flow's memory
  step in a workspace's run recalls that workspace's own company memory through `POST /memory/retrieve` with its
  `X-Workspace-Id`, acting for the run's starter's membership there (8.00.00, `lambda/engineering/runtime/company_memory.py`),
  and a memory write of scope `person` puts its note in that workspace's `WS#{ws}#MEM#user#{sub}` of the starter alone,
  through `POST /memory` with the same header, only where the starter writes (an editor or an admin;
  `lambda/shared/memory_run_notes.py`). A memory write of scope `repo` saves into the engineering agents' repository
  memory of the run's workspace, `WS#{ws}#AMEM#REPO#{connection}` in `voc-engineering` (the owner's decision of
  2026-12-26, `lambda/engineering/runtime/repo_memory.py`): one workspace's runs never write or recall another's.
- **Company context** (`lambda/shared/company_context.py` `company_context_key`, `my_context_key`:
  `WS#{ws}#SETTINGS#company_context`, `WS#{ws}#USERCTX#{sub}`, and `WS#{ws}#SETTINGS#design_system`) takes the
  workspace keyword-only, from the projects seam.
- **Plan steps** keep the approval's `X-Workspace-Id` and send it on each step
  ([Assistant plan mode](assistant-plan-mode.md#identity-and-permissions)).
- **MCP**: a token (`POST /connect/tokens`) or OAuth grant (`POST /connect/oauth/consent`) made inside a workspace is
  checked with the person's own membership (`lambda/shared/mcp_workspace_pin.py`; a non-member platform admin gets
  403) and pins it (`lambda/shared/mcp_global_tokens.py` `token_workspace`); each delegated call sends it from the row
  (`lambda/shared/mcp_delegate.py` `build_proxy_event`). A credential acts for its person (`workspace.py`
  `member_subject`), at most as an `editor`, never as a platform admin; removing the person stops it there.
- **Logs**: the `GET /logs/*` trail routes read `WS#{ws}#LOGS#{kind}#{source}` (`lambda/shared/processing_logs.py`
  `log_partition`) and `WS#{ws}#SCRAPER_RUN#{id}`, for every member. `DELETE /logs/validation/{source}` is its
  admins', audited first in `AUDIT#WS#{ws}` (`validation_logs_cleared`); without a workspace in `AUDIT#delete`
  (`validation_logs`, `lambda/shared/delete_audit.py` `record_delete_first`). Alerts and system diagnostics stay the
  deployment's and leave out every line naming a workspace (`lambda/shared/system_log_scope.py`); since 8.00.00
  every line about a workspace's work names that workspace: each scope's pass of a scheduled fan-out, the public
  form, room vote and review routes, an accepted webhook delivery, the MCP handler (its credential's workspace) and
  the stream Lambdas (`lambda/stream/src/lib/log-tags.ts`). The workspace's
  admins read its trail on its Workspace settings page (8.00.00: Administration's Logs views without the deployment's
  system errors and alerts), whether or not they are in the deployment's `admins`.

## Roles

| Role | Can |
|---|---|
| Viewer | Read the workspace's feedback, dashboards, projects (those shared with them) and documents, and comment on documents (thread, reply, resolve, reopen, delete their own thread) |
| Editor | Everything a viewer can, plus write: projects, documents, personas, the imports a non-admin may run |
| Admin | Everything an editor can, plus the Administration tabs, members and invites, agents and workflows (`lambda/shared/agents_gate.py`), the participants: people, lists and asks (`lambda/shared/participants_access.py`), the boards' settings and a request's Promote, export and delete of the workspace |
| Platform admin | Create workspaces, see the platform console, enter any workspace as an admin (audited: a non-member's entry when made; a member's only on a request that needs more than their role) |

A platform admin who is a viewer or editor acts as that member until an access needs more: `is_workspace_admin`,
`can_edit`, a project only the admin bypass opens (`lambda/shared/project_access.py` `ProjectAccess.allows`,
`admin_bypass`, `membership_edits`), or a read that shows more than their role. The `platform_admin_entry` row is then
written at most once per 30 s fill; one that cannot be written refuses the access. The projects, agents and plans,
chat and library APIs never elevate (`elevate=False`); the boards and participants routes do (8.00.00), so an entered
platform admin acts there as the workspace's admin. What a view shows (`ProjectAccess.to_dict`, `shows_admin_bypass`)
is not an access. Roles are read only through these helpers (`lambda/shared/test/test_workspace_elevation.py`).
Every member reads the member list; only admins add, change roles or remove others; any member may leave.

## Invites

`POST`, `PUT` and `DELETE /me/workspaces/current/members[/{sub}]` (`lambda/shared/workspace_members.py`).

- Workspace admins and platform admins add members with any role; editors and viewers get 403.
- **An existing account** is a member at once (`account: 'existing'`). With `-c emailFrom` it then gets one notice
  (`lambda/shared/member_notice.py` via `lambda/shared/outbound_mail.py`) at the address Cognito holds: subject
  `VoC Analytics - You were added to "<workspace>"`, the role, the link `https://<frontend>/workspace/<slug>/`; a
  name that reads as a link or address is shown as the slug; no inviter or other member named. At most one per
  workspace and account a day (`NOTICE#{sub}`, put before the send). Best effort, after the membership; logged by
  workspace id and outcome only, counted as `WorkspaceMemberNotices` by `Outcome`; the answer says `notified`.
- **A new email** gets a Cognito account (`AdminCreateUser`, temporary password) and the membership
  (`account: 'created'`, `notified: false`) only from a caller in the deployment's `admins` (a platform admin is);
  other workspace admins get 403. By design: the user pool is the deployment's, one account for every workspace a
  person joins. The account joins no deployment group. An `account_created` audit row (actor and the
  email's sha256) is written first; if the membership then fails, the account stays and a new add finds it.
- No `INVITE#` row is written. Removing or demoting the last admin is refused (409), the admin themselves included.
- Other warm containers serve a cached role to reads for up to 30 s. The members writes read the caller's role from
  the table and check the acting admin is still admin at commit (403 otherwise).
- Accepted trade-off (decision 4): adding by email tells an admin whether the email has an account here.
- **Deleting a user** (`DELETE /users/{username}`) refuses first (the users API's rules, then 409 naming a workspace
  where they are the last member admin), writes a platform admin's revoke row, then per workspace a `member_removed`
  row (`via: user_deleted`) and one transaction of the `MEMBER#` and `USER#` deletes, and only then calls
  `AdminDeleteUser`; a fault part-way is finished by asking again. A platform admin may delete a last admin
  (`left_without_admin`), then enters and adds one.
- A disabled member admin still counts for the last-admin check (the table, not Cognito). A user deleted before deletes
  removed memberships (before 6.11.00, or in the Cognito console) kept their rows:
  `scripts/workspaces/orphan_members.py --table <voc-workspaces> --user-pool-id <pool> [--apply]` lists every member
  sub with no account in the pool and, with `--apply`, removes each one's memberships through the same writer
  (`member_removed`, `via: user_deleted`, actor `script:orphan-members`); it stops with nothing written when no member
  has an account there (the wrong pool).
- **Erasure** (D5): an erasure by email without a source removes `email` and `name` from every matching `MEMBER#` row
  (case-insensitive), keeping the row, after a tombstone `AUDIT#tombstone#workspace_members` / `{ws}#{sub}#{job}`
  (counted `member_rows_deidentified`); a paged Scan of `voc-workspaces`, once per job.
- **History** (D2): every add, role change and removal first writes its `AUDIT#WS#{ws}` row (target, roles before and
  after, actor, time).

## Public and non-user entry points

| Entry | How it finds the workspace |
|---|---|
| Feedback form `/feedback-forms/{id}/config\|submit\|iframe` | a globally unique form id; `FORM#{id}` / `META` in voc-workspaces (`lambda/shared/workspace_routing.py`) |
| Voting sessions | `VOTE#{id}` in voc-aggregates, with the session's `ttl` |
| Webhooks | `/webhooks/{plugin}/{ws}` and the workspace's webhook secret; taken only while it enabled the plugin (else 401) |
| Public board page `/board/{ws slug}/{board slug}` (board-pool visitors) | `X-Board-Workspace: {ws slug}` and the `SLUG#` guard, active only; visitors file, +1 and edit their own requests, any other write is a 400 |
| Email inbox (SES) | `{slug}@<inbound domain>`, routed by the intake worker ([below](#email-intake-per-workspace)) |
| MCP `/mcp/global` | the token or grant row pins one workspace |
| Scheduled ingestion | one tick per plugin fans out over its `PLUGIN#{plugin_id}` partition |

## Per-workspace configuration

- A workspace kind lives at `WS#{ws}#SETTINGS#<kind>` (`lambda/shared/workspace_settings.py` and each kind's owner);
  a deployment kind keeps `SETTINGS#<kind>`. No `X-Workspace-Id` means the deployment's row and its `admins`. Nothing
  is copied into a new workspace.
- **Plugins.** `cdk.context.json` is the ceiling (`ENABLED_SOURCES`). `GET /me/workspaces/current/plugins` lists it
  with each plugin's state (any member); `PUT …/plugins/{plugin_id}` `{enabled}` is for its admins (404 for a plugin
  not offered): an audit row (`plugin_enabled`, `plugin_disabled`), then one transaction putting or deleting
  `PLUGIN#{plugin_id}` / `WS#{ws}` that checks the workspace `active` and the admin still admin (409, 403). Run now
  and a scraper's run need it enabled (`require_plugin_enabled`: 409). The S3 import is deployment-only
  (`DEPLOYMENT_ONLY_PLUGINS`): no workspace enables it and no `PLUGIN#` row says it is on; it is on in every workspace
  that is active and not a paused trial while the deployment enables it (`plugin_is_enabled`, 8.00.00: the
  deployment's `ENABLED_SOURCES` and the workspace `META`'s `status` and `trial`). Its own API serves a workspace's
  files under `ws/{ws}/` of the import bucket, a folder, an upload link or a reprocess only while it is on (409
  otherwise). A file that lands while it is off (an upload link issued before a trial paused) is never read: the
  ingestor runs the same check once per run (`plugin_enabled_in`, its role a GetItem of the `META`'s keys, status and
  trial alone), writes the file's history row ("skipped: plugin paused", status `failed`) and leaves the file where it
  is; a reprocess reads it once the trial is extended or converted.
- **Model picker** per workspace (8.00.00, `lambda/shared/model_picks.py`): with `X-Workspace-Id`, `GET`/`PUT /settings/model`
  read and write `WS#{ws}#SETTINGS#model`; any member reads, its admins pick (`require_settings_admin`), test a model
  and read the quotas; a surface on Automatic runs the deployment's default (its pick for all surfaces from before the
  split, else the pin made at deploy), never the deployment's per-surface picks. The allowlist and the model check
  (`/settings/model/check`, the AWS account's) stay deployment-wide, the check's Check again the deployment's `admins`'.
  The workspace's admins find the picker on Workspace settings.
- **Brand** (name, products, the AI's tone) per workspace; logo and colours stay global. Workspace admins edit it on
  `/workspace/{slug}/workspace-settings`; the deployment's at `/admin/workspaces/deployment-brand`
  (`frontend/src/api/brandApi.ts`, the `'deployment'` scope). A workspace's participant emails and a Promote use the
  workspace's brand name (`lambda/shared/engagement_config.py` `brand_name(workspace=…)`, 8.00.00), and so does its
  feedback: a run, a delivery and a stored item in the workspace carry its own brand, never the deployment's, and the
  item's key names its source alone, `WS#{ws}#SOURCE#{source_platform}` (8.00.00, G22;
  [the feedback key](data-lake-structure.md#the-feedback-key-and-its-re-key-80000)).
- **Resolved problems**: any member reads (only problems under categories they may see); an editor or admin marks.
- **Radar**: every `/radar` route resolves the workspace (`lambda/api/radar_handler.py`, `lambda/shared/radar_keys.py`:
  `WS#{ws}#SETTINGS#radar`, `WS#{ws}#RADAR#{brand}#…`, `WS#{ws}#RELEASE#{brand}`, `WS#{ws}#RADARSCAN`); the Exa key
  routes answer 409 there. The tick starts one scan per active workspace (`shared/workspace_listing.py`; a fault
  counts `RadarScanFanOutFailures`). `WS#{ws}#RADAR_OWNED` lists each partition its Radar writes, for the hard delete.
- **Projects**: [the project plan](#the-project-plan-phase-3).
- **Deployment kinds' writes** (`PUT /settings/appearance`, the three alert writes) need `require_admin`,
  `require_platform_admin` and the live check (`lambda/shared/platform_admin_gate.py`); add the people who manage the
  theme and alerts to `platform-admins`.

Every settings row and its scope (`voc-datalake/lambda/shared/test/test_settings_scopes.py` holds this table to
the code).

| Kind (`SETTINGS#…`) | Scope | Why |
|---|---|---|
| `brand`, `company_context`, `design_system` | workspace | the brand the AI writes for, the team's vision and objectives, its design tokens (decision 6) |
| `categories`, `dimensions`, `sources` | workspace | the team's taxonomy and source profiles (`lambda/shared/workspace_config.py`); no retention window on a workspace profile |
| `resolved_problems` | workspace | the problems a team marked resolved |
| `app_feedback` | workspace | where a team's in-app micro-feedback goes ([micro-feedback.md](micro-feedback.md)) |
| `adoption` | workspace | the leadership view's time-saved baselines ([leadership-view.md](leadership-view.md)) |
| `email_intake` | workspace | the team's inbox caps (its address is `{slug}@`) |
| `fallback_owner` | workspace | the member an agent's new project falls back to |
| `radar` (voc-radar: config, brands, version) | workspace | decision 13 (`lambda/shared/radar_keys.py`) |
| `model` | workspace, over a deployment default | the team's model picks; the pin made at deploy is `model_default` |
| `participants` (voc-participants, pk `SETTINGS`: engagement, board audience) | workspace | the team's engagement settings |
| `appearance` | deployment | one logo and colour scheme (decision 7): a platform admin's setting |
| `model_default` | deployment | the model pinned at deploy (`-c defaultModelId`, `lambda/custom_resources/model_pin.py`), below every pick; an older deployment's pin in `model`'s `model_id` outranks it |
| `model_quotas`, `image_model_quota` | deployment | the AWS account's Bedrock quotas, cached (decision 10) |
| `model_check` | deployment | which models the AWS account can call (`lambda/shared/model_check.py`) |
| `alerts` | deployment | alarms on the deployment's own Lambdas and their recipients |
| `engineering` (voc-agents, `SETTINGS#engineering`) | workspace | the engineering agents' hard cap per flow's monthly budget (`lambda/engineering/settings.py`; the agents are on unless `-c engineeringAgents=false`); a workspace's `WS#{ws}#SETTINGS#engineering` / `HARD_CAP` behind the projects seam (`lambda/shared/engineering_settings_rows.py`); since 8.00.00 a workspace's agents, runs, connections, skills and knowledge are its own (`WS#{ws}#…`, `CONNECTIONS#{ws}`, `ws/{ws}/`), and so are its credentials and Kiro key (`…/ws/{ws}/…` parameters, its key's state in `WS#{ws}#SETTINGS#engineering`, see "Engineering credentials per workspace") and its hard cap, roles' models (`ROLE_MODELS`) and judgement seats' Fable switch (`JUDGEMENT_FABLE`), the rows a run in the workspace and its routes read (`scope_settings`), a workspace that set none on the code's defaults, never the deployment's; M2's `engineering-settings` step copies the deployment's three rows into default's partition (family `engineering_settings`), and its `engineering-audit` step their `LOG#` history into default's `WS#{d}#AUDIT#engineering#settings#engineering` (the originals kept) |
| `engineering_setup` (voc-agents, `SETTINGS#engineering_setup`) | workspace | the engineering setup guide's progress (`lambda/shared/agents_engineering_setup_routes.py`); a workspace's `WS#{ws}#SETTINGS#engineering_setup` / `config` behind the projects seam; since stream A4 M2's `engineering-settings` step copies the deployment's `config` into default's partition (registered first as `ENGINEERING#engineering_setup`), and its `engineering-audit` step the guide's `LOG#` history into default's `WS#{d}#AUDIT#engineering#settings#engineering_setup` |

### Category access per workspace

`WS#{ws}#CATEGORY_ACCESS` / `USER#{sub}` in voc-aggregates (`shared/category_access.py` `access_key`), through
`GET`/`PUT /users/{username}/category-access` with `X-Workspace-Id`: that workspace's admins acting as themselves
(`require_settings_admin`), for its members only (else 404), checked against its own categories and profiles.

- The gate (`shared/category_gate.py` `read_access_row`) and the memory extractor read the workspace's row only. No
  row means every category, so a person restricted on the deployment is unrestricted in a workspace until its admins
  restrict them; A's row never applies in B. The migration copies the deployment's rows into default.
- Who sees every category inside a workspace is its admin role, never the deployment's `admins` group (8.00.00,
  tenet 6): every reader takes the request's resolved membership (`category_gate.scope_in` / `scope_for_event`, one
  rule for the metrics, the feedback edits, the forms' results and responses, the settings reads, memory, Radar,
  agents, the project routes the assistant calls), and the brief's worker the member row's role. A deployment admin
  who is a viewer or editor of A is held to A's row there.
- A user's delete or a member's removal keeps the rows (D2; a sub, no email or name). The hard delete sweeps them
  (`category_access`); the export does not carry them.
- The web app sets it on the workspace's Members page (by sub); Administration → Users stays on the deployment's
  rows. The assistant's user-access tools (`get_user_access`, `set_user_access`, 8.00.00) act in the caller's
  workspace (its `X-Workspace-Id`, the stream's read and the approval card's write alike), for its admins (and
  `set_user_access` only for one also in the deployment's `admins` group: its precheck reads the user directory);
  outside one, on the deployment's rows.

### Email intake per workspace

Behind the projects seam (`workspacesNative` on; [email-intake.md](email-intake.md)).

- **Settings**: caps `WS#{ws}#SETTINGS#email_intake`, counters `WS#{ws}#EMAIL_INTAKE#stats`, one address
  `{slug}@<domain>`. Turning it on claims `EMAIL_INBOX#{slug}` / `META` in voc-aggregates (never a slug another
  workspace holds, one of the deployment's aliases, a `RESERVED_LOCAL_PARTS` name, or with the inbox not deployed),
  before the row says on; a save that leaves it off releases the claim. The hard delete keeps the claim.
- **Routing**: by the envelope recipients (`receipt.recipients`), never the visible To/Cc alone. A claimed local part
  is the workspace's only while it is active and its row reads on (`shared/workspace_routing.py` `route_inbox`), at
  most five workspaces an email, each with its own dedupe rows (`WS#{ws}#email_intake#…`, listed in
  `WS#{ws}#WATERMARK_KEYS`, a sender's counter row in `WS#{ws}#EMAIL_SENDER_KEYS` since 8.00.00), caps, profile and raw copy (`ws/{ws}/raw/email_intake/`). Aliases and unclaimed local
  parts are the deployment's; an address off or a workspace not active decides nothing. A message with no envelope
  whose headers name a workspace inbox waits in `inbound/`, else ends in the alarmed intake DLQ.
- **After the cut-over** (a mark naming default, no freeze row) aliases and unclaimed parts are default's; turning
  default's own address off stops only `default@<domain>`. A mark that routes nowhere, a failed read or a worker
  without `WORKSPACES_TABLE` sends the email to the intake DLQ ([the cut-over mark](#the-cut-over-mark)).

### The configuration cut-over (7.08.00)

Categories, dimensions and source profiles are each workspace's. Every read and write goes through
`lambda/shared/workspace_config.py` (`get_config_item`, `put_config_item`): `WS#{ws}#SETTINGS#{kind}` / `config`
through `ws_table`, else the deployment's `SETTINGS#{kind}`; caches hold one entry per workspace.

- **Writers**: `GET`/`PUT /settings/categories`, `/dimensions`, `/sources` resolve the workspace: members read, its
  admins write (`require_settings_admin`), owners and full profiles shown to admins only; a delegated caller never
  saves. A workspace profile sets no retention window, `retention_legal_basis`, Radar brand or `radar_domains` (400,
  `shared/source_profiles.py` `workspace_profiles_problem`). A save bumps the workspace's `config_version`
  (`WS#{ws}#METRIC#meta`); per-container caches catch up within 5 minutes.
- **Readers take the scope of what they handle**: the processor a message's workspace; the ingestors' policy and raw
  archive (`plugins/_shared/source_policy_gate.py`, `raw_archive.py`, `raw_original.py`), webhooks and forms the run's;
  the feedback routes the request's (`scope_for_event`, `scope_for_caller`). The raw-copy mode follows the platform's
  retention window for the source.
- **No fallback (TENETS.md D8)**: a workspace with no configuration reads none: built-in categories and dimensions,
  and the workspace default profile, which redacts personal data (`shared/source_profiles.py`
  `WORKSPACE_DEFAULT_PII`; each scope may store its own `default_pii`,
  [source-policies.md](source-policies.md#sources-without-a-profile)). The deployment's rows are never its fallback.
- **The web app** (`frontend/src/workspace/configScope.ts`): Administration's editors edit the deployment's rows
  (`'deployment'` scope), and inside a workspace say so (`frontend/src/workspace/WorkspaceConfigNotice.tsx`); the
  workspace's settings page edits its own, with its own reprocess and no retention, Radar or erasure fields. On a
  deployment born on workspaces (a workspace required, never moved: `frontend/src/workspace/bornOnWorkspaces.ts`,
  8.00.00) the deployment's rows classify and redact nothing, so Administration's three editors are replaced by a line
  and a link to the workspace's settings (`WorkspaceTaxonomyGate.tsx`); Source policies keeps the platform's retention
  windows and the erasure panels.
- The categories' generator (`POST /settings/categories/generate`, 8.00.00): with `X-Workspace-Id` its admins start
  the workspace's own assist job (`WS#{ws}#ASSIST#{sub}`, its model call counted to the workspace), polled at
  `GET /settings/jobs/{job_id}` inside it; the workspace's settings page offers it beside its categories, and
  Administration's editor starts the deployment's (`'deployment'` scope).

### The deployment's Data sources (7.50.00)

Administration → Sources → Source settings has a **Deployment** scope (`/admin/sources/plugins?scope=deployment`,
`frontend/src/pages/Settings/DataSourcesPage.tsx`), for platform admins only (`adminPaths.ts`; others lose `scope`).
Inside a workspace the switch **This workspace | Deployment** picks it; outside one the page is the deployment's.

- Its cards send no `X-Workspace-Id` (the `'deployment'` scope): credentials (`GET /integrations/status`,
  `GET`/`PUT /integrations/{source}/credentials`), schedules and pauses (`GET /sources/status`,
  `POST /sources/{source}/reset`), and the GitHub App sign-in (`GET /agents/engineering/github-apps`). The server's
  gate is the deployment's `admins` (`lambda/api/integrations_handler.py`). The schedule switch never sends a workspace.
- These sources feed the deployment's feedback, which the deployment's own engineering automations read; a
  workspace's engineering automations read its own feedback (8.00.00, D8)
  ([github-issues.md](github-issues.md#signing-in-with-a-github-app-74500)).
- **This workspace** names the workspace on every call but the schedule switch (its own credentials, pauses, Run now,
  [Credentials](#credentials)); its GitHub App sign-in lists the workspace's own Apps (8.00.00), and it holds the
  Advanced fold (Email inbox, Radar, Design-system tokens).

## Credentials

A workspace's credentials are SSM Parameter Store SecureStrings (decision 19): standard tier (no monthly fee, at most
4 KB), encrypted with the deployment's customer-managed key, one parameter per plugin namespace. A plugin's config list
is not a credential: it is a row of voc-aggregates. The prefix is `/voc/ws`, or `/<prefix>-voc/ws` with
`-c deploymentPrefix` (`WORKSPACE_PARAMETER_BASE_PATH` in `voc-datalake/lib/utils/workspace-secrets.ts`).

| Where | Holds |
|---|---|
| SSM `/voc/ws/{ws}/credentials/{plugin}` (`lambda/shared/workspace_ids.py`, `lambda/shared/workspace_credentials.py`) | The plugin's keys as one bare JSON object (`{"api_key": "…"}`): every `<plugin>_<key>` the shared secret holds for it except `configs`, its `webhook_secret` included; at most 4096 bytes |
| SSM `…/credentials/_design_tools`, `…/credentials/_radar_exa` | The design-tool tokens; the workspace's own Radar Exa key (its admins write it, audited; [radar.md](radar.md)) |
| voc-aggregates `WS#{ws}#PLUGIN_CONFIG` / `{plugin}` (`lambda/shared/plugin_configs.py`) | The plugin's `configs` list (JSON array text: scrapers, app connectors, review pages), `updated_at`, `updated_by`. Limits: a scraper 8 KiB, all scrapers 48 KiB, any list 64 KiB |
| voc-aggregates `WS#{ws}#PLUGIN_CONFIG#HISTORY` / `{plugin}#{superseded_at}#{random}` | Every list a save replaced, with `superseded_at`, `superseded_by_sub`; no `ttl`; exported as `plugin_config_history` |

- **Lists are rows** because no field of a list holds a secret and every member already reads them
  (`GET /scrapers`, `GET /integrations/{source}/apps`). A config that needs a credential keeps it in the parameter.
- **Writes.** The routes still see `<plugin>_<key>` keys (`lambda/shared/workspace_plugin_store.py` maps them) and
  write only what changed: first the row, in one transaction with its history row, conditioned on the list and
  `updated_at` the route read (a concurrent save gets 409 and writes nothing); then the parameter (`PutParameter`,
  SecureString, `Overwrite`, `Tier=Standard`). A value over its limit is a 400 before any write.
- **A run trusts no row.** web_reviews re-validates every target (`shared/web_review_targets.py` `validated_target`);
  the webscraper fetches through `shared/http_utils.py` `fetch_public_url`. App-review ids are checked again before
  they reach the store's fixed host (`plugins/_shared/app_reviews_config.py`: an iOS id is the numeric App Store id, an
  Android id a Java package name); an entry that fails is skipped and logged.
- **Nothing is made with a workspace.** A missing parameter or row reads as nothing saved: an empty list,
  `WorkspaceCredentialsNotSet` for a run (not counted by the breaker), a webhook delivery refused like a bad signature.
  Since 8.00.00 no `secret_status` is written on `META` or the listing row, and the platform routes answer none; a
  row written before keeps it, and nothing reads it.
- **Readers.** A run reads its parameter and config row fresh each run (`plugins/_shared/base_ingestor.py`). A delivery to
  `/webhooks/{plugin}/{ws}` reads the parameter of the workspace its `META` routes to, cached 60 s, at most 256 names
  (`plugins/_shared/base_webhook.py`). The integrations and scrapers APIs read and write the resolved workspace's. A
  deployment-wide run, delivery or request uses the deployment's shared secret (`SECRETS_ARN`). That path is kept only
  for a deployment not on workspaces yet (not migrated): a deployment born on workspaces refuses an ingestor run that
  names no workspace, before any read, and its tick skips the deployment's run (`workspaces_native`,
  `IngestorDeploymentNative`; `shared/workspaces_native.py`, 8.00.00), as a moved one does (`deployment_moved`).
- **IAM** (`lib/utils/workspace-secrets.ts`), each grant on one workspace id segment (`ws_` and 26 `?`): an ingestor role
  (one per plugin since 8.00.00) may `ssm:GetParameter` only its plugin's names (`lib/stacks/ingestion-roles.ts`), the webhook role its webhook plugins'
  (`lib/stacks/api-stack.ts`), the integrations and scrapers roles Get/Put on `…/credentials/*` and GetParametersByPath,
  no delete, and an explicit Deny on `…/credentials/_*` (the design-tool tokens, the Radar Exa key) and the key's use
  for those names (8.00.00); their status lists the path without decryption, then reads each plugin's own name. The
  workspaces API holds no SSM or Secrets Manager grant. IAM separates plugins but never workspaces: the code, which
  builds each name from the verified scope, is the boundary between workspaces. On a deployment on workspaces there is
  no deployment-wide plugin setting at all (8.00.00): the shared secret is retired (no role reads or writes it), and a
  plugin-settings request naming no workspace is a 409 `workspace_required`.
- **Limits** per account and region ([deployment.md](deployment.md#ssm-parameter-store-limits-a-workspaces-credentials)):
  GetParameter about 40 TPS, 10,000 standard parameters. Runs retry throttles up to 10 attempts (`get_ssm_run_client`);
  the APIs make 2 (`get_ssm_client`), so a credentials PUT ends within 26 s, under API Gateway's 29 s.
- **Cost:** none. The fixed-cost guard (`runtimeFixedCostFindings`) refuses `secretsmanager:CreateSecret`, `kms:CreateKey`.
- **Export and delete:** credentials are never exported. The hard delete lists the credentials path without decryption
  and deletes every parameter under it, and the config rows with the workspace's partitions (step 4 below).

## Cost per workspace

Each Bedrock call logs its tokens and the workspace it is counted to; a daily job rolls them up; the platform console
shows an estimate from list prices, never a bill. No `-c` flag.

- **The usage line (decision 9).** Every successful Converse or InvokeModel call on a client from
  `shared/model_config.py` `scope_bedrock_client` logs one INFO line `bedrock_usage` (`shared/usage_meter.py`, a
  botocore `after-call` hook): `workspace_id`, `model_id` as sent, `operation`, `service_tier`, `input_tokens`,
  `output_tokens`, `cache_read_tokens`, `cache_write_tokens` (`USAGE_FIELDS`). Never a prompt; logging never raises. The
  stream Lambda writes the same line (`lambda/stream/src/lib/usage-meter.ts`): one per streamed turn (`ConverseStream`)
  and per plain Converse (`meteredConverse`); a turn stopped before its last event is not counted.
- **Attribution.** A call counts to the workspace its context names, `DEPLOYMENT`, or `UNATTRIBUTED`. The setters are
  `resolve_workspace`, `request_workspace` (`DEPLOYMENT` when no workspace is named), `ws_repo.message_scope`,
  `design_references.attributed_event_scope`, `request_workspace.board_page_workspace` and
  `email_intake.intake._model_scope` (a workspace's email: the relevance gate and the attachment summaries); a plan
  step counts to its plan's workspace. Since 8.00.00 also each scope's pass of a scheduled fan-out, for that pass only
  (`usage_meter.attributed`, `None` the deployment's): the memory scanner's and memory retention's, the brief
  dispatch's, the agent heartbeat's, the trial expiry's and the plugin tick's; and the entry points that find their
  workspace from a stored row: a global MCP credential (`mcp_global_handler._attributed_to_token`), a public form's
  lookup row (`feedback_form_handler._public_form`), a room vote's routing row (`ballots_handler._routed_workspace`), a
  review link's (`document_review_routes._reviewer`) and an accepted webhook delivery (`base_webhook._enabled_delivery`).
  The manual import processor attributes a paste parse by the workspace its invoke names, whose
  own partition holds the job row (`ws_repo.message_scope`), and the product-doc extractor's usage line names an admitted upload's
  workspace. Every invocation starts `UNATTRIBUTED` (`measure_invocation_cost`). A thread pool's workers run in a copy
  of the caller's context (`shared/concurrency.py` `ordered_map`, or `contextvars.copy_context().run`), so a
  workspace's parallel persona, review and avatar calls read its picks and count to it; a bare pool would start each
  worker empty, and `lambda/shared/test/test_thread_pools_carry_context.py` refuses one unless it is named with why its
  workers read no workspace (the deployment's own account checks). A handler that resolves its workspace another way stays `UNATTRIBUTED` until it calls
  `usage_meter.attribute(scope)`. A test pins the call sites.
- **Prices** (`shared/model_prices.py`): one dated `PriceList` (`as_of`, `source_url`, `basis`), USD per million tokens
  by model id as sent and tier, read only from the AWS Price List API. Priced: every allowlisted model (global,
  standard tier: Haiku, Sonnet and Opus 5.5, read 2026-11-16; Opus 5, Opus 4.8, Sonnet 5, Sonnet 4.6 and Haiku 4.5,
  read 2026-12-26) and the engineering agents' Fable 5.2; since 8.00.00 the engineering caps' defaults
  (`lambda/engineering/runtime/caps.py` `DEFAULT_TOKEN_PRICES`) are built from this table, so they price every model it
  prices at the same figures (an id it does not price, there at the dearest figure of each part). Since 8.00.00 also, read 2026-12-26: the Stability image
  models per image (`image_prices`: Stable Image Core $0.04, Ultra $0.14, SD3.5 Large $0.08), Translate per character
  and Comprehend per unit of 100 characters, 3 at least per text (`service_prices`: $0.000015 and $0.0001, Comprehend's
  first tier, an upper bound past 10 million units a month; no free tier counted). Every `eu.…` id is `unpriced`:
  tokens counted, cost `null`, the day `complete: false`. To price a model,
  add the ids your deployment sends with their four prices, remove them from `unpriced`, set `as_of` and `basis`,
  redeploy.
- **Long context** (8.00.00, `long_context`): a model whose Price List rows include a long-context tier is priced by
  call. A call whose input (its input, cache read and cache write tokens) exceeds the tier's threshold costs the tier's
  figures, any other call the standard ones (`past_threshold`, the one rule; the engineering caps apply the same rule
  from the same table). Of the nine Claude models read on 2026-12-26 only Haiku 5.5 has such rows: input $0.50,
  output $2.50, cache read $0.05, cache write $0.625 per million, five times its standard figures. The Price List
  names no threshold (no attribute holds a context size, and the rows and usage types say only "Long Context"). AWS's
  documentation does: the Pricing section of the
  [Claude Haiku 5.5 model card](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-anthropic-claude-haiku-5-5.html)
  (read 2026-12-26) says prompts of 100,000 tokens or fewer are billed at the standard rates and prompts over 100,000
  tokens at the "Claude Haiku 5.5 - Long Context" row's, for input, output, and cache read and write. So a Haiku 5.5
  call of up to 100,000 input tokens is priced at its standard figures, and one over 100,000 at its long-context
  figures (`from_tokens` 100,000, the model card recorded in the price list's `basis`). The rollup reads each day twice: every call, then
  only the lines over their model's threshold (Logs Insights, line by line; a line without a cache count is judged on
  the counts it has). It prices that part at the tier's figures and the rest at the standard ones. If the two reads
  disagree, the day is not written. A tier whose threshold AWS names nowhere (none today) would price every call at
  its long-context figures, an upper bound.
- **The rollup.** `voc-cost-rollup` (`lambda/jobs/cost_rollup/`, `lib/stacks/cost-rollup-worker.ts`) runs at 02:15 UTC
  over yesterday and the day before: Logs Insights over the `voc-*` Lambda log groups (50 per query), `stats` by
  `workspace_id`, `model_id`, `service_tier`, then (while a long-context threshold is known: above) the same over the
  lines past it. A day is written only if every query completed under the 10,000-row cap;
  else the run fails after the other days. Rows, whole-item puts, no TTL, a rerun overwrites: `WS#{ws}#COST` /
  `YYYY-MM-DD`, `DEPLOYMENT#COST` (with `deleted_workspaces`) and `UNATTRIBUTED#COST`, each with `by_model`, `totals`,
  `estimated_usd`, `complete`, `unpriced_models`, `price_as_of`, `rolled_up_at`, `schema` 1. While the migration's
  freeze is set the run leaves the deployment's row (`deployment_left`).
- **Backfill.** A missed day is listed under `failed` in the run's `cost_rollup` log line. Rerun it, at most 29 days
  back (`MAX_DAYS_BACK`; logs keep 30 days):

  ```bash
  aws lambda invoke --invocation-type Event --function-name [<prefix>-]voc-cost-rollup-<account>-<region> \
    --cli-binary-format raw-in-base64-out --payload '{"days": ["2026-11-22", "2026-11-26"]}' /dev/null
  ```
- **The route.** `GET /platform/costs` (platform admins, live-checked): `?from=` `?to=` (UTC days, at most 92,
  `lambda/shared/platform_costs.py`; default this month), `?limit=` (1–25), `?cursor=`. The first page also carries
  `deployment` and `unattributed`. The answer says `estimate: true` and "Estimate from list prices, not a bill", with
  `price_as_of` and per entity `days` and `total`; a dollar figure is a decimal string, `null` while unpriced. Each read
  logs `platform_costs_read` with its range (never the caller's sub: who asked is in the API access log). The console page is Administration → Workspaces → Costs (`/admin/workspaces/costs`,
  `PlatformCostsSection.tsx`, mock `frontend/mock-costs.js`); a row reads "Incomplete" or "Unpriced", never $0.
- **Counted since 8.00.00:** each image (`shared/avatar.py`'s avatars, `shared/image_model_status.py`'s test: one call
  of the image model, no token), the product-document extractor's calls (its log group, which CloudFormation names
  after VocCoreStack, is read too: `SYSTEM_EXTRA_LOG_GROUPS`), and each Comprehend and Translate call (model id
  `aws.comprehend` / `aws.translate`, the API as its operation, what the service bills it by as its `input_tokens`:
  Translate's characters, Comprehend's units, `shared/usage_meter.py` `meter_service_client` and `billed_quantity`),
  each to the workspace it is made for, and each priced (above).
- **Not counted:** ingested reviews and browser sessions are not metered.
- **A workspace no longer active** (a delete's 21-minute fence, a cancelled delete) whose own row of a day is still
  there is counted in that row, never again in `deleted_workspaces` (8.00.00: one GetItem of the row; before, a day
  rolled up again during the fence was counted twice). Its days with no row of their own count to `deleted_workspaces`.
- **The freeze's days.** While M3's freeze is set the deployment's row is left and each day recorded
  (`DEPLOYMENT#COST` / `DAYS_LEFT`, `lambda/jobs/cost_rollup/days_left.py`); the first run after the freeze rolls
  them up beside its own, and keeps only those it could not write. A day more than 29 days back by then is dropped,
  logged and counted (`CostRollupDaysLost`): its lines are past the logs' retention.
- **One cap a person.** The Product tab's per-person daily caps (link reads, file reads, extracts) are counted
  deployment-wide since 8.00.00 (`shared/product_sources.py` `person_counter_key`), so a person in N workspaces has
  each cap once; a project's caps stay its workspace's.

### A daily token cap per workspace

Optional (8.00.00, decision 10): `-c workspaceDailyTokens=<n>` caps the Bedrock tokens each workspace may use a UTC
day, so one busy workspace cannot take all of the deployment's shared capacity. Off by default; on or off it adds no
fixed cost (tenet 7): two on-demand DynamoDB requests per model call made for a workspace. The value is a whole
number from 1,000 to 1,000,000,000,000, checked at synth (`lib/utils/workspace-token-cap.ts`); every workspace gets the
same cap. The deployment's own calls (`DEPLOYMENT`) and unattributed ones are never capped, read or counted.

- **Where it is checked.** At each entry point that calls Bedrock for a workspace, by the call's attribution (the
  cost section above): every Python call on a scoped client (`shared/model_config.py` `scope_bedrock_client`
  registers `shared/workspace_token_cap.py`'s `before-parameter-build` and `after-call` hooks, so
  `shared/converse.py` and the raw `converse` / `invoke_model` callers alike; since the 8.00.00 review a Python
  ConverseStream is refused at the cap too, and the Product tab's extract counts its stream's tokens, every count of
  its last event's usage, `count_stream_tokens`), the stream Lambda's and the plan
  step's ConverseStream and Converse (`lambda/stream/src/bedrock/converse-stream.ts`,
  `lambda/stream/src/lib/workspace-token-cap.ts`) and the product-document extractor's image description (its stdlib
  mirror).
- **How.** Before the call, one GetItem of the workspace's row of the day, `WS#{ws}#TOKENS` / `YYYY-MM-DD` in
  voc-aggregates (`shared/ws_repo.py` `token_day_pk`); at or over the cap the call is refused before Bedrock. After a
  call that succeeded, one UpdateItem `ADD` of every token it processed (input, output, cache read and cache write)
  to that row, which carries a `ttl` 3 days after its day (a count only: the workspace's hard delete leaves it to
  expire, `jobs/workspace_delete/test/families.py`).
- **What a person sees.** The API answers 429 with `code: workspace_token_cap` and "This workspace has used today's
  AI tokens. AI features work again after midnight UTC; an administrator of the deployment sets the daily limit."
  (`shared/converse.py` never retries it); the assistant ends its run with `RUN_ERROR` `workspace_token_cap`, which
  the chat says in the person's language (`errors.workspaceTokenCap`), at the call that meets it, also inside a
  persona round (@mentions) or a focus group (`consult_personas` returns it as its error, never a persona's "no
  answer", and the model's next call meets the cap); an extracted
  product image fails with the same
  words. A refusal logs `workspace_token_cap_reached` (the workspace, its tokens, the cap).
- **IAM.** Only with the flag: on every Lambda whose role holds the Claude grant, `WORKSPACE_DAILY_TOKENS` and
  `WORKSPACE_TOKENS_TABLE`, and one customer-managed policy in VocCoreStack, which each such role attaches by its ARN
  (no resource in VocApiStack; one more managed policy a role), GetItem and UpdateItem of voc-aggregates held by
  `dynamodb:LeadingKeys` to `WS#ws_<26 ?>#TOKENS` (never the deployment's rows, never an `AUDIT#` row) and by
  `dynamodb:Attributes` to `pk`, `sk`, `tokens` and `ttl`, no values returned, and the table's key through DynamoDB
  only. Without it: no env, no grant, no read, no write. The pattern names any one workspace id, so only the code,
  which takes the workspace from the call's attribution, keeps a call to its own workspace's row (decision 1).
- **Limits.** The check comes before a call: a call under way when the cap is reached finishes and is counted, and
  calls of one workspace made at the same moment may each pass, so a day can end a little over the cap. A read or
  write that fails never fails the call (it logs `workspace_token_cap_unreadable`): the cap protects shared capacity,
  it is no access control. Not held by it: the engineering agents' sessions (their harness runs in its own image,
  with no access to the cap's rows, and is bounded by each flow's monthly budget and its hard cap,
  docs/autonomous-engineering.md), the voice relay's Nova Sonic stream and citation calls (each session's and the
  month's own minutes and cost caps, docs/voice-personas.md; since 8.00.00 the citation calls' tokens are added to the
  session's workspace's day when its transcript is saved, so they count toward the cap for the workspace's later
  calls, but the relay is never refused at it) and the image calls (counted per image, which
  carry no token, above).

## Export and delete

The delete is the data controller's own request, with a stated basis and a tombstone per deleted item (decision 17,
[settled](#tenet-questions-settled-owner-2026-11-12); TENETS.md D5). Phase 4 labels: 4a export of rows, 4b its
objects, 4c its memory, 4d-1 the writers' status check, 4d-2 the delete job.

A deployment's own projects move between deployments by the operator's project bundle scripts instead
([project-export.md](project-export.md)): the export reads the deployment's projects only, and the import writes into
one workspace with `--workspace <id or slug>` (required on a deployment on workspaces, its owner an editor or admin
of the workspace, every key the workspace's).

1. A workspace admin (a member admin, or an entered platform admin) asks to delete it: Workspace settings → Delete
   workspace, shown unless the deployment turned the hard delete off with `-c workspaceHardDelete=false`
   (`features.workspaceDelete`). The dialog lists what goes,
   says it cannot be undone and that members' conversations and personal memories are not in the export, and offers
   **Export first** (on by default).
2. **The export.** `POST /me/workspaces/current/export` (workspace admins, role read from the table) takes the export
   lock (`WS#{ws}#JOB#export` / `LOCK`; 409 while another export or an erasure holds it), writes an `export_requested`
   audit row and the job row, and invokes `voc-workspace-export` (`lambda/jobs/workspace_export/`, self re-invoking;
   `lambda/shared/export_jobs.py`). `GET …/export` reads the newest status. It writes one ZIP64 under
   `ws/{ws}/exports/{export_id}/` with a `manifest.json` of what it holds and leaves out:
   - JSONL per entity: feedback, plugin configs and history, forms and test responses, import runs, erasure jobs, the
     workspace, members, audit, company memory (allowlisted fields, no person's hash), projects through
     `WS#{ws}#PROJECT_IDS` (documents, personas, versions, comments, review links, jobs, list links, the company persona
     library), the Documents Library, agents and workflows, plans, prototype pins, settings (`WORKSPACE_SETTINGS_KINDS`),
     Radar, (8.00.00) its participants (`participants`: engagement settings, boards' audience, people, lists and
     asks, never an address guard or a token hash) and its prioritization board (`prioritization`: setup, rows and
     ballots, a room vote's as `anon`), and (8.00.00, with the engineering agents on) every workspace's own engineering rows and objects, its
     engineering agents' voc-agents rows (`engineering_agents`: connections, their audit and CI attestations, GitHub
     Apps, issue claims, triage) and, in its settings, its roles' model choices (`ROLE_MODELS`) and judgement seats'
     Fable switch (`JUDGEMENT_FABLE`) beside its hard cap. Every engineering row and session transcript is scanned for
     credentials before it is written (`lambda/jobs/workspace_export/secret_scan.py`, the quality gate's patterns:
     GitHub and GitLab tokens, AWS access key ids, private keys, bearer tokens, secret-named values), each match
     redacted and counted (`engineering.secret_scan`); a transcript that cannot be scanned is left out, listed
     `not_scanned`.
   - Every current object under `ws/{ws}/` except exports and `ws/{ws}/scratch/`, as `objects/<key without ws/{ws}/>`.
     No older versions. An object over 3 GiB, gone, or unnamable in a zip is listed as not included.
   - **Never exported:** credentials (the engineering ones and the Kiro key with its state, lock, listings and audit,
     `engineering_kiro_key`); members' conversations (only how many people have any); personal memories and cursors
     (counted); a review link's id and a reviewer's email digest; participant lists and people; the members' morning
     briefs, subscriptions and brief preferences (`morning_briefs`, rebuilt where imported); the GitHub App setup's
     one-time states (`engineering_setup_states`) and a run's routing rows (`engineering_routing`: `RUN_SCOPE#{run}`,
     `RUN_SCOPES`), and the pending enrichment registry (`enrichment_pending`: `ENRICH_PENDING`, 8.00.00; the
     reviews are exported, marked `enrichment: pending`), listed as not exported with why.
   - The starter gets a job notice. The page offers the download for 7 days; each link
     (`POST …/export/link`, audited `export_link_issued`) works 15 minutes; no email. Objects are tagged
     `voc-export=true` and expire after 10 days; an erasure that reaches the workspace deletes them at once. The zip is
     under the workspace's prefix: download it before deleting.
   - **By design, the owner's decision (8.00.00):** members' conversations and personal memories stay out of a
     workspace's export, because they belong to the people who made them (TENETS.md D5) and no administrator reaches
     into people's own data (tenet 6); the manifest's entries for them (`excluded.conversations`,
     `excluded.personal_memory`, the `conversations` and `memory` notes) give that reason, beside the counts.
   - An erasure by email (8.00.00) deletes the person's own conversations and personal memories in each scope it
     walks, the account resolved from the address in the user directory (`voc-datalake/lambda/jobs/retention/person_own_data.py`),
     and every erasure redacts other people's conversations and memories that cite a review it deletes
     (`voc-datalake/lambda/jobs/retention/review_reach.py`; [source-policies.md](source-policies.md)).
3. **The request.** `POST /me/workspaces/current/delete` `{confirm_slug, legal_basis}`
   (`voc-datalake/lambda/shared/workspace_deletes.py`). The hard delete is on by default; with
   `-c workspaceHardDelete=false`: 403 "Deleting a workspace is not available in this deployment", nothing read. With
   it on: workspace admins, role read from the table; the exact
   slug and a basis under the erasure's rule (≤ 300 characters, no email or phone; kept for good), else 400; 409 while
   an export or erasure runs. It takes both locks for `delete-{ws}`, then ONE transaction (a `ClientRequestToken`, kept
   as `request_token`): `META` and the `WORKSPACES` row → `deleting` (`deleting_at`), the job row `WSDELETE` / `{ws}`,
   the drop counter `WS#{ws}` / `WSDELETE_DROPS` at 0, audit rows `AUDIT#WS#{ws}` (`workspace_delete_requested`) and
   `AUDIT#workspace-deletes` (`requested`), each naming the workspace by its id and slug, never its name (a name may
   name a person, and an audit row is kept for good). It invokes `voc-workspace-delete` and answers 202 `{delete: {…, status:
   'waiting', phase: 'fence', fence_at, …}}`. A failed invoke leaves the job `failed` in its fence for a platform admin
   to cancel or resume. From then on every route answers the workspace's one 404.

   Every writer checks the status before it writes (`voc-datalake/lambda/shared/ws_repo.py` `workspace_is_active`: one
   strongly consistent GetItem of `META`'s `status`, cached per container: active 300 s, not active 30 s; a failed read
   fails the run). Not active is any status but `active`, or no `META`.
   - The fan-out skips the workspace (`IngestFanOutSkipped`); a run is refused (`IngestorWorkspaceNotActive`).
   - The processor drops and acks its messages, never fails them (a DLQ redrive would bring them back):
     `WorkspaceMessagesDropped`, and `ADD dropped` on `WSDELETE_DROPS` while it exists (`count_dropped`; a failed add is
     `WorkspaceDropsNotCounted`). The count is a lower bound; dropped messages leave no item and no tombstone.
     (8.00.00) With the hard delete on, while the delete can still be cancelled (its job row `waiting` or `failed` in
     the `fence` phase), it HOLDS each message instead (`WorkspaceMessagesHeld`, `voc-datalake/lambda/shared/
     held_messages.py`): one transaction of a check of that job row and a write-once `WS#{ws}` / `HELD#{sent}#{id}` row
     holding the body as SQS gave it (gzip); so of a hold and the job's `begin_sweeps`, one wins, and nothing is held
     once the delete began (its `control_rows` sweep removes what was held). It still drops a message once the delete
     began, with the flag off, one it cannot key (no SQS message id or SentTimestamp) and one too large to hold
     (`WorkspaceMessagesTooLargeToHold`); a hold whose check fails on a cancelled row asks the status afresh and
     processes the message when the workspace reads active.
   - The aggregator skips its records (`AggregatorInactiveWorkspaceRecordsSkipped`); a category reprocess stops.
   - Chat routes resolve the workspace on each write; the stream Lambda checks at a run's start, before each session
     write and before each tool round (`session/workspace-status.ts`, `runtime/loop.ts`, `plan-step/think.ts`).
   - Signed links to a workspace's objects last at most `WORKSPACE_LINK_SECONDS`, 15 minutes
     (`lambda/shared/scoped_keys.py`), so the last one stops inside the fence (`WORKSPACE_LINK_MINUTES` in the dialog).
   - The delete reaches every workspace's engineering rows, objects and voc-agents families with the agents on (8.00.00;
     no `-c engineeringWorkspace` needed), and removes each of its runs' routing rows (`RUN_SCOPE#{run}` and its
     `RUN_SCOPES` entry, only where the row names this workspace; `jobs/workspace_delete/engineering_routing.py`).
   - In a workspace, `set_watermark` first puts `WS#{ws}#WATERMARK_KEYS` / `{plugin}#{key}`, so the delete finds every
     watermark with one Query (`WatermarkNotListed`).

   **Read:** `GET /platform/workspaces/{ws}/delete` (8.00.00; platform admin, live-checked, whatever the flag) answers
   the job as `{delete}` shows it everywhere (status, phase, its times, counts, error; `failed` once it has not moved for
   an hour), so the delete's progress can be followed after the workspace answers its one 404; 404 for no delete.

   **Cancel:** `POST /platform/workspaces/{ws}/delete/cancel` (platform admin, live-checked) while the job row is in the
   `fence` phase (the row decides, so a job that never began stays cancellable). One transaction: job → `cancelled`,
   `META` and listing row → `active`, the drop counter deleted, both audit rows (`dropped_messages`); then the locks are
   freed. After the fence it answers 409. (8.00.00) The same transaction marks the job row's `held_replay` `pending`,
   and the cancel then asks `voc-workspace-delete` for the replay (`{workspace_id, replay_held: true}`,
   `voc-datalake/lambda/jobs/workspace_delete/held_replay.py`): while the row reads `cancelled` and `META` `active`, each
   held body is sent back to the processing queue as it came, oldest first, then its row deleted, handed over before
   the job's time runs out; at the end `held_replay` reads `completed` with its counts and `AUDIT#workspace-deletes`
   gets a `held_replayed` row (counts only). A message sent twice is processed once (the processor's idempotency key),
   and an erased item is not revived (the body keeps its `ingested_at`). A replay that could not start or stopped
   says so on the row (`not_started`, `failed`); a repeated cancel asks for it again until it completes. The rows mark `counters_rebuild` `pending` (metric `WorkspaceCountersRebuildRequired`;
   8.00.00): the aggregator recorded the day of every stream record it skipped while the workspace was not active
   (`WSDELETE` / `{ws}#STALE`, `voc-datalake/lambda/shared/stale_counter_days.py`), and the daily run of
   `voc-aggregates-rebuild` after cancelled deletes (05:10 UTC, `voc-datalake/lambda/jobs/aggregates_check/after_cancel.py`)
   rebuilds those days once each has ended, one rebuild job at a time, recording the job's id and its outcome on the
   row (`running`, `completed`, or `failed` after three tries with what to do, `WorkspaceCountersRebuildFailed`). No
   operator step (docs/processing-pipeline.md, "After a cancelled workspace delete").
4. **The delete job**, `voc-workspace-delete` (`voc-datalake/lambda/jobs/workspace_delete/`, VocProcessingStack), self
   re-invoking and checkpointed:
   - **Claim and fence.** Each invocation claims its generation on the job row (0 only from `waiting`, g only from
     g - 1, each within the hour). Nothing is deleted before `fence_at` (`deleting_at` + `FENCE`); then the row moves
     `waiting` → `running` (of a cancel and this, one wins). Each invocation reads `META` first and stops on `active`.
   - **The fence rule.** `FENCE`, 21 minutes (`voc-datalake/lambda/shared/workspace_deletes.py`), is at least the status
     cache's active TTL (300 s, `ACTIVE_STATUS_TTL_SECONDS` in `voc-datalake/lambda/shared/ws_repo.py`) plus the
     longer of the two conversation writers' timeouts, `CHAT_STREAM_TIMEOUT`, 15 minutes
     (`voc-datalake/lib/stacks/api-assistant-lambdas.ts`), and `CHAT_API_TIMEOUT`, 30 s
     (`voc-datalake/lib/stacks/api-engagement-lambdas.ts`), plus a minute for requests in flight and clock skew:
     300 + 900 + 60 = 1,260 s. The writers run side by side, so the longer timeout bounds them, not their sum. Raising
     either timeout or the TTL raises the fence: `voc-datalake/lib/stacks/api-stack-assist-workers.test.ts` reads
     `FENCE` and the TTL from the Python source and fails until the fence, and this paragraph, move with them.
   - **The sweeps**, in order, a page at a time from a checkpoint (`SWEEPS` in `sweeps.py`; the grants in
     `lib/utils/workspace-delete-grants.ts`, kept equal by a test): credentials; feedback (one tombstone per item,
     `AUDIT#tombstone#<source>` / `{ws}#{id}`, paced near 800 a second, then batch deletes); counters; run, breaker, log,
     config, form, import and job rows (with the paste parse jobs, `WS#{ws}#MANUAL_IMPORT`, since 8.00.00, and the
     registry of reviews stored pending on a Bedrock outage, `WS#{ws}#ENRICH_PENDING`, since 8.00.00); watermarks; memory (tombstone `AUDIT#tombstone#memory` / `{ws}#{memory id}`);
     exports; every version and open upload under `ws/{ws}/` of the raw bucket, then the S3 import bucket; Radar;
     feedback boards; settings, `USERCTX` rows and the members' morning briefs (`WS#{ws}#BRIEF`); review links (`release_share_route`); projects (registry
     `WS#{ws}#PROJECT_IDS`, `release_project_claim`) and the company persona library; participants; the Documents
     Library; plans; agents and workflows; the `AGENTS_ON` row; members' conversations (every owner listed in
     `WS#{ws}#CONVERSANTS`); the engineering
     scope's data when it is that workspace (the delete's one Scan, keys only, checked inside `WS#{ws}#`); the MCP
     tokens and OAuth grants acting in it (8.00.00: the `MCPGTOKEN` partition read a page at a time for rows naming the
     workspace, their keys, id, creator and workspace alone, never a `secret_hash`; a token's creator pointer, then its
     row, only while it names the workspace; `jobs/workspace_delete/mcp_tokens.py`); last the
     control-plane rows, `META` last. `SLUG#{slug}` is marked `deleted_at` and kept, so a slug is never reused. Registries
     and owner lists go last in each sweep, so a stopped delete resumes from them; `WS#{ws}#DELETE#PARTITIONS` carries
     what one sweep found to a later one.
   - **Verify.** Every sweep has its check (8.00.00): each prefix and partition a sweep named must hold nothing, read
     one by one, strongly consistent where the table allows (the every-counter index cannot be): every listed and
     fixed partition, each partition an owner list named and the list, each listed project's partitions and the
     registry, every version and upload, the credentials path, the MCP credentials and `WS#{ws}`. What the pass found
     is reported per sweep, counts only (`verified` on the job row; on a completion, every sweep at 0 on the
     `completed` audit row). Anything found reruns the sweeps once, then fails the job, naming the checks (never a key).
     Then the platform's `completed` audit row (counts, no content) and the job ends `completed`. A key no sweep names
     (a writer that lists nothing) stays beyond it. To look for one after a delete, the read-only ops probe
     `frontend/e2e/tests/ops-workspace-orphans.spec.ts` (8.00.00, G109; `E2E_OPS=1 E2E_ORPHAN_WORKSPACE=<ws id>`)
     Scans every table the delete worker names for keys that name the workspace, lists its buckets' versions under
     `ws/{ws}/` and its credentials path, and fails on anything but what the delete keeps.
   - **A late upload** (8.00.00): an S3 import link minted just before the delete lives 15 minutes, and S3 checks its
     expiry when the PUT starts, so a long upload can land after the import bucket's sweep and the verify. The import
     trigger refuses to ingest it (the workspace is not active) and, when the workspace's `META` reads `deleting` or is
     gone, invokes the delete by name with `{workspace_id, late_uploads: <count>}` (never a key;
     `voc-datalake/plugins/_shared/late_uploads.py`, its role's only new grant; with the hard delete only). The job
     claims no generation for it: once its row reads `running`, `failed` or `completed` in the `import_objects` phase
     or a later one (not a discard; the run writes that phase on its row as it reaches the import sweep, so a delete
     that runs to its end in one invocation is claimed too), it adds 1 to `late_upload_sweeps`, sweeps `ws/{ws}/` of the import bucket again
     (open uploads aborted, every version deleted), adds `late_objects_deleted` and `late_uploads_aborted`, and writes
     an `AUDIT#workspace-deletes` row of kind `late_uploads_removed` (counts, whether it left the prefix empty).
     Earlier, it deletes nothing: in the fence a cancel can still win, and before its import sweep the job takes the
     file itself (`voc-datalake/lambda/jobs/workspace_delete/late_uploads.py`). A hand-over that fails is raised, so
     Lambda retries the S3 event; one that fails every try leaves the file to the bucket's 90-day expiry.
   - **Kept:** `AUDIT#WS#{ws}`, the workspace's own audit partitions, the tombstones, `AUDIT#workspace-deletes`, the job
     row, the slug guard, the MCP credentials' audit trails (`MCPAUDIT#{id}` in voc-jobs: tool, time, project and
     outcome, never an argument); until they expire, idempotency claims (two days), backups and logs. Copies other
     workspaces imported stay theirs (D8).
   - **When it fails.** The job ends `failed` with its error type and checkpoint. A platform admin runs
     `POST /platform/workspaces/{ws}/delete/resume` (audited `resumed`; 403 with the hard delete off): it invokes a failed job,
     or one idle for an hour, from its checkpoint; a moving or finished job answers 409. Limits: 600 generations,
     reserved concurrency 2, no async retry, events older than 40 minutes dropped (more deletes at once need a resume).
   - **IAM** (`lib/stacks/workspace-delete-worker.ts`; the API's in `lib/stacks/api-workspace-delete.ts`): every key held
     to one workspace id; batch writes only on `WS#{id}#*`; puts only `AUDIT#tombstone#*` and `AUDIT#workspace-deletes`.
     Keys that name no workspace (`PROJECT_ID#*`, `DOCSHARE#*`, `VOICE#*`, and since 8.00.00 `MCPGTOKEN`, whose Query
     is held to five attributes) are kept to the workspace by the code's conditions. Cost: about $22–44 per 5 million items on demand.
5. With `protectData` the tables stay protected; this is item-level deletion, so it still works.

## Trial workspaces

A platform admin creates a **trial workspace** in one step (Administration → Workspaces → **Create a trial**, or
`voc-datalake/scripts/trial-pack.mjs`). It runs 14, 30 or 60 days (30 by default), then **pauses**. It never deletes
itself: it stays paused until a platform admin extends or converts it, or someone exports or hard-deletes it. Only
platform admins create, extend and convert.

- **Create.** `POST /platform/workspaces` with `trial: {days, pack}` writes the `trial` map on `META` and the listing row
  and a `trial_created` audit row in the create's transaction; nothing is scheduled. The starter pack
  (`voc-datalake/schemas/trial-pack.json`: feedback forms, created Off, and sample categories) is applied through the
  ordinary routes with the admin's credentials: `POST /me/workspaces/current/members` per person (role, optional
  playbook), `POST /feedback-forms`, `PUT /settings/categories`; a failed step is reported, the others run. Then the
  import wizard opens ([import-wizard.md](import-wizard.md)).
- **The map** (`lambda/shared/trial_state.py`, `lambda/shared/trials.py`): `rev` (each write conditional on it), `days`,
  `created_at`, `created_by`, `expires_at`, `pack`, `extended` (≤ 50), `paused_at` and `paused` (`{plugins, forms}`), or
  `converted_at`. Members read its summary on `GET /me/workspaces/current` (`trial`, never who did what) and see a banner.
- **The end.** `voc-trial-expiry` (`lib/stacks/trial-expiry.ts`) runs every hour: one Query of the `WORKSPACES` listing,
  then it pauses each due, unconverted, unpaused trial, and revisits those paused in the last day to finish a half-done
  pause. One trial's failure is logged and retried next tick. An `expires_at` that does not parse is never paused.
- **The pause** (`lambda/shared/trial_pause.py`): (1) `paused_at`: enabling a plugin or putting a form live now answers
  409 `trial_paused`; (2) what is on is stored as `paused`; (3) a `trial_paused` audit row (actor `trial-expiry`);
  (4) each plugin disabled (audited, reason `trial_paused`) and each live form set `enabled: false`, each in a
  transaction checking the workspace is active and the trial at that `rev` (`unchanged_check`).
- **What stays.** A paused trial is `active`: reads, edits, chat, imports and the export work; only scheduled plugins and
  live forms stop. Prototype pin forms (`pf_…`) and the Validate card are not paused (`live_forms` skips them).
  **Nothing is deleted**: the only delete is the plugin disable's `PLUGIN#{plugin}` / `WS#{ws}` row (pinned by
  `lib/stacks/trial-expiry.test.ts` and `lambda/shared/test/test_trial_pause.py`).
- **Extend and convert.** `POST /platform/workspaces/{ws}/trial/extend` `{days}` and `…/trial/convert`: the audit row
  (`trial_extended`, `trial_converted`), a `resuming_at` mark (the pause leaves the trial alone for 15 minutes), the
  recorded plugins and forms turned back on (a form no longer publishable stays off, named in `trial.resumed.skipped`),
  then the map without the pause. An extension counts from the stored end, or from now once ended; a conversion is for
  good. If it fails midway (`resume_incomplete` on the console's row), run the same extend or convert again.
- **Cost:** about none (720 ticks a month, one Query each).

## The project plan (phase 3)

A workspace's projects are its own rows and objects, built only through the workspace layer. Project ids stay globally
unique (`proj_` ids: the UTC second plus 32 random bits, `lambda/shared/ids.py` `write_with_fresh_id`). A reader that
misses the scope gets a 404, never another scope's project.

| What | In a workspace | Built by |
|---|---|---|
| Project rows (`META`, `PERSONA#`, `PRD#`, `PRFAQ#`, `PRODUCT_DOC#`, `PROTOTYPE#`, `PRODUCT_PROPOSAL#`, `PRODUCT_EXTRACT`, `COMMENT_SERIES#{series}`) | `WS#{ws}#PROJECT#{id}`; type index `WS#{ws}#TYPE#PROJECT` | `lambda/shared/project_keys.py` `project_pk`, `project_type_pk`; `project_partitions` lists every partition keyed by the id |
| Registry | `WS#{ws}#PROJECT_IDS` / `{id}` (`created_at`; `deleted_at` once deleted; removed only by the workspace's delete) | `project_registry_key`, `shared/project_tables.py` `iter_registered_project_ids`, `registered_project` (`REGISTRY_PROJECTION`) |
| Claim | `PROJECT_ID#{id}` / `CLAIM` (`workspace_id`, `claimed_at`), deployment-wide, put if absent in the create's transaction with the `META` and registry row; a claim already held mints a fresh id | `shared/ws_repo.py` `claim_project_id`, `project_claim`, `release_project_claim` |
| Document versions | `WS#{ws}#DOCUMENT_VERSIONS#PROJECT#{id}`: counter, `ALLOCATION#`, `LEGACY_ASSIGNMENT#`, `REVISION#{doc}#{n}` | `project_keys.py`, `shared/document_versions.py`, `document_history.py`, `human_documents.py` |
| Comments | `WS#{ws}#DCOMMENTS#{project}#{series}` / `C#{id}`, listed by `COMMENT_SERIES#{series}`; a series keeps its id in every scope | `project_keys.py` `comments_pk`, `shared/document_series.py` `series_id`, `shared/document_comments.py` |
| Review links | `WS#{ws}#DOCSHARE#{id}`, listed in `WS#{ws}#DOCSHARE_IDS`; routing row `DOCSHARE#{id}` deployment-wide, naming the workspace, with the link's `ttl`; reviewer counters `WS#{ws}#DCRATE#{share}#{digest}` (two-day `ttl`, never swept) | `ws_repo.py` `route_share_id`, `shared/document_share.py` `require_share_for` |
| Jobs (voc-jobs) | `WS#{ws}#PROJECT#{id}` / `JOB#{id}`, `WS#{ws}#ASSIST#…`, status index `WS#{ws}#STATUS#{status}`; a job's event carries `workspace_id`, each state machine passes `run_scope` | `project_keys.py` `job_status_pk`, `shared/jobs.py`, `assist_jobs.py`, `job_notices.py`, `ws_repo.py` `event_scope`, `workspace_payload` |
| Participants | `WS#{ws}#LIST#`, `#PERSON#`, `#EMAIL#{sha}`, `gsi1` `WS#{ws}#LISTS` / `#PEOPLE`, index `WS#{ws}#PARTICIPANTS`; tokens `TOKEN#{sha}` deployment-wide, naming the workspace | `shared/participants_keys.py`, `participants_tables.py` |
| Personas, Library | company library `WS#{ws}#PROJECT#company_personas`; avatars `ws/{ws}/avatars/…`; Library `ws/{ws}/library/…` | `shared/company_personas_routes.py`, `persona_copy_routes.py`, `library_keys.py` |
| Product docs | records in the project partition; objects `ws/{ws}/projects/{id}/product_docs/{raw,source,extracted}/…`; counters `WS#{ws}#PRODUCTURL#…`, `#PRODUCTFILE#…`, `#PRODUCTX#…`; audit `WS#{ws}#AUDIT#product_context` (kept on delete) | `api/product_context.py` `product_doc_raw_key`, `scoped_object_key`, `shared/product_proposals.py` |
| Prototypes, pins | `ws/{ws}/prototypes/…`; each version's pin form id on its row (`form_id_of`); pins `WS#{ws}#PINS#…`, their forms listed in `WS#{ws}#PIN_FORM_IDS` (8.00.00, `list_pin_form`); public lookup `FORM#pf_…` in voc-workspaces | `shared/prototype_versions.py` `PrototypeStore`, `shared/prototype_pins.py` `ensure_pin_form`, `pin_form_item` |
| Agents, workflows, plans | `WS#{ws}#AGENT#…`, `#WORKFLOW#…`, `#RUN#…`, (8.00.00) `#PLAN#{id}`; listings `WS#{ws}#AGENTS`, `#WORKFLOWS`, `#RUNS_ACTIVE`, (8.00.00) `#PLANS#{sub}`, `#PLANSHIDDEN#{sub}`; registry `WS#{ws}#AGENT_REGISTRY` (`RUN#{run}`, `PLAN#{id}`; a plan approved before 8.00.00 stays at `PLAN#{id}`, its `META` naming the workspace); heartbeat `AGENTS_ON` / `WS#{ws}` and `/ CURSOR` | `shared/ws_repo.py`, `agents_store.py`, `plans_store.py` `workspace_plan`, `find_plan` |

The deployment's keys are the same without `WS#{ws}#` (`PROJECT#{id}`, `DCOMMENTS#…`, `DOCSHARE#{id}`, `projects/…`),
with three registries: `PROJECT_IDS` (`shared/project_writes.py` `register_deployment_project`), `DOCSHARE_IDS` and
`COMMENT_SERIES_IDS` / `{project}#{series}`. A deployment pin form is `FEEDBACK_FORM` / `FORM#{form_id}`, its pins
`PINS#{form_id}` / `PIN#{pin_id}` in voc-aggregates. The deployment's creates put no claim; the migration gives each
moved project a claim naming `default`, so after the cut-over an id is looked up only in its claim (decision 24).

**Scope modules.** Every guarded store takes a required keyword `workspace` (`None` is the deployment). The guard
`lambda/shared/test/test_project_workspace_keyword.py` (`GUARDED`, the `LITERAL_NONE` ratchet) checks every call
names it, and `test_project_stores_workspace.py` that each store keeps it on inner calls. `project_keys.py`
`require_deployment` raises a store's named refusal (`PROJECT_GATE_STORE`, `PROJECT_JOB_WORK_STORE`,
`ASSIST_WORK_STORE`, `AGENT_RUNS_STORE`, …). `shared/project_request_scope.py` `project_scope` is the seam: `RESOLVE`
reads `PROJECTS_RESOLVE` and splits the projects only; the other shared stores (participants, Promote, the
automations and plans, the brief) are split per workspace on every deployment (8.00.00), with no flag. `api/projects_handler.py`
`NOT_YET` is empty (every project route is per workspace). `shared/project_scope.py` keeps the switch row
(`PROJECTS_SWITCH` / `MIGRATION#projects-switch`), which turns nothing on (decision 22; no Lambda reads it, so its
reader `projects_switched` was removed in 8.00.00, G277);
`scripts/projects/switch_projects.py` runs the upgrade check that is the migration's precondition.

**Turning it on.** `-c workspacesNative=true` sets `PROJECTS_RESOLVE=true` on every Lambda. It is recorded per prefix
in `voc-datalake/cdk.context.json` (optional) and, deployed, in the SSM parameter
`/[<prefix>-]voc/projects/workspaces-native` (VocCoreStack, kept with the tables). With neither a `-c` nor a record,
a CDK CLI synth detects it: on where that parameter says on or VocCoreStack does not exist yet (a new deployment is
born on, S12a), off for an existing deployment without it, which turns on only at the migration's cut-over
([Upgrading](#upgrading)). A synth with the switch given off stops, writing nothing, when that parameter is on,
answered by another account, or unreadable; to turn the switch off on purpose, delete the parameter
([deployment.md](deployment.md#workspacesnative)).

**Request flow.** With the seam on, a projects request without `X-Workspace-Id` is `409 workspace_required`. The access
gate decides from the workspace's membership (`shared/workspace.py` `membership_of`): the admin bypass is the workspace
admin's, never the deployment's `admins`; `public` means the workspace's members; a viewer caps at view; a non-member,
or an agent of another workspace's run or of the deployment's, gets the one 404 before any read (an agent running in
the workspace, its `voc:workspace` claim naming it, acts as its owner's membership there, at most an editor, and keeps
edit on the projects it created: `shared/project_access.py` `workspace_admits`, 8.00.00); a removed member loses access within the 30 s membership cache. Project
members and a new owner must be current members (a strongly consistent `MEMBER#` read; 400 otherwise). Id-only readers
(review links, an MCP pin, `require_viewable_pin`) take the workspace from the claim or routing row, then check it is
active. The product-doc extractor takes a `ws/` upload only when the claim names the key's workspace and it is active,
and re-reads the status before writing text. An MCP credential pins only a project of its own workspace
(`shared/mcp_workspace_pin.py` `require_pin`: `400 pin_elsewhere` if the maker can view it elsewhere, else
`404 pin_not_found`); one whose workspace is not active is refused before any route (`WORKSPACE_NOT_OPEN`; the status
is cached 300 s while active, 30 s otherwise). Agent calls send the run's workspace as `X-Workspace-Id`
(`agents/principal.py` `call`). A run builds a PRD
only of a project in its own scope, the deployment's or the workspace's (`agents_handler.py` `_require_prd_project`,
`shared/engineering_prd.py` `prd_project_live`; one 404 otherwise).

**Export, erasure and delete** ([Export and delete](#export-and-delete)):
- Export: projects through the registry, deleted ones skipped (`lambda/jobs/workspace_export/projects.py`), with
  versions, threads, links, pins (`prototype_pins`), agents, workflows and plans; the participants and the
  prioritization board (8.00.00, `participants.py`, `prioritization.py`).
- Erasure by email: de-identifies link audiences, threads, name fields, `owner_email`, `members` and pin replies,
  recorded before and after (`lambda/jobs/retention/project_people.py`, `pins.py`); lists product documents that hold
  the address (`files_needing_review`) or cannot be judged (`files_not_checked`); closes the workspace's exports;
  lineage marks by Query through the registries (`lineage.py`, phase `workspace_lineage`).
- A workspace's own erasure (8.00.00, `lambda/jobs/retention/review_lists.py`): its review lists (keys only) are on its
  job row (`WS#{ws}#JOB#erasure`) and in its own audit (`AUDIT#WS#{ws}`, kind `erasure_review_lists`, one row per
  run), never on the deployment-wide `AUDIT#retention` row, which keeps their counts alone (D8).
- Hard delete: each claim released before its registry row, routing rows before projects, comment partitions before
  the project's partition, voice session rows only while they name the workspace.
- One project's delete (`api/projects.py` `delete_project`): its links, then its comment series
  (`shared/comment_series_delete.py`), then its partitions; it keeps the claim and marks the registry row `deleted_at`;
  a thread written meanwhile is refused (`document_comments.py` `put_thread` checks the fence).

**Operator scripts** (each a dry run by default, `--apply` to write). `scripts/projects/backfill_review_registries.py`
lists the deployment's older links, series and projects and writes the marker `DOCSHARE_IDS` /
`MIGRATION#review-registries` (resumable from `#progress`; it marks only when one projects API and one assist twin
report `APP_VERSION` 7.48.0 or later, updated longer ago than their timeouts plus 5 minutes; `--unmark` after a
rollback). VocCoreStack's custom resource deletes the marker on create and delete; a new deployment is seeded complete
(`lib/stacks/review-registries-marker.ts`). Without a complete marker an erasure by email fails before deleting
(`ReviewRegistriesNotBackfilled`, `ReviewRegistriesIncomplete`) and other runs owe lineage in `JOB#retention` /
`LINEAGE_OWED`. `scripts/projects/sweep_deleted_project_reviews.py` removes what older project deletes left.
`scripts/workspaces/plans_registry_backfill.py` lists plans approved before the agents registry held them.

**Engineering agents (Option A, then per workspace).** Since 8.00.00 every workspace has its own engineering agents
([autonomous-engineering.md](autonomous-engineering.md), "Per workspace"); a request naming no workspace keeps the
deployment's own scope. That scope moves to default's id at the cut-over (`-c engineeringWorkspace=<id>`; from
`create-default` to that deploy,
`-c migrationDefault=<id>` lets the erasure walk both scopes, `engineering_lineage.py` `walked_scopes`). The
deployment's erasure by email then walks every listed workspace's own engineering data too, each once, and a
workspace's own erasure its own only (8.00.00 per workspace, `lambda/jobs/retention/engineering_scopes.py`; the grants
name `default` and any one workspace id, `migration-default.ts` `erasureScopesOf`; [source-policies.md](source-policies.md)). Default's hard
delete runs with both flags until it completes; it deletes the engineering SSM parameters made after the cut-over and
keeps (counts, `engineering_shared_credentials_kept`) those a `default` original shares. Before it, note the
connections and Apps made after the cut-over; after it, revoke those at the provider, and revoke and delete the kept
ones by hand.

**Load.** Two hot partitions per workspace, `WS#{ws}#TYPE#PROJECT` and `WS#{ws}#PROJECT_IDS`. The agents heartbeat
stops at `TIME_RESERVE_MS` with a cursor (`AGENTS_ON` / `CURSOR`) and warns past 10,000 rows
(`AgentHeartbeatRegistryOverCap`).

**Known gaps:** none beyond the open labels in the index.

**AI-model picks of a workspace's documents (decision 6).** A workspace's model calls run its own picks
(`WS#{ws}#SETTINGS#model`) above the deployment's floor, and are counted to it: the Product tab's image (the S3
extractor), a scanned PDF's reading on the projects API's assist twin (a Product tab source and a Documents Library
item, on the `documents` surface: the event's `workspace_id` sets the call's attribution first, `ws_repo.py`
`message_scope`) and the product extract (its job's `event_scope`, the `product_extract` surface);
`lambda/shared/test/test_documents_model_picks_workspace.py`.

**The member picker** (`GET /projects/{id}/members/candidates`, `api/projects.py` `search_member_candidates`) pages
the directory for each prefix (username, then email), 60 users a `ListUsers` page and at most 3 pages a prefix, until
more than 20 invitable users are found, and keeps only the workspace's current members in a workspace (its status
read once a page, each new user's `MEMBER#` row once). `more: true` says more people match than the 20 listed, or
the bound stopped a walk with pages left; the sharing dialog then asks for a longer search.

**The workspace keyword guard** (`lambda/shared/test/test_project_workspace_keyword.py`, its module docstring) also
sees a guarded class's method called on an instance, a guarded name re-exported by any module and
`import shared` with a dotted call, refuses `getattr` and `importlib` on a store (a module named at run time only
under a package no store is in, or with `# imports no store: <why>` on its line), a guarded module handed on as a
value or an alias bound to two, holds a scope kept on an object (`store.workspace`), and refuses a store's scope
under another name with a default and any function whose scope parameter has a default and reaches a store, directly
or through other functions.

**The engineering writers' fence (8.00.00, W7d).** The board API, the broker, the start function and the runtime ask
`lambda/engineering/workspace_fence.py` before they write, with the rule every other writer of a workspace's data
follows (`shared/ws_repo.py` `workspace_is_active`): once a workspace's `META` is no longer `active` (its hard delete
requested), the board's and the broker's writes answer 409 `workspace_not_active` (503 `workspace_status_unreadable`
when the status cannot be read), the start function refuses a start, restart, signal, docs publish or models listing
(a Stop goes on), the runtime refuses every action but the tick and the ones that end a run, and the tick stops each of
the workspace's live runs at once, inside the delete's 21-minute fence. The deployment's literal `default` scope is
fenced by the freeze and the move instead (`lambda/engineering/freeze.py`).

**Engineering credentials per workspace (8.00.00, W5b; D8).** Each scope's engineering credentials are its own SSM
parameters, named by one builder (`lambda/shared/engineering_parameters.py`). The deployment's own engineering scope
(`default`, or default's id with `-c engineeringWorkspace`) keeps the names of before; any other workspace's sit
under its own segment of each path:

| Credential | The deployment's own scope | A workspace's |
|---|---|---|
| A connection's credential | `/[<prefix>-]voc/engineering/<connection id>` | `/[<prefix>-]voc/engineering/ws/<ws>/<connection id>` |
| A fine-grained connection's write token | `/[<prefix>-]voc/engineering-token/<connection id>` | `/[<prefix>-]voc/engineering-token/ws/<ws>/<connection id>` |
| A GitHub App's key / webhook secret | `/[<prefix>-]voc/engineering/_github-app/<app id>/key`, `…/webhook` | `/[<prefix>-]voc/engineering/ws/<ws>/_github-app/<app id>/key`, `…/webhook` |
| The Kiro API key | `/[<prefix>-]voc/engineering-kiro/api-key` | `/[<prefix>-]voc/engineering-kiro/ws/<ws>/api-key` |

The scope is the request's (the Agents API's middleware) or the run's (the broker's, the runtime's), never a body's.
There is no fallback: a workspace with no Kiro key, or no credential for a connection id, has none, never the
deployment's. The Kiro key's state, its models listing's lock and its audit rows are in the workspace's own
`WS#{ws}#SETTINGS#engineering` (`lambda/shared/engineering_settings_view.py`). The token function
(`voc-engineering-app-tokens`) runs each action in the engineering scope its request names (`engineering_scope`, the
Agents API's `scoped_request`; a workspace's issues sign-in, `workspace_id`), and the github_issues
webhook reads a workspace's App's secret only for a delivery on that workspace's own address. An agent's Kiro session
reads its own run's scope's key alone (its role's grant names `…/engineering-kiro/ws/${aws:PrincipalTag/ws}/api-key`,
and the deployment's key only for a session of the deployment's own scope). The hard delete removes every parameter
under the workspace's own segments, whether a row names it or not: it lists `…/engineering/ws/<ws>`,
`…/engineering-token/ws/<ws>` and `…/engineering-kiro/ws/<ws>` by path (`GetParametersByPath`, recursive, names
only, a page at a time, resumable; Parameter Store authorizes that call against the requested path, so the grant names
each segment's exact path of one workspace id's shape, `lambda/jobs/workspace_delete/engineering_credentials.py`) and
deletes what it finds; `ssm:DeleteParameters` reaches only `…/ws/<one id>/*` (the deployment's two paths whole only
with `-c engineeringWorkspace`, for default's delete), and an explicit Deny with `NotResource` refuses every other
parameter delete (`lib/stacks/workspace-delete-parameters.ts`). The export holds no credential (`NOT_EXPORTED`
`engineering_kiro_key`). A workspace's Kiro models listings are its own, `KIRO_LISTING#<ws>`
(`lambda/shared/engineering_kiro_listing.py` `listing_partition`; the deployment's stay `KIRO_LISTING#engineering`),
and its hard delete removes them. No new connection may be named `ws`, the segment's own name (400; one stored before
8.00.00 stays readable and removable). No migration: 8.00.00 is the first release with workspace engineering
credentials.

**Label index** (code comments cite these):

| Label | What it covers now | State |
|---|---|---|
| 3a, 3b, 3c | Claim and registry; document versions and series; job rows, status index and worker events | built |
| 3d, 3e | Participants and persona copy; comments, review links and routing rows, object keys under `ws/{ws}/` | built |
| B2b (B2b-1 to B2b-4) | Feedback boards in a workspace: its insights, the enrich, raw copies under `ws/{ws}/raw/feature_requests/`, and a request's Promote into the board's workspace (8.00.00, `lambda/shared/feature_requests_promote.py`) | built |
| 3f | Product-doc extractor takes a workspace upload by key, claim and status | built |
| 3g, 3g-a, 3g-b | Export, hard delete and erasure of a workspace's projects; 3g-a the export, 3g-b the erasure | built |
| 3g-d, 3g-d2 | The deployment's projects by Query, its registries and backfill; the `registries` phase, no Scan | built |
| 3g-d2-mark, 3g-d2-reowe | A replayed mark names the owing run too (`erased_evidence.owed_by`); an owe that could not be written is retried until the owed row holds it (8.00.00, `lambda/jobs/retention/lineage_reowe.py`) | built |
| 3g-d3 | Move the marker's reset to VocApiStack (waits for that stack's resource budget) | open |
| 3g-p | A deployment project's delete removes its links and threads; an expired link's raw id stays in `DOCSHARE_IDS` (8.00.00: the registry row's `ttl` a month past its link's, `review_link_registry_ttl_backfill.py` for older rows) | built; built (with `-c enableProjectsTtl=true`; the id stored as a digest only is an open decision) |
| 3g-lin1, 3g-lin2 | Ids inside a document's `derivation`; a persona job's `result` until its 7-day `ttl` (8.00.00, `lambda/jobs/retention/lineage.py`, `lineage_jobs.py`) | built |
| 3g-pin, 3g-pin2, 3g-pin-once | Pin replies de-identified; pins with no prototype row or form left (8.00.00: the pin form registry `PIN_FORM_IDS`, its backfill `scripts/workspaces/pin_form_ids_backfill.py`); pins read twice (8.00.00: each form once) | built; built; built |
| 3g-bundle | Exported project bundles on an operator's machine | open |
| 3g-ui, 3g-ui-open, 3g-ui-api | Erasure panel's lists and outcomes; jobs past the newest 20 (`MAX_LISTED_ERASURE_JOBS`: 8.00.00, `GET /settings/erasure?cursor=` and the panel's Show older erasures); follow-ups computed by the server (8.00.00, each job's `report`, `shared/erasure_outcome.py`, includes 3g-ui-owed: the deployment's owed row proves a daily window's replay) | built; built; built |
| 3g-r | Board-pool accounts not erased (8.00.00: the deployment's erasure by email deletes the person's board-pool and app-pool accounts through the users API, docs/source-policies.md) | built |
| 3g-s | The retention hand-over's `maxEventAge` (8.00.00: 40 minutes; every hand-over moves the job row, a late one that finds it an hour old fails the job by name, and the erasure panel shows a job that stopped moving as failed) | built |
| 3g2, 3g3-b | Erasure by email reaches participants in every scope; the engineering agents' lineage and memory (8.00.00: every workspace's engineering runs, objects, claims and memory, `engineering_scopes.py`) | built |
| 3g2-raw, 3g2-orphan, 3g2-serial | A board edit's late raw copy; raw copies of a deleted request or +1; two deployment erasures racing (8.00.00: a delete's and a late copy's sweep row in the scope's `JOB#erasure`, swept by voc-retention at once or by the next erasure, an erasure's crash guard, `erased_at` on every change, `lambda/jobs/retention/board_raw_gone.py`; the migration lock never goes stale under a live run) | built |
| 3g3, 3g3-a | Agents per workspace; 3g3-a the general agents and workflows, export and `agents` sweep | built |
| 3g3-ui-agents | The Agents page gated by workspace role (`frontend/src/pages/Agents/useAgentsAdmin.ts`, 8.00.00) | built |
| 3g3-delete | A real delete of one archived agent or workflow of a workspace (8.00.00, `?permanent=true`, `lambda/shared/agents_delete.py`; the registry kept) | built |
| 3g3-r (r1, r2a–r2d), 3g3-plans | An agent's runs in its workspace: copied runs, start/cancel/decide, the heartbeat walk, plan steps (W1); plans in the agents registry, export and delete | built |
| 3g3-b-old-runs | Engineering runs started before the runs list (7.47.00 to 7.50.00) have no list row, so no erasure walk reaches them | a named gap (the owner's of 2026-12-28): those builds were pre-release and never published, so no public deployment holds such a run (docs/source-policies.md) |
| 3g3-b-versions, -accounts, -index, -text | A memory version's ids; a deleted account's memories; a reverse index; run goals and transcripts | open |
| 3g3-b-paging | Paging one person's agent-memory erasure: one page a step, its position carried across hand-overs (`engineering/agent_memory/erasure.py` `erase_person_page`, 8.00.00) | done |
| 3g3-c (c1, parts 1–4, slice 2b), E1–E4 | Engineering data in default's workspace; `migrate_copy.py engineering`, `engineering-objects`, `engineering-agents`; E4 delete and erasure reach the copies | built |
| 3h, "3h, the switch" | Projects per workspace, ending in S12a or the migration (S12b) | see S rows |
| 3h-S0, S0-history | The upgrade check, now the migration's precondition; keeping a replaced switch row | built; open |
| 3h-S1, S1b | Required `workspace` keyword in the gate and project stores | built |
| 3h-S1c (S1c-a, S1c-b, S1c-c) | Other phases' stores in `GUARDED`: participants, Library; memory, agents, company context, onboarding's `objectives_set`; Radar, `category_gate.py`; S1c-c's access part: a workspace's own category access (7.456.00) | built |
| 3h-S2, 3h-S11 | Access gate on workspace membership; web app picker, first workspace, `workspaces_required` | built |
| 3h-S3a, S3b, S3c | Core project routes; product docs; decisions, grounding, prioritization, voice, Validate, persona library and copy | built |
| 3h-S4, S5 | Deletes in a workspace; reviewer routes and board trigger check the workspace's status | built |
| 3h-S6, S7 | Avatars served (`/ws/ws_{26 ?}/avatars/*`); prototype builder, pins, Validate card, `/ws/{id}/prototypes/*` | built |
| 3h-S8 (S8a, S8b, parts 1–5), S9 | Jobs and assists per workspace; a credential's pin in its own workspace | built |
| 3h-S10 | The briefing per workspace: its rows `WS#{ws}#BRIEF`, the build's reads, the dispatch's walk ([briefing.md](briefing.md#in-a-workspace)) | built |
| 3h-S12, S12a (S12a-1, -2a, -2b, agent part), S12b | The flip: `workspacesNative` and its record, the first run, agents' header; S12b via the migration | S12a built; S12b with M3 |
| Owner per literal None | Each `LITERAL_NONE` entry names why it stays (the deployment's by design, marked `# deployment:` where a scope is held) or the slice that lowers it | built |

### The slices of 3h, re-planned (2026-11-28)

Under decision 25 no deployment scope is left once a deployment is on workspaces. 3h is:
- the S slices (index above), which thread every project route, store and job through the seam;
- S12a, a new deployment born with the seam on and no deployment branch;
- S12b, an existing deployment turned on only at the cut-over of
  [the migration into `default`](#the-migration-into-default-3h-m0-to-m4) (M0 to M4), which moves every row family
  and object under `WS#{default}#` and `ws/{default}/`.

Until its migration an existing deployment runs with `RESOLVE` off. The dual lookup is dropped (decision 24).

## The migration into `default` (3h-M0 to M4)

The migration moves an existing deployment's own scope (everything it holds outside any workspace) into one workspace,
`default`; its people become default's members with the roles they had ([the members](#the-members)). Nothing moves
into any other workspace. `default` is a normal workspace: an id of the one form (`ws_` and 26 characters), named
"Default", slug `default`, keys `WS#{d}#…` and `ws/{d}/…` from the same builders (`{d}` is its id). The slug is in
`RESERVED_WORKSPACE_SLUGS` (`admin`, `api`, `app`, `default`, `login`, `platform`, `www`; `login` since 8.00.00,
the board pool's sign-in path, [feature-requests.md](feature-requests.md)), so only the migration gives it
(`shared/platform_workspaces.py` `create_default`); a workspace that took it before it was reserved keeps it (decision
15), and M1 refuses and names it. The deployment's administrators keep their operator powers and get no bypass into
default (decisions 2 and 25). Deployment-wide settings (the model allowlist and the model pinned at deploy, the
appearance, the alerts) apply to every workspace.

After the mark every request resolves to a workspace and every reader refuses the old keys, except the erasure, the
retention windows, the rollback while M3 holds the freeze, the cleanup, the mirrored deletes and the read-only audit
reader. The old `POST /webhooks/{plugin}` delivers into default for at least 30 days. **Once writes open the migration
is forward-only**: a problem is fixed forward in default by a reviewed change. The old keys stay read-only for 30 days
from the mark, then a reviewed cleanup removes them ([rollback, the 30 days, the cleanup and the discard](#rollback-the-30-days-the-cleanup-and-the-discard)).

**Who runs it.** An operator only, through `voc-datalake/scripts/workspaces/`, never a route: your own AWS credentials,
from `voc-datalake/`, on a clean checkout of the deployed release (M1 refuses a dirty tree or a function whose
`APP_VERSION` differs). Every command is a dry run unless `--apply`, and resumes where it stopped. Shared flags:
`--prefix` (the deploy's `deploymentPrefix`), `--region`, `--report PATH` (JSON, default `~/voc-migrate-reports/`,
counts and ids only; the cut-over's report from the delta on also names the members it settled by sub, so keep it as
personal data and delete it once reviewed), `--max-pages N` (past it a check refuses, never a partial count), `--wait 0..3600` (M1 samples
queues and running work every 30 s until quiet). Exit 0 ready or done, 1 refused (named), 2 an AWS error. Each applied
step is recorded in voc-aggregates `MIGRATION#runs` / `{at}#{holder}` (step, outcome, counts, operator as account and
role, release; kept, outside every export). Default's rows name `migration` as actor, never the operator.

**The migration lock** (`shared/migration_lock.py`, voc-aggregates `MIGRATION#lock` / `LOCK`, holder `job_id`): taken
by a conditional put while free (absent, released, or older than an hour), renewed, released, never deleted. M2 holds
it per page (the member pass for its whole pass), M3 from the freeze to the opening, a rollback for its run. Every
voc-retention run of the deployment's scope holds it from first step to last (`jobs/retention/migration_hold.py`):
it retries every 30 s, 26 times an invocation, up to 2000 waits, then fails by name; a daily window still blocked
completes `skipped: migration_lock`. A workspace's own erasure ignores it; memory's retention window does not take it.
A copy step yields to a waiting erasure before each page (`erasure_waiting`: rerun it).

**What is built.** M1, every M2 step, M3 (`run --apply --hold` and `resume --apply`), M4's rollback and discard.
Still refused: `freeze --apply` (`freeze_runs_with_the_cut_over`) and `run --apply`
without `--hold` (`run_apply_needs_hold`). `LIFT_UPGRADE_NOTES` (`migrate_cutover.py`) requires the newest CHANGELOG
release's upgrade notes to say a deployment-wide MCP token routed into default loses the agents tools
(`test_run_apply_lift_notes.py`, which also holds 8.00.00's upgrade notes to it). **Not built:** the cleanup command
(`expire_processed.py` is its first command); any rollback after writes open. **Waiting for the maintainers:** M2 or
M3 on a real deployment after the full rehearsal
([the three additions](#the-three-additions)), and the first real discard, `expire-processed` and cleanup
([what waits for the maintainers](#what-waits-for-the-maintainers)).

**Preconditions** (M1 checks them; each M2 step and M3 under its freeze check them again):
1. S0's check passes (`scripts/projects/switch_projects.py` `run_check`: registries' marker complete, no gap).
2. Every family with rows has its workspace form, guarded stores and an M2 step (`migration_families.py` `STEPPED`,
   `migration_quiet.py` `STEPPED_PREFIXES`).
3. `NOT_YET` (`api/projects_handler.py`) is empty and S12a's parts are in the release (`s12a`, `S12A_PIECES`).
4. No workspace but default holds the slug `default`.
5. No `PROJECT_ID#{id}` claim for a deployment project but default's own.
6. Quiescence ([below](#quiescence)).
7. The migration lock is free (M3's own holder passes).
8. The erasure reaches a `migrating` workspace (`shared/workspace_ids.py` `MIGRATING`, `ERASURE_REACHES`). Default's
   `created_at` is backdated to the feedback table's creation time, so an erasure's day walk reaches every copy; a
   restored table refuses (`first_day_unknown`); the feedback copy refuses an item older than default's first walk day.
9. The retention windows' row reads `stripped` ([below](#the-retention-windows-platform-home)).

M1 also checks `families_placed`, members, `review_links_and_forms` (an enabled form whose id is not `ff_` and 32 hex
refuses), `no_deleted_project_links`, `webhook_senders`, `stream_consumers_skip` and `projects_ttl_on`.

**The operator runbook.** Rehearse it end to end on a staged second deployment (`-c deploymentPrefix`) first. Run each
command as `.venv/bin/python scripts/workspaces/<command>` with `--prefix`/`--region`; dry run first, then `--apply`.
1. **Prepare.** Deploy with `-c enableProjectsTtl=true` (else `projects_ttl_on`) and, for a possible discard, the
   hard delete on (the default: do not pass `-c workspaceHardDelete=false`). Run `scripts/retention/move_windows.py`
   until it answers `already_moved`. Turn
   alerting on (Administration → System → Logs → Alerts): the alarms below exist only then.
2. **Dry run (M1).** `migrate_default.py --report PATH --wait 600` until it exits 0. Typical fixes: empty the
   dead-letter queues; run `scripts/projects/sweep_deleted_project_reviews.py`; resolve each account in neither group
   that owns rows ([the members](#the-members)); clear waiting import files ([the S3 prefixes](#what-moves-the-s3-prefixes)).
3. **Create default (M2b).** `migrate_copy.py create-default [--apply]`. Note default's id (the report,
   `MIGRATION#runs`). It is `migrating`: in the platform console, entered by nobody.
4. **With the engineering agents on** (the default; not with `-c engineeringAgents=false`): deploy with
   `-c migrationDefault=<d>` before the `engineering` and
   `engineering-agents` steps, which refuse until voc-retention carries `MIGRATION_DEFAULT_WORKSPACE`.
5. **Members (M2c).** `migrate_copy.py members [--apply]`.
6. **Copy (M2).** `migrate_copy.py <step> [--apply]` for each step after `members`, in the order `--help` lists them,
   rerun while it says `more_pages`, but `objects` before `feedback` and `radar-reviews` (as the M3 delta does), `board`
   after `projects`; `delta-gone` runs only inside M3. M2 deletes nothing; the deployment keeps serving. Then M1: ready.
7. **Before the cut-over.** Read the groups ([deployment.md](deployment.md), "The members default opens with"); plan
   the freeze for one full read of the copied bytes ([deployment.md](deployment.md), "The verify's objects: their cost
   and their stops"); hold an email intake older than 8.0.0 by hand ([the cut-over mark](#the-cut-over-mark)). The
   hold's alarm needs `scheduler:CreateSchedule`, `UpdateSchedule`, `DeleteSchedule` and `iam:PassRole` on its role.
8. **Cut over to the hold (M3, steps 1–6).** `migrate_cutover.py run --hold`, then `run --apply --hold [--hold-max S]`
   (default 3600, at most 14400): freeze, delta, verify, mark, routes, then stop held, default read-only and writes
   answering 503 ([quiescence](#quiescence), [counts, digests and checkpoints](#counts-digests-and-checkpoints),
   [the cut-over mark](#the-cut-over-mark)). A run that stops before the mark lifts its freeze; a dead run's freeze
   with no mark: `unfreeze [--apply]`. A delta stopped on `objects_gone` (`delta_source_gone`): `erase_gone_copies.py
   erase-gone-copies --delta <freeze_holder>`, then `--apply --legal-basis TEXT`, `erase-gone-status --job <eg_id>`,
   then run M3 again.
9. **Deploy during the hold** from the clean checkout: `-c workspacesNative=true`, `-c engineeringWorkspace=<d>`,
   `-c enableProjectsTtl=true` and every other recorded flag as `-c`; no edit to `cdk.context.json`; drop
   `-c migrationDefault`. Check default's reads.
10. **Open writes (step 7) or roll back.** `migrate_cutover.py resume [--apply]`: last check, counters (refused until the
    aggregator's stream is drained), `open_writes`, close. Act on `release_not_deployed`, `projects_switch_off`,
    `projects_ttl_on`, `hold_past_max`, `migration_lock` (rerun). Roll back instead (before step 7 began): delete the
    SSM record the hold's deploy wrote (`aws ssm delete-parameter --name /[<prefix>-]voc/projects/workspaces-native`),
    redeploy without `-c workspacesNative=true` (keep `-c enableProjectsTtl=true`; detection then finds an existing
    deployment with no record: off), then `migrate_rollback.py rollback
    [--apply]`. Past the hold's end only the rollback is left; once step 7 began only `resume` (`opening_begun`).
11. **After writes open.** The SSM record keeps the switch on for every later CLI deploy (recording `workspacesNative`
    in `cdk.context.json` is optional); move each webhook sender M1 named to
    `POST /webhooks/{plugin}/{d}` within 30 days; run `expire_processed.py expire-processed` (reviewed) from time to
    time; after 30 days (plus at most 30 for the review) the reviewed cleanup.

The rollback and the discard (before any mark) are in
[rollback, the 30 days, the cleanup and the discard](#rollback-the-30-days-the-cleanup-and-the-discard).

**Alarms and metrics:** `migration-hold-past-max` (`VoC` `MigrationHoldPastMax`: the hold past its end, `hold_unread`;
or `freeze_left_standing`, a freeze with no hold and no live lock holder, `freeze_unread`: see
[a hold past its end](deployment.md#a-hold-past-its-end), [a freeze left standing](deployment.md#a-freeze-left-standing));
`deployment-freeze-unreadable` (`DeploymentFreezeUnreadable`, `MalformedMark`: freeze or mark unreadable, or a
malformed mark); `workspace-delete-needs-operator` (a discard with no resume left); `email-intake-age` (a manual intake
hold never resumed); the intake DLQ. Metrics only, no alarm: `AgentHeartbeatDefaultPassSkipped` (no
`-c engineeringWorkspace` after the mark), `EmailDeferredFrozen`, `IngestorDeploymentMoved`, `ProductDocDeploymentMoved`,
the jobs' `*DeploymentFrozen` skips.

**Label index** (code comments cite these):

| Label | What it is now | Where |
|---|---|---|
| M0, M0b, M0c | This design; `default` reserved; the retention windows' platform home | `shared/workspace_ids.py`, `scripts/retention/move_windows.py` |
| M1, M1a | The dry run; its preconditions part | `migrate_default.py` |
| M1b-1…4 | Rows placed in families; quiescence, schedules, S3 prefixes; members, tokens, links, forms, senders; room votes counted, design system a blocker | `migration_families.py`, `migration_quiet.py`, `migration_people.py` |
| M2, M2a | The copy, one step a run; stream consumers skip its writes | `migrate_copy.py`, `shared/migration_writes.py` |
| M2b, M2c, M2d, M2e, M2f | `create-default`, `members`, `runs` (and the engine), `settings`, `forms` | `migrate_copy.py`, `migration_copy.py` |
| M2g1, M2h1, M2g2, M2h2 | The erasure reaches the object and the item copies; `objects` (`raw/`, `silver/`), `feedback` | voc-retention; `migration_objects.py`, `migrate_copy.py` |
| #3, #4, #5, #6 | The copy steps `memory`, `conversations`, `objectives`, `participants` | `migrate_copy.py` |
| P1–P5, B5, E1–E3 | `projects`/`project_links`, row objects, `docshares`, `library`, the library's project link (P5, open); `feature-boards`; `engineering`, `engineering-objects`, `engineering-agents` | `migrate_copy.py` |
| Additions 1–3 | The erasure reaches both copies; the full rehearsal; objects copied as they were | [the three additions](#the-three-additions) |
| M3s-1…6 | Jobs skip the deployment under the freeze row: ingestion ticks, Radar scan, memory scanner and retention, brief dispatch, agents' heartbeat, cost and adoption rollups | `shared/migration_freeze.py` `deployment_frozen` |
| M3-1, M3-2 | The freeze's engine and `unfreeze`; the deployment's writes answer 503 under the freeze | `migrate_cutover.py` `freeze_step`; `shared/deployment_freeze.py` |
| M3-3, M3-3b | `run`: freeze, delta, counts in one hold; the delta pass, delta-gone, the verify, step 7's last check | `migrate_cutover.py`, `migration_m3_checks.py`, `migration_readback.py` |
| M3-4 | The mark (step 4) and the routes (step 5) | `migrate_mark.py`, `migration_routes.py` |
| M3-5, M3-5a | The opening and its close (step 7); `open_writes` | `migrate_opening.py`, `migrate_close.py`, `migrate_open_writes.py` |
| Slices A–E, C1–C3 | The route split, precondition (e4): A Python APIs, B projects seam and switch, C1 scheduled jobs reading the mark, C2 S3 objects outside `ws/`, C3 email, D stream, plan step and MCP, E the web app | [the cut-over mark](#the-cut-over-mark) |
| Pieces 5c-1, 5c-2, 5d-1 to 5d-3 | The rollback's tokens and members, the composed checks, their wiring | `migration_wiring.py`, `migration_rollback_compare.py` |
| M4 | Rollback, the 30 days, cleanup, discard | `migrate_rollback.py`, `migrate_discard.py`, `reviewed_run.py`, `expire_processed.py` |

Also here: `retention_tools.py` (the counters' typed imports of `scripts/retention/rebuild_aggregates.py`), and two
upgrade steps ([upgrading](#upgrading)): `enable_all_plugins.py` and `plans_registry_backfill.py`, and
`orphan_members.py` (the memberships of accounts that are gone, [invites](#invites)).

### The retention windows' platform home

A source's window and its legal basis are the platform's setting, not any workspace's data: voc-aggregates
`PLATFORM#retention` / `config` (`shared/retention_defaults.py`), with `windows` (`{id, retention_days,
retention_legal_basis}`) and `state` (`written`, then `stripped`). Every workspace's items take it, default's included.
- **Route:** `GET`/`PUT /settings/retention-windows` (`shared/retention_windows_routes.py`): the deployment's admins
  acting as themselves, no `X-Workspace-Id`, never a delegated caller. Since 8.00.00 (review retention-06 #1) the PUT,
  once the deployment has any workspace (one keys-only Query of the `WORKSPACES` listing, a row of any status), also
  needs a platform admin: the token's `platform-admins` group, then the live check (`shared/platform_admin_gate.py`);
  the windows decide what voc-retention deletes in every workspace. Before the first workspace the deployment's admins
  save them, as before; the read stays theirs. A workspace profile refuses both window fields.
- **Absent is not empty.** Absent means not moved yet and every reader refuses (a retention run fails by name;
  `cached_source_profile_strict` answers a redact or summary-only source with no window and refuses one allowing
  personal data with a retried 503). Empty means no window.
- **The upgrade step** `scripts/retention/move_windows.py` (dry unless `--apply`), once every function reading
  voc-aggregates carries the release (`code_not_live`): writes the row (`written`), waits 15 minutes plus the profiles'
  cache, then strips the window fields from `SETTINGS#sources` and marks `stripped` in one transaction. Retention
  deletes only under `stripped`.
- **Born on workspaces** (the switch on at the first deploy): the row is written `stripped` and empty at that deploy
  (`lambda/custom_resources/retention_defaults_born.py`, `RetentionDefaultsSeed`); older profiles restored there are
  refused (`windows_in_profiles`): `PUT /settings/retention-windows`, then save the profiles.
- **The migration never moves or cleans up the row.** `SETTINGS#sources` copies into default without the window
  fields and with `default_pii` explicit (stored value, else `allow`); `AUDIT#source_default` stays.

**The two lists** (`lambda/shared/test/test_window_readers_pinned.py` fails on a file naming a window in neither).
Readers and writers of a window, switched to the platform row: `lambda/shared/source_profiles.py`
(`with_platform_window`), `lambda/shared/source_policy.py` (`archive_mode`), `lambda/shared/raw_copy.py`,
`plugins/_shared/raw_original.py`, `lambda/shared/ingest_archive.py` (`upload_profile`),
`lambda/api/manual_import_handler.py`, `lambda/api/feedback_form_handler.py` (the form import),
`lambda/jobs/retention/handler.py` (`load_windows`), `lambda/jobs/retention/form_tests.py`, `lambda/shared/retention.py`
(`retention_cutoffs`), `lambda/api/settings_handler.py` (`/settings/sources`), `lambda/shared/retention_defaults.py`,
`lambda/shared/retention_windows_routes.py`, `scripts/retention/move_windows.py`,
`lambda/custom_resources/retention_defaults_born.py`, `frontend/src/api/sourceProfilesApi.ts` and
`frontend/src/components/SourcesManager/` (`SourcesManager.tsx`, `SourceProfileEditor.tsx`, `RetentionWindowsEditor.tsx`,
`sourceDraft.ts`, `piiPolicy.ts`).
Callers that read no window (ids, names, PII policy, restriction, Radar brand) or only name the field:
`lambda/api/users_handler.py`, `lambda/api/radar_handler.py`, `lambda/jobs/radar_scan/handler.py`,
`lambda/briefing/radar_cards.py`, `lambda/shared/prompt_labels_store.py`, `lambda/processor/handler.py`,
`lambda/shared/category_gate.py`, `lambda/api/data_explorer_handler.py`, `lambda/shared/feedback_field_edits.py`,
`plugins/_shared/source_policy_gate.py`, `lambda/shared/legal_basis.py`, `lambda/shared/radar_brands.py`,
`lambda/conftest.py`, `lambda/custom_resources/source_policy_default.py`, `scripts/workspaces/migrate_copy.py`,
`lambda/jobs/category_reprocess/pii_replay.py` (8.00.00: a raw replay's PII policy).

### What moves: the row families

Every key attribute is rewritten (`shared/ws_repo.py` `PARTITION_ATTRIBUTES`) and every attribute holding a deployment
object key or URL; M1 refuses one no rewrite lists. Items are written only if absent; each family is checked by count
and per-partition digest ([counts, digests and checkpoints](#counts-digests-and-checkpoints)). The families are the
workspace delete's (`jobs/workspace_delete/test/families.py`).

| Family | Table | The deployment's keys → default's | Copied by |
|---|---|---|---|
| Feedback items and their indexes | voc-feedback | `SOURCE#{s}` / `FEEDBACK#{id}`, `gsi1pk`…`gsi5pk` → `WS#{d}#…` (`feedback_key`, `date_pk`…`channel_pk`); `s3_raw_uri` → `ws/{d}/raw/…` | `feedback` |
| Counters | voc-aggregates | `METRIC#…` → `WS#{d}#METRIC#…`: rebuilt from default's items at the opening (`migration_counters.py`; `stream_not_drained`, `counters_differ`; drift noted `counters_drift`) | the opening |
| Settings | voc-aggregates | `SETTINGS#{kind}` → `WS#{d}#SETTINGS#{kind}`; `sources` without windows, `default_pii` explicit | `settings` |
| AI-model picks (8.00.00) | voc-aggregates | `SETTINGS#model` → `WS#{d}#SETTINGS#model`; the deployment's row is kept as every workspace's floor (the cleanup neither verifies nor deletes it) | `model-picks` |
| Engineering settings (8.00.00) | voc-agents | `SETTINGS#engineering` / `HARD_CAP`, `ROLE_MODELS`, `JUDGEMENT_FABLE` → `WS#{d}#SETTINGS#engineering`, its registry row `WS#{d}#AGENT_REGISTRY` / `ENGINEERING#engineering` first (default's delete and export read it); (stream A4) the setup guide's `SETTINGS#engineering_setup` / `config` → `WS#{d}#SETTINGS#engineering_setup`, registered first as `ENGINEERING#engineering_setup`; the Kiro key's rows stay the deployment's (the partition's `LOG#` history: the next row) | `engineering-settings` |
| Engineering audit trails (8.00.00) | voc-agents | `AUDIT#engineering`, `AUDIT#engineering#connections`, `AUDIT#engineering#settings#{which}` → `WS#{d}#AUDIT#engineering…`, each put only if new, as they are (default's export reads the connections' audit and the settings' history there; listed nowhere, kept by default's delete); and (stream A4) the settings' history written before 8.00.00, `SETTINGS#engineering` and `SETTINGS#engineering_setup` / `LOG#…` → `WS#{d}#AUDIT#engineering#settings#<which>`, its sort key as it is; the agents' pause and resume history since 8.00.00, `AUDIT#agent#<id>` → `WS#{d}#AUDIT#agent#<id>` (family `agent_audit`; the history written before moves with its agent); the originals are kept for good (an audit row is never removed). Since stream R3A a copy names who by their Cognito sub alone: a settings history row's `by` and an engineering write's `actor` (a username before 8.00.00, which can be an address) become the sub of the account that has it, looked up in the user pool (`scripts/workspaces/migration_audit_people.py`), or are left off the copy when no account has it; `by_name` and `username` are never copied; the original keeps what it was written with, in the deployment's own partition, which is no guarded one (no erasure walk rewrites a settings history row's `by` yet: TENETS.md's gaps) | `engineering-audit` |
| Runs, imports and learned methods | voc-aggregates | `SOURCE_RUN#`, `SCRAPER_RUN#`, `CIRCUIT#`, `IMPORT_RUN`, `IMPORT_RUN#{id}`, `WEB_REVIEWS#METHODS` → under `WS#{d}#` | `runs` |
| Plugins, credentials and watermarks | secret, voc-workspaces, voc-aggregates, voc-watermarks | the ceiling (`ENABLED_SOURCES`), credentials, config lists, `{plugin}#{key}` → `PLUGIN#{plugin}` / `WS#{d}`, `/voc/ws/{d}/credentials/{plugin}` (decision 19), `WS#{d}#PLUGIN_CONFIG`, `WS#{d}#{plugin}#{key}` + `WS#{d}#WATERMARK_KEYS` | `plugins`, `watermarks` |
| Design-tool tokens; Radar Exa key | SSM `/voc/design/integrations` (8.00.00; the secret `voc/design-integrations-<account>-<region>` before, copied once by the deploy); SSM `/voc/radar/exa-api-key` | → SSM `/voc/ws/{d}/credentials/_design_tools`; `/voc/ws/{d}/credentials/_radar_exa` (compared by digest, never printed) | `design-tools`, `radar-exa` |
| Feedback forms; Prototype pins | voc-aggregates, voc-workspaces | `FEEDBACK_FORM` (`FORM#`, `FORMREV#`, `FORMSETTINGS#`, `FORMFUNNEL#`, `FORMREPORT#`), `FEEDBACK_FORM_TEST`, `PINS#{form}` / `PIN#{pin}`, `PIN_FORM_IDS` (8.00.00) → `WS#{d}#…`; at M3 a `FORM#{id}` / `META` lookup naming default | `forms` |
| Memory | voc-memory | `MEM#company`, personal, `MEMSTATUS#`, `MEMCURSOR`, `MEMIMPORT`, `MEMEVT#` → `WS#{d}#MEM…` | `memory` |
| Conversations | voc-conversations | `USER#{sub}` / `CONV#{id}` → `WS#{d}#USER#{sub}`, owners (members only) in `WS#{d}#CONVERSANTS` | `conversations` |
| A person's category access; A person's own objectives | voc-aggregates | `CATEGORY_ACCESS` / `USER#{sub}` → `WS#{d}#CATEGORY_ACCESS`; `USERCTX#{sub}` / `config` → `WS#{d}#USERCTX#{sub}`, in `WS#{d}#USERCTX_SUBS` | `category-access`, `objectives` |
| Projects; Comment threads | voc-projects | `PROJECT#{id}` and children, `DOCUMENT_VERSIONS#…`, `PROJECT_IDS`, `DCOMMENTS#{project}#{series}`, `COMMENT_SERIES_IDS` → default's scope, `WS#{d}#PROJECT_IDS`, a `PROJECT_ID#{id}` / `CLAIM` naming default (a claim naming a workspace not `active` reaches nothing) | `projects` |
| Review links | voc-projects | `DOCSHARE#{id}` / `META`, `DOCSHARE_IDS` → `WS#{d}#…`; at M3 `DOCSHARE#{id}` routes to default | `docshares` |
| Participants | voc-participants | `LIST#`, `PERSON#`, `EMAIL#`, `LISTS`, `PEOPLE`, a project's links → `WS#{d}#…` in `WS#{d}#PARTICIPANTS` | `participants`, `project_links` |
| Documents Library | voc-projects | `LIBRARY`, `LIBRARY_CHUNKS#{item}` → `WS#{d}#…` | `library` |
| Agents and workflows | voc-agents | `AGENT#`, `WORKFLOW#`, `RUN#` → `WS#{d}#…` in `WS#{d}#AGENT_REGISTRY`; an agent on is copied off (`migration_enabled`), turned on at the opening; the seed markers `AGENTSEED` / `META` → `WS#{d}#AGENT_REGISTRY` / `SEED#autonomous-product` and each engineering agent's `AGENTSEED#<slug>` / `META` → `SEED#<slug>`, create-only, so default seeds none of them again, an archived one included (8.00.00) | `agents`, `agent-runs` |
| The assistant's plans (8.00.00) | voc-agents | `PLAN#{id}` / `META` with no `workspace_id`: stamped default in place, `WS#{d}#AGENT_REGISTRY` / `PLAN#{id}` first (a plan is listed and read only in its approval's scope); steps and events unchanged | M3 |
| The morning brief (8.00.00) | voc-aggregates | `BRIEF#{sub}` / `{day}` → `WS#{d}#BRIEF` / `USER#{sub}#{day}` (with `day`); `BRIEFSUB` / `USER#{sub}` → `SUB#{sub}`; `USERCTX#{sub}` / `briefing` → `PREF#{sub}`; the citation index `BRIEFCITE` / `{id}#{brief key}` → `WS#{d}#BRIEFCITE` / `{id}#{default's brief sk}` (`brief_citations`, 8.00.00 W7b; the step refuses until voc-retention's backfill of the index is done, `brief_citations_not_indexed`); the org layers `BRIEFORG#` are rebuilt by default's builder | `briefs` |
| The conversations' and memories' citation index (8.00.00, W7b item 6) | voc-aggregates | `CONVCITE`, `MEMCITE`: not copied (`review_citations`, rebuilt); the `conversations` and `memory` steps restart voc-retention's walk (`CITEINDEX` / `review_copies`, kept), which indexes default's copies there, and a memory's copy loses its `citations_indexed` and `cited_feedback_ids` | `conversations`, `memory` |
| Radar | voc-radar, voc-aggregates | `SETTINGS#radar` (`config`, `brands`, `version`), scans, releases, brands, reviews → `WS#{d}#…` in `WS#{d}#RADAR_OWNED` (`radar_scan_running` refuses) | `radar`, `radar-reviews` |
| The deployment's webhook address; MCP tokens and grants | (a route); voc-projects | `POST /webhooks/{plugin}` delivers into default with default's secret; `MCPGTOKEN` / `TOKEN#{id}` with no `workspace` stamped default in place | M3 |
| The participants' asks | voc-participants | `ASK#{id}`, `RCPT#`, mirrors `PERSON#{p}` / `ASK#{id}` → `WS#{d}#…` | `participant-asks` |
| The participants' tokens | voc-participants | `TOKEN#{sha}` / `RESPONSE`, `UNSUB`: `workspace_id` stamped, `WS#{d}#PARTICIPANTS` / `TOKEN#{sha}` first | M3 |
| Feedback boards (B5) | voc-feature-requests | `BOARD#`, `SLUG#`, `BOARDS#SEEDED`, `FR#` → `WS#{d}#…`, `WS#{d}#BOARDS`, `WS#{d}#FRS`; `board_audience` rebuilt | `feature-boards` |
| The members | Cognito `admins`, `users` | → `MEMBER#{sub}` in `WS#{d}`, `USER#{sub}`, audited in `AUDIT#WS#{d}` | `members` |

**Also moved:** the participants' settings (`participant-settings`), the prioritization board (→
`WS#{d}#PRIORITIZATION`, `board`), the company persona library (`company-personas`), the email intake's caps, counters
and dedupe rows (`email-intake`, `email-intake-dedupe`), and, with the engineering agents on (the default),
voc-engineering's literal
`WS#default#…` rows and voc-agents' `CONNECTIONS#default…`, `ISSUE_RUN#default`, `ISSUE_TRIAGE#default`.
**Not copied, counted** (they expire): `LOGS#`, `FAILURES#`, `DCRATE#`, `PRODUCTURL#`, `PRODUCTFILE#`, `PRODUCTX#`,
`FORMSESSION#`, `FORMDRAFT#`, `FORMREPORTRATE#`, `RUNCANCEL#`, voc-idempotency, voc-jobs (`ASSIST#`), `MANUAL_IMPORT#`,
`SENDCOUNT#`, the boards' `RATE#` (`feedback_board_rates`), the room votes, the agent decision emails' send guards
`AGENTMAIL` / `SENT#…`, `DAY#…` (`agent_decision_mail_guards`, 8.00.00 G258), the daily aggregates reconciliation's
`AGGREGATES_CHECK` rows (8.00.00). **Rebuilt:** counters (their index partitions, the deployment's `COUNTERS` and a
workspace's `WS#{ws}#COUNTERS` on `gsi2-by-workspace-counter`, are values on the counter rows, not rows), `board_audience`,
`ADOPTION#ROLLUP`, the brief's org layers (`BRIEFORG#`). **Kept, never moved or cleaned up:** the audit trails and tombstones (`AUDIT#…`, `MCPAUDIT#…`; D4),
`JOB#erasure`, `JOB#category_reprocess`, the cost history, the registries' marker, the switch row, the freeze row,
`MIGRATION#mark`, `MIGRATION#runs`, `PLATFORM#retention`, `EMAIL_INBOX#{local}`, the layout backfills' progress
`LAYOUTBACKFILL` (`layout_backfills`, 8.00.00 G113), the JSON uploads' recorded sources `UPLOAD_SOURCE`
(`json_upload_sources`, 8.00.00 G92),
`AGENTS_ON` (`agents_on`), the briefs' citation backfill row `BRIEFINDEX`
(`brief_index`), a workspace's runs' routing rows `RUN_SCOPE#` / `RUN_SCOPES` (`engineering_routing`), `PLANCAP#` and every plan row but its stamp
(`plans`), `USERFLAGS#` (`person_flags`), `MCPGTOKEN` / `CREATOR#…`,
`MCPTOKEN` (deleted, each recorded, by `scripts/mcp_tokens/delete_retired_tokens.py` since 8.00.00: docs/mcp.md), a
person's agent decision email opt-in `AGENTMAIL` / `USER#{sub}` (`agent_decision_mail`, 8.00.00 G258: the deployment's
agents move into default, where each person turns it on again in their own `WS#{d}#AGENTMAIL`), the leases
`LEASE#<name>` / `LEASE` (`leases`, 8.00.00: the administrators' changes and the shared secret's saves,
shared/leases.py; a holder token and times only).
**The voice sessions:** `VOICE#{session}` / `SESSION` stays; its pointer moves with the project; at M3 a
row naming no workspace whose pointer default holds gets default's `workspace_id`.
**Blockers** (M1 refuses): `SETTINGS#design_system` and its `REF#{id}` rows, other `SETTINGS#radar` sort keys,
`engineering_other`, the pending registry `ENRICH_PENDING` (`enrichment_pending`, 8.00.00: reviews stored pending on a
Bedrock outage, and the re-enrich pass's lease; wait for the hourly pass to empty it,
[processing-pipeline.md](processing-pipeline.md#reviews-stored-pending-on-a-bedrock-outage-80000)), and any unplaced
row (since stream A4 no form the code writes is unplaced: `SETTINGS#engineering_setup` moves, its `config` with the
engineering settings and its `LOG#` history with the engineering audit trails; any other sort key there refuses).
`scripts/workspaces/migration_families.py` holds every key form with its family and kind (moves, rebuilt, not copied,
kept, blocker); the longest partition form wins, then one naming its sort key; a workspace's row is never counted.

### What moves: the S3 prefixes

| The deployment's prefix | default's prefix | Copied by |
|---|---|---|
| `raw/`, `silver/` | `ws/{d}/raw/`, `ws/{d}/silver/` | `objects` |
| `projects/{id}/product_docs/`, `prototypes/{id}/` (no draft), `avatars/…` | under `ws/{d}/` (`product_docs_prefix`) | `projects`, `company-personas` (row objects) |
| `library/{item}/`, `memory-imports/` | `ws/{d}/library/{item}/`, `ws/{d}/memory-imports/` | `library`, `memory-imports` |
| the import bucket's `processed/` | `ws/{d}/processed/` | `import-processed` (an archived file stops it until restored) |
| the engineering bucket's `ws/default/…` | `ws/{d}/…` | `engineering-objects` |

- Each copy is a GET then a PUT with `If-None-Match: *`, never a CopyObject (`DenyRawWritesWithoutIfNoneMatch`); a 412
  means already copied, then compared. It keeps headers, user metadata, tags and the KMS key, checked by full-object
  SHA-256 and a header digest (addition 3). Only current versions are copied. M1 counts each top-level prefix;
  `scratch/` is not copied; `company-context/`, other `projects/` objects and the inbound email bucket refuse.
- **No import file may be waiting** (`migration_quiet.py` `import_files_waiting`): a `.csv`, `.json` or `.jsonl` waits
  unless its newest S3 import run (`IMPORT_RUN`, `method` `s3`) started at or after its `LastModified` and completed
  with no error; in `processed/`, a file changed within the 7-hour retry window. Remedies, keeping its folder: import
  again at its own key (`POST /s3-import/reprocess`, or `aws s3 cp s3://<b>/<key> s3://<b>/<key> --metadata-directive
  REPLACE`, 7 hours after a failed run); rename a failing file `<file>.held`; delete only one known ingested
  (`DELETE /s3-import/file/{key}`). Never move it to another folder: its rows would come back as new.

### The members

- `admins` become default's admins, `users` its editors (an account in both, once, as admin); a read-only group, where
  one was added, maps to viewer. `platform-admins` and `e2e` grant nothing by themselves (no bypass). A disabled
  account gets its membership and still cannot sign in. M1 refuses with no enabled admin to be.
- **An account in neither group** (decision 23) is not made a member. If it owns deployment rows (`USER#{sub}`,
  `MEM#user#{sub}`, `USERCTX#{sub}`), M1 and M2 refuse until it is resolved: invite it or leave it out. A left-out
  account's rows stay in the old keys (an erasure and its own export reach them) and the cleanup has not ended until
  it is resolved or erased.
- **The pass** (`migrate_copy.py members`): under the lock for the whole pass (renewed every 25 adds), each member
  added by `shared/workspace_members.py` `add_migration_member` (audit row in `AUDIT#WS#{d}`, `via` `migration`, then
  `MEMBER#` and `USER#` in one transaction while default is `migrating`); no notice; a rerun adds who is missing
  (refusals: `role_differs`, `membership_rows_inconsistent`, `default_not_migrating`). Each member's `USER#{sub}` /
  `WS#{d}` row carries `migration_pending`, which keeps default out of "my workspaces" (`list_my_workspaces`) until
  the opening's `open_writes` clears it.
- **M3's delta settles default to the groups as they are** (`remove_migration_member`, `set_migration_role`), each
  audited and named by sub (`members_removed`, `members_roles_set`, `members_raised_to_admin`); `members_changed` and
  `members_no_admin` refuse. Afterwards the groups grant nothing in default: later accounts join by invitation.
- Deleting default's only admin through the users API is refused with the 409 naming "Default": add another first.
  A project naming someone who will not be a member keeps the entry and grants nothing (S2's rule 1).

### Counts, digests and checkpoints

**The walk.** A copy step (`scripts/workspaces/migrate_copy.py <step>`, engine `migration_copy.py`) reads its table in
strongly consistent Scan pages of at most 5,000 items, leaving out only a workspace's items (`WS#ws_` + 26 characters).
Every other item is sorted into its family by key; one no family matches stops the step. Registries and indexes
(`PROJECT_IDS`, `TYPE#PROJECT`, `DOCSHARE_IDS`, `COMMENT_SERIES_IDS`) are read by Query too and must agree. Without
`--apply` a step only counts. M2 deletes nothing.

**The writes.** `copied_item` puts the table's partition attributes under `WS#{d}#` (`table_keys`, from
`migration_families.py` `KEY_ATTRIBUTES`) and adds `migrated_from` and `migrated_at`, which no digest reads. Each put is
put-if-new; a refused one is compared (`canonical`): equal is `already`, the migration's own copy of a source changed
since is `changed` (left for M3's delta), anything else stops the step (`family_differs`). Listing rows and registries
(`LISTINGS`, `LISTING_TABLES`; `PROJECT_IDS` with its claim, `DOCSHARE_IDS`) are put first, counted `listed` /
`listed_already`, so default's hard delete finds every copy after any stop. An item in default is the migration's only
while its digest equals the one recorded at its write (an object: its ETag); anything else is never overwritten or
deleted by the migration.

**Stream consumers.** `shared/migration_writes.py` `is_migration_write` is the one place that names `migrated_at`: a
record whose new image carries a `migrated_at` different from its old image's is the migration's; a REMOVE never is.
The aggregator skips such records (`AggregatorMigrationWritesSkipped`); M1 checks the rule (`stream_consumers_skip`).
So code that copies a feedback item whole to a new key must drop `migrated_at`, and M3 bumps default's `data_version`
(`WS#{d}#METRIC#meta`) after the counters' rebuild, when writes open.

**The migration key.** Every stored digest is an HMAC-SHA-256 (`keyed_digest`) under a data key the first copy step
makes: KMS generates it under `VocKmsKey` (encryption context `purpose` = `voc-migration-digests` and default's id),
kept only wrapped at `WS#{d}` / `MIGRATION#key`. Credentials (plugin secrets, token hashes, a `DOCSHARE#{id}` link
secret) are never stored as a digest: a row holding one is digested without it and its credential compared in memory,
during M3 only. The cleanup or the discard destroys the key with the records.

**Checkpoints.** One row per table and step, `WS#{d}` / `MIGRATION#{table}#{step}` in voc-workspaces: the Scan cursor,
each family's counts, pages walked, release, time. Beside it one digest record per page and family
(`…#digests#{page}#{family}`), written before the checkpoint. A rerun resumes from the row and redoes a page whole. The
operator is named only in `MIGRATION#runs`. These rows are secret: never printed or logged (a report names a partition
by family and a keyed hash), reached by an erasure by email, deleted by the cleanup or the discard.

**Counts.** Per family, read = copied + already + changed (+ not copied, with reasons); per registry, its ids equal the
partitions copied. Object walks count `objects_already`, `objects_changed`, `objects_missing`, `objects_removed`; M1 and
M2 also count the rows holding a person's data.

**The lock.** Each page runs under the migration lock (`shared/migration_lock.py`), taken and released per page;
`plugins`, `design-tools`, `radar-exa` and the board audience hold it once and re-read default's `META` under it
(`default_not_migrating`). A step yields to an erasure that marked the lock within `WANTED_FOR` (two minutes):
`erasure_waiting`. The daily retention window (04:15 UTC) marks it too: rerun after the window; it resumes.

| Outcome / refusal | Meaning | What to do |
|---|---|---|
| `more_pages`, `page_cap` | `--max-pages` ran out (a dry run or registry read refuses `page_cap`) | Rerun (it resumes) or raise `--max-pages` |
| `erasure_waiting`, `migration_lock` | An erasure or another holder wants or holds the lock | Rerun once it ends |
| `checkpoint_moved` | Another run of the step moved the checkpoint; nothing written | Run one copy of the step at a time |
| `lock_released: false` | The release failed | The lock goes stale after `STALE_AFTER` (an hour), or rerun |
| `family_differs`, `registry_differs`, `object_differs`, `plugin_differs`, `design_tools_differs`, `radar_exa_differs` | Default holds something the migration did not write | Find the writer; never overwritten. A `processed/` file archived again under a copied name: delete default's copy and rerun |
| `object_archived`, `processed_archived: N` | `processed/` files in GLACIER | Restore them (hours), then rerun; run the dry run first |
| Data-shape refusals (`orphan_*`, `unregistered_*`, `malformed_*`, `unknown_*`, `*_mismatch`) | A row the family's rules cannot place | Fix or remove the named deployment row (some reports name it, `row`), then rerun |

**The steps.** `COPY_STEPS` (a table walk each) and `STEP_RUNS` (`plugins`, `design-tools`, `radar-exa`, `objects`,
`engineering-objects`, `memory-imports`, `import-processed`, `delta-gone`) list them; what each family becomes is in
[the row families](#what-moves-the-row-families) and [the S3 prefixes](#what-moves-the-s3-prefixes). Operator points:
- Order: `members` before `conversations` (`owner_not_member`); `objects` before `feedback` (`objects_not_done`);
  `design-tools` before `radar-exa`. `objects` pages stop at 1,000 keys or 1 GiB; `raw/s3_import/` stays, counted.
- `plugins` enables every plugin of the ceiling in default (`enable_migration_plugin`). Open decision: a plugin the
  deployment had switched off with credentials set runs in default after M3.
- The secret steps never report a value (`would_write`, `key_set`); M3's delta puts again what the deployment changed
  and clears what it removed (`recopied`, `cleared`). `import-processed` stamps each copy with its source's date
  (`voc-source-uploaded`); after the cut-over `scripts/workspaces/expire_processed.py` deletes it on that date. Each
  copy is also put with the tag `voc-import-archived=true` (8.00.00), which the import bucket's Glacier rule reads (no
  prefix rule names `ws/{d}/processed/`); the tag is left out of every compare, so a copy made before it stays `already`.

**Erasure reach (addition 1).** While default is `migrating`, every erasure also reaches default's copies (items,
objects, form test responses, sender counters: `shared/retention.py` `erase_filter`, `migration_copy_key`); M3 keeps it
after the mark until the cleanup or the discard. A run counts both copies (`deleted_items`, `deleted_workspace_items`).

**The verify (M3, under the freeze).** `migration_verify.py` compares, per table and family, the multiset of keyed
digests M3's delta pass recorded with default's items read back (`rows_differ`: missing and extra counts, never a key),
the project registry and claims (`projects_differ`), the members against the pool's groups (`members_differ`), the
one-record steps (`settings_differ`, `plugin_record_stray`) and gone sources (`objects_gone`); `migration_readback.py`
reads every copied object back whole (`objects_differ`). Also `delta_not_done`, `lock_lost`, `no_migration_key`. A copy
past its `ttl` is not judged; one swept between delta and verify reads missing: run M3 again later (usually within two
days). Counters are rebuilt (`migration_counters.py`: `counters_differ`, `stream_not_drained`; `drift` is a note). A
refusal before the mark lifts the freeze; the fix is a new delta pass.

**Known gaps.** A projects page (up to 5,000 rows) copies its objects under one hold with no byte cut; a page stopped
between its objects and its rows leaves copies no row names until the rerun. Unapplied prototype drafts cannot be
applied after the mark. `lambda/agents/artifacts.py` and `lambda/api/product_context.py` still read the deployment's keys.

### Quiescence

M2 steps start, and M3 freezes, only while nothing of the deployment runs. M1 check 6 (`scripts/workspaces/migrate_default.py`,
reader `migration_quiet.py`) refuses and exits 1 naming what runs:
- **Work** (`quiescence_work`, `WORK`): `jobs` (voc-jobs `STATUS#pending` / `STATUS#running`), `agent_runs`
  (`RUNS_ACTIVE`), `plans` (approved or running), `product_extracts` (a held `PRODUCT_EXTRACT` lock), `product_docs`
  (`pending` / `extracting`), `memory_imports`, `erasures` (`JOB#erasure`, source locks), `reprocess`, `runs` (source,
  scraper and manual import runs), `executions` (`voc-document-workflow`, `voc-research-workflow`, `voc-agent-run`),
  `import_files` (files waiting in the import bucket's source folders), `scheduled_runs`, `job_runs`,
  `engineering_runs`, `voice_sessions`. Running work is counted, never read.
- **Queues** (`queues_empty`): every SQS queue of the stacks, visible, in flight and delayed. The failure queues
  `voc-processing-dlq`, `voc-aggregator-stream-failures`, `voc-memory-extract-dlq`, `voc-briefing-dlq` and
  `voc-api-async-failures` must be found; `voc-ingest-schedule-dlq`, `voc-email-intake-dlq` and `voc-engineering-dlq`
  count when present. A message names no workspace and is never mapped to default: redrive it while the deployment serves.
- **Schedules** (`schedules`): every rule that is on must skip the deployment's branch or be cleared otherwise.

`--wait` (at most 3,600 s) samples every 30 s until quiet; a kind that read zero is read once more before quiet is
judged. A stream's backlog and Lambda's async queue are not read; M3's freeze settles them.

**Run rows.** A scheduled ingestor run records `SCHEDULED_RUN#{plugin}` / `{started_at}#{run id}` before it fetches
(M1 counts a `running` row started within 30 minutes; a workspace's own, `WS#{ws}#SCHEDULED_RUN#{plugin}` since 8.00.00,
is never counted). Every other scheduled job writes `MIGRATION#job_runs#{job}` /
`{job}#{request id}#{random}` in voc-aggregates before it reads the freeze and marks it ended after
(`lambda/shared/scheduled_runs.py`): one partition per job since 8.00.00, so IAM holds each job's put to its own rows
(M1 still reads the shared `MIGRATION#job_runs` of before, whose rows count 15 minutes at most). A row counts while not ended, before `ends_by`, never past start plus `MAX_RUN` (15
minutes), and not while a retention window marks it `waiting_since` (sleeping for the lock).

**The email intake under the freeze.** Under M3's own freeze an intake that reports 8.0.0 or later decides no
email; its queue is left out of `queues_empty` and its waiting count shown. After a refusal under the freeze that held
mail stays invisible for up to 90 minutes: wait until the intake queue reads empty before the next run.

**The scheduled jobs.** The freeze row is `MIGRATION#freeze` / `freeze` in voc-workspaces (`shared/migration_freeze.py`),
read strongly consistent; a failed read raises. After the mark every skip but the cost rollup's also reads the mark
(`shared/migration_mark.py` `deployment_branch_closed`; any mark row closes the branch). Each skip counts
`*DeploymentFrozen`; results say `deployment_frozen` or `deployment_moved`.

| Job (rule) | While frozen | Deployment's branch after the mark | Default after the mark |
|---|---|---|---|
| Plugin ingestion ticks (`Schedule<Plugin>`) | deployment skipped; workspaces run | skipped (`deployment_moved`) | one of the fan-out's workspaces (`PLUGIN#` rows) |
| Retention window, 04:15 UTC (`RetentionWorkerRetentionSchedule`) | deferred by the lock M3 holds (`skipped: migration_lock`) | not a skip: the old keys are swept (addition 1) | platform retention defaults over default's items |
| Radar scan, 05:45 UTC (`RadarScanWorkerRadarScanSchedule`) | deployment's brands skipped | skipped | default's brands |
| Memory scanner, 15 min, and retention, 03:15 UTC (`MemoryWorkersMemoryScannerSchedule`, `…RetentionSchedule`) | deployment skipped | skipped | default's memories |
| Briefing dispatch, 15 min (`BriefingWorkerDispatchSchedule`) | deployment skipped; workspaces run | skipped (`deployment_moved`) | one of the dispatch's active workspaces (its `WS#{ws}#BRIEF` subscribers; default's copied by `briefs`) |
| Agents' heartbeat, 15 min (`AgentRuntimeAgentHeartbeatSchedule`) | skipped | skipped; default's pass needs `-c engineeringWorkspace` = the mark's `migrated_to` | default's agents |
| Adoption rollup, 03:05 UTC (`AdoptionRollupWorkerAdoptionRollupSchedule`) | skipped | skipped (rebuilt for default) | default's |
| Daily aggregates reconciliation, 04:20 UTC (`AggregatesCheckWorkerAggregatesCheckSchedule`, 8.00.00) | skipped | skipped (reads only, writes its result rows) | default's |
| Cost rollup, 02:15 UTC (`CostRollupWorkerCostRollupSchedule`) | deployment row skipped; each day recorded (`DEPLOYMENT#COST` / `DAYS_LEFT`) and rolled up by the first run after the freeze (8.00.00) | written as before (freeze only; `DEPLOYMENT#COST` is kept) | default's |
| Trial expiry, hourly (`TrialExpirySchedule`) | unchanged | no deployment branch | unchanged (default is no trial) |
| Counters rebuild after cancelled deletes, 05:10 UTC (`AggregatesRebuildWorkerAggregatesRebuildAfterCancelSchedule`, 8.00.00) | unchanged | no deployment branch (workspaces only) | unchanged (default has no delete) |
| Engineering supervisor, 1 min (unless `-c engineeringAgents=false`) | no skip; M1 counts its runs (`engineering_runs`): end or stop each first | not defined yet | not defined yet |

`SCHEDULE_DEFERS` and `SCHEDULE_NO_DEPLOYMENT_BRANCH` name the rules without a skip
(`lambda/shared/test/test_migration_schedule_rules.py`); the skips hold for deployed jobs only through M1's release
check. M3 takes the lock before it writes the freeze row and holds it until writes open, renewing it within
`STALE_AFTER` (an hour), never yielding it. A run already under way finishes; M3 waits for its run rows.

**Heartbeat flag.** Deploy during M3's hold with `-c engineeringWorkspace=<default's workspace id>` (in `MIGRATION#runs`).
Otherwise no agent wakes: each tick warns and counts `AgentHeartbeatDefaultPassSkipped`, which has no alarm yet.

**Operator order.**
1. Make sure every schedule rule that is on has its deployment skip deployed (the release check), or turn it off.
2. Redrive or empty every failure queue while the deployment still serves; wait for running jobs, executions, imports,
   extracts and erasures to end and for waiting import files to be processed.
3. Run M1 with `--wait` (up to an hour); fix whatever it names; repeat until ready.
4. Under M3's freeze, if refused, wait until the email intake queue reads empty, then rerun.

### The cut-over mark

M3 is one operator command, `scripts/workspaces/migrate_cutover.py` (steps `freeze`, `unfreeze`, `run`, `resume`; a
dry run unless `--apply`; M1's flags `--prefix`, `--region`, `--wait`, `--max-pages`, `--report`). It runs from the
freeze to the opening of writes under one hold of the migration lock, renewed; step 6's hold is a stopped run. Each
applied run is recorded in voc-aggregates `MIGRATION#runs` / `{at}#{holder}`; the JSON report (default
`~/voc-migrate-reports/`) holds codes only. Exit status: 0 done, 1 refused (named), 2 an AWS error. The command line
refuses `freeze --apply` (`freeze_runs_with_the_cut_over`) and `run --apply` without `--hold` (`run_apply_needs_hold`).

| Row | Key | Written by | What it means |
|---|---|---|---|
| Freeze row | voc-workspaces `MIGRATION#freeze` / `freeze` (`holder` `migration-m3-<run>`, release, operator; `held_at`, `hold_until`, `opening_begun_at`) | M3 only (`shared/migration_freeze.py`) | Its presence is the freeze. Lifted by step 7's close, by `unfreeze` (before any mark) or by M4's rollback |
| The mark | voc-workspaces `MIGRATION#mark` / `mark`: `migrated_to` (default's id), the release, the verified digests' summary, when, the operator | Step 4 (`scripts/workspaces/migrate_mark.py`) | The deployment has moved. Only M4's rollback removes it, before writes open. Any mark row counts, a malformed one too |
| Guard | voc-workspaces `SLUG#default` / `META`, `workspace_id` | M2's create-default | Names default while the freeze stands |
| Migration lock | voc-aggregates `MIGRATION#lock` / `LOCK` | M2's steps, M3 (`migration-m3-<run>`), an erasure or retention window of the deployment's scope (`erasure-<run>`) | One holder; stale an hour after its last renewal (`shared/migration_lock.py`) |
| Default's `META` and listing row | `WS#{d}` / `META`; `WORKSPACES` / its name and id | The mark: `META` `migrating` → `active`; the close: the listing row → `active` | Schedules fan out from the listing (`shared/workspace_listing.py`), so they take default only once writes open |

Readers read the freeze row's keys and the mark's `pk`, `sk`, `migrated_to` only (`grantMigrationFreezeRead`,
`grantMigrationMarkRead`). Precondition (e5) on the rows' attributes is pinned by `test_freeze_rows_attributes.py`.

**Under the freeze** (`shared/deployment_freeze.py`, a 30-second cache per warm container):
- Every write in the deployment's scope (API, forms, webhooks, review links, tokens) answers a retryable 503, "this
  deployment is moving into its workspace": `code` `deployment_moving`, `retry_after` and `Retry-After` 60 s; MCP
  passes it as JSON-RPC `-32003`. Writes in the workspace the mark or the guard names (default) are refused the same
  way; a mark or guard that cannot be read, or names no workspace id, refuses a write in every workspace.
- Reads go on; GETs that save sessions (the voice offers, a session's state) count as writes; a GET that writes as
  a side effect answers its read and skips its write (`read_may_write`). Left open: what removes access (a member's
  removal, a user's disable or delete, a revoke) and one-click unsubscribe; the member add refuses only a new
  account, the platform-admin route only a grant. Kept writes go on: MCP token stamps, `MCPAUDIT#`, `AUDIT#delete`,
  entry rows in `AUDIT#WS#{ws}`. Inventory: `shared/deployment_freeze_routes.py`,
  `lambda/api/test/test_freeze_route_inventory.py`.
- Scheduled jobs skip the deployment's branch ([quiescence](#quiescence)); the engineering board and broker refuse
  their writes (`lambda/engineering/freeze.py` `write_refusal`).

**After the mark** (moved = a mark row and no freeze row, `shared/migration_mark.py` `deployment_moved`; sticky per
container):
- Python APIs (`deployment_freeze.refuse_after_the_move`, route class from `class_of`): `SHARED_AFTER_THE_MOVE` goes
  on; `MOVED_EVEN_WITH_A_HEADER` answers 409 `moved_into_default`; `MOVED_HONOURING_THE_HEADER` and every unlisted
  route answer 409 `workspace_required` without a header, no `Retry-After`. A mark unreadable with no freeze: 503.
  Held by `lambda/api/test/test_route_split_inventory.py`. `GET /me/workspaces` says `workspaces_required` and
  `deployment_moved`. Row-routed paths (forms, review links, ballots) on a deployment route: 409 `moved_into_default`.
  The projects seam: `pending_deployment_write`; with `PROJECTS_RESOLVE` off, every seam write is a 409.
- The chat stream and plan-step Lambda follow the same rule. MCP refuses a token made outside any workspace from
  the mark on ([MCP](mcp.md)); the engineering URLs answer 409 `moved_into_default` while their scope is `default`.
- Scheduled jobs: `deployment_branch_closed` (`frozen` or `moved`) keeps the deployment's branch closed (ingestion
  ticks, Radar scan, memory scanner and retention, brief dispatch, heartbeat, adoption rollup); the cost rollup reads
  the freeze only. The heartbeat runs default's pass only with `-c engineeringWorkspace=<default's id>`.
- S3 uploads outside `ws/`: the S3 import ingestor refuses (`deployment_moved`, `IngestorDeploymentMoved`) and keeps
  the object; find its key on "Deployment-wide run refused" (`objects`) and upload it to
  `ws/{default's id}/<source>/<file>`. The product-doc extractor refuses too (`ProductDocDeploymentMoved`); the
  record stays `pending`; upload again inside default.
- Email to the deployment's aliases is decided for default (`shared/workspace_routing.py` `route_marked`; raw copy
  under `ws/{d}/raw/email_intake/`). A malformed mark, default not active, a failed read or no `WORKSPACES_TABLE`
  fails the record: SQS redelivers (`maxReceiveCount` 9), then the alarmed intake DLQ keeps it.
- Webhooks: after the close `/webhooks/{plugin}` delivers to the marked workspace (`base_webhook.py`
  `_marked_delivery`). A webhook without `WORKSPACES_TABLE` fails closed with the 503 (`DeploymentFreezeUnreadable`);
  every stack sets it.

**The steps.**

1. **Freeze.** Refused before any write: a mark (`marked`); no default or the slug taken (`no_default`,
   `default_taken`); a freeze row not M3's (`freeze_foreign`; M3's own is resumed); `timeout_unknown`; M1's dry run
   not ready (`dry_run_refused`). Under the lock: the freeze check scheduled (`freeze_alarm_not_set`), the row put,
   the wait slept in 300 s parts renewing the lock (`lock_lost`), then M1 again, `--wait` capped at 1,800 s
   (`refused_under_freeze`, which lifts the freeze).
   A reader's cache of the row (30 seconds) and a write already under way when it landed
   (the longest a function runs is 15 minutes, the stream Lambda's) could still let a write through, so M3 waits the
   longest function timeout plus twice the cache before the delta; the queues and dead-letter queues drain and
   quiescence is checked again. A late write before step 3 is found by the verify, after it by step 7's last check;
   either stops M3. Keep `--wait` low: a mail waiting in the intake queue keeps the freeze for the whole `--wait`.
   **Email** (SES is never paused), by the `EmailIntakeFunction`'s `APP_VERSION`:
   - This release's intake holds its own mail (`EmailDeferredFrozen`; invisible 90 minutes,
     `FREEZE_RETRY_SECONDS`). A freeze up to about 6 hours fits the 9 receives; after about 12 hours mail reaches the
     intake DLQ: redrive it only once the freeze row is gone, within 14 days.
   - An older intake (a deployment upgraded from 7.09.05 or earlier whose intake still reports that release): before
     `run --apply --hold`, with the queue empty, disable the `EmailIntakeFunction` mapping in
     `<prefix>-VocIngestionStack` (`aws lambda update-event-source-mapping --uuid <id> --no-enabled`); re-enable it
     only once a strongly consistent `get-item` finds the freeze row gone, within 14 days.
2. **Delta.** The copy runs again. A changed source is copied over its own copy; a changed object is PUT with
   `If-Match`. `raw/`, `silver/` (`APPEND_ONLY_PREFIXES`) and engineering objects are never PUT again. A source
   deleted in an owner-deletable family (project, document, conversation, library item, form) loses its copy after a
   tombstone `WS#{d}` / `MIGRATION#tombstone#{family}#{keyed digest}`. A gone memory, agent or run, or a feedback
   item, Radar row or `ws/{d}/raw/` object gone while default keeps it, stops M3 (`delta_source_gone`): restore the
   source or apply its erasure to default's copy (`migrated_from`). Object copies whose source is gone
   (`migration_objects_gone.py`, `objects_gone_named`, `objects_gone_keys`) are never deleted by the migration;
   between runs `scripts/workspaces/erase_gone_copies.py` (dry run, then `--apply --legal-basis`) deletes only those
   an erasure covers, each after `AUDIT#tombstone#migration_copy`. The members step settles default to the groups
   (`members_removed`, `members_roles_set`, `members_raised_to_admin`; refusals `members_no_admin`,
   `membership_rows_inconsistent`, `members_changed`). An erasure restarted after its secret's 30 days refuses
   `delta_gone_unplaced`: tombstone default's stale `SUP#` copy (`migrate_copy.py` `gone_tombstone`), delete it
   conditioned on `migrated_at` and `migrated_from`, mark the tombstone `deleted`, run M3 again.
3. **Verify** (`migration_m3_checks.py` `verify_all`), in order: rows (`rows_differ`, `delta_not_done`), projects
   (`projects_differ`), members (`members_differ`; note `accounts_in_neither_group`), one-record steps
   (`settings_differ`, `plugin_record_stray`), gone copies (`objects_gone`), objects' bytes read back
   (`migration_readback.py`, `objects_differ`; cost in deployment.md). A stop before the mark lifts the run's own
   freeze; a row a stale hold left is resumed or lifted by `unfreeze`.
4. **The mark.** One transaction: the mark if absent, the freeze row this run's, the lock this run's live hold,
   default's `META` `migrating` → `active`. Refusals: `marked`, `freeze_foreign`, `lock_lost`,
   `default_not_migrating`, `mark_cancelled`. Default is active and read-only (503) until step 7; from here no
   ordinary lift removes the freeze row.
5. **Routes** (`migration_routes.py`: `tokens`, `participant-tokens`, `plans`, `voice-sessions`, `deleted-projects`,
   `forms`, `plugins`, `review-links`), each recording the rows that now serve default with keyed digests. A token's
   route sets only `workspace`, if absent (`set_if_absent`; `token_changed`). Participant tokens get default's id,
   listed in `WS#{d}#PARTICIPANTS`. Each plan's `META` naming no workspace gets default's `workspace_id`, listed in
   `WS#{d}#AGENT_REGISTRY` (`plan_malformed`, `plan_changed`); the two Scans' page cap is sized from voc-participants
   and voc-agents together. `plugins_not_recorded` is also asked before any lock. Overwritten `DOCSHARE#{id}` rows
   are saved in `WS#{d}` / `MIGRATION#docshare#{id}` (an erasure by email reaches them) until `drop_saved_links`.
6. **Hold.** `run --apply --hold` ends here with the freeze and the mark standing, `held_at` and `hold_until` on the
   freeze row. The operator checks default's reads and deploys from the clean checkout with
   `-c workspacesNative=true`, `-c engineeringWorkspace=<default's id>`, `-c enableProjectsTtl=true` and every other
   recorded flag (no `cdk.context.json` edit until after `resume`). Then `resume --apply`, or M4's rollback.
7. **Open writes** (`resume --apply`, `migrate_opening.py`): counters rebuilt (`counters_refused`); the last check
   (rows, members, tokens by `TOKEN_ROUTING_FIELDS`; carries an unsubscribe or revoke; stops `last_check_differs`,
   `last_check_row_refused`, `last_check_carry_failed`, `last_check_members_differ`, `last_check_tokens_differ`); the
   participants re-read (`reread_refused`); `opening_begun_at` (forward-only from here); `open_writes` (agents on,
   `migration_pending` cleared, data_version bumped, `drop_saved_links`); the close (`migrate_close.py`: listing
   `active`, freeze row deleted; `mark_not_default`, `lock_lost`, `default_not_active`, `listing_not_migrating`,
   `freeze_foreign`, `close_cancelled`; no answer: `close_unanswered`). A `resume` of a step 7 an earlier run marked
   begun goes on from `open_writes` and the close, with the check that run passed before the mark: the counters, the
   check and the re-read are not taken again (once `drop_saved_links` ran, a new check would read the routed review
   links as gone). Then release a manual email hold and redeliver
   the `github_issues` deliveries refused during the freeze.

**The hold.** `--hold-max`: an hour by default, at most four (`hold_max_too_long`); size it to the deploy. `resume`
refuses `not_marked`, `mark_not_default`, `not_frozen`, `freeze_foreign`, `not_held`, `hold_past_max` (roll back),
`release_not_deployed`, `projects_switch_off` (`migrate_switch.py`), `projects_ttl_on`, `migration_lock` (rerun); a
begun step 7 resumes whatever the hold's end. A deployment-scope erasure or window that takes the free lock reads
`held_until` and waits, at most `held_at` plus four hours; a daily window skips the day. TTL off after a deploy
without the flag: wait the hour, redeploy with it, wait for `describe-time-to-live` `ENABLED`, `resume`. The hold
alarm: `m3-hold-<holder>` at `hold_until` (`hold_alarm_not_set`), invoking voc-retention `migration_hold_check`. The
freeze check: `m3-freeze-<holder>`, due 105 minutes ahead, pushed on renewals once due within 75, invoking
`migration_freeze_check`. Both one-time EventBridge Scheduler entries in the hold group. The operator needs
`scheduler:CreateSchedule`, `UpdateSchedule`, `DeleteSchedule` on the group and `iam:PassRole` on its role. Runbooks:
[a hold past its end](deployment.md#a-hold-past-its-end), [a freeze left standing](deployment.md#a-freeze-left-standing).
Alarms and metrics: [the migration](#the-migration-into-default-3h-m0-to-m4).

**Preconditions** (held at run time by M1's dry run and release check):
- **(a)** MCP stamps: met; the last check compares routing fields only. **(b)** Last check: met; kept families are
  not compared, removals are carried.
- **(c)** Self-invokes recording no row: M1 refuses while any is uncovered (`MaximumEventAgeInSeconds` below the
  wait, or a freeze read at start); live engineering runs and voice calls (`VOICEUSE#LIVE`) count as busy.
- **(d)** The hold's bound: met. **(e)** Request-path writes under the freeze: met; (e1) schedules, (e2) the 30 s
  after the mark, (e3) the rollback's mirror, (e4) old keys after the close (route split A–E), (e5): met.
- **(f)** Accounts in neither group: met (a note). **(g)** `run --apply --hold`, `resume --apply`: lifted; `run
  --apply`, `rollback --apply` and `unfreeze` refuse while a function carries the projects' switch.
- **(h)** GETs that write: met for those found; new ones by review. **(i)** A late opt-out: owed at the
  participants' split. **(j)** A freeze left standing: met (the freeze check). Removal during the hold: met.

**Known gaps.**
- A refused public submission is the sender's: the forms widget keeps answers only in the open page; `github_issues`
  does not redeliver. Choose a low-traffic window. Every email waits, a workspace's own too.
- An unsubscribe after the re-read begins writes the deployment's row (`reread_seconds`).
- The freeze check's double fault (pushes failing for good, then a death within the hour) stays silent.
- A refused deployment-wide Run now leaves `SOURCE_RUN#` `running`; after a rollback set it to `error` by hand.
- After the move: personal `MEM#` rows outlive their window until M4's cleanup; reads without a workspace show the
  deployment's old rows; `resume` does not check `projectsPerWorkspace`.
- A write after the last check and before the close is found only by the cleanup.

### Rollback, the 30 days, the cleanup and the discard

**Rollback** (`scripts/workspaces/migrate_rollback.py`). Before M3 there is nothing to undo: the copy is unread, and
M2 can stop, resume or run again. After M3's mark, a rollback is possible while the mark stands and step 7 has not
begun: a held run (also past its hold's end, where `resume` refuses) or a run that stopped after its mark with no hold
recorded. From a clean checkout of the deployed release, in `voc-datalake/`:

1. Delete the SSM record the hold's deploy wrote (`aws ssm delete-parameter --name
   /[<prefix>-]voc/projects/workspaces-native`), then redeploy without the projects' switch (no
   `-c workspacesNative=true`, so detection keeps the existing deployment off; keep `-c enableProjectsTtl=true` while the
   TTL is on). The rollback refuses before any write while the checkout is not the release every function carries
   (`release_not_deployed`) or a function still carries the switch (`projects_switch_on`).
2. Dry run: `.venv/bin/python scripts/workspaces/migrate_rollback.py rollback [--prefix P] [--region R] [--report PATH]`.
   It runs the checks and the routes' undo check pass, and writes nothing.
3. Apply: the same with `--apply`. It runs under its own hold of the migration lock, so no erasure or retention job
   runs beside it.

The checks, by the dry run and again under the lock: a mark that names the `default` slug's workspace (`not_marked`,
`mark_not_default`), written by M3 (`mark_foreign`); M3's own freeze row (`not_frozen`, `freeze_foreign`); step 7 not
begun (`opening_begun`: from there the way is forward only, `resume`). voc-projects' TTL off is named (`ttl_warning`)
and never refuses.

The apply, in order; any stop keeps the freeze, and a rerun continues:

1. The comparison (`migration_rollback_compare.py`): default's projects, members, one-record steps and rows against
   M3's per-item digests and the delta's records, less what changed by a recorded path (a `ttl` expiry, an erasure, a
   window). What a rollback would lose refuses (`compare_refused`, e.g. `rollback_rows_differ`; an AWS error is
   `compare_error`, exit 2), and everything stays frozen and alarms.
2. Step 5's routes undone (`migration_unroute.py`): the tokens' and participant tokens' `workspace`, the plans' and
   the voice sessions' `workspace_id`, the forms' lookups, and the review links put back from the saved rows. No erased address
   is written back: a link copy changed by an erasure's recorded run wins; a change without one refuses
   (`link_copy_changed`, `link_changed`). The plugin rows and the deleted projects' marks stay.
3. The wait (the longest function timeout plus twice a reader's cache), then the participants read again: each
   opt-out made in default during the hold is written to the person's deployment row, with an
   `AUDIT#migration_unsubscribe` row.
4. The mark cleared and default's `META` moved from `active` back to `migrating`, in one transaction.
5. The saved link rows dropped (`drop_saved_links`), the wait again, the freeze lifted, the hold's alarm deleted.

A rollback that stops after the mark is cleared is finished by its rerun (`tail`). Default keeps its copy, for a
later M3 or a discard.

Before a second hold after a rollback, M3's quiescence counts every deployment `SOURCE_RUN#` / `SCRAPER_RUN#` row still
`running`. A Run now refused with `deployment_moved` leaves its row `running` for good: find it by the refusal's
`execution_id` in that ingestor's logs, set its `status` to `error`, and run the dry run again.

**A mark a container has seen stays seen.** A warm container that saw the move (a mark and no freeze) keeps "moved"
for its life (`shared/deployment_freeze.py` `FreezeCache`); it still reads the freeze row every 30 seconds. A
malformed mark (no workspace named; `DeploymentFreezeUnreadable` with `MalformedMark`, "names no workspace") is kept
the same way. So after a mark removed or corrected once writes were open, recycle every function (a deploy, or a
configuration update of each). Then check: `GET /me/workspaces` answers `deployment_moved: true`
(repeat it, one call reaches one container), and no new "names no workspace" line appears in the logs. The rollback
itself runs while the freeze stands, so it needs no recycle.

**No rollback after writes open.** Once step 7 begins, the migration is forward-only: a problem is fixed forward in
default by a reviewed change, never by writing the deployment's rows back.

**The 30 days.** From the mark, the deployment's old keys and objects are read-only. Every reader refuses them (the
code, not IAM, which pins no workspace: decision 1). The exceptions: an erasure and the retention windows
([addition 1](#the-three-additions)), the cleanup, the mirrored deletes, and the platform admins' read-only audit
routes and export. The old webhook address delivers into default, with default's secret, until the senders M1 listed
are reconfigured. S6's old CloudFront behaviours keep serving URLs issued before the move. A non-erasure delete in
default (a conversation, a memory, a project, a participant, a user) also deletes the item's old copy, under the
migration lock. An operator does not write the old keys in this window.

**The cleanup** (after the 30 days; reviewed, never automatic; not built as one command). Its first command is built:
`scripts/workspaces/expire_processed.py expire-processed [--apply] [--max-pages N]` deletes default's copies under
`ws/{d}/processed/` on their source's own 90-day date. It refuses `not_marked`, `writes_not_open`,
`default_not_the_migrations`, `default_not_active`, `no_migration_key`, and keeps a record per delete (`WS#{d}` /
`MIGRATION#expired#processed#…`). Its review is the operator's until it shares the discard's gate (`reviewed_run.py`).
The rest, as designed:
- A dry run lists every old partition and prefix with counts and digests and checks each old item is **verified** (in
  default, matching M3's record or changed by a recorded path). A second person reviews the report; the maintainers
  approve the first real run.
- `--apply` deletes the verified old keys and objects in pages, rate-capped, taking the migration lock per page. It
  never deletes a kept row or a row that serves default (step 5's record). Its feedback, Radar and `raw/` deletes run
  as a `voc-retention` job kind of their own (TENETS.md D1, D5), each with a contentless record (D4).
- An unverified partition (a late write) is named and skipped. The cleanup has not ended while any partition is
  skipped; until then addition 1 and the mirrored deletes hold.
- Latest date: 30 days after the mark plus at most 30 for the review; past it the old keys are reported daily (an
  alarm and the platform console). It deletes the migration's checkpoints and digests, their key and
  `MIGRATION#docshare#…` last. The release after it removes S6's old behaviours.

**The discard** (`scripts/workspaces/migrate_discard.py`): an abandoned copy deleted before any cut-over, through the
workspace's hard delete, which writes `voc-retention`'s own tombstone per item (`AUDIT#tombstone#<source>` /
`{ws}#{item id}`). The deployment's data and old keys are not touched.

1. Deploy with the hard delete on (the default: do not pass `-c workspaceHardDelete=false`) and, with the engineering
   agents on (the default), `-c discardWorkspace=<default's id>` (remove it once the discard ends).
2. Dry run: `.venv/bin/python scripts/workspaces/migrate_discard.py [--report PATH] [--prefix P] [--region R]`. It
   writes the report (by default under `~/voc-migrate-reports/`) and `<report>.sha256`, and nothing in the deployment.
3. A second person reviews that report in a ticket that records its sha256. The maintainers approve the first real run.
4. Apply: `--apply --report <the reviewed report> --report-sha256 <from the ticket> --reviewer <ticket id, e.g.
   CR-1234; never a person's name> --legal-basis <text> --confirm-slug default`. It checks the review, then every
   refusal again, then `shared/workspace_deletes.py` `request_discard` checks them once more in one transaction and
   invokes the job.

Refusals, in order: `no_default`, `already_discarded` (a failed job is resumed, never requested again),
`not_migrating`, `marked`, `frozen`, `migration_lock`, `hard_delete_off`, `engineering_scope`,
`engineering_copies_unreached`, `delete_running`. Exit 0 done, 1 refused, 2 AWS error; `discard_requested_not_started`
(resume the job) and `discard_outcome_unknown` (read default's job row first) are exit 2 and recorded in
`MIGRATION#runs`. The job releases `SLUG#default` at its end, so a later M2 can make a new default. While default is
`deleting`, no erasure or retention window reaches it: the lock keeps a deployment erasure from crossing the flip, an
erasure waits through the job's 21-minute fence, and copies stay until the job completes. A job that fails 10 resumes
(`MAX_RESUMES`) leaves default `deleting` and raises `workspace-delete-needs-operator`
([deployment.md](deployment.md#a-delete-that-needs-an-operator)); it is never cancelled back to `active`.

### The three additions

1. **An erasure reaches both copies.** From M2's first page until the cleanup (or the discard) has ended, an erasure
   by person (author, source id, CSV row) or by email, and a retention window, erase and tombstone the deployment's
   copy and default's, M3's record of the review links included, and record both in the job row
   (`lambda/jobs/retention/copies.py`). The walk takes default while `migrating` and once active. An erasure or window
   of the deployment's scope holds the migration lock from its first step to its last, and M2 copies a page only under
   that lock, so no page copies an item between the erasure's walk of default and its delete in the deployment. A moto
   test pins that interleaving. M1's per-family count of personal-data rows says what an erasure must reach.
   Exception: a `deleting` default (the discard, above).
2. **A full rehearsal first.** Before a real deployment migrates, the migration must pass end to end in moto (every
   family seeded, M1 to M4) and on one staged stack (`-c deploymentPrefix`, seeded through the real routes): dry run,
   copy and resume, the dark public link and MCP pin before the mark, freeze, delta, mark, the routes (a review link, a
   form, a token, a delivery to the old webhook address) served once writes open and 503 while held, a held rollback
   and its refusal on a difference, the per-partition digests, the erasure across both copies, a discard, and no item
   ingested twice. Its result is kept with the release's review.
3. **Objects copied as they were**: content type and the other kept headers, metadata and the KMS key
   (`migration_objects.py` `KEPT_HEADERS`, `KEPT_ENCRYPTION`), checked by digest
   ([the S3 prefixes](#what-moves-the-s3-prefixes)).

Load: each family has one writer, capped by `--rate` (items or objects a second) below one partition's 1,000 writes a
second, since a deployment's feedback stored before 8.00.00 mostly shares `SOURCE#<brand>`. Cost is pay per use, with both copies stored
for the 30 days.

### What waits for the maintainers

- Running M0c's move of the retention windows (`scripts/retention/move_windows.py`), M2 or M3 on a real deployment,
  only after the rehearsal passed.
- The first real run of a discard, of `expire-processed` (after a second person reviews its dry run), and of the
  cleanup's deletes (its `voc-retention` job kind, or a tenet change for D1 and D5).
- A rollback after writes open: none exists; one would hold the migration lock and erasure quiescence.
- A late write found after writes open: the cleanup's comparison reports it; its handling is undecided.
- The public intake's freeze: the window chosen, or the forms' widget keeping and retrying a submission.
- A deployment whose workspace already took the slug `default`: a second reserved slug, if any.
- Families an owner may delete beyond the delta's list between M2's copy and the freeze.
- The migration lock's lease renewed at each hand-over and never taken over a live job row.
- Addition 1's interleaving test for each kind of erasure (email, author, source id, CSV row, window).
- A workspace's own source profile holding its own retention window and legal basis, beside the platform's defaults.
- Whole files archived by a workspace upload under the old profile merge are a D5 gap of TENETS.md, not the
  migration's.

## Tenet questions, settled (owner, 2026-11-12)

- **Workspace delete: accepted.** The controller's own request: a stated basis, confirmed by typing the slug, audit
  rows, a tombstone per deleted item, the export offered first (TENETS.md D5).
- **An erasure in A does not reach B's copies** (data lake tenet D8). Each workspace is its own boundary: a copy belongs
  to the workspace that imported it, and nothing done in the source reaches it. The share step says "it will be copied
  to <workspace>, which then owns its copy". `imported_from` is lineage (D4).
- **Also decided:** credentials are SSM SecureStrings (decision 19, tenet 7); workspace audit rows are keyed
  `AUDIT#WS#{ws}` (decision 20); the index re-key and decision 19's store are for fresh deployments only (decision 21).
- **Audit rows are protected** by the audit-row guard (`voc-datalake/lib/utils/audit-row-guard.ts`): no role changes or
  removes one; only named writers put one. A change that adds an audit writer names it there.
- **`ttl` in voc-workspaces:** only `INVITE#` rows and the member notice's guard `WS#{ws}` / `NOTICE#{sub}`
  (`lambda/shared/member_notice.py`), pinned by `voc-datalake/lambda/shared/test/test_platform_workspaces.py`.
- **A member's removal** is access configuration, not customer data: audited first, named in
  `voc-datalake/lib/customer-data-deletes.test.ts`; the code deletes `MEMBER#` and `USER#` keys only.

## Phases

| Phase | What it is | State today |
|---|---|---|
| 1. Control plane | `voc-workspaces`, `platform-admins`, `/me/workspaces`, the picker, `/workspace/{slug}`, the workspace layer, members, the platform console, the credentials store | Done |
| 2. Data path | Ingestion → processor → feedback → aggregator → read APIs by workspace; the tick's fan-out; public routes; the [configuration cut-over](#the-configuration-cut-over-70800); imports; erasure and reprocess in a workspace | Done; email intake: [Email intake per workspace](#email-intake-per-workspace) |
| 3. Everything else | Settings, Radar, projects, the assistant, memory, agents, plans, MCP tokens, cache counters, logs; ends with 3h (new deployments born on workspaces, existing ones moved into `default`) | Done in 8.00.00 ([the project plan](#the-project-plan-phase-3)); an existing deployment moves with [the migration](#the-migration-into-default-3h-m0-to-m4), run by its operator |
| 4. Lifecycle and cost | Export (4a–4c), status check (4d-1), hard delete (4d-2), cost (slices A, B), a workspace's whole-source erasure | Done; hard delete on by default (`-c workspaceHardDelete=false` turns it off) |
| 5. Import plugin | Sharing as an import ([below](#workspace-import-plugin-not-in-this-release)) | Not in this release |

Browser state not keyed by workspace, by design: the session, language, theme and workspace records. Memory's import
list and the onboarding cache are each workspace's own since 8.00.00 (`voc-memory-imports:<workspace id>`,
`voc-onboarding:{sub}:<workspace id>`; `frontend/src/workspace/workspaceStorage.ts` `currentWorkspaceRecordKey`). Deleted slugs stay reserved, so no later workspace inherits a slug's state.

**Guards:** the raw-access test (`lambda/shared/test/test_ws_raw_access.py`); the cross-workspace suite
(`voc-datalake/lambda/api/test/test_cross_workspace_routes.py`, its docstring has the rules), which puts every route in
one table: workspace-scoped (a two-workspace case in `cross_workspace_worlds.py`), by design, or behind the projects
switch (`cross_workspace_pending.py`, proven with the switch on in `test_cross_workspace_switch_on.py`). B's workspace
or ids under A's header are refused exactly as ids that exist nowhere; an
unclassified route fails. A platform admin entering B (decision 2, audited) is the one sanctioned way in. The end-to-end
check is `frontend/e2e/tests/cross-workspace.spec.ts`.

## Workspace import plugin (not in this release)

Not in 8.00.00: a new feature, deferred, so no workspace reads another's data. The design, if it is built: sharing is an import. A's admin approves B for one source (`WS#{A}` / `SHARE#{source}#{B}`, audited); B's admin adds a
`workspace_import` connector, `raw` (through B's own pipeline, B pays) or `categorised` (items copied as they are). The
copies are B's (`source = ws_<A-slug>_<source>`, `imported_from`), read-only in B, and nothing done in A reaches them (D8).
