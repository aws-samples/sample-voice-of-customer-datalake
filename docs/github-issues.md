# GitHub Issues connector

`plugins/github_issues/` ingests issues and their comments from GitHub repositories as feedback,
with the software version each report is about, so the Dashboard can show trends per release
and per label. It is **enabled** in the shipped `voc-datalake/cdk.context.json` (`"github_issues": true`
under `pluginStatus`) and stays idle ("nothing to fetch", no GitHub call) until an administrator
saves a sign-in (a token, or a GitHub App) and at least one repository. Set it to `false` to deploy without its two
Lambdas (the ingestor and the webhook).

## Setup

1. **Create a fine-grained personal access token** (GitHub → Settings → Developer settings →
   Fine-grained tokens):
   - *Repository access*: only the repositories you will list.
   - *Repository permissions*: **Issues: Read-only** and **Metadata: Read-only** (GitHub adds
     Metadata automatically). Nothing else, and no account permissions.
   - Pick an expiry and put a reminder on it: an expired token shows up as failed runs
     (`GitHub 401`). Five failures within 15 minutes trip the source's circuit breaker, which stops that scope's runs
     (the deployment's, or one workspace's) and leaves the schedule as it is; **Reset** clears it (`plugins/_shared/circuit_breaker.py`).

   With the engineering agents (on by default), connecting a repository under **Agents → Connections** does this
   step and the next for you: see [Configured by your GitHub connection](#configured-by-your-github-connection-75002).
2. Deploy with `"github_issues": true` in `pluginStatus` (the default; `npm run generate:config`
   regenerates the frontend manifest after any change), and fill in the plugin's fields in
   **Administration → Sources → Source settings** (`/admin/sources/plugins`, the card itself at `/admin/sources/plugins/github_issues`; the
   **GitHub Issues** entry on the Data sources page, `/scrapers`, links there):
   - **Repositories**: one per line (or comma-separated), up to 20. `owner/name`, or any GitHub URL inside the
     repository: `https://github.com/owner/name`, `…/name/issues`, `…/name/issues/42`,
     `…/name/pulls`, a `.git` clone URL. Only the first two path segments count. An entry that
     names no GitHub repository (another host, a bare `a/b/c`, a typo) is ignored and logged as
     a warning on every run, so it shows up in the plugin's logs rather than as silence.
   - **Token**: the token above. Deployment-wide it is stored in the plugin's namespace of the shared Secrets
     Manager secret (`github_issues_token`); a workspace's is in that workspace's own SSM SecureString
     (`/voc/ws/{ws}/credentials/github_issues`, [multi-workspace.md](multi-workspace.md)). The plugin sends it only
     as the `Authorization` header to `api.github.com` (it refuses to follow a `Link` header to any other host),
     never logs it, and no API route returns it.
   - **Labels** (optional): ingest only issues carrying ANY of these labels (comma-separated,
     case-insensitive).
   - **Product names** (optional): names a body may cite a version under, e.g. `Example Air` so
     "Example Air 0.4.2" is read as release 0.4.2. Each repository's own name is added automatically.
   - **Only issues and comments created on or after** (optional, `YYYY-MM-DD`, midnight UTC):
     bounds a backfill. Each issue and each comment is judged by its own `created_at`, so a new
     reply on an old issue is still ingested. The listing's `since` is raised to this day too,
     so the pages of older issues are never fetched. An invalid date is ignored (no bound).
   - **Skip authors with these GitHub roles** (optional, comma-separated `author_association`
     values: `OWNER`, `MEMBER`, `COLLABORATOR`, `CONTRIBUTOR`, `FIRST_TIME_CONTRIBUTOR`,
     `FIRST_TIMER`, `MANNEQUIN`, `NONE`): keeps the maintainers' own issues and replies out of
     customer feedback. Also judged per item: a customer's reply on a maintainer's issue is
     still ingested. Unknown values are ignored.

   Labels select the THREAD (an issue outside them drops its comments too); the date and role
   filters select individual ITEMS. The webhook applies all three exactly as the poller does.

### Sizing a large repository

Every ingested item costs one Bedrock call plus Comprehend in the processor, so the filters above,
not GitHub's quota, are the main cost control. As an example, a measurement with the plugin's own
client against a public open-source repository with about 6,600 issues and 10,900 pull requests
gave:

| | Value |
|---|---|
| Pull requests in the issues listing | ~46% of entries (skipped, but each page still costs a request) |
| Bot comments (`github-actions[bot]`) | ~1 in 3 (skipped) |
| Human comments per issue | ~1.5 |
| GitHub latency | ~0.4 s per request |
| Full backfill, no filters | ~16,500 items, ~6,400 requests |
| Per run | the 1,500-item cap is reached after ~550 requests (~3.5 min) |

For that repository, a full unfiltered backfill completes over ~11 scheduled runs (~5-6 hours) and
uses roughly 1,100 requests an hour, well inside a token's 5,000. A start date and `OWNER, MEMBER,
COLLABORATOR` are what shrink it.
3. Enable the schedule (every 30 minutes; the rule ships disabled). "Run now" works as for every source.

### Private repositories

Supported, with the same token. A fine-grained token can be granted access to private
repositories of the account or organisation that owns it (an organisation may require an admin
to approve the token). Read-only **Issues** + **Metadata** is still all that is needed. Two
things to know:

- GitHub answers **404**, not 403, for a repository the token cannot see. The ingestor logs
  "not found or not visible to the token", skips that repository and carries on with the others,
  so a missing grant shows as a repository with no data, not a failed run.
- Issue text from a private repository becomes ordinary feedback in the data lake: visible on
  the Dashboard, in search and to the assistant for every user whose category and source access covers it.
  Restrict categories (Administration → Privacy & access → Users → a person's category access), or make the source
  restricted ([source-policies.md](source-policies.md#access-by-category-and-by-source)), if that matters.

The design-system GitHub token (`/voc/design/integrations`, [company-context.md](company-context.md)) is deliberately **not** reused: it
lives in a different store with different readers, and a separate, issues-only token keeps both
blast radiuses small.

### Configured by your GitHub connection (7.50.02)

With the engineering agents (on by default; `-c engineeringAgents=false` removes them), the deployment's source
configures itself: connecting a repository under **Agents → Connections → Connect GitHub** (the two-click GitHub App)
is what makes its issues read. There is no Data sources step, no token to paste and no repository webhook to add. When
an installation saves its connections, and on **Check installation**, the Agents API
(`lambda/engineering/connectors/issues_sync.py`):

- adds each connection's repository to the source's **Repositories** (`github_issues_repos`, up to 20) and records it in
  `github_issues_repos_managed`, the repositories it added; a repository already listed (an administrator's entry, a
  URL included) is left as it was and never claimed;
- signs the source in with that App (`github_app_id`) when it had no sign-in yet;
- turns the source's schedule on (the card's **Enabled** switch) when it added a repository or signed the source in
  and the schedule was off;
- creates the `voc-agent` label on each connected repository when it is missing (name `voc-agent`, color `#5319e7`,
  "Picked up by the VoC agents"), through the token function's `ensure_label` action: an installation token of exactly
  `{issues: write}` for that one repository, revoked at once. It creates no other label and never answers the token.

Only a connection made through one of the deployment's GitHub Apps, or a public repository read through one (below),
is followed: a fork, a connection made with a fine-grained token and a GitLab connection are not. This is by design
(the owner's decision of 2026-12-26): the source reads issues with the App's read-only installation tokens, which the
token function mints and revokes per run; a token or GitLab connection is the engineering agents' own, for their runs.

Each step is an audit row of the connections' partition (`issues_source_added`, `issues_source_removed`,
`issues_schedule_enabled`, `issues_read_on` / `issues_read_off`, `issues_label_created`). The rules merge, they never
overwrite:

- an administrator's own repositories are never removed;
- a source an administrator set to a **token** stays on the token: nothing is added, and the connection says so ("The
  GitHub Issues source signs in with a token: add this repository under Administration → Sources → Source settings");
- a source signed in with another of the deployment's Apps keeps it;
- removing a connection, or turning off its **Read this repository's issues** switch (on each connection, on by
  default), takes its repository out only when `github_issues_repos_managed` says the automation added it.

The App's deliveries already arrive on `/webhooks/github_issues` (an App made in a workspace: on the workspace's own
`/webhooks/github_issues/{workspace id}`, 8.00.00), checked with the App's own webhook secret:
an issue opened or labelled on a connected repository is ingested in real time, and the schedule picks up the rest.
The setup guide's first step shows both as automatic ticks ("Issues: read automatically from N repositories", "Label
voc-agent: created"), and readiness's `issues_source` and `issue_label` checks pass from that state, before the first
poll.

**The card is the advanced view.** Administration → Sources → Source settings → GitHub Issues, in its Deployment scope
(`/admin/sources/plugins/github_issues?scope=deployment` opens it, expanded) then says "Managed by your GitHub connection: issues from N repositories", with a link to Agents →
Connections; the fields are under **Configure manually (advanced)**. That manual path signs in App-first: with an App,
the App is chosen (the only one preselected, a select for several) and the token field sits behind **Use a
fine-grained token instead**; a source saved with a token stays on the token; with no App, **Connect GitHub** links to
Agents → Connections.

**Who writes the settings.** One function, `voc-engineering-issues-config` (VocProcessingStack,
`lib/stacks/engineering-issues-config.ts`, `lambda/engineering/connectors/issues_config.py`; only where the engineering
agents and github_issues, with its schedule, are both deployed), reads and writes them; the Agents API holds no grant on
the secret or the schedule rule and only invokes it by name. Its own role holds exactly `secretsmanager:GetSecretValue`
and `PutSecretValue` on the shared API-credentials secret's ARN and `events:DescribeRule` and `EnableRule` on the
github_issues schedule rule (no function URL, no resource policy, no table, no bucket). It takes `follow {connection_id,
repository, app_id}`, `unfollow {connection_id, repositories}` and `status {}` and refuses anything else, and any
other key, before it reads anything; it writes only `github_issues_repos`, `github_issues_repos_managed` and
`github_issues_github_app_id`, every other key written back as read; and it answers only `{repos, repos_managed,
github_app_id, sign_in, token_set, schedule_enabled}`, never the token or another plugin's key. A save of the
Integrations API at the same moment is not lost: the version read is checked again just before the write, and when
another save landed in between, the change is applied again on top of it. The label is the token function's, which
the Agents API already invokes.

**In a workspace (8.00.00).** A workspace's connections follow that workspace's own GitHub Issues source, never the
deployment's: the Agents API names the request's workspace (`workspace_id`) on every call, and the function then reads
and writes the workspace's github_issues credentials parameter (`{prefix}/{ws}/credentials/github_issues`, the plugin's
bare keys `repos`, `repos_managed`, `github_app_id`; its version checked as the secret's is), what the github_issues
ingestor reads there; its role holds `ssm:GetParameter` and `ssm:PutParameter` on that one plugin's parameter of any
one workspace, no delete. The schedule rule is one per deployment and serves every workspace, so a workspace's follow
never turns it on (as the Integrations API refuses a workspace's enable): the answer says the rule's state, and the
workspace's own plugin settings say whether the plugin runs there.

### Any public repository (7.57.00)

A public repository you do not own, connected read only under **Agents → Connections → Add a public repository**
([autonomous-engineering.md](autonomous-engineering.md#any-public-repository-75700)), is followed the same way: its
connection adds it to the source's **Repositories**, signed in with the deployment's App, and its issues are read as
feedback. Two differences:

- **How it is read.** No installation of the App covers it, so `issues_token` answers one more token for it: an
  installation token of the App with `metadata: read` alone that names no repository (GitHub serves a public
  repository's issues to any reader). The token function reads the repository with it first, and one that turns out
  private or missing stays `uncovered`. A failure there never stops the covered repositories' read. A public
  repository listed by hand that no installation covers is read this way too.
- **No label, and no webhook.** The `voc-agent` label is never created on it (a label is a write, and nothing is
  written to a repository connected read only), so the trigger's label check stays `unknown` there, and no App webhook
  delivers its events (the App is not installed on it): the schedule picks its issues up every 30 minutes.

A fork connection (the fork workflow) is never followed: its issues are its upstream's, which the upstream's own
public connection reads.

### Signing in with a GitHub App (7.45.00)

With the engineering agents (on by default), a source can sign in with one of its scope's GitHub Apps instead of a
token (the deployment's Apps for the deployment-wide source, a workspace's own Apps for that workspace's source: since
8.00.00 each workspace has its own engineering agents): the Apps an administrator makes under Agents → Connections
([autonomous-engineering.md](autonomous-engineering.md#a-github-app-in-two-clicks-74500)). On the deployment's card
(Administration → Sources → Source settings in its Deployment scope, `/admin/sources/plugins?scope=deployment`, for
platform admins inside a workspace; outside a workspace the page is the deployment's), the App is the default once one
exists (the only one preselected, a select for several; its id is saved as `github_app_id`), and **Use a fine-grained
token instead** saves `none`, which is no App. Connecting a repository does all of this for you (above). A new App is
named `VoC Autonomous Agent <4 hex>`; renaming one is done on GitHub (Settings → Developer settings → GitHub Apps → the
App → **Edit**), and **Check installation** on Agents → Connections then records its new slug.

Each run asks the GitHub Apps' token function (`voc-engineering-app-tokens`) for `issues_token` with its repositories:
for each one the installation that covers it, and one installation token per installation, exactly
`{issues: read, metadata: read}`, narrowed to the run's repositories it covers, so no token the source holds can read
code or write anything (the App itself may: its key never leaves the token function and the broker). The run reads
each repository with its installation's token, skips one no installation covers (logged: "not covered by the GitHub
App's installation"), and revokes every token when it ends (`DELETE /installation/token`). A token function that
refuses or cannot be reached fails the run (`GitHubAppSignInFailed`, counted by the circuit breaker, the run row
`error`), and so does a source naming an App without the engineering agents: nothing is fetched, and the failure shows
(8.00.00; before, the run ended `completed` with 0 items). Inside a workspace the card offers the workspace's own Apps (8.00.00: its GitHub
connections, read with its `X-Workspace-Id`), and its run names its workspace to the token function, which mints only
for an App of that workspace (its `CONNECTIONS#<ws>` / `GITHUB_APP#<id>` row, the key from the workspace's own
parameters: `lambda/engineering/connectors/app_tokens.py` `app_belongs_to`; D8, no workspace signs in with another's
App). The pasted token stays available.

## Real-time delivery (optional webhook)

The poller alone is complete; the webhook only removes the up-to-30-minute delay. A GitHub App made under Agents →
Connections already has its hook here (below), so these steps are for a token-signed source.

1. Pick a random secret (e.g. `openssl rand -hex 32`) and save it as **Webhook secret** in the
   plugin's settings.
2. In each repository: Settings → Webhooks → Add webhook:
   - Payload URL: `<API endpoint>/webhooks/github_issues`
   - Content type: `application/json`
   - Secret: the same secret
   - Events: *Issues* and *Issue comments*.

`POST /webhooks/github_issues` is public at the gateway (GitHub cannot present a Cognito token)
and carries its own stage throttle (10 rps, burst 20; the workspaces' endpoints share a bucket of their own,
`lib/stacks/api-gateway.ts`). The handler authenticates every delivery before reading it:

| Check | Refusal |
|---|---|
| A webhook secret is configured | 503: fail closed, never "accept unsigned" |
| The body decodes | 400 |
| Body at most 1 MB | 413 |
| `X-Hub-Signature-256` present and equal to `sha256=` + HMAC-SHA256(raw body, secret), constant-time compare | 401 |

**A GitHub App's deliveries.** An App made under Agents → Connections where this webhook is deployed has its
hook on `<API endpoint>/webhooks/github_issues` already (8.00.00: an App made inside a workspace, on that workspace's
own `<API endpoint>/webhooks/github_issues/{workspace id}`, below), with a secret of its own that GitHub generated and
the deployment stored (`/[<prefix>-]voc/engineering/_github-app/<app_id>/webhook`). A deployment-wide source whose
`github_app_id` names that App takes its deliveries: a delivery whose `X-GitHub-Hook-Installation-Target-Type` is
`integration` and whose `X-GitHub-Hook-Installation-Target-ID` is that id is checked against the App's own secret (read
from SSM, kept five minutes), and against nothing else. The headers only choose the secret: the signature must still
match it, so a forged header is the bad signature's 401, and a secret that cannot be read refuses the delivery (401). A
delivery naming no App, or another one, is checked against the **Webhook secret** as above. The webhook role may read
the Apps' `…/webhook` parameters and nothing else of them, only where the engineering agents are deployed too.

In a workspace (multi-workspace; its deliveries are ingested into it) the payload URL is
`<API endpoint>/webhooks/github_issues/{workspace id}`, and the secret, repositories and labels
are the workspace's own. There the body checks come first, then an unknown workspace or one without a webhook secret
answers 401 like a bad signature ([plugin-architecture.md](plugin-architecture.md#a-workspaces-webhook-endpoint)).
Since 8.00.00 an App made in the workspace has its hook there, and its deliveries are taken by the same rule as
above, with two differences: the `github_app_id` is the one saved in the workspace's own source settings, and the App
must be the workspace's own (its row among the workspace's GitHub connections in `voc-agents`, read once the body
checks pass and kept a minute), so another workspace's App id typed into the settings never opens the endpoint with
that App's secret. A delivery naming another App, or an App that is not the workspace's, is checked against the
workspace's **Webhook secret**; a forged header, an App secret that cannot be read and an ownership that cannot be
read are all the bad signature's 401. An App made in a workspace before 8.00.00 has its hook on the deployment's
address, where its deliveries are refused: **Check installation** in the workspace (Agents → Connections) moves it
(8.00.00): the token function reads the App's hook with the App's own JWT and sets its URL to
`<API endpoint>/webhooks/github_issues/{workspace id}` when it differs (nothing else of the hook changes), and the
move is recorded on the App (`hook_url`) with a `github_app_hook_moved` audit row. A move GitHub refuses is logged
and tried again on the next check. Then redeliver anything missed from the App's **Advanced** → Recent Deliveries
on GitHub.

Verified deliveries for an unconfigured repository, pull requests, bot comments, deletions (and `transferred`,
`pinned`, `locked` and their opposites), `ping` and other events are acknowledged with 200 and dropped. A webhook item
and a later poll of the same issue share one id, so the processor keeps one item and refreshes it with whichever copy
is newer.

## What is ingested

| Item | Id | Text |
|---|---|---|
| Issue | `owner/name#123` | title + body (markdown stripped, code blocks cut to their first five lines, capped at 4,000 chars) |
| Comment | `owner/name#123/comment-<id>` | `Re: <issue title>` + body (body capped at 2,000) |

Pull requests (which GitHub's issues API also returns) and comments by bots are skipped.

**Comments are separate items, linked by `parent_id`, not folded into the issue.** A folded issue
would be one ever-growing text, re-enriched on every reply, and the "+1, still broken on 0.4.3"
replies that carry most of the signal would be averaged into it. As their own items, comments are
categorised and scored on their own and carry their own version mention.

### Updates to issues already ingested

A stored issue or comment is **refreshed in place** when a newer copy of it arrives, from the
webhook (`labeled`, `unlabeled`, `closed`, `reopened`, `milestoned`, `edited`, …) or from the next
poll (the listing is by `updated_at`, so any change re-lists the issue). The processor
(`lambda/shared/source_updates.py`, called from `lambda/processor/handler.py`) compares the copy's
`issue_attributes.updated_at` with the stored one. Only records of a source whose manifest declares
`capabilities.updatesItems` (this plugin's does) and that carry `issue_attributes` are refreshed this way; a record
from any other source that happens to carry `issue_attributes` is a normal new item, and a copy of an id it already
stored is skipped as a duplicate:

| Incoming copy | Effect |
|---|---|
| Older stamp (an out-of-order or re-delivered event) | Nothing |
| Same stamp, same attributes and text | Nothing (an identical resend) |
| Newer stamp, or same stamp with different content, or the stored item has no stamp and differs | `issue_attributes` replaced: labels, state, state reason, milestone, 👍 / reactions, linked PRs, comment count, version, component, error signature, … |
| …and the text (title + body) changed | The item is also re-enriched through the processor's normal path (language, sentiment, the model's category / urgency / summary / persona); text and title are replaced |
| No stamp on the incoming copy | Nothing (it cannot be ordered) |

Each refresh stamps `updated_by`, `updated_at` and `change_reason` `source_update`, and the item as it was is kept
under `silver/` ([data-lake-structure.md](data-lake-structure.md#silver-history-silver)). What a refresh never does:

- **Delete, or create a second item.** It is one conditional `update_item` on the existing item; the
  keys, the date index (`gsi1*`) and `date` stay those of the first ingest, so the Dashboard keeps
  counting the item on the day it arrived. Only `gsi2pk` (category), the sentiment half of `gsi2sk`
  and `gsi3pk` (urgency) follow a re-enrichment, and the aggregator moves the day's counters on the
  resulting MODIFY.
- **Overwrite a person's correction.** A category set through `PUT /feedback/{id}/category`
  (`category_source: manual`) is kept, and so is its subcategory; dimensions set by hand (or by the
  source or its profile) are kept; tags are never touched. A correction that lands while a refresh is
  in flight makes the refresh fail its condition and retry, and the retry keeps the correction.
- **Replace a good enrichment with a fallback.** If the model call fails on an edited issue, only the
  attributes are refreshed; the text stays as stored, so the next copy tries the enrichment again.
- **Re-enrich a summary-only source** (`pii: summary_only`): no customer text is stored to compare
  with, so only the attributes refresh.

A comment carries its issue's labels, state and milestone, so its `updated_at` is the later of the
comment's own and its issue's, and the poller re-sends **every** comment of a changed issue (not only
those edited since the watermark). A label change or a close therefore reaches the stored comments on
the next poll; a webhook `issues` event updates the issue at once and its comments on that poll.

The processor's idempotency key for these items includes a fingerprint of the attributes and text,
so an identical resend is still answered by the idempotency store while a changed copy is processed.
New items are written with `attribute_not_exists(pk)`, so a replayed first copy can never overwrite
a later refresh.

An issue that leaves the configured **Labels** filter still refreshes what was stored while it matched
(8.00.00): a changed issue outside the filter is sent, with its comments, as a `refresh_only` copy, which the
processor applies to a stored item in place (its labels, state and the rest of `issue_attributes`) and never stores
as a new item (counted `RefreshOnlyNotStored` when nothing was stored). A webhook `issues` event for such an issue
sends the issue's copy at once; its comments follow on the next poll. A repository's first listing stored nothing,
so it sends no refresh and fetches no comments for an issue outside the filter. Each such issue with comments costs
one comments request on a later poll, and its copies count toward the run's item cap. A `refresh_only` copy is not
archived by the ingestor or the webhook: it travels inline (the GitHub payload and the mapped item), and the
processor writes it to the raw bucket only when a stored item takes the refresh, under the processing day
(`raw/github_issues/{y}/{m}/{d}/<item stem>/<sha16>.json`, named on the item's `also_archived_on`, so an erasure
deletes it with the item). An issue that never matched the filter, or a comment on one, is never kept in the raw
lake.

Every other copy's untouched GitHub payload is archived to the raw bucket by both the ingestor and the webhook, like every
source: `raw/github_issues/{y}/{m}/{d}/<item stem>/<sha16>.json`, dated by the item's `created_at`, one write-once
object per content version (an identical copy writes nothing; nothing is overwritten). The item's folder holds every
version; the stored `s3_raw_uri` stays the first copy's. A run or a delivery in a workspace
([multi-workspace.md](multi-workspace.md)) archives under `ws/{ws}/raw/github_issues/…`. A redact or summary-only
source keeps no raw copy.

### `issue_attributes`

Computed deterministically in the plugin (`plugins/_shared/github_text.py`, no model call), so
two reports of one bug produce the same values and cluster. Validated by
`schemas.IssueAttributes` and stored on the feedback item as one map:

| Field | Meaning |
|---|---|
| `kind`, `repo`, `number`, `parent_id` | issue or comment; a comment's `parent_id` is its issue's item id |
| `state`, `state_reason`, `milestone`, `labels` | as on GitHub (a comment carries its issue's state, milestone and labels; `state_reason` is the issue's only) |
| `plus_one`, `reactions_total` | 👍 count and all reactions; the UI's **reach** is `1 + plus_one` |
| `author_association` | `OWNER`, `MEMBER`, `CONTRIBUTOR`, `NONE`, … |
| `comment_count`, `updated_at` | issue only / as on GitHub for an issue; for a comment, the later of its own and its issue's (it carries the issue's thread fields), which is what orders an in-place refresh |
| `linked_prs` | PR numbers the text links (`github.com/<repo>/pull/N`, `PR #N`); a bare `#N` is not counted, because it may be an issue. GitHub's own linked-PR relation lives in the timeline API (one extra request per issue) and is not read, by design (the owner's decision of 2026-12-26: one request per issue per run for a field nothing decides on) |
| `software_version`, `version_source` | see below |
| `component` | an `area:` / `component:` / `comp:` / `scope:` / `module:` / `feature:` label (`:` or `/`), else an issue-form *Component* / *Area* / *Feature* / *Module* field; a comment takes its issue's |
| `error_signature` | the first error line (code blocks first), lower-cased, with numbers, quoted strings, paths, URLs, hex and UUIDs masked: `TypeError: Cannot read properties of undefined (reading 'id')` → `typeerror: cannot read properties of undefined (reading <str>)` |
| `has_repro` | an answered issue-form *Steps to reproduce* field, or the usual phrases in free text (an unanswered `_No response_` field is not a repro) |

### Software version

`parse_software_version` takes the **first confident match** in this order, else none (a guess
would split one release's trend across fake versions):

1. **Issue form**: a `### … Version` section (`### Version`, `### App version`) whose answer contains a version, but
   not one naming the environment (`### OS version`, `### Node version`).
2. **Labels**: `v1.2.3`, `version:1.2`, `version/1.2`.
3. **Body**: `version: x.y.z` (unless the word before is an environment, as in `Node version:
   18`), then `<product> x.y.z` for the configured / repository product names (`Example Air 0.4.2`),
   then a bare `v0.4.2` (v-prefixed, three parts, not after `node`, `macOS`, …).

The leading `v` is dropped; a pre-release suffix is kept (`1.0.0-beta.2`). A comment's own
mention wins; otherwise it inherits its issue's version.

## Incremental fetch and rate limits

REST, not GraphQL: the REST issues endpoint supports `since=` and conditional requests, and a
304 answer does not count against the quota, which GraphQL cannot offer. Per repository, per run:

- `GET /repos/{repo}/issues?state=all&sort=updated&direction=asc&since=<watermark>`: oldest
  change first, so the watermark advances issue by issue; `Link: rel="next"` pagination.
- `If-None-Match` with the ETag of the last listing made at the same `since`: an unchanged
  repository costs one free 304.
- For each changed issue with comments: `GET …/issues/{n}/comments`, all of them (a new
  comment bumps its issue's `updated_at`, so every new comment is seen, and every stored comment
  gets its issue's current labels / state; see "Updates to issues already ingested"). Usually the
  same single request as a `since=` listing; a long thread re-sends all its comments, which count
  against the per-run item cap but cost no model call unless their text changed (a comment's text starts with `Re: <issue title>`, so retitling an issue re-enriches its comments).
- The watermark (`github_issues#repo#<owner/name>` in the watermarks table; `WS#{ws}#github_issues#repo#<owner/name>`
  for a run in a workspace) stores `since`, the
  issue numbers already processed at that instant (`since` is inclusive) and the ETag. It is
  committed **only after** every item of the run reached the processing queue, so a failed run
  re-fetches instead of skipping.

The run **never sleeps**. It stops early (successfully, keeping its progress, resuming next
run) on a 403/429 with `Retry-After` or an exhausted quota, once GitHub reports 25 or fewer requests of quota
left, when less than 20 seconds of the Lambda's budget is left (60 s more is kept back for the
final queue send), or after 1,500 items. A 404 skips that repository; any other error status (a 401 for a bad or
expired token, a 5xx) fails the run and counts against the circuit breaker.

With the 5,000 requests/hour of a token, a 30-minute schedule covers well over a hundred busy
repositories; the 1,500-item cap is what bounds a first backfill (it completes over several runs).

**Why not the `gh` CLI or no token.** `gh` calls this same REST API with a token under the same
5,000/hour limit, so it buys nothing and would be a binary to ship in an ARM64 Lambda.
Unauthenticated requests get 60/hour per IP, shared with every other tenant on Lambda's egress
addresses. A source may sign in with its scope's GitHub App instead
([above](#signing-in-with-a-github-app-74500)): each installation token then has its installation's own limit, not a
person's.

**Why per-issue comment fetches, not the repository-wide comments listing.**
`GET /repos/{repo}/issues/comments` would cut a backfill's requests by ~13× (≈300 pages instead
of ≈6,200 calls for the example repository above). But each repository-wide comment carries only
its issue's URL, so mapping it needs the parent issue (title, labels, version), which a resumed run
may not have seen: one extra request per uncached parent, which gives most of the saving back. And requests are
not the bottleneck: the item cap and the processor's per-item model call are.

## Pull-request discussions

Not ingested. PR review threads are mostly code review, not customer voice, and would dilute the
trends. PR numbers an issue links are kept in `linked_prs`.

## Where it shows up

- **Dashboard → GitHub Issues** (only when the window holds GitHub feedback): reports and average
  sentiment per release, what is new in the latest release compared with every earlier release in
  the window (error signatures, components, categories), its top complaints and errors, a
  per-label table with reach and open count, and the release watch. A repository picker appears with more than one
  repo.
- **`GET /metrics/github?days=&date_basis=&repo=`** (`lambda/api/metrics_handler.py` +
  `lambda/shared/github_metrics.py`): the same breakdown, computed from the items after the caller's category and
  source access, with the usual `is_partial` / `partial_reason` / `scanned_through`.
- **`GET /metrics/release-watch`**: feedback before and after each GitHub version first seen in the window
  ([decisions-and-release-watch.md](decisions-and-release-watch.md#release-watch)).
- **`GET /feedback?version=0.4.2&label=bug`**: list filters (also on `/feedback/urgent` and `/feedback/search`).
- **AI assistant**: `get_metrics` with `metric: "github"`, and `search_feedback` with
  `version: "0.4.2"`.
- **Engineering agents** (on by default; [autonomous-agents.md](autonomous-agents.md#triggers-and-budgets)):
  an engineering agent's `github_issue` trigger starts a run from an ingested issue (`issue_attributes.kind`
  `issue`, `state` `open`) of its repository connection's repository, of its kind (`dimensions.feedback_type` `bug`
  or `feature_request`, or the kind Issue triage gave it when the trigger requires triage), first ingested within its
  look-back (1-30 days, default 7). On a public repository the issue must carry the trigger's label (`voc-agent` by
  default: a maintainer's, since only a maintainer labels an issue); on a private one (a connection with
  `repository_private`, which a connection the GitHub App made carries) a trusted author (`OWNER`, `MEMBER`,
  `COLLABORATOR`) may stand in for it when the trigger sets `trusted_authors`. The source may
  sign in with that App ([above](#signing-in-with-a-github-app-74500)) in place of a fine-grained token
  ([autonomous-agents.md, "To enable Bug fixer"](autonomous-agents.md#default-agents)). Labels are read from the
  stored item, which a refresh keeps current, so the label may be added after the issue was ingested, within the
  look-back: a label added later than that is not picked up by the trigger, by design (the owner's decision of
  2026-12-26): an administrator starts the run with Run now `{issue}` on the agent (`POST /agents/{id}/run`, [autonomous-agents.md](autonomous-agents.md#triggers-and-budgets)). One run per issue and stage, ever (its `ISSUE_RUN#` claim). The
  run is told the issue's number and repository only, never its text, and its pull request says `Fixes #N`. Only
  items of the agent's own engineering scope start a run (`lambda/agents/heartbeat/issues.py`): a workspace's agent
  reads its workspace's items (8.00.00), the deployment's agent the deployment's own (or, with
  `-c engineeringWorkspace=<id>` after the cut-over, the default workspace's); no other workspace's items do.

## Files

| Path | Role |
|---|---|
| `plugins/github_issues/manifest.json` | config fields, schedule, webhook declaration, `updatesItems` |
| `plugins/github_issues/ingestor/handler.py` | polling, App sign-in, watermarks, commit-after-send |
| `plugins/github_issues/webhook/handler.py` | signature check (the source's secret or its App's), event filtering |
| `plugins/_shared/github_text.py` | version / error signature / component / repro / markdown (pure) |
| `plugins/_shared/github_mapping.py` | payload → feedback item, shared by both Lambdas |
| `plugins/_shared/github_api.py` | REST client: ETag, Link pagination, rate-limit and budget stops, token revocation |
| `plugins/_shared/github_config.py` | repos (URL parsing) / labels / product names / start date / excluded roles / App id from the plugin's settings |
| `plugins/_shared/raw_archive.py` | the raw-archive write both transports share |
| `plugins/github_issues/test/` | pytest: parsing tables, mapping, scripted GitHub responses, App sign-in, webhook |
