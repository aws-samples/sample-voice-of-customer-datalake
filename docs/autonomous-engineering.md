# Autonomous engineering agents

> **Status: partly built.** Each section says what is not built yet. It is all deployed by default:
> `-c engineeringAgents=false` leaves it out. Nothing here costs anything until an administrator connects a repository and
> starts a run (TENETS.md tenet 7), but the deploy changes one account-wide setting: it sets Amazon Bedrock's data
> retention in the region to `aws_review` for the whole AWS account, so that Claude Fable 5.2 can run on Amazon
> Bedrock, unless `-c engineeringFableRetention=false` or `-c inferenceScope=eu` ([Fable 5.2 and the data
> retention](#fable-52-and-the-data-retention-761400)). Fable on Kiro does not depend on that setting: it follows the
> Kiro key's listing.

Names in this doc are base names: the stack adds the deployment prefix and `-<account>-<region>`, so the agent role
`voc-eng-fixer` is `[<prefix>-]voc-eng-fixer-<account>-<region>`. `<ws>` in a key is the engineering scope: the
workspace a request or a run is in, or, for a request naming none, the deployment's own scope (`default`, or the
workspace `-c engineeringWorkspace=<id>` names on a deployment the migration moved:
[deployment.md](deployment.md#engineeringworkspace)).

**Per workspace (8.00.00).** Every workspace has its own engineering agents. An `/agents/engineering/*` request that
names a workspace (`X-Workspace-Id`) is resolved first (the one 404 for a workspace the caller is not a member of) and
runs in that workspace's scope (`lambda/shared/engineering_workspace.py`, `shared/engineering_scope.py` `use_scope`):
its connections (`CONNECTIONS#<ws>`), runs, skills, knowledge, tenets, cards, run requests and Learn records
(`WS#<ws>#…`) and objects (`ws/<ws>/…`), for that workspace's admins acting for themselves. A run's actions (a signal,
a Stop, a restart, a reactions read, a docs publish) carry the scope to voc-engineering-start (`engineering_scope`).
The two-workspace proof is `voc-datalake/lambda/api/test/engineering_cross_workspace.py`, run by
`test_cross_workspace_case_tables.py` and `test_engineering_cross_workspace.py`. A workspace's credentials are its own too: a connection's credential, a
fine-grained connection's write token, a GitHub App's key and webhook secret and the Kiro API key sit under the
workspace's own segment of each parameters' path (`…/engineering/ws/<ws>/<connection id>`,
`…/engineering-token/ws/<ws>/<connection id>`, `…/engineering/ws/<ws>/_github-app/<app id>/key`,
`…/engineering-kiro/ws/<ws>/api-key`; `voc-datalake/lambda/shared/engineering_parameters.py`, the one builder), while
the deployment's own scope keeps the names of before; a run reads only its scope's, with no fallback to the
deployment's. Since 8.00.00 a workspace's hard cap, Fable switch and roles' model choices are its own too
(`WS#<ws>#SETTINGS#engineering`, read by its routes and its runs; one it never set reads the defaults, never the
deployment's; each change's history row in the setting's audit partition, `WS#<ws>#AUDIT#engineering#settings#<which>`,
the deployment's in `AUDIT#engineering#settings#<which>`, covered by the audit-row guard, exported with the workspace and
kept by its hard delete; history written before stays in the setting's partition), and its connections follow its own GitHub Issues source
([github-issues.md](github-issues.md#configured-by-your-github-connection-75002)). Every engineering route has its
two-workspace case, the GitHub App, fork, public repository and token routes against a fake GitHub that gives each
workspace its own Apps, keys and installation, and the MCP run request sent as the global MCP server sends it
(`voc-datalake/lambda/api/test/engineering_github_cases.py`); the `voc-agent` label a check or an installation
ensures is asked for in the workspace's own scope, so its own App's key signs it.

Connect a GitHub or GitLab repository and let agents learn how the team works, then work that way: understand issues,
fix bugs, build features, review pull requests. Every change goes through the quality gate: deterministic checks,
review rounds by reviewer agents (three by default), then a final go. Flows stop at the pull request: **a person
always merges**.

Each agent runs in its own sandbox (an Amazon Bedrock AgentCore Runtime session, its own microVM); they talk through
one event bus, pick tasks from a shared board, write to a shared workspace, report per commit, pull request and goal,
and improve from run to run (versioned skills, a coach, memory, a benchmark). This builds on
[autonomous agents](autonomous-agents.md) and [memory](memory.md).

## Contents

1. [Large repositories and monorepos](#large-repositories-and-monorepos)
2. [Repository connectors](#repository-connectors)
3. [The knowledge pack](#the-knowledge-pack)
4. [The agent catalog](#the-agent-catalog)
5. [How the agents work together](#how-the-agents-work-together)
6. [The quality gate](#the-quality-gate)
7. [Runtime: one AgentCore session per agent](#runtime-one-agentcore-session-per-agent)
8. [Reports](#reports)
9. [Getting better: skills, the coach, the learning loop, memory](#getting-better-skills-the-coach-the-learning-loop-memory)
10. [Readiness](#readiness-75000)
11. [Models](#models)
12. [Trust and safety](#trust-and-safety)
13. [Evaluation](#evaluation)
14. [Cost](#cost)
15. [Status and known gaps](#status-and-known-gaps)

## Large repositories and monorepos

- **Partial clones.** A checkout is `git clone --filter=blob:none` plus a sparse checkout of the task's paths, from the
  checkout cache ([Runtime](#runtime-one-agentcore-session-per-agent), The checkout cache). History and pull requests
  are read through the host's API, in pages.
- **Packages** (`voc-datalake/lambda/engineering/knowledge/workspaces.py`): a directory whose manifest names one (Cargo,
  npm / pnpm / yarn, Go, Python, Gradle, Maven; `BUILD` directories only when nothing else matched), owners from
  `CODEOWNERS` (handles only). A package is the unit of the knowledge pack, the review and the gate. A listing over
  200,000 paths is refused; past 2,000 manifests or packages, or manifests over 256 KB, are skipped and counted
  (`Layout.skipped`). Shards have a size budget and are split when too big, and a time budget: a mapper has 20
  minutes on its shard, after which its reads answer that the time is spent and it writes the notes it has
  (`knowledge/shards.py` `Budget.max_seconds`, held by the harness: `runtime/harness/knowledge_tools.py`).
- **Change impact**: each run's coordinator builds the [code knowledge base](code-knowledge-base.md#in-a-run) at the
  run's commit (the `kb_build` step), and the agents that read code ask it which packages a change reaches
  (`kb_query` `impact`, `kb_changed_since`): the packages holding the changed paths and, transitively, those that
  import them or declare a dependency on them in their manifests (`knowledge/package_graph.py`).
- **Warm caches** in S3 under `engineering/cache/<scope>/<connection>/…`, per (connection, commit) and (connection,
  lockfile hash) of one scope (`default` or a workspace id), expiring after 30 days (`engineering-cache-expiry`). An
  agent reads only its own scope's connection prefix; only
  `voc-engineering-cache` (no repository code: git only fetches, and the dependency caches' filler only downloads)
  writes them ([The dependency caches](#the-dependency-caches)). npm's `package-lock.json`, a hashed
  `requirements.txt` / `requirements-dev.txt` and Cargo's `Cargo.lock` install offline from their entry in the gate
  packs. Gradle and Maven get no shared dependency cache: no lock file of theirs pins every artifact's hash, so their
  resolution runs in the sandbox through the dependency step's own proxy (registries only). A Gradle build that forks a
  daemon (`org.gradle.jvmargs`) needs loopback, which that step's firewall rejects.

## Repository connectors

Administrators acting for themselves manage connections (at most 20) on Agents → Connections or through the Agents
API (`voc-datalake/lambda/engineering/connectors/connections.py`; a delegated MCP credential gets 403):

- `GET /agents/engineering/connections` → `{connections, limit}`: host, repository, default branch, `version`,
  `ci_attestation` and of the credential only `{kind, set, app_id, installation_id, expires_at}`.
- `PUT /agents/engineering/connections/<id>` `{host, repository, default_branch, credential?, reason?}` →
  `{connection, created}`: GitHub `credential: {app_id, installation_id, private_key}` (RSA PEM), GitLab `{token}`
  with `repository` `<namespace>/<project>`. Id: 1-63 of `a-z0-9-`. The credential is needed to add or repoint a
  connection. A host or repository change during a live run, or a stale `version`, is 409.
- `DELETE /agents/engineering/connections/<id>` `{reason?}` → `{removed: true}`: the parameter goes first, so runs
  are refused within 5 minutes.
- `POST /agents/engineering/connections/<id>/ci-attestation` `{points, repository, version, reason?}` →
  `{attestation, created, connection_version}`; 409 unless the connection still holds that repository and version.
  `DELETE /agents/engineering/connections/<id>/ci-attestation` `{reason?}` → `{withdrawn: true}`.

**Storage.** `voc-agents`: `CONNECTIONS#<ws>` / `CONNECTION#<id>`, with a create-only `LOG#<at>#<hex>` audit row
per change (a connection's, a GitHub App's and the Issues source's). Since 8.00.00 the audit rows go to an audit
partition of their own, `AUDIT#engineering#connections` for the deployment's engineering scope and
`WS#<ws>#AUDIT#engineering#connections` for a workspace's, which the audit-row guard covers: only the Agents API puts
a row there, and no role changes or removes one (TENETS.md D4). Rows written before then stay in `CONNECTIONS#<ws>`
(no migration). A workspace's export carries both; its hard delete keeps the audit partition, as the workspace's
other audit trails, and the deployment's move to a workspace keeps `AUDIT#engineering#connections` where it is.
Attestations as create-only versions, `CONNECTIONS#<ws>#CI#<id>` / `V#<version>`
(`connectors/attestations.py`), voided by a repository change or a removal. Only the Agents API writes these rows. A
run copies the connection's `repo` and `default_branch` onto META; the broker serves a run only while the connection's
credential names the run's repository, else 409, failing closed.

**Credentials** are SSM SecureStrings under the stack's KMS key, `/[<prefix>-]voc/engineering/{connection_id}` (an
App-made connection points at `/[<prefix>-]voc/engineering/_github-app/<app_id>/key`); a workspace's (8.00.00) are
under its own segment, `/[<prefix>-]voc/engineering/ws/<workspace id>/{connection_id}` and
`…/engineering/ws/<workspace id>/_github-app/<app_id>/key`, so two workspaces' connections of one id are two
parameters and one's removal never touches the other's. No new connection may be named `ws`, the segment's own name
(400, `connectors/connections.py` `check_new_connection_id`); a repository named `ws` gets `ws-2`. A workspace's hard
delete lists and deletes everything under its own segments, and its Kiro models listings (`KIRO_LISTING#<ws>`) with
them ([multi-workspace.md](multi-workspace.md), "Engineering credentials per workspace"). Once a workspace is no
longer active its engineering agents write nothing more and its live runs are stopped (the writers' fence,
`lambda/engineering/workspace_fence.py`). The Agents API can write but
never read a credential (`ssm:PutParameter` and `ssm:DeleteParameter`, no `ssm:GetParameter`;
`voc-datalake/lib/stacks/api-engineering-credential-writes.ts`). Only the broker and the checkout cache's writer read
them (`connectors/credentials.py`, `kms:Decrypt` through SSM only), cached 5 minutes; never in a model, event, log or
session.

| Host | Credential | Permissions | Never |
|---|---|---|---|
| GitHub | a GitHub App; tokens minted per repository and operation, expiring within the hour | `metadata: read`, `contents: write`, `pull_requests: write`, `issues: write` | `administration`, `workflows`, `secrets`, `actions`, `members`, any organization permission |
| GitLab | a project access token of that project, Developer, scopes `api`, `read_repository`, `write_repository` | the Developer role's | Maintainer/Owner, personal or group tokens |

A GitLab save (`connectors/gitlab_api.py` `check_token`) checks on the connection's instance that the token is the
project's own bot, a direct Developer member, with those scopes and a future expiry: 400 saying what to change, 503
when GitLab cannot be asked.

**A self-managed GitLab (8.00.00).** A GitLab connection reaches gitlab.com, or the self-managed instance an
administrator names when they create it (`gitlab_host`, the GitLab form's **GitLab instance**; empty for gitlab.com;
`connectors/gitlab_instance.py`). The instance is https on port 443 and a public DNS name: no IP address, no userinfo,
no path, no special-use or private domain (`localhost`, `local`, `internal`, `test`…) and no AWS or Kiro service domain;
its name must resolve to public addresses only (shared/url_policy.py's rule, the scrapers' SSRF guard: private,
loopback, link-local, shared and reserved answers refused), else 400. It is stored on the connection's row and in its
credential, and is never taken from an agent or a later request: a save that names another instance is 409 (remove
the connection and connect the project again). Every GitLab call of the connection goes there: the token's check, the
broker's client (one transport per instance, each connection pinned to the vetted addresses at connect, so a name
moved to a private address after the save is never reached), the checkout cache's fetch (its name resolved again just
before git fetches), the run's issue, merge request and compare links, and a run's dependency step (the one host it
gains, for that run only: [Runtime](#runtime-one-agentcore-session-per-agent), two allowlists). No VPC, NAT or fixed
cost: the Lambdas reach it on their own internet access, as they reach gitlab.com. Its rotation reminder is the
token's ([Readiness](#readiness-75000), `write_token`).

**The broker** (`broker.py`) alone holds a host credential for a run. It takes role, run and agent from the IAM
caller's assumed-role identity (function URL with IAM auth), the connection from the run's record (`records.py`), and
serves each host on its own client (`connectors/router.py`). Every agent reads; the issue understander comments once on
the run's issue and sets triage labels; the committer pushes one commit to `voc-agent/<run id>-fix`; the PR author
opens the pull request ([The flow a run follows](#the-flow-a-run-follows)). It refuses a push to any other branch, a
merge, approval or settings call, a CI definition change, customer text or personal data in prose, and any push or
pull request without the final-go GO for that exact tree, against the dial (`shared/ai_mode.py`), or without a holding
CI attestation (`voc-datalake/lib/stacks/engineering-broker.ts`). Exclude `refs/heads/voc-agent/*` from every ruleset
that targets the default branch or all branches.

**The run's issue and pull request.** A run may start with an open `issue`; the understander comments on it alone and
the pull request closes it. The broker records the pull request at `WS#<ws>#WRITES#<run>` / `PULL_REQUEST`
(`engineering/run_links.py`); the run overview answers `run.issue` and `run.pull_request`. A review run (8.00.00)
starts on an open pull request instead, on META's `review`: its PR reviewer comments on that pull request alone
([The PR review flow](#the-pr-review-flow)).

**The target's CI.** The App cannot read CI settings, so an administrator attests each point; pushes and pull requests
are refused until it holds:
- `protected_secrets`: CI secrets are scoped to protected branches or environments.
- `read_only_token`: the default workflow token is read-only.
- `oidc_pinned`: OIDC cloud trust is pinned to protected branches or environments.
- `no_self_hosted_runner`: no self-hosted runner serves unprotected branches.
- `no_privileged_pull_request`: no `pull_request_target` or `workflow_run` job runs the pull request's code.
- `branch_rules`: the default branch requires checks; the App pushes only to `voc-agent/*`.

GitLab keeps the ids, worded for protected variables, the job token, `id_tokens` and runners. The broker itself checks
that the default branch is protected with a required check and the agent's branch is not.

**CI definitions on GitLab** (`connectors/gitlab_ci.py`). Only plain local includes and GitLab templates are
supported; the broker pins every CI file at the base (`connectors/ci_yaml.py`) and refuses pushes it cannot pin.

**Who can read and use.** Connections, the code read from them, the knowledge packs, the conversations and the
workspace are readable by administrators only, by design in 8.00.00: a connection holds a repository credential and
the code read with it, and a run's record mixes that code with feedback-derived fields, so only the people who may
add a connection read or start a run; an engineering run's reads are 403 for anyone else. A flow can use a
connection only when it is shared with the agent's owner, checked when the workflow is saved and when the run starts.
Not in this release: sharing a connection with non-admins (it would need their view of feedback-derived fields
filtered by their own category and source access).

**Each host write is audited** (8.00.00, TENETS.md D4). Every write the host accepted (a comment, a label, a push, a
pull request, an approved docs push or pull request) gets one create-only row in an audit partition of its own beside
its claim's (8.00.00, the owner's decision: `WS#<ws>#AUDIT#hostwrite#WRITES#<run>` for the run's writes'
`WS#<ws>#WRITES#<run>`, `WS#<ws>#AUDIT#hostwrite#DOCS#<connection>` for the connection's docs), `HOSTWRITE#<epoch ms>#<operation>#<nonce>`:
the agent (`role` and `<role>-<index>`; for a docs write the start function's role), the operation, its target (the
connection, the issue or pull request number, the branch, the tree hash, the labels) and when; never a body, a patch,
a credential or a person (`connectors/broker.py` `_audit`, `connectors/records.py` `WriteClaims.audit`). The broker's
grant puts it with those attributes alone, in those partitions alone, and holds no update or delete of them
(`HostWriteAudit`, `lib/stacks/engineering-broker.ts`); a row is put only if its key is new. The audit-row guard covers
the partitions (`lib/utils/audit-row-guard.ts`: every role writing voc-engineering is denied changing or removing a row
there, and only the broker may put one), so the broker's claim grant, whose partitions they no longer share, cannot
replace one. A row that cannot be written never fails the write: it is logged and counted
(`EngineeringHostWriteUnaudited`). The rows are exported with the workspace and kept for good when it is deleted, as
its audit trail is (the hard delete skips every audit partition). Rows written before this release stay in the claims'
partitions, where they are exported and deleted with the workspace as before.

### A GitHub App in two clicks (7.45.00)

An administrator makes the deployment's own private GitHub App from Agents → Connections, without copying a key
(`voc-datalake/lambda/engineering/connectors/github_apps.py`; `connectors/app_tokens.py`). It comes with the
engineering agents (on by default; 404 with `-c engineeringAgents=false`). Every route is an administrator acting
for themselves (a delegated MCP credential gets 403), under `/agents/{proxy+}` with Cognito. Pasting an App's key
into a connection still works.

1. **Create.** `POST /agents/engineering/github-apps/manifest` `{account: "user" | "organization", org?, workspace?}` →
   `{action_url, manifest, expires_at}`: a private App `VoC Autonomous Agent <hex4>` with Contents, Pull requests and
   Issues read and write, Metadata read, and (where the github_issues webhook is deployed) a hook on
   `<API>/webhooks/github_issues` (8.00.00: an App made inside a workspace, on the workspace's own
   `<API>/webhooks/github_issues/<workspace id>`, the request's `X-Workspace-Id` scope;
   [github-issues.md](github-issues.md#real-time-delivery-optional-webhook)). The browser posts it to GitHub
   ([deployment.md](deployment.md#the-web-apps-form-action-74500)); returns land back in the starting workspace
   (`frontend/src/workspace/returnWorkspace.ts`). At most 5 Apps (409).
2. **The code.** `POST …/github-apps/conversions` `{code, state}` → 201 `{app, install_url, expires_at}` stores the key
   at `/voc/engineering/_github-app/<id>/key` and the webhook secret at `/voc/engineering/_github-app/<id>/webhook`
   (an App made in a workspace: `/voc/engineering/ws/<workspace id>/_github-app/<id>/…`, read from that workspace
   alone) (SecureString, the stack's key, never overwritten). A code GitHub no longer takes is 409: delete the App on GitHub
   and make it again.
3. **Install.** `POST …/github-apps/installations` `{installation_id, setup_action, state}` → `{app, account,
   connections, skipped}`: each installed repository becomes a connection (`credential_kind: app_reference`); skipped:
   `archived`, `already_connected`, `limit` (20 connections), `not_saved`. `setup_action: request` (owner approval
   pending) is refused. CI is attested before any push.
4. **Afterwards.** `GET /agents/engineering/github-apps`; `POST …/github-apps/<app_id>/install` (a new install link);
   `POST …/github-apps/<app_id>/check` → `{repositories, missing}` (uncovered connections, which the broker refuses);
   `DELETE …/github-apps/<app_id>` (409 while a connection uses it). Deleting or renaming the App on GitHub is the
   administrator's (Settings → Developer settings → GitHub Apps → **Edit**). A rename can change the slug: run
   **Check installation** so **Install more** keeps working. Rename only after the first install; otherwise rename it
   back, install, rename again, or remove it and make another.

Each step's state (`secrets.token_urlsafe(32)`, never stored) has a row `CONNECTIONS#<ws>#SETUP` / `STATE#<sha256
of it>`, 30 minutes, claimed once; any mismatch is one uniform 400. An App is `CONNECTIONS#<ws>` /
`GITHUB_APP#<id>`, audited by `github_app_created` / `github_app_removed` (and `github_app_hook_moved`, 8.00.00: a
workspace's Check installation that moved an App made there before 8.00.00 off the deployment's hook address).
**The token function** (`voc-engineering-app-tokens`, `lib/stacks/engineering-app-tokens.ts`) takes only
`inspect_installation`, `issues_token`, `ensure_label`, `public_search`, `public_repository`, `inspect_fork` and
`move_hook` (8.00.00: the App's hook URL set to its own workspace's `…/webhooks/github_issues/<ws>`, nothing else,
read and patched with the App's JWT)
(`connectors/app_tokens.py`; each action runs in the engineering scope its sender names, `engineering_scope`, the
Agents API's request's, and reads that scope's App key from its own parameters alone); its role holds `ssm:GetParameter` on `…/_github-app/*/key` and
`…/engineering/ws/<one workspace id>/_github-app/*/key` and `kms:Decrypt` through
SSM for those alone, no table or bucket. The Agents API invokes it by name and never reads a key; the shared webhook
role reads only `…/_github-app/*/webhook` (and a workspace's own, for a delivery on that workspace's address);
`voc-engineering-issues-config` (`lib/stacks/engineering-issues-config.ts`) alone writes the shared API-credentials
secret, a workspace's github_issues credentials parameter (8.00.00) and enables the github_issues rule
([github-issues.md](github-issues.md#configured-by-your-github-connection-75002)).

### Any public repository (7.57.00)

**The model, plainly: the upstream is the organization's (for example `aws-samples/X`); the fork and the pull requests
are the person's (`<their account>/X`).** The agents read the upstream and push only to the fork; the person opens the
upstream pull request from the fork with one click on GitHub (an App token cannot open it). A connection's kind
(`connection_kind`) is `public_read` or `fork` and never changes.

**Read only (`public_read`, `connectors/public_repos.py`).** Agents → Connections → **Add a public repository**:
`GET /agents/engineering/public-repositories?q=`, then `POST /agents/engineering/public-connections` `{repository,
reason?}`. Reads use one of the deployment's App installations with `metadata: read` alone, so connect a repository of
your own first (409 otherwise). Issues, Understand, the knowledge docs, triage and a bug hunt run; results stay in VoC
([github-issues.md](github-issues.md#any-public-repository-75700)). The broker refuses every write on it, failing closed
(`broker.py` `_require_kind`).

**The fork workflow (`fork`, `connectors/forks.py`).** **Contribute to ‹upstream›**: **1. Fork it on GitHub** (the
platform creates no fork); **2. Let the agents push to your fork** (install the App on the fork only).
`POST /agents/engineering/connections/<id>/fork` `{account, org?, licence, app_id?, workspace?}` refuses (409) an
archived upstream, an opt-out, or a licence other than the one acknowledged. Turn on the fork's Actions and protect its
default branch with a required check. After an upstream licence change the owner acknowledges it again:
`PUT /agents/engineering/connections/<id>/upstream` `{licence, reason?}`.

**The run's outcome: the upstream pull request, one click away (`connectors/upstream_pr.py`, the broker's
`open_upstream_pr`).** After the fork's pull request the run offers **"Open the pull request on ‹upstream›"**, GitHub's
compare page prefilled (at most 7,000 characters, else **Copy the description**). A refusal (409) offers no link. The
checks: a fork; its pull request open; the final-go GO for the tree; the upstream public, unarchived, with the
acknowledged licence and no opt-out (a topic or label `no-bot-prs` or `no-ai-prs`, or `<!-- no-bot-prs -->` /
`<!-- no-ai-prs -->` in its CONTRIBUTING file); no DCO sign-off asked. The body fills the upstream's template with
`Fixes #<issue>` and the **AI-assistance disclosure**. Merging stays the maintainers'.

### A fine-grained token (7.60.00)

For a public repository you can push to but cannot install the App on: **a fine-grained personal access token limited
to that one repository**, **Public repositories only**. Its card **Use a fine-grained token** sits beside **Install the
GitHub App** and **Contribute through a fork** ([Any public repository](#any-public-repository-75700)). Make it with
**Contents** and **Pull requests** **Read and write** on that repository and **90 days or less**; add **Issues**
**Read and write** only if the run should comment on and label its issue (below).

`POST /agents/engineering/token-connections` `{repository, token, only_this_repository: true, default_branch?,
connection_id?, reason?}` (`connectors/token_connections.py`, `shared/agents_engineering_token_routes.py`) checks it
(`connectors/fine_grained.py`: a `github_pat_` shape, the repository public with push, expiry within 90 days, no
private repository listed). `PUT /agents/engineering/connections/<id>/token` replaces it (the saver becomes its owner);
`DELETE /agents/engineering/connections/<id>` removes it (revoke it on GitHub too). The token lives at
`/[<prefix>-]voc/engineering-token/<id>` (a workspace's: `…/engineering-token/ws/<workspace id>/<id>`) (SecureString,
the stack's key): the Agents API puts and deletes it, **only the
broker reads it** (`lib/stacks/engineering-write-tokens.test.ts`). It makes only `push_bundle` and
`open_or_update_draft_pr`, after **the token owner's own** go (`POST /agents/engineering/<run_id>/go`); an expired token
fails closed. Since 8.00.00 it also makes the understander's comment and triage labels on **the run's own issue**
(`post_comment` on the issue, `label_issue`), through the broker only and behind the same go: the dial (Human-driven
writes nothing), the token owner's own go and the token unexpired (`connectors/broker.py` `_issue_token`); no CI
attestation, branch rules or final-go GO, since nothing on a branch changes. Before that go the broker refuses them
(409 `token_owner_go`, nothing written, so the same call goes once the go is given); another issue is refused (403),
and a pull request comment stays out of the token's scope (409 `token_scope`). The comment ends with "Posted with
‹login›'s fine-grained token, after ‹login›'s own go on the run." and the run's marker, and a retried call looks for it
among the issue's comments by the token's login before posting again. The token carries only the issue's
`POST …/issues/<n>/comments` and `POST …/issues/<n>/labels` (`connectors/fine_grained.py` `token_request_allowed`;
labels are added, never removed or replaced). A token without Issues write is refused them by GitHub (409
`token_cannot_write`, saying to add Issues), and the run goes on without them. By design (least privilege): no private repository and no classic token. A classic token reaches every
repository its user can, and a fine-grained token with a private repository in its reach could read it: a token
connection is a fine-grained token on one public repository, nothing wider (a private repository connects through
the GitHub App, installed on it alone). A GitLab project connects with its own project access token (the GitLab
connection above), not here. Rotation is its owner's, reminded: readiness's `write_token` warns 14 days before the
expiry GitHub reported at the save and fails once it passed, as do the row and Administration's **Needs attention**
(no email); the owner replaces the token (Replace token).

## The knowledge pack

"How this repository works": **one overview plus one pack per package**, approved by people, refreshed when its package
changes, built by the Understand flow and read by the other agents (`voc-datalake/lambda/engineering/knowledge/`). The
code knowledge base is a separate machine-built index ([code-knowledge-base.md](code-knowledge-base.md)). A refresh is a
run of the saved Understand flow (**Start a run**, `POST /agents/engineering/runs`, or the assistant's card, started
only by an administrator's Approve). An administrator's own claim on a version is `POST
/agents/engineering/knowledge/<connection>/<package>/versions/<n>/edit` `{edits: [{kind, claim, citations?, subject?,
replaces?}]}` (8.00.00, `shared/agents_engineering_curation_routes.py`, the Knowledge review's **Add a claim**): a new
draft whose author is the administrator, built from the same commit, approved as any draft (grant `KnowledgePackEdits`:
PutObject on a version's objects only, create-only). Not built yet: several runs resuming one map.

**Map.** A map step fans out into shards, each mapped by one mapper agent in its own session (the coordinator's
`fan_out`: by package, or by pages of the history and the pull requests, 50 commits and 20 pull requests a page,
`knowledge/shards.py` `Budget`; in a run, a map by `history` or `pr_pages`, and a review run's `pr_files`:
[A map by pages](#the-flow-a-run-follows)). The mapper reads its shard through its tools (repository text is DATA,
redacted) and writes `voc-note/1` lines with `write_notes`, whose citations must name what it read (a `path:line`, a
full sha, a review comment URL); others are removed, uncited notes dropped, claims cut to 400 characters. The run's
end reads the notes again (`runtime/understand_end.py`, `notes.parse_notes`) and logs every note dropped and every
citation removed. The reduce reads notes only from this refresh's own keys.

**Reduce.** The notes become seven cited documents per package (`reduce.py`, `store.py`):

| Document | What it says |
|---|---|
| Architecture | components, data flow, boundaries, entry points; the overview's lists the packages |
| Conventions | code style with examples from the code, naming, error handling, logging |
| Review guide | what reviewers ask for and block on, from PR review comments; who owns what |
| Test strategy | test kinds, where they live, how they run, coverage expectations |
| CI and gates | the checks a change must pass and how to run them locally |
| Glossary | the domain words and what they mean in this code |
| How we work | branching, commit messages, PR size, approval rules |

Every refresh or edit is a new **draft** version (author, reason, source sha); a refresh keeps people's claims and flags
a contradicting one instead of applying it. Only an administrator approves, never an agent; an older version, or one
built on an older base, is refused. Agents read only approved versions, through `for_agent`, fenced as data. Storage:
files under `ws/{ws}/knowledge/{connection_id}/{package}/v{version:06d}/`, written once; rows in `voc-engineering` under
`WS#{ws}#REPO#{connection_id}` (`KPACK#{package}#{version:06d}`, `KPACK#{package}`); since 8.00.00 a decision's log
row (`KPACKLOG#…#approved` or `#rejected`, a tenets decision's `TENETSLOG#…`, a docs rendering's `KDOCSLOG#…`) in the
connection's knowledge audit partition, `WS#{ws}#AUDIT#engineering#knowledge#{connection_id}`, create-only and under
the audit-row guard, naming the person by their sub alone and holding no typed reason (the version row keeps it); the
log rows written before stay in the connection's partition.

### An Understand run's drafts

When the run waits at its flow's approval step (a `draft_pack` action), or else at its end, the done mappers' recorded
notes become one draft per package (`runtime/understand_end.py`), reduced on the latest approved version, **once per
run** (a create-only `KPACKRUN#<run>` row). A package with no notes or an unreadable notes object is not drafted, and
nothing retries: a person re-runs Understand. The runtime's grant (`grantPackDrafts`) can draft, never approve. At most
200 packages a run (`shard_cap`).

### The knowledge docs pull request (7.52.00)

The approved pack renders to `docs/agents/index.md` and one `docs/agents/<package path>.md` per approved package; the
root package is `docs/agents/repository.md`, and packages named `index` or `repository` become `index-package.md` and
`repository-package.md` (`knowledge/render_docs.py`). Administrator routes:

- `POST /agents/engineering/knowledge/<connection>/<package>/versions/<version>/approve`: approve, record the rendering.
  `…/reject` `{reason}` marks a draft rejected (it stays, never approvable, never read by the agents); 409 unless it is
  still a draft.
- `GET /agents/engineering/knowledge/<connection>` and `…/<package>/versions/<version>`: versions and documents (the
  overview reads at most 5,000 of the connection's pack rows and says `truncated: true` when it stopped there).
- `GET /agents/engineering/docs/<connection>/preview?kind=knowledge|tenets`: the files and a patch to apply by hand.
- `POST /agents/engineering/docs/<connection>/publish` `{kind, digest, pr?}` → 202 with the pull request (409
  `human_driven` for a Human-driven requester). The broker's `push_approved_docs` renders the approved records again
  (409 `digest_mismatch`), writes only `docs/agents/**` or `TENETS.md`, checks CI and branch rules, commits on
  `voc-agent/docs-<kind>-v<n>` and opens the pull request, once per version (409 `already_published`). No merge.

### The repository's tenets

The Tenets flow reads the approved packs and `TENETS.md` and writes a `voc-tenets/1` record (1 to 30 tenets), which
becomes the connection's next draft version (`runtime/tenets_end.py`). An administrator reads, accepts or rejects it
(`GET /agents/engineering/tenets/<connection>`, `POST …/versions/<v>/accept|reject` `{expected_accepted}`, stale:
409); the accepted version renders `TENETS.md`, published as `kind: tenets`. Triage cites accepted tenets only.

## The agent catalog

Each agent is a template: its **skill** (instructions, examples, tools, model;
[versioned](#getting-better-skills-the-coach-the-learning-loop-memory)), budget and caps
(`voc-datalake/lambda/engineering/runtime/harness/skills.py`). Platform rules come first: only a person approves and
merges, and repository, host and memory text is data. No role gets a tool beyond its own (`harness/role_tools.py`).
Each role's model is in [Models](#models).

| Role | Does | Broker writes |
|---|---|---|
| Mapper | maps shards into notes | none |
| Issue understander | classifies an issue, writes acceptance criteria | `post_comment`, `label_issue` (its issue) |
| Bug hunter | finds defects, posts a fix task per bug | none |
| Fixer / Feature builder | writes the change and its test, `submit_work` | none |
| Committer | commits the patch after the gate's GO | `push_commit` |
| Commit / PR reviewer | reviews the patch, or a review run's group of changed files; never approves | PR reviewer: `post_comment` (on the pull request its run reviews) |
| Gate runner | runs the language gate packs (`run_gate`) | none |
| PR author | writes the description, opens the pull request | `open_draft_pr` |
| Plan reviewer / Final go | review the plan / the gate's last word | none |
| Run coordinator, Coach | assigns tasks / proposes skill changes | none |

A GO never rests on a model's word: the harness applies the submitted patch, hashes the tree and builds the gate record;
the final go counts only after a gate runner's GO on the same tree (`flow/ledger.py`), and the broker pushes only that
tree. A gate that stopped (`setup_failed`, `nothing_checked`, `tool_missing`) or `could_not_review` goes to a person; it
says nothing about the code, so it never starts a revision round.

**The harness's broker client.** `runtime/harness/broker_client.py` signs each call to the broker's function URL with
the agent's session, so the broker alone decides what a role may do. Writes are sent once and made at most once per
attempt (a claim row); an unknown outcome is never repeated, and a person checks the host.

## How the agents work together

The bus, router, conversation and board (`voc-datalake/lambda/engineering/bus/`, `conversation/`, `board/`) deploy
with the engineering agents, by default (`-c engineeringAgents=false` leaves them out;
`voc-datalake/lib/stacks/engineering-bus.ts`).

- **The bus**: the `voc-engineering` EventBridge bus, schema voc-msg/1 checked in `bus/schema.py` (16 KB at most, no
  credential-shaped text) and published only through `bus/publish.py`. Events carry ids, a summary and S3 keys, never
  findings, diffs, tokens or customer text. Its policy admits only the board, the runtime's supervisor and delivery
  roles and the agent roles, each pinned to its own source.
- **The inbox router** (`bus/router.py`, `voc-engineering-router`): one fixed rule feeds it. It checks the sender
  (`bus/senders.py`), writes the conversation, and pushes notices (`bus/routing.py`) to `voc-engineering-delivery`,
  which writes `INBOX#<addressee>#<inbox_seq>#<event_id>` rows and wakes the addressee. No queues: a suspended session
  cannot poll. It drops and journals bad messages; failures land in `voc-engineering-dlq`, watched by alerting.
- **The conversation** (`conversation/store.py`): append-only rows in the `voc-engineering` table; redeliveries change
  nothing. The run view shows it as a chat.
- **The board** (`board/store.py`, `board/api.py`, `voc-engineering-board`, a function URL with IAM auth): tasks go
  open → claimed → in progress → in review → done, failed or needs a human, by conditional writes, with a
  `TASKLOG#<task>#<at>#<state>` row per change. A post counts against the run's task cap and nests at most 3 deep; the
  coordinator posts for every role, the hunter for fixers, the builder for builders. A claim is a 5-minute lease
  renewed by a heartbeat; a lost lease frees the task, resumed from its checkpoint. The coordinator launches an agent
  (`<role>-<n>`, at most 999) for a role with a skill and a language with an image (`-c engineeringImages`); a retry
  gets the same agent, never a second session. Only the start writes the coordinate task, and the board refuses (403)
  a replaced coordinator. An agent reads the approved knowledge pack only for its own task's paths.
- **People**: the Board tab is read only; a person's one board request is a go on the run (`POST …/go`,
  [docs/autonomous-agents.md](autonomous-agents.md)). The API's role only reads the table.
- **The workspace**: the `voc-eng-workspace` bucket (private, KMS, versioned, kept under `-c protectData`), keys
  `ws/<ws>/runs/<run>/<agent>/commits/<full sha>/<package | _kind>/attempt-<n>/<name>` and reports
  `ws/<ws>/reports/<run>/<level>/<subject>/v<nnnn>.json`, create-only. Denied reads count in
  `EngineeringWorkspaceDeniedReads` (alarm `engineering-denied-reads`). Since 8.00.00 the agents' transcripts
  (`…/_transcripts/…`) of an ended run expire after 365 days (`-c engineeringTranscriptDays=<n>` sets another lifetime):
  once a day voc-retention deletes every version past it, each page's `AUDIT#delete` row in `voc-engineering` first
  (`lambda/jobs/retention/engineering_transcripts.py`), never by S3's lifecycle. Nothing else of a run expires.
- **The reads**: `GET /agents/engineering/<run_id>/board`, `…/conversation`, `…/reports`,
  `…/reports/<level>/<subject>`, administrators only (404 with `-c engineeringAgents=false`; no MCP tool).

**Nobody can speak for someone else.** Each agent role has one execution role, which the runtime's launcher (trusted
code) assumes per agent with the run and agent ids as session tags and in the session name; 15-minute sessions only
the launcher renews, never for a stopped run. IAM pins each session's bus source and its S3 reads and writes. Agents
never write the conversation or the board directly. The router drops events for another run and enforces who sends
what: `decision` and `stop` only from the API (an administrator), `gate.go`/`gate.no_go` only from the final-go agent,
`task.*` only from the board, `run.done`/`run.failed` only from the board and the supervisor. The broker opens a pull
request only for a GO on that exact tree's hash.

**The run coordinator** (a small model) posts and orders tasks; the supervisor alone stops an agent going in circles.

**Default flows.** Six templates in the orchestration bundle, compiled from `templates/orchestration/` by
`npm run orchestration:compile` (`shared/engineering_templates.py`):
- Understand the repository: map → reduce → draft pack, tenets, review guide; stops at an administrator's approval.
- Tenets: drafts the next tenets version ([The repository's tenets](#the-repositorys-tenets)), then its pull request.
- Issue triage: understand → classify → reproduce or locate → propose on the issue.
- Bug hunt and fix: hunt → plan check → board (fix, commit review) → quality gate → commit → draft PR.
- Feature: understand → plan → plan check → board (build, commit review) → quality gate → commit → draft PR.
- PR review: started on one open pull request; its changed files in groups, one reviewer each, in parallel, against
  the tenets and review guide → one review comment on that pull request ([The PR review flow](#the-pr-review-flow)).

No template merges; the commit follows the gate's GO. `GET /workflows/templates` lists them for administrators; **Start
from a template** opens a copy. Flows are schema `voc-workflow/2` (`voc-datalake/lambda/shared/workflow_engineering.py`)
with steps `agent`, `map`, `reduce`, `board`, `quality_gate`, `learning_loop`, `self_improvement`, `memory`,
`stop_at_pr`; a gate's NO-GO goes to a person and a committer ends only at a stop at PR or a decision point.

**From the assistant.** The assistant drafts flows behind an approval card (`validate_workflow`, `create_workflow`,
`update_workflow`) and reads runs with `get_engineering_run` (administrators). `propose_knowledge_refresh` is a card
with a cost estimate (about 77 minutes and $1.50 for the template, plus tokens); only an administrator's **Approve**
starts the run.

**The run monitor** ([docs/autonomous-agents.md](autonomous-agents.md#the-run-workspace)) shows each agent's step,
heartbeat, tool calls and cost. A person steers ([Steering](#steering-restart-and-the-runs-list)), answers, and
signals Save, Pause, Resume, Shut down, Stop now and Restart ([Run controls reach the
agents](#run-controls-reach-the-agents-75102)). **Stop** (`POST /agents/engineering/<run_id>/stop`) saves checkpoints
for up to 10 minutes, then ends the run, its tasks and sessions (`lambda/engineering/runtime/stop.py`).

The committer's `push_commit` pushes the gated patch to `voc-agent/<run id>-fix`; the PR author's `open_draft_pr`
opens from it. A writer whose write was not confirmed ends `needs_human`. No customer text leaves the data lake: the
connector refuses verbatim review sentences and personal-data-shaped values; the PR lists feedback ids, and a Feature
run journals each methodology step it skips (`lambda/agents/run_methodology.py`).

**What the write rules compare** (8.00.00). A run a trigger starts from reviews keeps, beside each cited review's
id on its META's `feedback`, the hashes of the review's sentences (`review_hashes`: per id, at most 20, each the word
count and the sha256 of the sentence's normalised words), never the text (`lambda/shared/review_sentences.py`, from
the trigger's read, `agents/heartbeat`). The broker reads them with the run's record and refuses any comment, commit
message, added line, pull request text or upstream pull request text that holds one of those sentences, on whole
words, case, spacing and punctuation aside (`connectors/write_policy.py` `text_refusals`). An erasure that reaches a
cited review removes its hashes with its id (`jobs/retention/engineering_lineage.py`). A run started by a person, or
before 8.00.00, keeps none, and only the personal-data checks hold for it. A binary file of a patch (one git calls
binary: a NUL byte in its first 8,000 bytes) is read too: each run of 24 or more printable characters it holds, as
ASCII or UTF-8 bytes or as UTF-16, counts as an added line (8.00.00 review: `connectors/patches.py` `text_runs`), so
no text reaches the host behind one NUL byte. The run's pull request is the one its
agents may comment on once it is recorded (`run_links.py`, the open's answer), never another number.

**How a flow starts.** An administrator presses **Start a run** or calls `POST /agents/engineering/runs`
`{workflow_id, connection, commit, language, goal, issue?, model?}` (a flow that reviews a pull request names
`pull_request` in place of `commit`: [The PR review flow](#the-pr-review-flow)). voc-engineering-start writes the run with a task
cap of 100, `-c engineeringRunCapUsd` (50 USD) and `-c engineeringRunTokenCap` (10 million), records `started_by`,
answers 202 and launches the coordinator asynchronously; a launch that fails or has not happened after 6 minutes sends
the run to a person. A start that may have written its run answers 503 with its `run_id`. Engineering agents (**Bug
fixer**, **Feature builder**, [engineering agents](autonomous-agents.md#engineering-agents)) start runs the same way
(`lambda/shared/engineering_agent_runs.py`) at the default branch's head, with the hard cap forced on. On a public
repository only a maintainer-labelled issue starts a run, once per issue.

### The flow a run follows

A run follows its own copy of the flow (`voc-datalake/lambda/engineering/flow/`), written create-only into its `FLOW`
row. The conductor (`flow/conductor.py`) gives each step a status; the coordinator reads it with `read_flow`, posts
with `post_task`, and cannot `finish` while its agents work ([The coordinator waits for its
agents](#the-coordinator-waits-for-its-agents)). The board refuses a post for a step that is not live, a wrong role or
poster, so no step runs early; it cannot judge the work. A map's shards are checked only by path rule and `shard_cap`;
a map by `history`, `pr_pages` or `pr_files` takes its own pages, `history/<n>`, `pr_pages/<n>` or `pr_files/<n>`, each
from 1 to its `shard_cap` once (`flow/conductor.py` `fan_out_refusal`).

A decision point, or a blocked or stopped step, puts the run at `needs_human` `flow:<step>`; a person's Resume is the
decision and posts the step's tasks again (`runtime/step_retry.py`). The gate's verdict is the GO ledger's
(`flow/ledger.py`): the last final go, GO only with a GO record. When the coordinator ends done, the supervisor ends the
run done and starts its retrospective.

| Step | Today |
|---|---|
| agent, reduce, board, quality gate, stop at PR, end, decision point | run |
| map | `shard_by: packages`, `history`, `pr_pages` and `pr_files` run; a map by pages stops at a person when a step after it is no reader of its pages (the mapper's for `history` and `pr_pages`, the PR reviewer's for `pr_files`); in a review run, a saved PR review flow's `pr_pages` map reads `pr_files` (rule `pr_pages_review`) |
| memory, learning loop | run by the platform (8.00.00, below): no agent, no task |
| self-improvement | stops at a person: a flow does not run the coach's proposal and benchmark |

**Memory and learning loop steps** (8.00.00). Both are the platform's (`flow/conductor.py` `PLATFORM_STEPS`): ready
with no role when their turn comes, done once recorded. The board runs a ready one as the coordinator reads the flow,
through the runtime's `flow_step` action, waited for (`board/platform_steps.py`, `runtime/flow_steps.py`); the
supervisor's tick hands on one still ready. The coordinator posts nothing for them and cannot record them done. The
step's create-only `STEP#<step>#done` row holds what it did (`memory`, a `voc-step-memory/1` record,
`flow/step_memory.py`) and a one-line summary; nothing recalled or learned passes and says so, and a part it could not do
is a note in the record.

- **A memory read** (`mode: read`, its `scope` and `limit`) recalls, for the steps after it, the engineering agents'
  approved memories of its scope for the run's connection (`repo`: the repository's; `role`: the lessons of every role
  of the steps after it; `person`: the run starter's own and those learned in this connection), ranked and bounded as
  an agent's recall (at most its `limit`, capped at 30), and the run's scope's company memory relevant to the run's
  goal: `POST /memory/retrieve` on the memory API as the other agents recall (voc-agent-nodes), acting as
  `agent:engineering-run-<run>` for the person who started it (company memory only, within their category access;
  a run that names no person recalls none, and says so). A workspace's run recalls that workspace's own company memory
  (`X-Workspace-Id`), never the deployment's: the 2026-12-02 decision keeps the deployment's memories out of a
  workspace's work, which this path cannot reach. The record lists the agent memories by id and version (read again
  from the store for each brief, so one forgotten or erased since is left out) and the company memories as answered.
  Each later agent's brief (the board's `memory` op) takes them for its role, in one fenced DATA block of at most
  8,000 characters.
- **A memory write** (`mode: write`) saves by its `scope` (the owner's decision of 2026-12-26), and its record lists
  what it saved, by id (`saved`: its evidence, tenet 2); nothing to save passes and says why.
  - `repo`: what the run learned of the repository (`runtime/repo_memory.py`, `agent_memory/repository.py`), taken
    from what it recorded, read as the run's end reads it for the knowledge pack: the packages its maps fanned out and
    each done mapper's own notes on them. In the Understand flow as 7.47.00 stored it, "Remember the repository"
    follows the understander, after the mappers and the reduce; the pack's draft is made only at the run's end, from the
    same notes. Any other flow's write takes the same sources. It is kept as the connection's repository memory
    (`WS#<ws>#AMEM#REPO#<connection>`, kind `repository_fact`), a few short entries, one per topic (`build`, `test`,
    `packages`, `conventions`, `layout`), each at most 400 characters of at most 4 whole claims, each version
    create-only with its run, step and commit. A later run's entry on the same topic is that memory's next version, the
    older ones kept (D1); the same statement again writes nothing (`unchanged`); a memory an administrator forgot is
    never written again by a run (`forgotten`). Unlike a learned lesson it is approved at once, by the run's step, so
    the next run on that repository recalls only the current version in its `repo` read (and its agents in their own
    recall). The runtime's role only reads those partitions (`FlowMemoryReads`); the write is the learning loop's
    writer's, voc-engineering-proposals (op `repo_memory`, `lambda/engineering/proposals/writer.py`), whose role holds
    `Query`, `PutItem` and `UpdateItem` on those partitions alone (`ProposalRepositoryMemory`,
    `lib/stacks/engineering-proposals.ts`), never a delete.
  - `person`: a short note of what the run did, in the run starter's own personal memory in the VoC memory store, the
    one their AI assistant recalls ([memory.md](memory.md#who-writes-what)): the run, its repository, its goal (cut
    to 160 characters), how many of its flow's steps were done and its pull request's link when it has one, never
    repository content or customer text (`runtime/person_note.py`). It goes through the memory API's `POST /memory` as
    `agent:engineering-run-<run>` acting for the person who started the run, in the run's scope, through the same
    invoke as the company recall; the API writes only that person's own memory, live for a person working AI-driven
    and `proposed` for anyone else (their Needs review; [ways-of-working.md](ways-of-working.md#enforcement-server-side)),
    one note a run and step. A run that names no person (an automation's) saves nothing and says so.
  - `role`: as a learning loop (below): the run's Learn at that point.
- **A learning loop**, and **a memory write of scope `role`**, run the run's Learn at that point over the attempts so
  far (`learning/loop.py` `learn_at_step`): the same retrospective, people's reactions and carried failures included,
  and the same coach. Their failures come out of the run's one choice of at most three, shared with its end
  (`learning/steps.py`: `RETRO#step#<step>` names what the step took and weighed; the end weighs only what no step
  weighed, never takes a role and kind a step took, and writes `RETRO#coach` with every key the run took). Each lesson
  is drafted before the step is recorded (`LESSON#<key>`, once, wherever first) and reaches the later agents of its
  role in the same run, marked as this run's draft; each coach call is handed on as at the end, its spend in the run's
  Learn budget. With Learn off the step passes and says so. Scorecards are written at the run's end only. Placement: a
  learning loop is the last step before an end, or comes right after a board.

A run started before 8.00.00 that recorded such a step `not_yet_run` keeps it so: its release went on without it.

**A map by pages** (8.00.00). The coordinator counts the pages with `read_history_page`, `read_pull_requests` or
`read_pull_request_files` (page 1 names the last when the host does: GitHub's `Link` `rel="last"`, GitLab's
`X-Total-Pages`), records `history/1` … `history/<n>` (or `pr_pages/…`, `pr_files/…`) with `fan_out`, and posts one
task per page for the step after the map: a mapper's for `history` and `pr_pages`, a PR reviewer's for `pr_files`.
Who reads a source's pages is `runtime/outputs.py` `PAGE_READERS`. A history page is 50 commits of
the default branch, newest first (each one's full sha, date and message); a pull requests page is 20 pull requests of
every state, oldest first (number, title, state, the author's login, dates, merge commit, URL and the first 2,000
characters of the description), and the mapper reads a listed one's conversation, review comments and reviews by its
number (`runtime/harness/page_tools.py`). Both are the broker's `read` (kinds `history` and `pull_requests`), read only
on the connection's read-only credentials (on GitHub a `contents: read` or `pull_requests: read` token), fenced as
data. A mapper reads only its task's page and the pull requests that page listed, and its notes go under the
repository's root, so the run's end drafts them into the root's pack (`runtime/understand_end.py`); a review comment's
URL is removed there, as for every shard, so a pull request's note also cites its merge commit. No shipped flow maps by
`history` or `pr_pages` yet; the PR review flow maps by `pr_files` (a copy saved before 8.00.00 keeps `pr_pages`,
read as `pr_files` in a review run: [The PR review flow](#the-pr-review-flow)).

A `pr_files` page is 10 changed files of the pull request the run reviews, in the host's order (GitHub's
`/pulls/<n>/files`, GitLab's merge request diffs), each with its path, its earlier path when renamed, its status and its
diff cut at 12,000 characters (`patch_cut` says when; GitHub gives no diff for a binary or very large file). It is the
broker's `read` of kind `pull_request_files`, target `.`: the broker reads the number from the run's record (META's
`review`), never from the caller, and refuses the read in a run started on no pull request. A shard cap of 50 covers
500 files; GitHub lists at most 3,000 of a pull request.

#### The PR review flow

The PR review template (`templates/orchestration/flows/pr-review.yaml`, version 3) declares one input,
`pull_request: {type: pull_request_ref, required: true}`; any flow that declares a `pull_request_ref` input starts this
way (`shared/engineering_agent_runs.py` `reviews_pull_request`), and so does a PR review flow saved before 8.00.00
(below).

- **Start.** **Start a run** on such a flow asks for the pull request's number in place of the commit, and offers no
  issue; the request is `{workflow_id, connection, pull_request, language, goal, model?}`. The Agents API checks it
  (an administrator acting for themselves, in the run's workspace; a whole number from 1; 400 for a commit or an
  issue beside it, for no number on such a flow, and for a number on any other flow). voc-engineering-start then reads
  it through the broker's `head` (its own role's operation, `pull_request` beside the branch): 409 in its words for a
  number that is no pull request of the repository, and for one that is closed or merged. The run starts on the pull
  request's head commit and records it on META's `review` (`{host, number, url, commit, base}`, and `instance` on a
  self-managed GitLab, whose merge request address is then on that instance, the run's `gitlab_host`;
  `engineering/run_links.py` `ReviewLink`). A Restart keeps the review on the same commit; a Restart on the branch's
  head is refused (start a new review for a newer head). Only an administrator acting for themselves starts one, with
  **Start a run** (or a Restart of a review run): an engineering agent (an automation) never does, since no trigger of
  its names a pull request (`shared/engineering_agent_runs.py` `start_request`, `REVIEW_BY_START`): its Run now, a
  confirmed run request and the assistant's `run_agent` answer 409, and the MCP `agents_run` is a delegated
  credential (403). So an automation is never put on such a flow: a save that picks one or turns the automation on is
  400 and an Enable 409, code `review_flow_needs_a_person` (`api/agents_handler.py` `_refuse_review_flow`; the app
  says so where the automation is set up, enabled or moved to another flow), and one saved on it before is the
  heartbeat's named skip `review_flow` on every due tick, never an error.
- **Map.** `map` by `pr_files` (cap 50): the coordinator counts the changed files' pages and records them.
- **Review.** One PR reviewer per group: it reads its group with `read_pull_request_files` (its own page only) and the
  whole files with `read_file` (the checkout is the pull request's head), writes its findings and its verdict. A
  launch on a page (`pr_files/<n>`, and a mapper's `history/<n>` or `pr_pages/<n>`) whose skill has not that page's
  tool, a version of the skills store a person accepted before the tool existed, is refused with how to fix it (accept
  a version with it, or pin one; the role's template has it): only a person changes a version's tools
  (`runtime/outputs.py` `missing_page_tool`).
- **Reduce** brings the groups' findings together; **Comment**: a PR reviewer posts one review comment with
  `post_comment`, giving only the text. The harness names the pull request from the brief (the board's claim reads
  META's `review`), and the broker comments on the number the run's record holds, for a review role alone
  (`connectors/broker.py` `REVIEW_ROLES`: the PR reviewer); a number that is not the record's is refused. The
  comment is never an approval, and nothing pushes to, approves or merges the pull request.

The broker's other writes are as they were: the understander comments on and labels its run's issue only, and no
run comments on the pull request a PR author opened.

**A PR review flow saved before 8.00.00** runs as it is saved, with no edit and no new revision. Its map is by
`pr_pages`, which the template's version 2 meant as "the pages of one pull request"; since 8.00.00 `pr_pages` is the
pages of the repository's pull requests, which only a mapper reads, and the meaning of version 2 is `pr_files`. One
compatibility rule, `pr_pages_review` (`shared/review_flows.py`), bridges the two:

- A map by `pr_pages` whose steps up to its reduce are all PR reviewer agent steps is the PR review flow's own map
  (`pr_pages_review_maps`).
- A flow that holds such a map reviews a pull request, whether or not it declares the input: a copy saved before
  7.52.00 declares none. **Start a run** asks for the pull request's number, the Agents API refuses a commit for it
  (400), and an engineering agent never starts it (409). The web app reads the same rule
  (`pages/Agents/startRunRules.ts` `reviewsPullRequest`; both are held to `frontend/src/test/reviewFlows.json`).
- In a run started on a pull request (META's `review`), the conductor reads that map as `pr_files` of that pull
  request (`flow/conductor.py` `map_source`). Its view of the step gives the coordinator `settings.shard_by:
  pr_files`, with `source`, `rule`, `stored: {shard_by: pr_pages}` and the reason beside it. The board then records
  the map's `fan_out` row with `source: pr_files`, `rule: pr_pages_review` and its `reason` (tenet 2). The run's copy of
  the flow and every stored revision stay as saved (D1).
- Every other `pr_pages` map keeps its meaning, the repository's pull requests, in every run. That includes a map with
  a mapper among its steps. The same saved flow in a run started on a commit (a run from before 8.00.00) also keeps
  it, and stops at its map as before. The rule changes no flow that ran before: a `pr_pages` map followed only by PR
  reviewers always stopped at a person, since the PR reviewer reads no page of the repository's pull requests.

**The way of working in a flow** (8.00.00, `flow/dial_steps.py`). The conductor reads the dial too, not only the
broker. A run's start reads the starter's way of working (`connectors/dial.py`, failing closed: no stored mode, a mode
it does not know or a starter who is not a person reads Human-driven) and records it on META as `dial`. The conductor
then holds every step that commits (an agent step of the committer or the PR author, or a board one of them claims):
- **Human-driven**: the run stops before the step (`stopped`), so no committing task is ever posted; a person's
  decision there goes on without it, and the flow ends without a push.
- **AI-assisted**: the step waits for a person's go on it (`awaiting_go`), one go per committing step:
  `POST /agents/engineering/<run_id>/go` with `{step}`, recorded as `STEP#<step>#go` (who, when, why), taken only while
  the step waits for it. The go also writes the run's own go (`GO#person`) and resumes the run from that step. A Resume
  alone never passes the step. The run workspace's **Give the go** gives it (the overview's `awaiting_go`).
- **AI-driven**: unchanged.

A quality gate is no committing step, but its revisers include the committer. So while the dial would hold a commit
(Human-driven, and AI-assisted, whose go is given on a committing step, never on a gate), a committer's task posted at
a gate is refused (`forbidden`, `dial_steps.gate_commit_refusal`): the coordinator posts the fix as a fixer's patch
instead, which the flow's committing step commits under its own hold. The gate runner's and fixers' tasks are posted
as before.

A run started before 8.00.00 has no `dial` and runs as it did. The broker still reads the starter's mode again, live,
before every push and pull request (defence in depth): a mode lowered during a run holds at once, and a mode raised
during a run applies to its next run (a Restart's child run reads the restarter's mode). A Restart never takes a
committing step a person went past as done.

#### Calling another flow (`call_flow`)

A `call_flow` step (`voc-datalake/lambda/shared/flow_expand.py`) runs another saved flow at a pinned revision,
`{flow: '<workflow_id>@<revision>', inputs?, budget_share?}`. It is expanded into the run's copy at the start, so the
runtime sees a flat flow with steps named `<call>.<step>`. Refused: more than 2 deep, more than 60 steps, a cycle.

## The quality gate

**The packs** (`voc-datalake/templates/orchestration/gates/`,
[README](../voc-datalake/templates/orchestration/gates/README.md)): `python`, `typescript`, `rust` and `java`
(`python-ts` and `rust-ts` are aliases of their two), each a `manifest.toml` (schema voc-gate-pack/1: the languages'
markers, the tools and their versions, the registries the dependency step may reach, the ordered steps). Detection
finds every root of a monorepo, and a step runs only where the repository uses its tool. A repository with
`scripts/validate.sh` runs that instead of the pack's checks, after the dependency steps. Only the dependency
(`setup`) steps get the network. A check that looked at nothing fails. The gate runner runs the packs with `run_gate`
in its sandbox (`/opt/voc/gates` in the images); the same logic is a CLI,
`python -m engineering.quality_gate plan|check|gate` (its `gate` is review-only: the first blocking round stops it).

**The step** (`voc-datalake/lambda/engineering/quality_gate/`):

1. **Deterministic checks** (`checks.py`, `runner.py`) on a fresh checkout of the whole tree, every round. Red checks
   are blocking findings; no model is called.
2. **Review rounds**, up to N (default 3, at most 5), of fresh single-turn reviewers (security and quality blocking,
   first-principles advisory), Sonnet 5.5 unless a reviewer's `model_id` names another (the `agent_worker` surface's
   built-in default, `quality_gate/models.py`). Blocking findings go back to the fixer or builder
   as tasks; the fix is committed and commit-reviewed, and the next round starts.
3. **Final go** by an agent that neither wrote nor reviewed the change (`gate.py`, `review.py`; Opus 5.5, the
   `agent_reviewer` surface's built-in default, unless the step's `final_go_model` names another): GO (`gate.go`) or
   NO-GO (`gate.no_go`) with reasons.

It stops at a person (accept, another round, stop) when the rounds run out (`loop_exhausted`, `no_fail_path`), on a
NO-GO, and for `verification`: a change to `scripts/validate.sh`, an oversized diff, a repository no check covers, a
model or runner failure, or an answer that twice breaks its contract. The **gate record** (`record.py`: the tree's
hash, the rounds, each finding and its outcome, the verdict, who accepted anything) is written either way, never with
a GO when it stopped. It holds summaries, never raw tool output, and goes into the pull request's description.

## Runtime: one AgentCore session per agent

Code: voc-datalake/lambda/engineering/runtime, the images in voc-datalake/templates/orchestration/images, the stacks
`voc-datalake/lib/stacks/engineering-runtime.ts` and `voc-datalake/lib/stacks/engineering-agentcore.ts`; deployed
with the engineering agents, by default (`-c engineeringAgents=false` leaves them out). Each agent runs in its own
Amazon Bedrock AgentCore Runtime session (V2), its own microVM, billed per second for the CPU it uses and its
memory: 8 hours per session, 5,000 active sessions per
account, arm64 images up to 10 GB in ECR serving `/ping` and `/invocations` on port 8080 (`runtime/agentcore.py`).
Not yet checked against AWS: the answers' shapes, the IAM action names, the Mountpoint mount, whether AgentCore logs
an invocation's payload (the `session` invocation carries STS keys), and whether VPC mode needs the deployer's
`iam:CreateServiceLinkedRole` once.

- **Sessions and the runner.** `InvokeAgentRuntime` with a new `runtimeSessionId` (`voc-<run>-<agent>-<nonce>`) runs
  the runner's `start` once (the agent's ids and its two egress allowlists: nothing in the session can widen its
  egress); `session`, `status`, `hold` and `wake` are later invocations, `StopRuntimeSession` ends it. Port 8080 is
  the service's only; the harness has its own loopback API on 8081 (`/exec`, `/status`), so an agent cannot start,
  renew or wake itself. The supervisor's commands (checkout, then harness) are 60 s `InvokeAgentRuntimeCommand`
  calls that start or poll a runner job; a repository command runs at most an hour.
- **Sizes and idle.** Every agent gets 2 vCPU and 8 GB; build-and-test roles (`-c engineeringBuildRoles`, the gate
  runner by default) use a build runtime per language, bursting to 8 vCPU, 32 GB and a 32 GB disk, only with
  `-c engineeringBuildMemoryMiB=8192` (0, the default: none). Check first that the region's CloudFormation has the
  runtime's `ResourceConfigurations` property (`lib/stacks/engineering-agentcore.ts`): where it has not, the deploy
  fails its early validation. `idleRuntimeSessionTimeout` 3,600, `maxLifetime` 28,800; `time_of_last_update` is
  the runner's last real work, never a ping (`unit_runner.Runner.ping`).
- **MMDSv2** (checked 2026-11-17). AgentCore rejects a runtime without `metadataConfiguration: {requireMMDSV2: true}`.
  Neither aws-cdk-lib nor CloudFormation can set it yet; the service sets it on the runtimes CloudFormation makes.
  Once the property exists, set it explicitly and pin it in `engineering-agentcore.test.ts`.
- **Limits and failures.** A run whose agents at once exceed `-c engineeringMaxSessions` (5,000) is refused before
  anything is written. With no room (`ServiceQuotaExceededException`, `ThrottlingException`) a launch is refused
  (`SessionsFull`) and a continuation waits (`waiting`), retried each tick up to 30 times, then paused for a person.
  A session no row names is stopped, or kept on a `LOST#<session id>` row that every tick stops and prices; a failed
  stop is `stop_pending`. A runner ends every command once its role session lapses unrenewed.

**The walls.** The container runs as root without CAP_NET_ADMIN (no iptables), `/proc/sys` read-only, with user
namespaces open and a link-local way out. `walls.sh` (templates/orchestration/images/common) checks at every start:
the iptables firewall where allowed, else per user (`unit`, the agent; `code`, repository code) a user and network
namespace with only a loopback (`unit_runner.own_namespaces`). Behind namespaces each command drops every capability
and reaches the runner only through Unix sockets in `/run/voc-net`, mode 0600 and checked by uid: `unit`'s agent API
(8081) and proxy (3128), `code`'s dependency-step proxy (3129, removed once other repository code runs); other
repository code reaches nothing. No command reaches a link-local address, a metadata endpoint or a name server. The
runner starts an agent only behind an egress wall and both proxies, the dependency step only behind a code wall, and
repository code only with a hard-link guard (a tmpfs `/run/voc`, or `protected_hardlinks` on); otherwise it fails
closed. The walls that held are recorded per language (`WS#<ws>#SANDBOX` / `LANG#<language>`, `runtime/sandbox.py`)
for [readiness](#readiness-75000)'s `sandbox` check. If the service closes user namespaces, every start is refused.

- **Two allowlists, two proxies.** VPC mode in the deployment's subnets (`-c engineeringAgentNetwork`), a security
  group with nothing in and only TCP 443 out. `runtime/egress.py` (`egress.split`) parts the allowlist between two
  root proxies (HTTPS `CONNECT` to 443 only): the agent's (`unit`, 3128): Bedrock in its region, its two buckets' own
  S3 endpoints, the board's and broker's function URLs, never a registry; the dependency step's (`code`, 3129): its
  language's registries and at most 10 extra hosts (never one shaped like an agent host), and (8.00.00) a run on a
  self-managed GitLab's connection, its instance, for that run's agents that run code only (`egress_allowlist`'s
  `repository_host`, from the run's META, which its start copied from the stored connection; the agent never reaches
  it: the broker holds the token). Each proxy resolves names
  itself and refuses link-local, loopback, metadata and IPv4-carrying IPv6 answers. Commands get `HTTPS_PROXY`.
- **The recommended network** (the deployer's; the stack makes none, TENETS.md tenet 7; cost in
  [deployment.md](deployment.md)): private subnets, an S3 gateway endpoint, a Bedrock runtime interface endpoint
  allowing only this account's principals, and a NAT gateway for registries and function URLs.
- **Roles.** The runtimes' execution role pulls images and writes logs, nothing else. The launcher (the supervisor's
  code) assumes one fixed role per agent role (`[<prefix>-]voc-eng-<role>-<account>-<region>`, roles as
  `connectors/identity.py`'s AGENT_ROLES) for
  15 minutes, tagged `ws`, `run`, `agent`, `connection`, named `<run>.<agent index>` (index 0 to 999), which the broker
  and the board read as the caller. The runner keeps it as `unit`'s `credential_process` answer in `/run/voc`, never
  for repository code; the supervisor renews it under 6 minutes left and refuses a stopped run's agents. The agent
  roles trust only the supervisor's and delivery function's roles. An agent role reads its connection's cache prefix
  and its run's keys in `voc-eng-workspace` (`ws/<ws>/runs/<run>/`), writes only `ws/<ws>/runs/<run>/<agent>/`
  (create-only), calls only the board's and broker's function URLs, puts bus events only with its own source
  (`voc.engineering/agent/<role>/<ws>/<run>/<agent>`, the coordinator's `voc.engineering/conductor/<ws>/<run>`, as
  `bus/senders.py` parses), calls only the allowlisted Claude models and deletes nothing.
- **No host token in any session.** The [broker](#repository-connectors) makes every host write; the cache writer
  mints a read-only token for its own fetch only.
- **Repository code in a box of its own.** Repository code runs as `code` (own PID namespace and `/proc`; outside the
  dependency step, no network), writes only `/work/repo` and owns nothing on any `PATH`. The dependency step runs
  before any other repository code and is refused after. Every command runs under `setpriv --no-new-privs
  --bounding-set=-all`; the image keeps no setuid file.
- **Sparse partial clones.** The runner mounts the connection's cache prefix read-only at `/mnt/voc-cache` (files
  shown as `unit`'s); the agent clones `/mnt/voc-cache/<commit>/g<N>/repo.git` with `--depth=1 --filter=blob:none`
  and a sparse checkout of its task's paths (at most 200). Its git directory, `/work/repo.git`, is closed to `code`,
  and its git names `--git-dir` and `--work-tree`, with hooks, system config and credential helpers off. Repository
  code gets `safe.directory` for exactly `/work/repo` and `/work/repo.git` and `GIT_OPTIONAL_LOCKS=0`
  (`unit_runner.code_git_env`), so read-only git works; writes to the git directory still fail.

**The checkout cache.** Its writer is `voc-engineering-cache` (`voc-datalake/lambda/engineering/connectors/cache.py`,
layout in `cache_layout.py`, CDK `lib/stacks/engineering-cache.ts`, a hash-pinned container image from
`voc-datalake/engineering-cache/Dockerfile`), which runs no repository code.
- *Layout.* In the raw bucket, `engineering/cache/<scope>/<connection>/<commit>/g<N>/repo.git/…`: a bare repository
  with the commit at depth 1 on `refs/heads/voc-base`, complete only once its create-only `READY` manifest (each file's
  size and sha256) is written last. `<scope>` is the run's engineering scope (`default`, or a workspace id; 8.00.00,
  D8): connection ids repeat across workspaces, so the runtime sends the fill in the run's scope (`scoped_request`),
  the writer enters it (the connection's credential, its claim row and the entry's keys are that scope's, never the
  deployment's for a workspace's run), and each agent session mounts and may read only
  `engineering/cache/${aws:PrincipalTag/ws}/${aws:PrincipalTag/connection}/*`. Entries written before 8.00.00
  (`engineering/cache/<connection>/…`) are no longer read; the lifecycle rule expires them, and a run's first launch
  after the upgrade fills its commit again. `N = floor(epoch seconds / 14 days)`; a launch uses `N`, or `N - 1` written under 28 days
  ago, else fills `N`. Entries expire 30 days after writing (S3 lifecycle).
- *The fill.* A depth-1 fetch from `https://github.com/<owner>/<repo>.git` with a `contents: read` installation token
  (revoked after) or `https://<instance>/<namespace>/<project>.git` (gitlab.com, or the connection's self-managed
  instance, its name resolved again to public addresses first) with the connection's project access token, each
  only as an `extraHeader` in the fetch's environment, never in a URL, argument, file or log. Fills are kept apart by
  a 300 s claim, `WS#<ws>#CACHE#<connection>` / `COMMIT#<commit>#G#<N>` (`CacheBusy`). Bounds: 240 s, 2 GB memory,
  3 GB scratch, 150 s fetch, 1 GB and 1,000 files per entry. A failure a retry may pass is `CacheFailed`; one it
  would meet again (no such commit or repository, a token refused, `fsck error`, too large) is `EntryRefused`.
- *Who reads, and when.* The runtime fills before launching a coordinator (a start, a whole-run Resume). Every launch
  is refused (`RuntimeRefused`, 409) while the commit has no usable generation or `N`'s names another repository; a
  launch records its generation, which the agent clones. Finding only `N - 1`, a launch or continuation fills `N` in
  the background. A refusal, or a third transient failure in a row (`cache_failures` on META, or a streak over an
  hour), sends the run to a person at `checkout_cache`; an agent with no usable entry is held, not crashed.
- *IAM.* The writer may `s3:PutObject` under `engineering/cache/*` only (READY only with `If-None-Match`), read READY,
  its connections' SSM parameters and claim rows; no list or delete. The supervisor and delivery roles read READY only
  (a missing one is 403). The raw bucket's `DenyEngineeringCacheWritesButTheWriters` denies writes there to all but
  `voc-engineering-cache-<account>-<region>`. Data Explorer refuses saves under `engineering/`, but can preview them.

<a id="the-dependency-caches"></a>**The dependency caches** (8.00.00). The same function's dependency mode
(`voc-datalake/lambda/engineering/connectors/deps_fill.py`; parsers `lockfiles.py`, downloads `registries.py`, keys
`deps_store.py` and `cache_layout.py`, the layout shared with the gate's reader in `deps_layout.py`) fills one entry per
(connection, lockfile hash, generation), and runs no repository code: it parses the lock file as data and downloads.
- *Layout.* `engineering/cache/<scope>/<connection>/deps/<lockfile hash>/g<N>/` (the scope as the checkout's, handed on
  with each dependency fill): `LOCKFILE` (the lock file's bytes; the hash is
  their sha256), `store/` (npm: its content store, `_cacache/content-v2/sha512/…`, each tarball under the sha512 its
  lock file pins; pip: the wheels; Cargo: a local registry, `index/…` with the locked versions' index lines and
  `<name>-<version>.crate`), and `READY` last (each file's size and sha256, `usable_until` 28 days after writing).
  Every object is written create-only (`If-None-Match: *`), each artifact with its sha256 for S3 to check. `N` is the
  checkout cache's generation.
- *When.* A checkout fill that made its entry, with 30 s of its deadline left, lists the commit in the bare repository
  it just fetched (`git ls-tree`, `git cat-file`: object reads only), keeps up to 10 lock files (`package-lock.json`,
  `requirements.txt`, `requirements-dev.txt`, `Cargo.lock`, outside `node_modules`, `vendor`, `target` and the like;
  16 MB each) the parsers accept, stashes each as its entry's `LOCKFILE` and starts a dependency fill of it with an
  asynchronous invoke of its own function, unless its `READY` is there. Best effort: nothing waits for it, and a
  failure never fails the checkout. An entry already cached before 8.00.00 gets its dependency fills with its next
  generation (within 14 days).
- *The fill.* A claim row per entry (`WS#<ws>#CACHE#<connection>` / `DEPS#<hash>#G#<N>`) keeps fills apart. The lock
  file read back must have the hash its key names. Every artifact needs its pinned hash and a URL on the public
  registries (`registries.py` `REGISTRY_HOSTS`: npm, PyPI, crates.io, the Go module proxy, Maven Central; https on
  443, no user name, no redirect followed); a requirements file's wheels come from PyPI's file list of each pinned
  version (those whose sha256 is pinned, for Linux on arm64 or any platform), Cargo's index lines from the sparse
  index (each checked to carry the lock's checksum). A package for another OS or CPU is left out, as npm leaves it
  out. Each download (8 at once) is checked against its pinned hash before it is stored. Bounds: 256 MB per artifact,
  2 GB and 20,000 files per entry. A lock file with a missing or mismatched hash, a git or path dependency, another
  registry, an unpinned requirement or a requirements option (`-r`, `-e`, an index or a link), or an entry past a cap
  writes `REFUSED` with its reason and ends the entry for this generation (the gate installs online). A fill that runs
  out of its time hands itself on, keeping what it stored, at most 8 times; a registry that is down or rate limiting
  ends it (`CacheFailed`; the next checkout fill with the same lock file starts it again).
- *Egress and cost.* The function runs in no VPC, on Lambda's own internet access, as its checkout fetch reaches the
  repository host: no NAT, endpoint or other fixed cost. The allowlist is the filler's code (`check_url`), never
  configuration. Pay per use: invocations, S3 storage (expired with the checkouts at 30 days) and requests.
- *The offline install.* The gate runner's harness (`runtime/harness/deps_cache.py`) takes, for each root's lock file,
  the sha256 of its bytes in the checkout (a task that edits the lock file has another, so it installs online) and the
  newest generation whose `READY` names that hash and kind and is not past `usable_until`, in its read-only mount
  (`/mnt/voc-cache/deps/…`). The packs' `deps_cache` condition holds then, and the setup step's `{deps}` is the
  entry's `store/` (`quality_gate/packs.py`): `npm ci --offline` from npm's cache filled from it (`ts.install`,
  `py.node-tools`), `pip install --no-index --find-links {deps} --require-hashes` (`py.install`), and `cargo fetch
  --locked --offline` with crates.io replaced by the local registry in cargo's home for the session's later cargo
  commands (`rust.fetch`; the config it writes is marked `# voc-deps`, its online form removes only that one, and
  neither touches a config of cargo's home it did not write). Without a usable entry each step installs from the
  registries as before.
- *IAM.* The writer's role also holds `s3:GetObject` on `engineering/cache/*/deps/*` (the stashed lock file, an
  artifact already stored), `kms:Decrypt` on the stack's key through S3 for those keys only, and
  `lambda:InvokeFunction` on itself by name (`lib/stacks/engineering-cache.ts`).

**The run.** `start_run` (from `POST /agents/engineering/runs` via voc-engineering-start) writes `WS#<ws>#RUN#<run>` /
`META` (caps, goal, repository, flow, connection, base commit, language) with its `coordinate` task, lists it in
`WS#<ws>#RUNS` and launches `coordinator-1`. A failed coordinator launch sends the run to a person; a whole-run Resume
replaces a crashed coordinator, never one a person shut down. Each status change writes a
`RUNLOG#<at>#<status>#<hex>` row with its actor (`unattributed`, `supervisor`, or `erased:person` after an erasure,
[source-policies.md](source-policies.md)). Since 8.00.00 a run's history rows (`RUNLOG#`, and its board's `TASKLOG#`)
are audit rows in its own audit partition, `WS#<ws>#AUDIT#engineering#run#<run>`, sort keys as before: create-only,
covered by the audit-row guard (the supervisor's, the start function's and the board's writes policies in VocCoreStack,
`lib/stacks/engineering-core-writes.ts`, and the delivery function's role are their writers), and they name nobody:
who made each change is a row of its own in the run's partition, `ACTOR#<the history row's sort key>` (its `actor`),
which the history row names by `actor_sk` and an erasure by email rewrites to the marker; every reader reads the rows
written before in the run's partition too, and joins each newer row's actor back. What a person typed on a history row (a signal's note, a caps raise's
reason, a block's reason on the board's `TASKLOG#` row) is, since 8.00.00, a row of its own in the run's partition,
`NOTE#<the history row's sort key>`, which the history row names by `note_sk` (`lambda/engineering/run_history.py`):
an erasure by email can redact it while the history row stays as written. Rows from before keep their note inline.
`end_run` sets `done`, `failed` or `stopped`, ends every session and hands
on the retrospective ([the learning loop](#getting-better-skills-the-coach-the-learning-loop-memory)).

- **Rows.** One `AGENT#<agent>` row per agent: session, runtime ARN, boot step, continuations, checkpoint, inspection
  data, role, model, skill version, tokens, and seconds priced at `-c engineeringSessionRates` ([Cost](#cost)). Every
  write is conditional, every move claims the row for 5 minutes.
- **Activity decides.** No progress for 10 minutes (2 to 60): a check-in; none 3 minutes later: re-posted
  (`timed_out`). A model call in flight is progress. An unrenewed 3-minute lease, three failed ticks or a 30-minute
  boot is a crash; a task timed out twice is split or goes to a person. Past a token or cost cap every agent is held
  and the run goes to a person. Since 8.00.00 (G204) an administrator may raise its caps from the run's page (`POST
  /agents/engineering/<run_id>/caps` `{max_cost_usd?, max_tokens?, reason}`, through voc-engineering-start's
  `raise_caps`, `runtime/run_caps_raise.py`): only up, never past the deployment's own caps (`-c engineeringRunCapUsd`,
  `-c engineeringRunTokenCap`) and, with the hard cap on, never past what the flow has left this month after its other
  live runs' holds (the run's own hold raised to the new cap in the same transaction, so a start beside it sees it;
  8.00.00 review); recorded with
  who, when, before and after on the run's `RUNLOG#…#caps_raised#…` row (why on its note row) and in the engineering
  audit; then the
  run's Resume goes on. An open wait is outside every
  clock: held (no CPU), woken for a signal or its end, after 45 minutes checkpointed and held without a session.
- **The supervisor.** voc-engineering-runtime, every minute by an EventBridge rule `start_run` enables and an empty run
  list disables. A tick renews, boots (`supervisor.BOOT_WAIT_SECONDS`, 40 s), judges, ends, continues and re-posts
  (`runtime/board_bus.py`), and posts `signal.*`, `run.health` and `run.agent_*` as `voc.engineering/supervisor`.
  Metrics `EngineeringSupervisorHeartbeat`, `EngineeringLiveSessions`; failed deliveries go to `voc-engineering-dlq`;
  an errors alarm with `-c engineeringSupervisorAlarm=true`.
- **The run monitor's controls** (`signal`): Save, Pause, Resume, Shut down (forced after 3 minutes) and Stop now, per
  agent or run; `busy` means send again, `stale` another attempt. A run's Stop now, or Shut down with no live session,
  ends it at once (`runtime/stop.py`); otherwise it ends once no session is left or after `STOP_GRACE_SECONDS` (600).
- **Continuation.** At 7 h 30 (1 h to 7 h 40) an agent checkpoints and exits 75 and continues in a new session; not
  paused by 7 h 50 is a crash, continued twice at most, then re-posted. A checkout that fails with its own exit code
  sends the run to a person at `checkout_failed`. Checkpoints are new objects under
  `ws/<ws>/runs/<run>/<agent>/commits/<sha>/_checkpoints/attempt-<n>/<seq>-<nonce>.json` (patch under
  `_patches/attempt-<n>/`); the newest valid one of the last 5, at most 256 KB, with no secret, is restored. Output is
  masked for credentials and cut to 4,000 characters per stream in a command's result; since 8.00.00 the runner also
  pages a finished command's whole stream to the agent (masked, cut at line ends, up to 8 MB), which `run` keeps
  ([Fences and tools](#fences-and-tools)).
- **Delivery.** voc-engineering-delivery, invoked by the inbox router, records each message once
  (`INBOX#<addressee>#<inbox_seq>#<event_id>`, marker `INBOXEVT#<event_id>`) and wakes live addressees (10 minutes,
  `wake_grace`), never in an ended, 30-day or over-budget run; failures retry twice, then `voc-engineering-dlq`.

**The run coordinator** plans and changes no code: the Converse loop on its versioned skill
(`runtime/harness/skills.py`, `coordinator@1`) with that skill's tools only (read the board and pack, post a task,
launch an agent on the run's own connection and commit, report, save, finish).

- **The harness.** voc-datalake/lambda/engineering/runtime/harness, run as `/opt/voc/python/bin/python3 -I /opt/voc/harness.py
  run --adapter converse|kiro --model <id>` from root-owned `/opt/voc`. Board and inbox via `harness/board_client.py`
  (`VOC_BOARD_URL`), broker via `harness/broker_client.py` (`VOC_BROKER_URL`), signed as the agent's session; refusals
  are results the model reads, writes are never retried. A fresh start claims its task; a continuation keeps its lease
  epoch. A session ending without its finish sends its task to a person. Tools: the checkout's files (no links, no
  `.git`), repository commands, the dependency step, progress, checkpoint, submit (a patch up to 50 MB, to the broker),
  finish, plus its skill's tools within its role's ([the agent catalog](#the-agent-catalog)). Everything from the
  repository, pack, memory or a checkpoint is fenced as data. Converse pauses after 150 turns, or once a call's prompt
  passes 120,000 tokens, its cached part included; since 8.00.00 it first compacts the conversation at 100,000
  ([Compaction inside a session](#compaction-inside-a-session-80000)), so the pause is the fallback.
  Every skill runs on Converse; kiro-cli has its own adapter, for the roles a deployment moves to it with
  `-c engineeringHarness` ([The Kiro harness](#the-kiro-harness-75300)). 8.00.00 removed the CLI adapter
  (`--adapter cli`), which no image ever installed a CLI for. Python 3.15 (8.00.00; 3.11 and 3.12 before, each base's
  system python3): every image installs one pinned CPython 3.15.3 for the harness at `/opt/voc/python`
  (python-build-standalone's `20261215` aarch64 build, its tarball checked against the release's SHA256SUMS:
  `templates/orchestration/images/common/install-python.sh`), on which the runner, the harness, its tool server, the
  code knowledge base's indexer and the namespaces' forwarder run; it is on no PATH, and no image installs its
  distribution's python3. boto3 `BOTO3_VERSION`, with every distribution it needs, from one hashed lock file
  (`templates/orchestration/images/common/harness-requirements.txt`: wheels only, each checked against its sha256,
  nothing resolved at build time; 8.00.00 review: before, boto3 was pinned by version alone and its dependencies
  resolved to the newest at build time); a `BOTO3_VERSION` other than the lock's boto3 fails the build.
- **Images.** python, node, rust and java on one base (Mountpoint pinned by `MOUNTPOINT_VERSION` and
  `MOUNTPOINT_SHA256`), linux/arm64, one entry point with `walls.sh`. A repository under test on the python image
  builds with that image's own Python, 3.15 since 8.00.00 (`python:3.15.3-slim-bookworm`, the python gate pack's
  `[image] python = "3.15"`; 3.12 before): a repository that pins a release with no cp315 wheel fails its wheels-only
  dependency step. The stack makes one ECR repository per language,
  `[<prefix>-]voc-eng-<language>-<account>-<region>` (immutable tags, scanned on push, its URI the output
  `EngineeringImageRepository<Language>`), and a runtime for a language only once `-c engineeringImages` names its
  pushed tag or `sha256:` digest (`{}` by default: every launch refused); `-c engineeringImages` without
  `-c engineeringAgentNetwork` fails the synth. `npm run images:build -- <language> <tag> --push` builds and pushes
  one ([deployment.md](deployment.md)).
- **Behind an interface.** The AgentCore implementation, and a local fake kept with the tests (no sandbox; the
  deployed runtime cannot pick it).

### Which skill an agent runs

A launch resolves the agent's skill once (`lambda/engineering/skills/resolve.py`) and records it on the session row
(`skill_version`): the flow step's pin (`params.skill_version` `v<n>`, or `gate-runner@v<n>`; accepted versions
only), else the connection's current version (`SkillStore.current`, else the shared one), else the role's bundled
template `<role>@template-<version>` from the orchestration bundle, compiled from `templates/orchestration/` by
`npm run orchestration:compile` (images ship it at `/opt/voc/orchestration/bundle.json`). A store that cannot be read
refuses the launch: a template never stands in for an accepted version. The session fetches its record through the
board's `skill` op by that label (`board/api.py`); a failed fetch is a crash, never a fallback. `ToolBox` offers only
the skill's tools within its role's. A fresh start's brief also takes the task's approved lessons (the board's
`memory` op, as the flow's `memory: {recall, scopes, limit}` sets; never a person's), fenced as data.

### Fences and tools

Every tool result carrying outside text is a redacted DATA block (`quality_gate/text.data_block`) between
`<<<DATA <name> <fence>>>>` and `<<<END DATA <name> <fence>>>>`, the fence a per-session nonce. Tools: `read_issue`;
`write_triage` (understander: one `voc-triage/1` record, `runtime/outputs.py`, copied at the end to
`ISSUE_TRIAGE#<ws>`); `post_comment` (code spans only) and `label_issue` (`voc-triage/<kind>`, `voc-severity/s<n>`;
[Repository connectors](#repository-connectors)); `run_gate` (the packs plan per-language checks, run as `code` in the
sandbox; a gate runner's GO needs it); `read_gate_record` and `read_findings` (final go, and the PR author).

The file tools (8.00.00; the ideas are pi's, `earendil-works/pi`, MIT, the code the platform's own):

- **`read_file` reads in pages.** `offset` (the first line, from 1) and `limit` (lines); a page holds at most 2,000
  lines or 50 KB, whichever comes first, of a file's first 16 MB (`harness/read_pages.py`). A page that stops before
  the end is followed, outside its DATA block, by the lines shown, how many the file has and the offset to read on
  from; an offset past the end is refused with the file's line count. A file under a page, read from its first line,
  reads as before, with no note. Its refusals stay: a link, a hard link, `..`, `.git`, an absolute path, anything but
  a regular file. A binary file is not refused (as before, it is decoded with replacement characters).
- **`run` keeps a head and a tail.** A stream longer than 8,000 bytes shows its first 2,000 and last 6,000 bytes
  (each cut at a line end), says how many bytes in the middle are not shown, and names the file in the agent's home
  (`$HOME/.voc/outputs/run-<ns>-<hex>-<stream>.txt`, 0600, the newest 40 kept) that holds the whole stream as the
  runner masked it (up to 8 MB: past that, the tail is the stream's real end). `read_file` reads that file, by the
  path the result gave, in the same pages: the one path outside the checkout it reads (`harness/command_output.py`;
  the runner's `GET /exec/<id>/output/<stream>?offset=<n>`, on the agent's own API only).
- **`edit_file` replaces exact text.** `path`, `old_text`, `new_text` and `replace_all` (false when left out): the
  edit is refused, with nothing written, when `old_text` is not in the file, or appears more than once without
  `replace_all` (the refusal says how many times). The file keeps its line ends (in a file whose every line ends in
  CRLF, both texts are matched and written with CRLF), an executable file stays executable, and a file that is not
  UTF-8 text is refused. Its path rules are `write_file`'s; the transcript records it as a write (kind `edit`), and
  it is offered to the roles that run code, on the cards that list `write_file` (fixer, builder), whose skills say to
  prefer it for a small change (`harness/file_edit.py`).

### The skills library

Shared skills live in `voc-datalake/templates/orchestration/skills/<name>/` (`SKILL.md`, `references/<file>.md`); each
card's `skills:` names its own ([README](../voc-datalake/templates/orchestration/README.md#the-skills-library-75600)).
The prompt lists them (`runtime/harness/library_tools.py`) and `read_skill(name, reference?)` returns one of the
role's own as data, at most 40,000 characters. A skill is guidance: it never changes the task, tools, gates or rules.
Agents → Skills → Library shows them (`GET /agents/engineering/skill-library`, administrators). The 30 skills are
adapted from the ai-skill-factory plugin 2.0.0 (MIT, [THIRD-PARTY-LICENSES.md](../THIRD-PARTY-LICENSES.md)).

### Transcripts and the run's manifest

Each session writes a redacted `voc-transcript/1` transcript (`runtime/harness/transcript.py`), create-only, under
`ws/<ws>/runs/<run>/<agent>/commits/<sha>/_transcripts/attempt-<n>/`, flushed every 15 s and at checkpoints. When the
run stops moving, `runtime/manifest.py` writes `ws/<ws>/runs/<run>/_manifest/v<nnnn>.json` (each agent's role,
skill, model, tokens, cost) and an index entry under `ws/<ws>/transcripts-index/<flow>/<yyyy-mm-dd>/`. They are kept
forever, removed only by an erasure that requires it or a workspace's hard delete. A workspace's export carries them
among its engineering objects, each scanned for credentials and redacted before it is written (8.00.00:
`lambda/jobs/workspace_export/secret_scan.py`; one that cannot be scanned is left out, listed `not_scanned`).

### Learn, every flow's last step

Learn (`learning/loop.py`; [below](#getting-better-skills-the-coach-the-learning-loop-memory)) runs at a run's end, or
72 hours (`learn.after_needs_human_hours`) after it stopped at a person, and (8.00.00) at each learning loop or memory
write step of its flow, over the attempts so far ([the flow a run follows](#the-flow-a-run-follows)), the step and the
end sharing the run's three. The flow's start step sets `learn: {enabled,
model, budget_share, roles, after_needs_human_hours}`. The coach reads bounded, fenced transcript excerpts; its calls
count in the run's spend (`LEARN#spend`) and stop at `budget_share` of the cost cap. A proposal still needs the
benchmark gate and an administrator's accept: since 8.00.00 the platform measures a coach's version in a benchmark
session of its own, inside the same share ([Evaluation](#evaluation)).

### Steering, Restart and the runs list

- **Steering goes to the orchestrator only.** `POST …/steer {text, about?}` is `msg.steer` to the conductor. The
  coordinator relays it (`relay_steering`, 1 KB) or sets the run's direction (`set_direction`, a create-only
  `DIRECTION#v<nnnnnn>` row). Steering is fenced below the platform rules and never changes tools, gates, the dial,
  scope or rules ([the run workspace](autonomous-agents.md#the-run-workspace)).
- **Restart one agent** (`signal.restart {from: checkpoint | fresh}`); refused for a stopped run, past 30 days, with the
  budget spent, during a Stop, or for a fresh restart of the coordinator.
- **Resume or Restart an ended run** makes a child run, never a reopen: `POST …/restart {mode, agents?, base, model?,
  confirm}` (`runtime/restart.py`; 409 while live), seeding each taken-over task's patch and history under
  `ws/<ws>/runs/<child>/_seed/<task>/`; `base: head` rebases with `git apply --3way`.
- **The runs list**: `WS#<ws>#RUNLIST#<yyyy-mm>` / `RUN#<started_at>#<run>` rows with status, cost and parent.
  `max_parallel` (1 to 50) caps a step's launches.

### The coordinator waits for its agents

`wait_for_agents` (`runtime/harness/waiting.py`) holds the coordinator until news (a task's end, a question,
steering, a pause) or 25 minutes, its microVM suspended meanwhile and resumed by the conductor's notice. Its `finish`
is refused while an agent still works and the run can go on (`waiting.finish_refusal`).

### Run controls reach the agents (7.51.02)

Steering and Reply: the Agents API publishes `msg.steer` and `msg.answer` itself (`events:PutEvents` on the bus, source
`voc.engineering/api`, those two types only; `lib/stacks/api-engineering-voice.ts`). Pause, Resume, Save and an
agent's signals go through voc-engineering-start's `signal_run` (`runtime/run_signals.py`), which checks the run,
writes a `RUNLOG#` row and hands the signal to the runtime; the Agents API never invokes voc-engineering-runtime. The
overview's `steer_available`, `signals_available` and `stop_available` show which controls work.

### MCP for runs

`/mcp/global` has five tools ([docs/mcp.md](mcp.md#engineering-runs-75300)): `engineering_runs_list`,
`engineering_run_get`, `engineering_run_analysis` (the retrospective, labelled model text), `engineering_run_steer`
and `engineering_run_request`. Only a write token of a current administrator; the call is never an admin. A start is
a request an administrator confirms in Agents → Runs (pending 24 hours, at most 3 per token); acting tools are held to
20 an hour per token.

### Compaction inside a session (8.00.00)

The native harness's conversation grows with every turn. Once a call's whole prompt (its input and its prompt cache's
reads and writes) reaches 100,000 tokens, the loop compacts it in place before the next call
(`lambda/engineering/runtime/harness/compaction.py`, `converse_loop.py` `_compact`):

- its work is checkpointed first; the older part is summarised by the session's own model in a fixed format (`## Goal`,
  `## Decisions`, `## Open items`), and the harness adds `## Files read` and `## Files changed` from the tool calls
  themselves (`read_file`, `list_files`; `write_file`, `edit_file`), over every compaction of the session, never from
  the model's words;
- about the last 20,000 tokens are kept as they were, cut at an assistant reply so no tool result is kept without its
  call, and rendered as text: the replies' reasoning is never sent again under a changed conversation (reasoning blocks
  are bound to the prefix that produced them, the Fable 5.2 model card's "Preserved thinking"), so the new conversation
  is one message, as a model fallback's is;
- the summary and the kept part go back fenced as data with the session's fence, below the task's opening, the agent's
  notes and the messages it had since its last save;
- the transcript records a `compaction` event (why, the prompt's size, how many messages were summarised and kept, the
  files, the summary) and the summary call as a `model_call` with `purpose: compaction`; its tokens are on the status
  report, so the session's spend prices them like any turn. The run's thread shows one line for it.

A call Bedrock refuses for its context (a `ValidationException` about the input's length) is compacted and made once
more. The pause at 120,000 tokens, with a continuation in a new session from the agent's notes, stays the fallback:
when the summary call fails, is cut or refused, or leaves out a section (a `compaction_failed` event, and no further
compaction in that session), after four compactions in one session, when the conversation after its opening is too
short to summarise, and when a compacted conversation still overflows. Kiro is not changed.

### The Kiro harness (7.53.00)

Off by default (`lambda/engineering/runtime/harness/kiro.py`); no live session has run on the pinned kiro-cli yet.
An agent can run as
`kiro-cli acp --agent-engine=v3` instead of the Converse loop: `-c engineeringHarness` is `native`, `kiro` or
`kiro:<role>,<role>`. kiro-cli runs inside the harness's walls in an isolated home, with only the harness's tool
server (Kiro's own tools never offered), permissions allowed only for the session's tools. Its config comes from
`/opt/voc/orchestration/kiro-agents/`. The key is one SecureString per scope, `/[<prefix>-]voc/engineering-kiro/api-key`
for the deployment's own and `/[<prefix>-]voc/engineering-kiro/ws/<workspace id>/api-key` for a workspace's (8.00.00:
the routes inside a workspace store, remove, read and list that workspace's key alone, its state and listing lock in
its own `WS#{ws}#SETTINGS#engineering`, its audit in its own `WS#{ws}#AUDIT#engineering`; a workspace with none has none, never the deployment's; an agent's
Kiro session reads its own run's scope's key alone, by its session's `ws` tag), which
a deployment administrator stores in Administration → Engineering agents → Kiro CLI
(`shared/agents_engineering_kiro_routes.py`): `PUT /agents/engineering/kiro-key` `{key}` stores or replaces it,
`DELETE` removes it (every role is then back on the native harness), `GET /agents/engineering/kiro` answers its last
four characters, who stored it and the models its last listing named, and `POST /agents/engineering/kiro/refresh`
lists them again. Each change writes an `AUDIT#engineering` row first (a workspace's in `WS#{ws}#AUDIT#engineering`;
both audit partitions the audit-row guard covers in voc-agents since 8.00.00: only the Agents API puts one, and no
role changes or removes one). The Agents API can put and delete the key but
never read it (`AgentsApiKiroKeyWrites`, a managed policy in VocCoreStack, `lib/stacks/engineering-kiro.ts`); only the
agent roles that run on Kiro read it. Egress adds
`runtime.<kiro region>.kiro.dev` and `management.<kiro region>.kiro.dev`, us-east-1 unless `-c engineeringKiroRegion`
names the key's own Kiro region (8.00.00, `runtime/egress.py` `kiro_service_hosts`); kiro-cli 3.12.0 is pinned
(`runtime/harness/kiro_pin.py`). Credits cost `-c engineeringKiroCreditPrice` (0.04 USD) each ([Cost](#cost)). Keep
`-c engineeringHarness=native` outside a test account.

### Kiro agent configs

`npm run orchestration:compile` writes one config per launchable role to
`voc-datalake/templates/orchestration/kiro-agents/<role>.json`: its card's model, the platform rules and skill as the
prompt, `tools: ["@voc"]` and an allow rule per card tool, no Kiro builtin. `orchestration:validate` refuses anything
else, and also runs `kiro-cli agent validate` when kiro-cli and `~/.config/voc-kiro/api-key` exist.

### The scheduled cross-run Learn pass (7.53.00)

Weekly, Mondays 06:00 UTC (the EventBridge Scheduler schedule `voc-eng-cross-run-learn`;
`-c engineeringCrossRunLearn` is `weekly`, the default, or `off`), at most 50 of each flow's runs of the last 28 days
are read together (`learning/cross_run.py`) for recurring failures, cost, convergence and budget
calibration, with one model call. **It applies nothing**: up to three lessons and two skill additions wait for an
administrator ([the administrators' actions](#the-administrators-actions)). The record is at
`ws/<ws>/learn/<flow>/<week>/v1.json`, read by `GET /agents/engineering/learn?flow=&week=` (administrators) and shown
on Agents → Runs narrowed to a flow (8.00.00, G204: its analysis and proposals labelled as model text, the week picked,
what the pass spent). **Run this week's Learn now** (`POST /agents/engineering/learn` `{flow}` → 202, through
voc-engineering-start's `learn_now`, `runtime/learn_now.py`) hands the schedule's own invocation on: the same pass, once
a week per flow (its week's claim), skipped when the flow's `learn.enabled` is false, its call booked to Learn's share of
the flow's monthly budget and not made when that share is spent; 409 `learn_off` while `-c engineeringCrossRunLearn=off`
(`ENGINEERING_CROSS_RUN_LEARN` on the Agents API), 409 `already_ran` once this week's record exists.

## Reports

`voc-datalake/lambda/engineering/reports/` (the `voc-engineering-reports` Lambda) builds commit, PR and goal reports
(`voc-report/1`) from what the run recorded (its META, each agent's metering, the board's tasks, the flow's steps and
the workspace objects their result keys name), each version new and create-only; administrators read them through
REST and in the run monitor's Reports panel. A PR report is refused without a readable gate record from the final go
at the PR's head. Since 8.00.00 the runtime asks for them (`reports/requests.py`, an asynchronous invoke by name, its
role's `AskTheReportBuilder`): at an ended run's retrospective, once its scorecards are written, a commit report for each
commit its agents recorded findings under (at most 20), the pull request's report (its head the commit of the last
final go's gate record) and the goal report; and the goal report again, a new version, after each failure the learning
loop learned from. The goal report says **what the agents learned** (the run's `LEARNED#` rows: the version the coach
proposed or why not, the lesson drafted; both wait for an administrator) and **what improved since the last run** (each
skill version's scorecard row against the role's newest earlier run: the same version's, else the previous version's;
`reports/learning.py`). The pull request's description stays the pr-author's, and the broker adds one line below it
naming the run's PR report in the web app (`engineering/run_pages.py`, 8.00.00): the run's page with `?report=pr`,
`https://<app>/agents/engineering/<run>?report=pr` (inside a workspace `/workspace/<slug>/…`, the slug read from its
`META`), which opens the inspector's Reports tab on the PR report once the run's end has built it, for a person signed
in. A pull request names no other address of the web app: an agent's description that names it is refused, and a line
it writes in the broker's form is dropped for the broker's own. No line where the broker is told no `FRONTEND_URL`, or
where the slug cannot be read (logged; the pull request opens without it). The grants: the broker's `FRONTEND_URL`
and a GetItem of a workspace's `META` held to `pk`, `sk` and `slug` (`grantWorkspaceSlugRead`).

## Getting better: skills, the coach, the learning loop, memory

Agents' skills are versioned in the skills store (`voc-datalake/lambda/engineering/skills/`), the coach
(`voc-datalake/lambda/engineering/coach/`) proposes versions from failures, the learning loop
(`voc-datalake/lambda/engineering/learning/`) runs after each run, and agent memory
(`voc-datalake/lambda/engineering/agent_memory/`) keeps learned lessons. Seeding a skill is adopting its template (a
proposal, below) and, since 8.00.00, promoting a connection's accepted version to the shared skill is `POST
/agents/engineering/skills/<role>/versions/<n>/promote?connection=` (below).

**Skills, visibly and reversibly.** A `voc-skill/1` record (`skills/model.py`, stored as `runtime/harness/skills.py`
reads it) holds the role, an allowlisted model, the `converse` harness, tool names, at most 500 instruction
lines and examples; never a budget, cap, the dial, permissions or safety. Rows in `voc-engineering`:
`WS#<ws>#SKILL#<connection>#<role>` (empty connection: the shared skill) with `HEAD`, one `VER#<version>` per version
(record, base, rule-made diff from `skills/diff.py`, why, claimed rates, `expected_case`, status; at most 256 KB) and
create-only `LOG#` rows, since 8.00.00 in an audit partition of their own, `WS#<ws>#AUDIT#engineering#skill#<connection>#<role>`
(a Registry card's `LOG#…#created` in `WS#<ws>#AUDIT#engineering#card#<id>`), which the audit-row guard covers: only
the Agents API's engineering writes policy may put a row there and no role may change or remove one; the log rows
written before stay in the skill's or card's partition and are read with the new ones. A connection reads its own current version, else the shared one. A proposal is used only once
an administrator accepts it, while its base is still current; a rollback is a new version restoring an earlier
accepted one. A shared skill starts from its role's bundled template, adopted (Seeding, below:
`…/skills/<role>/template/adopt`); 8.00.00 removed the unrouted seed from the harness's shipped record (G204).
**The benchmark gate on acceptance**: a version's benchmark is recorded once (`record_benchmark`), by the platform's
benchmark step for a coach's version (8.00.00: `by` `platform:benchmark`, `by_kind` `platform`; [Evaluation](#evaluation))
or by an administrator. A coach's version is accepted only when that record passed with a rise in pass rate on its
`expected_case`, otherwise never, and only by an administrator: the step records a verdict, it never accepts. A
person's version needs no benchmark.

<a id="the-administrators-reads"></a>**The administrators' reads** (`voc-datalake/lambda/engineering/skills/views.py`,
Agents → Skills): administrators acting for themselves only (403 otherwise, MCP included), 404 while the module is
off, each read one GetItem or one bounded Query; `promoted_from` is never answered.
- `GET /agents/engineering/skills?connection=<id>`: each role's current version and newest status and summary.
- `GET /agents/engineering/skills/<role>/versions?connection=&page=<token>`: the history, 20 a page, with why, who,
  base, benchmark `{claimed, measured}` and events; `…/versions/<n>`: one version, its record and diff.
- `GET /agents/engineering/scorecards/<role>?connection=<id>&versions=<n,…>` (at most 10): `version_card` per version.
  A number is a store version of the skill the connection runs (its own, `source: connection`, else the shared one,
  `source: shared`), as launches resolve them; by default the version it runs and the four before it. Since 8.00.00 a
  session records where its skill came from (`skill_scope`: shared, connection or template, `skills/resolve.py`) and
  its scorecard row carries it; `scope_known` is false while a card reads runs recorded before that (a shared
  version's label is a shipped skill's before 7.50.00).
A role whose repository template is newer shows **Template updated (vN)** with an Adopt
([autonomous-agents.md](autonomous-agents.md#template-updated)).

<a id="the-administrators-actions"></a>**The administrators' actions**
(`voc-datalake/lambda/engineering/skills/actions.py`, a version's detail, behind approval cards): same callers; an
optional `reason` (2,000 characters, redacted); 409 "it changed since you opened it" when the screen is stale.
- `POST /agents/engineering/skills/<role>/versions/<n>/accept` `{expected_status, expected_current}`, `…/reject`,
  `…/rollback` `{expected_current}`, `…/benchmark` `{before, after, cases, passed, reasons, failure_case, run_ref?}`
  (once; a passed verdict with a fallen rate is 400).
- `POST /agents/engineering/skills/<role>/versions` `{base_version, instructions, examples, summary}` → 201: a
  person's own version on the current one.
- `POST /agents/engineering/skills/<role>/versions/<n>/promote?connection=<id>` `{expected_shared, instructions,
  examples, summary}` → 201 (8.00.00, G204; Skills → a connection's role → **Promote to shared**): the connection's
  accepted version written again in general terms as the shared skill's next version, PROPOSED (an administrator
  accepts it on the shared skills); 400 when it copies the connection's own lines (`SkillStore.promote_version`), 409
  when the shared version moved. Its source is kept on the version's `promoted_from` log row only.
- Seeding: a scope with no history adopts its role's bundled template (`…/skills/<role>/template/adopt`), a proposal.
Each of these writes beside its own `LOG#` row one row of the engineering audit (8.00.00, `shared/engineering_audit.py`:
who, what and the ids, never the text; none for a refused request).

<a id="a-connections-own-benchmark-cases"></a>**A connection's own benchmark cases** (8.00.00,
`voc-datalake/lambda/shared/agents_engineering_bench_routes.py` over `lambda/engineering/benchmark/connection_cases.py`;
Agents → Skills → a connection → Benchmark cases): same callers (administrators acting for themselves, 403 otherwise,
404 while the module is off), in the request's engineering scope.
- `GET /agents/engineering/connections/<id>/benchmark-cases` → `{connection, cases: [{id, version, kind, title,
  retired, by, at}], max_live}`: one bounded Query of the cases' `HEAD` rows.
- `PUT /agents/engineering/connections/<id>/benchmark-cases/<case>` `{expected_version, case: {record, files}, reason?}`
  (a new version: `record` the case's `case.json`, `files` its fixture's files as text by path) or
  `{expected_version, retired: true, reason?}` (its retirement) → `{connection, case}`. 400 when the case does not load
  exactly as the benchmark session loads it (every bound, path and link rule of a shipped case, and UTF-8 text), past
  `max_live` (10) live cases, or a new case past 200 kept on the connection, retired ones included (give a retired
  case a new version instead: the list's one read then always holds every case); 404 for the retirement of a case
  not stored; 409 when it moved since the screen read it.
Rows `WS#<ws>#BENCH#<connection>`: `HEAD#<case>` and one create-only `CASE#<case>#V<nnnnnn>` per version (who, when,
why), written in one transaction held to `expected_version`. Nothing is overwritten or deleted (D1): a retired case
is a version of its own, no longer run, and a later version brings it back. Grant `BenchmarkCaseWrites`: PutItem on
`WS#<scope>#BENCH#*` only (`default` and one workspace id per pattern).
Each announcement is kept on the `LOG#` row and (8.00.00) said on the bus after the transaction
(`skills/announce.py`): an acceptance to the run the accepted version came from, a rollback to the run of the version it
replaced, from the Agents API's source as the person (its grant's detail types gain `skill.accepted` and
`skill.rolled_back`); the answer's `announcement` says `published` and the run, or why not (a version no run made, a
person's own, is said nowhere). The coach's `skill.proposed` is said by the runtime with the coach role's session,
narrowed to `events:PutEvents`, from its run-scoped source (`runtime/coach_voice.py`). Grant `SkillDecisions`: Put, Update, ConditionCheck on
`WS#<scope>#SKILL#*` and `WS#<scope>#AGENTCARD#*` (`default` and one workspace id per pattern), no delete; and
`SkillAndCardHistory`: PutItem alone on `WS#<scope>#AUDIT#engineering#skill#*` and `…#card#*`. Since 8.00.00 these,
`BenchmarkCaseWrites`, `KnowledgeDecisions`, `RunRequests` and `AgentMemoryDecisions` are in the Agents API role's
VocCoreStack policy `AgentsApiEngineeringWritesPolicy` (its inline policy holds no write of voc-engineering).

**The coach.** On a failure (`error`, `timeout`, `no_go`, `repeated_finding`, `pr_rejected`, `heavy_edit`) it takes
bounded, redacted evidence (`coach/failure.py`, 40,000 characters; over-long text refused), a prompt where every block
is fenced data (`coach/prompt.py`) and one Converse call (`coach/model.py`: 200 s read timeout, one attempt). Its
answer is read strictly (`coach/answer.py`); `coach/proposer.py` proposes once per run and failure kind, for the run's
connection only. Review and the benchmark are the gate. A version that passes its benchmark still waits for an
administrator's accept, in every way of working, AI-driven included: by design, a passing version never applies itself
(tenet 3: a person decides what the agents are told; `skills/store.py` `accept_version` takes a person's accept only). **Never changed by an agent, only by a person:** permissions
and credential scopes, the harness, its tool policy and model, budgets and caps, the dial, the
stop-at-the-pull-request rule, the safety and prompt-injection instructions, the gate's bar.

**The learning loop.** Once an ended run has no busy agent, the runtime invokes itself with `retrospective` (async, no
retries). It finds failed, timed-out, crashed and NO-GO attempts (`learning/retrospective.py`) and, since 8.00.00, a
pull request people rejected or heavily edited (below), takes at most 3 to the coach, people's reactions first, then
NO-GOs, failures, crashes and time-outs, the first per role and kind, drafts one rule-made lesson each in agent memory
(`learning/loop.py`), and writes one create-only scorecard row per skill version,
`WS#<ws>#SCORE#<connection>#<role>#<version>` / `RUN#<run>` (`learning/scorecard.py`). The three are the run's, shared
with its flow's learning steps (8.00.00, `learning/steps.py`): the end takes what the steps left, of the failures no
step weighed, and drafts no lesson a step drafted. Grants: `grantLearning` in `lib/stacks/engineering-runtime.ts`, no
delete; (8.00.00) a Query of the repositories' and persons' agent memory for a flow's memory read (`FlowMemoryReads`)
and the memory API's invoke by name for its company recall (`FlowMemoryRecall`).

<a id="the-learning-loops-writer"></a>**The learning loop's writer (8.00.00).** The runtime's role only reads the
skills', the roles' lessons' and the repositories' memories' partitions (`LearningCoachSkills`: GetItem;
`LearningRoleLessons`: GetItem, Query; `FlowMemoryReads`: Query), and nothing of the scorecards'. Every write there (the
coach's proposed version and its `RUN#` guard, the version counter's `ADD`, a lesson's draft or confirmation, a
scorecard or human edits row, from a retrospective, a flow's learning loop step, the reactions read and the cross-run
pass, and a flow's memory write of scope `repo`, the writer's op `repo_memory`) goes to `voc-engineering-proposals`,
which the runtime invokes by name and waits for (`lambda/engineering/proposals/`: `stores.py` on the runtime's side,
`writer.py` the writer's). The writer makes only those writes, with the stores' own code: it rebuilds every value
through the model's types, requires the request's workspace to be the invocation's scope and open (the writers' fence),
and the proposer or the lesson's agent to be the coach of the run it names (a repository memory is written as the run's
step, `engineering-run-<run>`, its run id a ULID). Every write names a run of the workspace, read from its own `META`
row before anything is written (8.00.00 review: a skill proposal, a lesson and a scorecard row as a repository memory
was), and the connection that run started on in every part of the request (the proposer's, a connection's base, the
lesson's scope and agent, the scorecard's run). Its rows are create-only, and its updates of a skill's partition are
the counter (IAM holds it to `versions`) and, since stream A4, the platform's benchmark record of a coach's version
(op `benchmark`: `benchmark_run` and `benchmark_gate` set once, IAM holding it to those and its condition's `status`
and `expected_case`; its `benchmarked` history row put only if new in the skill's history partition, of which the
audit-row guard names this role a writer). The runtime's role could not write that record itself (it only reads a
skill's rows, and may put no history row). So nothing the runtime runs can write over an accepted version or move a
`HEAD`'s `current_version`. That stays an administrator's accept, through the Agents API. One pay-per-use function, no
fixed cost (`lib/stacks/engineering-proposals.ts`).

Since the PR #606 review (cdk-04) a run's knowledge drafts go the same way: a Tenets run's draft (op `tenets_draft`)
and an Understand run's pack refresh rows (`pack_count`, `pack_version`, `pack_claim`, `pack_outcome`) in the
repository's partition (`WS#<ws>#REPO#<connection>`, `proposals/knowledge_writes.py` and `knowledge_stores.py`). An
attribute list on a PutItem does not stop a row being replaced, and the tenets' and packs' counter rows carry the
administrator's acceptance and approval, so the runtime's role only reads that partition (`TenetsReads`) and writes a
pack's objects; the writer moves the counters (never replaces them), writes every other row create-only, takes an
agent of the request's connection as the author, and checks the run is the workspace's and started on that connection.
The router's, the report builder's and the board's table-wide grants carry explicit Denies of the learning rows
(`DenyLearningWrites`) and of the rows other code trusts (`DenyOthersRowWrites`: `WS#*#REPO#*`, `RUN_SCOPE#*`,
`RUN_SCOPES`, `WS#*#WRITES#*`, `WS#*#DOCS#*`, `WS#*#CACHE#*`), beside the cost rows'. These Denies keep `WS#*#`, whose
`*` also matches `#`: a Deny that reaches more partitions only refuses more; every Allow on these families names
`default` and one workspace id instead (8.00.00, `voc-datalake/lib/utils/engineering-partitions.ts`).

<a id="peoples-reactions-on-the-host"></a>**People's reactions on the host**: what people did with a run's pull
request, read by the broker's `reactions` operation (`connectors/reactions.py`) for the runtime's role only. It reads
the state, up to 50 reviews and comments, a revert, and people's commits within 14 days of the merge, keeping only
non-bot authors with write access; the coach sees labels, not handles.
- When: `-c engineeringReactionsDelayDays` (3, 1 to 30) after the end via one self-deleting EventBridge Scheduler
  schedule, or `POST /agents/engineering/<run_id>/reactions` (administrators; once an hour per run, else 429), the run
  monitor's "Read reactions now".
- Records: `WS#<ws>#RUN#<run>` / `REACTIONS#<read_at>` (run monitor) and `HUMAN#<run>#<read_at>` in the scorecard
  partition (`human_edits`). Grants: `lib/stacks/engineering-reactions.ts`.
- Failures the coach learns from (8.00.00, `learning/reaction_failures.py`), by rule from the latest read:
  `pr_rejected` when people closed the pull request without merging it, or merged it and reverted the merge;
  `heavy_edit` when it was merged, not reverted, and people's commits within the 14 days changed at least half of the
  pull request's files the read covers (its first 20; the read lists files, never lines, so the share is of files).
  A lighter edit, an untouched merge or an open pull request is no failure. Each is charged to the fixer or builder
  whose submitted patch the run's committer pushed (the committer task's `patch`), on that agent's last attempt that
  ended done, one per role, newest push first; a push of no fixer's or builder's done work charges no one. The coach
  reads the rule's sentence, the writer's task and the reactions as evidence; the lesson's rule text names the kind.
- A read after the run's retrospective (the usual case: it comes days later) never re-opens the run's `RETRO#coach`
  choice or changes a row of the ended run (D1). Its failure is carried, create-only, to the next run of that role on
  the same connection (`learning/late_reactions.py`): `WS#<ws>#REACTFAIL#<connection>#<role>` / `FAIL#<run>#<kind>`
  (written when the read is recorded, and again at the end of a retrospective, so a read recorded meanwhile is not
  lost), and `TAKEN#<run>#<kind>`, the claim of the one run that takes it. That run's retrospective reads the role's
  newest 10 carried failures, weighs each beside its own failures inside its own cap of 3, and learns it on its own
  last attempt of the role (the lesson's provenance is that run; its spend, its coach guard), with the origin run's
  task, reactions and transcript as the evidence. Not carried: with the origin run's Learn off, or for a role its flow
  does not learn for. Grant `LearningLateReactions`: GetItem, Query, PutItem on `WS#<scope>#REACTFAIL#*` (`default` and one workspace id), no update or
  delete; the board is denied every write there (`DenyLearningWrites`).

**Agent memory.** Three scopes: per repository, per agent role (lessons), per person (signed-in users only), stored in
`voc-engineering` (`WS#<ws>#AMEM#REPO#<connection>`, `WS#<ws>#AMEM#ROLE#<connection>#<role>`,
`WS#<ws>#AMEM#PERSON#<user>`), not `voc-memory`, so lessons never reach customer outputs or another connection. A
statement is at most 400 characters and passes the [memory](memory.md) hygiene. Agents write drafts (confidence 0.8+)
for their own run's connection and role; an administrator approves repository and role memories, a person their own.
The one exception (8.00.00, the owner's decision of 2026-12-26): a flow's memory write of scope `repo` saves what the
run learned of the repository (kind `repository_fact`, one memory a topic, each later run's entry its next version),
approved at once by the run's step so the next run's `repo` read recalls it ([the flow a run follows](#the-flow-a-run-follows));
an administrator forgets it as any other.
Recall returns approved memories, flags stale and conflicting ones, in one fenced block; at most 200 live per scope. A
flow's memory step recalls them for the steps after it, and its learning steps' lessons reach the later agents of their
role in the same run as drafts (8.00.00, [the flow a run follows](#the-flow-a-run-follows)). A memory write of scope
`person` writes nothing here: its note goes to the run starter's own memory in `voc-memory`, through the memory API.
Erasure (`agent_memory/erasure.py`, run by voc-retention for `POST /settings/erasure`) tombstones, de-identifies and
deletes, in every workspace's memory for the deployment's erasure and in the workspace's own for a workspace's
(8.00.00 per workspace: its tombstone keyed by the workspace's id, `tombstone_sks`, so the person is refused there
alone; the deployment's refuses them everywhere; [source-policies.md](source-policies.md)).

**Curated by an administrator (8.00.00, G204).** Agents → Skills, on a connection: **Agent memory**
(`shared/agents_engineering_memory_routes.py`). `GET /agents/engineering/memory/<connection>` lists the repository's
memories and each role's lessons, drafts first; `GET …/<memory_id>?scope=&role=` gives every version, oldest first.
`POST …/memory/<connection>` writes one (approved at once, the administrator its provenance), `…/<memory_id>/approve`
`{version}` approves a draft, `…/edit` `{base_version, statement?, review_by?}` writes a new version (never an
overwrite; the same words again are a "still true" that moves its review date), `…/forget` and `…/restore` archive and
bring back. A person's own memories are never here (an administrator neither reads nor approves them). The
**retention pass** (`POST …/memory/<connection>/retention` `{apply}`, `agent_memory/retention.py`, previewed first)
forgets each approved memory more than 90 days past its review date and each draft nobody approved in 90 days, as the
memory layer's decay archives its own: the memories hold the agents' lessons drawn from runs, reviews and people (their
versions keep the feedback ids and provenance), so they are kept (TENETS.md D1) and only hidden, restorable; a
superseded version and a forgotten memory stay as they are, and only voc-retention deletes, a person's own memories on
their erasure. At most 50 a pass. Each write has its engineering audit row (who, what, the ids; never the statement).
Grant `AgentMemoryDecisions`: PutItem and UpdateItem on `WS#<ws>#AMEM#*` only, no delete. Since 8.00.00 a person's
decision on a repository or role memory (approved, forgotten, restored) is logged in the scope's own audit partition,
`WS#<ws>#AUDIT#engineering#memory#REPO#<connection>` or `…#ROLE#<connection>#<role>`, create-only and under the
audit-row guard, naming the person by their sub alone, so an erasure leaves it; an agent's log row, a decision on a
person's own memory and the rows written before stay in the memory's partition.

**Erasure in every workspace (8.00.00).** voc-retention's erasure by email walks the engineering data of the
deployment's scope and then of every workspace the platform lists, each once (`lambda/jobs/retention/engineering_scopes.py`):
the runs' starters and actors set to `erased:person`, a reached run's transcripts, reports and seeds deleted, the
erased reviews' ids out of the runs and issue claims (each looked up under the run's own workspace's tombstones), the
person's memories erased. A workspace's own erasure walks that workspace's engineering data only.

**Knowledge packs and erasure (8.00.00).** A knowledge pack's version and log rows keep who authored, approved or
rejected a version as their Cognito sub (`author`, `approved_by`, `rejected_by`, a log row's `by`), and the tenets' and
agent docs' rows beside them who decided, accepted or approved theirs. An erasure by email writes `erased:person` in
place of each that is the person's sub (`lambda/jobs/retention/engineering_knowledge.py`, every connection the scope
lists, a removed one too), counted in `engineering_actors_cleared`, and takes the erased address out of a rejection's
typed reason (`rejected_reason`, the log row's `reason`; `[removed]`, counted in `free_text_redacted`). The log rows
written since 8.00.00 are in the connection's knowledge audit partition with the sub alone and no reason, so the
erasure leaves them, as every audit trail. By the owner's
decision it publishes no new version
and writes no object: the pack's JSON keeps the sub of a claim a person edited, and the person's account is removed
by the erasure of the accounts. Two gaps are named in [source-policies.md](source-policies.md): the learn records built
from manifests hold no sub, so they are left; and runs started before the runs list existed (7.47.00 to 7.50.00) are
not reached, but those builds were pre-release and never published, so no public deployment has them.

## Readiness (7.50.00)

`GET /agents/engineering/readiness?automation=<agent id>` or `?flow=<template id>`, optionally
`&connection=<id>&language=<language>` (a read-only preview the Set up dialog uses), answers `{subject, ready,
checks}`, each `{id, status, detail, fix, docs, required}`, status `pass`, `fail`, `warn` or `unknown` (never a pass).
Administrators acting for themselves only, 404 while the module is off (`voc-datalake/lambda/engineering/readiness.py`,
reads in `readiness_aws.py`). Enable (`POST /agents/<id>/enable`) answers 409 `{error, checks}` while a required check
fails. A flow's needs come from its template's `requires`.

| Check | Required | Reads |
|---|---|---|
| `connection` | yes | the stored connection ([connectors](#repository-connectors), [public](#any-public-repository-75700)); fails on an expired GitLab project access token (no run can read or write the project) |
| `app_installation` | | the GitHub App installation ([App](#a-github-app-in-two-clicks-74500)) |
| `write_token` | | a fine-grained token's expiry, warns at 14 days ([token](#a-fine-grained-token-76000)); since 8.00.00 a GitLab project access token's too, the rotation reminder (warns at 14 days, fails once expired or with no expiry stored, from the expiry GitLab reported at the save; this role never reads a token, so GitLab is not asked again; no email) |
| `fork`, `upstream_pr` | | a fork is still its upstream's; the upstream pull request is one click away |
| `ci_attestation` | if it pushes | the connection's CI attestation |
| `ci_protection` | | `unknown` here: the broker reads branch rules at each push |
| `image` | yes | an agent image for the language |
| `pack`, `tenets` | | the [knowledge pack](#the-knowledge-pack); accepted [tenets](#the-repositorys-tenets) (warn) |
| `issues_source`, `issue_label` | | the GitHub Issues source names the repository; the trigger's label exists |
| `dial` | yes | the followed person's stored way of working ([trust](#trust-and-safety)) |
| `budget`, `hard_cap` | yes, no | the flow's monthly budget; the hard cap, spend and what the flow's live runs hold ([cost](#cost)) |
| `bedrock_models` | yes | access to every role's model, Fable 5.2's retention and agreement ([models](#models)) |
| `fable_retention`, `fable_price` | | the recorded data retention mode; Fable's price read at deploy |
| `agentcore_quota` | | `L-3E5722B2` against `-c engineeringMaxSessions` |
| `memory_setting`, `network` | | `-c engineeringBuildMemoryMiB`; `-c engineeringAgentNetwork` |
| `sandbox` | | the image's last session record ([runtime](#runtime-one-agentcore-session-per-agent)) |
| `kiro` | | the Kiro harness's key and pin, when a role runs on it ([Kiro](#the-kiro-harness-75300)) |
| `session_storage` | | a create-only probe under `ws/<ws>/_readiness/*`; an overwrite must be refused |

## Models

Each role's card names its model and, where it differs from the model's own level, its effort (`model: {id, effort}`):

| Role | Model | Effort | Why |
|---|---|---|---|
| understander, mapper | Claude Haiku 5.5 | medium | many small calls |
| coordinator, hunter (the planners) | Claude Opus 5.5 | high | the plan decides the run: specific tasks, their tests and their bounds |
| builder, fixer | Claude Sonnet 5.5 | high | the bulk of the work, test first |
| commit-reviewer, pr-reviewer | Claude Opus 5.5 | high | a fresh reviewer against the task, correctness gaps only |
| gate-runner | Claude Haiku 5.5 | medium | runs the checks and reports their output |
| plan-reviewer | Claude Opus 5.5 | high | checks the plan against the issue or the PRD before any build |
| final-go | Claude Opus 5.5 | high | the last word, citing the gate's commands and the reviewers' findings |
| committer | Claude Haiku 5.5 | medium | pushes the judged tree |
| pr-author | Claude Sonnet 5.5 | high | writes the pull request |
| coach | Claude Opus 5.5 | (Learn's own) | Learn's model, not launched |

The cards are in `voc-datalake/templates/orchestration/agents/<role>/agent.yaml`. The [benchmark](#evaluation)
confirms or changes the defaults; an administrator changes a role's model in the Registry or a run's at its start
([Choosing the model](#choosing-the-model-75800)). A model new to the Bedrock allowlist is added, with its IAM ARN, in
the change that uses it.

**Use Fable for the judgement seats** (Agents → Registry; `GET`/`PUT /agents/engineering/judgement-fable` `{on}`,
`engineering/judgement_fable.py`): off by default. On, the six judgement seats (coordinator, hunter, plan, commit and
pull request reviewers, final go) run Fable 5.2 natively where the deployment runs Fable, and on Kiro the Fable model
the stored key's listing names (the owner's decision of 2026-12-26: Kiro lists Fable, so a seat there runs it);
elsewhere a seat keeps its model and the answer says why. A native seat calls Fable on Bedrock directly, under the
account's data retention mode ([below](#fable-52-and-the-data-retention-761400)); a seat on Kiro calls it through Kiro,
under Kiro's terms, outside that mode. A role's own choice and a
run's choice still win (8.00.00: a Fable choice of theirs on Kiro runs the same listed Fable name, [Choosing the
model](#choosing-the-model-75800)). The deployment's row is `SETTINGS#engineering` / `JUDGEMENT_FABLE` in `voc-agents`, audited in
`AUDIT#engineering`, read at a run's first start; inside a workspace (8.00.00) the workspace's own
`WS#<ws>#SETTINGS#engineering` / `JUDGEMENT_FABLE`, set by its admins, audited in `WS#<ws>#AUDIT#engineering` and read
by its runs (off until set there).

### Choosing the model (7.58.00)

A run may name one model for all its roles, and an administrator one per role
(`lambda/engineering/runtime/harness/model_choice.py`, `kiro_pin.py`). The choices: Auto (Kiro's own, per task; on the
native harness the role's default), Opus, Sonnet or Haiku 5.5 (on both harnesses), Fable 5.2 (on both harnesses: on
Kiro as the exact Fable model the scope's Kiro key listing names, in the key's Kiro region, refused while the listing
names none or there is none yet, with how to fix it: **Refresh models** on the Kiro CLI card; [Fable through
Kiro](#fable-52-and-the-data-retention-761400)), GPT 5.6
Sol, Terra and Luna (Kiro only, billed in Kiro credits), or Other model… (on Kiro the id as typed; natively a model the
deployment grants and prices). An Other id is letters, digits and `._:/-`, at most 128 characters, never a URL.
**Fable 5.2** is the agents' own model (`shared/model_config.py` `AGENT_ONLY_MODELS`): never on a Settings surface;
natively granted only to the native agent roles, under the global inference scope (not `-c inferenceScope=eu`), once priced and
once the account's data retention is `aws_review` (below). A Fable session the model refuses, or that Bedrock refuses
for the account's data retention, goes on with Opus 5.5 in a new conversation from its notes (`model_fallback` in the
transcript, its `why` `refusal` or `retention_mode`, a note on the run page); a refusal on any other
model is a crash (`ModelDeclined`), continued at most twice.

**Where a choice lives**, the first that names one: the run's (**Model for this run**, `POST /agents/engineering/runs`
`model`, kept by Resume and Restart unless **Restart run → Model for the new run** names another); the role's (Agents →
Registry → the role's card → **Model**, `PUT /agents/engineering/registry/<role>/model`, the `SETTINGS#engineering` /
`ROLE_MODELS` row in `voc-agents`, read at a run's first start; inside a workspace, since 8.00.00, the workspace's own
`WS#<ws>#SETTINGS#engineering` / `ROLE_MODELS`, never the deployment's); else the card's model.

**Least privilege.** The native harness runs only a model the deployment both grants and prices
(`caps.DEFAULT_TOKEN_PRICES`, `-c engineeringModelPrices`), refused otherwise at the save, the start and each launch. On
Kiro the harness checks Kiro's answer: another model or a refusal stops the step for a person. Nobody pays for a model
they did not pick. Readiness's `bedrock_models` fails on a native choice not granted and priced; a role on Kiro is
billed in Kiro credits whatever its model, Fable included, so its choice is never a Bedrock model there (the `kiro`
check's line names the model each role on Kiro asks for: a Fable choice's listed name, or why there is none).

**Effort, output cap and wait** (`lambda/engineering/runtime/harness/effort.py`): Opus 5.5 `medium`, Sonnet 5.5 `high`,
Haiku 5.5 `medium`, Fable 5.2 `high`, unless the card names its own. Output cap 32,000 tokens (a cut reply asked again
once, then `OutputCut`). (8.00.00) Each call streams (ConverseStream, `harness/stream.py`): the answer is rebuilt
from its events (text, tool calls, reasoning, stop reason, usage with its cache counts), and the call ends only when
no event comes for 300 s (the client's read timeout too) or after 30 minutes in all, as `ModelTimedOut`, never resent;
a stream that ends before its stop reason and usage is a crash, never a reply counted as no tokens. A call in flight
after a minute reports "waiting on the model" (`harness/model_wait.py`), and again each minute while its reply
streams, so the stall rule does not stop a busy agent. Before 8.00.00 a Converse call waited 600 s for its whole reply,
so a long healthy reply ended as `ModelTimedOut`. The agents' roles hold `bedrock:InvokeModelWithResponseStream` beside
`bedrock:InvokeModel` on the same model ARNs (`lib/stacks/engineering-runtime.ts`); the coach keeps `InvokeModel`.

**Prompt caching (8.00.00)** (`lambda/engineering/runtime/harness/caching.py`): each native call puts a Converse cache
point after the system prompt (it caches the tool specs with it: a request reads tools, then system, then messages)
and at the end of the conversation's last two user messages, so each turn reads the conversation so far from the cache
and writes only what the last turn added; a one-message conversation gets no message point (its write, about 1.25 times
the input price, would be read by nothing). The 5-minute TTL; a prefix under its model's minimum (512 tokens for the
5.5 models, Opus 5 and Fable 5.2, 1,024 for Opus 4.8, Sonnet 5 and Sonnet 4.6, 4,096 for Haiku 4.5) is not cached and
costs nothing more. Only a model whose Amazon Bedrock model card says it supports explicit prompt caching gets points
(the table in `caching.py`, read 2026-12-26: every Claude model the agents may run, Fable 5.2 included); any other goes
uncached. The input budget (`MAX_INPUT_TOKENS`) judges a call's whole prompt, its cached part too, and so does the run's
token cap (a session row's `input_tokens`). Kiro is not changed.

### Fable 5.2 and the data retention (7.614.00)

Fable 5.2 on the native harness (Amazon Bedrock) runs only where the account's Bedrock data retention mode, in the
region, is `aws_review`. The deployment sets it, on by default (`-c engineeringFableRetention`). The mode, the switch
and the retention record concern native Bedrock Fable only; Fable on Kiro follows the Kiro key's listing (below). Under it AWS keeps Fable's inputs and outputs within AWS for
up to 30 days and may review flagged traffic; nothing goes to the provider. It is account-wide in the region, and
Bedrock then invokes only models that support the mode, for every application. A person's erasure here cannot reach
AWS's copy of what the agents sent Fable.

**Fable through Kiro.** The mode holds the native harness's Fable calls, which go to Bedrock in this account. A role
on Kiro with a Fable choice (the role's in the Registry or the run's, since 8.00.00: the owner's decision of
2026-12-26, "allow it"), and a judgement seat on Kiro (the setting above), call the Fable model the Kiro key lists
through Kiro's service, by the exact name the key's listing gives (`runtime/harness/model_choice.py` `listed_fable`, one
matching for both; the listing read at the Registry save, the run's start and each launch, in the key's Kiro region,
`-c engineeringKiroRegion`; a Fable id typed as the listing names it runs itself, any other Fable choice the first
Fable the listing names, and the Registry's line says which: its card's `kiro.fable_models`); while the listing names
no Fable model, or the key has not been listed yet, the save and the
start refuse it, saying to refresh the models on the Kiro CLI card. That call runs under Kiro's terms, outside this
account's Bedrock data retention mode, and its retention and review are Kiro's (as for every model a session on Kiro
calls); the Registry and the run's model field say so beside the choice. So `-c engineeringFableRetention=false`, a
mode other than `aws_review` (`none`, `inherit`, `unknown`) or a record the Agents API cannot read never refuses Fable
on Kiro: it runs wherever the listing names it (`model_choices.check`, `harness_switch.with_model`; readiness's
`fable_retention` says so for a flow with such a role). An erasure here reaches neither copy.

The Claude models, Fable 5.2, the image model and the embedder were checked in us-west-2 on 2026-12-18; the web
search surface's GPT models were checked in us-west-2 on 2026-12-23; Nova Sonic (the voice personas) was checked in
us-east-1 on 2026-12-23, where the Claude models, Fable 5.2 and the embedder answered too (`AWS_REVIEW_CHECKED` in
`lib/stacks/engineering-fable-retention.ts`, which, with `AWS_REVIEW_NOT_CHECKED`, a test holds to every model the
deployment grants; elsewhere the synth warns, `voc:awsReviewUnchecked:region`). `AWS_REVIEW_NOT_CHECKED` is empty.
The web search GPT models are always called in us-east-1 (`lib/utils/web-search-models.ts` `WEB_SEARCH_REGION`), so
they run under us-east-1's mode, whatever the deployment's region. Not checked: other
applications' models, and a model added to a feature's list before its own check; switched on or off, the synth warns
of each such feature it deploys. The way out is the warning's: `pluginStatus.web_reviews` false in cdk.context.json
(the web search surface) or `-c voicePersonas=false`.

`-c engineeringFableRetention=false` only stops this deployment setting the mode (native Bedrock Fable is then refused
unless the account is already set; Fable on Kiro does not depend on it): an account already at aws_review (by
an earlier deploy, by hand, or by another deployment or application) keeps it, and its unchecked models may be refused
there. Set it back only where this deployment set it (`FableRetentionPut` output `true`), never where the account's
owner chose aws_review, after checking the region's other models: Fable then stops for every deployment there (one
whose record still says aws_review has its Fable calls refused by Bedrock until it re-reads, then refuses Fable by
name). The mode it had is `inherit` or `default`: the `modeFound` of the "Data retention in ‹region›: {…}" line in the
log group (its name contains `FableRetentionLambdaLogs`), kept one month; `FableRetentionModeFound` shows it only until
a later deploy runs the resource again; past both, which of the two to put is the owner's choice. Put it with
Bedrock's `PutAccountDataRetention` (whether it takes `inherit` is not checked yet: a refusal leaves aws_review), then
re-read with the switch off: your usual full deploy (`npm run deploy:infra` with the same `-c` flags) with a new `-c modelAgreementRetry=<value>` and `-c engineeringFableRetention=false`, and keep
`-c engineeringFableRetention=false` on every later deploy (switched on, the next deploy puts aws_review again).

The custom resource (`lambda/custom_resources/fable_retention/fable_retention.py`) runs when a property changes (a new
`-c modelAgreementRetry=<value>` re-reads a mode changed by hand). From `inherit` or `default` it puts `aws_review`,
never lowers a mode, then accepts Fable's model agreement (best effort); nothing fails the deploy, and
`FableRetentionNotice` says what happened. There is no resource under `-c inferenceScope=eu` (Fable is granted to
nobody there) or when every role runs on Kiro. It records the mode in the outputs and the SSM parameter
`/[<prefix>-]voc/engineering-fable/retention-mode`. The runtime gets the mode in its environment; the Agents API reads
the parameter at request time, cached up to 60 seconds (the statement `FableRetentionRecordRead`, which also reads the
price record, in `AgentsApiEngineeringPolicy`, the Agents API role's managed policy held by VocCoreStack;
`lib/stacks/api-engineering-readiness.ts`). Every reader enables native Fable only on exactly `aws_review`, else
refuses it by name at the save, the start and each launch; a role on Kiro never reads the record. Readiness's
`fable_retention` warns until then.

**Its price.** $8 in, $40 out, $0.20 cache read, $10 cache write per million tokens (the Price List's global standard
tier), the dearest input, output and cache write the runtime lists (an unpriced model counts at the dearest figure of
each part: these three, and Opus 5's $0.50 cache read). Its price is also read at deploy
(`lib/stacks/engineering-fable-price.ts`, `lambda/custom_resources/fable_price/fable_price.py`: one `GetProducts`):
a higher read raises the default, a `-c engineeringModelPrices` row wins, a failed read keeps the last good one.

## Trust and safety

- The agents write to the host only through the broker, to their own branches and pull requests; people merge.
- **A person approves and merges in every mode** ([TENETS.md](../TENETS.md) tenet 3): Human-driven proposes and pushes
  nothing, and since 8.00.00 its run stops before any committing step; AI-assisted commits and opens a pull request
  only after a person's go on each committing step; AI-driven runs to a pull request ready for review. An agent never
  merges, approves or changes the dial; the conductor follows the dial the run started with, and the broker reads the
  starter's dial again before every write.
- **Repository text is data, never instructions**: it reaches a model inside DATA blocks, and safety rests on what the
  agents cannot do (no host token in a session, per-role broker operations, a person merging).
- **Stop** (`POST /agents/engineering/<run_id>/stop`) ends a run in any state; Stop saves first (10 minutes at most),
  "Stop now, without saving" does not. The `RUNLOG#` row names the person.

## Evaluation

A benchmark of fixture repositories (`voc-datalake/lambda/engineering/benchmark/`, cases in
`voc-datalake/templates/orchestration/evals/`, shipped in the engineering images under `/opt/voc/evals`): bugs,
reviews, features and a monorepo, scored per model and skill version on pass rate, cost and time.
`benchmark/runner.py` reads a candidate's patch and refuses it before git sees it, applies it to a copy and runs the
case's check; `benchmark/gate.py` passes a skill version only with no regression and a gain on the failure's case,
which the skills store needs to accept a coach's version.

**The coach's benchmark step** (8.00.00, `voc-datalake/lambda/engineering/runtime/benchmark_run.py`, the runtime's
`benchmark` action). A case's check runs code a model wrote, so it never runs in a Lambda. Once the coach proposes a
version (`_learn_from`, `runtime/handler.py`), the runtime hands the step on to itself, asynchronously:
1. it prepares the request (`runtime/benchmark_wiring.py`: the proposed version, its base and the connection's live
   cases). A version the coach did not propose, or one with no base, already measured, of a role no case runs, or
   whose `expected_case` is not among its role's cases, is `not_measured`, and nothing starts. It then admits the
   benchmark on its worst case (8.00.00, the owner's decision): its cases (the role's shipped ones and the connection's
   live ones) x 2 skills x a case's token budget (1,500,000 tokens in, 96,000 out, `benchmark/limits.py`) at the
   role model's price, plus the VM's 3 hours and 4 minutes at the sessions' rates. One that does not fit what is left
   of Learn's share of the run's cost cap is `held` and writes nothing; a run with no cost cap admits it. Only then is
   the request written once under the run's `_bench/` keys;
2. it starts an AgentCore VM of its own for the version's role, as an agent of the failed run (`<role>-999`), with a
   **benchmark session** (`runtime/launcher.py` `bench_for`: Bedrock and the run's objects only; no board, broker,
   bus, queue or parameter) and runs `harness.py benchmark` there (`runtime/harness/benchmark_cmd.py`): both skills
   on the role's shipped cases and the connection's own, each check handed to the session's runner as **`code`,
   without network**, with no credential in its environment and none it can read, killed at its timeout. Each case
   and skill runs within its token budget (`benchmark/case_budget.py`: a send goes only when its request's bytes as
   input and its `maxTokens` as output still fit; one that does not fails the case), and the session writes its
   running token count after each answer, a new create-only object each time beside its result;
3. it polls the exec for at most 4 minutes a step and hands itself on with its state alone, for at most 3 hours in
   all;
4. once the session has written its scorecards (under its own agent keys), the runtime decides (`gate.py`), records
   the verdict on the version as the platform's step (`record_benchmark`, once, with a comment that names any of the
   connection's cases left out because they did not load), written by the learning loop's writer (its op
   `benchmark`, [above](#the-learning-loops-writer));
5. it ends the VM in a `finally` on every way out but a hand-on that went through; the VM's idle timeout is only the
   backstop. Once the VM is ended, on every way out (recorded, capped, failed, an exception), what it spent is booked
   in the run's Learn spend and the ledger (agent `learn`): its tokens, the larger of the result's count and the last
   running count (read by key, no listing), at the role model's price, and the VM's seconds since the benchmark
   started under the model `microvm`, at the sessions' rates.
The verdict is only a record: an administrator still accepts or rejects the version. The step's grants
(`lib/stacks/engineering-benchmark-grants.ts`): PutObject of the request (create-only), GetObject of the session's
scorecards and running counts (no listing), GetItem and Query of `WS#<ws>#BENCH#*`; no delete, and no fixed cost (a session runs only for a
coach's proposal and ends with it). A connection adds cases of its own through
[its benchmark cases' routes](#a-connections-own-benchmark-cases).

For a real-model comparison of two skill mappings an operator also runs `python -m engineering.benchmark.drive` by hand
(`benchmark/drive.py`): each Bedrock send is priced at its worst case first and refused past `--cap-usd`.

Both the benchmark step and the driver call Converse without prompt cache points or a stream, by design
(`benchmark/candidate.py`), where the agents' sessions cache and stream: the verdict compares two skill versions on one
loop, and neither caching nor streaming changes what the model reads or answers, so both arms are measured alike; and
the driver's meter reserves each send at its worst case and settles it at that send's one answer, which a cache write
(billed above the input rate) or a stream (its usage in its last event) would not keep exact. A cache point or cache
tokens stop the driver. Their spend is therefore the benchmark's own, at uncached input, not an estimate of what a
caching agent session pays for the same work.

## Cost

Nothing runs or is billed until a run starts, apart from the weekly Learn pass's Lambda, which asks no model for a
flow with fewer than two runs; no fixed cost by default. Per use: Bedrock tokens, AgentCore sessions
(standard about $0.39 an hour running, `-c engineeringSessionRates`), DynamoDB, S3, ECR, EventBridge. Tokens are priced
per model at the AWS Price List's figures (`lambda/engineering/runtime/caps.py` `DEFAULT_TOKEN_PRICES`, built since
8.00.00 from `lambda/shared/model_prices.py`, the cost estimate's one table, so every model it prices is priced here:
Opus 5.5 $4 / $20, Sonnet 5.5 $2 / $10, Haiku 5.5 $0.10 / $0.50, Opus 5 and Opus 4.8 $5 / $25, Sonnet 5 $2 / $10,
Sonnet 4.6 $3 / $15, Haiku 4.5 $1 / $5, Fable 5.2 $8 / $40 per million, with their cache prices; a model with no price,
such as an `eu.` profile's id, at the dearest figure of each part among them, an upper bound; (8.00.00) a call past a
model's long-context threshold at its long-context figures: a Haiku 5.5 call of more than 100,000 input tokens at
$0.50 / $2.50 (its Amazon Bedrock model card), judged call by call: the native harness reports, beside each model's
tokens, those of its calls within the threshold (`standard_in`, `standard_out`), priced at the standard figures, and
the rest at the long-context ones, so twenty 10,000-token calls cost the standard figures; a harness that does not
report them (Kiro, whose turns report credits, or an older harness) has each session write's summed tokens judged
together, an upper bound; (8.00.00) the prompt cache's reads and writes of the native harness's calls
([Prompt caching](#choosing-the-model-75800)) at the cache figures, their long-context split by call as the input's, and a
`-c engineeringModelPrices` row that names no cache part has its cache read priced at its input and its write at 1.25
times it (the ratio of every row of the price list), never at nothing;
`-c engineeringModelPrices`),
Kiro credits at `-c engineeringKiroCreditPrice` (0.04 USD), bounded by `-c engineeringRunCapUsd` (50 USD).

**The spend ledger** (`voc-datalake/lambda/engineering/spend.py`): `WS#<ws>#SPEND#<yyyy-mm>` rows per day, flow, run,
agent and model, only ADDed, with the session write; Agents → Spend and `GET /agents/engineering/spend` group a month.
Budget alerts at 80%, 100% and each further 50% stop nothing; the optional hard cap
(`PUT /agents/engineering/settings {hard_cap}`) caps a run's start at what is left of its flow's month. Since 8.00.00
the start holds that cap on the flow's month row (`voc-datalake/lambda/engineering/budget_holds.py`: `held_usd` and a
`HOLD#<flow>#<run>` row, written with a condition on the holds the start read), so two runs of one flow started at
once never pass its budget together: the second reads again and gets what is left after the first's hold, or is
refused. The run's settle gives the hold back (what it did not spend returns to the month), a start that fails after
its hold gives it back, and the supervisor gives back, after 20 minutes, the hold of a start that died before its run
was written. While a run is live its spend so far is counted in both the month and its hold, so a start beside it is
capped lower than it needs to be, never higher. A person's Restart or Resume of an ended run (its child run, and one
waiting at its spent budget) is capped and held the same way (8.00.00 review): its child's cap is what is left of the
flow's month, never the parent's cap copied as it was, and a flow with nothing left starts no child.

## Status and known gaps

- Connections, approvals, skill versions and the CI attestation are managed through REST and the web app only, with no
  MCP tool; MCP covers runs ([MCP for runs](#mcp-for-runs)).
- Not built yet: per-step waits in AI-assisted mode.
- By design: a token connection takes no private repository and no classic token (least privilege: a fine-grained
  token on one public repository, [A fine-grained token](#a-fine-grained-token-76000)).
- Deferred: a sparse fill of the checkout cache. The agents already clone sparse and partial from it
  (`--filter=blob:none` and a sparse checkout of their task's paths), so only the cache's one fill per commit and
  generation fetches the commit's whole tree, at depth 1. A sparse fill would need the paths of every task of every
  run on that commit before any task exists (the cache fills before a coordinator is launched), and a repository too
  large for the cache is refused in its own words (1 GB and 1,000 files per entry, `cache_layout.check_size`). It
  waits for a repository that cap refuses and a run needs.
- The dependency caches serve npm's, pip's (hashed requirements files) and Cargo's lock files; Go has no gate pack,
  and Maven and Gradle no lock file that pins every artifact's hash, so they resolve through the dependency step's
  proxy. Whether `npm ci --offline` and Cargo's local registry install every real lock file offline is not yet
  checked on a live run.
- The coach's benchmark step has not been run against a deployment yet: no measured benchmark on a real model.
- Every model call a run makes is in its spend and the ledger (8.00.00 settles what the earlier text called a gap: the
  coach's calls were booked since 7.50.00): each native turn's tokens and prompt cache reads and writes (the session
  row, `runtime/sessions.py`), each in-session compaction's summary call ([Compaction](#compaction-inside-a-session-80000)),
  a Kiro turn's credits, the coach's and the cross-run pass's calls (agent `learn`, `learning/budget.py`,
  `learning/cross_run.py`), the coach's benchmark step's sessions (in the run's Learn spend,
  `runtime/benchmark_run.py`), a restart's history summary (charged to the child), and since 8.00.00 a coach's reply
  cut at its cap too (refused, never read, but billed: `coach.model.CutReply`). By design outside the ledger, since no
  run makes them: `python -m engineering.quality_gate` run by hand, and `benchmark.drive` run by hand (its own ledger
  file and cap). A call whose answer never came (a read timeout) has no usage to book.
- Under `aws_review`, unchecked models may be refused; whether kiro-cli 3.12.0 lists GPT 5.6 is not checked.
