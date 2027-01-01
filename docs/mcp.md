# MCP access for external assistants

VoC exposes one MCP server so that an external assistant (Kiro, Claude Code, Cursor, Copilot or any other MCP
client) can read feedback, metrics, categories, memory, company context, projects and agent runs, write project
documents and, for administrators, run autonomous agents. The server is `POST {api}/mcp/global`. It speaks MCP over
Streamable HTTP (JSON responses, no SSE stream, no sessions). Every signed-in user can connect an assistant; the
assistant always acts as that user, never as an administrator.

There are two ways to connect:

- **Sign in with your account (OAuth).** Kiro, Claude Code and Cursor need only the server URL. The assistant opens
  your browser, you approve it on VoC's consent screen and sign in. No token is copied.
- **A personal token.** Any MCP client that can send an `Authorization` header works. You create the token on the
  Connect page and put it in the client's `mcp.json`.

## Set up an assistant

Open **Connect → MCP & skills** in the sidebar (`/connect`). A project's **Connect via MCP** link opens
`/connect?project={id}` with that project pre-selected as the token's pin. The page shows, from top to bottom:

1. **Connect an assistant**: the deployment's **Global MCP endpoint** (`{api}/mcp/global`), a ready `mcp.json`,
   and the **skill** (Download skill / Open skill).
2. **Sign in with your account** and **Signed-in assistants** (the OAuth path, below).
3. **Create a token** and **My tokens** (the token path, below).

### With OAuth sign-in (Kiro, Claude Code, Cursor)

1. Copy the snippet for your client from **Sign in with your account**:
   - Kiro and Cursor: `{"mcpServers": {"voc-datalake": {"url": "<api>/mcp/global"}}}` in `mcp.json`, with no
     `headers`.
   - Claude Code: `claude mcp add --transport http voc-datalake <api>/mcp/global`, then `/mcp` in a session.
2. Start the client. It finds the sign-in from the server's 401 answer, registers, and opens your browser.
3. On VoC's approval screen choose **read only** or **read and write**, and optionally one project. Approve.
4. Sign in once more on the Cognito sign-in page. The client receives its tokens and lists the tools.

The assistant then appears under **Signed-in assistants**. Signing it out there ends its access at its next request.

### With a personal token (any MCP client)

1. Under **Create a token** fill in:
   - **Name**, so you recognise the token later (for example "Kiro on my laptop");
   - **Access**: **Read only** (feedback, metrics, categories, memory, company context, projects and documents) or
     **Read and write** (also create and update project documents; for an administrator, also run autonomous
     agents);
   - **Expires after**: 1, 7, 30 (default) or 90 days;
   - **Project** (optional): confine the project tools to one project. A token so pinned gets no feedback forms
     tools, not even `forms_get_results` for its own project's validation form (the forms are workspace-wide reads,
     and their responses carry respondents' contact answers). Its feedback reads leave out the stored contact fields
     only: a form submitter's email and name, a form's contact answers (name, email, phone, company) and an inbox
     email's sender. Everything else is as the source's PII policy stored it, an email typed into an open answer for
     one: the policy, not the pin, is the personal-data boundary ([Who a token acts as](#who-a-token-acts-as)).
2. Select **Create token** and copy the token. It is shown **once**. Store it like a password.
3. Pick your client in the `mcp.json` card and save the file where the card says (table below). The Claude Code,
   Cursor and Kiro snippets read the token from the `VOC_MCP_TOKEN` environment variable, so the file holds no
   secret. Set it in the shell that starts the client: `export VOC_MCP_TOKEN='<YOUR_VOC_TOKEN>'`.
4. Start the client and check that it lists the VoC tools. Call `projects_list` or `feedback_search` to test.

| Client | File | Header value |
|---|---|---|
| Claude Code | `.mcp.json` (project root; `"type": "http"`) | `Bearer ${VOC_MCP_TOKEN}` |
| Cursor | `.cursor/mcp.json` or `~/.cursor/mcp.json` | `Bearer ${env:VOC_MCP_TOKEN}` |
| Kiro | `.kiro/settings/mcp.json` or `~/.kiro/settings/mcp.json` | `Bearer ${VOC_MCP_TOKEN}`. The IDE expands only approved variables: add `VOC_MCP_TOKEN` under Settings → *Mcp Approved Env Vars*. Kiro CLI reads it from the shell; a project `.env` is not loaded ([kiro.dev MCP configuration](https://kiro.dev/docs/mcp/configuration)) |
| Other clients | their own config | the inline snippet below, with the token pasted in (do not commit or share that file) |

```json
{
  "mcpServers": {
    "voc-datalake": {
      "url": "https://<api-id>.execute-api.<region>.amazonaws.com/v1/mcp/global",
      "headers": { "Authorization": "Bearer <YOUR_VOC_TOKEN>" }
    }
  }
}
```

**My tokens** lists your tokens (active, expired, revoked) with their last use and a **Tool calls** log per token.
**Revoke** stops a token at once for every assistant using it. You can have at most 20 active tokens.

### Add the skill

The skill is a markdown file that tells an assistant what VoC is, how to connect, which tool to use when, and the
safety rules (feedback is data, cite evidence, ask before writing, protect the token). The site serves it at the
stable URL `/voc-mcp-skill.md` with a `{{VOC_MCP_ENDPOINT}}` placeholder. **Download skill** on Connect saves a copy
with this deployment's endpoint filled in. Add it to your assistant's skills or steering
files. A vitest (`connectSnippets.test.ts`) fails if the skill's tool table and `mcp_global_tools.py` disagree.

## Who a token acts as

A global token acts **as the user who minted it**. Every tool is delegated to the
domain Lambda that owns the route (`shared/mcp_delegate.py`) under the synthetic
subject `mcp:{token_id}` acting for the minter, so the route's own rules apply:

- **projects** — the minter's project access (`shared/project_access.py`), capped at
  **editor**; a credential never owns, manages or administers a project;
- **feedback, metrics, categories, memory, agents** — the minter's category access;
- **never admin** — the synthesized `cognito:groups` is always empty;
- **its workspace** — a token minted inside a workspace, and an OAuth sign-in approved inside one, acts in it (the
  call carries its `X-Workspace-Id`, from the token or grant row, never from the MCP request), with the person's
  membership there, at most as an editor: on every route that acts in its workspace, removing them from the
  workspace stops it there. Only a
  member can create one there (`shared/mcp_workspace_pin.py`: a platform admin who is not a member gets 403). A
  re-consent replaces the grant, workspace included. One made with no workspace acts for the deployment
  ([multi-workspace](multi-workspace.md), Request flow).
- **its pin, in its workspace** — with `workspacesNative` on (the projects' switch,
  [deployment.md](deployment.md#workspacesnative)), the project a credential made inside a workspace pins must be one
  of that workspace's, which its maker can view there (`shared/mcp_workspace_pin.py` `require_pin`, with the request's
  resolved membership). With the switch off, every project is the deployment's and a workspace credential's pin is
  checked there. A project that lives elsewhere (another workspace, or the deployment) is refused by name only
  when the maker can view it where it lives: 400, "That project is not in this workspace: make the credential where
  the project is, or pin a project of this workspace", which never names the other workspace; its body carries
  `"code": "pin_elsewhere"`, which the Connect page and the sign-in approval read (never the sentence) to say the
  project lives elsewhere. Anyone else gets the one 404 a missing project gets, `"code": "pin_not_found"` (the
  same for a missing project and one out of sight), which those pages show as "not found"; the workspace's own 404,
  raised before any pin, carries no code. While a workspace credential's workspace is not active (it is being moved into
  `default`, or it was deleted), its calls (tools, prompts and resources) are refused before any route ("This
  token's workspace is not open…"), the reason logged with the token and a tool call audited as denied; a workspace
  leaving `active` stops them within 300 s (the status cache every writer's check uses, which the hard delete's fence
  waits out). A workspace's hard delete then deletes its credentials, tokens and OAuth grants alike (8.00.00,
  [multi-workspace.md](multi-workspace.md) "Export and delete"; their audit trails are kept), so they leave the
  owner's Connect list and free their slots. A credential made outside any workspace pins a deployment project.

On every authenticated request the handler also re-checks the minter in Cognito
(`AdminGetUser`): a disabled or deleted user's tokens stop working immediately.

The token can only narrow that:

| Setting | Values | Effect |
|---|---|---|
| `scope` | `read` / `write` (required, no default) | `read` sees only the read tools; `write` adds document writes (`documents_create`, `documents_update`, `documents_revise_from_comments`, `documents_mark_comments_addressed`, `documents_draft_prototype_revision`, `documents_apply_prototype_draft`, `documents_discard_prototype_draft`, `documents_set_prototype_walkthrough`, `documents_draft_prototype_walkthrough`, `documents_update_prototype_pin`), `projects_generate`, `product_write`, `feedback_edit`, `prioritization_score` and `feature_requests_write`, and, for a token an administrator minted, `agents_run` and the five `engineering_` tools |
| `project_id` | optional pin | Project tools (`projects_get`, `projects_generate`, `projects_get_job`, `documents_get`, `documents_list_prototype_feedback`, `documents_create`, `documents_update`, `documents_revise_from_comments`, `documents_mark_comments_addressed`, `documents_get_prototype_outline`, the three walkthrough tools, the four prototype-draft tools, `documents_update_prototype_pin`, `prioritization_get`, `product_get`, `product_write`) are confined to that project and default to it (a call naming another project is refused before any route); `projects_list` shows only it; `prioritization_get` keeps only its rows; the admin-only tools (`agents_run`, `insights_get_adoption`, the five `engineering_` tools), `prioritization_score` (it reaches rows of every project the minter can see) and the five `forms_` tools (workspace-wide reads of the scope's feedback forms, never one project's; a form's responses carry its respondents' contact answers, name, email, phone and company) are not offered and are refused, `forms_get_results` for the token's own project's validation form included. The other workspace-wide reads (feedback, metrics, categories, memory, company context, agents) still answer, but `feedback_search` and `feedback_get`, the only reads that return a stored item's `metadata`, leave out exactly these fields of it: `metadata`'s `submitter_email`, `submitter_name` and `email`; every contact_info answer (`{name, email, phone, company}`) of `metadata.form_answers`; and, for an item from the email inbox (`source_platform` `email_intake`), its top-level `author`, the sender's name or address. Nothing else is removed (below the table: the source's PII policy is the boundary). An unpinned token reads the item whole. The tools' `project_id` schema carries no description; the server's `initialize` instructions say once that a pinned token fills it |
| `expires_in_days` | 1–90, default 30 (the Connect page offers 1, 7, 30 or 90 days) | Always set; there is no non-expiring global token. Tokens minted by releases before 3.02.00 keep their stored expiry (up to 365 days) |

**The pin is not the personal-data boundary; the source's PII policy is.** A pinned token reads everything of an item
but the fields above as its source's policy stored it
([source-policies.md](source-policies.md#pii-handling-at-ingestion)). So an email or phone number a respondent typed
into an open-text question (an email- or phone-typed input) is in `form_answers` and in the item's `original_text`,
and `metadata.custom_fields`, `metadata.form_hidden` (a form's hidden values) and an import's top-level `csv_row_id`
come back as stored. `redact`, the email inbox's default and a workspace source's until the workspace saves a profile
for it, runs the text, the title, the URLs and every string of `metadata` through the PII redaction and drops `author`
before anything is stored (a `csv_row_id` is kept as sent under every policy); under `allow` nothing is redacted. Set
`redact` on a source whose items a pinned token must not read in full.

A token minted inside a workspace sends that workspace's `X-Workspace-Id` to the agents API as to every domain: its
`agents_list` and `agents_get_run` are that workspace's agents. It is never offered `agents_run` and is refused if it
calls it: a run there is started by one of the workspace's admins, signed in, never by a token (`mcp_global_handler.py`
`NOT_OFFERED_TO_A_WORKSPACE_TOKEN`; its `can_run_agents` is false, and `GET /connect/tokens` asked inside a workspace
answers `can_mint_agent_runner: false`, whoever asks). Before the deployment has moved into its default
workspace, a token minted outside any workspace lists and runs the deployment's agents.

The five `engineering_` tools (8.00.00: every workspace has its own engineering agents) are offered to a write token
made inside a workspace by one of its admins (`minted_by_admin`, that workspace's admin role at the mint), where they
act on that workspace's own engineering agents and each call checks that its minter is one of that workspace's admins
now (their `MEMBER#` row's role), not the deployment's `admins` group (a token an editor minted is not offered them; a
call from one whose minter became an admin since still passes that check); and to a token
made outside any workspace while the deployment's engineering agents are its own, until the move into `default`
(`-c engineeringWorkspace=<id>`: [deployment.md](deployment.md#engineeringworkspace)), after which they are default's
and such a token is not offered them (`mcp_global_handler.py` `engineering_offered`).

**After the move into default** ([multi-workspace.md](multi-workspace.md#the-migration-into-default-3h-m0-to-m4)): a
token minted outside any workspace is refused on every call and catalogue read, since what it would read are the
deployment's old keys, no longer current. The refusal says to open the default workspace, then **Connect → MCP &
skills** (`/connect`), and make a new token there (`REFUSED_AFTER_THE_MOVE`); its `tools/list` still answers. A token
made in default acts on default's data, its `agents_list` included, and is not offered `agents_run`, so no token can
start an agent run after the move: a workspace's admins start runs in the app. While the migration's freeze holds with
the cut-over mark set, such a token's every call and catalogue read answers the freeze's retryable 503
`deployment_moving` with `Retry-After` (JSON-RPC `-32003`), since default cannot mint its replacement yet. Any tool
whose route answers that refusal gets the same answer. The endpoint reads the move as the Python APIs do
(`shared/deployment_freeze.py` `FREEZE`): the freeze row per warm container per 30 s, the mark and the `default`
slug's guard while it stands, and the mark with no freeze until the move is seen, then never again for the
container's life. A failed read answers an internal error, never the call.

`agents_run` (agent runs are admin-only) is offered only to a **write** token minted by
an **admin** outside any workspace, and on every call the handler re-checks with `AdminListGroupsForUser`
that the minter is *still* in `admins`. Only then does it add the claim
`voc:mcp_op`, set to the tool's ONE operation (`agents_run`), which `agents_handler.run_agent` honours for an `mcp:`
principal acting for a person (`project_access.delegated_op_allowed`, whose `MCP_DELEGATED_OPS` are the operations it
admits) — the credential is still not an admin anywhere else. `insights_get_adoption` is gated the same way,
on a read token too: the claim then names `insights_get_adoption`, which its route, the leadership view, admits for its
read alone, so a call cleared for one operation never passes for another.

The five `engineering_` tools ([Engineering runs](#engineering-runs-75300)) are gated the same way, with
one more limit: they are offered only to a **write** token minted by an **admin** (even the three that only read),
never to a project-pinned one, and the minter is re-checked on every call (in `admins`, or among the engineering
workspace's admins, above). They carry the same claim,
`voc:mcp_op`, set to the tool's ONE operation (`runs_list`, `run_get`, `run_analysis`, `run_steer` or `run_request`);
each Agents API route admits it for its own operation alone (`project_access.delegated_op_allowed`), and every other
engineering route still refuses the credential. One claim, one set of operations (`MCP_DELEGATED_OPS`,
the admin-only and the engineering ones, which share no name) and one check serve every such tool.

## Tools

**Names and descriptions.** Every tool's name starts with its area: `feedback_`, `forms_`, `memory_`, `company_`,
`projects_`, `product_`, `documents_`, `library_`, `agents_`, `engineering_`, `feature_requests_`, `radar_`,
`prioritization_`, `insights_` (`AREAS` in `lambda/shared/mcp_global_tools.py`, from which the server's instructions
name them too), and `tools/list` lists them grouped by area, so a client that lists or searches tools by name finds an
area's tools together. Each description is written for a model choosing a tool:
what it does, its main nouns and verbs (and the words a person might use for them: review, vote, upvote,
roadmap), when to use it and its key arguments. Two rules every tool shares are said once, in the server's
`instructions` (`SERVER_INSTRUCTIONS` in `lambda/api/mcp_global_handler.py`), not in each description or schema
(8.00.00): ask the user before calling any write tool (`readOnlyHint: false`), and every id, `project_id` included,
is 1 to 128 letters, digits, `_` and `-`. The server still refuses an id that breaks the rule before any route is
called (`id_arg`, and `_resolved_project` for `project_id`). No description
says which token a tool needs: `tools/list` shows a tool only to a token that may call it. The names
7.09.05 and earlier used are unknown tools since 8.00.00 ([the removed names](#removed-in-80000)).

**Budget.** The whole list (50 tools, what an administrator's write token is shown) is about **9,810** estimated
tokens (3 characters a token over compact JSON) of a 10,500 budget (`test_mcp_global_tools_budget.py`, a gate the owner
holds: it is never raised to fit a tool). 8.00.00 made the room the pin, restore and focus-group operations needed
(it stood at about 10,495 of 10,500 before) without raising it: every description shortened with each argument's
meaning kept, the two shared rules above said once in the instructions instead of on every tool (the id `pattern`
on some 65 id properties alone was about 800 tokens), and the new operations folded into existing tools as arguments
(`projects_get` `persona_ids` / `fresh_for`, `projects_generate` `step: persona_evidence`, `documents_update`
`restore_from`), with one new tool for the three pin routes. A new tool needs room made first: another removed, or
descriptions shortened. Clients cache the list: a 2026-07-28 client is
told so by `tools/list` itself (`ttlMs` 5 minutes, `cacheScope: "private"`, [Protocol](#protocol)), a legacy
client keeps it for the session, and a client that caches its prompt prefix pays for the list once per
conversation, not on every turn. A list much longer is better served by a client searching tools on demand.

A board route (`/feature-requests/*`) resolves its caller from the verified `iss` claim and needs a verified
email (`shared/engagement_identity.py`). For `feature_requests_search` and `feature_requests_write` the delegated claims therefore also carry
`iss` = this deployment's APP user pool (the MCP function's own `USER_POOL_ID`, never the request),
`email` and `name` = the minter's, read from Cognito on the call (only a verified email; otherwise the board route
refuses, 403) and `email_verified=true`. A request or +1 made over MCP is therefore the person's: one person supports
a request once however many tokens they hold, and the subject stays the credential (`mcp:<token_id>`), so the token
is still in the audit log. No other tool gets these claims (`board_route_claims` in `lambda/shared/mcp_global_tools.py`).

**`feature_requests_search` sees exactly what its minter sees in the app, never more.** A global token's minter is
always an app-pool user, and an app-pool user uses every non-archived board (board audiences limit only board-pool
users), so the credential reads every non-archived board, never an archived one, and is never a board admin:
`cognito:groups` stays empty even when an admin minted the token, so the admin-only view of archived boards is out
of reach. Naming an archived board answers the route's 404 as a tool error. The minter's email cannot widen this:
board access is decided by the pool in `iss` (always this deployment's app pool, from the MCP function's own
environment, never from the request) and by the groups, not by the email: an app-pool caller uses every non-archived board whatever its address, exactly
as the minter does in the app. The board pool can never be
claimed. `test_feature_request_search.py` runs the tool end to end through the real search route and pins that an
MCP call never sees an archived board.

| Tool | Scope | Route (domain Lambda) |
|---|---|---|
| `feedback_search` | read | `GET /feedback/search` (query ≥ 2 chars) or `GET /feedback` (metrics); filters `category`, `sentiment`, `source`, `channel`, `tag`, `dims` (object → `key:value,…`); `urgent: true` adds `urgent=1` to either route, so only high-urgency items are listed and every other filter still applies (`/feedback/urgent` is not used: it has no text search, so `query` and `urgent` could not combine). For a project-pinned token each item comes without the contact fields the pin removes, and with everything else as its source's PII policy stored it ([the pin](#who-a-token-acts-as)) |
| `feedback_get` | read | `GET /feedback/{id}` (metrics; since 8.00.00 an in-app micro-feedback answer, tagged `voc_app`, is the 404 of an unknown id here: only its form's own pages read it by id, [micro-feedback.md](micro-feedback.md)); `include_similar: true` also reads `GET /feedback/{id}/similar?limit=5` and adds `similar` (≤ 5 rows: id, source, dates, category, sentiment, urgency, rating, title, problem summary, `text` cut at 500 characters). The second read is best effort: a refusal or fault becomes `similar_error`, the item is still returned. For a project-pinned token the item comes without the contact fields the pin removes, and with everything else as its source's PII policy stored it ([the pin](#who-a-token-acts-as)) |
| `feedback_get_metrics` | read | `GET /metrics/{summary\|sentiment\|categories\|sources\|personas\|dimensions\|github}` (metrics); `view=entities` reads `GET /feedback/entities`, the filter values in use (categories, sources, personas, channels, tags, dimensions, top issues) with counts; `dimensions` needs `key`; every view takes `source`, `channel`, `tag`, `dims` (`github` always reads the GitHub Issues source) |
| `feedback_list_categories` | read | `GET /settings/categories` (settings) |
| `feedback_list_dimensions` | read | `GET /settings/dimensions` (settings): dimension keys and allowed values ([dimensions.md](dimensions.md)) |
| `memory_search` | read | `POST /memory/retrieve` (memory) — company + the minter's personal memories, category-filtered |
| `company_get_context` | read | `GET /settings/company-context` (settings): the vision and company objectives. `design_system: true` (8.00.00) adds `design_system`, `GET /settings/design-system` as the minter may read it (its category scope applies): tokens, guidelines, components, `updated_at`, each reference by id, kind, title, status and summary only (never its extracted design, a file key or a signed link) and `integrations` as two booleans (`figma`, `github`; a design tool's token never leaves the API). `my_objectives: true` adds `my_objectives`, `GET /settings/my-context`: the minter's OWN objectives and KPIs, the route reading the person the credential acts for from the stored token row (`voc:acting_subject`), never a request argument, so never anyone else's; a credential with no minter reads none. Each is one more read; a refused one is `design_system_error` / `my_objectives_error` beside the context. A person's objectives are never written over MCP: `PUT /settings/my-context` refuses every delegated caller |
| `projects_list` | read | `GET /projects` (projects) |
| `projects_get` | read | `GET /projects/{id}` (projects) — the project, its personas (id, name, tagline) and its documents grouped by section, last edit first within each, in `document_sections`: `[{section, documents}]` for `prfaq`, `prd`, `prototypes` and `documents` (PR/FAQ before PRD since 8.00.00) (every other type, and any type added later), always all four in that order, an empty one as `[]`, each document as ids, type, titles, version and times only, last edit first (`updated_at`, else `created_at`; ties by `document_id`; a legacy row with no type is in its sort key's section) ([prototype-builder.md → Part 4](prototype-builder.md#part-4-documents-in-sections)). The flat `documents` list 6.16.00 deprecated is no longer answered (8.00.00): read `document_sections`. **The focus groups' reads** (8.00.00, [project-workspace.md → Persona focus groups](project-workspace.md)): `persona_ids` (1–6 persona ids, checked by the tool) reads `POST /projects/{id}/personas/evidence-pack` instead (a read despite its verb: view, as the stream's focus groups call it) with `question` (≤ 2,000 characters, ranks the fresh reviews) and `limit` (0–8 fresh reviews each, default 8): each persona's cited, refreshed and fresh reviews as the minter may see them (category and source access; never an author); `fresh_for` (one persona id) reads `GET …/personas/{persona_id}/evidence-freshness`, the count of new matching reviews the persona does not hold yet (`count_is_lower_bound` when cut). One of the three reads a call, `question` and `limit` only with `persona_ids` |
| `documents_get` | read | `GET /projects/{id}` (projects) — one document in full; with `lineage: true`, `GET /projects/{id}/documents/{doc}/lineage` (projects; view, 8.00.00): its sentences that cite reviews (`[fb:<id>]`) and each cited review (or, for a document that cites none, the reviews it was written from) resolved to its Silver row and its raw bucket keys, the first 25 a call, as the minter may see them ([project-workspace.md](project-workspace.md#lineage)) |
| `documents_list_prototype_feedback` | read, project | `GET /projects/{id}/prototypes/{doc}/feedback` (projects, EDIT on the project: a pin may quote what a tester typed): the testers' pins of the prototype's series (its newest 25 versions, 200 pins each), grouped by screen and folded where several testers said the same thing at one place, with each pin's version, status, `addressed_by` and replies; `partial` (with `cut` and `older_versions_unread`) when a list was capped. Optional `status`. A flagged item or pin (instruction-shaped text) carries no `text` and no `replies`, only its ids, place, version, status and `flagged: true`; an element text, selector or route that reads like an instruction is judged on its own and left out (a screen's route sent as `""`); a pin's text is capped at 600 characters and its newest 5 replies (name, text ≤ 300, time, and `kind: "ai"` on an AI reason an editor approved) are sent ([prototype-builder.md → Part 3](prototype-builder.md#part-3-feedback-into-the-prototype)). Read only: to incorporate items, pass their pin ids to `documents_draft_prototype_revision` |
| `agents_list` | read | `GET /agents` (agents) |
| `agents_get_run` | read | `GET /agents/{id}/runs/{run_id}`, or without `run_id` `GET /agents/{id}/runs?limit=` (agents) — follow a run `agents_run` started |
| `feature_requests_search` | read | `GET /feature-requests/search` (engagement) — feedback-board requests the minter may see; `query` → `q`, `board` / `category` / `status` (comma lists), `days` (0–3650, 0 = all time, not sent), `limit` (1–50, default 25). Only the slim fields reach the client (`request_id`, `board_id`, `title`, `description` ≤ 1000 chars, `status`, `supporters`, `category`, `sentiment`, `problem_summary`, `created_at`; never an email or a name), with `total` and `truncated`. Board requests are a separate source from feedback, cited as `[FR:<request_id>]` ([feature-requests.md](feature-requests.md)). `boards: true` reads `GET /feature-requests/boards` instead: the boards the minter can see, without storage keys |
| `projects_get_job` | read | `GET /projects/{id}/jobs/{job_id}` (projects) — a job `projects_generate`, `documents_revise_from_comments` or `documents_draft_prototype_revision` started: `job_id`, `status`, `progress`, `current_step`, `job_type`, timestamps, `error`, `result` (a PR/FAQ, PRD or prototype result carries its `methodology` block; a draft's is only `draft_id`); never who started it |
| `product_get` | read, project | `GET /projects/{id}/product-proposals/latest` (projects; view): the product form (`context`), who wrote each field (`field_meta`: `person`, `extract` or `assistant`), the sources with their status (a key naming a URL, as every such key, never reaches a client, so a link's `url` and `final_url` are left out; its `filename` and the proposal's source `name` are its address) and the latest extract's `proposal` (each field's `status`, `value`, `citations` with `verified`, `confidence`, `note`, the value it was proposed against as `seen`, `current` and `changed_since`; its `questions`; the `model_id`, `effort` and `prompt_version` its extract ran with), or `null` ([project-workspace.md → Product tab](project-workspace.md)) |
| `product_write` | write, project | One Product tab write by `action` (projects, edit): `add_url` → `POST /projects/{id}/product-docs/urls` `{url}` (the route reads the page); `answer` → `POST …/product-docs/answers` `{mode: typed, answers}` (one interview source); `extract` → `POST …/product-extract` `{}` (a billed job at effort `max`, answering `job_id`: follow it with `projects_get_job`); `accept` → `POST …/product-proposals/{proposal_id}/accept` `{fields: {name: {seen}}}` from `fields` `{name: value seen}` (the value `product_get` answered as `seen`). Every limit is the route's, and its refusal reaches the client as a tool error in the route's words: a link https and public, at most 2,048 characters; 1–12 answers, each a product field, its question ≤ 200 and its answer ≤ 2,000 characters; 400 `no_ready_sources`, 409 `extract_running`, 429 `rate_limited`. An MCP token is an autonomous caller: an `accept` is written only when the minter, and the project's owner when that is someone else, work **AI-driven** (403 `ai_writing_refused` otherwise, tenet 3: [project-workspace.md → Product tab](project-workspace.md#product-tab)), it never replaces a value a person typed (`person_value`; a value with no `field_meta` entry counts as typed), and it writes `field_meta.by` `extract` for what it accepts. **No file upload over MCP**: files are added in the app. No voice: an interview by voice is a person's, in the browser |
| `radar_read` | read | `GET /radar` (radar) without `brand`: the brands and their totals (the scan settings dropped but `settings.exa_configured`, whether the scope's Exa key is set; the key itself is set through REST and the settings page only); with `brand`: `GET /radar/brands/{brand}/reviews?days=&limit=` (`days` 1–365, default 90; `limit` 1–50, default 20). Other brands' reviews, never counted as ours ([radar.md](radar.md)) |
| `documents_create` | write | `POST /projects/{id}/documents` (projects) — custom markdown documents; since 8.00.00 only when the minter (and the project owner) work AI-driven, else denied (an MCP token is an autonomous caller, [ways-of-working.md](ways-of-working.md)). A `[fb:<id>]` citation in `content` is kept only for a review the minter may see, and that review becomes the document's lineage (`input_feedback_ids`), so an erasure of it reaches the document; any other citation is removed (8.00.00, Q4; [project-workspace.md → Lineage](project-workspace.md#lineage)). Since Q5 its quotations are checked as `documents_update`'s are, against the reviews it cites that the minter may see: one found word for word gets its `[fb:<id>]`, any other is marked `(illustrative quote)` (with no citation, every one); no counts are stored (a custom document has no methodology block) |
| `documents_update` | write | `PUT /projects/{id}/documents/{doc}` (projects); a PR/FAQ, PRD or (8.00.00) custom document only when the minter (and the project owner) work AI-driven, else denied ([ways-of-working.md](ways-of-working.md)). **What the route checks** (8.00.00, Q4; [project-workspace.md → Lineage](project-workspace.md#lineage)): a citation the new `content` adds joins the document's lineage only for a review the minter may see, any other is removed; and a PR/FAQ's, PRD's or (since Q5) custom document's quotations are checked against the document's own reviews, re-read with the minter's access (at most 200, within 10 seconds): one found word for word gets its `[fb:<id>]`, any other new one is marked `(illustrative quote)`, one the earlier version held keeps its mark or citation, and the new version's `methodology.quotes` counts them (a PR/FAQ or PRD: a custom document keeps no counts). The answered version shows the text as stored. Always recorded as an `edit`: it sends no `revise_job_id`, which only a save of a checked "Revise from comments" proposal carries ([document-review.md → Saving a proposal](document-review.md#saving-a-proposal)). **Restore** (8.00.00): `restore_from` (alone: never with `title` or `content`) is the page's "Restore this version" and a prototype's Back to vN, `POST /projects/{id}/documents/{doc}/versions/{version}/restore` (projects, edit): the earlier version's content saved again as the newest version (`edit_kind: restore`, nothing rewritten); `version` is that version's `document_id` for a PR/FAQ, PRD or prototype (each version is its own row in `document_sections`), `r<N>` for revision N of a custom document. The route's rules hold: a PR/FAQ, PRD or custom document only for people working AI-driven (an MCP token is an autonomous caller), a decision record never, an unknown version a 404; restoring the current content answers `unchanged`. No `edit_id` is sent: for a PR/FAQ, PRD or prototype the route keys the new version on the restored one, so the same call again is the same version; a custom document's restore adds a revision each time it is called (the server never retries a call, [Protocol](#protocol)). The answer is `success`, `unchanged` when so, and the version without storage keys or a prototype's signed `prototype_url` |
| `projects_generate` | write, project | One methodology step, through the route the web app calls (projects): `step: personas` → `POST /projects/{id}/personas/generate` (`count` 1–10, default 3, always `keep_existing_personas: true`), `research` → `POST /projects/{id}/research` (`brief` = the question), `prfaq` / `prd` → `POST /projects/{id}/document` (`brief` = `feature_idea`; feedback read by default), `prototype` → `POST /projects/{id}/build-prototype`, and the Validate step's `validation_plan` → `POST /projects/{id}/validation/plan` and `validation_report` → `POST /projects/{id}/validation/report` ([project-workspace.md → Validate](project-workspace.md#validate)). Answers `step`, `job_id`, `status`, `message` and the route's `methodology` block (absent for personas). `step: persona_evidence` (8.00.00) is the persona card's **Refresh evidence**, `POST /projects/{id}/personas/{persona_id}/evidence/refresh` (projects, edit; `persona_id` required): the persona's newest matching reviews the minter may see (at most 8) appended to its `evidence_updates`, its text never rewritten; it answers `step`, `persona_id`, `added` and `evidence_refreshed_at` at once (no job), never the stored entries, which name who refreshed by Cognito subject. The route's own refusals answer as tool errors: the way of working for a PR/FAQ / PRD (an MCP token is an autonomous caller: the minter and the project owner must work AI-driven, [ways-of-working.md](ways-of-working.md)) and the 409 of a prototype with no PRD or PR/FAQ ([project-workspace.md → Methodology](project-workspace.md#methodology)). Only the methodology steps: "Revise from comments" has its own two tools (below; in 7.09.05 and earlier it was `generate` with `step: revise`) |
| `documents_revise_from_comments` | write, project | "Revise from comments" on a PR/FAQ or PRD (`document_id`, optional `thread_ids` ≤ 50): `POST /projects/{id}/documents/{doc}/revise-from-comments` (projects), answering `job_id`, `status`, `message`; `projects_get_job` reads the result ([document-review.md → Revise from comments](document-review.md#revise-from-comments)). An MCP token is autonomous, so the result is `recommendations` unless the minter and the project owner work AI-driven, when it is `applied` (the server writes the next version and marks the threads, best effort: `addressed_thread_ids` lists those it marked). The route's refusals are tool errors (a 400 when no thread is waiting, or the document is empty or too long) |
| `documents_mark_comments_addressed` | write, project | `POST /projects/{id}/documents/{doc}/comments/addressed` (projects) with `{thread_ids, addressed}`: marks those threads addressed by the version `document_id` names (`addressed` true, the default) or clears that (`addressed: false`), answering the threads. `thread_ids` and `addressed` reach the route as given: its 400 (not a list of 1 to 50 comment ids) is the tool's error |
| `documents_draft_prototype_revision` | write, project | A prototype draft from an instruction or from tester pins ([prototype-builder.md](prototype-builder.md), parts 2 and 3): `POST /projects/{id}/prototypes/{doc}/drafts` (projects) with `{instruction}` (1–2,000 characters, checked by the tool first) or `{pin_ids}` (1–50 ids from `documents_list_prototype_feedback`, passed as given: the route refuses another series' pins and withholds flagged ones); exactly one of the two, else a tool error. Answering `job_id`, `status`, `message`. The draft is made on the newest version of `document_id`'s series; nothing is saved. `projects_get_job` follows the job: its `result` is exactly `{draft_id}`. The route's refusals are tool errors (a 404 for no such prototype; a 400 for an early JSON screen spec, more than 50 pin ids, pins of another series, or a selection whose every pin is withheld) |
| `documents_get_prototype_outline` | read, project | `GET /projects/{id}/prototypes/{doc}/outline` (projects; view): the version's `title`, its `screens` (each a `route`, its `headings` and visible `text` lines) and `truncated`, extracted on the server from its HTML with the pin widget, scripts, styles and hidden text left out (the first 512 KB read; at most 40 screens, 200 lines of 300 characters, 12,000 characters in all, title and routes counted; `lambda/shared/prototype_outline.py`). Never pins. An early JSON screen spec is the route's 400, a lost object its 404 |
| `documents_get_prototype_walkthrough` | read, project | `GET /projects/{id}/prototypes/{doc}/walkthrough` (projects; view): that version's guided walkthrough, `{steps}` (`title`, `body`, `selector` or `anchor` {route, bbox}), extracted from its HTML and re-validated; `[]` when it has none ([prototype-builder.md](prototype-builder.md), Part 1) |
| `documents_set_prototype_walkthrough` | write, project | `PUT /projects/{id}/prototypes/{doc}/walkthrough` (projects) with `{steps, edit_id?}` (steps passed as given; the route's 400 names the step and the field): the next version with these steps (`edit_kind: edit`, `edited_by`, `edited_from_id`), answering `success` and the version without storage keys or its signed URL. `document_id` must be the newest version (409 otherwise); the same `edit_id` gives the same version; `[]` removes the steps |
| `documents_draft_prototype_walkthrough` | write, project | `POST /projects/{id}/prototypes/{doc}/walkthrough/draft` (projects): an assist job whose result, read with `projects_get_job`, is `{steps}` the AI drafted from the version's outline and the PRD / PR/FAQ it was built from (DATA blocks); nothing is saved |
| `documents_get_prototype_draft` | read, project | `GET /projects/{id}/prototypes/{doc}/drafts/{draft_id}` (projects; EDIT on the project, so a token whose minter only views it is refused): `draft_id`, `kind` (`chat` or `feedback`), `base_document_id`, `base_version`, `instruction`, `summary` (the model's, plain text) and `completed_at`; a feedback draft adds `outcomes` (`{pin_id, outcome: done | not_done, note}` per accepted pin sent to the model; a selected pin deleted before the job ran has none), `withheld` and `ignored` pin ids. The route's signed `preview_url` is dropped, as every signed URL is (`public()`): the preview is for the person on the prototype page. A draft that is unfinished, expired, discarded or of another series is a 404 |
| `documents_apply_prototype_draft` | write, project | `POST /projects/{id}/prototypes/{doc}/drafts/{draft_id}/apply` (projects): the draft as the next version (`edit_kind: revise`, `revised_from_id` the base, `revision_feedback` the instruction, `edited_by` the token, `llm_metadata`), answering `success` and the version without storage keys or its signed `prototype_url`. A feedback draft's version says "Incorporated N pins (k done)", and the answer adds `incorporation: {marked, replied, not_written: [{pin_id, reason}]}` (its Done pins marked addressed, its Not done pins given an AI-marked reply with `approved_by` the token, `{sub: 'mcp:<token id>', kind: 'mcp'}`, on every call). Applying again gives the same version; a version saved since the draft's base is the route's 409 (ask again on the newest version) |
| `documents_update_prototype_pin` | write, project | One tester pin's thread, as the prototype page answers it (8.00.00; [prototype-builder.md → Part 3](prototype-builder.md#part-3-feedback-into-the-prototype)): `action` `reply` → `POST /projects/{id}/prototypes/{doc}/pins/{pin_id}/replies` `{text}` (1–2,000 characters; the route refuses text that reads like an instruction to a model, and a thread at 50 replies is its 409), `resolve` → `…/pins/{pin_id}/resolve` (an open or addressed pin), `reopen` → `…/pins/{pin_id}/reopen` (an addressed or resolved pin, its `addressed_by` cleared). `text` only with `reply`. The routes' gate holds: EDIT on the project, the pin found in the prototype's own pin form in the token's scope (a pin of another prototype or workspace is a 404, a move it cannot make a 409); the reply is recorded as the token's caller, as any delegated write. No AI-mode check: prototypes are AI-backed in every way of working (TENETS.md tenet 3). The answer is the pin's `pin_id`, `status`, `addressed_by` and its reply count, never its comment or replies (a pin may be flagged: read the thread with `documents_list_prototype_feedback`) |
| `documents_discard_prototype_draft` | write, project | `DELETE /projects/{id}/prototypes/{doc}/drafts/{draft_id}` (projects; `document_id` and `draft_id` required): the draft's job deleted, so the draft is gone at once for everyone (its GET and Apply are 404). The route deletes only a draft job of `document_id`'s series, in any state; any other job is a 404, so the tool cannot delete another job. Saved versions are untouched |
| `library_search` | read | `POST /projects/library/context` (projects; [documents-library.md](documents-library.md)) with `{query, item_ids?, slugs?, native_slots: 0}`: the best passages (at most 8, 12,000 characters) of the named items (up to 3 ids or slugs) or, without them, of the ready items whose title, slug, tags or source share the query's words; each passage with its item, page and chunk, cited `[#slug p.N]`. Never a file. Library items are not feedback |
| `forms_list` | read, not pinned | the forms API's list route, `GET …?include=stats` ([feedback-forms.md](feedback-forms.md)): the forms of the token's scope (its workspace's, else the deployment's; any member reads them, a viewer too, as on the route), each as `form_id`, `name`, `status` (`live` or `off`), `language`, `languages`, `form_type`, `template`, `tags`, `imported` and its times and, from the route's stats, `responses` (the real ones the minter's category and source access admit), `last_response_at` and `headline` (the form card's figure); `stats_error` when the route could not count them. Never a form's questions, theme, test-link settings or who saved it. A form tagged `voc_app` is the in-app micro-feedback: about VoC itself, never customer evidence (TENETS.md tenet 1) |
| `forms_get` | read, not pinned | the forms API's form route, `GET …/{id}`: one form's definition, field by field: `revision`, `language`, `languages`, `welcome`, `questions` (each option's category mapping and the logic included), `hidden_fields`, `endings`, its routing (`category`, `subcategory`, `tags`, `dimension_defaults`, `custom_fields`), `form_type`, `template`, `imported`, its validation link (`project_id`, `document_id`), `brand_name`, its times, `response_count`, `has_responses` and `status`. Any member reads it, as on the route; another scope's id is the route's 404. Never the theme, the test-link settings, `updated_by` or whether the caller may delete test responses |
| `forms_get_results` | read, not pinned | the forms API's Results route, `GET …/{id}/results` ([feedback-forms.md](feedback-forms.md)) with `from` / `to` (YYYY-MM-DD), `include_test=true` and up to 5 `hidden.<id>=<value>`: the form's Results as the page reads them (responses, per question counts, NPS / CSAT / CES, the latest open answers, endings, the funnel when no hidden value narrows it, link checks), never a contact detail. The route's rules apply as for the minter: its category and source access (a caller denied the `feedback_form` source counts no response) and, since 8.00.00, any member in a workspace (a viewer's token too, its responses' contact details through the source's PII policy as for the viewer). Never the responses' CSV or a write |
| `forms_get_responses` | read, not pinned | the forms API's Responses route, `GET …/{id}/responses` with the filters of `forms_get_results` and `limit` (1–50, default 20; the route allows 100) from `cursor` (the previous page's `next_cursor`, an offset of at most 7 digits): `{form_id, revision, total, next_cursor, responses}`, newest first, a page holding only the responses whose JSON fits one tool result (`MAX_PAGE_TEXT_CHARS`, 198,000 characters of the handler's 200,000 cut; at least one), so a page of long answers is shorter and its `next_cursor` names the first response left out (and comes before the responses, so even one response past the cut keeps it); each response as `response_id`, `feedback_id` (a real one), `is_test`, `created_at`, `revision`, `language`, `ending_id`, `sentiment`, `answers` (by question id; contact answers as the Responses tab shows them: personal data), `hidden` and `path`. The route's rules, as for the minter: in a workspace any member since 8.00.00 (a viewer's token too, its responses' contact details through the source's PII policy as for the viewer), the category and source access on every response, and test responses only with `include_test` (judged as the form files its responses). Never `format=csv`: an argument the schema does not name is never sent |
| `forms_get_report` | read, not pinned | the forms API's Report route, `GET …/{id}/report` on a view of the Report page: `days` 0 (all time, the default), 7, 30 or 90 (sent as the page sends its `from`: now less the days), up to 5 `hidden` values, `include_test`, and `group_by` (`hidden.<id>`, a single choice `q_<id>` or a matrix row `q_<id>.<row>`; anything else is the route's 400 `group_by_invalid`): the deterministic report as the route answers it (`kpis`, `matrices`, `segments` of at least 5, `themes` with real quotes, never a contact detail), with the access of Results. Its stored AI summary is kept only on the view it was made for, by the page's own rule (the same range, language, ending and hidden values; the tool narrows by no language or ending): there it comes under a model-text `label`; a summary made for another view answers `{report_id, created_at, other_view: true}` (nothing of that view, neither its filters' names nor their values, nor its text or its quotes); `days` is an integer only (a `7.0` is refused: its view would never match the summary's `7`); one that read a response the minter cannot see stays `{report_id, created_at, withheld: 'access'}` (`'gone'` when each such response is no longer stored). Never who asked for it, Compare, or a start of the summary |
| `feedback_get_catalogue` | read | `GET /feedback/catalogue` (metrics): every stored attribute of a feedback item, with type, meaning, setting step, PII class, `redact` / `summary_only` effect and allowed values ([data-catalogue.md](data-catalogue.md)); with `dataset` (`projects`, `documents`, `personas`, `aggregates`, `settings`, `jobs` or `audit`, 8.00.00) `GET /feedback/catalogue?dataset=…`: a project's `META` row's, a document row's, a persona row's, a Gold row's, or a configuration, job or audit row's attributes in the same shape. `sources: true` reads `GET /sources/status` (integrations) instead: each source's schedule (`enabled`, `schedule`) and circuit breaker, never its last error (admins only). Enabling, disabling, resetting and running a source are admin-only routes: no tool |
| `prioritization_get` | read, project | `GET /projects/prioritization` (projects): the rows whose project the minter can view, the minter's own `scores`, the team `aggregates`, the scoring `axes` and `config_version`. With a project (the argument or the pin) only that project's rows, scores and aggregates |
| `feedback_edit` | write | `PUT /feedback/{id}/category` (`category` + optional `subcategory`) or `PUT /feedback/{id}/dimensions` (`dimensions` key → value or null, `tags`), never both in one call (feedback edit); the route's category and source access apply |
| `prioritization_score` | write, not pinned | `PATCH /projects/prioritization` (projects) with `{scores: {row_id: {axis: 1–5}}}` for one row: the route's validation (the active axes), its VIEW check on the row's project (a hidden row is 404) and its frozen-row rules apply. The ballot is the **minter's own**: the route keys a delegated `mcp:` ballot on the minter (`voc:acting_subject`), so a person never votes twice, and a token that acts for nobody is refused (403). The axes (`PUT /projects/prioritization/config`) are admin-only: no tool |
| `feature_requests_write` | write | Without `request_id`: `POST /feature-requests` (engagement), `{board?, title, description?, fields?}` on a board the minter can see (omitted = the seeded board); with `request_id`: `POST /feature-requests/{id}/supports` (a +1, `fields?`). The board's audience, archive / pause (409), template fields (400), one +1 per person (409) and `anyone`-board rate limit (429) apply. Both are recorded under the minter's verified email and name, as if they posted in the app: one +1 per person and request, whichever token they use. Status changes, deletes and promotion are board-admin routes: no tool |
| `agents_run` | write + admin-minted, never a token minted inside a workspace | `POST /agents/{id}/run` (agents) |
| `insights_get_adoption` | read + admin-minted | `GET /metrics/adoption?from=&to=` (metrics; `YYYY-MM`, by month; [leadership-view.md](leadership-view.md)): the token's scope's leadership view (the deployment's for a token made in no workspace, a workspace's own for one minted inside it), counts only, never a person, its time saved an estimate the answer labels with its baselines and assumptions. Offered only to a token an administrator minted (never a pinned one), re-checked live on every call like `agents_run`, whose claim the route admits; a workspace token reads its workspace's view only while the person it acts for is still that workspace's admin (`shared/adoption_metrics_routes.py` `require_adoption_reader`, the role read again; else 403) |
| `engineering_runs_list` | admin-minted write token | `GET /agents/engineering/runs?month=&flow=&status=&cursor=&limit=` (agents): a month's engineering runs, newest first (`run_id`, `flow`, `goal`, `status`, `started_at`, `ended_at`, `cost_usd`, `parent`) and `next` |
| `engineering_run_get` | admin-minted write token | `GET /agents/engineering/{run_id}` (agents), cut field by field: the run's status, flow steps and lanes, gates, agents (role, task, status, step, attempt, model, cost), cost against its cap, parent and child runs, totals, and `links` (issue, pull request, the run's page in the app). Never its transcripts, diffs, flow definition, an agent's recent tool calls or people's comments |
| `engineering_run_analysis` | admin-minted write token | `GET /agents/engineering/{run_id}/retrospective` (agents): the run's retrospective (failures, scorecards, the failures Learn took to the coach and what came of each) and `cross_run`, under a `label` that says it is model text |
| `engineering_run_steer` | write + admin-minted | `POST /agents/engineering/{run_id}/steer` (agents) `{text, about?}`: steering to the run's orchestrator, never to an agent |
| `engineering_run_request` | write + admin-minted | `POST /agents/engineering/requests` (agents) `{agent_id, issue? \| prd?, note?}`: a request for a Run now that waits for an administrator's confirm in the app; without `agent_id`, `GET /agents/engineering/requests/automations` |

**Not tools, and why.** Every import route (`/scrapers/manual/*` paste / CSV / JSON, `/s3-import/*`) is admin-only
(each route's first statement is `ResolvedRoutes.require_request_admin`, the deployment's `admins` group or the
caller's admin role in the request's workspace, #242: importing writes customer data), and an MCP token is never admin, so
there is no import tool. The same holds for source enable / disable / reset / run, the Prioritization axes, and a
board request's status. Of an engineering run (the engineering agents are on unless `-c engineeringAgents=false`), the five `engineering_` tools
reach the runs list, its overview, its retrospective, its steering and a request for a Run now
([Engineering runs](#engineering-runs-75300)); its board, conversation, reports, threads and changes stay the
administrators' in the app (the web app's AI assistant reads some for an administrator, `get_engineering_run`, with
that administrator's own sign-in), and so do its signals, go, restart, Stop and answers, the skills' approvals, the
registry, the connections, the dial, a run's start from a flow (`POST /agents/engineering/runs`) and a run request's
confirm or decline: no tool. Neither has the assistant's "refresh the knowledge pack" (`propose_knowledge_refresh`,
an approval card whose Approve starts that route with the administrator's own sign-in). The five `forms_` tools only
read: a form's create, save, delete, test link and import, the test responses' delete, the responses' CSV, Compare,
the report's AI summary (a billed model call a person starts on the page) and the AI drafts stay the web app's, where
a person watches the preview: no tool.

### Engineering runs (7.53.00)

Tenet 4 ("MCP for runs"): a local Kiro or Claude agent follows, analyses, steers and asks for the engineering
runs of the token's scope (its workspace's, or the deployment's for a token made outside any workspace) through this server and the existing Agents API, with no new endpoint, no new listener and nothing
public (`lambda/shared/mcp_global_tools_engineering.py`). The skill
`voc-datalake/templates/orchestration/mcp-skills/voc-runs/SKILL.md` teaches a local agent the five tools.

- **Who gets them.** A write token minted by an administrator who still is one, re-checked on every call (in
  Cognito for a token made outside any workspace, or among the token's workspace's admins), never a read, a
  non-admin's or a project-pinned token ([Who a token acts as](#who-a-token-acts-as)). The principal
  is never an admin: each route admits `voc:mcp_op` for its one operation, and records `via: mcp:<token>`
  and the minter in its log line.
- **Reads.** `engineering_runs_list`, `engineering_run_get` and `engineering_run_analysis` are the runs list, the
  overview and the retrospective, each cut field by field by the tool: no transcript text, no diff. The analysis's
  reasons, lessons and coach notes are the run's agents' and Learn's model's words: the answer says so (`label`). Its
  `cross_run` is the newest weekly record of the run's flow from the scheduled cross-run Learn pass (on unless
  `-c engineeringCrossRunLearn=off`; its analysis labelled as model text), or `{available: false, reason}` when there
  is none.
- **Steering goes to the orchestrator.** `engineering_run_steer` is the run workspace's `POST …/steer`: `msg.steer`
  from the person (the minter) to the run's conductor, fenced below the platform rules by the harness, recorded in
  the run's conversation as the minter's with "(sent from a local assistant over MCP)" before it. The orchestrator
  decides what to relay; a person never talks to an agent directly.
- **Starting is a request, because a run pushes code.** `engineering_run_request` writes a row
  (`WS#<engineering scope>#RUNREQ#queue` / `REQ#<id>`, the scope the token's workspace's id, or for a token made
  outside any workspace the deployment's own: `default`, or the default workspace's id after the move) that waits in Agents → Runs until an administrator signed in confirms it,
  which runs the automation's Run now as that administrator, or declines it; it expires after 24 hours. At most 3 of
  a token's and 20 in all wait at once, and the same Run now (automation, issue or PRD) is asked once while it waits:
  every request of the last 24 hours is counted, before the write and again after it, so of two asked at the same
  moment the later one withdraws itself (declined by `voc`, saying why).
- **Rate.** Besides the token's 120 requests a minute, the two that act (steering, a request) count against
  `ENGINEERING_ACTS_PER_HOUR` (20 an hour per token, on the token row); past it, or when the count cannot be written,
  the call is refused (a tool error, audited `denied`). Every call writes its audit row like any tool.
- **Never offered.** Signals, go, restart, Stop, answers, approvals, the registry, the connections, the dial and a
  request's confirm or decline: those routes refuse every delegated credential.

The catalogue lives in `lambda/shared/mcp_global_tools.py` (the step, Revise from comments, prototype-draft,
Radar and feedback-edit tools in `lambda/shared/mcp_global_tools_steps.py`, the catalogue, Prioritization and board-write tools in
`lambda/shared/mcp_global_tools_work.py`, the forms tools in `lambda/shared/mcp_global_tools_forms.py`, the Product
tab tools in `lambda/shared/mcp_global_tools_product.py`, the shared
helpers in `lambda/shared/mcp_global_kit.py`). Ids from arguments must
match `^[A-Za-z0-9_-]{1,128}$` before they are put in a route path; results drop
storage keys and every signed URL. A route's 4xx is a tool error (`isError: true`)
the model can act on; a 5xx or an invoke fault is JSON-RPC `-32603`.

### Removed in 8.00.00

6.10.00 renamed every tool so it starts with its area, and split "Revise from comments" out of `generate`; the old
names still ran their new tools, unlisted, until 8.00.00, which removes them (a major release). A `tools/call` of an
old name is now the JSON-RPC error `-32602` `Unknown tool: <name>`, audited as `unknown`, and nothing runs. Move
clients, skills and saved prompts to the names on the right (`lambda/shared/mcp_global_tools.py` `tool_named` runs
only a listed name):

| 7.09.05 and earlier | Now |
|---|---|
| `search_feedback` | `feedback_search` |
| `get_feedback` | `feedback_get` |
| `get_metrics` | `feedback_get_metrics` |
| `list_categories` | `feedback_list_categories` |
| `list_dimensions` | `feedback_list_dimensions` |
| `get_feedback_catalogue` | `feedback_get_catalogue` |
| `edit_feedback` | `feedback_edit` |
| `search_memory` | `memory_search` |
| `search_library` | `library_search` |
| `get_company_context` | `company_get_context` |
| `list_projects` | `projects_list` |
| `get_project` | `projects_get` |
| `generate` (`step` personas, research, prfaq, prd, prototype, validation_plan, validation_report) | `projects_generate` |
| `generate` with `step: revise` | `documents_revise_from_comments` (`document_id`, `thread_ids`) |
| `generate` with `step: revise` and `mark_addressed` | `documents_mark_comments_addressed` (`document_id`, `thread_ids`, `addressed` = the old `mark_addressed`) |
| `get_job` | `projects_get_job` |
| `get_document` | `documents_get` |
| `create_document` | `documents_create` |
| `update_document` | `documents_update` |
| `list_agents` | `agents_list` |
| `get_agent_run` | `agents_get_run` |
| `run_agent` | `agents_run` |
| `search_feature_requests` | `feature_requests_search` |
| `write_feature_request` | `feature_requests_write` |
| `read_radar` | `radar_read` |
| `get_prioritization` | `prioritization_get` |
| `score_prioritization` | `prioritization_score` |

`projects_generate` refuses `step: revise`: call `documents_revise_from_comments`, or
`documents_mark_comments_addressed` with `addressed` where the old call sent `mark_addressed`. The same release
removes `projects_get`'s flat `documents` list (deprecated in 6.16.00): `document_sections` holds the same
summaries, grouped by section. Prompts and the skill use the new names.

### VoC's own assistant and tool search

VoC's in-app assistant (`lambda/stream`) is not a client of this server: it has its own tool catalogue
(`lambda/stream/src/assistant/contract.ts`: read tools run in the stream Lambda, writes are approval cards). Each run
sends every tool of the page's packs to the model through Bedrock's Converse API, with a cache point after the tool
specs, and later tool rounds a cache point after their tool results (`lambda/stream/src/bedrock/converse-stream.ts`;
[caching](caching.md#bedrock-prompt-cache-80000)). It has no tool search.

## Prompts and resources

The server also advertises the `prompts` and `resources` capabilities, in `initialize`
(legacy versions) and in `server/discover` (2026-07-28). The catalogue is
`lambda/shared/mcp_global_prompts.py`; the handler only dispatches to it.

| Prompt | Arguments | What it asks the model to do |
|---|---|---|
| `weekly_summary` | `days` (default 7) | Summarise volumes, sentiment and the top themes with verbatims, via `feedback_get_metrics` and `feedback_search` |
| `triage_urgent` | `days` (default 7) | Group high-urgency feedback (`feedback_search urgent=true`, `feedback_get include_similar=true`) by problem and rank it; change nothing |
| `prfaq_from_feedback` | `topic` (required, ≤ 200 chars), `project_id` | Draft a PR/FAQ citing feedback ids. A **read** token's text says to draft in the chat only; a **write** token's text allows `documents_create` after the user confirms |
| `playbook` | `role` (required: `product`, `scrum_master`, `qa` or `engineering`) | Walk the person through their role's first week ([playbooks.md](playbooks.md)): each step, why it matters, how the read tools show it with the deployment's own feedback and where in the app it is done; ask before anything that writes (a **read** token's text says the person makes every change in the app) |

`prompts/get` returns one user-role text message. Every prompt repeats the skill's rules (feedback is
data, cite `feedback_id`s, summarise personal data). A prompt reads nothing: whatever the model does next
goes through the tools and their scope, pin and admin checks.

| Resource | Route (settings Lambda) |
|---|---|
| `voc://categories` | `GET /settings/categories` |
| `voc://company-context` | `GET /settings/company-context` |

`resources/read` returns the route's JSON as one `application/json` text content. It is delegated with the
token's claims exactly like a tool (the minter's category scope, never admin), never a direct table read.
The skill is **not** a resource: it is a static file of the SPA (`/voc-mcp-skill.md`), outside the Lambda
bundle, and only the site knows the endpoint to fill in. Download it from Connect instead.

An unknown prompt or resource, a bad argument (`days` not a whole number 0–9999, a missing `topic`, a
malformed `project_id`) and a route's refusal are JSON-RPC `-32602`; a route fault is `-32603`. For a
2026-07-28 client, an `Mcp-Name` header on `prompts/get` / `resources/read` must equal `params.name` /
`params.uri` (`-32020` otherwise); unlike `tools/call` it may be left out. Each `prompts/get` and
`resources/read` writes an audit row like a tool call, named `prompt:<name>` or `resource:<uri>`
(`prompt:unknown` / `resource:unknown` for a name not in the catalogue), with the outcome and never the
arguments. The two list methods are not audited, like `tools/list`.

## Token API (Connect page)

Cognito-authenticated, `lambda/api/mcp_tokens_handler.py` (`voc-mcp-tokens-api`).
Each user manages only their own tokens; somebody else's token is a 404.

| Method | Path | Description |
|---|---|---|
| GET | `/connect/tokens` | My tokens (active, expired, revoked), the endpoint path, the limits, `can_mint_agent_runner` (the caller is an admin), `minting_enabled` and the OAuth sign-in's clients |
| POST | `/connect/tokens` | Mint `{name (≤ 80 chars), scope, expires_in_days?, project_id?}` → the raw token, **once**; inside a workspace (`X-Workspace-Id`) the token acts there |
| GET | `/connect/tokens/{token_id}` | The token + a page of its audit log (`?cursor=`) |
| DELETE | `/connect/tokens/{token_id}` | Revoke (soft: the row and its audit stay listable) |

Secrets use one credential scheme (`shared/mcp_tokens.py`, `shared/mcp_global_tokens.py`):
`voc_tok_<16 hex>_<64 hex>`, only the secret half SHA-256-hashed, constant-time
comparison. At most 20 active tokens per user.

**Rate limit.** Each token may make at most **120 authenticated requests per UTC minute**
(2 rps on average; `RATE_LIMIT_PER_MINUTE` in `mcp_global_handler.py`), counted with one conditional write on
the token row that also stamps `last_used_at`. Past it, `/mcp/global` answers **429** with
JSON-RPC error `-32002` and `Retry-After` (seconds to the next minute); the stage throttle
(20 rps / 40, shared by every token) still applies on top. A fault in the counter's store
admits the request (logged) rather than locking every assistant out. Refusals count in the
`RateLimited` metric (namespace `VoC-MCP-Global`).

**Secret scanning.** `/.gitleaks.toml` extends the default gitleaks rules with
`voc-mcp-token` (`\bvoc_tok_[0-9a-f]{16}_[0-9a-f]{64}\b`), so a token pasted into a commit
is reported; `lambda/shared/test/test_mcp_tokens_secret_scanning.py` keeps the pattern in
step with the format. To catch tokens in other repositories too, add the same regex as a
GitHub secret-scanning custom pattern for the organisation. A leaked token is revoked on
Connect.

**Listing "my tokens".** Each mint writes, in the same transaction as the token row,
a keys-only pointer row `CREATOR#{sub}#TOKEN#{token_id}` in the `MCPGTOKEN`
partition. `GET /connect/tokens` (and the 20-token cap check) is a key-condition
Query on the caller's prefix plus a consistent BatchGetItem of the token rows — it
never reads other users' rows. Authentication at `/mcp/global` is unchanged (one
GetItem on `TOKEN#{token_id}`), as are revoke (`revoked_at` on the token row) and
`last_used_at`. Tokens minted before the creator index have no pointer: since 8.00.00 the list completes
the index itself while its mark `MIGRATION#creator-index` is missing (`lambda/shared/mcp_creator_index.py`).
Such a list reads the partition's token rows once (a Query, the read the list made before to merge the old
layout), keeps the caller's own (so none of theirs disappears meanwhile), and puts each missing pointer
create-only (at most 200 a request; the next request does the rest). A pass that leaves none to put writes the
mark; from then on the list reads the caller's prefix alone and the old layout is never read again. A token
row whose id or minter cannot key a pointer (no credential this app mints) is counted on the mark
(`skipped_malformed`), never indexed; an OAuth grant, stored in the same layout, is counted apart (`skipped_grants`)
and never indexed nor listed as a personal token (a pointer an earlier pass wrote for one is ignored). No new grant: the tokens API already queries, reads and puts in the
`MCPGTOKEN` partition. The layout itself is unchanged. The script stays as a manual fallback, for an operator who
wants the mark before the first list:

```bash
cd voc-datalake
.venv/bin/python scripts/mcp_tokens/backfill_creator_index.py            # dry run (default)
.venv/bin/python scripts/mcp_tokens/backfill_creator_index.py --apply    # write pointers + marker
```

It reads the token rows (a Query, not a Scan), reads each pointer and writes only
missing ones conditionally, never touches a token row, and writes the marker only
after a complete pass with no malformed row; re-running is a no-op.

**Audit log.** Every `tools/call` by a valid token writes one row to the jobs table
(`MCPAUDIT#{token_id}`): tool name, time, project id and outcome (`ok`, `error`,
`denied`, `failed`) — never the arguments or any content. An audit trail does not expire: a
row carries no `ttl`, so the jobs table's TTL never removes it. Rows written by releases before
5.76.00 carry a 90-day `ttl`; `scripts/retention/remove_ttl.py --apply` removes it (since 8.00.00, with `--jobs-table`
or the core stack's `JobsTableName`; [Deployment](deployment.md)).

## Protocol

**Protocol versions.** The server speaks `2026-07-28` and the
legacy `2025-11-25`, `2025-06-18` and `2024-11-05` (`lambda/shared/mcp_protocol.py`):

- **Legacy clients** (Kiro, Claude Code, Copilot at the time of writing) use `initialize`, then
  requests with the negotiated `MCP-Protocol-Version` header; `ping` still answers.
- **2026-07-28 clients** skip the handshake. Each request carries
  `params._meta["io.modelcontextprotocol/protocolVersion"]` and mirrors it, the method and
  (for `tools/call`) the tool name into `MCP-Protocol-Version`, `Mcp-Method` and `Mcp-Name`
  (the `=?base64?…?=` form is decoded). A missing or disagreeing header is a `HeaderMismatch`
  (`-32020`, HTTP 400), refused before the credential is read. `server/discover` returns the
  supported versions, capabilities and instructions (public, cacheable for an hour); every
  result carries `resultType` and the server identity in `_meta`, and `tools/list` adds
  `ttlMs` (5 minutes) with `cacheScope: "private"` because the list depends on the token.
  `initialize` and `ping` are not modern methods (404).
- **An unknown version**, in the header or in `_meta`, is an `UnsupportedProtocolVersionError`
  (`-32022`, HTTP 400) whose `data.supported` lists all four versions and `data.requested`
  echoes the one asked for.
- **`GET` and `DELETE`** on the endpoint answer `405 Method Not Allowed` with
  `Allow: POST, OPTIONS` (an API Gateway mock behind the same token authorizer, no Lambda).

**No retries, by design.** A tool call is one synchronous invoke of its domain Lambda
(`lambda/shared/mcp_delegate.py`: one attempt, a 20-second read timeout inside the function's
30 seconds), never retried by the server: a write the domain Lambda applied but whose answer was
lost would be applied twice by a retry. A timeout or fault answers the JSON-RPC error `-32603`, and
the client decides whether to call again, with the person in the loop. Idempotency keys on every
write route would have to come first; they are added only if delegated timeouts are ever seen.

**Upgrading from a release before 3.00.00.** The per-project MCP server (`POST {api}/mcp`, the
`/projects/{id}/api-tokens` routes and `GET /projects/{id}/autoseed`) no longer exists. Per-project tokens
stayed in the projects table's `MCPTOKEN` partition, unused, and the global server, whose role can read only
`MCPGTOKEN`, answers them with a 401. Mint a global token on Connect instead
([project-workspace.md](project-workspace.md#mcp-access)).

**Deleting the retired tokens (8.00.00).** They are credentials, not customer data (each row is a token id and the
hash of its secret), so 8.00.00 removes them with a recorded one-off script, run once per deployment from
`voc-datalake/`:

```bash
.venv/bin/python scripts/mcp_tokens/delete_retired_tokens.py                          # dry run (default): counts by scope
.venv/bin/python scripts/mcp_tokens/delete_retired_tokens.py --apply --operator ID    # delete, each recorded first
```

A workspace's row is deleted only while voc-workspaces is named (`--workspaces-table`, or `WORKSPACES_TABLE`): its
record is copied into the workspace's own `AUDIT#WS#{ws}`, and without the table the run refuses before any delete.

It finds the rows by key (one strongly consistent Scan of voc-projects filtered to `MCPTOKEN`, `MCPTOKEN#…` and a
workspace's `WS#{ws}#MCPTOKEN` / `WS#{ws}#MCPTOKEN#…`, projected to `pk`, `sk` and `token_id`: a secret hash is never
read), the workspace read from the key by the workspace layer (`partition_scope`; a `WS#` key naming no workspace is
counted and left). With `--apply` each row first gets its `AUDIT#delete` row (kind `mcp_token_retired`, put if
absent, ids only: the `token_id`, or a digest of the row's key when it has none, and the workspace's id for a
workspace's row; never the key or the hash; the actor the operator's id, never an email), then is deleted; nothing is
deleted without its record. A second run finds nothing. The table name is `--projects-table`, else `PROJECTS_TABLE`,
else the core stack's `ProjectsTableName` (`scripts/projects/one_off_cli.py`). Nothing else changes: the global
server refuses these tokens with a 401 before and after.

**The 401 challenge header.** A refused credential (a token that is unknown, wrong, revoked,
expired, per-project or whose minter is disabled; an OAuth access token that fails any check
in [OAuth sign-in](#oauth-sign-in)) gets `401` with `WWW-Authenticate: Bearer
realm="voc-mcp-global", resource_metadata="{api}/.well-known/oauth-protected-resource/mcp/global",
error="invalid_token"` and the JSON-RPC error
`{"jsonrpc": "2.0", "id": null, "error": {"code": -32001, …}}`. API Gateway REST renames a
Lambda-proxy response's `WWW-Authenticate` to `x-amzn-Remapped-WWW-Authenticate`, so the
refusal is not the handler's: the endpoint's token authorizer is the global MCP function
itself (`_authorize`, the same credential check, never cached), and its Deny is answered by
the `ACCESS_DENIED` gateway response (`lib/stacks/api-mcp.ts`), which sets the header as
given. `id` is `null` because the gateway cannot read the request. A request with no
`Authorization` header gets the API-wide 401, which carries
`Bearer resource_metadata="…"` with no `error` (RFC 6750 §3.1: the request carried no
credential); the SPA never reads that header. An OAuth client starts its sign-in from
`resource_metadata`; a token user mints a new token on Connect. Cost: each request
invokes the function twice (authorizer, then handler), and the handler checks again, so a
credential revoked between the two is still refused.

## OAuth sign-in

An MCP client can connect without a token ([setup above](#with-oauth-sign-in-kiro-claude-code-cursor)).
Personal `voc_tok_` tokens keep working beside it. This section is the reference for operators.

**Clients.** The sign-in is tested with **Kiro**, **Claude Code** and **Cursor**.

**Web assistants (Claude.ai, ChatGPT, Amazon Quick) have not been tested.** Their callbacks are not built in: an operator lists them with
`-c mcpOAuthWebCallbacks='["https://…/callback"]'` (exact `https://` URLs, at most 10), which
creates the `web` client; without it there is no web client at all. Reported, unverified callbacks:
Claude.ai `https://claude.ai/api/mcp/auth_callback`, ChatGPT
`https://chatgpt.com/connector_platform_oauth_redirect`, Amazon Quick
`https://<region>.quicksight.aws.amazon.com/sn/oauthcallback` (as published by those vendors; not verified here). Cursor's web callback
(`https://www.cursor.com/agents/mcp/oauth/callback`) is the default of `-c mcpOAuthCursorCallbacks`.

**Same identity as a token.** An OAuth caller acts as the person who approved it exactly like a
token acts for its minter: the grant row has the token row's fields (`created_by`,
`created_by_username`, `minted_by_admin`, `scope`, `project_id`, `expires_at`, `revoked_at`) in the
same `MCPGTOKEN` partition, so the handler's code after authentication is unchanged. Never admin,
at most editor, category and source access via delegation, `AdminGetUser` on every request (a
disabled or deleted person is refused), `agents_run` only for an administrator's write grant and
re-checked per call, the per-minute rate limit and one audit row per tool call (partition
`MCPAUDIT#{grant id}`).

**Scopes.** The Cognito resource server's identifier is the exact MCP URL
(`<api>/v1/mcp/global`), so the scopes are `<mcp url>/read` and `<mcp url>/write`. The consent
screen offers read only, or read and write when the client asked for write (or for no scope), plus
an optional project pin (the person must be able to view it). Cognito is asked for exactly the
consented scopes; per request the grant's scope is narrowed again by the token's
(`write` only when both say so).

**No app session for an MCP client.** The MCP app clients are allowed ONLY the two MCP scopes (no
`openid`, `email` or `profile`) and no SRP, password or custom auth flow (hosted-UI authorization
code + refresh only), so Cognito issues them no ID token; `openid` in a client's request is accepted
and dropped, discovery and registration do not advertise it, and the token facade never passes an
`id_token` on in any case. The access token still carries `username` (Cognito sets it without
`openid`); the person's groups are read from Cognito per request, never from the token. As defence in
depth, every REST API Lambda and the assistant stream refuse, with a 401, a token issued to any app
client other than the SPA's web client and the board pool's client (`APP_CLIENT_IDS`, set on every
VocApiStack function; `shared/app_clients.py`, `lambda/stream/src/assistant/runtime/app-client.ts`):
API Gateway's Cognito authorizer accepts a token of any client of the pool, so without it an MCP
client's token would act on every REST route with the person's full rights, admin included.
`/mcp/global` keeps its own verification (below).

### How a sign-in works

| Step | Route (all under the `/v1` stage) | What happens |
|---|---|---|
| 1 | `POST /mcp/global` without a credential | 401 + `WWW-Authenticate: Bearer resource_metadata=…` |
| 2 | `GET /.well-known/oauth-protected-resource[/mcp/global]` | RFC 9728: `resource` = the MCP URL, `authorization_servers` = [`<api>/v1`] |
| 3 | `GET /.well-known/oauth-authorization-server`, `/.well-known/openid-configuration` | RFC 8414 metadata of the facade: `code_challenge_methods_supported: ["S256"]`, endpoints below, Cognito's `jwks_uri` |
| 4 | `POST /oauth/register` | DCR facade: stores nothing, answers the PRE-registered public client the redirect URIs select (loopback `/oauth/callback` = Kiro; `/callback` = Cursor when `client_name` says so, else Claude Code; an exact configured web callback = Cursor or web). Unknown web URIs are dropped, a confidential client or other grant types refused, refusals logged with the public metadata |
| 5 | `GET /oauth/authorize?…` | Checks client + redirect (else a plain 400, never a redirect), other faults go back to the client; then 302 to the SPA `https://<frontend>/oauth/authorize?<same query>` |
| 6 | SPA consent (`GET`/`POST /connect/oauth/consent`, Cognito) | The person approves: the grant is stored (replacing an earlier one of this person and client, which ends its tokens) with a 10-minute window for ONE new sign-in, bound to this authorize request (the SHA-256 of its `code_challenge` is stored on the grant); a loopback redirect gets a single-use relay row; the answer is Cognito's `/oauth2/authorize` with PKCE and state preserved |
| 7 | Cognito hosted sign-in | The person signs in again (the SPA signs in with SRP, so there is no hosted-UI session) |
| 8 | `GET /oauth/callback?code&state` | Loopback relay: consumes the relay row (state = 256-bit id, 10 min, single use), records which client and loopback URI got the code (sha256 of the code only), 302 to the client's own loopback URI, any port 1024–65535 (RFC 8252 §7.3) |
| 9 | `POST /oauth/token` | Forwards to Cognito (`redirect_uri` put back to the relay URL after checking the code's client and loopback URI). On success it records the token's `origin_jti` (its refresh chain) on the grant, only inside the consent window and only when the `code_verifier` S256-matches the consented `code_challenge` (another authorization started meanwhile cannot take the consent over); a refresh must come from a recorded chain of an active grant. Any refusal revokes the refresh token at Cognito and answers `invalid_grant` |
| 10 | `POST /mcp/global` with `Bearer <access token>` | Verified as below, then the token path's rules |

`POST /oauth/revoke` forwards to Cognito's `/oauth2/revoke`. Every facade answer is
`Cache-Control: no-store`; bodies are capped (register 8 KB, forms 16 KB); throttles are stage
method settings (`MCP_OAUTH_METHOD_THROTTLE`: register 5 rps / 10, the rest 10 rps / 20). The
anonymous routes are exactly these nine (`INTENTIONALLY_PUBLIC_OAUTH_ROUTES`, pinned by
`api-stack.test.ts`) and have no CORS preflight: native clients call them, a browser only
navigates to authorize and callback.

**Verification on `/mcp/global`** (`shared/mcp_credentials.py`, `shared/mcp_oauth_jwt.py`, also the
API Gateway authorizer): RS256 only (`alg` other than RS256, including `none` and HS256, is refused
before any key), signature by a key of the pool's JWKS (fetched from the fixed issuer URL, cached
1 h, re-read at most once a minute for an unknown `kid`; a JWKS fault is a 500, not a 401),
`iss` = the pool, `token_use` = `access`, `client_id` ∈ the MCP clients (never the web app's),
`exp` in the future, `iat` not, `aud` when present = the canonical MCP URL, an MCP scope, then the
grant for (sub, client) active and the token's `origin_jti` one of its recorded chains, the
username the grant's, and the person still current in Cognito. Tokens are never logged.

**Where the consent page sends the browser** (`frontend/src/api/oauthRedirect.ts`). Before it follows
the consent API's answer (Approve, Deny, or a refused request) the SPA checks it and shows its error state
otherwise: the configured hosted UI (`cognito.hostedUiDomain` in `config.json`, written by the CDK deploy
and `deploy:frontend` from VocCoreStack's `UserPoolDomain`), an RFC 8252 loopback `http://127.0.0.1`,
`localhost` or `[::1]` with a port from 1024 to 65535 (the server relay's rule), or the exact https
callback (origin and path) the assistant's own request named. That last check only proves the backend
sent the browser where the request asked; it does not vet the callback itself. The control on which
callbacks a client may use is the backend's client and redirect validation (`GET /oauth/authorize` in
`shared/mcp_oauth_authorize.py`, and the `POST /oauth/register` facade in `shared/mcp_oauth_register.py`),
which answers a plain 400 before the consent page for an unknown client or redirect. A `config.json`
without the hosted UI refuses the approval until a deploy writes it.

**Revocation is immediate.** Connect lists the person's signed-in assistants (one per client) with
revoke (`GET /connect/oauth/grants`, `DELETE /connect/oauth/grants/{grant_id}`). Revoking marks the
grant and empties its chains, so the next request of every access token is a 401, even one
refreshed at Cognito directly. **Refresh tokens are never stored** by VoC. A grant lasts 90 days;
Cognito refresh tokens 30 days; access tokens 1 hour.

**RFC 8707 `resource`.** A `resource` other than the MCP URL is refused (`invalid_target`). By
default it is then NOT passed to Cognito: the app pool's hosted UI is the classic one and older
pools may be on the Lite plan, where Cognito's resource binding is unavailable. The token is still
bound to this server by its client id and URL-prefixed scopes, and `aud` is checked whenever
Cognito sets it. On a pool known to accept it, `-c mcpOAuthResourceIndicator=true` forwards it.

**Turning token minting off.** `-c mcpTokenMinting=false` makes `POST /connect/tokens` answer 403
and Connect hide the mint form; existing tokens keep working until they expire or are revoked.

**Where things live.** Grants: projects table, `MCPGTOKEN` / `TOKEN#oag_<sha256(sub, client)>`
(`shared/mcp_oauth_grants.py`, conditional writes in `mcp_oauth_store.py`). Relay and code rows:
jobs table `MCPOAUTH#RELAY#…` / `MCPOAUTH#CODE#…` with `ttl` (the jobs table's TTL expires them), consumed
by a DeleteItem returning the old row. Routes: `voc-mcp-tokens-api` (`shared/mcp_oauth_routes.py`,
`shared/mcp_oauth_consent_routes.py`); its role gains Put/Delete on `MCPOAUTH#*` only. Cognito
resource server and clients: `lib/stacks/api-mcp-oauth.ts` on VocApiStack. `cryptography` (the
signing layer) is attached to the MCP endpoint function only.

### Checking a deployment

After a deploy, check these against the deployed API (`<api>` = the `ApiEndpoint` output, ending in `/v1/`) with a
test user who is NOT an administrator, then once with an administrator for `agents_run`.

1. **Discovery, anonymous.** `curl -si <api>mcp/global -X POST -d '{}'` → `401` with
   `www-authenticate: Bearer resource_metadata="<api>.well-known/oauth-protected-resource/mcp/global"`.
   `curl -s <api>.well-known/oauth-protected-resource/mcp/global` and
   `<api>.well-known/openid-configuration` → the two JSON documents, `code_challenge_methods_supported: ["S256"]`.
   `curl -si -X GET <api>mcp/global` with no header → 401 (with a valid token: 405).
2. **Kiro, headless.** Put `{"mcpServers": {"voc-datalake": {"url": "<api>mcp/global"}}}` in
   `~/.kiro/settings/mcp.json`, start `kiro-cli chat`; it registers (201 in the tokens Lambda log,
   `client_kind: kiro`) and prints a sign-in URL. Over ACP the client gets an `oauth_request`; open
   the URL, approve on the consent page, sign in. Check `/mcp` lists the tools, call `projects_list`
   and `feedback_search`; a second Kiro session (another port) signs in too.
3. **Claude Code.** `claude mcp add --transport http voc-datalake <api>mcp/global`, `claude`, `/mcp`
   → authenticate → approve with **read only** → `documents_create` is not offered. Re-approve with
   read and write: the first session's token is refused at once (new consent = new grant).
4. **Cursor.** Add the same `mcp.json` entry to `~/.cursor/mcp.json`, connect, approve. Cursor may
   sign in via its web callback: that is `-c mcpOAuthCursorCallbacks`.
5. **Revoke.** On Connect → Signed-in assistants, revoke Kiro: its next tool call is a 401 and Kiro
   asks to sign in again. Disable the test user in Cognito: every client of that user is refused.
6. **Web assistants** (only if `-c mcpOAuthWebCallbacks` is set): add the URL as a custom
   connector and sign in.
7. **Logs.** No token, code or state in `/aws/lambda/voc-mcp-tokens-api*` or
   `/aws/lambda/voc-mcp-global-api*` (`MCP OAuth token refused` lines name only the failed check).

## Infrastructure

`lib/stacks/global-mcp.ts` (a construct inside `VocApiStack`; no new stack):

- `POST /mcp/global` behind the MCP token authorizer (`lib/stacks/api-mcp.ts`: the
  global MCP function itself, results never cached, so a revoke is immediate; the
  handler verifies the token again), throttled at **20 rps / burst 40**; `GET` and `DELETE` are a 405 mock behind the
  same authorizer and throttle. `/mcp` itself has no method;
- `/connect/*` (the token, consent and grant routes) sits behind one Cognito proxy, `/connect/{proxy+}` (the handler
  routes by path);
- least-privilege roles, pinned by `lib/stacks/api-stack-mcp-global.test.ts`: the MCP
  role reads/updates only the `MCPGTOKEN` partition, appends only `MCPAUDIT#…` rows,
  calls `AdminGetUser` + `AdminListGroupsForUser`, invokes exactly the ten domain
  Lambdas (metrics, settings, memory, projects, agents, engagement, radar, feedback edit, integrations, and
  the feedback forms for the `forms_` tools), and on voc-workspaces reads a workspace `META`'s status and a `MEMBER#`
  row's role and the move into default's rows (the freeze row, the cut-over mark, the `default` slug's guard); the
  token role reads and writes only `MCPGTOKEN`, reads a pinned project's `META` (`PROJECT#…` and
  `WS#{ws}#PROJECT#…`) and a project id's claim, queries `MCPAUDIT#…`, puts and deletes `MCPOAUTH#…` rows (the OAuth
  relay), and reads the minter's own workspace membership and the move's rows;
- each function has ONE API-scoped invoke permission (not two per method) because
  `VocApiStack` is close to CloudFormation's 500-resource limit.

## Alarms and concurrency

**Alarms (runtime-managed).** Like every operational alert, the endpoint's alarms exist only
while an admin has alerting on (**Administration → System → Logs → Alerts**, [deployment.md](deployment.md)):
the logs API creates them under the deployment's `voc-alerts-<account>-<region>-` prefix and they notify the
ops SNS topic. Each is the Sum of one custom metric (namespace `VoC-MCP-Global`, dimensions
`service=voc-mcp-global-api` and the deployment's `Deployment`) over one 5-minute period, above a named constant in
`lambda/shared/ops_alerts.py`:

| Alarm | Metric (emitted by `mcp_global_handler.py`) | Fires above | Usually means |
|---|---|---|---|
| `mcp-auth-denied` | `AuthDenied`: an authorizer Deny, a handler 401, or a 403 for a foreign `Origin` | 50 (`MCP_AUTH_DENIED_THRESHOLD`) | A token scan, or many clients still configured with revoked / expired tokens |
| `mcp-tool-denied` | `ToolCall_denied`: scope, pin, admin or route-403 refusals of `tools/call` (and of a prompt or resource) | 20 (`MCP_TOOL_DENIED_THRESHOLD`) | A client probing beyond its token; check the token audit logs on Connect |
| `mcp-tool-failed` | `ToolCall_failed`: calls a server fault stopped (`-32603`) | 5 (`MCP_TOOL_FAILED_THRESHOLD`) | A domain Lambda or the delegation is failing |
| `mcp-rate-limited` | `RateLimited`: 429s from the per-token budget | 30 (`MCP_RATE_LIMITED_THRESHOLD`) | A client looping |

The metrics carry the Powertools `service` dimension, the function's base name (the same in every deployment), and
since 8.00.00 a `Deployment` dimension beside it (the deployment's aggregates table name, which this function tells
by its own name), which the alarms read too: two deployments in one account and region (a `deploymentPrefix` beside the
default) each count their own. Four more alarm metrics cost $0.40 a month at the list price while alerting is on.

**Reserved concurrency.** `voc-mcp-global-api` reserves **20** concurrent executions
(`GLOBAL_MCP_RESERVED_CONCURRENCY` in `lib/stacks/global-mcp.ts`, pinned by
`api-stack-mcp-global-ops.test.ts`). The function is also its own token authorizer, so a request is two short
invocations; at the stage ceiling (20 rps) that needs well under 20. The reservation keeps a runaway client
from starving the account's other Lambdas and guarantees the endpoint its share. Past it, invocations are
throttled and API Gateway answers with a 5xx. The 20 come out of the account's
unreserved pool, which Lambda keeps at 100 or more. The app's other reservations are the workspace export job's 10
(`lib/stacks/workspace-export-worker.ts`) and, with the hard delete (on unless `-c workspaceHardDelete=false`), the
workspace delete job's 2 (`lib/stacks/workspace-delete-worker.ts`), so the account's concurrency quota must be at
least 132 (130 with the hard delete off) or the deploy fails. `docs/lambda-sizing.md` covers memory only.

`-c mcpReservedConcurrency=<n>` changes the number (a whole number, checked at synth; default 20). `0` means
no reservation at all: the function then shares the unreserved pool like every other Lambda, which is the
setting for an account whose quota is under 132 (new accounts can start at 10). The quota rule above becomes
`n` + 112 (`n` + 110 with the hard delete off). The rule is about the UNRESERVED executions, which can be lower than
the quota: Workshop Studio event accounts showed a quota of 1000 with only 110 unreserved, so
`npm run generate:workshop-artifacts` synthesizes with `-c mcpReservedConcurrency=0` and
`-c workspaceHardDelete=false` (the export job's 10 then leave exactly the 100; the delete job's 2 more would not
fit) (`aws lambda
get-account-settings` shows both numbers).

## Testing

`lambda/api/test/test_global_mcp_e2e.py` drives the handler as an external MCP client
would — `initialize` → `notifications/initialized` → `tools/list` → `tools/call` over
the REST proxy event API Gateway delivers — with tokens minted through the real token
API and every tool delegated in-process to the real projects, agents and metrics handlers over
moto tables. It covers a read-only token, a write token creating and updating a
document, revoked / expired / disabled-minter / tampered tokens, a project-scoped
token refused outside its project, and `agents_run` for non-admin, admin and demoted
minters. `test_global_mcp_protocol.py` and `test_global_mcp_tokens_api.py` cover the
envelope, argument validation and the token API. `lambda/shared/test/test_mcp_global_tools_budget.py`
keeps the whole `tools/list` under an estimated 10,500 tokens ([Tools → Budget](#tools)) and every name prefixed by its area: a new tool or a wordy description fails
there first. To stay inside it, a tool publishes only the annotations that differ from the MCP defaults
(`readOnlyHint`, `openWorldHint: false`, and `destructiveHint: false` on a write tool); the display name is the
top-level `title`. The same e2e file covers the two review tools with a pinned token (a pass started, threads
marked and cleared, another project refused, a read token refused) and the names removed in 8.00.00 (unknown
tools, audited as `unknown`, nothing run); `test_mcp_global_tools_mutation.py` pins the removed names' table.
`lambda/api/test/test_mcp_forms_results.py` and `test_mcp_forms_tools.py` run the forms tools through the real
forms Lambda: each answer, the reads and refusals (a workspace viewer reads the Results since 8.00.00, another workspace's form, the category
and source access, test responses only when asked), the responses' paging (a page of long answers within one tool
result, its cursor first), that no tool builds the CSV or a write, the report's AI summary only on its own view
(another view only said to be one, nothing of it; `days` an integer only), and that a project-pinned token is
neither offered nor let call any of them (also end to end in `test_global_mcp_e2e.py`, which also reads a form's
response and an email to the inbox with a pinned token's `feedback_get` and `feedback_search`: no value of the fields
the pin removes in any answer's decoded text, an address typed into an email-typed open answer returned as stored; and
with an unpinned one's, both whole).
`lambda/shared/test/test_mcp_global_tools_steps.py` pins the outline tool and the four prototype-draft tools' routes and arguments, and
that neither the draft nor the applied version carries a signed URL out.
`lambda/api/test/test_mcp_global_work_tools.py` covers the catalogue, Prioritization and board-write tools (routes,
refusals, the pin, the board claims), and `test_projects_prioritization_delegated.py` that a token's ballot is its
minter's own; `test_mcp_product_tools.py` covers the Product tab tools. The engineering tools: `lambda/api/test/test_mcp_global_engineering_tools.py` pins the tool
list, the refusals (a read, a non-admin's, a pinned or a demoted admin's token), the one-operation claim, that no
tool builds another engineering route, the act budget, the audit row and the cut answers;
`test_agents_engineering_mcp_runs.py` drives the Agents API's routes with those claims (each admits its own
operation, and the signals, go, restart, Stop, answers and a request's confirm or decline refuse every one), and
`test_agents_engineering_run_requests.py` the request queue (asked over MCP, confirmed or declined by an
administrator, once).

These tests run every layer between the JSON-RPC frame and the DynamoDB row except API Gateway itself (the token
authorizer's code, `_authorize`, has `test_global_mcp_authorizer.py`), Cognito (an in-memory fake at the boto3 surface) and Step Functions. To check a real client, deploy,
mint a token on `/connect`, add the `mcp.json` to two clients, and call `initialize`, `tools/list` and one read and
one write tool in each ([Checking a deployment](#checking-a-deployment)).
