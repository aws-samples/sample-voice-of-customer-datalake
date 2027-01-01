# Autonomous agents

An **agent** watches the reviews in its scope (all, or some categories and subcategories) and, when a trigger
fires, runs a **workflow**: aggregate the problems, pick or create a project, choose or generate personas,
research, write a PR/FAQ and PRD, have the personas review them until they agree, build a prototype with the
company design system, review that, and hand the result to the right owner. Administrators create, edit and enable
agents: in a workspace its admins acting for themselves (never the deployment's `admins` group or a delegated
caller), outside one the deployment's administrators. Any signed-in user (in a workspace, any member) can read the
agents whose whole scope their category access covers. A run that stops for a person shows on Home ("needs your
decision") and in the app's notices; with `-c emailFrom`, a person who turns it on in Account → Preferences also gets
an email (below, "Email when a run waits"). No other agent notification goes by email (the owner's decision, G258).

The crew model follows KiroCrew: a **conductor** decides and verifies but never does the work. **Crewmates**
(worker, reviewer, persona) are Bedrock tool loops with their own transcript, and they talk only through the
conductor (`[sent by conductor]` envelopes). Default models: conductor and final reviewer Claude Opus 5.5, workers
and personas Claude Sonnet 5.5. Each is overridable per surface (`agent_orchestrator`, `agent_worker`,
`agent_reviewer`, `agent_persona`) in Administration → AI models (`/admin/ai`), and per agent (an agent's own
override names a Claude model).

## Using agents

Open **Agent orchestration** from the sidebar (`/agents`). Its tabs, in their order, are paths:
**Automations** `/agents` · **Runs** `/agents/runs` (with how many runs wait for a person) · **Skills** `/agents/skills`
(with how many versions wait for review) · **Spend** `/agents/spend` · **Flows** `/agents/workflows` · **Registry**
`/agents/registry` (Quality gates is its filter) · **Connections** `/agents/connections`. Runs, Skills, Spend, Registry
and Connections are an administrator's, while the engineering agents are on; anyone else sees Automations only, read
only.

**Automations** lists the automations you can see in two groups, Engineering first (for an administrator with the
engineering agents on), then Product, above a **Needs you** strip (a last run waiting for a decision, skill versions
waiting for review). Each row has one state chip (Needs setup, Can't run, Paused, Ready or Enabled), "N to fix" when a
check a run needs does not pass, its last run, its usage (an engineering automation's month against its flow's
budget, a product one's model calls), at most one button (its state's action: Set up, Fix, Resume, Enable, Run now or
Review) and a ⋯ menu (Open, Edit settings, Change setup…, Rename…, Pause or Resume, Turn off, Run now, All runs,
Delete…). An engineering automation is set up in the **Set up drawer** (a side sheet: its repository, language,
monthly budget and readiness; Save while a check holds Enable, Save and enable once nothing does). Administrators
also get **New automation** (a product automation, created off). Your assistant plans
([plan mode](assistant-plan-mode.md)) are under Runs, or under Automations for whoever has no Runs tab.

An automation's page has its state chip, its state's one action and a ⋯ menu (Pause or Resume, Turn off, Run now,
Change setup…, Rename…, Archive…), and these tabs (Runs opens first once it has run, Settings before):

| Tab | What you set or see |
|---|---|
| Runs | each run's journal, what it produced, and the decision a paused run needs ([below](#when-a-run-needs-a-human)) |
| Triggers | up to 5 triggers (below) |
| Settings | name, description, workflow, output visibility (private or public), scope (all reviews, or chosen categories and subcategories), and free-text instructions (up to 8,000 characters) that reach every writing step |
| Personas | (a product automation's) up to 6 fixed personas picked from projects, and whether the agent may generate new personas when none fit |
| Flow | the flow it runs, read only (a flow may be shared): **Edit in Flows** opens its page, **Run another flow** points the automation at another flow of its kind from its next run |
| Budget (& models) | scheduled runs per day (at most 2), model calls per run (10–500, default 150), monthly model-call cap (default 5,000, or none); a product automation's model per role (planner, worker, reviewer, persona) too, overriding the deployment default |

A new agent is created **disabled** with its own editable copy of the "Reviews → Prototype" workflow. It never runs,
and costs nothing, until an administrator enables it. **Run now** starts a run at once.

## Default agents

Every deployment starts with one agent, **Autonomous Product** ("Turns recurring review problems into a PR/FAQ,
PRD and prototype"). It is created the first time an admin opens the agents list (`GET /agents`; a non-admin
listing never writes), owned by that admin, with its own editable copy of the built-in workflow (as
`POST /agents` without a `workflow_id` does). Settings: one `threshold` trigger (10 reviews per category within
7 days), scope all, the default budget (150 model calls per run, 2 scheduled runs per day, 5,000 calls per
month), default models, persona generation allowed, private output, no instructions. It is created
**disabled**: it never runs, and costs nothing, until an admin enables it.

The decision is made once per deployment and recorded in a marker row (`AGENTSEED` / `META`, `state`
`seeding` → `done` with the `agent_id`, or `skipped`). A deployment that already has any agent, archived
included, is `skipped` and gets nothing. Archiving the default agent never brings it back. A failed seed sets
`state: failed`, so the next admin listing tries again; the listing itself still answers. A `seeding` claim
older than 15 minutes counts as abandoned and is taken over. Code: `lambda/shared/agent_seed.py`.

Each workspace starts with its own (8.00.00): the first time one of its admins, acting for themselves, opens its
agents list (`GET /agents` with `X-Workspace-Id`), Autonomous Product is created in that workspace's keys, owned by
that admin, with its own workflow copy and the workspace's categories. Its marker is a row of the workspace's agents
registry (`WS#{ws}#AGENT_REGISTRY` / `SEED#autonomous-product`, the same states), so it leaves with the registry when
the workspace is deleted. A viewer, an editor, a credential or the deployment's `admins` group seeds nothing there,
and no workspace's seed touches another's rows or the deployment's. Its engineering agents are seeded the same way
(8.00.00), where the agents list shows them: with the engineering agents on and the request inside that workspace's
own engineering scope (the agents API's middleware enters it once the workspace is resolved), each under its own
registry row (`SEED#issue-triage`, `SEED#bug-fixer`, `SEED#feature-builder`), so a workspace's Set up guide finds
them. An engineering flow is never written in a workspace where the engineering agents do not run (`lambda/shared/agent_seed.py`
`engineering_flow_allowed`: the seed fails there, its marker released). A request naming no workspace seeds the
deployment's only while the deployment's own scope is the engineering scope (not once the migration moved it into
default).

With the engineering agents on (the default; `-c engineeringAgents=false` turns them off) the same listing also
seeds the [engineering agents](#engineering-agents), each under a marker of its own (`AGENTSEED#issue-triage`,
`AGENTSEED#bug-fixer` and `AGENTSEED#feature-builder` / `META` for the deployment's, the same claim, states and stale-claim rule), so a
deployment that has run for a while gets each once on upgrade. They are built from the orchestration templates'
automations (`voc-datalake/templates/orchestration/automations/`). A marker is `skipped` when an active agent of that
name already exists (one an admin made is never doubled); archiving or deleting a seeded one never brings it back.
The move into the default workspace (docs/multi-workspace.md, "What moves") copies every marker with the agents:
`AGENTSEED` / `META` to default's `WS#{d}#AGENT_REGISTRY` / `SEED#autonomous-product` and each `AGENTSEED#<slug>` /
`META` to `SEED#<slug>`, as it stands, so default seeds none of them again, an engineering agent archived before the
move included (an archived agent is not an active one of its name, so only its marker stops a reseed).
With the module off they are not seeded and the page does not mention them. Each is created **disabled**, with its
own editable copy of its engineering flow (visible and editable in the Flows tab like any workflow) carrying a
starting monthly budget of $50 (each automation template's `budget.monthly_usd`, changed in Set up or in the flow):

| Agent | Works on | Workflow | Triggers |
|---|---|---|---|
| **Issue triage** | any labelled issue | *Issue triage* (classify, locate): the issue's kind, severity, code involved and acceptance criteria, commented and labelled on the issue and kept as its trusted triage row | `github_issue` at its `triage` stage (label `voc-agent`, any kind, its own claim); no reviews trigger, no schedule |
| **Bug fixer** | `feedback_type` `bug` | *Bug hunt and fix*, to a pull request that says `Fixes #N` (ready for review unless the flow says `pr: draft`; a person approves and merges) | `github_issue` (label `voc-agent`, `requires_triage: bug`: an issue triaged as a bug while Issue triage watches the connection, else one classified as a bug), `new_reviews` (5 bug reports, 24 h cooldown); no schedule |
| **Feature builder** | `feedback_type` `feature_request` | *Feature from an issue or a PRD*, to a pull request (ready for review unless the flow says `pr: draft`) | `github_issue` (label `voc-agent`, `requires_triage: feature`: an issue triaged as a feature while Issue triage watches the connection, else one classified as a feature request), `new_reviews` (10 feature requests, 24 h cooldown); and **Build from this PRD** on a project's PRD (a Run now with the PRD's ids) |

Each runs at most once a day by default, scopes all reviews, has no instructions, and needs a repository connection and
a language before it can be enabled (their card says so, on the Agents list for an administrator too:
**Set up**, or **Connect a repository first**). The Agents list (`GET /agents`) shows the agents that are not
engineering agents by name, then the engineering ones: these three first, in the loop's order of this table and the
setup guide (each found by its seed, then by its seeded name), then any other by name.

**To enable Bug fixer** (Feature builder alike, with feature requests; the [setup guide](#setup-guide) walks
these steps, with Issue triage first):

1. **Connect the repository** with the deployment's GitHub App: Agents → Connections, make the App and install it on
   the repository ([A GitHub App in two clicks](autonomous-engineering.md#a-github-app-in-two-clicks-74500)). Each
   installed repository becomes a connection whose row carries `repository_private` as GitHub says, which decides the
   `github_issue` label rule below. A connection saved with a pasted token says nothing of it and is taken as public.
2. **Attest its CI** on the connection (the broker serves no push or pull request until then).
3. **Ingest its issues**: the [GitHub Issues source](github-issues.md#signing-in-with-a-github-app-74500) of the
   scope the connection is in (8.00.00: inside a workspace that workspace's own, Administration → Sources → Source
   settings at `/admin/sources/plugins/github_issues` there; outside any workspace the deployment's, its Deployment scope
   `/admin/sources/plugins?scope=deployment`), with the
   repository listed and **Sign in with** → GitHub App, that App, in place of a fine-grained token (each run then reads with installation
   tokens of `{issues: read, metadata: read}` alone). A pasted token still works.
4. **Set up** on Bug fixer's card (on the Agents list or its page): the connection, the language and the monthly budget ($50 prefilled), then
   **Enable**. It runs as you from then. Enable checks first what a run needs (the connection, the CI
   attestation, an image for the language, Bedrock access to every model its flow runs on, the budget and your stored
   way of working: AI-assisted or AI-driven for a flow that pushes), and answers 409 naming each that fails;
   `GET /agents/engineering/readiness?automation=<agent id>` lists every check, the advisory ones too
   ([autonomous-engineering.md](autonomous-engineering.md#readiness-75000)); the Set up dialog asks it of the
   connection and language you selected (`&connection=<id>&language=<language>`), before anything is saved.
5. **Label an issue** `voc-agent`. Once the source has ingested it, the next heartbeat (every 15 minutes) starts one
   run on it. On a public repository the label is the only way in; on a private one (`repository_private`) the
   trigger may also take a trusted author's issue (`trusted_authors`, off as seeded) or, with its label cleared, any
   issue.

## Engineering agents

An agent with `engineering` settings runs an engineering flow (`voc-workflow/2`) on a repository,
through voc-engineering-start (docs/autonomous-engineering.md, "How a flow starts"), instead of the agents' runtime.
Only where the module is on, and for administrators only: any other caller, a delegated credential included, never
lists or reads one (404).

- **Settings** (`engineering`, an editable field): `{connection, language, feedback_type}`. `connection` names a
  stored, not removed repository connection (Agents → Connections), `language` one of the runtime's toolchains
  (`python`, `node`, `rust`, `java`), `feedback_type` what the agent works on, `bug` (the default) or
  `feature_request`. The connection and language may be empty while the agent is disabled; refused with 400 when the
  module is off, the connection is not stored, or the language has no image. An engineering agent's workflow must be
  an engineering flow, and an agents workflow's agent has no `engineering` settings (400 either way): the two kinds
  of agent never mix their workflows.
- **Enabling** needs the connection, the language and the flow's monthly budget (`budget.monthly_usd`, 400 "set the
  agent up first" otherwise), and the readiness checks a run needs (409 `{error, checks}` otherwise:
  [Readiness before Enable](#readiness-before-enable)). The administrator who enables it is who it runs as from then (`owner_sub`,
  `owner_username`; `owner_sub` is never set by hand on an engineering agent): their way of working is the dial its
  pushes follow, and the heartbeat re-checks in Cognito before each start that they are still an enabled admin of the
  same account (else the agent skips with `owner_not_admin`). A run of a flow that pushes on a fine-grained token
  that expired, or is not set, is refused before anything is written: the tick skips with `token_expired` until the
  token's owner replaces it (Agents → Connections).
- **Instructions** at most 300 characters: they become the trusted start of the run's goal, followed by one sentence
  the server writes from numbers and names only ("Fix the bug reported in issue #7 of owner/name.", "Hunt the defects
  behind 12 bug reports in all reviews.", "Build the feature the PRD … of project … describes."); never an issue's or a
  review's text (the run's agents read the issue's thread through the broker). A goal over 500 characters is refused,
  never cut.
- **Budget**: runs per day 0-5 (default 1); what a run may spend is its flow's monthly budget, the hard cap forced on
  every run of it (capped at what is left of the flow's month even with the administrators' hard cap off), and the
  per-run caps ($50, 10 million tokens, 100 tasks by default).
- **Runs**: one active run per agent, the lock held while the engineering run is live (active, or waiting for a person);
  the heartbeat reads the engineering run's `META` and ends the agent's run when it ends (done → completed, failed,
  stopped → cancelled), for a disabled agent too. The agent's run row has `kind: engineering`, its
  `engineering_run_id` (the run monitor's), and what it started from (`issue`, `prd`, `feedback_count`). Cancelling it
  from the agent's page answers 409; its Runs tab shows the run monitor's own **Stop** while the run is
  live (`POST /agents/engineering/{run_id}/stop`, below), which ends the engineering run, and the API then ends the
  agent's run at once (cancelled, its lock released: the agent may run again without waiting for the heartbeat). **Run now** (`POST /agents/{id}/run`, an
  administrator acting for themselves) takes `{issue}` (rerun an issue, the only way to), `{prd: {project_id,
  document_id}}` (a feature agent) or nothing (a bug agent's hunt); a feature agent needs one of the two. Its run's
  actor is the administrator who pressed it. The PRD is one of the run's own scope's
  projects (the deployment's `PROJECT#{id}` `META` for a run naming no workspace, the workspace's own
  `WS#{ws}#PROJECT#{id}` inside one, not being deleted; `shared/engineering_prd.py`): another scope's project, no
  project or one being deleted is 404 and nothing starts, for a Run now and a run request alike.
- **Only the engineering scope's own feedback** starts a run (D8). Since 8.00.00 every workspace has its own
  engineering agents, keyed by its id (`shared/engineering_scope.py` `scope_of`; the agents API's middleware enters the
  workspace a request names, `shared/engineering_workspace.py`), once the deployment works in workspaces (the projects
  switch on, `workspacesNative`: a new deployment, or an existing one after its cut-over). A request naming no
  workspace acts in the deployment's own scope: `default`, or the default workspace's id once a deployment is
  redeployed with `-c engineeringWorkspace=<id>` at the migration's cut-over
  ([multi-workspace.md](multi-workspace.md#the-project-plan-phase-3)). On an existing deployment before its cut-over a
  workspace has no engineering agents of its own: there an agent with `engineering` settings is refused (400) and an
  engineering flow (409). A workspace's own product
  agents and workflows are its own (`WS#{ws}#…` rows): inside a workspace the web app's agents calls always name the
  current workspace (8.00.00), and its admins, acting for themselves, write them (`lambda/shared/agents_gate.py`).
  Inside a workspace "Build from this PRD" is offered to its admins and builds that workspace's project. An
  engineering agent's Settings say it runs only on the feedback of where it is set up.
- The assistant's agent tools have no engineering field, and every agent write is an administrator's acting for
  themselves, so no delegated credential sets or changes one.
- **Readiness**: before Enable, each check with its fix and doc link; Enable waits while a required one
  does not pass ([Readiness before Enable](#readiness-before-enable)).

## Setup guide

For administrators where the engineering agents are on. **Setup guide · N of M done** in the Agents header
(`/agents/setup`, beside **New automation**) walks the deployment through the autonomous bug loop, in the owner's
recommended order. Each step is a path, `/agents/setup/<step>`, so Back walks them; `/agents/setup` opens the step it
recommends (the first one neither done nor skipped).

| Step | What it sets up | Done when |
|---|---|---|
| 0. Prerequisites | GitHub connected with the deployment's GitHub App in two clicks (Agents → Connections), the repository's CI points attested on its connection, and its issues ingested: the GitHub Issues source of the guide's scope (8.00.00: inside a workspace that workspace's own, `/admin/sources/plugins/github_issues`; outside any workspace the deployment's, its Deployment scope `/admin/sources/plugins?scope=deployment` for a platform admin, else `/admin/sources/plugins`) signed in with that App, with the `voc-agent` label on the issues the agents may take | a GitHub connection made through an App has its CI attested, the scope's GitHub Issues source is not reported unconfigured, and no prerequisite check of an automation's readiness fails (the source's reads and the label are known only from those) |
| 1. Understand the repository | the repository's knowledge pack, a draft its flow makes for review | any connection has an approved knowledge pack |
| 2. Tenets | the repository's tenets, a draft its flow makes for review | any connection has an accepted tenets version |
| 3. Issue triage | the seeded Issue triage automation: its Set up and Enabled control, and its readiness | the automation is enabled |
| 4. Bug fixer | the same for Bug fixer | enabled |
| 5. Feature builder | the same for Feature builder | enabled |
| 6. Ready to go | where each step stands, **Run on an issue now** (a Run now of Issue triage when enabled, else Bug fixer, on one issue), and that every run learns: its proposals wait in Skills for an administrator | **Finish the guide** |

- **Never a lock.** Every step but the last offers **Skip for now**, and says plainly what skipping costs in the
  quality of the results (without triage, for example, Bug fixer decides from the issue's own label and words, guesses
  the severity and starts without acceptance criteria) and which steps before it are not done. A skipped step can be
  taken back. What gates Enable is the readiness a run needs (below), never the guide's order.
- **What is set up is read, not stored.** The guide reads only the engineering routes of its scope (the agents
  list, `GET /agents/engineering/connections`, `GET /agents/engineering/github-apps`, each automation's readiness, and
  `GET /agents/engineering/issues-source`; since 8.00.00 every one in the page's scope: inside a workspace with its
  `X-Workspace-Id`, so a workspace's admins read and switch that workspace's connections and its own GitHub Issues
  source, never the deployment's) and its own progress. The
  prerequisites step shows the scope's own facts (GitHub connected through an App, and which connections; the CI
  attested, and for which connections; the GitHub Issues source and the `voc-agent` label, read automatically from the
  connections, with the link to the scope's Administration → Sources → Source settings card when a token signs it in) apart from each automation's prerequisite checks,
  "Readiness for <automation>, once set up". While an automation names no connection and the deployment has one it
  could use, its readiness is asked of that connection (the readiness preview), so the two never contradict each
  other. It finds each automation by the seed its agent names (`seed` in `GET /agents`, 8.00.00: `issue-triage`,
  `bug-fixer`, `feature-builder`; never editable), so a renamed one is found too, then by its seeded name, then a Bug
  fixer or Feature builder by what it works on. An agent seeded before 8.00.00 gets its seed from its marker at the
  next admin listing.
- **The progress** is the person's choices only: `GET /agents/engineering/setup` →
  `{steps: {<step>: pending | skipped | done}, intro: unseen | started | skipped, revision, updated_at, updated_by}`,
  and `PUT` `{revision, steps?, intro?}`, which changes only the steps it names, from the revision read (409 once
  another administrator saved since). One voc-agents row, `SETTINGS#engineering_setup` / `config` (the deployment's; a workspace's own,
  `WS#{ws}#SETTINGS#engineering_setup`, behind the projects seam), written with a
  create-only `LOG#<at>#<n>` row (who, when, what changed) in the same transaction, as the hard cap's
  (D1, D4; `lambda/shared/agents_engineering_setup_routes.py`). Administrators acting for themselves only (403 for
  anyone else, a delegated credential included), 404 while the module is off. A detected step is done whatever was
  chosen; only the last step is marked done by hand.
- **The first visit.** While nothing is set up (no GitHub connection, no engineering automation enabled) and no
  choice was made, Automations' Engineering group offers **Start the setup guide** or **Not now**. The choice is the deployment's,
  so another administrator is not asked again; **Setup guide** stays one click away.

### Readiness before Enable

An engineering automation's readiness (`GET /agents/engineering/readiness?automation=<agent id>`; every check, what it
reads and its fix: [autonomous-engineering.md](autonomous-engineering.md#readiness-75000)) answers `{subject, ready,
checks: [{id, status, detail, fix, docs, required}]}`, `status` `pass`, `fail`, `warn` or `unknown` (a read the server
could not make, never taken for a pass). The **required** checks are what a run truly needs: the connection, the CI
attestation, an image for the language, Bedrock access to the flow's models, the budget and the enabling
administrator's stored way of working. The others are advice.

- **Where it shows.** The Set up dialog, the agents list's card (folded under its summary: a set-up, disabled agent
  keeps its card while a required check does not pass), the Enabled switch on an agent's page and the setup guide
  show each check passed, failing, with a warning or unknown, whether a run needs it, what the server found, its fix
  in the server's words and its doc link (a repository doc or an https address; anything else is not linked). The
  way-of-working check also links to Administration → Privacy & access → Users (the person's editor), where the administrator sets
  AI-driven: the agents fix, push and open the pull request, and a person approves and merges it on GitHub.
- **The Set up dialog reads the readiness of its selection**:
  `GET /agents/engineering/readiness?automation=<agent id>&connection=<id>&language=<language>` answers for the agent
  as if it were set up with the connection and language selected, read-only (nothing is saved; 400 for a connection that is not stored or was removed, or a
  language with no agent image), and the dialog reads it again whenever either changes. So on a first set-up the
  connection's App installation, CI attestation and branch rules, the Issues source and the language's image are
  those of the selection, never the stored agent's empty settings. The dialog fits the window: its checks scroll
  between the title and **Cancel** and **Save and enable**, which stay in view; the summary line (Failing · Unknown ·
  Warnings · Passed) heads them, the checks that do not pass come first (those a run needs first) and those that
  passed are folded under one line.
- **Enable waits** while a required check does not pass, an unknown one included; an advisory check never holds it.
  In the Set up dialog only the budget, which the dialog saves itself (and checks as you type), does not hold its
  **Save and enable**: it is checked again by the Enable after the save; every other required check, the way of
  working of the administrator enabling it included, holds it for the selection. An Enable the server refuses answers
  409 `{error, checks}`, and the dialog or the switch shows those checks. A readiness that cannot be read is said so,
  and Enable stays the server's to refuse.

### Template updated

A role's skill (Agents → Skills) is made from its bundled template (`voc-datalake/templates/orchestration/agents/
<role>/`). A role's history (`GET /agents/engineering/skills/<role>/versions`) names it, `template: {version, label,
newer}`, `newer` when the scope has versions and none was seeded from a template this recent; Skills then shows
**Template updated (vN)** on the role's panel.

- **Show what it changes** reads `GET /agents/engineering/skills/<role>/template?connection=` →
  `{template, current_version, record, diff}`: the template's record and its diff against the version the scope runs
  (its own current one, else the shared skill's), shown as a version's diff is (instruction lines and examples added
  and removed, tools, the model and the harness); 404 for a role with no template.
- **Adopt as a proposal** (`POST …/skills/<role>/template/adopt?connection=` `{expected_current, template_version}`,
  409 when either moved since the screen read them, or when that template is proposed or accepted already) makes the
  template a new version proposed by the administrator who pressed it, on the version the scope runs (provenance
  `template`, `engineering/skills/actions.py` `adopt_template`). It runs only once an administrator accepts it in the
  role's history, like any proposal; nothing is ever adopted or accepted by itself. Both routes are an administrator's
  acting for themselves (403 otherwise, an MCP credential included), 404 while the module is off.

## Registry

For administrators where the engineering agents are on. The Registry is the catalogue of the building blocks a flow is
made of: every role's agent card, the cards administrators make from a skill, and, as a filter of the same tab
(**Agents | Quality gates**, `/agents/registry/gates`), the quality gates. It is the app's own: nothing is
published to AWS Agent Registry (no client, no grant). Routes: `lambda/shared/agents_engineering_registry_routes.py`,
the views and the card store in `lambda/engineering/registry/`; the web app's pages in
`frontend/src/pages/Agents/Registry/`.

- **A role's card** (`GET /agents/engineering/registry?connection=&month=` → `{month, connection, cards}`), composed on
  the server for the scope (the shared skills by default, or a connection's): the role's bundled template (purpose,
  harness, inputs and outputs, caps, trust, eval cases; its version, label and digest); the skill the scope runs (the
  scope's current version, the connection's own else the shared one, or the template: `skill {source, label,
  version, status, provenance, template_version, template_newer}`, the last one Skills' "Template updated"); its model
  and tools (the running skill's); `gates {packs}` for the gate runner and the final go (the packs they run); the
  scorecard of the running label over its latest runs on the connection (none for the shared scope: a scorecard is a
  connection's); the month's spend by role (`spend {month, usd, tokens_in, tokens_out, microvm_seconds}`, the ledger's
  agents `<role>-<n>` summed); and `node`, the agent step the Flows palette drops (`{role, skill_version: latest}`;
  none for the coach, Learn's card, which is never launched). `kind: role`. **The contract**: every role has a card
  whose id is the role, so a step that names only a role resolves to it. A flow belongs to no connection, so
  `?connection=<id>` answers that connection's skill head (its own current version, else the shared one), and without
  it each card answers the shared head plus `heads_by_connection` (`{<connection>: {source, own, label, connection,
  version}}`, for every stored connection: `own` false where it runs the shared skill or the template).
- **Create from a skill** (`POST /agents/engineering/registry/cards` `{from_skill: {role, connection?, version},
  slug, purpose, title?, model?, caps?, expected_version?}` → 201 `{card}`): a card of the role (`base_role`) on one
  of its ACCEPTED skill versions, in the scope named. Its id is `<role>-<slug>`; its model, tools and harness are the
  skill version's, read when it is made (the model one of `ALLOWED_MODEL_IDS`, a `model` given must be it, the tools
  a subset of what the role may have, `role_specs`), so a card says what runs; its caps, recorded with it, are each
  at most the template's. 400 for a body off its shape, 404 for a version the scope does not have, 409 for a
  proposal (not accepted), a model or a tool off its rule, a slug already taken (without `expected_version`) or a
  card that moved since the version named. `kind: card`, with `node` `{role: base_role, skill_version: 'v<n>',
  model, card: '<id>@v<version>'}`.
- **A card** (`GET …/registry/<card>` → `{card, versions, events}`): a role's card (no versions), or a card made from
  a skill at its current version, every version newest first and who made each.
- **A role's model** (`PUT …/registry/<role>/model` `{model: <choice> | null}` → `{role, model_choice, updated_at,
  updated_by}`): the model a launchable role runs on in this deployment (`auto`, `opus`, `sonnet`, `haiku` or a model
  id; null for its default), saved with its history row; a run's start records it
  ([autonomous-engineering.md](autonomous-engineering.md#choosing-the-model-75800)). 404 for a role that is not
  launched, 400 for a choice off its shape or a Bedrock model the deployment does not grant and price.
- **Storage** (voc-engineering, D1/D4 as for skills; `<scope>` is `default` or the workspace's id):
  `WS#<scope>#AGENTCARD#<id>` / `HEAD` (the counter, the current
  version), `VER#<n>` (the card's record, `voc-registry-card/1`, create-only), `LOG#<n>#created` (who and when,
  create-only), and the listing's `WS#<scope>#AGENTCARD#_list` / `CARD#<id>` (the current record), written in one
  transaction. Nothing is deleted. The Agents API's role writes these partitions only (PutItem, UpdateItem,
  ConditionCheckItem by `dynamodb:LeadingKeys`, beside the skills').
- **In a flow.** A step from a card is an agent step whose `params.card` names it (`<card>@v<n>`) and which pins its
  skill version (the card's, never `latest`; the rules and the editor refuse it otherwise). A save checks the card
  is the Registry's and the step carries its role, skill version and model. IAM stays per role: the run launches
  the role on that pinned version, resolved as any pin is (the run's connection's version first, then the shared
  one: autonomous-engineering.md, "Which skill an agent runs"), so a card made from a connection's version is for
  that connection's runs.
- **Quality gates** (`GET /agents/engineering/gates` → `{packs, aliases, own_gate, briefs, runners, defaults,
  stops}`, read only): each pack's steps (every field of its manifest; `messages`, what the gate record says when the
  step does not pass, in the gate's own words: a missing tool, the time limit, an empty check, a failing exit, a
  failed setup step for the later ones; and `looked_at_nothing`, its vacuous-pass rule in words, from its
  `empty_exit_codes` and `expect_output`, or none), its `tools` (the tools whose versions a gate records: the packs pin
  none, a repository's own pins decide them), image pins, registries and briefs; the repository's own gate; the
  owner's briefs (`templates/orchestration/gates/briefs/<id>.md`: the packs each is the source of truth for, its text
  and its digest), from the orchestration bundle's `gates`; who runs a gate that names nobody (`defaults`:
  `gate-runner@latest`, `final-go@latest`); and why a gate stops at a person (`stops`: `check_failed`,
  `looked_at_nothing`, `own_gate_changed`, `review_blocked`, `rounds_used_up`, each with its decision payload, its
  actions, a text key `gates.stops.<code>` and the English words). Each brief there is
  `{id, path, packs, digest, bytes}` without its text (the briefs are 45-156 KB each): **one brief** is `GET
  /agents/engineering/gates/briefs/<id>` → `{id, path, packs, digest, bytes, text}` (404 for none). And
  `?connection=<id>` gives each pack `recorded`: the versions of its tools the connection's newest gate record holds,
  and when (`{tool_versions: {<tool>: <its version's first line>}, run_id, at}`, `at` when its gate runner's task
  recorded it; None for a pack none of whose tools the record names, and for every pack without `?connection=`,
  with `connection` echoed). It reads the runs list of this month and the two before, newest first, each run's
  `META` for its connection (at most 10 of the connection's runs, 100 list rows), their done tasks' gate record keys
  and the record objects: the role's own reads of the table and of `…/_gate/*`, no other grant. A gate runner's
  record carries the versions (`run_gate`'s, kept by the harness: an older image records none).
- **Template sources** (`GET /agents/engineering/templates/<kind>/<id>/source` → `{kind, id, path, text, digest,
  template_version}`, read only): a template's source text as the repository holds it, from
  the orchestration bundle's `sources`: a role's `SKILL.md` (`skill`) or `agent.yaml` (`card`), with its card's
  version, a flow's YAML (`flow`), with its template version, or an owner's gate brief (`brief`, `template_version`
  null). 400 for another kind, 404 for no such template.
- **Who runs a gate.** A quality gate step's `runner` and `final_go` name the gate runner and the final go: the role
  at `latest` or a version (`gate-runner@v3`, which the launch pins), or a Registry card of the role at a version
  (`gate-runner-strict@v2`, checked at the save: a card of that role the Registry has; the launch runs the role's
  current skill for it). Left out, the defaults. The templates set both.
- **Assertions** (`GET /agents/engineering/assertions` → `{checks: [{check, asks, label_key, description_key, args,
  args_schema, kinds, on_fail}], on_fail, default_on_fail, max, roles}`): the closed vocabulary a step's
  `params.assert` takes, each check with what it asks, its text keys (`assertions.checks.<check>.label`, its dots as
  `_`), its arguments and their JSON Schema (`tasks.posted {role, min}`, `review.no_blocking {by}`, `patch.max_lines
  {max}`), the steps it is checked on (`kinds`: `gate.*` on a quality gate, `learn.*` on the flow's Learn, the others
  on an agent or a board) and the `on_fail` it takes there (`fail_arrow` on a quality gate only). A save holds a flow
  to the same rules (`shared/workflow_engineering.py`), and the editor's `engineeringRules.ts` mirrors them. The vocabulary has `tenets.recorded` (a `voc-tenets/1` record of 1-30 tenets, each with an
  id, a title and a statement, held to the record's own rules), on the Tenets flow's draft step.

Every Registry route is an administrator's acting for themselves (403 otherwise, an MCP credential included), 404
while the module is off, 503 when a table cannot be read.

## Paused

An automation that is on can be **paused** by an administrator (`POST /agents/<id>/pause`), and is
then exactly that, not inferred from whether it ever ran: the agent row carries `paused`, `paused_at` and `paused_by`
(answered with the agent), and the heartbeat starts no run of it (no schedule, no new reviews, no threshold, no issue)
until someone resumes it (`POST /agents/<id>/resume`); a run under way finishes, and Run now still runs it. Only an
automation that is on is paused (409 for one that is off); pausing a paused one, or resuming one that is not, answers
it as it is and writes nothing. Turning a paused automation off ends its pause. Each change is audited: a
create-only `LOG#<at>#<n>` row (`paused` or `resumed`, who, when, and `via`: the route, or `disabled`), written in the
same transaction as the agent row (`shared/agents_store.py` `set_paused`). Since 8.00.00 the row is in the agent's own
audit partition, `AUDIT#agent#<id>` (a workspace's `WS#{ws}#AUDIT#agent#<id>`), which the audit-row guard covers, and
names the person by their user id alone, so an erasure has nothing in it to rewrite; the rows written before stay in
the agent's partition (`AGENT#<id>` / `LOG#…`, with the person's username, which an erasure by email still rewrites).
A workspace's export reads both; its hard delete and an agent's delete for good keep the audit partition. A paused Issue triage still
counts as watching its connection, so the Bug fixer and Feature builder on it wait for its triage rather than acting
on untriaged issues. Administrators acting for themselves only; 404 for an unknown or archived agent.

The web app's states: off is **Ready**, on and paused **Paused** (its one action **Resume**), on **Enabled**;
Pause and Resume are also in the automation's ⋯ menu, on its row and on its page.

## Triggers and budgets

| Trigger | Fires when |
|---|---|
| `new_reviews` | ≥ `min_new` in-scope reviews since the agent's cursor, and `cooldown_hours` have passed; an engineering agent counts only those of its kind (`dimensions.feedback_type`) |
| `schedule` | every 12 h / 24 h / cron, in the agent's timezone |
| `threshold` | `count` reviews per category or subcategory within `window_days` (the aggregator's `METRIC#daily_category#{cat}` and `METRIC#daily_subcategory#{cat}#{sub}` rows); with `scope.sources` (8.00.00) only the scope's sources, per category or per subcategory (below); an engineering agent with none of its kind in the window skips (`no_bug_reports`, `no_feature_requests`) and its baseline moves on |
| `github_issue` (engineering agents with a GitHub connection) | an open issue of the connection's repository, ingested by the [GitHub Issues connector](github-issues.md) within `lookback_days` (1-30, default 7), classified as the agent's kind (or triaged as it, `requires_triage`; any kind for a `triage` stage) and in scope, that may start a run (below); at most one such trigger per agent |

`scope.sources` (any agent): the `source_platform` ids its reviews must come from, at most 20 (none: every
source). Every step of a run reads exactly the scope (8.00.00, `agents/nodes/base.py` `scope_selection`): the
aggregate sends `GET /feedback` its sources (a comma list) and, for a category the scope narrows to some
subcategories, those subcategories only; the persona, research and document jobs get the sources and the
`subcategories` pairs (`[{category, name}]`, `shared/subcategory_scope.py`, a document's `feedback_subcategories`),
which their read applies to every review, so a subcategory scope never reads its whole category.

**A `threshold` with `scope.sources`** (8.00.00, `agents/heartbeat/sourced_threshold.py`) counts only those sources,
from the aggregator's per-source counters summed day by day over the scope's sources, in the deployment's keys or the
workspace's (`WS#{ws}#METRIC#…`), exactly as the category and subcategory counters are read without sources:

- a category bucket from `METRIC#daily_source_category_sentiment#{source}#{cat}#{label}` (one row per source and
  sentiment label), summed over the four labels;
- a subcategory bucket (`per: subcategory`, or a subcategory the scope names) from
  `METRIC#daily_source_subcategory#{source}#{cat}#{sub}` (one row per source, no sentiment split; the owner's decision
  of 2026-12-27).

Each tick reads at most 800 of these partitions per agent: a category bucket costs four per source, a subcategory
bucket one (20 sources and 10 categories, or 20 sources and 40 subcategories). The buckets past that are not read,
logged, and counted in the run's `trigger_detail.unread_buckets`. A trigger without sources reads the category and
subcategory counters as before.

Both per-source families start with 8.00.00. A day before the scope's `METRIC#meta` / `source_counters_from` row (one
row for both families; the
day after the aggregator first counted after the deploy; lowered by `rebuild_aggregates.py` run with no `--to`,
[processing-pipeline.md](processing-pipeline.md#rebuilding-aggregates-for-a-window)) holds only what was counted since.
A count that reaches back before it still fires once it crosses (a partial count crosses only when the whole one
does), and the run's `trigger_detail` records `counts_start: <date>` beside `bucket`, `count` and `sources` (with no
row yet, tomorrow's date: no day is whole). Once the operator's rebuild covers the window, the field no longer appears.

**`github_issue`** (`agents/heartbeat/issues.py`): `{label, trusted_authors, lookback_days}`, label `voc-agent` by
default. The heartbeat reads the agent's own scope's `CHANNEL#issue` partition of the feedback table's channel index (the
deployment's, or the workspace's inside one), items
first ingested within the look-back, newest first, at most 500 a tick. On a **public** repository (a connection that
does not say `repository_private`) only an issue carrying the label starts a run: anyone may open an issue,
only a maintainer labels one; the label is then mandatory (400 when empty). On a private repository the label, else,
with `trusted_authors`, an issue by the repository's `OWNER`, a `MEMBER` or a `COLLABORATOR`, else (no label set) any
issue. **One run per issue, ever**: the run takes the issue's claim (`ISSUE_RUN#<scope>` / `<owner/name>#<n>`, for every
agent of the scope; `<scope>` is `default` or the workspace's id) in its start's own transaction, so two ticks or two agents never start the same issue; a start refused later
keeps the claim (it is never retried), and only an administrator's Run now `{issue}` reruns one. The oldest unclaimed
issue starts first. A label added after the look-back has passed is not picked up (the item's time is its first
ingest), by design (the owner's decision of 2026-12-26): an administrator starts that issue's run with Run now
`{issue}`.

**Stages and the triage**: a `github_issue` trigger may also say `stage` (`act`, the default, or `triage`)
and, on an act trigger, `requires_triage` (`bug` for an agent of `feedback_type` `bug`, `feature` for one of
`feature_request`; 400 for any other pairing). A **triage** trigger (the seeded Issue triage automation's) takes any
kind of issue (its run decides the kind; the label rule and the scope hold as above) under a claim of its own,
`ISSUE_RUN#<scope>` / `<owner/name>#<n>#triage`, beside the act claim, so triaging an issue never keeps the Bug fixer
or the Feature builder from it; its run's goal asks for the triage (kind, severity, priority, the code involved, the
acceptance criteria), and its understander records it (`write_triage`, `voc-triage/1`), comments it and labels the issue
(`voc-triage/<kind>`, `voc-severity/s<n>`: the broker's `label_issue`, those labels only). At that run's end
voc-engineering-runtime copies the record to the issue's **trusted row**, `ISSUE_TRIAGE#<scope>` / `<owner/name>#<n>`,
create-only (a rerun's later triage is kept out). An **act** trigger with `requires_triage`, while an enabled agent with
a triage trigger watches the same connection, takes an issue only once that row says its kind (whatever the item's
`dimensions.feedback_type`); with no triage agent enabled there it keeps the rule above (the agent's kind). The GitHub
labels are informative only: a `voc-triage/*` label never stands in for the row. A Run now `{issue}` of a triage agent
triages the issue under the triage claim.

The heartbeat (EventBridge every 15 minutes) evaluates triggers. Limits: one active run per agent, at most 2
**scheduled** runs per agent per day (an engineering agent: 0-5, default 1), a per-run model-call cap (150 by default)
and a monthly cap. **Run now** is unlimited and does not count against the daily limit. An agent with no owner to
run as skips (`no_owner`), and a run active for more than 24 hours is failed as stale (an engineering agent's lock
follows its engineering run instead). Each tick first reads the migration's freeze and cut-over mark from
voc-workspaces ([the scheduled jobs](multi-workspace.md#quiescence)): while the freeze is set, the tick wakes no agent;
once the mark stands, it skips the deployment's own agents. Each tick also wakes the product agents of every
workspace that has one turned on, from the `AGENTS_ON` registry row in voc-agents (`shared/agents_on.py`), never a
scan.

## Workflows

A workflow is a versioned JSON definition (`schema: 'voc-workflow/1'`): nodes, edges and declared loops, edited on
a free-form canvas (React Flow) with save / save-as / import / export, KiroCrew-style revisions and `derived_from`
lineage. Validation: one start, a reachable end, no orphan nodes, cycles only inside declared loops, `max_rounds`
1–5, ≤ 60 nodes. Built-in template `wf_default` "Reviews → Prototype": aggregate the reviews, choose or create the
project, personas and research, the PR/FAQ until the personas agree, then (8.00.00) **Write the PRD** from it (the
methodology's order, PR/FAQ → PRD → prototype: the PRD step selects the run's PR/FAQ, so its methodology block does not
say "not selected"), the prototype from both, its persona review loop, the final review (which reads the PR/FAQ, the
PRD and the prototype whole within the reviewing model's window budget, `lambda/shared/prompt_budget.py`, and is told
when one goes on past its share, so a clipped document is not judged truncated; the prototype as its HTML source with its
CSS, scripts left out, beside the workspace's design system, so its design-system check can compare colours, fonts and
tokens: `agents/artifacts.py` `design_source`; a persona panel still reads what a person sees) and the hand-off. A workflow copied before 8.00.00 (every agent's own copy, Autonomous Product's
in each workspace included) keeps the steps it was copied with: add the PRD step in its editor, between the PR/FAQ's
review (`agreed`) and the prototype. Persona agreement = mean score ≥ 4 and no
blocking objection; after max rounds the run ends `needs_human`.

Building a workflow by hand (the built-in can be rebuilt from an empty canvas, pinned by
`WorkflowEditor/rebuildBuiltin.test.ts` and `e2e/tests/s2-workflow-rebuild.spec.ts`):

- **Clear canvas** empties the draft; the palette adds a step (drag, or click / Enter) and selects it.
- **Arrows.** Drag handle to handle, or use **Add arrow** in the source step's settings (target + condition). An
  arrow's condition is what its source step reports: `agreed` / `not_agreed` out of a persona review, `pass` /
  `fail` out of a final review, otherwise none ("Always", the default path). A **custom step** (`custom_llm`)
  reports no verdict, so it offers no pass / fail arrows and cannot be the reviewer of a `review_pass` loop; a save
  or `POST /workflows/validate` with a `pass` / `fail` arrow out of one is refused (400, the error names the step).
  Older saved workflows may still hold such arrows. They are read the way the runtime always
  treated them: the `pass` arrow becomes a plain arrow, and a `fail` arrow or a `pass` arrow beside a plain one (both
  never taken) is dropped, so those workflows keep running unchanged and re-save cleanly. Edit a condition on the
  arrow or in the step's "Arrows out".
- **Loops.** A step joins a new or existing loop from its settings ("Add to loop"), or select several steps and
  "Group as a loop". Click a loop's frame label on the canvas (or Tab to the frame and press Enter) to set its
  exit condition (`persona_agreement` / `review_pass`), max rounds (1–5) and member steps.
- **Loop rules** (`shared/workflow_loop_rules.py`, mirrored by the editor's `graphRules.ts`). A loop repeats until
  its **review** passes: every persona review in a `persona_agreement` loop, every final review in a `review_pass`
  loop (a persona review never counts a `review_pass` round, so it is not that loop's review). A save or
  `POST /workflows/validate` refuses, pinned to the step:
  - a loop without its review — "loop {n} repeats until persona agreement but contains no persona review" /
    "loop {n} repeats until a review passes but contains no final review";
  - a review with no passing arrow out of the loop — "this review needs an 'agreed' arrow that leaves the loop"
    (`pass` for a final review) — or no failing arrow back — "this review needs a 'not_agreed' arrow that stays
    inside the loop" (`fail`);
  - a passing arrow back inside — "an 'agreed' arrow must leave the loop" — or a failing arrow out — "a
    'not_agreed' arrow must stay inside the loop";
  - an unlabelled arrow out of the review — "label each arrow of this review 'agreed' or 'not_agreed'" (it is taken
    on every outcome, so the loop would go round until the 120-step limit);
  - an arrow from any other loop step to a step outside the loop — "only the loop's review can leave the loop"
    (it would run beside the loop as a fan-out).

  The runtime never re-validates a stored definition (`agents/graph.py` refuses only what it cannot walk), so a
  workflow saved before these rules keeps running exactly as before; it must satisfy them the next time it is
  saved. Duplicating one (`POST /workflows/{id}/duplicate`) validates the copy, so fix it first.
- With nothing selected the panel shows the workflow's name, description and an outline that selects any step or
  loop, so every setting is reachable from the keyboard.

### Shared flows: Used by

Several automations may run one flow, so editing it from one automation's page changes every one of them from its
next run. The server says so and asks first, and the web app shows it: the library's "Used by" line, the editor's
banner naming the other automations, and a confirmation before Save:

- **Used by.** `GET /workflows/<id>` and the library's list (`GET /workflows`) answer each flow's `used_by`:
  `{automations: [{agent_id, name, kind, connection, language}], flows: [{workflow_id, name, revision}]}`. The
  automations that run it (`kind` `engineering` or `agents`; an engineering one's connection and language), by name,
  archived ones left out, and only those the caller may see (an engineering automation is an administrator's; a
  product one is read by its category scope, as the agents list is); and the saved flows whose current revision calls
  it (`call_flow`), each with the revision of it that it pins.
- **The guard.** `PUT /workflows/<id>` of a flow other automations run (any in `used_by.automations` but `agent_id`,
  the automation whose page the edit comes from, when the body names it) needs `confirm_shared: true`; without it the
  answer is 409 `{code: shared_flow, used_by}` (the same shape) and nothing is saved. A flow nobody else runs saves as
  before. A rename changes no step and needs no confirmation; a flow that calls this one pins its revision
  (`call_flow`, autonomous-engineering.md), so a save never changes its callers and never needs confirming for them.
- **A flow's inputs**: an engineering flow may declare what a run of it takes, `definition.inputs`
  (`{<name>: {type, max?, required?, description?}}`, at most 10; the templates declare theirs: `issue`, `triage`,
  `feedback`, `prd`, `pull_request`), kept with the definition and answered by `GET /workflows/<id>`; a call of it may
  name only those (`call_flow` `inputs`).

### Engineering flows (`voc-workflow/2`)

The engineering agents' flows are workflows too, with `schema: 'voc-workflow/2'` (`shared/workflow_engineering.py`
holds their steps and rules; `shared/workflow_schema.py` validates both kinds). An engineering flow has `start`, `end`
(an end with `status: needs_human` is the human decision point) and the engineering steps: `agent` (`role`,
`skill_version`, `model`, `budget_share`), `map` (`shard_by`, `shard_cap`) and `reduce`, `board` (`posters`,
`claimers`, `until`), `quality_gate` (the gate's own settings: `max_rounds`, `packs`, `final_go_model`, `reviewers`),
`plan_check` (`reviewer`, `planner`, `max_rounds` 1 to 3), `learning_loop`, `self_improvement`, `memory` (`mode`,
`scope`, `limit`), `stop_at_pr` and `call_flow` (another saved engineering flow at a pinned revision, `wf_<id>@<n>`,
expanded into this one before the run starts, `shared/flow_expand.py`). A save or
`POST /workflows/validate` refuses, pinned to the step: a setting off its range; a map that does not meet exactly one
reduce on every way out (a way to an end without one would leave its shards unreduced), or a reduce with no map; a
quality gate or a plan check without its `pass` (GO) and `fail` (NO-GO) arrows, or whose `fail`
arrow does not go to a human decision point; a label on any other arrow; a learning loop that is neither last nor
right after a board; self-improvement that is neither alone in its flow nor last; an arrow out of a stop at PR; agents'
budget shares above 1 in all; and a committer or PR author (an agent, or a board's claimers) whose work can end
anywhere but a stop at PR or a human decision point. There is no merge step. An engineering flow declares no loops (its
board does the repeating) and holds no agents step; an agents workflow holds no engineering step.

An engineering flow may carry `budget: {monthly_usd}`: what its runs may spend in a calendar month (UTC),
in dollars and cents from 0.01 to 100,000 (more decimals are refused, not rounded, so the amount approved is the
amount kept; else 400, and 400 on an agents workflow; the editor's Monthly budget field
under the flow's description, empty for none; leave `budget` out for none, never `null` in the assistant's draft). It
is recorded with the flow. A run started with it (`POST /agents/engineering/runs`, below, which reads it from the
stored flow, never from the request) says so in
its conversation as its flow's month passes 80%, 100% and every further 50% up to 1,000%
(docs/autonomous-engineering.md, Cost),
its session time and each model's tokens at its price; it
stops nothing unless an administrator turns the hard cap on (`PUT /agents/engineering/settings`): then a run's first
start is capped at what is left of the month (less what its live hard-capped runs hold: runs started at once never
pass it together, 8.00.00), or refused when nothing is. A flow saved without one reads and saves as before. Only a signed-in administrator saves a workflow
(a delegated credential, an MCP token or an agent, gets 403), so the assistant changes a budget only through its
`create_workflow` and `update_workflow` cards, which say it in dollars ("Monthly budget set to $80.00", "Monthly
budget: $50.00 → $80.00", or removed) for the person approving it; a duplicate keeps its source's budget.

The two kinds never mix in one run: an agents workflow's agent runs no engineering flow (`POST`/`PUT /agents` refuse
one), and an [engineering agent](#engineering-agents) (one with `engineering` settings) runs only an
engineering flow, through the engineering runtime, never the agents' one; a saved workflow keeps
its kind (a save of the other kind over it is refused: save it as a new workflow), and the agents' runtime refuses a
`voc-workflow/2` definition. `GET /workflows` lists both kinds, each with its `kind` (`agents` | `engineering`): the
editor opens either, and an agent's workflow picker offers the agent's own kind only. An engineering flow is a
definition, like any workflow: one already saved opens and saves in every deployment, a new one (`POST /workflows`: New, the
editor's Save as, an imported draft saved as new; and the assistant's `…/duplicate`) is created only where the engineering module is on (409 elsewhere,
on the server, whoever asks), and it runs only there. The library has **New workflow** (an agents workflow) and, only where the module is
on (`config.json` `features.engineering`), **New engineering flow**; an engineering flow's palette shows **Engineering** (with Start and
End), its settings panels set each step's settings (no step role and no loops: its board does the repeating), and its
graph rules are mirrored as you edit (`WorkflowEditor/engineeringRules.ts`, held to the
server by the shared fixture `frontend/src/test/engineeringFlows.json`). The AI assistant drafts one too, with its
workflow tools (`validate_workflow`, then `create_workflow` or `update_workflow` behind an approval card), and the
web app's card for a new one checks the module too, before the server does (one already saved is changed anywhere,
as in the editor).

**The default engineering flows.** Six templates are compiled from `voc-datalake/templates/orchestration/flows/`
into the orchestration bundle (`templates/orchestration/bundle.json`, the one committed copy), which the web app
imports and the server reads (a CDK synth copies it into each Lambda's `shared/` folder; read by
`shared/engineering_templates.py`), every one validated by
the server's own rules in `shared/test/test_engineering_templates.py`: Understand the repository, Tenets, Issue
triage, Bug hunt and fix, Feature from an issue or a PRD and PR review ([docs/autonomous-engineering.md](autonomous-engineering.md#how-the-agents-work-together)).
`GET /workflows/templates` lists them, each with its `template_id`, `name`, `description` and `definition`, for an
administrator (403 for anyone else, a delegated credential included) where the module is on (404 elsewhere). A
template is never stored and there is no "create from template" route: a copy is created by `POST /workflows` with
its definition, so it gets that route's validation and its 409 where the module is off. In the library, beside
**New engineering flow**, **Start from a template** lists the six with their descriptions; choosing one opens the
editor on an unsaved copy of the server's definition (`/agents/workflows/templates/<template_id>`, read with
`GET /workflows/templates`, named and described in the person's language), with no Save as, Reset or History until **Save** creates it and opens it on its own page.

### An engineering run: monitor, board, conversation, reports

Where the engineering agents are on (the Agents API's `ENGINEERING_AGENTS=on`, with their table and workspace bucket), the Agents API
lets an administrator acting for themselves read a run and act on it (403 for anyone else, a delegated MCP or agent
credential included, like a run's decision; 404 for an unknown run, and for everyone while the module is off). The
one exception is the global MCP server's engineering tools: a write token minted by an administrator who still is one
may list runs, read a run and its retrospective, steer a run's orchestrator and ask for a Run now that waits for an
administrator's confirmation, and nothing else ([docs/mcp.md](mcp.md), "Engineering runs"). The web app's AI assistant answers "what is agent X doing" for an
administrator with `get_engineering_run {run_id?, agent?}` (read only, the run on screen by default: the run and each
agent's status, task, step, why it looks stuck and recent tool calls, live agents first, the agents' words passed to
the model as data), through these same routes and gate (in a plan, only a think step whose approver the conductor
re-checks as an administrator before the step, as with the assistant's other admin-only reads). "Refresh the knowledge pack" through the assistant:
`propose_knowledge_refresh {connection, commit?, language?}` (administrators) only proposes, as a card naming the action,
the repository connection, the commit (or the default branch's head, whose full id the administrator enters on the card),
the saved Understand flow and an estimate of the minutes and cost; only an administrator's Approve starts the flow, with
`POST /agents/engineering/runs` in that administrator's own session (the same gate: anyone else and a delegated credential
get 403; the run records who started it), never the model and never a plan step; with no Understand flow saved, the card's
Approve saves one from its template and starts nothing ([autonomous-engineering.md](autonomous-engineering.md#how-the-agents-work-together)). An administrator starts a run from a saved engineering flow's page (**Start a run**:
the repository connection, the commit, the language and the goal, checked as the server checks them; for a flow that
reviews a pull request, the pull request's number in place of the commit and no issue, since 8.00.00:
[The PR review flow](autonomous-engineering.md#the-pr-review-flow)) or with
`POST /agents/engineering/runs` (below); the run's workspace then opens on it ([The run workspace](#the-run-workspace)). The web app's page for a run is `/agents/engineering/<run_id>`:
its flow (the run's own copy, as its start wrote it, each step lit as the conductor reads it: done, under way, waiting at a
person, not run yet; for a run without a copy, the steps its agents are on: [autonomous-engineering.md](autonomous-engineering.md#the-flow-a-run-follows)),
its agents' sessions, and the inspector's Board and Reports (the reports by
level, goal first; the one chosen shows its latest version's Markdown, rendered as Markdown only, with a picker for
the earlier versions). On a run that has not ended, an administrator always has **Stop** (Stop has the agents
save a checkpoint, then ends the run, at once when no agent has a session to save; its menu holds "Stop now, without
saving", which asks first; "Stopping…" while the agents save), and acts from the page: Pause or Resume (one toggle by the
run's state), Save a checkpoint (⋯), each agent's Stop and ⋯, steering and answers. Its Board tab is read only: a person acts on no task from it (their actions' `task.*` events would go out from the
API's source, which the bus takes only steering and answers from).
The reads work wherever the module is on. Each action reaches the run by its own path, and the page
shows each control from its own flag: steering and answers over the bus, which the stack names to the Agents API with
a grant held to those two types (`steer_available`); the signals and the Stop through the start function, which the
stack names and grants (`signals_available`, `stop_available`: [autonomous-engineering.md](autonomous-engineering.md#run-controls-reach-the-agents-75102)). All of it works in every
deployment with the module on, a page whose last read failed included (the page keeps its last good read and its
controls, says "Couldn't refresh" with a Retry, and polls on with a backoff; only a 404 stops it).

| Method | Path | Answers |
|---|---|---|
| POST | `/agents/engineering/runs` `{workflow_id, connection, commit, language, goal, issue?, model?}` | an administrator acting for themselves starts a run of a saved engineering flow: each field checked (a saved `voc-workflow/2` flow, else 400; a connection's short id, 1 to 63 letters, digits or `-`; a full commit id of 40 hexadecimal characters, kept in lower case; a language with an agent runtime, `java`, `node`, `python` or `rust`; a goal on one line of 1 to 500 characters, credential-shaped text redacted; an optional `issue`, the number of the issue the run starts from, a whole number from 1 to 2,147,483,647, recorded on the run's META as given with its address on the stored connection's host, labelled unverified ([docs/autonomous-engineering.md](autonomous-engineering.md), "The run's issue and pull request"); an optional `model`, one model for every role of the run, as Run now's (a named choice or a model id; 400 off its shape, or for a Bedrock model this deployment does not grant and price while a role runs on the native harness), recorded on the run's META as `model_choice` and kept by a Resume or a Restart ([docs/autonomous-engineering.md](autonomous-engineering.md#choosing-the-model-75800)); any other field 400, so the request sets neither the budget, the caps, the repository nor the actor). The API mints the run's id (a ULID) and invokes the start function (`ENGINEERING_START_FUNCTION`, voc-engineering-start: the runtime's code, which takes `start_run` and refuses every other action; the API's role may invoke it and never the runtime itself) with the stored flow's monthly budget, a task cap of 100, the deployment's cost cap (`-c engineeringRunCapUsd`, 50 USD by default; with the hard cap on, the runtime keeps the smaller of it and what is left of the flow's month) and token cap (`-c engineeringRunTokenCap`, 10 million by default), the stored connection's repository (`owner/name`, or GitLab's project path) as the run's `repo` and its default branch as the run's `default_branch` (400 for a connection that is not stored), with an `issue` the connection's host too, and the person as the actor (`started_by` on the run and its `RUNLOG#` row: who and when, D4). The start function writes the run, switches the supervisor's rule on and hands the coordinator's launch on to voc-engineering-runtime (`launch_coordinator`, asynchronous; a launch that fails sends the run to a person), so the API answers 202 `{run: {run_id, status, workflow_id, started_by}}` as soon as the run is written. The runtime's refusals, all before anything is written, are 409 in its words (no image for the language in this deployment, the hard cap with nothing left of the flow's month); a read the start needed that failed (the hard cap's setting, the flow's month total) is 503 "start the run again" (nothing written); any start that wrote or may have written its run is 503 naming it, with `run_id` beside the message (a failure once the run is written: the rule, the hand-on, a launch under way; a failure whose read back of the run failed too; a failure of an unknown kind; no answer within 25 s; a dropped connection): open its monitor, never start another, and the dialog offers **Open the run** with Start kept off; only a start known to have written nothing (its write failed, the function never reached or refused by the service) is 503 "start it again". The web app's flow page has **Start a run** (administrators, with `features.engineering`), which opens the new run's monitor. No MCP tool |
| GET | `/agents/engineering/{run_id}` | the run monitor (`lambda/engineering/monitor.py`): the run (goal, repository, flow, status, times, messages numbered), and each agent as the supervisor last saw it (its session row in the run's partition of the engineering table, `WS#<ws>#RUN#<run>` / `AGENT#<agent>`: role, task, status, continuation, step, session state and age, heartbeat age, last progress, why it looks stuck, its recent tool calls, session-seconds, tokens in and out per model), with the totals per model and for the run, and the run's flow budget (`run.budget`: `{monthly_usd, alert_percent, alert_month}`: the highest level this run saw its flow's month pass, until it ended; null for no budget), and the flow it follows (`run.flow_definition`, the run's own copy, which the page draws; `run.flow_revision`, `run.flow_copied_at`, `run.flow_steps` `{<step>: <status>}` and `run.flow_outcome` `{outcome, at, reason}`, from the run's own copy and the conductor; all null for a run started without a flow), and the issue it was started from (`run.issue` `{host, number, url, verified}`) and its draft pull request (`run.pull_request` `{host, number, url, head, base, superseded}`, `superseded` the earlier numbers on the same branch; GitLab's merge request), each null for none and read back only when its address is the run's repository's own on its host's own domain; the page links them in a new tab; and `reactions`: the latest read of people's reactions on the host to that pull request (null for none; its state, the reviews and comments kept by the trust filter, each body plain text, the counts, each reviewer's latest state, a revert, people's commits after the merge (`edits_after_merge.people_commits`: no bot's, no agent's), what was dropped, when and who asked (`schedule` or `human:<subject>`): docs/autonomous-engineering.md, "People's reactions on the host"). |
| POST | `…/reactions` `{}` | an administrator acting for themselves asks for an ended run's reactions to be read now (the run monitor's "Read reactions now", behind a confirmation): 202 `{reactions: {status: 'asked'}}`, the read handed on and shown once recorded; 409 while the run has not ended; 429 `{error, retry_after}` when this run's read was asked for in the last 60 minutes (a hand-on that failed releases its ask); 503 when the read could not be handed on; 403 for anyone else, a delegated credential included; 404 while the module is off or for an unknown run |
| GET | `…/board`, `…/conversation?after=&limit=`, `…/reports`, `…/reports/{level}/{subject}?version=` | the task board with each task's history (and, in a run that follows its flow, the step it was posted for, `flow_step`, and the map's shard it works on, `shard`; null for none), a page of the conversation, the report index, one report (each conversation page reads the 20 below `after` again, then at most `limit` above it, and moves on to its last seq: keep each message once by `seq`) |
| POST | `…/stop` `{now?, confirm?}` | an administrator acting for themselves stops the whole run, through the start function's `stop_run` (`ENGINEERING_START_FUNCTION`; neither the runtime nor the bus is needed here), whatever its agents are doing, a run waiting for a person with no session included. A Stop has the agents with a session save a checkpoint and stop (the Shut down signal, handed on to voc-engineering-runtime), answered `status: stopping`, and the run ends once none has a session left, or 10 minutes after the request at the latest; with no agent that has a session it ends at once (`stopped`). `now: true` with `confirm: true` ends it at once without a checkpoint. Ending it writes META `stopped` with its `RUNLOG#` row (the person and how), closes every task that has not ended (`failed`, a `stop` history row naming the person: never an agent's failure for the coach), runs out its launch holds and ends its sessions; the issue's `ISSUE_RUN#` claim is kept (one run per issue, ever). While it stops the run launches no agent and takes no Resume. Answers `{stop: {status, mode, tasks_closed, saving, already, fell_back, agent_run}}`: `agent_run` is the engineering agent's run, ended at once once the run has (`{agent_id, run_id, ended}`; null for a run no agent started, or still stopping). Its record is the run's `RUNLOG#` row; nothing is said on the bus. 409 for a run that has ended; 503 when the start function cannot be reached or is not named (send it again: every step is idempotent); 403 for anyone else, a delegated credential included; 404 while the module is off or for an unknown run |
| POST | `…/signals` `{signal, task_id?, attempt?, note?, confirm?}` | `save`, `pause`, `resume`, `shutdown` or `stop_now` (no checkpoint: needs `confirm: true`), to the agent on a task at the attempt you saw, or (no `task_id`) Save, Pause or Resume to the whole run: 409 when the task has moved on since (another attempt, no holder, back to open, or ended), the run has ended or a Stop of it is under way. It goes through the start function's `signal_run` (`ENGINEERING_START_FUNCTION`; never the runtime's own function), which checks the run, the agent and the state again (its refusals 409 in its words), records the request on a `RUNLOG#` row of the run (who asked what of whom, the note: D4; nothing in the conversation) and hands it on to the supervisor (`voc-engineering-runtime`, `{action: signal}` with the attempt for one agent; idempotent per agent), asynchronously. Answers `{signal: {signal, target, attempt, status: sent, agents: {}, applied: {}, at}}`: the overview shows what came of it (an agent another move holds, or on another attempt by then, is left as it was: send it again). An unreachable start function answers 503 "send the signal again"; a deployment that names none, 503. A whole run's `shutdown` or `stop_now` is the run's Stop (`…/stop`, above, its answer in `signal.run`), where the start function is named. `restart` `{from: 'checkpoint' \| 'fresh', task_id, attempt, confirm: true}` restarts one agent (sent to the runtime as `restart_from`), refused while a Stop of the run is under way |
| POST | `…/go` `{reason?, step?}` | a person's go on the run, which an AI-assisted run's push and pull request wait for (TENETS.md tenet 3; the broker reads it, docs/autonomous-engineering.md "Repository connectors"): the board's function writes one create-only `GO#person` row `{by: human:<subject>, at}` while the run is live (the API invokes it directly, `ENGINEERING_BOARD_FUNCTION`, and its role writes none of the table; without it, or when it fails, 503: send it again, a go already written is answered as it stands), answered `{go: {by, at, created, reason, step}}`; a go already there is answered as it stands (`created: false`), whoever asks, never replaced; 409 for an ended run. (8.00.00) With `step`: the go on that committing step of an AI-assisted run, which waits for it (the overview's `awaiting_go`; one go per committing step, `STEP#<step>#go`, written beside the run's own `GO#person`; 409 when the step does not wait for one, 400 for a step the flow does not have), then the run's Resume from that step's decision point, through voc-engineering-start as a person's Resume (`resumed`: false when the run no longer waited there or the Resume could not be handed on, and the person resumes it) ([docs/autonomous-engineering.md](autonomous-engineering.md) "The way of working in a flow"). No event and no bus needed: the row is the record (an event the board hands back for it is the board's fault: 503, nothing sent). REST and the run workspace (no MCP tool): **Give the go** on a run waiting for a go on a committing step (any connection; on a fine-grained token connection only the token's owner, 403 `token_owner_go` for anyone else), and on a token connection's run **Push with ‹login›'s token** otherwise. It is the one board action a person takes here: `…/board/tasks` and `…/board/tasks/{task_id}/{action}` (a post, a take, a block, a priority, a move, a release) are no route (404) |
| POST | `…/messages` `{to: 'conductor' \| 'agent', agent?, text, thread_id?}` | a person's answer (`msg.answer`, at most 1 KB, refused if it holds something shaped like a credential) to the run's conductor or one of its agents, on the thread it answers (a new one if left out), published from the API's own source (one of the two detail types its grant allows); the conversation records it. An answer to an agent needs the `thread_id` its own `msg.question` opened (400 without one, 404 for a thread it did not open): anything else for an agent is steering |
| POST | `…/steer` `{text, about?, thread_id?}` | an administrator's steering, sent to the run's orchestrator only (`msg.steer` from the person to the conductor, never to an agent; at most 1 KB with its "About <agent>: ", which `about` adds for an agent of the run; credential-shaped text refused): 202 `{message: {event_id, thread_id, at}}`; the conversation records it and the API logs who sent it. 409 for an ended run, 404 for an agent not in the run, 503 where the Agents API does not name the bus (`ENGINEERING_BUS_NAME`) |
| POST | `…/restart` `{mode: 'resume' \| 'restart', agents?, base: 'same' \| 'head', confirm: true}` | an administrator resumes or restarts an ended, stopped, spent or 30-day run as a new child run (voc-engineering-start's `restart_run`, docs/autonomous-engineering.md "Steering, Restart and the runs list"): 202 `{run: {run_id, parent_run_id, status}}`; 409 while the run is live (its signals resume and restart its agents) |
| GET | `/agents/engineering/runs?month=&flow=&status=&cursor=&limit=` | a month's runs (default this one), newest first, from the runs list rows (`WS#<scope>#RUNLIST#<yyyy-mm>`, the request's scope), `limit` 1 to 100 (default 50), `status` one of `active`, `needs_human`, `done`, `failed`, `stopped`: `{runs: [{run_id, flow, goal, status, started_at, ended_at, cost_usd, parent?}], next}` |
| GET | `…/{run_id}/retrospective` | the run's retrospective as Learn builds it from the run's own record, by rule, with no model call: its failures (most severe first, at most 50), a scorecard line per skill version, the failures Learn took to the coach and what came of each, and the cross-run summary; a live run's is its record so far (`ended` false) |
| GET | `…/agents/{agent}/thread?after=&limit=`, `…/agents/{agent}/thread/{ref}` | one agent's thread, its transcript and the conversation's messages about it in time order (`{items, next, done}`, at most 200 a page; `after` the overview's `transcript_cursor` opens it at its tail; refs `<attempt>.<chunk>.<byte offset>[.1]` or `c<seq>`), and one item whole (a tool call with its result, or the message) |
| GET | `…/agents/{agent}/changes?source=submitted\|checkpoint&attempt=&key=`, `…/changes/file?key=&path=` | an agent's changes from the exact S3 patches the gate judged (`{source, key, commit, attempt, files, truncated, patches, commit_url, pr_url}`), and one file's diff (`{path, key, patch, truncated}`, at most 1 MB) |
| GET | `…/agents/{agent}/files`, `…/agents/{agent}/gate`, `…/agents/{agent}/memory`, `…/assertions` | the files an agent read and wrote (from its tool events), its gate records with each check's output, the lessons it recalled and what Learn made of its task, and the run's assertion records (a bare list) |
| GET | `/agents/engineering/settings` | the administrators' hard cap on engineering runs (`engineering/settings.py`, its row in voc-agents): `{hard_cap, updated_at, updated_by}`, off by default (docs/autonomous-engineering.md, Cost). Administrators only (a delegated credential gets 403); 404 while the module is off; 503 when the read fails (retry) |
| PUT | `/agents/engineering/settings` | `{hard_cap: true \| false}`: an administrator turns the hard cap on or off, saved with its history row; the runtime reads it at a budgeted start. 400 for any other body, 403 for anyone but a signed-in administrator, 404 while the module is off, 503 when the write fails |
| GET | `/agents/engineering/readiness?automation=<agent id>` or `?flow=<template id>`, either `[&connection=&language=]` | whether an engineering agent, or a default flow, can run here ([autonomous-engineering.md](autonomous-engineering.md#readiness-75000)), on the connection and language named as if it were set up with them (read-only): `{subject, ready, checks: [{id, status, detail, fix, docs, required}]}`, `ready` when no required check fails; Enable runs the required ones and answers 409 `{error, checks}` with those that fail. 400 for neither or both of `automation` and `flow`, an agent without engineering settings, a connection that is not stored or was removed, a language with no agent image; 503 when the connection cannot be read; 404 for an unknown agent or template and while the module is off; 403 for anyone but an administrator acting for themselves |
| GET | `/agents/engineering/spend?month=YYYY-MM&by=&workflow=` | what the runs spent in a month (default this one, UTC), from the spend ledger (docs/autonomous-engineering.md, Cost): its totals (dollars priced, tokens in and out, session seconds as `microvm_seconds`) and the same per group, `by` workflow (default), repo, run, agent (as `<run>/<agent>`: each run numbers its own), model or day, biggest first, only one workflow's with `workflow`; one Query of the month, `truncated` past 20,000 rows. 400 for a bad month, grouping or workflow, 503 when the table refuses the read (retry) |

A failed call to the start function or the bus answers 503 (retry: the signal is idempotent), and so does a
deployment without the start function (`ENGINEERING_START_FUNCTION`, for signals and the Stop) or the bus
(`ENGINEERING_BUS_NAME`, for answers and steering). The overview says which reach the run, each by its own
flag (`steer_available`, `signals_available`, `stop_available`).
The overview (`GET …/{run_id}`) also carries `lanes` (each flow step's tasks and
their agents), `gates` (`{step: verdict}`), `children`, each agent's `cost_usd`, `attempt`, `commit`, `skill_label`,
`model` and `transcript_cursor`, and the run's `cost_usd`, `learn_cost_usd`, `cost_cap_usd`, `parent` and (ended)
`manifest`; the Agents API reads the runs' transcripts, patches, gate records and manifests for them, and lists only the
transcript and patch prefixes (`lib/stacks/api-engineering-run-reads.ts`). Each agent also carries why it
last failed, as the supervisor keeps it: `last_exit` (`{exit_code, timed_out, duration_seconds, stderr_tail}`, never
its stdout) and `last_failure`; and a run at a person carries `waiting_detail`, the plain reason its supervisor stored
(META's `needs_human_detail`; null otherwise). Each is redacted and stripped of control characters as a thread
is, and at most 500 characters. (8.00.00) A run also carries `awaiting_go`: the committing step an AI-assisted run waits
at for a person's go (null for none, and for an ended run), which the run workspace's **Give the go** reads. The run also carries
`expansion` (`[{step, flow, revision, inputs?}]`: the calls its flow expanded, as its copy records them on its start
step, in the order they were expanded; empty for a flow that calls none or a run with no flow), so the canvas regroups a
call's `<call>.<step>` steps under it; and each agent `card` and `card_version` (the Registry card its step was made
from, as its launch recorded it on its session row: an id and a whole number, both null for a role's own step). The
gate read (`…/agents/{agent}/gate`) adds each check's `pack` and `language` (the bundle's gate steps by the check's
`<step>@<root>` key; the repository's own gate is no pack's, in `repo`), `round` (the latest gate run's number among the
agent's runs of the gate), `tool_versions` (what that run found of its packs' tools, else the record's), and the
record's `verdict`, `stop` (`{code, text_key, recorded}`: `code` one of `GET …/gates`' `stops`, null when the record
does not tell it apart, `recorded` its own `stop_reason`; null for a GO) and `final_go` (`{verdict, agent, model_id,
reasons}`, a final go's decision; null otherwise). It stays per agent: a step's view reads its gate runner's lane and
its final go's.

### The run workspace

A run's page is its **workspace**: one live screen, interactive like Slack rather than cards, at
`/agents/engineering/<run_id>` (the orchestrator's session) or `/agents/engineering/<run_id>/a/<agent>` (one agent's
session open in it); inside a workspace the address is `/workspace/<slug>/agents/engineering/…`. Where a person is lives
in the path: the agent open is a path segment, never a query. **Agents → Runs** (`/agents/runs`, administrators, with
the engineering agents on) lists the runs started in a month, newest first, a page at a time, with the month, the flow
and the status as filters in the query (`?month=&flow=&status=`); a flow's page links its runs there, and each row
opens its workspace and names the run it was resumed from. Above the list, the run requests a local assistant made
over MCP wait for an administrator's **Confirm** (which runs the automation's Run now as them) or **Decline**
(`GET /agents/engineering/requests`, `POST …/requests/<id>/confirm|decline`). Since 8.00.00 the run's starter
hears each new message of the run pushed (the inbox router's `engineering_run` notice on their `runs` channel,
docs/realtime.md): the overview, the board, the conversation and the threads are read again at once, at most once a
second, and once the page has heard one the overview's poll slows to 10 s while push is live. The rest is polled: the
overview every 5 s while the run is under way (for anyone else), an open thread's transcript every 5 s by its cursor,
the inspector every 15 s.

- **Header:** the run's goal, repository, issue and pull request, the budget it used against its cap (its tokens at
  their prices, Learn's apart), an ended run's manifest, and the runs it was resumed or restarted from and as. At its
  foot, the **run controls**: the run's status in its tone (at work, waiting or paused, done, failed, stopped), and for
  an administrator on a run under way **Pause** or **Resume** (one toggle, by the run's state), **Stop** (a checkpoint,
  then the end) with "Stop now, without saving" in its menu (asked first), and Save a checkpoint under ⋯. Stop is the
  run's Stop (`POST …/stop` through the start function, never a signal), there on every run that has not ended
  wherever the deployment names the start function (`stop_available`), even where it does not connect the runtime and
  the bus (a line then says Pause, Resume and Save need them). While a Stop is under way the status reads Stopping…, Stop
  is inert, a status line gives each agent's part ("fixer-2 saving a checkpoint…") and no agent is signalled, restarted
  or steered; what the Stop did stays said ("Stopped. 1 open task was closed."). A read of the run that fails keeps the
  controls (its last good state), says so with Retry, and is tried again later and later. Once the run has ended,
  **Restart run**.
- **Canvas** (left): the run's own copy of its flow on the workflow editor's read-only canvas. Each step is a stage; the
  agents on a step are sibling **lanes** under it (one per task posted for the step, placed from its `flow_step`), with
  no edges between them, a spinner on an agent at work, dashed while planned and solid once it ran. A gate step shows
  the board's verdict as pass or fail, and "You are here" marks the step the run is on. The canvas is inert: a click
  opens a session, it never signals, restarts or spends anything. A toggle switches to the **timeline**: the steps in
  the flow's order, the agents on each with their attempts, newest first, and the agents on no step of the flow last.
  Both read the run's real state: once it ended or waits for a person, the step where it stopped is
  marked "Stopped here" as failed (an agent or its checkout failed), as needing a person, or as stopped, and nothing
  spins; while it is under way, a step spins only while an agent is at work on it. The orchestrator is the run's own:
  a strip above the canvas and the timeline's first row, never "on no step of the flow". A step with no agent has no
  chevron ("No agents yet", "Not started").
- **End banner** (administrators): at the top of a run that waits for a person, failed or was stopped, what
  happened in plain words, which agent and step, why (the supervisor's stored reason, else the agent's last word or
  exit code; its last command's exit and the end of its error output behind "Show details"), the cost so far, and what
  to do next with the run controls it moves to (Resume, Stop, Restart run); danger for a failure, warn for a decision,
  muted for a person's Stop. The supervisor's own lines in a thread read in plain words ("Starting… · $0.00",
  "coordinator-1 stopped unexpectedly and was restarted (attempt 2 of 3)"), a run of the same line once, the raw text
  behind "Details".
- **Sessions** (centre; first on a narrow screen): the open agents' threads, as tabs (the app's tabs, which scroll;
  the close button beside the tablist, and one "Open another agent" menu) or a grid of 1, 2 or 4 panes whose dividers
  move; the layout is kept for the run in this browser tab (sessionStorage, per
  workspace, forgotten at sign-out). A thread is that agent's transcript and the conversation's messages about it, in
  time order, kept once by each item's ref (a tool's result on a later page replaces its call in place): the agent's
  words as Markdown, its thinking collapsed, each tool call on one line (tool, whether it worked, a one-line input)
  that opens on a click into its whole event and result, the harness's messages to the model folded, a person's
  steering, gate results, findings, signals, checkpoints, a crash and the end inline. An agent's own question carries
  **Reply**, an administrator's answer on the thread that question opened (`POST …/messages {to: agent, agent, text,
  thread_id}`, the one message a person sends an agent directly). Transcript text is rendered as Markdown with no raw
  HTML and no images, its links opened apart, and cut to 4 KB per item.
- **Composer:** an administrator's steering goes to the run's **orchestrator**, never to an agent
  (`POST …/steer {text, about?}`, at most 1 KB with its "About <agent>: "); on an agent's thread it is about that agent
  unless unticked, and its placeholder says so. The orchestrator decides what to relay. Send is the primary button only
  in the session in focus. Steering and Reply go over the engineering bus: where the deployment does not name it to
  the Agents API (`steer_available` false; every deployment with the module names it), the composer is
  shown off with the reason, and no Reply is offered.
- **An agent's controls** (an administrator's, on a run under way, for an agent whose task is not over), in the run's
  words: **Stop** (a checkpoint, then the end), and under ⋯ Save a checkpoint, "Stop now, without saving" (asked first)
  and **Restart**, which asks whether it starts again from its newest checkpoint or its task afresh (`signal: restart,
  from`), all on the agent's task at the attempt it is on, shown where the signals reach the run (`signals_available`).
- **Inspector** (right; last on a narrow screen), for the agent open: **Changes** (its patches in S3, the submitted one or a checkpoint's: the
  files collapsed, each file's part of the patch read only when opened, unified or side by side, long unchanged runs
  folded, renames, binary files and a missing final newline shown; links to the change and the pull request on GitHub
  or GitLab, for a change too large to read here, offered only on the host's own domain under the run's repository),
  **Files** (a tree of the files its tool calls read, listed or wrote), **Gate** (its gate record's verdict and findings,
  and each deterministic check with its exit code, time and output tail; an agent that ran none offers the run's gate
  agents), **Cost** (its cost, model, skill and commit, and its session as the supervisor keeps it: step, MicroVM,
  heartbeat, last progress, start, MicroVM time and tokens per model; beside every agent's cost) and **Memory and
  Learn** (the lessons its brief recalled, and what Learn made of its task); and the run's own **Assertions** (by step:
  pass, fail, pending or unread, blocking or warning), **Board** (its tasks, read only: a person acts on no task from it) and **Reports**
  (each version's Markdown).
- **Restart run** (an ended, stopped, spent or 30-day run): a new **child** run of it (`POST …/restart`), resuming
  each agent from its newest checkpoint or restarting their tasks afresh, for the agents ticked (none: every unfinished
  task), on the run's own commit or the repository's head; the child opens once started. An answer that could not be
  read names the child to open rather than to start again.
- Below the three panes, people's reactions on the host. The run monitor's Agents and Conversation panels are gone:
  the sessions and the inspector hold what they showed.

The diff parser and renderer are the app's own (no diff library). The canvas's stage and lane model, the timeline,
the collapsed changes, the fold, the split toggle and the tabs and grid are adapted from kirodotdev/KiroCrew
(Apache-2.0, [THIRD-PARTY-LICENSES.md](../THIRD-PARTY-LICENSES.md)).

### Methodology warnings

A valid workflow can still skip the methodology (TENETS.md tenet 2): `start → write_prd → end` writes a PRD with no
personas, no PR/FAQ and no customer evidence. `POST /workflows/validate` therefore answers, next to `valid` and
`errors`, `warnings: [{code, message, node_id}]` for a valid definition (`lambda/shared/workflow_methodology.py`;
empty while the graph has errors). A step counts as upstream when a node of its kind reaches the writing node along
the arrows:

| Writing step | Code | Missing upstream |
|---|---|---|
| `write_prfaq`, `write_prd` | `no_upstream_evidence` | an `aggregate_reviews` or `deep_research` step |
| `write_prfaq`, `write_prd` | `no_upstream_personas` | a `select_personas` or `generate_personas` step |
| `write_prd` | `no_upstream_prfaq` | a `write_prfaq` step |
| `build_prototype` | `no_upstream_document` | a `write_prfaq` or `write_prd` step |

Warnings are advice, never errors: save and run are not refused, because a workflow may work on a project that
already holds those artifacts. The editor lists them above the canvas ("Methodology"), each naming its step; a
code it does not know shows the server's message. An older API answers no `warnings`: the editor shows none.

**At run time** the run journal says what each methodology step skipped (`lambda/agents/run_methodology.py`). A
research, PR/FAQ, PRD or prototype step whose route answered a `methodology` block (docs/project-workspace.md →
Methodology) journals one `message` event when it starts ("Methodology (PRD): skipped a PR/FAQ; 1 warning(s).")
carrying the block as `methodology: {step, skipped, warnings, evidence}`; its `node_finished` event carries the
finished job's final block (with the evidence count). `GET /agents/{id}/runs/{run_id}/events` answers the field
(bounded: at most 10 skipped steps and warnings, messages ≤ 300 characters). The run's technical log lists an
event's gaps under it ("Methodology gaps"). Persona generation answers no block, so it journals none.

**Board requests** (8.00.00). A `write_prfaq`, `write_prd` or `deep_research` step names no feedback-board flag, so
its job reads the boards' requests when a persona or reference document it reads was made from them, and never
otherwise (docs/project-workspace.md → "Feature requests from the feedback boards", Inherited).

Archiving: `DELETE /workflows/{id}` (admin) archives a workflow the way `DELETE /agents/{id}` archives an agent —
a soft `status: archived` on its CURRENT row, never a delete. It leaves `GET /workflows` (admins may add
`?include_archived=true`), becomes read-only (save / duplicate answer 404) and can no longer back a new agent;
admins can still read and export it, and its revisions and past runs keep their meaning. Refused with 409 for
`wf_default` and while a non-archived agent still runs it. The Agents page lists the library for admins with Open,
Rename and Archive.

Deleting for good (8.00.00, `lambda/shared/agents_delete.py`): inside a workspace, its admin deletes an ARCHIVED agent
or workflow of that workspace with `DELETE /agents/{id}?permanent=true` or `DELETE /workflows/{id}?permanent=true`
(the archive's own gate; an API capability, the Agents page offers only Archive). Refused, writing nothing: 409
`not_archived` for one still active (archive it first), `engineering_kept` for an engineering agent or flow (their runs
are the engineering agents'), `run_live` while a run of the agent is queued, running or waiting for a decision,
`workflow_in_use` while any agent of the workspace (an archived one too) names the workflow; 400 `workspace_only`
without a workspace (the deployment's agents and workflows are archived, never deleted) and for a `permanent` other
than true or false. The delete is recorded first in the workspace's own audit, `AUDIT#WS#{ws}` (kind
`agent_deleted` with `agent_id` and `runs`, or `workflow_deleted` with `workflow_id` and `revisions`; the actor
`{sub, kind}`, the time; ids and counts only), and a record that cannot be written deletes nothing (`503`
`delete_not_recorded`). Then its rows go through the workspace layer: an agent's run journals, its runs and pause
history, its `META` last (still archived, no run lock); a workflow's revisions, its `CURRENT` row last (still
archived); a delete stopped part way leaves it there, archived, to delete again. Its registry rows
(`WS#{ws}#AGENT_REGISTRY`) are kept, so the export and the hard delete still walk them, and a deleted seeded agent is
never seeded again (its marker stays). Answers `{success, deleted, runs_deleted}` or `{success, deleted,
revisions_deleted}`.

Renaming: `POST /workflows/{id}/rename` `{name}` (admin, 1–120 characters) saves a new revision of the CURRENT
definition with only the name changed. The graph is not re-validated, so a workflow saved before a newer rule can still
be renamed. 409 for `wf_default` and when someone saved meanwhile, 404 when archived; the same name is a no-op.

History: **History** in the editor's **More** menu (every page that shows the editor: the workflow page and an
agent's Workflow tab; the toolbar holds Save and that menu, with Save as, Import, Reset to template, Clear canvas,
Export and History, design system rule 10) opens a dialog listing the saved revisions newest first — revision number, who saved it, when, and a
"Current" badge — from the `revisions` that `GET /workflows/{id}` already returns (the latest 50). Selecting one
loads `GET /workflows/{id}/revisions/{revision}` → `{workflow_id, revision, name, definition, saved_at,
saved_by_username}` (never `saved_by`, the saver's sub) and shows its step and arrow counts and what restoring it
would change compared with the current revision (the same diff as the assistant's `update_workflow` card). The read
rule is `GET /workflows/{id}`'s: any signed-in user; an archived workflow only for an admin; 404 for an unknown
workflow or a revision it does not have, 400 for a revision that is not a whole number from 1 to 999999. `wf_default`
has one revision, 1, the built-in template. **Restore into editor** (admins only) loads that definition into the
editor's draft — nothing is saved; Save then writes it as a new revision with the usual 409 stale check. Unsaved
edits are confirmed away first.

On the agent list each row has, for admins, **Rename** (`PUT /agents/{id}` `{name}`) and **Delete**, which asks first
and then archives the agent (`DELETE /agents/{id}`): it is disabled and leaves the list, a run in progress finishes,
and its runs, projects and documents are kept. Nothing about an agent is erased.

Project rules: the agent may create a project, reuse one **it created itself** (the Projects API records
`created_by_agent` on create; no update can set it), matched on `description` + the agent-kept `purpose`, and
duplicate documents into another project — never merge, move or delete. A project the agent did not create (its
owner's own, or a private one it was shared into) is never offered for reuse, however similar its name: the run
creates a new project instead. An agent run never removes
personas: it sends `keep_existing_personas: true` to `POST /projects/{id}/personas/generate`, so new personas are
added beside the existing ones (and any edit a person made to them is kept; [persona generation](persona-generation.md)). Handoff owner = the first
owner of the dominant category (other owners as editors); none → the admin flagged **fallback owner**.

## What the steps read and send

- **Review window.** Every step reads the reviews of the last 30 days (`DEFAULT_REVIEW_DAYS`,
  `agents/nodes/base.py`) unless its `days` param says otherwise, the aggregate step included. The aggregate step reads
  `GET /feedback` page by page (100 per page, up to 20 pages per scoped category) until the route's `total`, and
  `review_count` counts them all; at most 60 of them reach the analysis prompt. The aggregate also keeps `quotes`:
  up to two short quotes (220 characters, cut on a whole word) from the reviews each problem cites.
- **Personas.** `generate_personas` creates portraits like the product does: on unless the step's
  `generate_avatars` param is `false` (the editor's "Create a portrait for each persona"); a deployment with
  `AVATARS_ENABLED=false` (EU) skips them in the persona generator. `max_new` (the editor's "Maximum new personas")
  sets the panel's target. A rerun does not pile personas up (8.00.00): when the run's project already holds that
  many personas the agent can view (not archived), the step reuses them, starts no job and makes no model call, and
  says so in the journal ("Reused N persona(s) already in the project; none generated."); with fewer it generates
  only the missing ones ("Persona generation started (reused N persona(s), generating M)"). The step's param
  `fresh_panel: true` (in the workflow's definition; no editor control yet) generates the whole target as before. A
  read of the project's personas that fails generates the whole target.
- **PR/FAQ and PRD.** The writing steps send `feature_idea` (the aggregated problems, plain text, stored with the
  document), `writer_context` (the `<reviews>`, `<memory>` and `<conductor_message>` DATA blocks, prompt only;
  `<reviews>` opens with the scope's review count and window, "108 customer reviews in scope from the last 30 days",
  then the problems with their counts and the quotes; each block has its own budget — 5,000, 4,000 and 6,000
  characters — inside the 16,000 total, so a revision's brief is never cut off),
  `writer_instructions` (the agent's and the step's instructions, which reach every writing step of the chain) and,
  when set, `length_budget_words`: the step's `max_words` param (200–8,000, the editor's "Length budget"), or 1,200
  when the instructions ask for short documents ("short", "brief", "concise" and their equivalents in the nine
  languages). The budget is split over the steps that write the document (`shared/document_writer_brief.py`) and
  overrides the templates' own length guidance. The writer context reaches the first (analysis) step AND every step
  that writes the document (press release, both FAQs, the PRD document), so each section is grounded in the same
  reviews. The PR/FAQ
  templates ask for the document's own neutral voice (never "I") and for the evidence's counts and quotes, naming a
  figure the evidence lacks as one to measure. The PR/FAQ heading is the document title, never the feature idea.
  The document generator also strips any
  DATA block from what it stores, whatever echoed it.
- **Research title.** "Research: <run title>", the run title cut at 80 characters on a whole word with "…"
  (`shared/text_clip.py`), then the creation stamp.
- **What it produced.** Only writing steps announce an `artifact`; a review claims the document it read (to be
  verified) without announcing it. The Runs tab lists each document once, by its title and version ("PR/FAQ ready:
  Refunds take weeks (v2)", linked to the document) and its project by name: the run view reads its projects with
  one `GET /projects?ids=…` (`pages/Agents/useRunProjects.ts`), so a project the run created after the project list
  was cached is still named.
- **Status on the list.** The agent row's `last_run_status` follows the run from `queued` to `running` when the
  run starts (conditional on it still being the agent's last run), and the agents list polls every 15 s while a
  card shows a live run.

## Identity

Node executors call the existing Projects and Memory APIs with synthetic API Gateway events as the principal
`agent:{agent_id}`, acting as the agent's owner (claim `voc:acting_subject`), never admin, capped at editor — the
same delegation model as MCP tokens. So every project permission check stays in the Projects API, and the agent
runtime roles hold **no projects-table grant at all**.

**In a workspace** (8.00.00: Autonomous Product is seeded in every workspace, and plan mode runs it there): a
workspace's run also carries its workspace, the claim `voc:workspace` (the run's bound scope,
`agents/principal.py` `agent_claims`), sent as `X-Workspace-Id`. The Projects API decides the agent there from its
owner's membership of that workspace (capped at editor), only when the claim names the workspace the request
resolved (`shared/project_access.py` `workspace_admits`): the agent creates and works on that workspace's projects
under the same rules as in the deployment (it keeps edit on the projects it created; never admin), and an agent of
another workspace, or the deployment's, gets nothing there (403 on a create, the one 404 on a project; D8). Its new
project goes to the handoff target (the dominant category's first owner) when that person is an editor or admin of
the workspace, else to the agent's own owner, and only the workspace's members become its editors
(`api/projects.py` `_agent_owner_in_scope`). Before 8.00.00's fix every workspace run failed at "Choose or create
the project" with 403 "Only a member of this workspace can create a project here: an agent cannot".

A PR/FAQ or PRD step (`write_prfaq`, `write_prd`, `revise_document`), and since 8.00.00 a custom step (`custom_llm`)
that saves its answer as a custom document in the project, is autonomous AI writing: the Projects API refuses it
unless the agent's owner, and the project's owner when that is someone else, work **AI-driven**
([ways-of-working.md](ways-of-working.md)). The step then fails with a plain sentence saying so.

## Runtime — `voc-agent-run` (Processing stack)

```
RunScope ─▶ Start ─▶ (agent run) Init(conductor) ─▶ Route
  execute + persona_review ─▶ PersonaPanel ──────────────┐
  execute (any other step) ─▶ ExecuteNode (nodes) ───────┤
  wait ─▶ WaitForJob(wait_seconds) ─▶ PollNode (nodes) ──┤
  finish (anything else)   ─▶ Done                       │
  Advance(conductor) ◀───────────────────────────────────┘ ─▶ Route
Any task error ─▶ RecordFailure (conductor, action 'fail') ─▶ Failed
```

The definition is data: `lambda/agents/state_machine.py` builds it and renders `state_machine.asl.json`, which the
stack (`lib/stacks/agent-runtime.ts`) loads as is; a test keeps the two equal.

**What the journal says.** People read the run log, so the journal uses plain words, names and labels:

- The review analysis (`aggregate_reviews`) and the final review ask the model once more when an answer holds no readable JSON object (`NodeContext.ask_json` in `agents/nodes/base.py`): one more call from the run's budget, with a note to return only the JSON object. The retry logs the answer's length, never its text. Only a second unreadable answer fails the step.
- A failed step reads as a plain sentence (`agents/failure_reason.py`). For example: "The review analysis came back in an unexpected format, so the run stopped. It is safe to run it again." The technical reason (`the review analysis was not valid JSON`, an HTTP refusal, a verification mismatch) is kept in the event's `detail`, masked like the summary. `GET /agents/{id}/runs/{run_id}/events` returns it. The run summary reads `<step> failed. <plain reason>.`
- Projects are named by their name, never by their id ("Created the project "Faster checkout" for Billing"). The name is read once per run and cached in the run context (`project_names`, `agents/event_text.py`). A name that cannot be read shows as "the project".
- Categories and sources use their labels (`shared/display_labels.py`). Documents are spelled PR/FAQ, PRD, prototype and research report.
- The review analysis prompt gives each review as `Label [id]`. The model answers with ids, and the problem keeps the configured label (`category_label`) for later steps.
- A handoff writes `Agent "<name>" run of <day>: …` into the project purpose, never the run id.

Contract with the conductor (`agents/conductor/handler.lambda_handler`):

- input `{action: 'init'|'advance'|'fail', agent_id, run_id, run_scope, node?, error?}` (`init` starts the run and
  pins the workflow revision; `advance` judges one step's result; `fail` is the catch-all), or a plan action
  (`plan_decide`, `plan_prepare`, `plan_record`, `plan_fail`, below);
- every answer is the next directive: `{kind: 'execute', node_id, node_type, mate_seq}`,
  `{kind: 'wait', node_id, node_type, pending, wait_seconds}` or `{kind: 'finish', status}`; state lives in
  `voc-agents`, so the state machine carries only ids, the latest directive and the last step result;
- the nodes Lambda (`agents/nodes/handler.lambda_handler`) takes `start` and `poll`; the persona panel
  (`agents/persona_panel/handler.lambda_handler`) takes `start` and asks up to 6 personas, 3 at a time, each returning
  `{persona_id, name, score, objections, blocking, would_use}`.

The execution input is `{run_id, agent_id}`; start executions with `name = run_id` so a duplicate start is refused.
Timeout 24 h. Step Functions logs every transition but **never execution data** (documents and reviews).
Only transient Lambda-service errors are retried; a model error is the conductor's to handle, not a hidden re-run.

## When a run needs a human

A run ends `needs_human` — and writes, in the same update as the status, a `needs_human` payload
`{reason, node_id, node_title, loop_index?, max_rounds?, verdicts?: [{name, score, blocking, objections}]}`
(≤ 5 objections of ≤ 400 characters per persona, as the panel keeps them) — for one of five reasons:

| `reason` | When | Decisions (`actions` on the run view) |
|---|---|---|
| `loop_exhausted` | a loop's review failed its last round (`loop_index`, `max_rounds`, the last verdicts) | `accept`, `another_round`, `stop` |
| `no_fail_path` | a review failed and the workflow has no failing arrow from it (no loop, so no `another_round`) | `accept`, `stop` |
| `end_node` | the run reached an end step whose status is `needs_human` | `stop` (also `accept` when the AI judge recommends it, below: it completes the run, nothing is left to run) |
| `budget` | the run spent its model-call budget | `stop` |
| `verification` | a step's claimed result could not be verified | `stop` |

A run that ended `needs_human` before payloads existed shows `needs_human: null` and can only be closed.

On the Runs tab an admin answers "What should happen next?" with one of the choices `actions` allows: revise
once more fixing the persona objections they tick (blocking personas' pre-ticked) plus their own instructions
(`another_round`, the note lists the ticked objections then the instructions), accept as it is (`accept`), something
else with their own instructions only (`another_round`), or close the run (`stop`, confirmed), then "Make the
decision". The SPA sends it as `POST /agents/{agent_id}/runs/{run_id}/decision` `{decision, note?}` (note ≤ 6,000
characters, trimmed; a delegated/MCP credential is refused) → `{run}`. 400 for a bad body or a decision not in
`actions`, 404 for an unknown or invisible run, 409 when the run is not waiting (not `needs_human`, or already
decided) or the agent already has another active run. The run view carries `needs_human`, `decision`
(`{decision, note, by_username, at}`) and `actions`.

- **stop** — the run becomes `completed` (its `finished_at` kept, no execution started), journalled "Closed by
  {username}: {note or 'no further action'}." Its pause reason (`error`) is removed — a completed run carries no
  error, and the run view answers `error: null` for a closed run whose row still holds one, while the journal keeps the pause.
- **accept** / **another_round** — one transaction takes the agent's run lock and moves the run back to `queued`
  (`resume = {decision, note}`, `resume_count + 1`), then a new execution `{run_id}-r{resume_count}` starts. The
  conductor continues from the stopped review instead of from start: `accept` takes the review's passing arrow
  (`agreed` / `pass`) without counting a round; `another_round` sets the loop counter to `max_rounds - 1` and takes
  the failing arrow, so exactly one more round runs and the next failure stops the run again (and the human may
  decide again). A note waits for the next revision step's brief ("Note from a human: …").
- **Budget on resume.** The resumed part gets its own budget: `call_ceiling = model calls so far +
  max_model_calls_per_run` and `step_ceiling = steps so far + 120`. The monthly cap still applies (the heartbeat
  checks it before scheduled runs); a resume does not count against the daily scheduled-run cap. The heartbeat
  judges a resumed run's staleness (24 h) from `resumed_at`. The memory extractor is queued again when the resumed
  run finishes; duplicates of what the first stop taught are merged (same supporter, no extra weight).

### Who decides at a gate: a person or the AI judge (8.00.00)

The owner's decision: the AI takes part and may decide at a gate before a person, and who decides is an option. A
workflow sets `gate_decider` (stored on its definition, kept only when set; `shared/gate_decider.py`, validated by
`shared/workflow_schema.py`; the workflow editor's settings) and an agent may override it (its own `gate_decider`,
null = the workflow's; agent settings):

| `gate_decider` | At a gate |
|---|---|
| `human` | the run waits for a person, as before. The default: every workflow saved before 8.00.00 reads as `human` |
| `ai` | the AI judge decides and the run goes on (`accept`, `another_round`) or closes (`stop`) without waiting |
| `ai_then_human` | the AI judge recommends; the run waits for a person, who sees its decision pre-selected and may change it |

The built-in "Reviews → Prototype" (`wf_default`, which the Autonomous Product agent runs) sets `ai`. An engineering
flow (`voc-workflow/2`) and an engineering agent refuse the option: their board decides.

**The owner's way of working bounds it** (the conductor's rule, never only the SPA's; `shared/ai_writing.py`
`owner_way_of_working`, the agent owner's `ai_mode`): `ai` only for an owner working AI-driven; AI-assisted gets
`ai_then_human`; Human-driven, no owner, or a mode that cannot be read gets `human` (fails closed).

**The AI judge** (`agents/judge.py`, called by the conductor in place of pausing: `agents/conductor/gates.py`) is one
model call on the agent's reviewer surface (`agent_reviewer`, Opus 5.5 by default, or the agent's own reviewer model;
never a model id of its own). It reads, as data: the gate (why, where, the loop and its rounds), the documents under
review (the one reviewed last first; whole within what the model's window leaves, `shared/prompt_budget.py`; the
conductor reads a prototype as the persona panel does), the open objections, every round's history (the journal's
verdicts and decisions, from its newest 500 events), the agent's instructions and the workflow's goal (its name and description). It answers
`{decision: accept|another_round|stop, rationale, objections_addressed, confidence}`, validated
(`shared/gate_decider.py` `JudgeAnswer`, Pydantic). In the journal it shows as a step: "AI judge at {step}", then a
`decision` event.

**Rules, all enforced in the conductor:**

- **Which gates.** `loop_exhausted`, `no_fail_path`, `budget` and (owner: the AI decides before a human) `end_node`,
  the end step a workflow sends a failed final review to ("Needs a human" in "Reviews → Prototype"). A result that
  could not be verified always waits for a person.
- **At an end step** the judge also reads the final review's verdict, its summary and the checks it failed (the final
  review keeps them as `final_review.objections`, `agents/nodes/final_review.py`), beside the documents, and is offered
  `accept` and `stop` only (no loop to return to). `accept` completes the run: the decision is recorded as at the other
  gates, the final review's failed checks go on the judge record as `open_objections`, and the run's last line names
  them ("The AI judge accepted the work as it is: … Open objections from the final review: …."). `stop` closes it with
  the judge's reason. With `ai_then_human` the run waits with the recommendation; when it is `accept`, the person is
  offered `accept` beside `stop` (pre-selected), which completes the run with no new execution
  (`agent_run_decisions.closes_run`; journal "… decided: accept the work and complete the run"). `human` and a
  Human-driven owner: unchanged (`stop` only).
- **A spent budget** is never another round: the judge is offered `accept` (close the run with the work as it is) and
  `stop` only, and either closes the run. Its call is not the crew's: each run has its own judge allowance of 4 calls
  (`judge_calls`; every one also counted in `model_calls` and the agent's month), so a spent budget can still be
  judged and nothing loops.
- **Bounded.** At most 2 `another_round` decisions by the judge per run (`gate_decider.MAX_JUDGE_ROUNDS`); past them
  the judge only recommends (`rounds_spent`) and a person decides. The run's step ceiling still holds.
- **No answer is a person.** An answer that does not parse, names a decision the gate does not allow, a failed call,
  a failed read (the projects Lambda unreachable, timed out or failing, or the journal unreadable: the judge never
  decides on work it could not read) or a spent allowance: the run waits as before, its payload saying so.
- **Carrying it out.** `accept` takes the gate's passing arrow, `another_round` sets the loop's counter to
  `max_rounds - 1` and takes the failing arrow (its rationale waits for the next revision's brief as "Note from the AI
  judge: …"), both in the same execution with no round counted, as a person's decision would on a resume; `stop` closes
  the run as `completed` with `decision = {decision, note: rationale, by: 'ai_judge', by_username: 'AI judge', at}`.

**Evidence (tenet 2).** Every judge call writes a `decision` event carrying `judge`: `{by: 'ai_judge', status:
decided|recommended|no_answer|not_asked, requested, applied, owner_mode, rounds_spent?, decision, rationale,
objections_addressed, open_objections? (an end step: the final review's failed checks), confidence, model_id,
input_tokens, output_tokens, artifacts: [{type, document_id, read, sha256,
chars}], at}` (`sha256`: the first 16 hex characters of the exact text it judged). The same record is the run's `judge`
(the run view's `judge`, with `judge_decisions`, the gates it decided) and, on a run that waits, `needs_human.judge`
(also for `not_asked`: which option applied, and why a person decides). A run the judge completed says so in its last
line ("Workflow completed; the AI judge decided at N gate(s)."). Runs that were already waiting are left as they are.

**In the app.** The workflow editor's settings (nothing selected) and an agent's Settings tab have "Who decides at a
gate" (an agent's also "As the workflow says", null; neither shows for an engineering flow or agent;
`components/GateDeciderField/`). On the Runs tab a waiting run's card shows what the AI judge said
(`pages/Agents/JudgeLine.tsx`): its recommendation with its rationale and confidence, which the decision form
pre-selects (one more round as "Something else" with the rationale as the instructions) for the admin to keep or
change; or why a person decides (no usable answer, its extra rounds spent, the owner's way of working). A run the
judge closed says "Decided by the AI judge: …" with its rationale, and one it took past a gate shows that decision.
Home's decision cards show the same line. The decision email stays as it is (no model output in an email).

**Readers.** The global MCP server's `agents_get_run` answers the run view as it is, so it carries `needs_human.judge`,
`decision.by`, `judge` and `judge_decisions`; the assistant's `get_agent_run` / `list_agent_runs` now list the run's
decision state (`needs_human`, `decision`, `actions`, `judge`, `judge_decisions`) and each journal event's `judge`. No
tool writes the option or a judge's decision (a person decides through the Runs tab, as before).

### Email when a run waits (8.00.00, G258)

The owner's decision: email for one thing only, a run that enters `needs_human`, opt-in per person, and only on a
deployment with `-c emailFrom` (SES, like the participants' asks; [deployment.md](deployment.md)). Without the flag
nothing is built and Account shows no setting.

- **The setting.** Account → Preferences → "Agent decisions by email" (`GET`/`PUT /settings/my-decision-email`,
  [account-vs-admin.md](account-vs-admin.md)): off by default, a person's own choice in each workspace (in voc-aggregates
  `WS#{ws}#AGENTMAIL` / `USER#{sub}`; the deployment's `AGENTMAIL` outside one), never a delegated caller's. A save
  keeps the language the app is in, the email's language.
- **Who.** The people the run's Home card is for: the scope's admins for every agent (a workspace's: its members whose
  role is `admin`; outside one: the `admins` group), everyone else only for the agents they own (in a workspace, while
  still a member). Each is checked again before the send: the account enabled in Cognito, its `sub` the one that opted
  in, its email verified (the address is read from Cognito, never stored); the card's rule is checked first (the
  owner's sub, a workspace role, the `admins` group), so a person it is not for costs no account read. Another
  workspace's people are never read.
- **When.** The conductor's `_finish`, the one place a run enters `needs_human`, hands the run to
  `voc-agent-decision-mail` (one asynchronous invoke, no retry, no schedule; `lambda/agents/decision_mail/`). The worker
  sends only while the run still waits as its agent's last run; once per run per person (a conditional
  `SENT#{run}#{sub}` row, 30-day `ttl`); at most 10 a day per person in a scope (`DAY#{day}#{sub}`, 2-day `ttl`). A
  failed hand-off, read or send is logged and counted (`AgentDecisionEmails` by `Outcome`) and never fails the run or
  anyone else's email. Near the worker's one-minute timeout the people not yet checked are counted `out_of_time` and
  logged, never dropped silently.
- **What.** The agent's name, the step that waits, the link to the agent's runs (`/agents/{id}/runs`, under
  `/workspace/{slug}` in a workspace), and "turn them off in Account → Preferences". No review, no persona objection,
  no model output, no reason text. A name that reads as a link or an address is not shown (the agent's id instead, the
  step left out). In the person's language (the 9 UI languages), else English.
- **Data.** A workspace's opt-ins and guards are swept by its hard delete with its settings and left out of its export
  (each member's own); the deployment's opt-ins stay where they are at the migration into `default`, where each person
  opts in again.

## Storage — `voc-agents` (Core stack, on-demand, KMS, PITR, kept on stack deletion unless `-c protectData=false`)

| pk | sk | Row |
|---|---|---|
| `AGENT#{agent_id}` | `META` | agent (`gsi1pk=AGENTS`, `gsi1sk={name}`) |
| `WORKFLOW#{workflow_id}` | `REV#{revision:06d}` / `CURRENT` | definition revision / current pointer (`gsi1pk=WORKFLOWS`) |
| `AGENT#{agent_id}` | `RUN#{run_id}` | run (`gsi1pk=RUNS_ACTIVE` while running); an engineering agent's records the calls its flow expanded, `expansion` |
| `AGENT#{agent_id}` | `LOG#{at}#{n}` | a pause or a resume: `event`, `by`, `username`, `at`, `via`; create-only — see "Paused" |
| `RUN#{run_id}` | `EVT#{seq:08d}` | run event (the Runs tab journal): `summary` for people, `detail` (failed steps only) for the technical log |
| `RUN#{run_id}` | `MATE#{role}#{seq:06d}` | crewmate transcript |
| `PLAN#{plan_id}` | `META` / `STEP#{step_id}` / `EVT#{seq:08d}` | approved assistant plan, its steps, its journal (`gsi1pk=PLANS#{approver_sub}`); since 8.00.00 a workspace's at `WS#{ws}#PLAN#{plan_id}`, listed on `WS#{ws}#PLANS#{approver_sub}` (one approved there before stays at `PLAN#{plan_id}`) — see "Plans" |
| `PLANCAP#{approver_sub}` | `META` | `active`: the approver's plans holding one of the 3 active-plan slots — see "Plans" |
| `AGENTSEED` | `META` | the default-agent marker (`state`, `agent_id`) — see "Default agents"; a workspace's is `WS#{ws}#AGENT_REGISTRY` / `SEED#autonomous-product` |
| `AGENTSEED#issue-triage`, `AGENTSEED#bug-fixer`, `AGENTSEED#feature-builder` | `META` | the engineering agents' markers (the same shape); a workspace's is `WS#{ws}#AGENT_REGISTRY` / `SEED#<slug>`, and the move into default copies each there |
| `AGENTS_ON` | `WS#{ws}`, `CURSOR` | the workspaces with a product agent turned on, which the heartbeat walks, and where a tick out of time stopped (`shared/agents_on.py`) |
| `ISSUE_RUN#<scope>` | `<owner/name>#<n>` (lower case), `<owner/name>#<n>#triage` | one GitHub issue's run of each stage, ever (the triage stage's beside the act one): `agent_id`, `agent_run_id`, `engineering_run_id`, `feedback_id`, `claimed_at`, `stage`; create-only, written in the run's start transaction — see "Triggers and budgets" |
| `ISSUE_TRIAGE#<scope>` | `<owner/name>#<n>` (lower case) | an issue's trusted triage: `kind`, `severity`, `priority`, `triage` (the `voc-triage/1` record as JSON), `run_id`, `task_id`, `agent_id`, `written_at`, `written_by`; create-only, written by voc-engineering-runtime alone at a triage run's end (every other voc-agents writer is denied it) — see "Triggers and budgets" |

Index: `gsi1-by-agents-listing`. Inside a workspace the agent, workflow, run and event keys start `WS#{ws}#`, and each
agent and workflow also has a `WS#{ws}#AGENT_REGISTRY` row, which the workspace's export and hard delete walk
(`shared/agents_store.py`). The engineering keys (`ISSUE_RUN#`, `ISSUE_TRIAGE#`) carry the engineering scope:
the workspace's id inside a workspace (8.00.00), else the deployment's own, `default` unless `-c engineeringWorkspace`
names the default workspace. Agents are archived, never deleted, but a workspace's archived one its admin deletes for
good (above, "Deleting for good"). The table (`createEncryptedTable` in
`core-stack.ts`) is encrypted with the stack's customer-managed KMS key, has point-in-time recovery and is
kept while the platform runs (its TTL attribute `ttl` is set only on the GitHub App flow's single-use setup states,
a day after they are made), kept on stack deletion by default (`protectData`) and deleted with the stack only
under `-c protectData=false` (pinned by `lib/stacks/memory-agents-stack.test.ts`; back up first, [Deployment → Teardown](deployment.md#teardown-with--c-protectdatafalse-back-up-first)); plan rows inherit that.

## Plans — approved assistant plans on the same runtime

An approved AI-assistant plan (`voc-plan/1`, [docs/assistant-plan-mode.md](assistant-plan-mode.md)) runs on
`voc-agent-run` too. The execution input `{run_kind: 'plan', plan_id}` (execution name = plan id) takes the
`Start` choice to the plan branch; agent runs keep `{agent_id, run_id}` and `Init`. Before `Start`, the `RunScope`
choice sets `$.run_scope` (`{workspace_id}` for a run in a workspace, whose input names it; `{}` for the deployment's),
which every Lambda payload passes on beside its ids, so the conductor and the
steps bind a state's workspace before any read, and the two failure states mark the run's or the plan's
own row failed only when it is of the run's scope ([multi-workspace.md](multi-workspace.md#the-project-plan-phase-3)). A plan
approved in a workspace waits on its source and scraper runs in that workspace (its META's `workspace_id`); approving
it needs membership there, and the approver's membership is re-checked before every step and wait. Since 8.00.00 its
`agent_run` wait reads its agent's run in the plan's own workspace too (`WS#{ws}#AGENT#{agent_id}` / `RUN#…`: a
workspace's agents run in its keys), never the deployment's or another workspace's row of the same ids.

```
Start ─▶ (run_kind = plan) PlanDecide ─▶ PlanRoute
  execute ─▶ Map(≤ 3 steps): PlanPrepare(conductor) ─▶ voc-plan-step ─▶ PlanRecord(conductor) ─▶ PlanDecide
  wait    ─▶ PlanWait(wait_seconds) ─▶ PlanDecide
  finish  ─▶ Done
Any task error ─▶ PlanRecordFailure (conductor, action 'plan_fail') ─▶ Fail
```

- **`plan_decide`** (`agents/conductor/plan_decide.py`) starts an approved plan, ends a cancelled / expired /
  finished one, then settles: a step still `running` (its result was lost) fails; a paused step older than
  30 minutes fails; each `waiting` step is polled; a ready `wait` step starts waiting; a pending step after a
  failed, skipped or cancelled one is `skipped`. Then `execute` up to 3 ready write/think steps, else `wait`
  (30 s for the first hour or while a step waits for its approver, then 120 s — a 24 h plan stays far below the
  Step Functions history limit), else `finish`: `completed`, or `completed_with_errors` with a summary naming
  every failed and skipped step.
- **`plan_prepare`** (`plan_execution.py`) claims the step (`pending` → `running`), applies the caps (model
  calls 60, background jobs 7 per plan), re-checks the approver in Cognito (`agents/plan_identity.py`:
  `AdminGetUser` — exists, enabled, same `sub`; `AdminListGroupsForUser` for an admin-only tool or pack, and for
a think step in a pack with admin-only reads, `admin_read_packs` = scrapers, settings, agents, participants) and
  builds the plan-step event: `{plan_id, step, resolved, think_outputs, claims, approved_pending?}`. The claims
  are the approver's (`sub`, `cognito:username`, `voc:acting_subject` = sub, `voc:principal = plan:{plan_id}`);
  `cognito:groups` is `users`, and `admins,users` only for an admin-only step whose re-check confirmed it (or a think step of those packs while the approver is still an admin — otherwise it reads as a user). A
  refused approver (disabled, deleted, demoted) fails the step and stops the plan (`failed`, open steps skipped);
  a directory fault fails just that step, closed.
- **`voc-plan-step`** (TypeScript, built from `lambda/stream`: `src/plan-step/handler.ts`) does the matching and
  the write, as the approver, through the same REST route the SPA approval card calls. The state machine invokes
  it directly, so the conductor never runs a write and never waits on one (its timeout is 5 min, the plan step's
  300 s). Only a throttle is retried there — any other Lambda error might have written, so it is recorded.
  Every answer carries `model_calls` (the Converse calls the step made: 0 for a pure write, the free-field fill
  or the think rounds otherwise) and a `done` write its `fingerprint` (canonical tool + arguments of the executed
  write, stored on the step). Since 8.00.00 the event carries the plan's `env`, the approving page's window, reply
  language and date basis stored on its `META` (`lambda/shared/plan_env.py`); a field it lacks falls back to the
  runner's default (a 30-day feedback window, the route's default response language, the imported-date basis). Think steps get the
  read-only server tools of their pack plus `core`, never web search, the plan tools or the user directory
  (`list_users`, `get_user_access`).
  `lambda/api/test/test_plan_cross_track.py` drives the Example Air plan through the route and this conductor on the
  runner's recorded answers (`lambda/shared/test/fixtures/plan-step-example.json`, regenerated by
  `lambda/stream/scripts/write-plan-step-fixtures.mjs`).
- **`plan_record`** keeps only the declared outputs (`produces`), verifies a paused write's fingerprint
  (`canonical_write_fingerprint(tool, args)`) before storing it for the approver (`pending_json` +
  `pending_fingerprint`), fails a step the approver resolved whose `done` reports any fingerprint but the approved
  write's (never stored as done), counts model calls, and fails a
  never-pre-approvable write reported done without an approval, and any card-only write (`CARD_ONLY_WRITE_TOOLS`
  in `plan_contract.json`) reported done at all (tripwires: the plan step must pause or refuse them).
- **Waits** (`agents/plan_waits.py`) read status rows by key — `SOURCE_RUN#{source}` / `SCRAPER_RUN#{id}`
  (aggregates), `PROJECT#{id}` / `JOB#{id}` (jobs) and `AGENT#{id}` / `RUN#{run_id}` (agents, an `agent_run` wait)
  — and learn a status and a count, never content. Default timeout 60 minutes (`timeout_minutes` up to 24 h).

Rows (`voc-agents`, `shared/plans_store.py`): `PLAN#{plan_id}` / `META` (approved plan as canonical JSON, its
sha256 `fingerprint`, approver sub + username — never in a view —, status, conversation id, timestamps,
`model_calls`, `summary`; `gsi1pk=PLANS#{approver_sub}`, `gsi1sk={created_at}#{plan_id}` on the existing
`gsi1-by-agents-listing`, so no new index), `PLAN#{plan_id}` / `STEP#{step_id}` (status, outputs, error, the
paused write, the approved write, fingerprint) and `PLAN#{plan_id}` / `EVT#{seq:08d}` (journal). Every transition
is conditional on the row's current status, so the API and the runtime never write over each other.
`PLANCAP#{approver_sub}` / `META` counts the approver's active plans: `create_plan` adds 1 in the same
transaction as the plan rows, on the condition `active < 3` (409 beyond it, so concurrent approvals cannot pass
the cap), and every terminal transition of a plan marked `holds_slot` (finish, cancel, expiry, a failed start)
subtracts 1 in the same transaction as that transition, while the row is there and counts one (8.00.00: an erasure by
email deletes the row; a plan that ends after it ends all the same, and the next approval starts the count at 1).

Routes (Agents API, under the existing `/agents/{proxy+}` — no new API Gateway resource; NOT admin-only, owner
checks in the handler, classified open in `test_route_admin_gates.py`):

| Method | Path | Who | Answer |
|---|---|---|---|
| POST | `/agents/plans` `{plan, conversation_id?, env?}` (`env` since 8.00.00: the page's `days`, `response_language`, `date_basis`) | any signed-in user (never a delegated MCP/agent credential); the caller is the approver | 202 `{plan_id, status: 'approved'}`; 400 `{success: false, message, errors: [{step?, field?, message}]}` (`shared/plan_schema.validate_plan`; `settings`, `participants` and admin-only tools only for admins); 409 with 3 plans already active (atomic counter, above) |
| GET | `/agents/plans?limit=` | the caller (403 for a delegated credential) | `{plans: [{plan_id, status, goal, created_at, updated_at}]}`, newest first |
| GET | `/agents/plans/{plan_id}` | the approver, admins (else 404; 403 for a delegated credential) | `{plan: PlanView}` (outputs ≤ 500 characters each, a paused step's `pending: {tool, args, reason, fingerprint}`) |
| POST | `/agents/plans/{plan_id}/cancel` | the approver, admins (403 for a delegated credential) | `{plan}`; 409 once finished. No new step starts, a running write finishes; open steps → `cancelled` |
| POST | `/agents/plans/{plan_id}/steps/{step_id}/approve` `{fingerprint}` \| `decline` | the approver only (an admin or a delegated credential gets 403) | `{plan}`; 409 unless the step is `needs_approval` and the plan running. Approve REQUIRES the `fingerprint` of the `pending` the card showed (400 without a 64-hex one) and is a conditional update on the stored `pending_fingerprint`: a different paused write is 409 "This step changed; review it again". It re-runs the step with exactly those arguments; decline fails it and skips its dependents |

Expiry: a proposal's 30-minute approval window is the plan card's, by design (8.00.00): nothing is stored before
approval, so there is no proposal row for the server to expire, and none is needed. `POST /agents/plans` validates the
whole plan again when it is approved (`shared/plan_schema.validate_plan`, with the approver's packs and admin rights
as they are then), the conductor re-checks the approver in Cognito before every step, and each write is checked by
its own REST route when it runs, as the approver. The window only keeps a person from approving a view that has gone
stale. An approved plan that has not started within 24 h is `expired` — written by the next read or decide.

## Infrastructure and IAM

| Lambda | Stack | Trigger | Grants (exact) |
|---|---|---|---|
| `voc-agents-api` (`agents_handler.py`) | Api | `/agents`, `/agents/{proxy+}`, `/workflows`, `/workflows/{proxy+}` (Cognito) | agents Get/Put/Update/Query (no DeleteItem; an issue's triage rows and a Kiro key's model listings write-denied); aggregates GetItem; KMS through DynamoDB; StartExecution on voc-agent-run (agent runs and plans); Stop/DescribeExecution on its executions only; voc-workspaces membership, freeze and mark reads; with the engineering agents on, the module's reads and writes (`engineeringReads` in `lib/stacks/api-assistant-lambdas.ts`, `lib/stacks/api-engineering-run-reads.ts`), part of them in VocCoreStack's customer-managed policies `AgentsApiEngineeringPolicy`, `AgentsApiKiroKeyWrites` and `DenyKiroListingWritesPolicy` (`lib/stacks/api-core-policies.ts`) |
| `voc-agent-heartbeat` | Processing | EventBridge `rate(15 minutes)` | agents Get/Put/Update/Query (the rows other roles own write-denied: the hard cap, the connections, the triage rows, the Kiro listings); feedback Query; aggregates Get/Query and its scheduled-run record; StartExecution; voc-workspaces freeze, mark and membership reads; with the engineering agents on (the default; `lib/stacks/agent-heartbeat-engineering.ts`): invoke `voc-engineering-start` by unqualified name, voc-engineering GetItem on `WS#<scope>#RUN#*` only (`default` and one workspace id), Cognito AdminGetUser + AdminListGroupsForUser on the user pool (the owner's re-check) |
| `voc-agent-conductor` | Processing | voc-agent-run tasks | agents Get/Put/Update/Query (the same Denies); aggregates GetItem; jobs GetItem (plan waits); raw `prototypes/*` and `ws/*/prototypes/*` read (the AI judge's prototype); Cognito AdminGetUser + AdminListGroupsForUser on the user pool (plan approver re-check); voc-workspaces membership reads; SendMessage memory-extract; publish on the realtime `runs` namespace; invoke `voc-projects-api` by unqualified name (it verifies every claimed result as the agent); with `-c emailFrom` only, invoke `voc-agent-decision-mail` by unqualified name (`InvokeDecisionMail`); Bedrock allowlist |
| `voc-agent-decision-mail` (with `-c emailFrom` only; `agents/decision_mail/handler.py`) | Processing | the conductor's asynchronous invoke when a run enters `needs_human` (no retry) | agents GetItem; aggregates Query, PutItem and UpdateItem pinned by `dynamodb:LeadingKeys` to `AGENTMAIL` and `WS#{one id}#AGENTMAIL`; voc-workspaces membership reads (role and status projections); Cognito AdminGetUser + AdminListGroupsForUser on the user pool; `ses:SendEmail` from exactly the `-c emailFrom` address (`ses:FromAddress`); KMS; no delete |
| `voc-agent-nodes` | Processing | voc-agent-run `ExecuteNode` / `PollNode` | agents Get/Put/Update/Query (the same Denies); aggregates Get/Query; raw `prototypes/*` and `ws/*/prototypes/*` read; `bedrock-agentcore:InvokeGateway` on the web-search gateway when it is deployed; invoke `voc-projects-api`, `voc-metrics-api` and `voc-memory-api` by unqualified name; Bedrock allowlist |
| `voc-agent-persona-panel` | Processing | voc-agent-run `PersonaPanel` | agents Get/Put/Update/Query (the same Denies); aggregates GetItem; raw `prototypes/*` and `ws/*/prototypes/*` read; invoke `voc-projects-api`; Bedrock allowlist |
| `voc-plan-step` (Node.js, `lambda/stream/src/plan-step/handler.ts`) | Processing | voc-agent-run plan Map (invoked by the state machine, never by the conductor) | aggregates GetItem + Query; feedback read (think steps' `search_feedback`); voc-workspaces reads of the approver's membership, the workspace's status and slug, and the freeze and mark; KMS decrypt; `cognito-idp:AdminGetUser` on the user pool (8.00.00: the approver's verified email for a think step's board search, asked at the call, never in the step's event); Bedrock allowlist (InvokeModel + stream); invoke by unqualified name exactly the projects, metrics, feedback-form, settings, scrapers, memory, agents, integrations and feedback-edit API Lambdas and, for think steps' reads (8.00.00), the Radar and engagement APIs (`PLAN_STEP_DELEGATES`; never the users API — user writes are card-only and think steps never get the directory); no table writes |

No runtime role holds a projects-table grant, and only the heartbeat and `voc-plan-step` read the feedback table.
The Projects, Metrics and Memory API names come from `lib/utils/function-names.ts`, which both stacks use: Processing deploys
before Api, so a construct reference would be a cycle. `voc-plan-step`'s delegate names come from the same file.

## Prototype tester pins

When a run builds a prototype, testers can drop pins on it and leave threaded comments through the prototype's pin
form ([feedback-forms.md → Prototype pin forms](feedback-forms.md#prototype-pin-forms-form_type-prototype_pin)). Two
workflow steps use them:

- **`collect_prototype_feedback`** reads the open pins on the run's prototype through the Projects API, as the
  agent (`agents/pins.py`). Pins the injection screen flagged are left out for a person and counted. Nothing is
  written to the project; the pins reach the next revision only through the run context. When the pins cannot be
  read, the revision continues from the review alone.
- **`revise_prototype`** builds a new revision with the pins as DATA and marks the pins it addressed as
  `addressed`. The conductor resolves addressed pins only after a later review passes (the persona panel agreed on
  the prototype, or the final review passed). Until then a person sees them as addressed, not resolved.
