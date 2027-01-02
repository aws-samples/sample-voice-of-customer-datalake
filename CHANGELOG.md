# Changelog

All notable changes to the Voice of Customer (VoC) Data Lake are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

**Versioning.** Releases are numbered `MAJOR.MINOR.PATCH` and written here with two-digit minor and
patch parts (`2.09.00`). `package.json` (repo root, `voc-datalake/`, `voc-datalake/frontend/`) carries
the same number in strict SemVer (`2.9.0`), because npm rejects leading zeros; `scripts/check-version.mjs`
(a `validate.sh` step) fails when the two disagree. A **major** bump marks a redesign or a breaking
change to an API, a stack or stored data; a **minor** bump adds or changes behaviour; a **patch** is a
fix, a test, a doc or tooling only. Every change that lands bumps the version and adds its entry here
(see `.kiro/steering/changelog.md`). `2.x` starts with the Kiro redesign; `0.x` releases are kept below.
Read the **Upgrade notes** of each release before deploying over an existing stack.

The frontend build identifier is the short git commit SHA injected at build time; it is separate from
the platform package version.

## [Unreleased]

## [8.00.00] - 2026-12-28

Workspaces: one deployment serves many teams or customers, each with its own data, settings, members, credentials,
logs, costs, exports and deletes. The release also adds autonomous engineering agents, voice personas, the Validate
step, persona focus groups, the prototype builder and the import wizard, audits every accepted REST write, and takes
erasure into every copy the platform keeps. **Major:** it re-keys two feedback indexes, so it cannot be deployed over
an existing stack in one update, and it changes an account-wide Bedrock setting by default. Read the Upgrade notes
before deploying over 7.09.05 or earlier.

### Added

- **Workspaces** ([multi-workspace.md](docs/multi-workspace.md)): one deployment holds many workspaces in the same
  tables, buckets and Lambdas (the pool model). Inside a workspace every DynamoDB key starts with `WS#{ws}#`, every S3
  object sits under `ws/{ws}/`, and the app's addresses are `/workspace/{slug}/…`. A person who belongs to several
  workspaces chooses one in the workspace picker. Isolation is enforced in code, on the API and MCP as well as in the
  web app. A new deployment starts on workspaces with no flag needed: a platform admin who signs in first is asked to
  create one.
- **Platform admins and the platform console:** the Cognito group `platform-admins` creates workspaces, lists every
  workspace in Administration → Workspaces → All workspaces, and can enter any workspace as its admin. Each entry is
  audited, and so is each grant and revoke of the group (`PUT /users/{username}/platform-admin`). Platform admins also
  set what every workspace shares: the default theme and the operational alerts.
- **Members and roles per workspace:** a person is a viewer, an editor or an admin in each workspace, with a different
  role in each. Workspace admins add people by email on the Members page, change roles and remove members, and any
  member can leave. With `-c emailFrom`, an existing account added to a workspace gets one notice email. Deleting a
  user first removes their memberships, each audited. `scripts/workspaces/orphan_members.py` removes, audited, the
  memberships of accounts that no longer exist ([multi-workspace.md → Invites](docs/multi-workspace.md#invites)).
- **A workspace's own admins:** the deployment's `admins` group grants nothing inside a workspace. There, what is
  admin-only follows the person's role in that workspace: the Data Explorer, Home's "needs your decision" cards, the
  engineering agents' tabs, the Registry and the flow templates, the AI assistant's admin-only tools and their approval
  cards, the participants tools, and every feedback read's category access ([categories.md](docs/categories.md)). A
  deployment admin who is only an editor or a viewer there gets what that role gets. The user directory tools stay
  with `admins` in every scope, and `set_user_access` needs both. Assistant plans judge an admin-only step by the
  deployment's `admins` group, as `POST /agents/plans` does.
- **Configuration per workspace** ([multi-workspace.md → Per-workspace configuration](docs/multi-workspace.md#per-workspace-configuration)):
  brand, categories, dimensions, source profiles, category access, model picks, which plugins run (Workspace settings →
  Plugins, within what the deployment offers), Radar with its own Exa key, memory, conversations, logs, MCP tokens,
  feedback forms and boards, participants (only the workspace's admins and an entered platform admin see or change
  them), the morning brief and its email on or off ([briefing.md](docs/briefing.md)), review links, the Documents
  Library, company context and design references, the email intake and the Data Explorer. A workspace's general agents,
  workflows and assistant plans are its own and run in it, and so are its engineering agents: connections and their
  credentials, runs, knowledge, scorecards, the hard cap, the Fable switch, the roles' model choices and the GitHub
  Issues follow. The S3 import stays deployment-wide, and its API serves a workspace's own files. Before the migration
  into `default`, a project create from any other workspace is refused (400 `projects_in_deployment`).
- **What a workspace's admins see of their workspace:** on Workspace settings, its own logs (validation failures,
  processing errors, scraper runs) and, with the engineering agents, its own Kiro API key; on Agents → Connections and
  in the setup guide, its own GitHub Issues source and connections; on a source card, its own webhook address
  (`/webhooks/{plugin}/{ws}`); and in Source settings, each source's last scheduled run in the workspace, which
  `GET /sources/status` with `X-Workspace-Id` returns as `scheduled_run`
  ([plugin-architecture.md](docs/plugin-architecture.md)). System errors and alerts stay in Administration.
- **Logs and model calls counted to their workspace** ([multi-workspace.md](docs/multi-workspace.md)): each
  workspace's pass of a scheduled job names the workspace on its log lines, the deployment's own pass reads
  `DEPLOYMENT`, and Administration → System → Logs leaves the workspaces' lines out. The public form, room vote and
  review link routes, a webhook delivery and the global MCP endpoint count their log lines and model calls to the
  workspace their stored row names, never to a request header. Every Bedrock, Comprehend and Translate call (persona
  work, images, scanned PDFs, the product extract, a scraper's Auto-detect) is counted to its workspace, and the
  Bedrock calls use that workspace's model picks.
- **More of each workspace is its own:** the company memory a finished agent run or a project chat is learned into,
  only while its owner still edits there ([memory.md](docs/memory.md)); a manual import's paste parse job, pasted text
  included ([import-wizard.md](docs/import-wizard.md)); its delete records, also copied into its own audit; and its
  erasures' review lists. A person's Product tab caps (60 link reads, 60 file reads and 20 extracts a day) are one
  across every workspace. A deployment born on workspaces refuses an ingestor run that names no workspace, and no new
  workspace may take the slug `login`.
- **Credentials per workspace** ([multi-workspace.md → Credentials](docs/multi-workspace.md#credentials)): one SSM
  Parameter Store SecureString per plugin, `/voc/ws/{ws}/credentials/{plugin}`, standard tier, encrypted with the
  deployment's KMS key and made by the plugin's first save. Each plugin's ingestor runs as a role of its own that reads
  only its own plugin's credentials.
- **Workspace export** ([multi-workspace.md → Export and delete](docs/multi-workspace.md#export-and-delete)):
  workspace admins export the whole workspace as one ZIP (JSONL per entity, the workspace's objects and a
  `manifest.json` of what it holds and leaves out), downloaded through an audited 15-minute link for 7 days. It holds
  the participants (never an address guard, a token hash or an ask's sender address), the prioritization board (a
  room vote's ballot reads `anon`), the roles' model choices, the Fable switch and the engineering agents' rows, every
  engineering row and transcript scanned for credentials and redacted first. Members' conversations, personal memories
  and credentials are never exported, and the manifest says why. The export card refreshes on a push notice.
- **Project import into a workspace** ([project-export.md](docs/project-export.md)): the operator script
  `project-import.py` takes `--workspace <id or slug>` and writes a bundle's projects into that active workspace. On a
  deployment on workspaces an import without `--workspace` is refused before anything is written, and `--workspace` on
  one that is not is refused too.
- **Workspace hard delete**, on by default (`-c workspaceHardDelete=false` turns it off; the request then answers 403):
  Workspace settings → Delete workspace offers an export first, needs the slug typed and a legal basis, and removes
  everything in the workspace, with a tombstone per deleted item, after a 21-minute fence during which a platform admin
  can cancel it. Messages in flight during the fence are held, and a cancel replays them; the workspace's counters are
  then rebuilt by a daily run (05:10 UTC) from the days the aggregator skipped. It also removes the workspace's
  engineering credentials (each under its own SSM segment, held there by an explicit Deny), its MCP tokens and OAuth
  grants, its paste parse jobs and an upload that lands after the delete started. Its verify pass checks each sweep
  positively and records what is left per sweep. A platform admin reads its progress with
  `GET /platform/workspaces/{ws}/delete`. Once a workspace is not active, the engineering agents stop writing in it
  (409 `workspace_not_active`; a Stop still works).
- **Trial workspaces** ([multi-workspace.md → Trial workspaces](docs/multi-workspace.md#trial-workspaces)): a platform
  admin creates a trial of 14, 30 or 60 days with a starter pack (forms, categories, people with a role playbook). At
  its end the trial pauses its plugins and forms and deletes nothing, until a platform admin extends or converts it.
- **Cost per workspace** ([multi-workspace.md → Cost per workspace](docs/multi-workspace.md#cost-per-workspace)):
  every Bedrock, Comprehend and Translate call and every image is counted to its workspace, and a daily rollup gives
  platform admins an estimate from AWS list prices in Administration → Workspaces → Costs. It is an estimate, never a
  bill.
- **A daily token cap per workspace**, `-c workspaceDailyTokens=<n>`, off by default and with no fixed cost
  ([multi-workspace.md](docs/multi-workspace.md#a-daily-token-cap-per-workspace)): once a workspace has used `n` tokens
  in the UTC day its Bedrock calls are refused (429 `workspace_token_cap`, and the assistant says so), a streamed call
  too: the Product tab's extract is refused once the day is used up, and its stream's tokens count. The deployment's
  own calls are never capped.
- **The migration into `default`** ([multi-workspace.md → The migration into default](docs/multi-workspace.md#the-migration-into-default-3h-m0-to-m4)):
  operator scripts in `voc-datalake/scripts/workspaces/` move an existing deployment's own data into a workspace named
  Default, whose members are the deployment's people with the roles they had. Every command is a dry run until
  `--apply`, and nothing runs from the app or by itself.
- **Autonomous engineering agents**, deployed by default
  ([autonomous-engineering.md](docs/autonomous-engineering.md)): connect a repository, and agents (builder, fixer,
  reviewers, gate runner, coach and more) turn an issue into a reviewed pull request. Each agent runs in its own Amazon
  Bedrock AgentCore Runtime session behind deterministic quality gates, review rounds and a person's go, and a person
  always merges. They run on the native harness or on Kiro CLI, on the model chosen per role or per run, within a
  monthly hard cap per flow that runs started together cannot pass. Nothing costs
  anything until an administrator connects a repository and starts a run. `-c engineeringAgents=false` leaves them
  out.
- **Engineering connections** ([autonomous-engineering.md → Repository connectors](docs/autonomous-engineering.md#repository-connectors)):
  an in-app GitHub App flow, a fine-grained token for one repository, work on any public GitHub repository (read only
  or through a fork), and GitLab, on gitlab.com or a self-managed instance whose public https address is named once when
  the connection is created. Token connections refuse private repositories and classic tokens. A GitLab project access
  token gets a rotation reminder 14 days before it expires, and Administration's Needs attention lists the tokens to
  rotate. A connected repository can also feed the GitHub Issues source. A run on a fine-grained-token connection
  comments on and labels its own issue, through the broker only and behind the token owner's own go (the comment says
  whose token posted it); the token card asks for Issues (Read and write) only for that, and without it those writes
  are refused while the run goes on.
- **Engineering agents inside a workspace** ([autonomous-agents.md](docs/autonomous-agents.md)): a workspace admin's
  agents list seeds the workspace's own Issue triage, Bug fixer and Feature builder (disabled), so its setup guide finds
  them. The `voc-agent` label is asked for with the workspace's own GitHub App key, and Check installation moves a
  GitHub App made in the workspace to the workspace's own webhook address, with an audit row.
- **The engineering run workspace and registry:** each run has a live page at `/agents/engineering/<run>` with its
  flow, its agents' sessions, steering and an inspector; the Registry composes every role's card; a library of 30
  skills is read on demand; and the cards, skills, flows, gates and agent images are files in
  `voc-datalake/templates/orchestration/`, checked by `npm run orchestration:validate`.
- **The way of working in engineering flows**
  ([autonomous-engineering.md](docs/autonomous-engineering.md)): a run records its starter's way of working at its
  start. For a person working Human-driven the run stops before every step that commits; for AI-assisted each
  committing step waits for a person's go on it, given with **Give the go** in the run workspace
  (`POST /agents/engineering/<run>/go` with `{step}`); AI-driven runs as before. The broker still checks the mode
  live before every push.
- **The PR review flow starts on a pull request** ([autonomous-engineering.md](docs/autonomous-engineering.md)): an
  administrator, acting for themselves, starts it with Start a run and the pull request number
  (`POST /agents/engineering/runs` with `pull_request`), or restarts a review run. It refuses a pull request that is
  missing, closed or merged, reviews its head commit, maps the pull request's changed files to PR reviewers (10 a
  page, on GitHub, GitLab and a self-managed GitLab), and runs to its comment without stopping at a person. Automations
  cannot run it: saving an automation that picks such a flow, or turning one on, is 400 and Enable is 409
  (`review_flow_needs_a_person`), and an automation saved on one before is skipped on each due tick with the reason
  `review_flow`.
- **Maps by pages:** a flow step that maps by `history` or `pr_pages` runs: the coordinator counts the pages, each
  mapper reads its own page (50 commits, or 20 pull requests with their review threads), and its notes are drafted
  into the repository's knowledge pack. A new read-only `pull_requests` read lists a repository's pull requests on
  GitHub and GitLab. A launch on a page whose skill lacks that page's tool is refused with how to fix it.
- **The code knowledge base** ([code-knowledge-base.md](docs/code-knowledge-base.md)): the engineering agents' index of
  a repository at each commit (tree-sitter, 16 languages), and knowledge packs an administrator approves or rejects.
  Every run builds it at its commit with no network
  ([code-knowledge-base.md → In a run](docs/code-knowledge-base.md#in-a-run)), and the agents that read code query
  it (search, symbols, callers and callees, modules, the overview, a change's impact across packages).
- **Memory and learning steps in engineering flows**
  ([autonomous-engineering.md → The flow a run follows](docs/autonomous-engineering.md#the-flow-a-run-follows),
  [memory.md](docs/memory.md)): a `memory` read recalls the engineering agents' memory of its scope and the run's
  company memory. A memory write saves by its scope: `repo` saves what the run learned of the repository as the
  connection's repository memory (one versioned entry per topic, with provenance), `person` saves a short note to the
  starter's own memory (live for a person working AI-driven, otherwise in their Needs review), and `role` drafts role
  lessons. A `learning_loop` step runs Learn over the attempts so far.
- **People's reactions as failures to learn from**
  ([autonomous-engineering.md → People's reactions on the host](docs/autonomous-engineering.md#peoples-reactions-on-the-host)):
  a pull request people closed without merging, or whose merge they reverted, is a `pr_rejected` failure; one merged
  and then heavily edited within 14 days is a `heavy_edit` failure. Each is charged to the agent whose patch the run
  pushed and learned in the next run of that role on the same connection.
  `GET /agents/engineering/<run_id>/retrospective` lists them.
- **Engineering reports:** at a run's end its commit reports, its pull request's and its goal report are built, the
  goal report again after each lesson. The pull request's description links the run's PR report.
- **Dependency caches** ([autonomous-engineering.md → The dependency caches](docs/autonomous-engineering.md#the-dependency-caches)):
  once a run's commit is cached, every artifact its `package-lock.json`, hashed `requirements(-dev).txt` and
  `Cargo.lock` pin is downloaded from the public registries only, by URL and hash, and the gate's dependency step
  installs offline from them. No new flag and no fixed cost.
- **Skill benchmarks:** a coach's proposed skill version is measured in its own AgentCore session (checks run without
  network, Converse without cache points or a stream, so the two versions compare on one loop) and the verdict is
  recorded. A repository connection can have its own benchmark cases, at most 10 live (Agents → Skills → a connection
  → Benchmark cases; `GET`/`PUT /agents/engineering/connections/<id>/benchmark-cases[/<case>]`). A version that passes
  never applies itself, in AI-driven mode too: an administrator accepts it (TENETS.md tenet 3).
- **Curating the engineering agents' knowledge** ([autonomous-engineering.md](docs/autonomous-engineering.md)):
  administrators of each workspace approve, edit, forget and restore the agents' repository and role memories with
  their history; run a retention pass, previewed first, that hides stale memories and drafts (it never deletes);
  promote a connection's skill version to shared; add a claim to a knowledge pack; and raise a held run's caps with a
  reason. Each write leaves an audit row (who, what, ids, never content).
- **Cross-run Learn**, weekly by default (`-c engineeringCrossRunLearn=weekly|off`): once a week each flow's runs of
  the last 28 days are read for recurring failures, times and costs, within the flow's budget. Lessons and skill changes
  are only proposed and wait for an administrator, who can also start a flow's pass now from Runs.
- **The native harness caches prompts, compacts and streams** ([autonomous-engineering.md](docs/autonomous-engineering.md)):
  Converse cache points for the models whose Amazon Bedrock card supports explicit prompt caching, with cache reads
  and writes priced in the run's cost cap and spend; a conversation near its input budget (100,000 prompt tokens) is
  summarised and its last ~20,000 tokens kept; and model calls stream (ConverseStream), ending only after 300 s without
  an event or 30 minutes in all.
- **Engineering file tools** ([autonomous-engineering.md → Fences and tools](docs/autonomous-engineering.md#fences-and-tools)):
  `edit_file` changes one checkout file by exact text replacement and keeps its line endings and executable bit;
  `read_file` reads in pages (at most 2,000 lines or 50 KB); a long `run` output shows its head and tail and keeps the
  whole in a file `read_file` pages. The library skills undo and restore a fix with `edit_file`. Every role's card has
  a new template version for these tools.
- **Claude Fable 5.2 on both harnesses:** a judgement seat, a role (Agents → Registry → a role's Model) or a run (Model
  for this run) can run Fable 5.2. On the native harness it runs on Amazon Bedrock under the account's data retention
  mode. On Kiro it runs the Fable model the scope's Kiro key listing names, under Kiro's terms, billed in Kiro credits:
  it does not depend on the account's Bedrock data retention mode or on `-c engineeringFableRetention`. While the
  listing names none, the choice is refused at the save, the start and each launch (Refresh models on the Kiro CLI card
  fixes it).
- **Engineering deploy options** ([deployment.md](docs/deployment.md#engineeringagents)): `-c engineeringKiroRegion`
  (default `us-east-1`) for a Kiro API key from another Kiro region; `-c engineeringKeptStores=true` to turn the agents
  back on after they were turned off under `protectData`; and `-c engineeringTranscriptDays=<n>`: an ended run's
  transcripts expire after 365 days by default, deleted once a day by voc-retention, each page recorded first.
- **Talk to the personas by voice**, on by default where Amazon Nova Sonic runs: us-east-1, us-west-2, eu-north-1 and
  ap-northeast-1 ([voice-personas.md](docs/voice-personas.md)). Press **Talk** on a persona and interview it out loud
  in your language. It answers in a synthetic voice, grounded in its profile and in reviews it cites, and the transcript
  is saved as a project document. **Talk it through** on the Product tab interviews the product team. The deployment
  has 3,000 minutes a month (`voiceMonthlyMinutes`), with per-session and daily limits; the citation calls count in the
  voice cost caps. `-c voicePersonas=false` leaves it out.
- **Persona focus groups** ([project-workspace.md → Persona focus groups](docs/project-workspace.md#persona-focus-groups)):
  2 to 6 personas discuss a topic over up to 3 rounds, each citing reviews from its own evidence, and the synthesis can
  be saved as a document. It is always marked synthetic, never feedback.
- **A persona's evidence refreshed without regenerating it**
  ([persona-generation.md](docs/persona-generation.md#refreshing-a-personas-evidence-no-regeneration)): the newest
  matching reviews are added to a persona's evidence, and the persona says how many new ones it does not hold yet. A
  persona edit keeps the persona it replaces as a revision.
- **Personas imported from a PDF** ([project-workspace.md](docs/project-workspace.md)): the import dialog's PDF step
  reads the file's text with the Documents Library's extraction.
- **The Product tab's sources** ([project-workspace.md → Product tab](docs/project-workspace.md#product-tab)): files
  (PDF, Word, PowerPoint, images), public links, typed answers and voice interviews become the product's sources. An
  extract proposes each field of the product description with citations, and nothing is written until a person
  accepts it.
- **Validate** ([project-workspace.md → Validate](docs/project-workspace.md#validate)): test a prototype against the
  PRD's success criteria, with personas (synthetic) and with real testers inside the prototype, then decide from a
  report that judges each criterion on real testers only. The testers' card carries over to every new prototype
  version.
- **The prototype builder** ([prototype-builder.md](docs/prototype-builder.md)): revise a prototype from the
  assistant's chat bubble as a previewed draft, pick tester pins into a revision, restore an earlier version, and add a
  skippable guided walkthrough. A revision says when an inherited visual could not be read, and discarding a draft
  deletes its HTML and every S3 version, recorded.
- **The document canvas** ([document-canvas.md](docs/document-canvas.md)): each project document is a page with an
  outline and its evidence, edited in place (blocks, a "/" menu, Markdown shortcuts). Every save is a new version.
  **Revise from comments** turns review comments into a new version, and the Review menu's persona review asks the
  company personas when the project has none.
- **A document's lineage** ([project-workspace.md](docs/project-workspace.md#lineage)): the Lineage button on the
  document's evidence rail (`GET /projects/{id}/documents/{doc}/lineage`, MCP `documents_get` with `lineage: true`)
  traces each sentence's citations, or the reviews the document was written from, to each review's Silver row and raw
  bucket keys, as the reader may see them. A generated PR/FAQ or PRD cites its reviews sentence by sentence: the prompts
  ask the model to mark each sentence with the reviews it rests on, and the generator stores the marks as `[fb:<id>]`
  citations. Documents generated earlier keep their document-level lineage.
- **Evidence for hand-written documents** ([project-workspace.md → Methodology](docs/project-workspace.md#methodology)):
  a hand-written PR/FAQ or PRD may cite reviews (`cited_feedback_ids`), which become its evidence. A research, PR/FAQ or
  PRD start that reads imported or copied personas with no evidence says so (`personas_without_evidence`).
- **Feedback form reports** ([feedback-forms.md → Report](docs/feedback-forms.md#report)): an event feedback template,
  "Ask why when the score is low" with skip rates, and a report per form (KPIs, segments of at least 5, heatmaps,
  themes with real quotes, an optional AI summary, a one-page PDF) with a comparison across forms. A form save that
  changes its settings keeps the values it replaces.
- **The import wizard** ([import-wizard.md](docs/import-wizard.md)): Data sources → Import a file takes a CSV, TSV,
  JSON or Excel file, says what each column holds, and imports it once a person confirms. A survey export becomes an
  imported form.
- **In-app micro-feedback**, off by default ([micro-feedback.md](docs/micro-feedback.md)): a thumbs up or down and
  "What's missing?" after key actions, sent to a feedback form you choose and left out of the dashboards.
- **Role playbooks** ([playbooks.md](docs/playbooks.md)): a first week on Home for a product manager, a Scrum master,
  QA or engineering, with steps ticked from real activity, and the `playbook` MCP prompt.
- **The leadership view** ([leadership-view.md](docs/leadership-view.md)): Insights → Leadership counts ideas taken to
  prototype, validated decisions and cycle times by month or quarter, with the time saved as a labelled estimate.
  AI-made artifacts record the way of working they were asked in, so "With AI" splits AI-assisted from AI-driven.
- **The model check:** the deployment checks which models it can call (each model's agreement, access and quota), and
  the model pickers, the assistant, plan steps, engineering runs and every other model call use only models that pass.
  Administration → AI models shows the result and offers a new check (`GET`/`POST /settings/model/check`);
  `-c modelCheckEnforce=false` keeps it shown but lets no call read it ([deployment.md](docs/deployment.md)).
- **Web Reviews methods** ([web-reviews.md → Methods](docs/web-reviews.md#methods)): a review page can be read by the
  signed AgentCore browser, from the Amazon Bedrock web search cache through an OpenAI GPT model, or as AgentCore Web
  Search excerpts. **Automatic**, the default, tries them in that order, and each workspace learns which method reads
  each site.
- **Agent decisions by email**, opt-in and only with `-c emailFrom` ([autonomous-agents.md](docs/autonomous-agents.md);
  Account → Preferences, `GET`/`PUT /settings/my-decision-email`): one email when an agent run stops for a decision the
  person sees on Home, once a run and at most 10 a day, in their language, with no review or AI text.
- **Two-step sign-in**, `-c requireMfa=true`, off by default and free
  ([deployment.md](docs/deployment.md#required-mfa--c-requiremfa)): every app sign-in needs an authenticator-app code,
  set up at each person's next sign-in. Passkeys are off while it is on; the board pool is unchanged.
- **An audit row for every accepted REST write**
  ([data-lake-structure.md → Write audit](docs/data-lake-structure.md#write-audit)) of every API: projects, settings,
  feedback boards, participants, feedback forms, chat, workspaces, users, agents, memory, Radar, integrations,
  scrapers, manual import, S3 import, Data Explorer, feedback edits, logs and MCP tokens; of a room vote's opening and
  closing, which the ballots API writes itself with the actor's kind only; and of each write the engineering broker
  makes on a repository host: the route, its ids, the actor and the release, never content and never expiring. A
  workspace's rows go to its own audit, the deployment's to `AUDIT#write#<day>`, and each role may put only that
  partition. A username in a path is never kept. The global MCP endpoint keeps its own audit, and a job worker's writes
  are named by its `job_id`. A row that fails is counted in `WriteAuditFailures` and never fails the write.
- **Counters you can check and rebuild** ([processing-pipeline.md](docs/processing-pipeline.md)): a daily
  reconciliation (04:20 UTC, pay per use) recounts yesterday's counters per scope from the stored reviews and writes the
  `AggregatesMismatch` metric, never a counter. Administration → Taxonomy → Categories and Workspace settings get
  "Rebuild the counters" for one scope and a date range (`POST`/`GET /settings/aggregates/rebuild`). A category
  reprocess job keeps what it changed, review by review ("What changed",
  `GET /settings/categories/reprocess/{job_id}/changes`, [categories.md](docs/categories.md)).
- **A review-date index** ([categories.md → Review date windows](docs/categories.md#review-date-windows)):
  review-date windows read their days from a new keys-only index, `gsi6-by-review-date`, so a large import of old
  reviews no longer slows them. A new deployment uses it from its creation; an existing one after the steps in the
  Upgrade notes.
- **Data catalogues:** `GET /feedback/catalogue?dataset=projects|documents|personas|aggregates|settings|jobs|audit`
  (MCP `feedback_get_catalogue` with `dataset`, and a dataset switch on Data Explorer → Fields) describes a project's
  rows, its documents, persona rows, the `METRIC#` counters and voc-aggregates' configuration (`SETTINGS#`), job
  (`JOB#`) and audit (`AUDIT#`) rows: each stored attribute's type, meaning, the step that sets it, its personal-data
  class and its allowed values ([data-catalogue.md](docs/data-catalogue.md)). A project's other row kinds, voc-jobs'
  rows and a shared ontology are not catalogued yet.
- **Erasure tools for admins** ([source-policies.md](docs/source-policies.md)): `GET /settings/erasure` returns each
  job's `report` and pages on (`?cursor=`, "Show older erasures"); an admin can resolve, with a reason, an erasure
  whose participants part could not finish (`POST /settings/erasure/{job_id}/resolve-participants`), and lift a
  person's refusal to the engineering agents' memory with a recorded reason
  (`POST /settings/erasure/agent-memory-lift`). An erasure can name a room vote's anonymous ballot by the id the vote
  page shows (`field: ballot_id`).
- **PII in other languages**, opt-in per source profile (`pii_llm`,
  [source-policies.md → Names and addresses in other languages](docs/source-policies.md#names-and-addresses-in-other-languages-pii_llm-80000)):
  the enrichment model looks for names and addresses in the languages Comprehend does not read, before enrichment. Pay
  per use, off by default.
- **Web scrapers honour robots.txt** (RFC 9309, [scrapers.md](docs/scrapers.md)): a disallowed page is skipped, and the
  scraper card, its status, its run log and Logs → Scraper runs say so (`skipped_by_robots`). An admin can mark a
  scraper "Ignore the site's robots.txt" for a site they own, also through the assistant's scraper cards.
- **Quarantine for refused messages:** a redact source's message that SQS keeps refusing is kept, redacted, under
  `quarantine/` before a plugin ingestor drops it; a summary-only source's message is never kept. Retention, erasure,
  the export and the hard delete reach them, and the Data Explorer shows them read-only.
- **MCP tools** ([mcp.md](docs/mcp.md)): read-only feedback form tools, the Product tab (`product_get`,
  `product_write`), the Documents Library (`library_search`), the prototype drafts, walkthrough and pins
  (`documents_update_prototype_pin`), the leadership view (`insights_get_adoption`) and the engineering runs;
  `documents_update` takes `restore_from`, `projects_get` takes `persona_ids` or `fresh_for`, `projects_generate` takes
  `step: persona_evidence`, and `company_get_context` takes `design_system` and `my_objectives`. A token made inside a
  workspace acts on that workspace only.
- **Plan mode** ([assistant-plan-mode.md](docs/assistant-plan-mode.md)): a step can pick among options the user
  approved, wait for an agent run it started, and import a company's reviews before it builds from them. Think steps
  read Radar, participant lists and the feedback boards as the approver. On the chat page the assistant reads what is
  set up and running.
- **Push refreshes** ([realtime.md](docs/realtime.md)): the engineering run monitor, the Kiro CLI card and the design
  system section refresh when their job ends. Polling stays the fallback.
- **Runtime alarms** `aggregates-mismatch`, `engineering-pull-request-unrecorded`, `plugin-secrets-refused`,
  `api-4xx-rate` and `retention-failures` (a retention run that died), with the retention runs' alarm also reading the
  worker's Lambda errors ([deployment.md](docs/deployment.md)).
- **Expiring project rows** (`-c enableProjectsTtl`, on by default for a new deployment, off for an existing one until
  it deploys `-c enableProjectsTtl=true`; VocCoreStack records the choice in SSM `/[<prefix>-]voc/projects/ttl`, so
  later deploys keep it, [deployment.md](docs/deployment.md#enableprojectsttl)): voc-projects expires review links 30
  days past their expiry, their routing and registry rows and reviewers' daily rate rows, and each removal gets an
  `AUDIT#delete` record from the table's stream. A value other than `true` / `false` fails the synth.
- **Operator scripts**, each a dry run until `--apply`: `rebuild_radar_counters.py` ([radar.md](docs/radar.md)),
  `replay_stream_failures.py` ([processing-pipeline.md](docs/processing-pipeline.md)), `remove_orphan_ballots.py`
  ([prioritization.md](docs/prioritization.md)), `orphan_secret_keys.py`, which writes under the shared secret's
  lease so a save made meanwhile is kept ([plugin-architecture.md](docs/plugin-architecture.md)), `rekey_feedback.py`,
  which copies every review stored under an old brand key to its source key (one transaction per review, nothing
  deleted or counted twice) and marks each scope done
  ([data-lake-structure.md](docs/data-lake-structure.md#the-feedback-key-and-its-re-key-80000)), and
  `attribute_json_uploads.py`, which records the source of each JSON upload made before 8.00.00 (from its import run or
  its items), so a whole-source erasure deletes it instead of listing it for review
  ([source-policies.md](docs/source-policies.md#delete-all-data-from-a-source)).
- **A read-only check for a deleted workspace's leftovers:** the ops e2e spec `tests/ops-workspace-orphans.spec.ts`
  (`E2E_OPS=1 E2E_ORPHAN_WORKSPACE=<ws id>`) looks in every table, bucket and the credentials path a completed hard
  delete sweeps for anything it left behind ([multi-workspace.md](docs/multi-workspace.md#export-and-delete)).
- **Smaller additions:** the assistant drafts matrix questions; the /chat filter panel has Usefulness; the Radar brand
  list names the sources that feed each brand (`fed_by`); the prototype pins list pages on; the forms widget takes
  `retryDelays`; the Android app form offers Review Language and Store Country; app review collections cut short by
  time go on from a backfill cursor ([mobile-app-reviews.md](docs/mobile-app-reviews.md)); plugin manifests gain the
  capabilities `issueAnalytics`, `scraperConfigs`, `connectors` and `ingestor.githubAppSignIn`
  ([plugin-architecture.md](docs/plugin-architecture.md)); a superseded locked Prioritization row offers "Add a row
  with the newer documents" ([prioritization.md](docs/prioritization.md)); an agent or workflow archived in a
  workspace can be deleted for good (`?permanent=true`, recorded first).
- **Who decides at an agent run's gate** is an option: `gate_decider` on a workflow (`human`, `ai`,
  `ai_then_human`) with a per-agent override, bounded by the agent owner's way of working (AI-driven only for `ai`,
  AI-assisted gets `ai_then_human`, Human-driven a person). The workflow editor's settings and an agent's Settings set
  it ([autonomous-agents.md](docs/autonomous-agents.md)).
- **The AI judge:** at an exhausted loop, a failed gate without a fail path or a spent budget it decides (`ai`) or
  recommends (`ai_then_human`) on the agent's reviewer model; at most 2 more rounds by the judge per run, never more
  budget, and an unusable answer waits for a person. Each decision is a journal event with its rationale, model, tokens
  and the documents judged; the Runs tab and Home's decision cards show the recommendation or decision with its
  rationale and confidence, and a recommendation is pre-selected in the decision form
  ([autonomous-agents.md](docs/autonomous-agents.md)).
- **Workspace settings → Logs → System errors:** a workspace's admins see their own workspace's error lines
  (redacted), never another workspace's; the deployment's admins see the deployment's lines as before
  ([deployment.md → System errors](docs/deployment.md)).

### Changed

- **Region** ([deployment.md → Region](docs/deployment.md#region)): us-east-1 is the default region for a new
  deployment. A new deployment in another region needs `-c region=<that region>`, and an existing deployment stays in
  the region of its VocCoreStack with no flag. Web search's OpenAI GPT models are always called in us-east-1, and never
  under `-c inferenceScope=eu` ([eu-deployment.md](docs/eu-deployment.md)).
- **Administration has eight tabs** ([account-vs-admin.md](docs/account-vs-admin.md)): General, Sources, Taxonomy,
  Privacy & access, AI models, Workspaces, Engineering agents and System. Each section has its own path,
  `/admin/<tab>/<section>`, and the Account page's tabs are `/account/<id>`. Across the app a tab, a section or the
  item open is part of the path, so Back and Forward move between them and a copied link opens the same place.
- **Actions in the UI** ([kiro-design-system.md](docs/kiro-design-system.md)): a row of actions holds at most two
  buttons and the rest go in a menu (for example the workflow editor's toolbar is Save and More).
- **Privacy by default** ([source-policies.md → Sources without a profile](docs/source-policies.md#sources-without-a-profile)):
  a new deployment redacts the personal data of every source without a profile, and a new source profile starts at
  Redact on every deployment.
- **PII checks never fall back silently** ([source-policies.md](docs/source-policies.md)): when Comprehend cannot
  read a form submit, a Data Explorer edit or a voice transcript, the record is marked `pii_check: pending` and checked
  again until it passes, its text then redacted in place. The Silver versions kept while it waited are redacted too,
  each checked on its own text, and the change is recorded. Before, the regex rules' result was kept.
- **Reviews are kept through a Bedrock outage**
  ([processing-pipeline.md](docs/processing-pipeline.md#reviews-stored-pending-on-a-bedrock-outage-80000)): a review
  whose enrichment still fails on its last receive is stored pending, redacted by its source policy, and reads "Not
  analysed yet", never "Other", until an hourly re-enrich pass fills it in. It counts in its day's total and its
  source only. Administration → System → Environment shows how many wait. Before, it went to the dead-letter queue.
- **Retention windows are a platform setting:** a source's window and its legal basis live in one platform row that
  every workspace's items take, edited by the deployment's admins through `GET`/`PUT /settings/retention-windows`
  ([multi-workspace.md → The retention windows' platform home](docs/multi-workspace.md#the-retention-windows-platform-home)).
- **Erasure finds the person's accounts** ([source-policies.md](docs/source-policies.md)): the users API remembers
  which account each address names when it creates or deletes one (a key-only row, no address stored), so an erasure
  by email still reaches a deleted account's rows. The deployment's erasure by email (without a source) deletes the
  person's app and board accounts through the users API's own rules (never the last admin; refusals counted). An
  earlier erasure of the same address in another case counts as the person's. A person's own address change takes
  effect only once the new address is verified (both pools keep the original until then; no screen changes one).
- **Erasure reaches more of the person** ([source-policies.md](docs/source-policies.md),
  [briefing.md → Erasure](docs/briefing.md#erasure)): an erasure by email deletes the person's own conversations and
  personal memories, and takes them off plans (a workspace's own and hidden ones), the flag rows they edited, a list
  board's audience and sign-up row, the engineering runs' messages, reactions and knowledge packs, and a running Radar
  "Scan now". An erasure by name also matches a form's `submitter_name`, board names and
  membership names. A person erased by id also loses their +1s, a legacy scoring label with their username becomes
  "Team member", and an older +1 delete record's address-derived id is replaced. The address leaves free text
  (comments, pin replies, run journals, board text, product documents' records, proposals and the product context),
  replaced by `[removed]` and counted (`free_text_redacted`).
- **Erasure reaches every copy of a review:** an erased review is taken out of other people's conversations and
  memories (each marked `erased_evidence`, a memory then embedded again), out of the morning briefs that cite it
  (rebuilt from what remains), out of documents' derivations, persona jobs' results and the engineering runs started
  from it; the Silver versions that still hold a value a later change replaced are deleted. An email item's inbox
  original and content row go with it, a whole-file upload is rewritten without the erased records
  (`files_rewritten`), a whole-source erasure deletes its uploads no item points at, an item received again on a later
  day loses every date folder, and each S3 import item names its file. A
  retention window, and an erasure that could not judge a product document, close the workspace's exports too, and
  the exports' last sweep waits past an export's timeout.
- **Erasure jobs** ([source-policies.md](docs/source-policies.md)): a workspace's own erasure runs the citation index
  pass in its scope first and reads its last partitions again at its end, so late writes are reached. A row naming no
  workspace is skipped, counted and alarmed instead of failing every erasure. One person's agent-memory erasure runs a
  page a step. A run that died alarms and leaves a failure record; a stalled job reads failed; an invoke older than 40
  minutes is dropped. Refused participants are tried again, up to two more passes.
- **Every delete record is written before its delete**, or the delete is refused (503 `delete_not_recorded`): projects
  (documents, personas, product docs, comments, Library items), boards, participants, conversations and design
  references ([project-workspace.md](docs/project-workspace.md)). A persona's delete removes its objects before its row
  and marks its review threads, and a project delete records the objects S3 refused and sweeps them again.
- **Prioritization ballots have their own partition**
  ([prioritization.md → Storage](docs/prioritization.md#storage)): each ballot is written there, and readers and
  deleters reach both partitions until a board is moved with `move_ballots.py` (Upgrade notes).
- **Silver versions:** a review's Silver version is written before its in-place change, and a change whose version
  cannot be kept is not made (an edit answers 500, the processor retries).
- **A plugin's circuit breaker no longer turns its schedule off:** only `PUT /sources/{source}/disable` does, and the
  "Paused after repeated failures" notice says every run is skipped until the source is reset. A workspace's scheduled
  run records its own run row.
- **Feedback forms take at most 10,000 responses a UTC day each**, after which submit answers 429 `form_daily_limit`;
  an admin can raise a form's cap to at most 100,000 (Settings → Daily responses,
  `POST /feedback-forms/{id}/daily-limit`, [feedback-forms.md](docs/feedback-forms.md)). The widget asks for its
  configuration again after a failed read, and the iframe page is cached 5 minutes by the browser.
- **Secrets move to SSM** ([deployment.md](docs/deployment.md)): the CDN signing key pair and the deployment's
  design-tool tokens are SSM SecureStrings (`/voc/cdn/signing-key`, `/voc/design/integrations`), copied once from their
  secrets by the deploy (the same key pair, so no signed URL breaks).
- **`POST /scrapers` and `POST /integrations/{source}/apps` require `mode`** (`create` or `update`; 400 without it).
- **Persona generation adds by default:** a request that names no `keep_existing_personas` adds personas; only an
  explicit `false` replaces them ([persona-generation.md](docs/persona-generation.md)).
- **The AI-writing gate covers custom documents** ([ways-of-working.md](docs/ways-of-working.md)): an MCP client,
  agent or plan step writes a custom document only for a person working AI-driven, and the assistant refuses a custom
  document while the person's PR/FAQ or PRD writing is locked (TENETS.md tenet 3).
- **Document sections list PR/FAQ before PRD** (tenet 2's order), and blank PR/FAQ and PRD outlines are in the reader's
  language.
- **Board requests as evidence:** agents, plan steps, MCP, Pursue and merges inherit the feature-request flag from the
  personas and documents they build on ([feature-requests.md](docs/feature-requests.md)).
- **Plans** ([assistant-plan-mode.md](docs/assistant-plan-mode.md)): the approval sends the page's window, language and
  date basis, handed to every step, and a plan may hold 7 jobs, so the import → personas → PR/FAQ → PRD → prototype
  plan keeps its PRD step.
- **A threshold trigger counts within an automation's sources**
  ([autonomous-agents.md](docs/autonomous-agents.md#triggers-and-budgets)): per category or per subcategory, from new
  per-source counters that start with this release; until a rebuild covers the window, the run records
  `counts_start`.
- **An agent run's steps read exactly its scope** (`scope.sources`, and subcategories instead of their whole
  category), and the persona, research and document routes accept `subcategories`.
- **Usefulness** ([data-quality.md](docs/data-quality.md)): the product-term point reads a cue-word table for each of
  the nine UI languages, in the review's detected language.
- **Queue messages:** a field the queue does not declare is folded into the item's `metadata` before the source policy
  redacts it, instead of refusing the review; a rating of 0 reads as no rating.
- **Who asked is recorded:** a plan step's write records its plan beside the approver, and a built prototype and its
  revisions record who asked for them.
- **The feedback indexes** `gsi4-by-feedback-id` and `gsi5-by-channel` are keyed on `gsi4pk` and `gsi5pk` instead of
  `feedback_id` and `source_channel` ([data-lake-structure.md](docs/data-lake-structure.md)).
- **MCP:** tools are named by area (`feedback_`, `projects_`, `documents_`, …), and `tools/list` is about 9,810 of its
  10,500 estimated tokens: descriptions are shorter and the id rules are stated once in the server's instructions
  ([mcp.md](docs/mcp.md)).
- **Plugins** ([plugin-architecture.md](docs/plugin-architecture.md)): a manifest's `minPlatformVersion` is enforced,
  a recorded `integrity` hash is checked on every load, and platform code finds plugins only by capabilities (TENETS.md
  tenet 5). An S3 import file of an unsupported type writes a `failed` import-history record.
- **Logs:** `voc-chat-stream` and `voc-plan-step` write every line as one JSON object, and an e2e request's lines,
  plans and plan steps carry `test_run`, so `filter not ispresent(test_run)` drops e2e traffic. The cross-region export
  functions get a 30-day log group, and with AWS WAF on each web ACL logs to its own `aws-waf-logs-` group for 30 days
  with `Authorization` and `Cookie` redacted.
- **Cost estimates price more** ([multi-workspace.md → Cost per workspace](docs/multi-workspace.md#cost-per-workspace),
  [deployment.md](docs/deployment.md#engineeringmodelprices)): Opus 5, Opus 4.8, Sonnet 5, Sonnet 4.6, Haiku 4.5, the
  Stability image models, Translate and Comprehend, from the AWS Price List, beside the 5.5 models and Fable 5.2; a
  Claude Haiku 5.5 call past 100,000 prompt tokens at its long-context price; a model with no price at the dearest
  figure of each part. A `-c engineeringModelPrices` row that names no cache part prices cache reads at its input and
  cache writes at 1.25 times it.
- **The engineering images run Python 3.15** ([deployment.md](docs/deployment.md#engineeringimages)): the harness
  runs on one pinned CPython 3.15.3 at `/opt/voc/python` in every image, and a repository under test on the python
  image builds with Python 3.15 (3.12 before), so a repository that pins a release with no Python 3.15 wheel fails its
  dependency step.
- **The standalone feedback board page** shows its own workspace's or the deployment's brand.
- **Signing out in one browser tab ends the session in the other tabs too.**
- **The workspace export and delete jobs reserve Lambda concurrency:** `voc-workspace-export` 10 and
  `voc-workspace-delete` 2, beside the MCP endpoint's 20
  ([deployment.md](docs/deployment.md#reserved-concurrency-of-the-mcp-endpoint--c-mcpreservedconcurrency)).
- **The CDK app reads AWS at synth:** to detect the region and the projects' switch (`workspacesNative`) it calls
  CloudFormation `DescribeStacks` on VocCoreStack and SSM `GetParameter`, with the new dependency
  `@aws-sdk/client-cloudformation`.
- **VocCoreStack holds managed policies the other stacks' roles import:** the Agents, workspaces, settings and
  projects APIs' engineering, invoke and parameter grants, the write audit's three policies and, with
  `-c workspaceDailyTokens`, the token cap's, which keeps VocApiStack under its resource and policy-size limits.
- **Written down as by design:** one shared Web Reviews browser profile; engineering runs readable by administrators
  only; accounts created by deployment administrators; a person's way of working and playbook the same in every
  workspace; no sharing between workspaces in this release; the participants' ceiling of 5,000 emails a day for all
  scopes together ([participants.md](docs/participants.md)); the synthetic document types (focus groups, interviews,
  validation runs) never evidence.
- **Docs** describe the release as it works, each workspace with its own, and the UI strings read correctly in all
  nine languages.
- **The quality gate** ([coverage-gate.md](docs/coverage-gate.md), [CONTRIBUTING.md → Quality gates](CONTRIBUTING.md)):
  every production file of the frontend, Python and stream suites reaches the 80 % per-file coverage floor, so the
  coverage baselines are empty, and branch coverage is printed, report-only. The backend's strict IAM check covers
  every Python Lambda role. On CI pytest runs in two jobs and the audit steps in their own, and the dev-mock e2e run
  takes three shards. The i18n check reads a reviewed list of values meant to stay the same as English.
- Workshop Studio artifacts (`npm run generate:workshop-artifacts`) build a fresh deployment: `-c workshop=true`
  (it needs `-c protectData=false`) leaves out what only an upgrade from an earlier release needs (the retired CDN and
  design secrets, the identity pool kept for a 7.x import, the review registries marker reset, the retired shared
  plugin secret on workspaces, the cut-over hold schedules); the engineering agents and the voice personas are off
  in a workshop (their code lives in the CDK bootstrap bucket and image repository, which a Workshop account does not
  have); `-c workspacesNative=true` and `-c enableProjectsTtl=true` are given, as a fresh deployment resolves them.
  Every other deployment's templates are unchanged ([deployment.md](docs/deployment.md#workshop-studio-artifacts)).
- **Feedback is keyed by its source alone:** `SOURCE#<source_platform>` (a workspace's
  `WS#<ws>#SOURCE#<source_platform>`), never the brand, so changing `brandName` no longer splits a source's reviews
  across partitions; the brand is a label on the review
  ([data-lake-structure.md](docs/data-lake-structure.md#the-feedback-key-and-its-re-key-80000)). A workspace's
  ingestion runs, webhook deliveries and reviews carry the workspace's own brand (Workspace settings → Brand), or none
  (the review is then labelled with its source), never the deployment's. Until a scope's re-key is done, every reader
  finds a review under either key: duplicate checks and refreshes, the feedback forms' cards, stats, submissions, Results
  and Compare, and the feedback edits, Data Explorer's edit and the category reprocess write a copy's change onto its
  original too; an erasure removes both rows and a workspace's hard delete reaches both. The feedback catalogue names the
  source key, the brand label and the re-key's `rekey_of`, `rekeyed_to` and `rekeyed_at`.
- **An erasure by a value rewrites a workspace's S3 import originals** (`ws/<ws>/raw/s3_import/`) instead of only
  listing them in `files_needing_review`, through a role only voc-retention can assume; the worker's own role still may
  not delete there ([source-policies.md](docs/source-policies.md#whole-file-archives)).
- **An erasure by email takes the address out of plan mode's plans:** the goal, the approved plan, its summary, each
  step's title, output and error and the plan's journal, for the person's own plans and every plan a workspace lists. A
  deployment-wide plan someone else approved is not reached ([source-policies.md](docs/source-policies.md)).
- **A raw-mode category reprocess runs each review under the stricter of its stored PII policy and its source's policy
  today:** when today's is stricter it re-polices the stored texts (original text, title, URL, metadata; the author
  removed; summary-only keeps the derived fields only) and keeps the Silver version redacted. It never loosens a review
  ([categories.md](docs/categories.md)).
- `period_days` is documented as the days an answer covers: the requested window held to the scope's data history (a
  workspace whose reviews started today answers 1 to `days=30`).
- TENETS.md says that a room vote's open and close are audited, and that a retention period saved before 6.00.00
  without a legal basis keeps running by design (its editor warns, and its next save needs a basis).
- **A second erasure in a workspace** is refused with a 409 that names the running one (`running_job`: job id, start,
  step, end of its export wait), and Administration → Privacy & access shows a running erasure above the form and when
  a start is refused. The retention worker logs `retention_phase` and `retention_exports_wait`
  ([source-policies.md](docs/source-policies.md)).
- The retired CDN signing-key secret is deleted with the stack, not retained (its key pair lives in SSM).
- New deployments no longer get the two Secrets Manager secrets 8.00.00 retires (about $0.80 a month); an existing
  deployment keeps them for its upgrade, detected and recorded per deployment (`-c keepRetiredSecrets`,
  [deployment.md → Upgrading to 8.00.00: secrets to SSM](docs/deployment.md#upgrading-to-80000-secrets-to-ssm)).
- Claude Opus 5.5's context window is recorded as 1,000,000 tokens (it was 200,000): the prototype build and the
  agent conductor and reviewer budget their prompts on it.
- Avatars and prototype links are signed with an expiry rounded to a 5-minute window, so the browser reuses its
  cached images instead of downloading each avatar again on every page read.
- Persona avatars declare their size and load lazily in lists, so pages no longer jump as they arrive and off-screen
  avatars are not downloaded.
- A new persona avatar is also stored as a 256 px WebP beside its original, and the app shows that copy (about 10 KB
  instead of hundreds); avatars made earlier get theirs from a one-off backfill (Upgrade notes).
- The document, persona and research jobs cache their prompt with Bedrock (Claude models), so a long PRD's
  continuations re-read the earlier text at the cached price; a PRD's final step writes up to 16,000 tokens and a
  prototype up to 64,000 before continuing.
- **Revise from comments** no longer refuses a document over 60,000 characters: the document, its threads and its
  evidence share the `documents` model's budget; the oldest resolved threads, then evidence reviews, are left out when
  they do not fit (the prompt says how many; the result lists `left_out_thread_ids`), and only a document that cannot
  fit with its open threads is refused. Prompt version 1.1.0 ([document-review.md](docs/document-review.md)).
- The agent conductor may read the prototype under review (S3 `prototypes/*`, `ws/{id}/prototypes/*`, read only) for
  the AI judge, and the assistant's agent run reads include the run's decision state and the AI judge's record.
- Plans approved in a workspace before 8.00.00 stay where they are and keep working (read, list, cancel, step
  decisions, export, erasure, hard delete); new plans are stored in their workspace.
- **A faster local gate** ([coverage-gate.md](docs/coverage-gate.md)): `scripts/validate.sh --failed` reruns each test
  step's failed tests first and stops if one still fails, then runs only the tests reached by the files changed since
  that step's last green run (coverage not judged); after a failed pytest shard only that shard reruns. The new
  `--incremental` does the same for every step and skips CodeQL, the audit synth and the detector tests while their
  inputs are unchanged. A run without these flags, and CI, run every step as before.
- **The AI judge also decides at an end step that asks for a person** (the "Needs a human" step a failed final review
  leads to in "Reviews → Prototype"), when the gate decider is `ai`: it reads the final review's verdict and failed
  checks with the documents and accepts (the run completes, the failed checks recorded as its open objections) or
  stops. `ai_then_human` waits with the recommendation, which the person can keep; `human` and Human-driven owners are
  unchanged ([autonomous-agents.md](docs/autonomous-agents.md#when-a-run-needs-a-human)).
- **Bedrock prompt caching where a large prompt repeats** ([caching.md](docs/caching.md#bedrock-prompt-cache-80000)):
  the documents the writing steps of one PR/FAQ share, a long answer from its second continuation on, the artifact
  every persona of an agent's review panel reads, and the assistant's tool results from its second tool round on.
  Claude 4+ models only, at most four cache points per request.
- **A cache point only where a later call reads it** (measured live: the first version made the document chain about
  16 % dearer, 1.62M input-token equivalents against 1.40M uncached): a document step no other step shares a prefix
  with is one call and sends its prompt with no cache point of its own (each PR/FAQ's first step had written about
  73,000 tokens that nothing read); the shared documents go first, before each writing step's own instructions, which
  follow them in the same words (each writing step had re-written the same evidence behind its own system prompt); a
  PRD's documents, read by its one writing step, are not cached; a continuation caches the answer from the second
  continuation on, not the first. Expected: about 17 % fewer input-token equivalents on the same chain.
- The cut-over report of the migration into `default` names the members the delta settled by sub; it is personal data,
  the operator's to delete once read ([multi-workspace.md](docs/multi-workspace.md)).
- The import wizard takes a reviews or tickets file up to 4 MB (was 10 MB, which one import request could not carry),
  and Confirm says when a file is still too large once sent. After a failed survey import, Back then Continue resumes
  into the same imported form instead of making a second one ([import-wizard.md](docs/import-wizard.md)).
- Operator scripts: `remove_orphan_ballots.py` and `move_ballots.py` with `--workspace … --apply`, and
  `delete_retired_tokens.py` when it finds a workspace's row, need `--workspaces-table` (or `WORKSPACES_TABLE`), so
  each delete record is copied into the workspace's own audit; `backfill_conversants.py` takes `--workspaces-table`
  (else the core stack's table) and leaves a workspace that is not active alone.
- The engineering reviewers' `aws-security` checklist accepts the `DefaultPolicy` that CDK grant methods generate and
  refuses only hand-written inline policy documents; the agents' serverless guidance prices SnapStart and keep-warm
  pings as standing costs (opt-in behind a flag, tenet 7), and the CI templates they compare against grant only
  `contents: read` and check a pull request's commits against its base on a full checkout.
- A user granted some sources gets complete dashboard totals again: the grant is pushed into the item walk's DynamoDB
  filter (the granted ids plus every stored source name keying to one, read once a minute from the source counters),
  so the row cap counts only reviews the user may see. Over 100 names, or when that read fails, the grant is applied
  after the read as before, and a source first stored within the minute appears after the next read
  ([categories.md](docs/categories.md)).
- AI assistant: web search stays on by default for new browsers, and the upgrade keeps the choice a person stored:
  someone who switched web search off finds it off.
- **Quotations in documents are checked before they are stored**
  ([project-workspace.md → Lineage](docs/project-workspace.md#lineage)): a generated, merged or Revise from comments
  PR/FAQ or PRD, an autonomous writer's save (MCP `documents_create` / `documents_update`, a plan step, an agent,
  custom documents included) and the AI assistant's Create document and Update document cards check every quotation
  against the reviews the prompt held, or the document's own reviews re-read with the writer's access (at most 200,
  within 10 seconds). A quote found word for word gets its review's citation; any other (a persona's or a leadership
  quote, a paraphrase, a translation) is marked "(illustrative quote)" in the document's language, and one the earlier
  version held keeps its mark or citation. Text in code and a UI label named as one are left alone. A PR/FAQ's or
  PRD's methodology block records `quotes: {checked, verbatim, illustrative, carried}`, and a merged one now stores a
  methodology block (the Documents tab shows its gaps, such as `no_evidence` when the merge used no feedback). A
  person's own save, restore or saved proposal is never marked and carries no counts. The assistant's card shows
  exactly the text its save stores, and is not raised when the check cannot run. A save citing more than 200 reviews
  its document does not list yet is refused with a 400. The prompts ask for word-for-word review quotes and an
  illustrative persona quote (prfaq-generation 1.4.0, prd-generation 1.2.0), and a merge writes in its
  `response_language` ([document-review.md](docs/document-review.md), [mcp.md](docs/mcp.md)).
- MCP: `tools/list` offers the five `engineering_` tools only to a write token its scope's admin minted (inside a
  workspace, that workspace's admin at the mint), and each call still re-checks the minter live; a member made admin
  after minting a token mints a new one to see them. `GET /connect/tokens` inside a workspace answers
  `can_mint_agent_runner: false`, so the Connect page no longer promises `agents_run` there ([mcp.md](docs/mcp.md)).
- Mobile app reviews: an iOS or Android run names on its run row (`errors`), once per run, each stored connector it
  skipped because its store id fails the run's check; a Run now of one app names only that app's
  ([mobile-app-reviews.md](docs/mobile-app-reviews.md)).
- Feedback forms: a report's AI summary that read a response an erasure has since removed says "This summary read
  responses that are no longer stored" (`withheld: 'gone'`, over MCP too) instead of reading as an access problem, and
  a long open-text question is free text whatever its `input_type`, quoted in the report as the AI summary reads it
  ([feedback-forms.md](docs/feedback-forms.md)).
- Engineering flows: at a quality gate, a committer's task is refused while the run's way of working holds commits
  (Human-driven, AI-assisted); the coordinator posts the fix as a fixer's patch, which the flow's commit step commits
  under its own go. The coach's benchmark step is admitted on its worst case (its cases × 2 skills × a case's token
  budget at the role model's price, plus its VM time) against what is left of Learn's share of the run's cost cap, so
  fewer benchmarks run on runs with small cost caps ([autonomous-engineering.md](docs/autonomous-engineering.md)).
- Leadership view: the daily rollup counts each scope's assistant conversations on its own partition of a new
  voc-conversations index, `gsi2-by-scope-kind-updated-at`, so a workspace's count no longer reads every workspace's
  conversations; both conversation writers store `scope_kind` on every assistant conversation
  ([leadership-view.md](docs/leadership-view.md)).
- The migration into `default` has a new M2 step, `engineering-audit`: it copies the deployment's engineering audit
  trails in voc-agents (the engineering, connections and settings audits, the setup guide's history, the agents' pause
  history) into default's, each only if new, turning a username on a row into the account's id (a name no account
  holds is left off the copy) and keeping the originals, so default's export lacks none of them. M1 accepts a
  deployment that saved the engineering setup guide, and M2 copies the guide into default
  ([multi-workspace.md](docs/multi-workspace.md#the-migration-into-default-3h-m0-to-m4)).

### Deprecated

- **Kept for one more release, then removed:** the Cognito identity pool (now without a role), because the deployed
  7.x VocApiStack still imports its id; the two retired secrets the design-tool tokens and plugin credentials moved out
  of, created only on an upgraded deployment (`-c keepRetiredSecrets`, recorded per deployment) and never on a new one
  (the CDN signing-key secret is deleted with the stack: its key pair lives in SSM); the email inbox's S3 → intake
  queue statements, so a 7.09.05 inbox
  upgrades to 8.00.00 directly ([email-intake.md](docs/email-intake.md)); and the prioritization ballots' reads and
  deletes in the boards' own partitions ([prioritization.md → Storage](docs/prioritization.md#storage)).

### Removed

- **The MCP tool names from before the area names** (`list_projects`, `search_feedback`, …) answer JSON-RPC
  `-32602 Unknown tool`, audited as `unknown`. `projects_get` no longer answers the flat `documents` list; read
  `document_sections` ([mcp.md → Removed in 8.00.00](docs/mcp.md#removed-in-80000)).
- **The identity pool's authenticated role and its role attachment**, so the pool hands out no AWS credentials;
  `config.json` no longer carries `identityPoolId`, and VocCoreStack has no `IdentityPoolId` output.
- The plugin manifest key `infrastructure.ingestor.selfInvoke`: every scheduled ingestor may invoke its own function,
  and a manifest that still sets the key fails to load ([plugin-architecture.md](docs/plugin-architecture.md)).
- In-app query links (`?tab=`, `?section=`, `?doc=`, `?view=`, Company's `?tab=mine`) are no longer read; each place
  is a path instead.
- The aggregator no longer brings down a pre-6.x persona row when it reverses an item; `rebuild_aggregates.py` zeroes
  those rows, and `/metrics/personas` no longer flags a row at 0.
- The engineering skills' never-routed shared seed, the unused text diff renderer and the agent memory store's
  pending-drafts read; template adoption stays the way skills are seeded.

### Fixed

- **A project's delete removes its review links and their comment threads**, each recorded; before, both outlived the
  project ([document-review.md](docs/document-review.md)).
- **Alerting's alarms read the deployment's `Deployment` dimension** beside the service, so two deployments in one
  account and region no longer fire each other's alarms; the aggregates-mismatch metric and its alarm carry it too.
- **The assistant offers the participants tools only to administrators** ([participants.md](docs/participants.md));
  before, anyone else got tools that could only answer 403.
- **A fresh install of VocApiStack no longer fails on API Gateway's throttle**: the public routes' request models are
  created before every route, so a first deploy no longer rolls back on a `429 Too Many Requests`.
- **A review with an empty stored field opens:** a feedback item stored with a `NULL` optional text field (for example
  `problem_summary` or `persona_name`) no longer shows "Feedback not found" on its page.
- `DELETE /feedback-forms/{id}` with an unknown id, or a second delete, answers 404 "Form not found" (before, 200).
- Two administrators who demote, disable, delete or revoke each other at the same moment can no longer leave the
  deployment without an enabled administrator or platform admin: the second answers 409
  ([account-vs-admin.md](docs/account-vs-admin.md)).
- Saves made at the same time to the shared plugin settings no longer overwrite each other: changes to different keys
  are both kept, a change to the same key is a 409 ([scrapers.md → Write rules](docs/scrapers.md#write-rules)).
  `PUT /settings/sources` no longer replaces a profile list another admin saved since it was read (409).
- Ingestion: a message whose item would pass DynamoDB's 400 KB is refused before its model call; a refused review whose
  id changes every run no longer holds its source's watermarks back for good; a web reviews page given up after
  repeated failures no longer stops the pages after it; a GitHub issue that leaves the Labels filter refreshes its
  stored copy; app-review runs skip an app whose store id is malformed; two web reviews runs at once no longer lose
  each other's learned outcomes.
- Source policies, the restricted-source rule and source grants bind a scraper named outside the id format to its key
  (`Shop Reviews` → `shop_reviews`) ([source-policies.md](docs/source-policies.md)).
- The project sharing dialog's member search pages through the directory and says when more people match.
- The browser's saved settings (time range, date basis, cached brand) are each signed-in person's own.
- A Radar review imported twice is counted once in the daily counters; a channel-filtered sample breaks its ties by
  usefulness; a duplicated prototype's pins go to its own form; a document title ending in several "(vN)" suffixes
  stays in its series.
- A teardown with `-c protectData=false` deletes the deployment's Radar Exa key parameter ([radar.md](docs/radar.md)).
- Workshop Studio templates fit CloudFormation's 1,000,000-byte template limit again (VocProcessingStack's was
  1,057,239 bytes): the converter writes them compact, compacts them losslessly (`scripts/compact-template.mjs`:
  joins as one `Fn::Sub`, implied `DependsOn`, default deletion policies, short export names, unused metadata), and
  stops the build when one is past the limit (a warning at 90 %). It no longer writes an S3 code location beside a
  container-image Lambda's image, no longer reads digits of a CDK export name's hash as the account (which broke the
  imports of VocCoreStack's exports), and fails the build when an import names no converted stack's export.
- **The Autonomous Product agent runs in a workspace:** it creates and works on that workspace's projects as its owner
  (at most an editor, never admin) and keeps edit on the projects it created. Before, every run in a workspace failed
  at "Choose or create the project" with 403. An agent of another workspace, or the deployment's, still gets nothing
  there; its new project goes to the category owner only when that person is an editor or admin of the workspace, else
  to the agent's owner ([autonomous-agents.md → Identity](docs/autonomous-agents.md#identity)).
- **The built-in "Reviews → Prototype" workflow writes the PRD:** every new Autonomous Product agent's copy has a
  **Write the PRD** step after the personas agree on the PR/FAQ and before the prototype, in the methodology's order;
  the PRD reads the run's PR/FAQ and the final review checks the PRD too
  ([autonomous-agents.md](docs/autonomous-agents.md)).
- **Plan mode** ([assistant-plan-mode.md](docs/assistant-plan-mode.md)): a step title's 120-character limit is in
  `propose_plan`'s schema and the plan rules, and a longer title is refused with the step, the field, the limit and its
  length, so the assistant fixes it in one retry. A step may declare (`produces`) only an output it records (each
  write's and wait's outputs are listed in the doc's Outputs section); the assistant and `POST /agents/plans` refuse any
  other at the step instead of the plan failing at run time. A PRD after the plan's PR/FAQ builds on it: the PR/FAQ
  job's wait records the document's id and `propose_plan` adds it to the PRD's `document_ids`, so the PRD no longer
  says "made without a PR/FAQ: it was not selected"; a prototype step can take `source_prfaq_id` / `source_prd_id`
  from those waits. A step that fails because an earlier step recorded no output says why no retry is offered.
- **An uploaded design-system screenshot or HTML page is read once its file lands:**
  `POST /settings/design-system/references/{id}/refresh` is its upload-complete call (a file not in the bucket is a
  `409 not_uploaded` and the reference shows Failed with the reason), the web app makes it after every upload, and a
  read or failed upload offers Fetch again. Before, an upload stayed "Reading…"
  ([company-context.md](docs/company-context.md)).
- **A persona review no longer loses personas whose answer was long:** each reply fits one model call (6,144 output
  tokens, never continued), and a persona whose review is not filed carries a `reason` (`call_failed`, `cut_off`,
  `unreadable`) that the comment panel names; the log gives the reply's shape, never its text
  ([document-review.md](docs/document-review.md)).
- A website the capture browser cannot read because of a server error also points to the screenshot / HTML upload, and
  docs/company-context.md says what a site that walls the browser shows.
- **Deleting a feedback-board request or +1** (or a board with its requests) deletes its raw copies too: the route
  records a sweep row first and voc-retention empties the folder; a sweep that did not run is done by the next erasure
  of its scope ([feature-requests.md → Raw copies](docs/feature-requests.md#raw-copies)).
- **A person's erasure in a workspace no longer waits 16 minutes** when no export is running there: it ends in seconds
  and the workspace's next erasure can start. A running export is still waited for, so it cannot write the erased
  person back.
- **Updating VocProcessingStack no longer fails on the retention worker's policy size** ("Maximum policy size of 10240
  bytes exceeded"): the worker's object-writes policy is created only after its default policy has shrunk, and its S3
  statements are joined, so the role's inline policies stay at 8,529 of 10,240 bytes during and after the update.
- docs/source-policies.md no longer says a running Radar "Scan now" escapes an erasure.
- **A dialog or side sheet opened on a document's page** (Versions) is no longer covered by the assistant's launcher
  and floating panel, which took the click on its Close button: every dialog now renders at the top of the page, above
  both ([kiro-design-system.md](docs/kiro-design-system.md)).
- **Documents a model reads are budgeted by its context window, not fixed character caps:** a PRD read its PR/FAQ as
  the first 3,000 characters (an agent's PRD said the PR/FAQ text was missing), a prototype its PRD and PR/FAQ as
  12,000 each, a revision its prior HTML as 24,000, a merge 8,000 per document, research 5,000 per reference, the
  persona review 60,000, the walkthrough draft 12,000 and Validate's criteria 40,000. Each now reads its documents
  whole within the model's budget ((window − its answer and a 24,000-token frame, at least 40,000) × 0.5 × 4
  characters: 1,920,000 on Claude Sonnet 5.5 and Opus 5.5); the document the methodology puts upstream comes first,
  other references and the feedback corpus share what is left, and a document is cut only when it alone passes its
  share, the prompt then saying so. Each call's input tokens stay on its `bedrock_usage` log line
  ([project-workspace.md](docs/project-workspace.md)).
- **The step that writes a PRD reads its PR/FAQ:** each step of the PR/FAQ and PRD chains reads only the previous
  step's answer, and the reference documents reached the first one alone, so the PRD's writing step saw the solution
  design and never the PR/FAQ (the agents' PRDs said "The agreed PR/FAQ was not included with this request"). The
  document the methodology puts upstream (a PRD's PR/FAQ) now also reaches every step whose text is the document, as
  the first step reads it; a PR/FAQ, which has no upstream document, is unchanged
  ([project-workspace.md](docs/project-workspace.md)).
- **A workspace's erasure no longer fails at its first step:** the pass that indexes the workspace's conversations
  before an erasure (the review citations) read each member's conversations with a field the retention role was not
  allowed to read, so every erasure inside a workspace (an erase by email, and the one a person's delete starts)
  ended "Run failed" before deleting anything. The role may now read those keys and the last-change time, in a
  workspace's partitions only ([source-policies.md](docs/source-policies.md)).
- **A prototype's words are in its markup:** the builder no longer fills buttons and labels from a script at load
  time, which the persona reviews, the final review, the outline, the walkthrough draft and Validate cannot see (a
  rebuilt prototype read as "most buttons are unlabelled") ([prototype-builder.md](docs/prototype-builder.md)).
- **An agent's final review and persona panel read each artifact whole:** the final review read the first 12,000
  characters of PRDs of 17,000 to 23,000 (and 20,000 of a PR/FAQ, 12,000 of a prototype) and failed them as
  "truncated mid-sentence". They now read the PR/FAQ, the PRD and the prototype whole within the reviewing model's
  window budget, and are told, outside the DATA block, when one goes on past its share
  ([autonomous-agents.md](docs/autonomous-agents.md)).
- The branded invitation email is back, per workspace (its own brand, design system and logo), with a 7-day temporary
  password.
- An engineering agent's Run now while a run is busy answers 409 (was 404).
- An S3 import in a workspace (a source folder, an upload link, a reprocess) needs the `s3_import` plugin enabled
  there (409 otherwise).
- A workspace's admin can delete a Prioritization row whose project was deleted.
- The engineering setup guide, and `GET`/`PUT /agents/engineering/settings` for a request naming no workspace,
  answer 409 `moved_into_default` once the deployment's engineering agents moved into default, as every other
  engineering route does.
- The feedback re-key script (`scripts/retention/rekey_feedback.py --apply`) no longer reports the copies it has just
  written as copies "from earlier runs": its line names them as this run's.
- **The S3 import in a workspace** works in every workspace while the deployment enables the `s3_import` plugin: it
  is deployment-only, so no workspace turns it on and a workspace no longer needs a plugin row of its own (before, a
  workspace without one got 409 on every import). A paused trial starts no import (409), and a file that lands in its
  folder through a link issued earlier is left in the bucket unread, its import history row saying "skipped: plugin
  paused"; reprocess it once the trial is extended or converted
  ([multi-workspace.md](docs/multi-workspace.md)).
- **The agents' final review can check the prototype's design:** it reads the prototype's HTML source with its CSS
  (styles, inline styles, fonts; scripts left out) beside the workspace's design system, within the model's window. It
  read only the visible text, so "follows the company design system" could never pass.
- **An agent that runs again in the same project reuses its personas** instead of adding more: when the project holds
  the persona step's number, the step makes none ("Reused N persona(s)" in the run's journal); with fewer it makes only
  the missing ones. A step param `fresh_panel: true` generates a whole new panel.
- An erasure by email of a person whose account was deleted and re-created no longer fails at the board ballots phase:
  every account the address names is carried and erased.
- An erasure's whole-file rewrite leaves out a record only when the erased author, source id or CSV row id is in that
  field's own column, so a rating or another column equal to the value no longer drops other customers' rows; a
  rewrite cut after its new version was written finishes on the repeat instead of listing the file for review
  ([source-policies.md](docs/source-policies.md#whole-files)).
- An erasure finds the address in research notes, Library items and product documents by the shared boundary rule,
  never as part of another address.
- A rerun of an erasure that meets its own earlier re-key of a +1 the person gave again re-keys the new +1 instead of
  failing `SupportKeptChanging`; a +1 delete record's workspace copy is replaced before the deployment's record, so a
  rerun after a failed copy still reaches it.
- Migration: M3's `resume` of a step 7 that already began goes on to the close instead of refusing
  `last_check_refused` forever; step 7's tokens last check walks with the routes' own page cap (`--max-pages`), so a
  large deployment's check can finish; M3's delta checks that every passage row of a gone Library item is the
  migration's own copy before deleting any; M3's apply removes the pending tombstone of a copy whose source came back;
  M4's rollback finds an erasure's record of a review link made since 8.00.00 instead of stopping `link_copy_changed`;
  a refused reviewed dry run leaves no orphan report or `.sha256` file; copy steps that stop on an object keep the
  object engine's own reason ([multi-workspace.md](docs/multi-workspace.md)).
- `replay_stream_failures.py` counts a message it could not release and always prints its summary;
  `enable_all_plugins` skips deployment-only plugins and paused trials and reports a refused pair instead of stopping.
- A persona, research or agent read scoped to subcategories reads those subcategories' reviews.
- A category reprocess job that hands over writes its change comparison first, so no rewritten review is missing from
  it, and the comparison stops listing at about 300 KB, so long labels never stop the job.
- A review-basis metrics read with a source, channel, urgent or facet filter, or by a caller restricted to some
  categories or sources, walks the processing days with the filter pushed down, so a small source is no longer
  undercounted; the review-date read stops on the request's time budget instead of timing out
  ([categories.md](docs/categories.md)).
- The adoption rollup checks its deadline before the conversation counts and the agent runs, so a long scope is cut
  short and handed over instead of timing out with nothing written ([leadership-view.md](docs/leadership-view.md)).
- A Radar review that still owes its PII check or its enrichment after an outage is retried and dead-lettered
  (`RadarPendingRefused`), never stored pattern-redacted or unenriched for good: redrive the processing DLQ once the
  outage is over ([radar.md](docs/radar.md)). Radar's compare and page, for a caller whose source access hides one of
  your sources, read their categories concurrently, so a large taxonomy stays inside the route's time limit.
- A review lookup no longer reads every DynamoDB validation error as a missing index (which answered 404).
- A late upload into a workspace whose delete runs to its end in one invocation is swept too, never left in the import
  bucket (D5; [multi-workspace.md](docs/multi-workspace.md)).
- Renaming a workspace that the deployment's move has not opened yet answers a 409 that says so and writes no audit
  row, instead of "reload and try again" forever.
- The model's name and address pass (`pii_llm`) replaces whole words only: a short name no longer cuts other words
  such as "Analysis" ([source-policies.md](docs/source-policies.md)).
- The import wizard refuses a workbook whose rows would pass the response limit (`table_too_large`: save it as CSV)
  instead of failing with a bare gateway error ([import-wizard.md](docs/import-wizard.md)).
- A GitHub Issues run whose GitHub App cannot sign in (no engineering agents, or an App its scope did not connect)
  fails and counts toward the circuit breaker instead of ending "completed" with nothing read; a breaker trip leaves
  the schedule as it is, and the setup card says a run signs in with its own scope's App
  ([github-issues.md](docs/github-issues.md)).
- A survey import into an imported form fails before writing anything when the processing queue is not configured,
  instead of reporting every row imported; an imported form keeps its answered questions locked even when the import's
  mark was lost.
- Putting a form live in a workspace answers the saved form as stored, so the editor's next save is no longer refused
  as "changed by someone else"; deleting an unknown form id answers 404 "Form not found" in either scope.
- Deleting a feature request (or its board) removes the raw copies of every +1 it deletes, also past 2,000 +1s or one
  given during the delete (D5; [feature-requests.md](docs/feature-requests.md)).
- A form's AI summary reads each response once across its pages, so one arriving while it reads no longer fails it,
  and a temporary read failure says "try again" instead of "The form was deleted"
  ([feedback-forms.md](docs/feedback-forms.md)).
- The embeddable feedback widget never draws a form the page destroyed, or a second form after a new `init`, when a
  config read it was retrying answers late ([feedback-forms.md](docs/feedback-forms.md)).
- The AI judge waits for a person when it cannot read the run's documents or journal (the projects Lambda unreachable
  or timed out), instead of failing the run, and reads the newest 500 journal events of a long run
  ([autonomous-agents.md](docs/autonomous-agents.md)).
- The Agents API starts in a deployment built with `-c engineeringAgents=false` (the judgement routes no longer import
  the engineering package at load).
- A workspace's engineering agents start runs from GitHub issues again (the issue claim is written with the run in the
  workspace).
- A PR/FAQ, PRD or research step on imported or copied personas with no evidence carries the "personas without
  evidence" warning again.
- The agent decision email checks who the run is for before reading their account, and counts the people it could not
  reach before its timeout (`out_of_time`).
- An engineering agent with no daily cap of its own is skipped as `daily_cap` once it ran today (its default, one a
  day), instead of reading the repository on every tick.
- `GET /agents/engineering/knowledge/<connection>` says `truncated: true` when a connection has more than 5,000 pack
  rows.
- A plan's end is retried when an approval of the same person's next plan writes their plan slots at the same moment,
  so the plan no longer stays running and holding a slot.
- A workflow whose assertion names a check that is not text is refused with a 400 naming the rule (it was a 500); a
  change of an engineering flow's inputs shows in the save preview's diff.
- Deleting a composed Prioritization row no longer reads the whole board (it failed on a large board).
- Merging documents reads every page of a large project (selected documents past the first 1 MB were dropped).
- A product source deleted while Extract runs is skipped instead of failing the extract.
- Project → Validate: "Read criteria from the PRD" no longer overwrites criteria someone saved while it ran (unless
  asked to replace them); a malformed AI answer (an id that is not text) no longer fails the plan or the synthetic
  run; saving the criteria no longer throws away the card's unsaved tasks, nor the other way round.
- A voice interview whose save meets a passing AWS fault is kept and saved on the next read, never deleted, and a
  transcript part that cannot be read is never dropped ([voice-personas.md](docs/voice-personas.md)).
- A persona focus group in a workspace at its daily token cap ends with the cap's message instead of a "finished"
  group with no answers.
- Deleting a user no longer removes their workspace memberships when the delete then fails (the address is remembered
  first).
- OAuth sign-ins (Kiro and other MCP clients) no longer show as personal tokens on the Connect page or count against
  the 10 active tokens.
- A source-profiles save that meets another admin's save says which changed (the default PII policy or the profiles).
- Turning the morning brief's email off in one workspace while turning it on in another no longer leaves the second
  without email.
- Home's "Create a feedback form" step is no longer ticked by an AI form draft that was never saved.
- With `-c protectData=false`, the deployment's Radar Exa key is deleted only while VocProcessingStack itself is being
  deleted, never on the rollback of a failed update ([radar.md](docs/radar.md)).
- With the administrators' hard cap on, a person's Restart or Resume of an engineering run is capped at what is left
  of the flow's month and holds it, as a first start does (a flow with nothing left starts no child), and a raise of a
  run's cost cap counts the flow's other live runs' holds and raises the run's own hold in the same transaction; the
  ceiling is read on the month the run's start held in.
- Engineering readiness refuses Enable for a GitLab connection whose project access token expired, and its hard-cap
  check counts what the flow's live runs hold, as a start does.
- An MCP client's engineering run requests keep to their caps (3 a token, 20 in all) and are asked once per Run now,
  also when two are asked at the same moment or more than 100 were asked in a day: the later one is declined, saying
  why ([mcp.md](docs/mcp.md)).
- A connection's own benchmark cases keep to 200 per connection, retired ones included, so their list is always whole
  and a retirement never answers 404 for a stored case; a case holding a lone surrogate is refused with a 400. A skill
  benchmark whose result reads but which the gate cannot decide books its tokens to the run's Learn spend.
- A repository's go.mod and pom.xml are read in linear time, and workspace member and CODEOWNERS globs are matched a
  path segment at a time, so a hostile file or pattern can no longer hang the impact and layout reads; a malformed
  gate, triage or tenets record no longer stops a step's assertions from being recorded; a cross-run Learn pass that
  fails after its week's claim records the week as failed, saying why.
- A retried engineering start whose read of the starter's way of working fails is refused, saying so, and leaves the
  live run alone (it moved an active run with a working coordinator to a person).
- An engineering session's status file with a token count off its shape (a string, a float, a negative, Infinity)
  reads that count as 0, instead of failing the runner's status read and, three in a row, the session.
- A Kiro engineering session nudged once is nudged again, not ended, at a later turn end once it has called a tool or
  been steered or continued since, as the Converse loop is.
- An administrator's rollback of an engineering skill that committed is answered as done even when the version it
  replaced cannot be read for its announcement (its reason says so), instead of an error that a retry met with 409.
- An engineering agent's start whose invoke fails in the Lambda service (a `ServiceException`, or any error but a
  refusal before the function runs) keeps the run open and its lock held, as a timeout does, so a trigger can no
  longer start a second run beside a live one.
- Agents → Automations → Set up (Fix on "Can't run"): an automation whose repository connection was removed starts
  from a connection it can use, so Save no longer sends the removed one again.
- Signing in after the deployment's API endpoint changed (a replaced VocApiStack) no longer signs the person out in a
  loop: the saved browser config takes `config.json`'s endpoint again.
- A workspace's admins, and platform admins who entered a workspace with an editor or viewer membership, see what the
  server lets them do: Leadership, the Library's writes, Describe your form, a drafted form card, deleting a
  participant list, a person's erasure, Build from this PRD, and Administration → Sources' connection settings and
  Reset follow the role the API applies, and a refused save is said.
- Projects → Compare and merge keeps the dialog open and marks a ticked change that no longer fits as a conflict,
  instead of dropping it silently.
- Links in assistant answers, a run's pull request and a docs pull request are clickable only for safe addresses (a
  `/\t/host` link is no longer taken for an in-app page; the pull request links need http(s)).
- Administration → Sources: retention windows saved before a failed profile save are no longer reverted; the
  deployment's erasure, run inside a workspace, warns by the deployment's schedules.
- Agents: Save in the leave-page prompt explains why a shared flow cannot be saved there; the Set up drawer saves its
  own flow's budget and names the Flows page for a shared one; a run's layout survives switching runs; a token go is
  offered only when one token matches; an unreadable caps raise holds Send; Create from a skill reads every accepted
  version.
- A reference upload whose completion call was dropped is retried, so it no longer stays at "Reading".
- Data Explorer treats `quarantine/` as read-only like the server; the contact question's policy link opens the
  workspace's own settings inside a workspace; an unknown response id reads at most 20 pages.
- Data sources: an app card whose run row has no start time no longer polls forever, and Run now comes back.
- The category reprocess panel says when a platform admin inside a workspace cannot read the source list, instead of
  hiding the picker.
- The usefulness band of an untranslated review in another language again counts the English product words it mixes in
  ("Update", "Login") ([data-quality.md](docs/data-quality.md)).
- The AI model settings, the `#` list with the Library off (it shows the limit) and the playbook's brief subscription
  step (seen at once) read their data safely.
- The category reprocess panel's source picker works for a platform admin who entered a workspace:
  `GET /settings/categories/reprocess` also answers `sources`, the scope's known source ids, under the reprocess
  route's own gate (`null` when they cannot be read), and the panel reads them there instead of the erasure list
  ([categories.md](docs/categories.md)).
- Voice personas: the citation calls after each persona turn are counted to the session's workspace. The transcript
  job logs their tokens as `Converse` usage lines, so they show in the workspace's cost, and, with
  `-c workspaceDailyTokens`, they count toward its daily token cap once the transcript is saved
  ([voice-personas.md](docs/voice-personas.md) → Cost).
- GitHub Issues no longer archives an issue that left the Labels filter, or its comments, in the raw bucket when
  nothing of it was stored: the ingestor and the webhook send such a copy inline, and the processor archives it only
  when it refreshes a stored item (named on the item, so an erasure deletes it) ([github-issues.md](docs/github-issues.md)).
- Web Reviews: an `auto` target that switches between the browser and web search no longer stores a recent or undated
  review twice (each queued review names its other ids, `alias_ids`, which the processor's duplicate check reads), and
  two short reviews by one author on one day relayed by a model are no longer stored as one. Stored reviews keep their
  ids. The raw copy of a review skipped this way is recorded on the stored review (`also_archived_as`), so an erasure
  of that review deletes the copy too, every version ([web-reviews.md](docs/web-reviews.md)).
- A workspace export deletes its work objects once nothing reads them (each hand-over the previous part's tail; a
  completed or failed export, one that fails on an unreadable run state included, all of them) instead of leaving
  them to the 10-day lifecycle rule.
- Erasure jobs: a finished job no longer keeps `waiting_until`; a retried workspace erasure resolution writes one audit
  row; a board audience's erasure record is put once per place, board and job; a deleted board row's sweep entry with
  no readable `created_at` stays pending instead of closing over an unswept folder; a Radar review's erasure deletes
  its content marker only while the marker is its own ([source-policies.md](docs/source-policies.md),
  [radar.md](docs/radar.md), [feature-requests.md](docs/feature-requests.md)).
- Deleting an app connector that is not in the list writes nothing; the processor reads a workspace's status afresh
  before dropping a message too large to hold, so a delete cancelled moments ago loses none; a stale aggregates
  rebuild freed by a reprocess start ends with its own job notice; a copied persona starts its own edit counter and
  refresh time; the Library's retry refusal says a stopped item can be read again too; a retried document save with no
  `edit_id` is one version even when the quotation check judged a quote differently on the retry; voc-retention waits
  for every managed policy it uses at deploy; synth fails with a message, instead of granting silently, when two
  engineering roles of a stack ask for different agent models or the `APP_VERSION` aspect cannot read a function's
  variables.
- Engineering agents: a Human-driven run ends saying it opened no pull request; the retrospective weighs a role's
  carried people's-reaction failures past those other runs took (up to 50 rows) and logs any left unweighed; the code
  knowledge base skips a malformed search row or call edge, and a change's impact answer says `truncated` when its
  caps cut it; a long output line is read in pieces, a command output page (one ending at the 8 MB cap included)
  never shows part of a credential, a failed final transcript flush drops no later events, and a file name near 255
  bytes can be written; a role's shared skill is seeded once when two Skills visits meet, and a failed first seed no
  longer blocks later ones; a Shut down resent while the agents save records its note once; the Understand run's
  waiting detail stays within 500 characters; the node image warms TypeScript 6.0.3, ESLint 10.17.0 and Vitest 5.1.2,
  the repository's pins.
- Engineering benchmarks: a benchmark's spend (the larger of the result's and the session's token count, and its VM
  seconds) is booked in the run's Learn spend and the ledger on every way out; its running token count no longer
  freezes after a count write whose answer was lost; the platform's benchmark record of a coach's skill version is
  now written (before, none ever landed).
- Agents → Runs says when a background re-read of the run requests failed, above the requests already listed; Agents
  → Knowledge says when a knowledge pack's overview stopped at its 5,000-row limit; Participants waits for a workspace
  admin's role instead of showing the "administrators only" notice for a moment; Administration → Workspaces → Create
  trial keeps Create off, saying the form templates are loading, until they are read; an engineering run's page lists
  two reactions, or two task moves, of the same second reliably.
- Radar → Compared with us: for a user whose source access hides one of your sources, the overall "us" side counts
  reviews in every category, one that has since left your taxonomy included, and the whole-window side reads its
  sources concurrently, well inside the 29 s limit ([radar.md](docs/radar.md)).
- Daily token caps: a persona round (@mentions, `consult_personas`, focus groups) that meets the workspace's cap ends
  at once with the cap's message, stopping and waiting for its other persona calls, instead of showing "no answer"
  cards and calling the model again; voice personas count Nova Sonic's own tokens toward the cap (with
  `-c workspaceDailyTokens`) when the transcript is saved, and the transcript job waits up to 30 seconds for the
  relay's last usage record, so a session ended with End keeps its last minute's tokens
  ([multi-workspace.md](docs/multi-workspace.md), [voice-personas.md](docs/voice-personas.md) → Cost).
- The email redaction rule replaces an address whose local part holds an apostrophe or another character email allows
  (`o'brien@…`) whole, and an engineering run's decision point (a failed checkout's error output) is stored with email
  addresses replaced by `[EMAIL]` on its history row and current state, keeping the host of a `git@host:` or
  `https://user@host/` line.

### Security

- **Pillow advisory CVE-2026-137940** (no fixed release yet): the avatar thumbnails decode only PNG and JPEG, the
  image model's own output, and never use ImageMath, so the crafted-TIFF crash cannot be reached; the dependency
  audit carries a reviewed ignore for it until 2027-03-30.
- **Workspace isolation is tested on every route:** each API route is classified as workspace-scoped or not, and the
  scoped ones answer another workspace's ids with the same 404 as a missing item. A new route that is not classified
  fails the suite.
- **Feedback forms are authorized per route on the server** ([feedback-forms.md](docs/feedback-forms.md)), closing the
  gap that let any signed-in user change or delete any form: outside a workspace only the deployment's admins or the
  creator change or delete; inside one viewers read, editors and admins create and change, and admins or the creator
  delete. Readers who may not change a form see its responses through the `feedback_form` source's PII policy. The
  signed-in routes answer with the app's own origin; only the four public widget routes answer `*`.
- **Review link ids are stored only as a hash**
  ([document-review.md → How a link's id is stored](docs/document-review.md#how-a-links-id-is-stored)): every row of a
  link made since 8.00.00 is keyed by the SHA-256 of its id; the id itself sits only on the series' pointer while the
  link is active, so `GET …/share` is unchanged. Reviewers' and an `anyone` board's posters' counters are keyed by an
  HMAC under the deployment's own digest key (an SSM SecureString minted once at deploy).
- **Credentials:** the deployment's shared plugin-credentials secret is encrypted with the deployment's
  customer-managed key; on a deployment on workspaces no role can read or write it, and a plugin-settings request naming
  no workspace is a 409 `workspace_required`. The integrations and scrapers roles are explicitly denied a workspace's
  design-tool tokens and Radar Exa key.
- **Narrower roles:** the chat stream, plan steps, metrics API, Data Explorer, forms Lambda, the project job Lambdas,
  the research step, the chat API and the engagement API hold only the DynamoDB reads their code makes, none a Scan;
  the document generator can no longer list the raw bucket's keys; a workspace's plugin config history is denied to
  every role but its writers; the ballots' own partition keeps the ballot deletes off the scoring setup. voc-retention's
  grants are split so each fits IAM's quotas: its guard Denies in one Denies policy of its own, an id-replacement Deny
  pair per partition on its own table, and every S3 write in a second inline policy.
- **Public and delegated callers:** a workspace's webhook computes the signature's HMAC even when the workspace routes
  nowhere, so a large body takes the same time either way. The voice relay reads its session's evidence only through a
  presigned GET of one object. An in-app micro-feedback answer opens only on its form's pages. An MCP credential reads
  only its minter's objectives, an agent none, and no delegated caller writes them.
- **The engineering agents are sandboxed:** each session is its own microVM with nothing in and only TCP 443 out, each
  of its users held to its own allowlist through a proxy, and a person's go before a pull request. Skill versions,
  role lessons and scorecards are written only by `voc-engineering-proposals`; only the PR reviewer comments on a pull
  request, and only on the one its run was started on. The dependency filler refuses a missing or mismatched hash, any
  host outside the public registries and any redirect. Self-managed GitLab hosts pass the SSRF rule and every request is
  pinned to the vetted public addresses.
- **A project-pinned MCP token** gets no feedback form tools, and its feedback reads leave out the stored contact
  fields. Agent decision emails are sent only from `-c emailFrom` and re-check each person in Cognito first.
- **Marketplace subscriptions are held to named listings.** The Bedrock model-agreement provider (VocCoreStack) and the
  Fable data-retention resource (VocProcessingStack) may subscribe the account only to the Marketplace products of
  the models they agree to (`aws-marketplace:ProductId`, `lib/utils/marketplace-product-ids.ts`), never to any
  product; every `aws-marketplace:Subscribe` must carry that condition.
- **CORS preflights answer the site's own origin** (with `Vary: Origin`); only the feedback widget's four public
  routes, which run on customers' own sites, still answer `*`. `.kiro/steering/structure.md` lists every
  unauthenticated route with its caller, its control and its preflight origin.
- **No plain-password sign-in on the web app client.** It keeps SRP, choice-based sign-in (passkeys) and refresh;
  `scripts/test-api.sh` signs in over SRP with `frontend/scripts/cognito-id-token.mjs` (the password read from
  `VOC_TEST_PASS`, never put on a command line) ([deployment.md → App sign-in flows](docs/deployment.md#app-sign-in-flows)).
- **App passwords need at least 15 characters** (was 8), with MFA on or off, as NIST SP 800-63B-4 asks of a
  single-factor password; the sign-in page (new password, reset password) and Account → Change password check it too.
- Log groups and the ECR repositories keep AWS-managed encryption by decision: the deployment's one customer-managed
  key stays for the customer data stores, and no other key is managed.
- voc-retention's rewrites of a workspace's S3 import originals run under their own role,
  `RetentionWorkerImportRewriteRole`, limited to one workspace id's `ws/<ws>/raw/s3_import/*` (read, put, version
  delete) and the bucket key.
- A feedback board's raw copy archived after an erasure changed its request or +1 is swept (every erasure change stamps
  `erased_at`, and the edit routes check after their archive), and an erasure that stops between its change and its
  second sweep leaves a guard the next erasure sweeps; both kept the erased address before.
- WAF logs (opt-in, `-c enableWaf=true`) redact the URI path, the query string and the Referer header, beside
  Authorization and Cookie: ballot, review-link, OAuth and email-token ids never reach the log.
- Engineering, retention and review-link grants are held to `default` and one workspace id per pattern, or to named
  attributes (`dynamodb:Attributes`).
- The engineering board refuses to act on a workspace's run for a request naming no scope.
- Domain APIs read a workspace's member and META rows only through the resolver's attributes (never a member's email or
  name).
- Changing a workspace's Radar Exa key checks the caller's role fresh, so an admin demoted moments before is refused.
- A chat run uses, and counts its tokens to, only a workspace its caller is a verified member of.
- The aggregates rebuild (Administration) no longer scans voc-aggregates: it lists the deployment's counters on the
  counters index, as a workspace's (`ws_counter` = `COUNTERS`).
- A participant's erasure by id (Participants) starts its feedback-board erasure through the settings API as the
  admin who asked, so the engagement API can no longer write an erasure job; inside a workspace it now needs one of
  the workspace's own admins, as every erasure does.
- A run's tenets and knowledge-pack drafts are written by the engineering proposals writer, so the runtime can no
  longer replace a tenets or pack counter (and drop an acceptance or approval); the bus router and report builder
  are denied the learning, repository, run-routing, write-claim and cache rows.
- The Radar brand guard of a workspace has a partition of its own, so the Radar API can no longer write over a
  source's config list; a guard written before keeps working until the next brand-list save moves it.
- **One workspace can no longer use up the day's email sending of the others or of the deployment:** a workspace's
  daily send cap is at most the deployment's new `workspace_daily_max` (1,000 by default, set by the deployment's
  administrators in Administration → Privacy & access → Boards → Participant email, or with `PUT
  /participants/settings`), and the deployment's own asks are counted apart (`SENDCOUNT#{day}` / `SCOPE#deployment`);
  5,000 a day over every scope still holds. In a workspace the card's daily limit takes that maximum as its own
  ([participants.md](docs/participants.md)).
- A form report's AI summary is built from the form's stored answers that the person who asks may see (read by the
  server through the forms API with their own category, source and workspace access), never from text the browser
  sends; `POST /settings/form-reports` takes `{form_id, filters}` ([feedback-forms.md](docs/feedback-forms.md)).
- An assistant plan approved in a workspace is keyed in that workspace (`WS#{ws}#PLAN#{id}`, listed per workspace), so
  no other workspace's request can reach it by key; the export, hard delete and erasure grants name one workspace id
  there, never a wildcard workspace ([assistant-plan-mode.md](docs/assistant-plan-mode.md)).
- Every engineering-agent grant on voc-engineering (runs, skills, memories, scorecards, cross-run records, write
  claims, cache claims, the sandbox record) and the scrapers API's workspace watermark reads name the deployment's
  scope and one workspace id, never a wildcard workspace that could match another family's keys.
- A workspace's morning brief builds its release-watch card from the workspace's own feedback only (D8).
- A retention window that deletes a workspace's form test responses also closes and clears the workspace's exports
  (D5).
- A workspace export leaves out the assistant conversation a plan was approved from (a member's own), reads only keys
  in its Scan of voc-engineering and reads those rows by key in the workspace's own partitions.
- A workspace delete's audit rows (kept for good) name the workspace by id and slug, never by its name.
- A failed paste import's job says "The reviews could not be parsed…", never an AWS error message naming the account
  or a resource.
- The persona's turns of a voice interview go through the PII redaction like the person's.
- The assistant's `get_engineering_run` refuses a caller who is not an administrator itself, beside the toolset's
  filter.
- The engineering board's role is denied writes of the rows other code trusts (a run's routing rows, the broker's
  write claims, the cache claims, the repositories' counters), as the router's and the report builder's are
  ([autonomous-engineering.md](docs/autonomous-engineering.md)).
- The learning loop's writer and voc-retention read only the attributes they name of a run, a conversation, a memory,
  a session cursor or a plan cap row: a read without a projection is refused.
- The engineering checkout and dependency caches are kept per workspace: the cache writer fills in the run's own scope
  (that workspace's connection credential and claim row), entries live under
  `engineering/cache/<scope>/<connection>/`, and a session may mount and read only its own scope's prefix; before, a
  workspace run's fill used the deployment's credential or was refused, and two workspaces' connections of one id
  shared one cache ([autonomous-engineering.md](docs/autonomous-engineering.md)).
- The connector broker refuses an agent's code-host write once the agent's own run's workspace is being deleted, and
  reads a binary file's text too (each run of 24 or more printable ASCII, UTF-8 or UTF-16 characters counts as an
  added line for the quoted-review and personal-data checks), so text no longer reaches the code host behind one NUL
  byte.
- The GitLab client's caches (a passed CI-protection check, the default branch, the token's own user, a member's
  level) are kept per workspace and instance, so one connection's answer is never reused for another workspace's
  connection of the same id or a connection moved to another instance.
- The engineering proposals writer reads the run every skill proposal, lesson and scorecard row names from the
  workspace's own `META` row before it writes, and refuses one whose run is not the workspace's or whose proposer,
  base, lesson scope, agent or scorecard run names another connection than the run started on
  ([autonomous-engineering.md](docs/autonomous-engineering.md)).
- An engineering mapper's package listing refuses a package reached through a link or resolving outside the checkout,
  so a repository's `pkg -> /` never lists the sandbox's files; a native session's deny of the Kiro key names every
  AWS partition.
- The engineering images install boto3 and every distribution it needs from one hashed lock file
  (`templates/orchestration/images/common/harness-requirements.txt`: wheels only, each checked against its sha256,
  nothing resolved at build time); a `BOTO3_VERSION` that is not the lock's boto3 fails the build
  ([deployment.md](docs/deployment.md)).
- An erasure by email declines a plan step that is waiting for its approver on a write naming the erased address, as
  the approver's Decline does: the step fails with an "erased" reason, a `step_declined` journal event records it, and
  its dependents are skipped. The waiting write itself is never rewritten. Each such step is counted in the erasure
  job's `plan_steps_declined` ([source-policies.md](docs/source-policies.md),
  [assistant-plan-mode.md](docs/assistant-plan-mode.md)).
- Once the deployment has any workspace, `PUT /settings/retention-windows` needs a platform admin, checked live
  against the user pool; a deployment admin who is not one gets 403. Before the first workspace the deployment's
  admins save the windows as before, and the read stays theirs ([multi-workspace.md](docs/multi-workspace.md)).
- **Guarded audit partitions for the engineering agents and agents** (TENETS.md D4,
  [autonomous-engineering.md](docs/autonomous-engineering.md)): the engineering audit (Kiro key, curation, raised
  caps, Learn, the Fable switch), repository connections (a connection, a GitHub App, the Issues source), the
  engineering settings' history (hard cap, role models, setup guide), a skill version's history, a Registry card's
  creation, a knowledge pack's approval, a tenets decision, an agent docs rendering, a person's approval, forget or
  restore of the agents' memory, an agent's pause and resume, the broker's host-write rows and an engineering run's
  history (status changes, signals, caps raises, task moves) each go to an `AUDIT#…` partition of their own
  (`WS#{ws}#AUDIT#…` in a workspace) under the audit-row guard: voc-agents joins the guarded tables, each partition has
  one named writer, and no role may change or remove a row. A workspace's export carries them, and its hard delete and
  an agent's delete for good keep them. The guard's entry for the Agents API names exactly `AUDIT#engineering` and
  `AUDIT#engineering#…`, not any partition starting with those characters.
- **Those audit rows name a person by their Cognito user id alone**, never a username (which can be an email address;
  a page reads the name from the user pool when it shows one), and a run's history rows name nobody: who made each
  change is a row of the run's own partition. What a person typed (a signal's note, a caps raise's or a block's
  reason, a connection change's or a skill decision's reason, a knowledge pack decision's reason) is kept on an
  editable row beside the audit row, never on it. The Kiro key's models listing lock records who asked by id too.
- **An erasure by email reaches the engineering agents' records of people**
  ([source-policies.md](docs/source-policies.md)): the person on a run's history becomes "a person", and the erased
  address is taken out of the typed notes beside the audit rows, the notes and reasons on run history written before,
  a tenets decision's reason, an administrator's note on a skill decision, and the names and typed reasons on the
  engineering settings (hard cap, role models, Fable switch, Kiro key), the setup guide, the repository connections
  (each connection, its GitHub Apps, a change's reason) and their CI attestations, history from before this release
  included. voc-retention holds its own copy of the engineering settings' and connections' write Deny, with one
  exception, an update of those names and reasons: it still cannot put, delete or change a cap, a model, a key, a
  connection or an attestation.
- **An erasure of a review reaches every quotation and citation of it in projects**
  ([project-workspace.md → Lineage](docs/project-workspace.md#lineage), [source-policies.md](docs/source-policies.md)):
  every review a stored document's text cites (`[fb:<id>]`) is kept in its `input_feedback_ids` (a save, merge,
  restore or revision keeps a citation only of a listed review, one the earlier version held or one the writer may see,
  and removes any other), and retention's lineage passes also find a document whose `content` or `analysis` cites an
  erased review, one stored before this release included. They remove the citation (with the space, brackets and
  separators it leaves empty) and replace the quotation it attributes (also after a short attribution, or closing a
  blockquote) and the same words quoted elsewhere uncited with `[quote removed: the review was erased]` in the
  document's language, counted in `erased_evidence.quotes_removed`; a kept review's quotation stays, and the erased
  review's own text is never read. The saved earlier revisions of research and custom documents get the same. A
  persona loses the representative quote an erased review supplied, in its job result and every saved revision, and
  its saved revisions lose the erased review's ids and are marked like the persona. A quotation is attributed to a
  review only in the review's stored, redacted form. voc-retention's role gains only the reads and rewrites of
  `content`, `analysis`, `quotes`, a revision's `persona` and `erased_evidence` these need, on the deployment's and one
  workspace id's project and document-version partitions.
- A document save (edit, restore, Revise from comments) that read the document before an erasure's lineage pass
  changed it is refused with a 409 instead of writing the erased review's id and citation back, and a save by an MCP
  client, a plan step or an agent that adds a citation of a review erased while the save checks its quotations is
  refused (409 `review_erased`); saving again leaves the citation out.
- **Plan mode and erasure** ([assistant-plan-mode.md](docs/assistant-plan-mode.md),
  [source-policies.md](docs/source-policies.md)): an approved plan write, or a write step about to run, that names an
  address an erasure by email ran on since the plan was approved no longer runs: the step fails with "Not run: the
  write named a person whose data was erased after the plan was approved." and its dependents are skipped. Each
  erasure by email records its start, that it is still running, and its end (before its audit row) under the
  address's hash (`AUDIT#erased_address#…`, never the address), which the agent conductor reads before each write
  step; a run killed at its end counts until an hour after its last record, and an address whose local part holds any
  character email allows is found. The deployment's erasure by email also reaches every deployment plan, whoever
  approved it, through a deployment plans registry, and takes the address out of their text.
- The feedback processor can no longer invoke `voc-retention`: a passed name-and-address recheck asks for its Silver
  rewrite with a message on a new queue, `voc-pii-silver-rewrite`, and `voc-retention` runs only that rewrite from the
  queue, refusing, logging and counting any other mode a message names (`RetentionRunFailed`, error type
  `QueuedModeRefused`), so the processor's role cannot start an erasure or a retention run
  ([data-lake-structure.md → Silver history](docs/data-lake-structure.md#silver-history-silver)).
- The engineering agents' quality gate runs git with every filter driver the checkout's own `.git/config` names
  switched off, never recurses into a submodule, and refuses a checkout whose git config points its work tree
  elsewhere, so a command planted in a repository's config never runs during the gate's reset or status.
- Workspace settings → Export follows the download link only when the server's answer is an https address, and the
  platform costs read logs its range only, never the caller's sub (the API access log names who asked).

### Upgrade notes

**Before the deploy**

- **Do not deploy over an existing stack in one update.** The re-key of `gsi4-by-feedback-id` and `gsi5-by-channel`
  and the new `gsi6-by-review-date` take five deploys (remove gsi4, add it on `gsi4pk`, remove gsi5, add it on
  `gsi5pk`, add gsi6), then a backfill of both keys on every stored feedback item; no script ships for that backfill.
  Until it ends, reads by id and by channel miss the older items
  ([multi-workspace.md → Upgrading](docs/multi-workspace.md#upgrading)).
- **The deploy changes an account-wide Bedrock setting.** With the engineering agents on (the default) and outside
  `-c inferenceScope=eu`, the deploy sets Amazon Bedrock's data retention in the app region to `aws_review` for the
  whole AWS account, so that Claude Fable 5.2 can run on the native harness. This affects every application in that
  account and region: AWS may review prompts and responses for abuse and keep Fable 5.2's request data for up to 30
  days, and Bedrock then invokes only models that support the mode. Every model the deployment grants was checked live
  under `aws_review` in us-west-2 or us-east-1, and the synth warns of what was not. The deploy never lowers the
  setting and leaves it as it is when the stacks are removed. `-c engineeringFableRetention=false` leaves the setting
  alone (Fable on Amazon Bedrock is then refused by name unless the account is already set; Fable on Kiro does not
  depend on it); how to set it back is in [deployment.md](docs/deployment.md#engineeringfableretention).
- **New defaults on an upgrade**, each with its own flag: the engineering agents (`-c engineeringAgents=false`), voice
  personas in us-east-1, us-west-2, eu-north-1 and ap-northeast-1 (`-c voicePersonas=false`; 3,000 minutes a month, at
  most about $150), the workspace hard delete (`-c workspaceHardDelete=false`) and the weekly cross-run Learn
  (`-c engineeringCrossRunLearn=off`). The agents run sessions only once their images are pushed and named
  (`-c engineeringImages`) and the sessions have a network (`-c engineeringAgentNetwork`, which needs a NAT gateway
  you pay for) ([deployment.md](docs/deployment.md#engineeringagents)).
- **Engineering transcripts:** an ended run's transcripts expire after 365 days. To keep them longer, set
  `-c engineeringTranscriptDays=<days>` (1 to 36,500) before the deploy and on every later one.
- **Workspaces on an existing deployment:** the deploy detects an existing deployment and keeps `workspacesNative` off,
  so it keeps working in its own scope as before. Moving it into workspaces is the operator-run
  [migration into `default`](docs/multi-workspace.md#the-migration-into-default-3h-m0-to-m4). The deploying
  credentials need `cloudformation:DescribeStacks` and `ssm:GetParameter`
  ([deployment.md](docs/deployment.md#workspacesnative)).
- **Region:** an existing deployment stays where its VocCoreStack is. A new deployment outside us-east-1, and a CI or
  packaging synth that the CDK CLI runs with an account, needs `-c region=<its region>`. Web search's stack deploys to
  us-east-1, so an app in another region also needs `npm run cdk:bootstrap -- aws://unknown-account/us-east-1`
  ([deployment.md → Region](docs/deployment.md#region)).
- **Lambda concurrency:** the account's concurrency quota must be at least 132, or 130 with
  `-c workspaceHardDelete=false`; otherwise raise it first or lower `-c mcpReservedConcurrency`
  ([deployment.md](docs/deployment.md#reserved-concurrency-of-the-mcp-endpoint--c-mcpreservedconcurrency)).
- **New Bedrock models:** Claude Fable 5.2 (engineering agents), Amazon Nova Sonic (voice), and the OpenAI GPT models of
  web search in us-east-1. Each deploy accepts their model agreements, best effort; Administration → AI models shows
  what is missing, and `-c modelAgreementRetry=<value>` runs them again. The deploy needs Docker or Finch for the new
  container images.
- **The deploying role and the deployment key:** the deploy re-encrypts the shared credentials secret under the
  deployment's key, so the CloudFormation role needs that key's Encrypt and Decrypt (the default key policy gives
  them).
- **API and MCP clients:** move MCP clients to the current tool names (the old → new table is in
  [mcp.md → Removed in 8.00.00](docs/mcp.md#removed-in-80000)); a client reading `projects_get`'s `documents` reads
  `document_sections`. Send `mode` (`create` or `update`) on `POST /scrapers` and `POST /integrations/{source}/apps`.
  Send `keep_existing_personas: false` to replace personas; without it they are added. Anything outside the app that
  reads `IdentityPoolId` or `cognito.identityPoolId` must stop, and a tool that calls the signed-in `/feedback-forms`
  routes from another origin in a browser no longer gets a CORS answer.
- **Third-party plugins:** a manifest whose recorded `integrity` hash no longer matches its code, or whose
  `minPlatformVersion` is later than 8.00.00, fails the synth; regenerate the hash with `npm run generate:integrity`.
- **With `-c inboundEmailDomain`:** a 7.09.05 inbox upgrades to 8.00.00 directly. This release moves delivery to
  SES → SNS → the intake queue and keeps the S3 → queue path during the deploy, so no email goes unqueued; the release
  after 8.00.00 removes the S3 path ([email-intake.md](docs/email-intake.md)).
- **If you set these options:** `-c emailFrom` now also brings `voc-agent-decision-mail`, and needs the SES identity
  verified. A Kiro API key from a Kiro region other than us-east-1 needs `-c engineeringKiroRegion=<region>`, and the
  agents' network must admit `management.<region>.kiro.dev` and `runtime.<region>.kiro.dev`. A
  `-c engineeringModelPrices` row without `cacheRead` / `cacheWrite` should set them to what you pay. With
  `-c requireMfa=true`, `scripts/test-api.sh` and the production e2e suite can't sign in with a password alone. With
  AWS WAF on, its logs add CloudWatch Logs charges per GB.
- **IAM:** VocProcessingStack adds `RetentionWorkerImportRewriteRole` (and `IMPORT_REWRITE_ROLE_ARN` on the retention
  worker), and the category reprocess worker gains `comprehend:DetectPiiEntities` with `PII_COMPREHEND=1`; VocCoreStack
  gains one customer-managed policy, `AgentsApiWriteAuditPolicy`, attached to the agents API's role; the MCP tokens
  role may put voc-projects' `AUDIT#write#*` and voc-workspaces' `AUDIT#WS#*`. None has a fixed cost.
- **Rebuild the layers** (`scripts/build-layers.sh`) before deploying: the signing-deps layer now ships Pillow 13.0.0
  and is also attached to the persona generator and importer jobs.
- The settings API (and its assist twin) may now invoke `voc-feedback-form-api` synchronously (VocCoreStack's
  settings core policy).

**Deploy order**

- **VocCoreStack first, and with VocApiStack.** VocCoreStack gains managed policies and exports that the other stacks'
  roles import. Its board pool's sign-up trigger reads the hashed review links, so deploy it in the same deploy as
  VocApiStack (`cdk deploy --all` and `npm run deploy:infra` do): with VocApiStack alone, an outside reviewer cannot
  sign up through a link made after the deploy.
- **The review-date index** goes in a deploy of its own after the gsi4 and gsi5 re-key (see the first note). A new
  deployment needs neither step.
- **Build and push the four engineering images** (`python`, `node`, `rust`, `java`) from this release's tree with
  `npm run images:build -- <language> <tag> --push`, then deploy their digests with
  `-c engineeringImages='{"python":"sha256:…","node":"sha256:…","rust":"sha256:…","java":"sha256:…"}'`
  ([deployment.md](docs/deployment.md#engineeringimages)). A language with no image refuses its launches, and a runtime
  keeps running the image its digest names until the new digest is deployed. Build them from this release's final
  tree: their runner mounts only its own scope's checkout-cache prefix (`engineering/cache/<scope>/<connection>/`),
  and their harness's boto3 comes from the hashed lock
  (`templates/orchestration/images/common/harness-requirements.txt`, botocore 1.43.124 with boto3 1.43.124; a
  `BOTO3_VERSION` other than the lock's fails the build). An image built earlier holds whatever botocore was newest
  then and cannot read the scoped cache.
- **Turning the engineering agents off later:** deploy VocProcessingStack and VocApiStack first with
  `-c engineeringAgents=false --exclusively`, then the rest. To turn them back on after turning them off under
  `protectData`, deploy with `-c engineeringKeptStores=true` and keep it on every later deploy
  ([deployment.md](docs/deployment.md#engineeringagents)).

**After the deploy**

- **Add the first platform admin by hand.** An upgraded deployment gets the `platform-admins` group with no member:
  `aws cognito-idp admin-add-user-to-group --user-pool-id <UserPoolId> --username <user> --group-name platform-admins`.
- **Run the one-off scripts**, from `voc-datalake/`, each first as the dry run shown and then again with `--apply`
  (and `--operator <your id>` where shown). All are safe to re-run.
  - The retention windows' move, right after the first deploy: `.venv/bin/python scripts/retention/move_windows.py`
    (about 20 minutes). Until it has run the daily retention run fails by name and deletes nothing, and uploads, form
    imports and plugin runs of sources that keep personal data are refused and retried
    ([deployment.md](docs/deployment.md#source-policies-and-the-retention-worker)).
  - The review registries, once the drain the script names has passed, even if the dry run says the marker is there:
    `.venv/bin/python scripts/projects/backfill_review_registries.py`. Until then an erasure by email of the deployment
    fails by name before it deletes anything. Then
    `.venv/bin/python scripts/projects/sweep_deleted_project_reviews.py` (`--apply --operator <your id>`) removes the
    review links and threads that projects deleted before the upgrade left behind.
  - The review-date index, after its deploy: `.venv/bin/python scripts/retention/backfill_review_dates.py`. Until
    then review-date windows walk the processing days, as before.
  - The accounts an erasure must find:
    `.venv/bin/python scripts/retention/remember_identities.py --user-pool-id <UserPoolId>`.
  - The prioritization ballots, before you deploy the release after 8.00.00:
    `.venv/bin/python scripts/projects/move_ballots.py --all --workspaces-table <voc-workspaces table>`
    (`--apply --operator <your id>`), again until every board says "already moved"
    ([deployment.md](docs/deployment.md#move-the-prioritization-ballots-800)).
  - The legacy methodology block for documents made before 6.04.00:
    `.venv/bin/python scripts/projects/backfill_legacy_methodology.py --region <region>` (`--apply --operator <your id>`)
    ([deployment.md](docs/deployment.md#upgrading-to-80000-the-legacy-methodology-backfill)).
  - The flag rows' editors, so an erasure of an admin reaches the flags they edited:
    `.venv/bin/python scripts/workspaces/flag_editors_backfill.py --aggregates-table <voc-aggregates table>`.
  - The pin form registry, so an erasure, the export and the hard delete reach every pin:
    `.venv/bin/python scripts/workspaces/pin_form_ids_backfill.py --aggregates-table <voc-aggregates table>`.
  - The review link registry's `ttl`:
    `.venv/bin/python scripts/workspaces/review_link_registry_ttl_backfill.py --projects-table <voc-projects table>`.
  - The per-source counters, so threshold triggers over sources stop reporting `counts_start`, and the pre-6.x persona
    rows: `.venv/bin/python scripts/retention/rebuild_aggregates.py --stack VocCoreStack --region <region>` with no
    `--from` or `--to`, once for the deployment and once per workspace with `--workspace ws_…`. `--apply` refuses while
    any item was processed in the last 24 hours; add `--allow-recent` once the aggregator's `IteratorAge` is zero
    ([processing-pipeline.md](docs/processing-pipeline.md#rebuilding-aggregates-for-a-window)).
  - **By 2027-01-31**, or the import history and MCP token audit rows written before 5.76.00 expire:
    `.venv/bin/python scripts/retention/remove_ttl.py --stack VocCoreStack --region <region>`
    ([deployment.md](docs/deployment.md#upgrading-from-a-release-with-a-90-day-ttl-before-20300)).
  - The per-project MCP tokens retired in 3.00.00:
    `.venv/bin/python scripts/mcp_tokens/delete_retired_tokens.py` (`--apply --operator <your id>`)
    ([mcp.md](docs/mcp.md)).
  - The board accounts confirmed before 5.45.00:
    `.venv/bin/python scripts/ops/board_legacy_accounts.py --before <the day you first deployed 5.45.00 or later>`
    ([feature-requests.md](docs/feature-requests.md)).
  - If needed: `scripts/retention/rebuild_radar_counters.py` once per scope, to drop the counts of Radar reviews
    erased earlier; `scripts/plugins/orphan_secret_keys.py`, to remove the shared plugin secret's keys no loaded plugin
    reads; `scripts/workspaces/orphan_members.py --table <voc-workspaces table> --user-pool-id <UserPoolId>`, for the
    memberships of deleted accounts.
- **Nothing to run for these:** voc-retention runs the workspace counters' and the plans' registry backfills itself,
  and the MCP tokens list its creator index; until their marks are written (within a day or two) a workspace's export
  and hard delete refuse by name
  ([deployment.md](docs/deployment.md#upgrading-from-70905-or-earlier-the-workspace-counters-and-the-plans-registry-backfills)).
  The deploy copies the old secrets' values to SSM and mints the digest key; under `protectData`, delete the three old
  secrets by hand after the next release
  ([deployment.md → Upgrading to 8.00.00: secrets to SSM](docs/deployment.md#upgrading-to-80000-secrets-to-ssm)).
  The first retention run indexes the existing conversations, memories and briefs for erasure.
- **Review links made before 8.00.00** keep working by their raw id until they expire, at most 90 days after the
  deploy; then no raw-keyed link admits anyone
  ([document-review.md → How a link's id is stored](docs/document-review.md#how-a-links-id-is-stored)).
- **Save alerting again** (Administration → System → Logs → Alerts), so the alarms move to the new `Deployment`
  dimension and get the new alarms. With the committed plugins and the defaults, alerting reads 74 alarm metrics, about
  $7.40 a month before the free tier (67 without the engineering agents)
  ([deployment.md → Operational alerts](docs/deployment.md#operational-alerts-administration--system--logs--alerts)).
  The reconciliation and the counters' daily rebuild add Lambdas and EventBridge
  rules to VocProcessingStack, with no fixed cost.
- **The migration into `default` copies more:** besides the families it moved before, it copies the deployment's
  morning briefs and their subscribers, assistant plans, the AI-model picks and the agents' seed markers (the default
  agent's `AGENTSEED` / `META` and the engineering agents' `AGENTSEED#<slug>` / `META`, as `SEED#<slug>`, so an agent
  archived before the move is not seeded again). Any other row in those partitions makes the agents step refuse with
  `unknown_seed_row`, naming the row; a 7.09.05 table holds only the default agent's marker. Run its steps as
  [multi-workspace.md](docs/multi-workspace.md#the-migration-into-default-3h-m0-to-m4) lists them.
- **Routed MCP tokens lose the agents tools:** after the move into default, a deployment-wide MCP token routed into
  default is refused and says to make a new token inside the default workspace. A token made in a workspace is not
  offered `agents_run`; a workspace's admins start runs in the app ([mcp.md](docs/mcp.md)).
- **What changes for people:** people who used to change or delete any feedback form get 403
  (`form_admin_or_creator`) unless they are an admin or its creator, and a form made before 7.04.00 has no recorded
  creator, so only admins. Nobody can change their own email address. A form receiving more than 10,000 responses a day
  is refused past that until an admin raises its cap. An app connector whose stored id is not a numeric App Store id or
  an Android package name is skipped. Scrapers skip pages a site's robots.txt disallows, and every page of a site whose
  robots.txt answers 5xx or 429 or can't be reached for that run. The browser's shared `voc-config` record is not
  carried over, so each person picks their time range once more. A schedule a circuit breaker turned off before this
  release stays off until the source is turned on again. Links with `?tab=` or `?section=` are not read; save the new
  paths.
- **Sources without a profile:** an upgraded deployment keeps personal data for them, as before, until an admin
  switches the default to Redact. New source profiles start at Redact.
- **Logs and metrics:** the assistant Lambdas' lines are JSON, so saved Logs Insights queries that parsed their text
  should read the fields. New metrics include `SilverVersionFailures` (rising means edits are refused: check the raw
  bucket's access), `WriteAuditFailures`, `AggregatesMismatch`, `PiiCheckPending`, `FeedbackStoredUnenriched` and
  `RetentionUnscopedRowsSkipped`. Outside us-east-1, the old `CustomCrossRegionExport…` log groups stay: give them a
  retention or delete them.
- **Sign-in scripts:** `scripts/test-api.sh` and any script of yours that ran `aws cognito-idp initiate-auth
  --auth-flow USER_PASSWORD_AUTH` against the web client are refused after this deploy. Run `npm install` in
  `voc-datalake/frontend` and use `node frontend/scripts/cognito-id-token.mjs <UserPoolId> <UserPoolClientId>
  <username>` with the password in `VOC_TEST_PASS` (test-api.sh does this itself).
- **Passwords:** existing passwords shorter than 15 characters keep working; Cognito checks the policy only when a
  password is set, changed or reset. The `deployment-test` user needs a password of 15 or more characters the next
  time it is set; the e2e users (32) and the bootstrapped `admin`'s temporary password (16) already meet it. To make
  everyone move now, reset their passwords from Administration → Users.
- **Adding a model:** a new allowlisted model also needs its Marketplace product id in
  `voc-datalake/lib/utils/marketplace-product-ids.ts` (from the model's card in the Bedrock user guide), or the synth
  fails.
- **Re-key the feedback after the deploy:** once the 8.00.00 deploy has finished (VocProcessingStack included), and not
  while a workspace's hard delete runs, run from `voc-datalake/` with read and write on voc-feedback and voc-aggregates:
  `.venv/bin/python scripts/retention/rekey_feedback.py` (dry run), then `--apply`, then the dry run again to check that
  nothing is left under an old key and every scope is marked (`--scope deployment|<ws id>` for one scope). It costs one
  strongly consistent Scan of voc-feedback and one two-write transaction per copied review, and is safe to interrupt and
  re-run. Exit code 1 names reviews stored twice under two brands after a `brandName` change: resolve them and run it
  again; that scope stays unmarked meanwhile and its readers keep reading both keys. The originals are kept
  (`rekeyed_to`, no index keys); removing them is a later decision. A deployment created on 8.00.00 needs nothing. A
  deployment moving into `default` may run it before or after the move; after it, with `--scope default` if the
  deployment's mark has no `all_scopes`. The processor's role gains `dynamodb:Query` on `gsi4-by-feedback-id` only.
- **JSON uploads made before 8.00.00:** run `.venv/bin/python scripts/retention/attribute_json_uploads.py --raw-bucket
  <bucket>` once, then with `--apply`, so a whole-source erasure deletes them. Raw copies of board rows deleted before
  8.00.00 are reached only by a whole-source erasure of `feature_requests`.
- **Workflows copied before this release keep their steps**, including the Autonomous Product copies already seeded in
  each workspace: to get the PRD, add a **Write the PRD** step in the workflow editor between the PR/FAQ's persona
  review (`agreed`) and **Build the prototype**.
- A PR/FAQ or PRD job running during the deploy saves without sentence citations.
- **Projects TTL on an existing deployment:** it stays off. Run `scan_projects_ttl.py`, then deploy once with
  `-c enableProjectsTtl=true`. A deployment that already ran with `-c enableProjectsTtl=true` passes it on its first
  8.00.00 deploy, or the TTL turns off. Deploy credentials need `ssm:GetParameter` on `/[<prefix>-]voc/projects/ttl`.
- **Engineering token connections:** existing fine-grained tokens keep working; for issue comments and labels, replace
  the token with one that also has Issues (Read and write).
- **The deployment's counter rebuild waits for a layout stamp:** after the upgrade, voc-retention stamps the
  deployment's older counter rows on its own (two daily windows, at least 12 hours apart). Until then a rebuild of the
  deployment's counters ends failed with "The deployment's counters are still being listed for the rebuild": start it
  again a day or two later. Workspace rebuilds and new deployments are not affected.
- **Run the avatar thumbnails backfill once** from `voc-datalake/` (`.venv/bin/python
  scripts/projects/backfill_avatar_thumbnails.py` for the dry run, then `--apply --operator <id>`; needs Pillow): it
  gives every persona avatar made earlier, projects' and company personas', in every workspace, its 256 px copy beside
  the original and points the persona at it; the original is never changed or deleted, and a second run changes
  nothing ([deployment.md](docs/deployment.md#upgrading-to-80000-the-avatar-thumbnails-backfill)).
- **Email counts:** the deployment's own asks start a new count (`SCOPE#deployment`) at zero on the deploy day, so they
  may send up to their cap again that day (still within 5,000 for every scope); a workspace whose stored daily cap is
  above 1,000 now sends at most 1,000 a day until the deployment's administrators raise `workspace_daily_max`.
- **The built-in Autonomous Product workflow** ("Reviews → Prototype") now sets `gate_decider: ai`: an AI-driven
  owner's runs are decided at their gates by the AI judge; runs already waiting keep waiting.
- **The checkout cache refills once:** entries move to `engineering/cache/<scope>/<connection>/`, so the first launch
  of each commit after the upgrade fills the cache again; the old entries expire with the bucket's 30-day rule. The
  agent roles' policies grow by about 44 bytes each.
- **A paste import parsed but not confirmed inside a workspace before the deploy** answers 404 on confirm (its job
  moved to the workspace's keys; the job lives an hour): paste it again.
- **Operator scripts take `--workspaces-table`:** `remove_orphan_ballots.py` and `move_ballots.py` with `--workspace …
  --apply`, and `delete_retired_tokens.py` when it finds a workspace's row, refuse to run without it (or
  `WORKSPACES_TABLE`); pass the core stack's voc-workspaces table.
- **Three roles gain narrow permissions, no new resource, no fixed cost:** voc-retention an UpdateItem and a PutItem on
  voc-agents' plan partitions (a declined plan step and its journal event, attribute-limited); the settings API a
  Query of voc-workspaces' `WORKSPACES` listing partition; the voice relay one more attribute of its own session row,
  `citation_usage` (a session that ran before the upgrade has none, and its citation tokens stay uncounted).
- **An owner who never chose a way of working counts as AI-driven** (the documented default, `GET /users/me/ai-mode`),
  so the AI judge decides at their workflows' gates when the workflow says `ai`. To keep a person deciding, set the
  owner's way of working to Human-driven or AI-assisted, or the workflow's gate decider to `human`.
- **A new SQS queue, no action:** VocProcessingStack adds `voc-pii-silver-rewrite` and its dead-letter queue
  `voc-pii-silver-rewrite-dlq` (the Core key, TLS only) with an event source mapping on `voc-retention`; pay per use,
  no fixed cost. A message moves to the dead-letter queue after 5 failed receives. With alerting on, the dead-letter
  queue gets its own alarm and a row on Administration → System → Logs (`pii-silver-rewrite-dlq`);
  [deployment.md](docs/deployment.md) says how to redrive it.
- **A new voc-conversations index, no action:** VocCoreStack adds `gsi2-by-scope-kind-updated-at` (keys only, on
  demand, built in the background while the table stays available). voc-retention's daily `review_citations` phase
  gives the conversations saved before this release their `scope_kind` (one pass, then trailing passes a day apart
  until one finds none left; one conditional update of that attribute each, no message read or changed), and the
  leadership view's rollup keeps today's read until that walk is done, so its figures do not change during the upgrade.
- **The deployment plans registry fills once:** after the deploy, the daily retention window starts the layout
  backfill's `deployment_plans` step (a keys-only Scan of voc-agents' plan rows, twice, 12 hours apart), which lists
  the deployment plans approved before this release in `PLAN#deployment_registry`. Until its mark is written, an
  erasure by email does not reach such a plan someone else approved. An erasure that ran before this release left no
  record in `AUDIT#erased_address#…`, so a plan write approved before it is not stopped by the new check.
- **The migration's `engineering-audit` step reads the user pool:** the operator running the migration into `default`
  needs `cognito-idp:ListUsers` on the user pool, to turn a username on an engineering audit or settings history row
  into the account's id for default's copy. A migration run adds the step to its M2 steps; the deployment's original
  rows are unchanged.
- **Audit rows written before this release stay where they were** (the claims' partitions, `CONNECTIONS#<ws>`, the
  settings', skills', cards', knowledge packs', memory's, agents' and runs' own partitions): no migration. They are
  still read and exported, and an erasure by email still rewrites them there; new rows go to the new partitions.
- **New read routes:** `POST /projects/{id}/documents/{document_id}/quote-check` and
  `POST /projects/{id}/documents/quote-check`, which the AI assistant's Update document and Create document cards call
  before they are raised. An approval card raised before the deploy and still pending keeps its unchecked text until
  it expires with its interrupt.
- **New customer-managed policies in VocCoreStack, deploy it first as always:** `AgentsApiEngineeringPolicy` and
  `AgentsApiEngineeringWritesPolicy` (the Agents API's engineering reads and writes), and
  `EngineeringSupervisorWritesPolicy`, `EngineeringStartWritesPolicy` and `EngineeringBoardWritesPolicy` (the
  supervisor's, start function's and board's writes, their permissions unchanged), their ARNs exported to the stacks
  whose roles use them. Narrow role changes, no new resource: voc-agent-conductor one projected Query of
  `AUDIT#erased_address#*`, the voice relay one more attribute of its session row (`usage_final`), the workspace
  export role's voc-agents Query the new audit partitions, voc-retention the project, version and engineering
  administrators' rows statements above (it keeps ten managed policies).
- **The engineering images changed again in this release** (the node image's TypeScript, ESLint and Vitest pins, the
  benchmark session's case budget, the quality gate's git settings): an image built from an earlier tree must be built
  and pushed again, as the image note above says.
- **Documents stored before this release are not rewritten.** A citation the row does not list joins its lineage on
  the document's next save, restore or revision, or is removed by the next erasure or retention pass that runs with its
  review's source. The first erasure or retention run after the deploy reads the text of every document, each
  document-version partition and each persona's revisions in the projects it walks (one Query page per 100
  revisions), so it transfers more data.
- **Documents made before this release:** a PR/FAQ or PRD whose generation gathered its evidence before the deploy is
  saved without the quotation check (regenerate it to have its quotations checked), and a merged PR/FAQ or PRD made
  before it has no methodology block, so the legacy methodology backfill marks it `legacy_document`.


## [7.09.05] - 2026-12-24

A new data lake tenet, D8: each workspace is its own boundary. Tenets only; nothing in the platform changes.

### Added

- **Tenet D8, "Each workspace is its own boundary"** ([TENETS.md](TENETS.md#d8-each-workspace-is-its-own-boundary)):
  a workspace's data stays in that workspace, a share copies it and the importing workspace owns its copy, and no
  access crosses workspaces unless explicitly granted. D5 says what that means for an erasure: it reaches every derived
  copy inside the workspace that holds the item, never a copy another workspace imported. The pull request check
  (`Tenets touched:`), the pull request template, the pull request checklist and the tenets review accept and name
  D8. The platform has no workspaces yet, so the tenet has no gap to close until they arrive.

## [7.09.04] - 2026-12-23

Every dependency at its newest release (TypeScript excepted, below), with the open Dependabot alerts closed, and the
credit for the 7.09.01 fix.

### Changed

- **Credit for the 7.09.01 aggregator fix:** the report and patch behind it (#600, PR #597) are by
  @sharmashataksh-source. 7.09.01 named them only as "a user's report and patch".
- **i18n authoring tool:** `i18next-parser` is deprecated upstream, so `npm run i18n:extract` and
  `npm run i18n:validate` now run `i18next-cli` 1.99.2 (`voc-datalake/frontend/i18next.config.js` replaces
  `i18next-parser.config.js`). It has the same locales, input, output path, separators and sort order, keeps removed
  keys, and reads no keys from comments. The read-only gate `npm run check:i18n` is unchanged. Like the old parser,
  extraction rewrites the locale files, so review its diff.
- **Frontend majors:** `i18next` 27.2.16 and `react-i18next` 18.0.4. No setting changed, because the app already
  sets `fallbackLng: 'en'` and `supportedLngs`. One difference: an empty translation now shows the English text
  instead of a blank, and no shipped locale has one. `@xyflow/react` 13.1.0 for the workflow canvas, with the same
  fit margin (`'6.5%'`, v13 reads a number as pixels), selected arrows kept under the steps, and the canvas
  following the app theme rather than the OS colour scheme. Tests: `jsdom` 31.3.0 and `@testing-library/jest-dom`
  8.0.0.
- **Lint:** `eslint-plugin-unicorn` 81.0.2 in the CDK app, the frontend and the stream Lambda. It needed no config
  or code change. `typescript-eslint` 8.77's `prefer-optional-chain` rewrote four conditions in the frontend, with
  the same behaviour.
- **CDK:** `aws-cdk-lib` 2.279.0 and the `aws-cdk` CLI 2.1152.0.
- **Every npm package at its latest minor and patch** in the six lockfiles, including transitive packages
  (`npm update`). Among them: the stream Lambda's AWS SDK clients 3.1196.0 (`@aws-sdk/client-lambda` included),
  ESLint 10.17, knip 6.57, Stryker 10.2, Vite 8.4.5, Playwright 1.66.1 and lucide-react 1.96.
- **Python:** `aws-lambda-powertools` 3.42.2 (the ingestion-deps and processing-deps layers and
  `requirements-dev.txt`). `cryptography` floor 51.0.1 in the signing layer, which has ARM64 wheels for CPython
  3.15. `lxml` floor 6.2.1 in the email-intake layer. `google-play-scraper` floor 1.4.0 in the ingestion layer.
  Dev tools: `ruff` 0.17.8, `mutmut` 3.10.0, `pytest-xdist` 3.9.0, and the `boto3` / `boto3-stubs` 1.45.7 and
  `moto` 5.2.7 floors.
- **GitHub Actions:** `actions/setup-node` 7.2.0 and `zizmor` 1.33.1 (version and digest in `quality-gates.yml`,
  and the local pin in `scripts/actions-lint.sh`).
- **Not upgraded:** TypeScript stays at 6.0.3. TypeScript 7 drops the compiler API that `typescript-eslint` uses,
  and `typescript-eslint` 8.77 supports only `<6.1`.
- **Duplication gate:** `jscpd` 5.4.4 fixes an off-by-one in `--min-lines`. Before it, a clone of exactly 5 lines
  (the gate's `minLines`) was never reported. The 227 such clones it found are removed (shared helpers and test
  fixtures), so the gate stays at threshold 0. The five inline `jscpd:ignore` regions are gone too, each with a proper
  fix rather than an exemption.

### Fixed

- **Assistant `#` mentions:** a project document with a blank title showed an empty label (its token was a bare `#`);
  it is now listed as `Untitled`, as the persona round already names it. The SPA uses the stream Lambda's
  `documentLabel` instead of its own copy, and the generate-personas and brand-settings argument schemas are likewise
  one definition in the stream, imported by the SPA through `@stream`.

### Security

- `pypdf` 7.1.1 → 7.4.2 in the signing layer, the Documents Library's PDF reader. It closes GHSA alert #236 (high:
  memory use from crafted CMap entries) and adds the later limits on `/ToUnicode` CMaps, ASCII85, embedded files,
  indexed colour tables and named destinations. It is still pinned exactly.
- The frontend's dev tree has no npm audit finding left. Removing `i18next-parser` removes `cheerio` and with it
  `domutils`, `css-what`, `css-select`, `htmlparser2` and `parse5` (alerts #234, #238, #241, #242, and the newer
  `parse5` and `domutils` advisories `npm audit` reported). The three npm `overrides` that existed only for that
  parser (`i18next-parser` → app `i18next`, and `quick-temp` / `broccoli-plugin` → rimraf 6) are gone.
  `scripts/dependency-overrides.test.mjs` now fails if any of those packages is installed again, and checks that
  `i18next-cli` uses the app's `i18next`.
- `aws-cdk-lib` 2.279.0 bundles `minimatch` 11.0.12, which closes alert #232 (GHSA-3924-r96c-gp9w, low).

### Upgrade notes

- The operator scripts read stack outputs through one helper (`voc-datalake/scripts/operator_common.py`). The
  retention scripts (`scripts/retention/*`) and the MCP-token backfill now stop with "has no … output" when the output
  exists but is empty, as the memory backfill already did; before, they went on with an empty value.

- Run `npm ci` in each package directory. In `voc-datalake/`, refresh the venv with
  `pip install -r requirements-dev.txt` plus the four `lambda/layers/*/requirements.txt`. The layers' new pins are
  built by the next `cdk deploy` (`scripts/build-layers.sh`).
- The template hashes of VocApiStack and VocProcessingStack in `lib/test-support/baseline.json` move, because of
  the version bump and the stream Lambda's lockfile. Every resource name is unchanged, so nothing is replaced.
- VocCoreStack's product-document extractor is now built as a self-contained bundle: its handler plus the two
  standard-library modules it shares with `lambda/shared/` (`dynamodb_errors.py`, `invocation_cost_line.py`),
  instead of keeping its own copies of them. Its handler string becomes `product_doc_extractor/handler.lambda_handler`
  and its code asset changes, but the function is updated in place, not replaced. Building it now needs Docker,
  like the stack's two Cognito triggers already did. VocCoreStack's template hash moves for this reason.

## [7.09.03] - 2026-12-16

A sentiment score stored as text that spells a number too large for a float (`'1E400'`) made a problem's average
infinite (found in 7.09.02's review): `shared/dynamo_values.py` `finite_number_in` took it as a finite Decimal, and
Problem Analysis's `float()` of it was `inf`. Two scores of `'1E308'`, each a float, summed to infinity the same way, and
the aggregator's `_image_score` took text outside DynamoDB's number range (`'1E200'`, `'1E-400'`) as a number that
DynamoDB then refused.

### Fixed

- **Only a number a DynamoDB N can hold is a number** (`shared/dynamo_values.py` `finite_number_in`, the one rule):
  text is parsed with boto3's own `DYNAMODB_CONTEXT` (so a value boto3 would refuse to send, with more than 38
  significant digits or a zero past N's exponent such as `'0E-200'`, is refused) and read as a number only when it is
  0 or from 1E-130 to 9.99E+125 in size (`N_SMALLEST`, `N_LARGEST`); anything else is refused, as `NaN` and
  `Infinity` are. Problem Analysis counts a refused score as 0, and the aggregator's `_image_score` returns it
  unchanged, so its record fails alone as any other unsummable score does. Inside that range a float sum of any number
  of scores stays finite, and a stored N number is always inside it, so only text could be outside.

### Tests

- `lambda/shared/test/test_problem_aggregation.py` (7 new cases): `'1E400'`, `'-1E400'`, `'1E308'`, `'1E200'` and
  `'1E-400'` count as 0 in a problem's average, two scores of `'1E308'` give a finite average, and `'9E125'` counts as
  its number. Red first: the average was `inf` or `-inf`. (The smallest N, 1E-130, is pinned by the aggregator's test:
  the average is rounded to 4 decimals, so it cannot tell 1E-130 from 0.)
- `lambda/aggregator/test/test_text_score.py` (12 new cases): `_image_score` returns `'1E400'`, `'-1E400'`, `'1E200'`,
  `'1E-400'`, `'1E-140'`, `'1E126'`, `'0E-200'` and a 39-digit value unchanged, and reads `'9E125'`, `'-1E-130'`,
  exactly `N_LARGEST` and `'0.000'` as numbers. Red first on the old rule: it returned `Decimal('1E+400')`. Each part of
  the rule is pinned: parsing without boto3's context, `abs()` in place of `copy_abs()`, no top bound, no bottom bound
  (`'1E-140'` passes boto3's context, which refuses only below 1E-165), or 1E-130 made exclusive each fails a case.

## [7.09.02] - 2026-12-16

Problem Analysis counted a sentiment score stored as text as 0 (found in 7.09.01's review): a row a replay stored before
7.09.01 holds `sentiment_score` as S (#600), and `GET /feedback/problems` averaged it as a neutral review, so such a
problem's average sentiment leaned toward 0.

### Fixed

- **Problem Analysis reads a text score as its number** (`shared/problem_aggregation.py` `_score`): a stored number
  as before; text that spells a finite number as that number; anything else (non-numeric text, `NaN`, `Infinity`,
  none, a bool) as 0, as before. It reads the text through the same rule as the aggregator,
  `shared/dynamo_values.py` `finite_number_in`, which moves there from `aggregator/handler.py` (one copy).

### Tests

- `lambda/shared/test/test_problem_aggregation.py` (10 new cases): a problem's average over a row with a text score (plain,
  padded, with an exponent) counts it as its number; non-numeric text, `NaN`, `Infinity`, `-Infinity`, empty text,
  none and a bool count as 0. Red first: the 3 text cases failed before the fix (the 7 others pin today's result and
  fail when the finite check or the bool guard is removed).

## [7.09.01] - 2026-12-15

The aggregator failed every record of a re-imported CSV (from a user's report and patch, #600): the Dashboard stayed
empty while enrichment succeeded. The processor wraps `process_feedback` in Powertools' `idempotent_function`, which
saved its result with its JSON `Encoder`, writing a Decimal as text. So a replay (the same rows imported again into the
same source within the store's hour, after the first copies were erased) returned every number as a string, and
`write_to_dynamodb` stored `sentiment_score`, `rating` and the rest as S. The aggregator's arrival transaction then
carried the S score as `:val` in `SET #sum = if_not_exists(#sum, :zero) + :val` on `METRIC#daily_sentiment_avg`, and
DynamoDB refused the whole TransactWriteItems ("Incorrect operand type for operator or function; operator or function:
+, operand type: S"); the coalesced run's `_summable_score` sent it to `_apply_alone`, which failed the same way. A
first import was never affected.

### Fixed

- **The processor keeps every number a number on a replay** (`processor/handler.py` `_RESULT_SERIALIZER`, the
  idempotent function's `output_serializer`): each Decimal, at any depth, is saved as a one-key map of its text and
  read back as that Decimal; nothing else changes type (text that looks like a number stays text). A replayed item is
  stored with the first copy's attribute types. A record saved before this deploy (one hour at most) replays as before.
- **The aggregator reads a numeric-text score as its number** (`aggregator/handler.py` `_image_score`, the one reader
  of the INSERT, MODIFY, REMOVE and coalesced paths): a str that spells a finite number is that Decimal; non-numeric
  text, `NaN` and `Infinity` are returned unchanged, so such a record still fails alone.

### Upgrade notes

- Rows imported before this fix whose numbers were stored as text (a replay of a CSV re-imported within the hour) were
  never counted in the metrics. Until they are recounted, an edit or erasure of one of them subtracts counts that were
  never added.
- To count them, run `voc-datalake/scripts/retention/rebuild_aggregates.py` once after deploying, before editing or
  erasing such rows: it runs dry by default and `--apply` writes, recounting every metric from the stored rows.
- The stored rows keep their text types (nothing rewrites them); the recount reads their score and rating as numbers.

### Tests

- `lambda/aggregator/test/test_text_score.py` (new, 14): the average update's `:val` is a Decimal and every `+` operand
  a number; a real TransactWriteItems through `record_handler` commits (moto); a coalesced run of three text-score
  inserts fails no record; a row stored with a text score reverses as it arrived, and an edit of it moves the average
  by the numbers; non-finite or non-numeric text is unchanged; finite numeric text is its Decimal. Red first: 9 failed
  without the fix (the 5 "unchanged" cases passed).
- The three poison-record tests that used the numeric text `'0.5'` (`test_arrival_run.py`, `test_removal_run.py`,
  `test_reversal_claims.py`) use `'n/a'`, so they still test that an unsummable score fails alone.
- `lambda/processor/test/test_replayed_result_types.py` (new, 5; moto, the real idempotency store): a replay is the
  first run's item with every number a Decimal; a first run stored, then erased, then the same message's replay
  stored: N for every number, nested maps and lists too, and text that looks like a number still S; a None result
  replays as None; the serializer round-trips any result. Red first: the replay and stored-types tests failed without
  the fix.
- `lambda/shared/test/test_rebuild_aggregates_script.py`: a row stored with a text score and a text rating keeps them
  as text and is recounted as numbers (the day's average gets the score, the rating profile counts it under its
  stars). Red when `rating_bucket` refuses a str, and when both of the recount's score readings (`_image_score` and its
  own `Decimal(str(score))`) are broken; either alone still reads it.

Load: unchanged (no read or write more; the idempotency record's JSON a few bytes longer per number).

## [7.09.00] - 2026-12-07

**Board self sign-up is opt-in**: the feedback boards' and document review links' own user pool is admin-create
only unless the deployment is deployed with `-c boardSelfSignUp=true`
([deployment.md](docs/deployment.md#board-self-sign-up--c-boardselfsignup)). Account security checks flag a pool that
accepts sign-ups at all, even one gated as this one is, and some switch it off by themselves, leaving the deployment
drifted from its template; a deployment now opens it only when it invites people from outside.

### Changed

- **`voc-board-user-pool` takes no self sign-up by default** (`AllowAdminCreateUserOnly: true`; `lib/utils/
  board-self-sign-up.ts`, `lib/stacks/core-board-auth.ts`). With `-c boardSelfSignUp=true` it takes sign-ups as
  before, behind the same PreSignUp trigger (an address a non-archived board's audience, the company domains or an
  active review link admits) and the same emailed confirmation code. The flag updates the pool in place; its logical
  id and name are unchanged, so nothing is replaced and existing board accounts keep signing in.
- **The SPA knows which**: `config.json`'s `board.selfSignUp` (written by the API stack from the same flag, and by
  `npm run deploy:frontend` from VocCoreStack's new `BoardSelfSignUp` output). Off, the board sign-in never calls
  `SignUp`: every address takes the returning person's step (an Email OTP or a password-reset code), and the
  sign-in page says sign-in is by invitation, in the nine languages, since an address without an account gets no
  code. A config without the field (written before 7.09.00) reads as on.

### Upgrade notes

- **A deployment whose boards or review links invite people from outside the company** (an `anyone` board, a board
  with listed domains or addresses, a review link for an outside reviewer) must deploy with
  `-c boardSelfSignUp=true` to keep new people signing up; without it, existing board accounts keep working and new
  ones are created by an administrator for an address a board audience, the company domains or a review link admits
  (the PreSignUp trigger checks those accounts too): `admin-create-user`, then `admin-set-user-password --permanent`
  so the account is confirmed, and `--client-metadata share_id=…` for a review link's reviewer (deployment.md). App users are not
  affected: they use the boards with their app session.
- VocCoreStack gains the `BoardSelfSignUp` output; deploy the stacks, then the frontend (`npm run deploy:all`).

## [7.08.00] - 2026-12-07

**Forms data quality**: a matrix question that rates several rows on one scale, hidden fields and earlier answers
recalled into a form's texts (`{{id}}`, `{{id|fallback}}`), link checks that say when a link leaves a hidden field
empty, a publish guard for a placeholder respondents would see as written, and a CSV that opens in Excel with its accents and one header row
([feedback-forms.md](docs/feedback-forms.md#matrix)). No new route or resource: the existing forms routes carry it.
Ported from the `voc-multiplayer` branch's 7.61.00 onto main's single-tenant API, without workspaces, as #568
was.

### Added

- **The matrix question** (`type: matrix`): 1 to 20 rows rated on 2 to 10 columns, one choice per row, each column
  with an optional whole-number score (-100 to 100) for the rows' averages; `shuffle_rows`, `display` (`auto`: a
  grid from 600 px wide with at most 7 columns, else stacked rows; `grid`; `stacked`), `required` (every row) or
  `min_rows` on an optional matrix, and logic on `submitted` / `skipped`. Its answer is `{rows: {row: column}}` (a
  column that is a list or an object is a `400` `answer_invalid` on the public submit), its
  row and column codes lock like option codes once the form is answered (`removes.rows`, `removes.columns`, and a
  `409` `answers_locked` naming them), and a reserved name (`__proto__`, `constructor`, `prototype`) is never a code
  ([Matrix](docs/feedback-forms.md#matrix)).
  - The widget draws each row as its own radio group, labelled by the row, each radio named "Row: Column", the arrow
    keys moving within a row; a grid on a wide form, stacked rows on a phone (no sideways scroll at 375 px), drawn in
    its shadow root like every other control, with "Answer every row" / "Answer at least N rows" in nine languages.
  - Results count each row per column with its average score (`rows`, `scored`, and `removed_rows` /
    `removed_columns` for codes the revision no longer has); the item's text has one `Headline — Row: Column` line
    per answered row.
  - The builder edits it (rows and columns with their codes and scores, a default four-point scale in the form's
    language, shuffle, display, every row or at least N), its Problems list checks it as the server does, and the AI
    draft knows it (its codes made like option codes).
- **Recall** in the welcome, headlines, subheaders (statements included) and endings: `{{id}}` shows a declared hidden
  field's value or an earlier score or single choice on the respondent's path, `{{id|fallback}}` a fallback when
  there is none, and a missing value leaves the text tidy ("How was {{event}}?" reads "How was?"; gaps side by side
  or split only by a separator are one: "Thanks {{name}}, {{company}}!" reads "Thanks!"; the iframe page's title is
  "Feedback Form" until the widget sets it). Never an open text,
  a contact, a multiple choice, a consent or a matrix answer, never in an option label, a button or an address, and
  always as text. One grammar in the server, the builder and the widget, pinned by `schemas/form-recall-cases.json`
  (the tidy rules are the widget's alone, and the builder's preview is the widget's own;
  [Recall](docs/feedback-forms.md#recall)). The builder's "Insert a value" menu lists what a text may recall and
  previews it with the value; the AI draft writes and re-points placeholders.
- **Link checks** (`link_health` in `GET /feedback-forms/{id}/results`): per hidden field how many of the view's
  responses carried it, overall and per channel (link, iframe, script; a response counts towards a field only when
  the revision it answered declared it), with a warning when it was never filled
  after 5 responses or missing from 80 % of at least 10 ("0 of 26 responses had `customer`: check your link"), shown
  on Results and on the Share tab with the `hf_<id>=` parameter and the channels it is missing from. The Share tab's
  link builder now takes a value for each hidden field (into the link, the iframe snippet and the script embed's
  `hidden`) and warns about a recalled hidden field the copied link leaves empty.
- **A Download button on Results** (its menu: the detailed CSV, or one with a row of ids), and the CSV's **familiar**
  layout (`layout=familiar`, the new default, which the web app's Download asks for): a UTF-8
  BOM, one header row (`Submission ID`, `Submitted On` in ISO 8601 UTC, `Locale`, `Tags`, the hidden fields, one
  column per question by its headline, a matrix one per row, a contact question one per field), choices joined with
  `;` and `Other: …` in the form's language, `ids=true` for a second row of ids, and the file named
  `<form-name>-responses-<yyyy-mm-dd>.csv`. Every cell, headers included, keeps the formula guard.

### Changed

- **A live form never shows a placeholder as written**: a `POST` or `PUT` that leaves a form live answers `409`
  `unresolved_placeholder` (`texts: [{where, placeholder}]`) while any text holds a `{{…}}` recall cannot fill there
  (a placeholder that names no hidden field, a later question or an answer never recalled; a welcome, an Other or a
  None row that is off is never shown, so it blocks nothing), the one rule: a draft saves with it, and the builder's
  recall problems block only Publish and Update live form. Turning a form Off always works; the builder lists the same
  problems, and Publish waits for them.
- **Results and exports show a headline's placeholders as `[id]`**, never a respondent's value: each question's
  `headline` in Results, the CSV's headers, and the text the processor reads.
- **`format=csv` answers the familiar layout by default**; 7.04.00's file is `layout=detailed`, unchanged (a matrix
  answer there is `Row: Column` pairs).

### Upgrade notes

- **Scripts that read the responses CSV**: `GET …/responses?format=csv` now answers the familiar layout (a BOM and
  other columns). A script that reads 7.04.00's layout passes `layout=detailed` to keep its file exactly as before.
- **A live form saved before 7.08.00 whose text happens to hold `{{…}}`** keeps serving (the widget now shows an
  unknown placeholder as nothing, or its fallback), but cannot be saved live or re-enabled until the text is fixed.
  Turning it Off always works.
- No new AWS resource, route, permission or flag; the API's resource count is unchanged.

## [7.07.01] - 2026-12-06

Developer feedback on 7.05.01 (Windows, mock mode): `npm run dev` starts on Windows again, and the README says which
Node.js runs what. (First proposed as 7.05.02 and 7.05.04; its dependency fixes shipped in 7.05.03 and its
feedback-catalogue fix in 7.07.00.)

### Changed

- **README → Quick Start and Running the Tests:** Node.js 26.13.0 or later runs everything; an older Node.js, 22.12 or
  later, runs `npm run dev` (the mock with sample data) only, with an `EBADENGINE` warning at install, and the tests,
  the checks and a deployment still need 26.13.0 or later. On Windows, start the mock with `npm run dev`.
- The `boto3` / `boto3-stubs` floors in `requirements-dev.txt` move from 1.44.9 to 1.44.13 (Dependabot #579, #578).

### Fixed

- **`npm run dev` on Windows** failed with `spawn EINVAL`: it started npm with no shell, which Node refuses there since
  its fix for CVE-2024-27980. Under `npm run` it now starts npm's own command-line script with the running Node and
  no shell, on every platform; started directly on Windows, it runs `npm.cmd` as one quoted command line (the
  backslashes that end a quoted argument doubled, so an argument `C:\a b\` keeps its closing quote) and refuses
  an argument holding a `cmd.exe` metacharacter or a line end. When the mock or Vite exits on its own, the other is
  now stopped with what it started on Windows too (`taskkill /T`; `kill()` ended only npm and left Vite running), and
  `npm run dev` ends with the first side's exit code: the side it stopped is neither reported nor counted (`taskkill /F`
  ends it with code 1, which used to print a false failure and replace a clean exit).
- **The local agent bridge on Windows** (`tools/kiro-acp-bridge`, docs/kiro-acp-browser-bridge.md) left the agent and
  its tools running when the browser disconnected: it signals the agent's process group, which Windows does not have
  (`process.kill(-pid)` throws there and was ignored). It now ends the tree with `taskkill /T /F` on Windows, only
  while the agent still runs (once it has exited, Windows may have given its pid to another process).

### Upgrade notes

- None for a deployment: no stack, route, permission or stored data changes. A local venv takes the new `boto3`
  floor with `pip install -r requirements-dev.txt` in `voc-datalake/`.

## [7.07.00] - 2026-12-06

Every Lambda moves to Python 3.15 and Node.js 26 (the current Node.js LTS line), with CI, the local toolchain and the
layer build image; that unblocks `aws-cdk-lib` 2.278.0, which closes the moderate `minimatch` alerts on the copy it
bundles. Also the open Dependabot updates #585 and #586.

### Changed

- **Lambda runtimes:** every Python function and layer runs `python3.15` (`Runtime.PYTHON_3_15`), the assistant stream,
  the plan-step worker and the CloudFront signing-keys custom resource run `nodejs26.x` (`Runtime.NODEJS_26_X`).
  Layers and Python bundles are built in `public.ecr.aws/sam/build-python3.15` (`scripts/build-layers.sh` and the CDK
  bundling); the shipped `.pyc` are `cpython-315`.
- **Toolchain and CI:** `.python-version` is 3.15 and every workflow takes it (`quality-gates`, `dependency-audit`,
  `mcp-backend-tests`, `no-event-logging-guard`), so the gates lint, type-check and test on the interpreter the
  Lambdas run (they used 3.12 before); ruff targets `py315` and pyright `3.15`. Node.js 26 everywhere: `engines`
  `>=26.13.0` (repo root and `tools/kiro-acp-bridge`), CI `node-version: '26'`, `@types/node` 26.6. README,
  CONTRIBUTING, docs/deployment.md and the steering files name the new lines.
- **`aws-cdk-lib` 2.275.0 → 2.278.0** (exact): 7.05.03 held it back because 2.276 and later know Python 3.15 and
  Node.js 26, so cdk-nag's `AwsSolutions-L1` (latest runtime) failed every function on the old lines.
- **Dependabot #586 and #585:** ESLint 10.16, typescript-eslint 8.74, Vitest 5.1.2, knip 6.49, lucide-react 1.84,
  Recharts 3.11.3, `@aws-sdk/client-lambda` 3.1179.0 (still exact) in the stream Lambda; `mutmut` 3.9.0
  (`scripts/mutmut_run.py`'s `--lines` hook now keys lines the way 3.9 reads them).
- `scripts/dependency-audit.mjs` resolves the layers for CPython 3.15 on `manylinux2014` or `manylinux_2_28`
  aarch64 (the `python3.15` runtime is Amazon Linux 2023, glibc 2.34; `lxml` ships its cp315 aarch64 wheel only as
  `manylinux_2_28`). The layer audit's runtime facts (`scripts/audit/layer_dists.py`) are re-measured on
  `public.ecr.aws/lambda/python:3.15` (boto3 1.43.127).

### Fixed

- **A JWT segment with characters outside base64url** (`a$b!`, `+`, `/`, a space or a line end) was decoded instead
  of refused: `shared/mcp_oauth_jwt_parts.py` left the alphabet to `urlsafe_b64decode`, which discards such
  characters, so only the padding the rest needed decided (Python 3.15 decodes `a$b!` where 3.14 refused it). The
  segment is now checked against the alphabet first, on every Python. The token's signature is still verified
  after, so no forged token got through.
- **The checks on Python 3.14 and later:** the generated feedback catalogue named a union field's type `Union`, not
  the committed dev mock's `str | None` (`shared/feedback_catalogue.py`; the same fix as #587).

### Security

- `aws-cdk-lib` 2.278.0 bundles `minimatch` 11.0.9: alerts #226 and #231 (GHSA-g3hv-75wg-m249,
  GHSA-c859-jr93-m5j4, moderate) close. One low advisory stays on that bundled copy (GHSA-3924-r96c-gp9w, fixed in
  11.0.10), which npm overrides cannot replace until CDK ships it; it only reads the repository's own asset-exclude
  globs at synth.

### Upgrade notes

- **Local machine:** install Node.js 26.13 or later and Python 3.15, then `npm ci` in each package directory and
  recreate `voc-datalake/.venv` with Python 3.15 (`python3.15 -m venv .venv`, then `pip install -r
  requirements-dev.txt` plus the four `lambda/layers/*/requirements.txt`). Pull the new build image:
  `docker pull public.ecr.aws/sam/build-python3.15`, and run `bash voc-datalake/scripts/build-layers.sh --force` once.
- **Deploying:** `cdk deploy` updates every function's runtime in place (no replacement; every resource name is
  unchanged) and publishes new layer versions built for 3.15. Deploy the stacks together (`npm run deploy:infra`)
  so no function runs on 3.15 with a layer built for 3.14. The CDK baseline's template hashes move for VocApiStack,
  VocCoreStack, VocIngestionStack and VocProcessingStack (the runtimes and the version bump).

## [7.05.03] - 2026-12-06

The open Dependabot updates (#576–#582, but for `aws-cdk-lib`) and every fixable npm audit finding, in one release.

### Changed

- npm, all six lockfiles (the Dependabot group of #576 plus `npm update` within each declared range, held to
  releases at least a week old like Dependabot's cooldown): the `aws-cdk` CLI 2.1147.0 → 2.1149.0 (still exact),
  `cdk-nag` 3.1.0, ESLint 10.15 (10.16 in the stream Lambda), typescript-eslint 8.73, Vitest 5.1.1, knip 6.48,
  Vite 8.4.0, TanStack Query 5.108, React Router 7.18.7, Recharts 3.11, Zustand 5.1, Tailwind CSS 4.3.5,
  lucide-react 1.83, i18next 26.7.2, `@ag-ui/core` 1.0.5, and the assistant stream's AWS SDK clients 3.1179
  (`@aws-sdk/client-lambda` stays pinned exactly at 3.1175.0). Versions named here are the ones the lockfiles
  install; `package.json` keeps its declared floors.
- `aws-cdk-lib` stays at 2.275.0 (#576 proposed 2.278.0): from 2.276 on, CDK knows the Python 3.15 and Node.js 26
  Lambda runtimes, so cdk-nag's `AwsSolutions-L1` (latest runtime) fails every function still on Python 3.14 /
  Node.js 24. The library moves with the runtime upgrade, in its own release.
- Python (#577, #578, #579): `aws-lambda-powertools` 3.40.0 → 3.41.0 (`requirements-dev.txt`, the ingestion-deps
  and processing-deps layers), `pydantic` 2.14.3 → 2.14.4 (both layers), `ruff` 0.17.5 → 0.17.6, and the `boto3` /
  `boto3-stubs` floors 1.43.126 → 1.44.9 (`requirements-dev.txt`).
- GitHub Actions (#580): `actions/dependency-review-action` 5.0.0 → 5.0.1.

### Security

- `cross-spawn` 7.0.6 → 7.1.1 in the CDK app, the frontend and the stream Lambda (GHSA-ghv9-86vm-4v8m, critical:
  command injection on Windows when spawning batch files; dev tooling only).
- `minimatch` 11.0.8 → 11.0.10 (GHSA-3924-r96c-gp9w, low), `fast-xml-parser` 5.12.0 → 5.12.1
  (GHSA-7cfw-w2rf-f3jc) and `glob` 14.0.5 → 14.0.7 (GHSA-qxr8-q827-836c, GHSA-c6wh-w8c3-cv3g) in the frontend.
- The frontend's i18n authoring tool (`i18next-parser`, `npm run i18n:extract`) no longer installs its own
  `i18next` 24 (GHSA-6jcc-5g8w-32mx) or `rimraf` 3 with `glob` 7: two new npm `overrides` in
  `voc-datalake/frontend/package.json` give it the app's `i18next` 26 and `broccoli-plugin` rimraf 6. The parser
  still extracts every namespace and plural form; `scripts/dependency-overrides.test.mjs` pins both overrides.
- Still open, not fixable here: `aws-cdk-lib` 2.275.0 bundles `minimatch` 10.2.6 (GHSA-g3hv-75wg-m249,
  GHSA-c859-jr93-m5j4, moderate), which npm overrides cannot replace; it only reads the repository's own
  asset-exclude globs at synth. It closes with the later `aws-cdk-lib` upgrade (2.278.0 bundles 11.0.9).

### Upgrade notes

- `npm ci` in each package directory, and in `voc-datalake/` a venv refresh: `pip install -r requirements-dev.txt -r
  lambda/layers/ingestion-deps/requirements.txt -r lambda/layers/processing-deps/requirements.txt`. The layers'
  new pins are built by the next `cdk deploy`.
- VocApiStack's and VocProcessingStack's template hashes in `lib/test-support/baseline.json` move (the version bump
  and the stream Lambda's lockfile); every resource name is unchanged, so nothing is replaced.

## [7.05.01] - 2026-11-27

Python dependency updates from Dependabot (#571, #565, #564), landed together with their release bump.

### Changed

- `aws-lambda-powertools` 3.39.0 → 3.40.0 (`requirements-dev.txt`, the ingestion-deps and processing-deps layers).
- `pydantic` 2.14.2 → 2.14.3 (the ingestion-deps and processing-deps layers).
- `ruff` 0.17.3 → 0.17.5, and the `boto3` / `boto3-stubs` floors 1.43.124 → 1.43.126 (`requirements-dev.txt`).

### Upgrade notes

- The two layers' new pins are built by the next `cdk deploy` (layers are bundled at synth). A local venv takes them
  with `pip install -r requirements-dev.txt -r lambda/layers/ingestion-deps/requirements.txt -r
  lambda/layers/processing-deps/requirements.txt` in `voc-datalake/` (pydantic is pinned only in the layers).

## [7.05.00] - 2026-11-25

**The Documents Library**: upload a market report, interview transcripts or a deck once, tag it, and mention it in
any chat with `#slug`; the assistant reads the file itself when it fits, or searches it and cites the passages
([documents-library.md](docs/documents-library.md), GitHub issue #566). Library items are never feedback. Ported from
the `voc-multiplayer` branch's 7.62.00 and its later Library fixes, without its workspaces: a deployment has one
library. No new API Gateway resource (the projects API's `/projects/{proxy+}`), no new stack, no fixed cost.

### Added

- **The Library page** (`/library`, **Library** in the menu): upload one or more files with progress (PDF, Word,
  Excel, PowerPoint, CSV, HTML, text, Markdown up to 25 MB; PNG, JPEG, GIF, WebP up to 3.75 MB; other types refused
  with a clear message), each with a title, a short name (`slug`), a source, a date, tags and an optional project;
  search, tag and project filters and a sort; a side-sheet preview with the extracted text page by page and a 5-minute
  download link; edit (a stale edit is refused), retry, and delete by an admin or the uploader. An item still
  extracting 16 minutes after it started reads **Stopped** and can be read again; one still waiting for its file 16
  minutes after it was added reads **Stopped** too, and is deleted and uploaded again (its upload link lasts 15).
- **Text extracted once** on the projects API's 15-minute assist twin: the standard library for text, Markdown, CSV,
  HTML and Office XML, `pypdf` for a PDF's text layer, Amazon Bedrock (the Documents model) for a scanned PDF, a legacy
  `.doc` / `.xls` and an image's description. Passages of about 1,800 characters, embedded with Titan Text Embeddings
  V2 and ranked by cosine in the Lambda (no vector database).
- **`#slug` in the assistant, on every page** (at most 3 a message; on a project page after the project's documents,
  as a **Library** group): a file Converse reads natively, up to 4.5 MB, is attached to that message; otherwise its
  best 8 passages (12,000 characters at most) go in a `<library>` data block with `[#slug p.N]` markers. The answer
  shows **Library documents used**: chips that open the Library at the page cited. A large item says so in the
  composer. The assistant can search the library again later with its `library_search` tool.
- **`search_library`** on `/mcp/global`: passages for a query, in up to 3 named items or the best-matching ones,
  read as the token's minter; never a file ([mcp.md](docs/mcp.md)).
- Routes on `/projects/library…` (the list, `suggest`, create with a 15-minute presigned PUT bound to the file's
  length, type and `If-None-Match: *`, `uploaded`, `retry`, one item, its `text`, edit, delete, `context`).
- A reusable side sheet (`components/SideSheet`, `ModalShell` `placement="end"`), which the Library's upload and
  preview use. A dialog no longer inherits the text alignment of the wrapper it is rendered in.

### Changed

- **The MCP `tools/list` budget goes from 4,000 to 10,000 estimated tokens** (owner decision;
  `test_mcp_global_tools_budget.py`), the budget `voc-multiplayer` took in its 6.10.00. The list is about 4,200 today;
  ChatGPT connectors are reported to refuse servers past about 5,000, so descriptions stay short.
- The projects API's role gains the raw bucket's `library/*` (read, write, every version's delete) in its existing
  object statement and `bedrock:InvokeModel` on the in-Region Titan Text Embeddings V2 model, beside the avatar model.

### Upgrade notes

- **New dependency**: `pypdf==7.1.1` (BSD-3-Clause, pinned exactly) in `lambda/layers/signing-deps`, the projects
  API's layer ([dependencies.md](docs/dependencies.md)). The Cognito message trigger builds its own copy of that
  layer and now carries pypdf too, unused. Install it in the local venv
  (`.venv/bin/pip install -r lambda/layers/signing-deps/requirements.txt`).
- **Bedrock**: the projects API now calls Titan Text Embeddings V2 (`amazon.titan-embed-text-v2:0`, in-Region; the
  memory already uses it): enable model access in the deployment's Region if it is not yet.
- Deploy as usual (`cdk deploy --all`); no data migration. Pay per use only: a natively attached 50-page PDF is
  about 50,000 to 75,000 input tokens each time it is attached; a scanned PDF's reading costs about 1 to 3 cents per
  10 pages.
- Not in this release: Library items as evidence for PR/FAQ, PRD and research generation (mention them in the
  assistant meanwhile), and an erasure by email listing the library items that hold the address.

## [7.04.00] - 2026-11-18

Feedback Forms become a form builder. A form is now a flow of questions (schema version 2): a welcome screen, 1 to 30 questions of ten types, logic that jumps forward to a later question or to one of up to five endings, hidden fields the link or the app fills in, and its texts in any of the app's nine languages. It has a test link whose responses never count, per-question results with a drop-off funnel, twelve templates, and an AI that drafts a form from a description, in the builder and from the assistant. A form saved before keeps working: it is migrated when it is read and written back as version 2 on its next save. The release also carries a customer pilot's fix: a form without a rating shows its Question. Before release the builder went through a UX audit (28 findings, all in): the widget draws itself apart from the page it lands on, so the builder's preview, the template picker's preview and a script embed on a dark site show exactly what respondents get; the in-pane preview is an honest phone and a pop-out window shows the draft at real sizes; a form's colours are a Style panel beside the preview, with presets, a dark palette and Auto mode, fonts, sizes and a live contrast table, and unreadable text is refused at publish in the editor and on the server; the assistant button keeps clear of the preview; the phone's Next bar sticks; nothing overflows at 390 px; and the Share tab's script embed works as pasted, from a static file of the app's own CloudFront.

### Added

- **Schema version 2** (`lambda/shared/forms_v2.py`, the one definition; [docs/feedback-forms.md](docs/feedback-forms.md)):
  - `language` (the primary) and `languages`; every text is an I18nText `{"<locale>": "…"}`, the primary's required, the others falling back to it;
  - `welcome`, `questions` (1–30), `hidden_fields` (at most 20; none is `__proto__`, `constructor` or `prototype`, the names the widget never fills: a `400` "‹id› is a reserved name; choose another", the builder's id check and the assistant's draft schema refusing them too, and an AI draft renaming one, `constructor_field`), `endings` (1–5), `settings.test`;
  - the question types `open_text` (short or long, text / email / number / phone / url for a short one, a long one always `text`, the box the widget draws; max characters), `single_select` and `multi_select` (1–50 options with stable codes, Other, an exclusive None of these, shuffle, list / dropdown / chips, min and max), `rating` (stars, numbers or faces, 3–10), `nps`, `csat`, `ces`, `statement` (an optional https button), `consent` and `contact_info` (name, email, phone, company);
  - **logic**: per question, rules `{when: {op, value?}, then: {jump_to}}`, the first that matches wins; the ops are checked per type (an open text's `equals` lower-cases both sides, as the widget's `toLowerCase` does; a consent compares no value, so "is accepted" is `submitted` and "is not accepted" `skipped`, which the follow-up templates and the Logic section write, a required consent offering only the first, and a consent rule written earlier as `equals true` / `false` reads and saves as those), a jump only goes forward (no loops) and its target must exist; the ops each type takes are one list, `schemas/form-logic-ops.json`, pinned to the server's `OPS_BY_TYPE` (`test_form_logic_ops_lockstep.py`), which the builder's problems hold (another op is an error that blocks Save), its op choices and every template's rules are tested against, and the dev mock refuses by;
  - **revisions**: a save that changes the definition is a new `revision`; the replaced one is kept as a snapshot (`FORMREV#…`), so a respondent who opened the form before an edit is checked against what they saw; a question id is never reused (`400 question_id_reused` with its `question_id`; the form API answers the retired ids, `retired_ids`, so the builder never offers one for a new question, a copy or an NPS follow-up, and words the refusal with the id); a save names the revision it read (`expected_revision`) and a stale one is a `409 revision_conflict` with who saved it and when; every save also counts one on the row (`write_count`) and is conditional on the count it read, and a save that names it (`expected_write_count`, as the builder's Save, Publish, Turn off and Save mine do) is the same `409` once any other save came in between, so an editor opened before the form was turned Off (or renamed, or restyled) cannot turn it back on; the other fields (name, enabled, theme, routing, links, labels, test settings) still change in place without a revision (a recorded TENETS.md D1 gap);
  - **the lock of an answered form**: once a form `has_responses`, a save that drops a question id, or an option code from a question it keeps (a rename is a drop plus an add), must name each one in `removes` (`{questions, options: {question_id: [codes]}}`), or it is a `409 answers_locked` naming them and nothing is written; a save that keeps a question with another type or range (a CSAT or a 5-star rating made an NPS, a rating's points changed) is that `409` too, with `changed`, whatever `removes` names, since its answers would be read on the new scale. A named removal is kept as the builder keeps it (the id retires, the answers stay in Results as removed), and the builder sends `removes` itself, and locks the type select and a rating's points ("Answers are stored for this type…", only a way back to the stored type offered). A form answered only before this release (no submit marked it) is read for a stored real response when a save changes its definition (every one, whoever saves, failing closed) and marked;
  - each option may carry its own category routing (never published): the first answered option that maps one files the response; otherwise the form's routing applies.
- **The public form** (`lambda/api/static/feedback-widget.js`, still one dependency-free file): one question per screen with the welcome card, every type, logic, several endings, labelled Back and Next, a sticky bar on phones and progress over the longest path left; hidden fields from the link (`hf_<id>=`) or the SDK (`setHiddenFields`); the respondent's language from `lang=` or the SDK, then the browser, then the form's, with the widget's own words in nine languages and the page's `lang` and title following the form; keys handled only inside the form, never on the host page; a refused answer explained in the respondent's language, back at its question. `init` returns a handle (`setHiddenFields`, and for the editor's preview `update`, `goTo`, `restart`, `setLanguage`, `destroy`).
- **Responses v2** (`lambda/shared/forms_v2_responses.py`): `{answers, hidden?, form_revision?, language?, ending_id?, session?, channel?, test?, page_url?, …}`, checked answer by answer against the revision answered (type, required, range, codes, characters, min and max, the logic path; unknown keys refused) with a refusal `code` and the `question_id` to go back to (`answer_invalid`, `answer_required`, `selection_count`, `hidden_unknown`, …; `form_changed` is a 409, `form_off` a 400). The item's text is the open answers under their headlines; the structured answers, hidden values, path, revision and language go into its metadata (`form_answers`, `form_hidden`, `form_path`, `form_revision`, `form_language`); a hidden value whose id is a dimension's key and whose value is one of its values fills that dimension ([docs/dimensions.md](docs/dimensions.md)).
- **Test mode**: `POST /feedback-forms/{id}/test-link` (the `admins` group) issues or rotates a test token, the only answer that carries it; the test link (`…/iframe?test=<token>`) works while the form is Off and shows a TEST strip; `record: tag` keeps its responses apart from the form, in their own partition (`FEEDBACK_FORM_TEST`), as `is_test` (never queued, so never processed, counted, in NPS or on a dashboard), `drop` checks them and keeps nothing; `GET …/config?test=` answers `test: {valid, record}`; `DELETE /feedback-forms/{id}/responses?test=true` deletes the test responses, recorded first (an `AUDIT#delete` row: kind `feedback_form_test_responses`, the form id, the caller, `count`, the time; a row that cannot be written deletes nothing): an admin or the form's creator (its `created_by`, recorded from this release, acting as themselves; a form created before has none, so only an admin), anyone else `403 test_responses_admin_or_creator`; `GET /feedback-forms/{id}` says whether the caller may (`can_delete_test_responses`), and the Test tab offers "Delete all" to those people only and tells the others who can. The Test tab's **Make the test link** and **Reset test link** send the saved `link_enabled` and `record` back as they are (only Save changes them), Make never rotates a token in use and is not offered while the token is read, and a failed make, reset or delete says so (`role="alert"`, the delete's dialog left open). A tagged test response keeps its contact answer's email (lower-cased) and name, so `voc-retention` reaches it: an erasure by email or by name, a whole-source erasure of `feedback_form` and that source's retention period delete test responses too, each with a tombstone first ([docs/source-policies.md](docs/source-policies.md)). They are kept unredacted (a recorded TENETS.md D5 gap).
- **Results** (`lambda/shared/forms_v2_results.py`): `GET /feedback-forms/{id}/results` per question of the current revision (shown, answered, skipped, not shown; option counts with the latest Other texts, histograms, NPS, CSAT and CES scores, the latest open answers), the endings and hidden fields, answers to removed questions and options, and a **drop-off funnel** `{opened, left: {question_id: n}, completed}`: the widget sends one `opened` beacon per page load (`{event: {kind: 'opened', session, revision?}}`), and a respondent who leaves without submitting sends a `left` beacon (`{event: {kind: 'left', question_id, session}}`; again only once they come back and reach further, never per tab switch), both by `sendBeacon` on their own public route, `POST /feedback-forms/{id}/events`, never an answer. The config read never writes. The funnel's record is one counter row per form per day (`opened`, `left:{question_id}`), kept without expiry (TENETS.md D2) and going with the form's delete (the test link's with its test responses'); a visit's own row, which moves its `left` to the furthest question and takes it back when the visit submits, expires after 7 days. `GET …/responses` pages the responses (filters: dates, language, ending, `hidden.<id>`; `include_test=false|true|only`) and `format=csv` exports them (labels and ids as two header rows, no spreadsheet formulas). Both are open to every signed-in user under the caller's category access AND source access, as the stats and every feedback read are: where a deployment marks `feedback_form` restricted, a caller without a grant for it gets empty Results, Responses and CSV, test responses included (judged as the form files its responses). Each response is scored against its own revision's question (the form's snapshots): an answer to another type or range counts as the question's `earlier_version`, which its card states, and a version 1 response always counts as `q_rating` and `q_text`, even once they are removed or changed. `test_responses` counts the admitted test responses whether or not they are included ("3 test responses are hidden"), and under a language, ending or hidden-value filter Results answer `funnel: null` (the counters know none of them; the page shows neither the funnel nor Completion, and Reach says why). The form list's card shows a headline figure (NPS, CSAT % or the average), read on the current question.
- **AI drafts** (`lambda/shared/forms_v2_draft.py`): `POST /feedback-forms/draft` `{description, language, channel, base_form?, instruction?}` starts an assist job run by the settings API's assist worker (the deployment's model on the `utility` surface, metered like every AI feature). Both draft routes are served by the settings API (`lambda/shared/forms_v2_draft_routes.py`), not the forms Lambda. The browser reads `GET /feedback-forms/draft/{job_id}` when the worker's `job` notice arrives, polling as the fallback (1.5 s without push, 10 s with it, 3 minutes at most). The person's text travels as data; the server makes the ids and codes itself and drops every address that is not https; the answer must pass the same validator (one repair with its errors, then `invalid_draft`); `no_model` when the deployment has none. Any signed-in user may draft (the owner's decision), 20 drafts per person per hour (`429 rate_limited` with `retry_after`); not gated by the way of working. It never saves. While a draft is generating, "Describe your form" and "Improve with AI" show **Stop**: once confirmed, the browser stops polling and drops the answer, so nothing opens or is applied; the job itself runs to its end on the server (`shared/assist_jobs.py` has no cancel) and still counts toward the hour.
- **The builder** (`frontend/src/pages/FeedbackForms`): a picker with "Describe your form" and twelve templates grouped by goal (Loyalty: NPS, CSAT after support, CES; Drop-offs: cancellation, switching back to the old UI, checkout or signup abandonment; Product: product-market fit, feature request, feature satisfaction, bug report; Onboarding: segmentation; Blank), their copy in nine languages; a builder page at `/feedback-forms/<id>/<tab>` with Questions, Flow, Languages, Hidden fields, Test, Share, Results and Settings; the choice editor (paste options, routing per option), the logic editor with its problems, the hidden fields with their snippets, translations side by side, Save, Publish, Update live form and Turn off, the stale-save banner (Compare, Reload, Save mine), and a live preview that runs the real widget in the page, never sending anything. "Improve with AI" redrafts the open form from an instruction and shows the changes to apply; an AI draft opens unsaved with its notes and the addresses to confirm. Option codes and question ids lock once the form has a real response.
- **The widget draws in its own shadow root** (`lambda/api/static/feedback-widget.js`): an open shadow root of its container (`container.shadowRoot`) with its own reset (an adopted stylesheet, else a `<style>`) and one inner root, `.voc-root`; every colour and inherited text property is also inline, so a browser without Shadow DOM, a container that cannot host one (a `<form>`: the light DOM then) or a page whose CSP blocks the stylesheet still gets the theme's form, and the container's own styles and classes are left alone. Checkboxes and radios are drawn by the widget (a 20 px box in the option-edge colour, the primary fill and an on-primary tick; the real inputs kept, hidden, for the keyboard and screen readers), the placeholder is blended to 4.5:1, and keys and pointer handling sit on the shadow root (`composedPath`). No host CSS reaches the builder's preview or a script embed (a dark site's `h2 { color: #fff }` left the heading white on white). The iframe page keeps no reset of its own; the widget sets `<html>`'s background and `color-scheme` there. The phone's Next bar is the sticky element itself (`.voc-nav-bar`), so it sticks: at 375 × 667 Next is in view.
- **The preview**: in the Questions tab a 390 px logical phone scaled to the pane and as tall as the window leaves ("Phone · 390 × 610 · 90 %"), with Language · Restart · Start here · Style · Open in window ▾, following every card (the welcome screen and the endings too: `goTo('welcome')`, `goTo('end:<id>')`), with a seeded Shuffle ("Shuffled for each respondent") and, from lg, Hide preview / Show preview remembered in the browser. **The preview window** (`frontend/form-preview.html`, the build's second page, `preview/window/`): the same widget file in preview mode at Phone 390 × 844, Rotate, Tablet 768 × 1024, Desktop 1280 × 800 or "Embedded, 480 px tall", with Restart and Language, no app CSS and no app chrome, never submitting; it follows the unsaved draft, the selected card, the language and the palette over `BroadcastChannel('voc-form-preview:<session>')` (same origin by construction), its session kept per form in `sessionStorage` so a builder reload keeps talking to it, and it says `alive` and `closed` on the channel, so the in-pane preview collapses while it is open (a window gone silent counts as closed). The list card's ⋯ › Preview opens it on the saved form, and on a phone the builder's Preview opens it in a new tab. No CloudFront or CSP change: a top-level window on the app's own origin.
- **Style** (`pages/FeedbackForms/theme/`): from the preview toolbar (the editor column from xl, a dialog with the phone below xl) and Settings › **Appearance**, now the second card with its own preview: presets VoC light, VoC dark, High contrast and **Your brand**; Mode Light | Dark | Auto (and which palette is being edited, which the preview then shows, "Showing: Dark"); primary, background and text, each a swatch with a 3:1 edge and a hex field that says why it refuses; the derived option edge; corners 0 / 4 / 8 / 16 px and a 0–24 px slider; font (System, Same as your page, Serif, Rounded, Monospace: system stacks only); size Default | Large (18 px); and a **live contrast table** for text (4.5:1), primary (3:1), button label (4.5:1) and option edge (3:1), each with an icon, its ratio and "AA" / "Below AA", with one-click suggestions that move the colour in OKLCH lightness only (`#f5c518` → `#b39018`, `#9ca3af` → `#6f7681`).
- **The theme's new fields** (all optional with defaults, read-time migration; `lambda/shared/form_theme.py`, `model/formsV2.ts`): `mode` (`light` | `dark` | `auto`, default `light`), `dark` (`{primary_color, background_color, text_color}`, default VoC dark `#bd8fff` / `#19161d` / `#f2f1f4`), `font` (`system` | `inherit` | `serif` | `rounded` | `mono`, default `system`) and `text_size` (`default` | `large`); the top-level colours are the light palette. A stored theme is answered with the defaults filled in (`with_defaults`) and written back whole on its next save. The widget draws the stored corners, `0px` to `99px`, follows `prefers-color-scheme` live in Auto, sets `color-scheme`, takes `inherit` for a script embed only, and the preview can force a palette (`preview.scheme`, `setScheme`).
- **One set of contrast rules, three places**: the editor (`theme/contrast.ts`, `validateForm.ts`: text under 3:1 is an error that blocks Publish and a live form's colour change but never Save; 3–4.5:1 and the other pairs are warnings), the server (`shared/forms_v2.py` `validate_publishable` on `shared/form_theme.py`'s helpers, for every palette the form can show: a write that turns a form live, or changes a live form's theme, with text under 3:1 is `400 theme_unreadable` with the palettes and ratios; any other write to a live form already on such a theme is saved and answers `warnings: ['theme_unreadable']`, which the builder's Style panel and save status say: "This form's text is hard to read. Fix its colours") and the widget (`safeContrast`: text under 3:1 is drawn white or `#19161d`; the option edge raised from 55 % until 3:1; a primary under 3:1 gets its ring and selected edges in the text colour). An old form's `#rrggbbaa` colour is judged as the widget draws it, its alpha dropped, in all three (one vector, `#19161d80` on `#ffffff00` at 17.89:1, pinned in the three suites).
- **The form brand**: `form_theme` on the existing `/settings/brand` row (`SETTINGS#brand`; no new route): `GET` answers it (`null` when none), a `PUT` of only `form_theme` sets just that (`null` removes it, checked as a form's theme is), and a brand `PUT` keeps it (one UpdateItem either way). The `admins` group saves it ("Save as brand…", off with the reason for anyone else), as every brand save; new forms from a template, Blank, Describe or the assistant's draft start on it.
- **The widget as a static file**: `/widget/feedback-widget.js` on the SPA distribution, so the Share tab's **script embed works as pasted** (the container, `<script src="<app origin>/widget/feedback-widget.js">` and `VoCFeedbackForm.init({…})`, hidden-field placeholders as strings, the test token in Test mode, and the form's language as a comment, so each visitor gets their browser's language when the form offers it; the in-app SDK snippet likewise). `frontend/widgetAssetPlugin.ts` builds it from the one source into `dist/widget/` (a release banner on its first line; the dev server serves it too), and it ships with the frontend by either deploy path (the API stack's BucketDeployment of `frontend/dist`, or `frontend/scripts/deploy.sh`). The iframe snippet carries a resizer: framed on its own page, the widget posts `{type: 'voc-form-height', height}` to its parent, which the snippet takes only from that frame and the API's origin (a plain 480 px frame without script).
- **Publishing with a language half translated asks first**: "English respondents will see 5 texts in Polski." with Publish anyway / Update anyway and Translate per language; the Share tab's Publish asks the same.
- **Where a response was answered**: the widget sends `channel` (`link`: its own page opened as it is; `iframe`: that page framed; `script`: a script embed; not the AI draft request's `channel`, `link` / `embed` / `in_app`, which says where a new form is meant to run), optional and one of the three in the API's request model (`schemas/public-body-models.json`, `lib/stacks/api-request-models.ts`: a model change, no new resource) and in `forms_v2_responses.check_envelope`; it is kept with the response (`metadata.form_channel`) and read back by the list stats, so a submit writes nothing more. The list stats (`?include=stats` and `…/stats`) carry `last_response_at`, the latest counted response's `source_created_at`, and `channels: {link?, iframe?, script?}`, each channel's latest response. Test responses never count.
- **The builder, after the UX audit**: the forms list's cards (one link per card, `link-quiet`, a three-zone layout, the headline figure as a number, "Last response: 2 hr. ago" and the ways it was answered in the last 30 days, a Live / Off label that keeps its width, skeleton cards while loading, a template-led empty state, a dismissible info banner, and from seven forms a search, a state filter and a sort); turning a Live form with responses Off asks first; the Questions tab scrolls once (from lg a full-height page whose panes each scroll) and every builder menu opens fixed in a portal (`utils/fixedMenu.ts`) and closes on a scroll only when the scroll moved its trigger (`hooks/useCloseOnViewportChange.ts`, also the assistant's More actions: a press that first scrolls "Add question" into view, whose scroll event comes after it, leaves the type menu open), the type menu with type-ahead; question cards 8 px apart with an insertion line and a 24 px "+" on hover or focus, Add question below in each card's ⋯, the selected card's secondary text in `text-text`, a working two-line clamp, and the welcome screen as a real card with its On / Off badge; Flow notes a rule as having no effect only when everyone it catches would go to the same place without it (the question's Otherwise target when it has one, `paths.noMatchTarget`); on a phone the save bar renders only when a button shows, at the end of the tab body, so it sticks, and the tab row shows that it scrolls (an end fade and scroll buttons, `IconTabs` `scrollLabels` on `components/TabStrip/`); no sideways overflow at 390 px (the picker, a template's preview, Results › Responses, now a card per response below md); template cards with three chips in one row then "+N"; `CollapsibleSection` `size="sm"` for Logic and Advanced; the translation notice as one line under the Question field; options keep one width with the jump marker's column reserved, and the Routing view stacks on a column narrower than 40 rem; one language control in the picker ("Create in"; Describe says "in English · change"), Runs `aria-disabled` while drafting, and the drafter asked for a short title; the Test tab's recent responses with their day and Open beside Copy and QR; "‹ Feedback Forms" above a builder that could not load; a new form's Save says why it is off on Share, Test, Results and Hidden fields; Languages' Add language as a menu button; Hidden fields' "Values for" Live | Test on its own line; a category no longer configured as a `badge-warn`; the Settings anchor list says which card is in view (`aria-current`); and Results' "Completion 48 % · largest drop at Q2", the funnel marking a drop only between steps every path passes (`results/funnelSteps.ts`).
- **The assistant's `draft_feedback_form`** (the `forms` pack): a whole version 2 form on an approval card the person edits (its name, a question left out, the suggested addresses checked) before Approve creates it Off, or "Open in builder". Its draft schema refuses a reserved hidden field id before the card is shown. Card-only, never a plan step.
- **Every form delete is recorded**: `DELETE /feedback-forms/{id}` first writes `AUDIT#delete` / `feedback_form#{id}` in `voc-aggregates` (`lambda/shared/delete_audit.py` `record_delete_once`, new on this branch: kind `feedback_form`, the form id, the caller, the time and `test_responses_deleted`, the test responses removed with the form; never its content), one row however often a failed delete is retried; a row that cannot be written deletes nothing; an id with no form records nothing.
- `GET /feedback-forms/{id}`: one form with `response_count`; the record says `has_responses` (marked once, by the first real response) and `migrated_from: 1` while it is still stored as version 1.
- An API error's body may carry a machine-readable `code` beside `success` and `error`, and further fields beside it (a refused answer's `question_id`, a rate limit's `retry_after`): `ApiError(message, code=…, details=…)` in `lambda/shared/exceptions.py`.

### Changed

- **Version 1 forms** are served migrated: their rating becomes a `rating` question headed by the Question, the text step an `open_text` question headed by the follow-up question when the rating is on and by the Question when it is off, `collect_name` / `collect_email` a `contact_info` question, `success_message` the first ending; a form without a language gets the deployment's (`-c primaryLanguage`), which the builder asks its author to confirm. The first save writes it back as version 2, keeping the version 1 fields in revision 1's snapshot. A version 1 widget's body (`text`, `rating`, …) is still accepted.
- `PUT /feedback-forms/{id}` on a form that does not exist answers 404 and creates nothing; it used to create a nameless row.
- The editor (FormEditor, its panels, the template wizard and the submissions dialog) is replaced by the builder; the list's cards link into it.
- **The assistant's `update_feedback_form`** takes only what every form takes: `enabled`, `name`, `dimension_defaults`, `tags`, and `title` / `description` (the welcome screen), `success_message` (the first ending) and `submit_button_text` (the last question's button) in the primary language. `question`, `placeholder`, the rating and `collect_*` fields, which a version 2 form refuses, are gone from it; questions and logic change in the builder. `list_feedback_forms` reads each form's language, revision, questions (id, type, headline, option codes, rules), endings, hidden field ids and test link state.
- The API Gateway model of `POST …/submit` (`FeedbackFormSubmission`) no longer requires `text`: it bounds the version 2 body, and the submit takes responses only (a beacon there is `400 submission_invalid`); its nullable `language` and `channel` are `type: [string, null]` with an anchored `pattern`, never an `enum` holding `null`, which CloudFormation refuses anywhere in a template ("'null' values are not allowed in templates"), and a spec refuses any null in the models (`api-request-validation.test.ts`; `test_public_body_models_parity.py` judges the same bodies alike). The beacons' route has its own strict model, `FeedbackFormEvent` (`schemas/public-body-models.json` regenerated).
- The processor drops a message marked `is_test` before validation (`TestResponseDropped`) and the aggregator skips one, so a test response that reached the queue anyway is never counted.
- **The assistant button keeps clear** (`components/StickyActionBar/actionBarRegistry.ts`, `assistant/bubble/`): the action-bar registry becomes keep-clear zones, `lift` (the save bars, as before) and `beside` (the builder's and the picker's preview), so the launcher stands beside the preview instead of on its Next (never overlapping at 1280 × 800, 1440 × 900 or 1920 × 1080); a spot the person dragged it to stays theirs unless it covers a zone. Below md the builder hides the launcher and its ⋯ menu has **Ask the assistant** (`assistant/bubble/launcherYield.ts`; the page then keeps no bottom reserve for it).
- The switch's Off track has a 3:1 `--control-border` edge, app-wide (it was 1.27:1 on light), and `components/Switch` keeps a flipping label's width. The StickyActionBar's `bar` is an opaque `bg-card`, never `backdrop-blur`: a backdrop filter trapped a confirmation opened from a phone save bar inside the bar. The assistant's "More actions" menu places itself with the shared `utils/fixedMenu.ts` (and `hooks/useCloseOnViewportChange.ts`), as the builder's menus do.
- **The signing layer goes only to the functions that sign** (`SIGNING_LAYER_FUNCTION_IDS`, `lib/utils/dependency-layers.ts`): the projects API and its assist worker (and the MCP endpoint, which verifies; the Cognito custom-message trigger keeps its own copy in VocCoreStack, `UserMessagesSigningDepsLayer`). The persona generator, the persona importer and the document generator drop it (16.8 MB unzipped each): they write avatars and prototype HTML to S3 and never build a CDN URL (the projects API signs them per request), and none of them has a CDN or signing variable. They had it because `py_layers` judged each function with the lazy imports of the functions analysed before it: `scripts/audit/py_graph.py` kept a live function's `from shared.cloudfront_signing import sign_url` in the parse cache every bundle shares, so a later bundle that loaded `shared/avatar.py` or `shared/prototypes.py` followed it as if it ran at import time, and the result depended on the order the synth listed the stacks (`missing-distribution cryptography` for the agent runtime's nodes and persona panel on CI only). A lazy import now belongs to the run that reached it (`scripts/audit/test_py_graph.py`).
- The synth-time frontend freshness check (`lib/utils/assert-frontend-build.ts`) counts the widget source, `form-preview.html` and the widget plugin as frontend inputs.
- The design system records `link-quiet`, the switch's Off edge, keep-clear zones, the opaque save bar, the portalled builder menus and `IconTabs` `scrollLabels` ([docs/kiro-design-system.md](docs/kiro-design-system.md)); [docs/feedback-forms.md](docs/feedback-forms.md) the list, the builder, the script embed and its asset, isolation, the preview and its window, the theme fields, the contrast rules and the brand.

### Removed

- The version 1 editor: `FormEditor.tsx`, `FormEditorPanels.tsx`, `TemplateWizard.tsx`, `SubmissionsModal.tsx` and their specs; the SPA's `api.createFeedbackForm` and `api.getFeedbackFormSubmissions` (the builder creates through the v2 client; `GET …/submissions` stays for the assistant's `get_feedback_form_submissions`) with their parser; `FormStatsFigures`' `panel` variant (its one user was the submissions dialog).

### Fixed

- **A form without a rating shows its Question** (found in a customer pilot): the widget showed "Tell us more" instead. A form with a rating gets an optional follow-up question for the text step (the `open_text` question's headline).
- **The widget speaks the form's language**: its own words (Start, Next, the errors, Thank you) follow the form, in the app's nine locales, instead of the visitor's browser.
- The onboarding signal `feedback_form_configured` counts only form rows (`FORM#…`), so the partition's new rows (an AI draft's hourly counter, a snapshot) never read as a configured form.

### Security

- One new unauthenticated route, `POST /feedback-forms/{id}/events`, the widget's funnel beacons, public like `submit` (the widget runs on customers' sites) with the same form checks (a disabled form takes none without its valid test token), its own throttle (sized for page views, like the widget's reads; docs/feedback-forms.md) and its own strict model, so a beacon never spends the submit route's limit, which stays for real responses. It writes counters only: never an answer, a hidden value, an address or a user agent. The other three public routes (`config`, `iframe`, `submit`) are unchanged in auth and throttling; the test token rides the existing submit, and the public config read never writes. New routes on the Feedback Form API, all Cognito-authorized: `GET` on `/feedback-forms/{form_id}` (one form) and one `{proxy+}` under it for `GET`/`POST`/`DELETE` only (results, responses, CSV, test responses, test link). On the settings API, Cognito-authorized: a static `/feedback-forms/draft` resource (`POST`, the draft's start) with `{job_id}` under it (`GET`, its read). Issuing a test link needs the `admins` group, and deleting test responses an admin or the form's creator; the other form routes stay open to every signed-in user, as before.
- The Feedback Form API's role, which serves the public routes, gains no AI access: no `lambda:InvokeFunction`, no jobs-table action and no model grant (pinned in `lib/stacks/api-stack-feedback-forms-v2.test.ts`). The AI draft runs entirely on the settings API, whose role already owns the assist job rows, its assist worker and the Bedrock grant: no grant changes there. The forms role's key-scoped `DeleteItem` now covers the `FEEDBACK_FORM` partition (a form, its snapshots and funnel counters) and the test responses' own partition, `FEEDBACK_FORM_TEST`. It is now an audit writer in `voc-aggregates` for one partition only, `AUDIT#delete` (`lib/utils/audit-row-guard.ts`, as the settings API): it may put a form delete's or a test-responses delete's row and no other audit row, and, like every role, can change or remove none. Its environment adds `PRIMARY_LANGUAGE`.
- `voc-retention` gains `DeleteItem` on `voc-aggregates`, key-scoped to the test responses' own partition, `FEEDBACK_FORM_TEST` (for an erasure or a retention period); it cannot delete a form, a revision, a funnel counter or any other row there (pinned in `processing-stack-retention.test.ts` and `customer-data-deletes.test.ts`).
- **One new public path on the app's CloudFront**, `/widget/*` (`lib/stacks/core-cdn.ts`): the widget file customers' pages load for the script embed, public by design like the login page (anyone may fetch it anonymously; a key group or auth would lock out the respondents it exists for). It reads the SPA bucket through the default behavior's own origin, so it serves nothing the login page could not, and the raw-data bucket stays signed-only (`lib/stacks/core-stack.test.ts` allows exactly this one unsigned path; `core-cdn-widget.test.ts` pins its headers). GET and HEAD only, HTTPS, with its own `WidgetHeadersPolicy`: CORS GET/HEAD from any origin without credentials (so `<script crossorigin>`, and an `integrity` a customer adds, work from any site), `Cross-Origin-Resource-Policy: cross-origin`, `Cache-Control: public, max-age=300`, and the SPA's own security headers (`nosniff` makes a mistyped address, answered with index.html by the distribution's 404 rule, fail as an error, never run as script). The address is stable and unversioned on purpose (both deploy paths prune the bucket, so a hashed name would break pasted snippets), and it has no SRI, since the app uses none and a file replaced each release cannot carry a fixed hash (docs/feedback-forms.md says how a site that needs SRI can host its own copy). The SPA's own headers are unchanged.
- The CSV export quotes off any cell that would start a spreadsheet formula (`=`, `+`, `-`, `@`, tab, carriage return). A test token is compared in constant time and never served by a read of the form. An AI draft's addresses that are not https are dropped, and the draft is never saved without the person's own save.

### Upgrade notes

- Deploy `VocCoreStack` and `VocApiStack` (`npm run deploy:infra`), then the frontend: the Share tab's script embed names `/widget/feedback-widget.js`, which VocCoreStack's new `/widget/*` behavior serves (a deployment adds a response headers policy and a cache behavior to the SPA distribution), and the new widget sends `channel`, which only this release's API model accepts. Rebuild `frontend/dist` first: a widget edit makes an old build stale for `cdk synth`. No table, index or data migration: a version 1 form is migrated when it is read and written as version 2 when someone saves it; its responses keep counting under the migrated questions. VocApiStack gains 16 API Gateway resources (the performance-tier synth goes from 395 to 411; the 425 gate is unchanged). Deploy `VocProcessingStack` too (the retention worker's new grant).
- **Embeds keep working.** Forms embedded or linked before 7.04.00 get the new widget at once: the API serves the iframe page, which inlines the widget. A script embed loads the widget file from the app's own CloudFront (`/widget/feedback-widget.js`, the Share tab's snippet), never from the API. A cached widget, or a copy a site hosts itself, that still sends a version 1 body is accepted.
- `has_responses` is marked by the first real response from this release on; a form answered only before reads it from its stored responses (`GET /feedback-forms/{id}` counts them), so the builder locks its codes and ids as soon as it is opened, and the server's lock (`answers_locked`) holds at once: a save that changes its definition reads whether it has a real response stored, and marks it.
- Test links are for administrators: only the `admins` group issues, rotates or reads the token (Test tab, or `POST …/test-link`), so another user's Test and Share tabs show no test link. A form's test responses stay until an admin or the form's creator deletes them; forms created before this release have no recorded creator, so only an admin deletes theirs.
- The funnel counts from this release on: a view whose dates start before it shows Reach. Its two beacons have their own route and rate limit, apart from real responses ([docs/feedback-forms.md](docs/feedback-forms.md#the-funnel)); a throttled beacon costs one funnel count and nothing the visitor sees.
- The assistant's `update_feedback_form` no longer offers the version 1 fields; an old conversation that proposes them gets the card's "invalid request".
- A live form whose stored theme has text under 3:1 keeps saving: the save answers `warnings: ['theme_unreadable']` and the builder says "This form's text is hard to read". Only a colour change that stays unreadable, or publishing such a form again after turning it off, is refused; its respondents already get readable text from the widget.
- The widget's start word in Polish is "Rozpocznij", and its de/es/fr/pt/ja/zh/ko words were written without a translator: they are worth a review.

## [7.03.00] - 2026-11-15

The invitation email shows the company logo.

### Added

- The invitation (Administration → Users → add) shows the logo uploaded in Company → Design system, on a white plate in the header. Cognito caps the email at 20,000 characters, so the image cannot travel inline, and the uploaded logo is private. VocCoreStack therefore gains a signed-only CloudFront path for it, `/company-context/design/logo_????????????.*` (`COMPANY_LOGO_PATH_PATTERN` in `core-cdn.ts`). The path matches the shape of an upload's key (`logo_<12 characters>.<ext>`), never a design reference's `logo_preview_*`, and the signer applies the exact rule (12 hex, png/jpg/webp). The path uses the trusted key group, cache policy and origin access of `/avatars/*`. The custom-message trigger signs a link to it with the distribution's own key pair, valid for the temporary password's 7 days (`lambda/auth/logo_signing.py`). That link is a bearer credential for the logo alone, until it expires. Every AWS call of the trigger now uses short timeouts (0.5 s connect, 1 s read, one retry), so a slow dependency costs the brand, colour or logo and never overruns Cognito's 5 s trigger budget. Signing fails closed: with no logo, no key or a failed read, the email is sent without an image and never with an unsigned URL. The trigger gains `secretsmanager:GetSecretValue` on the CDN signing secret only (Secrets Manager joins the `kms:ViaService` condition of its `kms:Decrypt`), its own copy of the signing-deps layer (cryptography), and the key pair id in its environment.

### Upgrade notes

- Deploy `VocCoreStack` (`npm run deploy:infra`): one new CloudFront cache behavior and the trigger changes above. Nothing to migrate. Logos uploaded before this release show up in the next invitation.

## [7.02.00] - 2026-11-15

The invitation email says who invited you, to which workspace, and what VoC Analytics is, so it no longer reads like phishing.

### Changed

- The email a new user gets (Administration → Users → add) is written by the app pool's custom-message trigger, now a tested module (`voc-datalake/lambda/auth/user_messages.py`) instead of inline code in `core-auth.ts`. It names the inviting admin ("Luca Perrozzi invited you to …", from their sign-in token, passed by `users_handler.py` as `ClientMetadata`; their email address is never sent, nor a name claim that is one) and the workspace: "the Acme VoC Analytics workspace running on AWS" once Administration → Brand has a name. It explains in one sentence what VoC Analytics is, gives the sign-in link, the temporary password and how long it works (7 days, now set explicitly on the pool), and says whom to ask when the invitation is unexpected. Names are HTML-escaped and stripped of control characters.
- The invitation takes its accent colour from Company → Design system, like prototypes: the first plain hex colour token named `primary`, `brand` or `accent` (or `brand-500` style), else the first hex colour, else the app's indigo. It colours the header, and the sign-in link and the password when it is readable on the light body (WCAG AA, 4.5:1; otherwise they are near-black). The header text turns white or dark by WCAG contrast, so a light brand colour stays readable. Only `#rgb` / `#rrggbb` values reach the email's styles; `rgb()`, `hsl()`, keywords and anything else are ignored. The header is a solid colour: the old gradient header without a text colour showed dark text in clients that drop gradients.
- The trigger may read only the brand and design-system rows (`GetItem` with `dynamodb:LeadingKeys` `SETTINGS#brand`, `SETTINGS#design_system`) and decrypt them only through DynamoDB (`kms:Decrypt` conditioned on `kms:ViaService`), and runs at 256 MB: at 128 MB its cold start took 2.5 s against Cognito's 5 s trigger budget (measured on a workshop event; 1.6 s at 256 MB). The password-reset and resent-code emails keep their wording.
- New `-c workshop` flag (default `false`), set by `npm run generate:workshop-artifacts`: on a workshop deployment with no brand configured, the invitation says the account was set up for an AWS workshop and points to the workshop organizer. See [docs/deployment.md](docs/deployment.md#invitation-email).
- The old code comment said a custom invitation "doesn't work" with Cognito's default sender. It does: Cognito silently falls back to the static template unless the message contains both the username and the code placeholder. The invitation therefore keeps the user id, now labelled "Support reference", and the static template (`userInvitation`, the fallback if the trigger fails) is rewritten in the same style.

### Upgrade notes

- Deploy `VocCoreStack` (`npm run deploy:infra`) and `VocApiStack`. The custom-message function changes from inline code to an asset (`auth/user_messages.handler`, 256 MB) and gains one scoped `GetItem` statement plus `kms:Decrypt`; the user pool's `TemporaryPasswordValidityDays` is set to 7, Cognito's default, so existing temporary passwords are unaffected. The sender is still `no-reply@verificationemail.com`; a verified SES domain (`-c emailFrom`) is the way to change it, which this release does not do for the app pool.
- Regenerate the workshop templates (`npm run generate:workshop-artifacts`) so they carry `-c workshop=true`.

## [7.01.00] - 2026-11-15

A website design reference finds the company's logo with a small vision call and the browser draws exactly that element, so the logo it offers is the real one instead of a photo, a flag or a share card.

### Changed

- Company → Design system → a **website** reference: the logo is picked from every element near the top of the page (images, inline SVGs, CSS backgrounds and text logos, inside web components too), by one small vision call that sees the header with each candidate numbered. The browser then draws that element alone, with a transparent background and trimmed to its pixels, so **Use this logo** gets what the page shows. A white logo made for a dark header is drawn on that header's colour, so it stays visible in a white prototype. When nothing on the page is the logo, the reference has no logo instead of a guess. Measured on 64 live websites with this release, a clean, correct logo was found on every one of the 61 the browser could read (3 blocked it); before, the right logo was found on 28 and a non-logo image was saved on 27. The pick's model call gives up after 25 s and is not started late in the browser session; the scoring rules decide then. See [docs/company-context.md](docs/company-context.md).
- The page's share image (`og:image`) is no longer used as the logo or copied as an icon.

### Fixed

- A Radar trend chart TEST (not the chart) pinned a fixed date and failed once that date fell outside its 30-day window; the chart keeps drawing a returned point outside the window as an extra day, as designed.

### Upgrade notes

- Each website capture makes one more Bedrock call, on the **enrichment** surface (Settings → AI models; Claude Haiku 5.5 by default), of about 2,500 input tokens. No new permission: the capture role already invokes every allowlisted model. When the call fails, scoring rules pick the logo.
- References read before this release keep their logo until they are fetched again (**Refresh**).
- VocIngestionStack updates the `voc-design-capture` code. VocApiStack and VocProcessingStack change only by the app version their Lambdas record; no resource is replaced.

## [7.00.02] - 2026-11-14

Fixes from an independent review of 7.00.00 and 7.00.01: large reference logos work again, prototypes never get a broken or misrecorded logo, and the repository's Kiro agents are confined further.

### Fixed

- A design reference's logo between 1 and 5 MB is drawn smaller when the reference is read, so **Use this logo** accepts it. Since 7.00.00 a website or GitHub logo of 1 to 2 MB was refused, because it was only drawn smaller above 2 MB. A GitHub repository's raster logo is handed to the managed browser like its SVG logo already is; when it cannot be drawn, the reference's guidelines ask for a PNG under 1 MB. See [docs/company-context.md → An oversized reference logo](docs/company-context.md).
- Prototypes: when no logo is available, the company name is written as plain bold text that cannot break the prototype's scripts (it was a `<span>` with quoted attributes, which broke a script that held the logo in a string). Only `<img>` tags take one of the two logo places, in any letter case; a placeholder in a comment, CSS or a script no longer uses one up.
- A prototype's "Built from" footer says "Company logo" only when the logo actually appears in the prototype, and "Company logo not used" when one is uploaded but does not (it recorded that the logo was read, even when the model placed none). A design system that holds only a logo is no longer listed as "Design system".
- Company → Design system → **Upload logo** in a browser that cannot encode WebP: a large logo now falls back to a smaller PNG (768, then 512 px) instead of being refused.
- 7.00.01 said that kiro-cli's V3 engine ignores an agent's `permissions` rules. It does not: kiro-cli has two engines, and the headless one (`--no-interactive`, which the review runners use) is V2, which enforces only `toolsSettings`, while interactive V3 enforces only `permissions.rules`. Both blocks stay in every agent, for that reason. The grep gap named there is closed (below), and `test-generator` is not run by a hook.

### Security

- Drawing a reference's logo smaller (verified live with the managed browser: a 5 MB logo is drawn in about 26 s, 3 MB in 13 s) downloads it once through the platform's address checks (the SSRF guard on every redirect, sockets pinned to the vetted address), at most 5 MB and a PNG, JPEG or WebP by its bytes; the managed browser draws those bytes from a `data:` URL and never fetches the address itself (it used to re-download the raw URL, outside the guard).
- The AI review runners (`scripts/ai-review/review.mjs` and the optional pre-push hook) pin kiro-cli's V2 engine (`--agent-engine v2`), which keeps their reads inside the repository; the engine used to depend on each developer's `chat.agentEngine` setting.
- `first-principles-reviewer` no longer has the `grep` and `glob` tools, which printed lines from a denied `.env` on the V2 engine; it searches by listing folders and reading files with its read tool.
- `test-generator` no longer pre-approves every shell command and every write. Its shell runs only the repository's test runners (`npx vitest run`, `pytest` through the venv, `node --test`, `npm test`, `npm run test…`, optionally after a `cd` into a package folder); network clients, `env`, `printenv`, the AWS CLI, reads of home paths, absolute or `..` paths, and flags that load other code or another project (`--prefix`, `-C`, `--config`, `-c`, `--import`, `--require`, `-r`, `-p`, `-e`, `--env-file`, `--root`, `--rootdir`) are refused, on both engines (verified live: `npm run test --prefix <elsewhere>` and `node --test --import <file>` used to run that code).
- Secret-shaped paths also include `.envrc`, `.pypirc`, `.pgpass`, ECDSA and DSA keys, `.ppk`, `.jks` and `.tfvars` files: they are never sent for review and the agents cannot read them (no tracked file matches).
- The agent-configuration test is an allowlist: it fails on any agent, tool, field, `resources` entry, hook, MCP server or agent-shaped file in `.kiro/agents` that is not listed (`scripts/ai-review/agent-guard.mjs`).
- The document generator's read of the company logo names the exact `.png`, `.jpg` and `.webp` keys.

### Upgrade notes

- Deploy as usual (`npm run deploy:infra`, then the frontend). No new resource; the `CompanyLogoReadPolicy` managed policy changes in place.
- A company logo over 1 MB saved before 7.00.00 still shows in the app but is left out of every prototype ("Company logo not used"): upload it again (the browser makes it smaller). A reference read before this release keeps its old preview: refresh it so a large logo is drawn smaller.
- Used interactively (kiro-cli's V3 engine), the repository's Kiro agents can still read and write files outside the repository without asking; agent rules cannot prevent that today. Inside the repository secret-shaped paths are refused on both engines. The four agents pinned to `claude-opus-4.6` do not start on V3 in accounts where that model is unavailable. On V3, a shell redirection (`> file`) is checked as a write, so it can also write outside the repository (V2 refuses it). A test that `test-generator` writes can do anything when it runs: read its tests before running them.

## [7.00.01] - 2026-11-13

The repository's Kiro agents can no longer read `.env`, key and credential files with their read tool.

### Fixed

- The four hook agents in `.kiro/agents/` (first-principles, quality and security review, test generator) could read any file on the machine, `.env` and `~/.aws` included: they pre-approved `fs_read` in `allowedTools`, had no path limit and denied nothing. Every agent now carries the same rules as the two AI review agents behind the `tenets: AI review` / `commit: AI review` gate steps, built from one list (`SECRET_PATHS` in `scripts/ai-review/lib.mjs`, now naming `.env` and `.env.*` outright): reads of the repository only (`./**`), never a secret-shaped path, in both formats, and no read tool pre-approved. Verified live with kiro-cli 3.3.0: the agents read repository files without a prompt and are refused `.env`; it takes the `toolsSettings` block (an agent with only the documented V3 `permissions` deny read `.env`), and a pre-approved `fs_read` bypassed the deny, so a test now pins all three for every agent. The test generator also may not write a secret-shaped path. No agent file carries a machine-specific `kiroUpgrade` marker any more.
- Two gaps remain, both verified with kiro-cli 3.3.0 and outside what agent rules can close: the `grep` tool of `first-principles-reviewer` prints lines from a denied `.env` (kiro-cli's search ignores the deny rules and `.kiroignore`, against its own documentation), and `test-generator` keeps the shell and the pre-approved writes it needs, so it can still print a file with a shell command or write outside the repository. Keep secrets out of the working tree, or gitignored.

### Upgrade notes

- Nothing to deploy: tooling only. A version bump moves only the `APP_VERSION` of the Api and Processing Lambdas, so those two template hashes in `voc-datalake/lib/test-support/baseline.json` change, as on every release. A developer whose kiro-cli upgraded these agent files locally should take the committed versions (`git checkout -- .kiro/agents`).

## [7.00.00] - 2026-11-13

Prototypes show the company logo uploaded in the design system, an SVG logo can be uploaded again, and a large logo is made smaller instead of refused.

### Added

- A prototype now shows the company logo from Company → Design system (`/company?tab=design`) wherever it shows the company's logo, instead of a logo the model draws. The model writes a placeholder and the build puts the uploaded logo in its place as an inline image, so the prototype stays one offline file. It follows the build dialog's **Design system** box, and the prototype's "Built from" footer says whether the logo was used or left out (`derivation.company_logo_included`). A logo over 1 MB is left out and the prototype gets a drawn wordmark, as before. A revision uses the logo uploaded when it is built: when there is none any more (or the box is unticked), the model is told to draw a wordmark instead, and a leftover logo spot shows the brand or project name as text, never an empty image. Other inline images in a prototype are never mistaken for the logo. See [docs/company-context.md → How the AI uses them](docs/company-context.md#how-the-ai-uses-them).
- Company → Design system → **Upload logo** makes a large PNG, JPEG or WebP logo smaller in the browser instead of refusing it (up to 25 MB, was refused over 5 MB): at most 1,024 px on its longest side and under 1 MB, PNG first, then WebP so transparency is kept. A logo within 1 MB is uploaded as it is. See [docs/company-context.md](docs/company-context.md).
- A website design reference whose logo is a PNG, JPEG or WebP over 2 MB gets a logo preview again: the managed browser that reads the page draws it at up to 1,024 px and keeps that PNG, so **Use this logo** works (it was refused with "The logo is larger than 2 MB"). A GitHub repository's logo over 2 MB, or a reference read before this release, still cannot be used directly, and the message now says what to do: upload it as the company logo, or refresh a website reference.

### Changed

- **Breaking:** the company logo is at most 1 MB for every client: `POST /settings/design-system/logo` (was 5 MB) and **Use this logo** (`POST /settings/design-system/references/{id}/logo`, was 2 MB) answer 400 above it, so an API or MCP caller gets the same result as the web app, whose upload makes the image smaller first, and every saved logo fits a prototype.

### Fixed

- Company → Design system → **Upload logo** refused every SVG file with "could not be read as an SVG image. Export it as PNG and upload that." The browser converts an SVG to PNG before the upload, and it loaded the SVG from a `blob:` URL, which the site's Content-Security-Policy (`img-src 'self' data:`) blocks. It now loads it from a `data:` URL, and the policy is unchanged. PNG, JPEG and WebP uploads were not affected.

### Upgrade notes

- Deploy the stacks (`npm run deploy:infra`, which deploys `VocCoreStack` before `VocApiStack`) and the frontend (`npm run deploy:frontend`). `VocCoreStack` gains one managed policy, `CompanyLogoReadPolicy` (`s3:GetObject` on the uploaded logos only, `company-context/design/logo_????????????.*` in the raw data bucket, so not the design references' logo previews), and `VocApiStack` attaches it to the document generator job role (`voc-job-document-generator`). **Breaking (the reason for the major version):** an API or MCP client that uploads its own company logo (`POST /settings/design-system/logo`) must send at most 1 MB (it was 5 MB), and **Use this logo** refuses a candidate over 1 MB (it was 2 MB); both answer 400 with what to do. The web app is not affected: it makes a larger image smaller before it uploads. Nothing else changes. Prototypes built before this release keep the logo they were built with; build or revise one to get the uploaded logo.

## [6.05.00] - 2026-11-11

The repository's tooling needs Node.js 24, and the minimatch and fast-xml-parser security alerts are fixed.

### Changed

- Node.js 24.15+ is now the only supported line for the local tooling (root `package.json` `engines`, was `^22.22.2 || >=24.15.0`; `tools/kiro-acp-bridge` was `>=18.0.0`). It is the line CI and the Node Lambdas (`nodejs24.x`) already ran; Node 22 was never tested in CI. README, CONTRIBUTING and [docs/deployment.md](docs/deployment.md) say so.

### Security

- minimatch (GHSA-g3hv-75wg-m249, denial of service through glob-part amplification): every copy from 7.0.0 up to 11.0.1 is forced to `^11.0.1` by an npm override in `voc-datalake/`, `voc-datalake/frontend/` and `voc-datalake/lambda/stream/`. These copies are all used by build and lint tooling (ESLint, typescript-eslint, eslint-plugin-sonarjs, Stryker); the repository-root project holds no minimatch. minimatch 11 drops `makeRe` and `AST`, which none of those use. The stream Lambda's `eslint-plugin-import-x`, which did, moves to 4.18.1, the first release that supports minimatch 11. glob 10 does not work on minimatch 11 (a pattern matches nothing), so the frontend's `quick-temp` (behind `i18next-parser`, the `i18n:extract` authoring tool) gets rimraf 6.1.4 through a second override, which brings glob 14, built for minimatch 11. When a lint-tooling bump brings a new minimatch consumer, check that it does not need `makeRe`, `AST` or glob 13 or older before keeping the override; when `quick-temp` changes, check that it still calls rimraf's `sync`, which the rimraf 6 override relies on. `scripts/dependency-overrides.test.mjs` (a `validate.sh` step) fails when any of the six committed lockfiles holds a minimatch in the vulnerable range other than the copy bundled in `aws-cdk-lib`, a glob older than 14 on minimatch 11, or an unaudited `quick-temp`. The copy bundled inside `aws-cdk-lib` stays at 10.2.6: npm cannot override a bundled dependency, and no `aws-cdk-lib` release ships minimatch 11 yet. That copy only matches the repository's own asset-exclude patterns at synth time and never sees user input.
- fast-xml-parser (GHSA-474x-hrwr-fgx4, quadratic CPU use on unterminated stop-node tags) moves from 5.11.2 to 5.12.0 in the frontend lockfile. `aws-amplify` pulls it in through `@aws-amplify/storage`. The SPA imports only `aws-amplify/auth`.

### Upgrade notes

- Nothing to do for a deployment of the platform. A redeploy changes only the release number the Api and Processing Lambdas record (`APP_VERSION`, `6.5.0`), as every release does; that and the stream lockfile (the assistant's NodejsFunction `depsLockFilePath`) are why those two stacks' template hashes in `voc-datalake/lib/test-support/baseline.json` move, and no other stack's.
- Run `npm ci` again in `voc-datalake/`, `voc-datalake/frontend/` and `voc-datalake/lambda/stream/` to pick up the new lockfiles.
- Deploy from Node.js 24.15+ (`node --version`). On Node 22, npm warns `EBADENGINE`, and newer tooling may not run. On Node 24, `npm ci` in `voc-datalake/frontend/` still warns `EBADENGINE` once, for `i18next-parser` 9.4.0 (its latest release declares Node 22 or older); that warning is expected, and the tool runs on Node 24.

## [6.04.08] - 2026-11-11

Workshop templates no longer reserve Lambda concurrency, so a Workshop Studio event's VocApiStack completes.

### Fixed

- `npm run generate:workshop-artifacts` synthesizes with `-c mcpReservedConcurrency=0`. Workshop Studio event accounts have only 110 unreserved Lambda executions (of a 1000 quota), and AWS keeps at least 100 unreserved, so the Global MCP endpoint's default reservation of 20 failed VocApiStack ("decreases account's UnreservedConcurrentExecution below its minimum value of [100]"). Without a reservation the endpoint shares the pool; its API Gateway method throttle (`GLOBAL_MCP_METHOD_THROTTLE` in `voc-datalake/lib/stacks/global-mcp.ts`) bounds the request rate, though not the concurrency. `voc-datalake/scripts/workshop-artifacts.test.ts` pins the flag, and `voc-datalake/lib/stacks/api-stack-mcp-global-ops.test.ts` already pins that 0 omits `ReservedConcurrentExecutions` instead of throttling to zero. See [docs/mcp.md](docs/mcp.md).

### Upgrade notes

- Nothing changes for a deployment from `npm run deploy:infra`: the MCP endpoint keeps its reservation of 20 by default. Regenerate the workshop templates (`npm run generate:workshop-artifacts`) and republish them to the workshop's `development` assets.

## [6.04.07] - 2026-11-11

A fresh deployment's VocApiStack completes again: the API Gateway account setting accepts its CloudWatch role.

### Fixed

- The API Gateway CloudWatch role (VocApiStack, `lib/stacks/api-gateway-logging-role.ts`) grants its log writes on `Resource: "*"`. Since 6.00 the grants were scoped to `API-Gateway-Execution-Logs_*` and per-log-group ARNs, and API Gateway, which validates the role when the account setting (`AWS::ApiGateway::Account`) is written, refused it on every fresh account or region: "The role ARN does not have required permissions configured". Existing deployments were unaffected, because the setting is created once per account and region. The role still holds no AWS managed policy (cdk-nag IAM4) and gets no log-event reads: of `AmazonAPIGatewayPushToCloudWatchLogs`, it keeps the five write actions and leaves out `GetLogEvents` and `FilterLogEvents`, a combination API Gateway was verified to accept.

### Upgrade notes

- Deploy every stack (`npm run deploy:infra`). The role's inline policy changes; nothing is replaced.

## [6.04.06] - 2026-11-10

A fresh deployment completes again: the ModelPin custom resource can write its row.

### Fixed

- Roles with a write-only DynamoDB grant (`grantWrites`, `grantKeyScopedWrites` in `voc-datalake/lib/utils/table-write-grants.ts`) also get `kms:Decrypt` on the table's customer-managed key. A write needs it, and the write-only grants left it out, so the VocCoreStack `ModelPin` custom resource failed every FIRST deployment with "not authorized to perform: kms:Decrypt" and rolled the stack back. Existing deployments were unaffected, because the pin is written only on create. The same grant also covers the roles that hold only a key-scoped delete or put on a table.

### Upgrade notes

- Deploy every stack (`npm run deploy:infra`): the change adds one KMS action to a few Lambda roles, nothing is replaced.

## [6.04.05] - 2026-11-10

Workshop templates pass Workshop Studio's template validation again.

### Fixed

- `voc-datalake/scripts/convert-template.mjs` (`npm run generate:workshop-artifacts`) keeps every `Description` CloudFormation requires as a literal string: the template's own and each Parameter's and Output's. Its region and account rewrite turned the VocWebSearchStack Description, which names its region, into an `Fn::Sub`, and the Workshop Studio build refused the template with "Every Description member must be a string". `voc-datalake/scripts/convert-template.test.ts` runs the converter on a scratch template.

## [6.04.04] - 2026-11-10

Workshop templates delete their data with their stacks.

### Fixed

- `npm run generate:workshop-artifacts` synthesizes with `-c protectData=false`, as [docs/deployment.md](docs/deployment.md#production-protectdata) asks of a workshop. Before, the Workshop Studio templates kept the DynamoDB tables (with deletion protection), both Cognito user pools, the KMS key, the raw-data and access-log buckets, the design-integrations secret and every log group when an event's stacks were deleted, so a second deploy into the same account failed with "already exists". `voc-datalake/scripts/workshop-artifacts.test.ts` pins the flag, the other workshop flags and the five converted stacks.

### Upgrade notes

- Nothing changes for a deployment from `npm run deploy:infra`: `protectData` stays on by default. Workshop templates published before this release keep their data on teardown; regenerate and republish them.

## [6.04.03] - 2026-11-10

Operator tooling (a log sweep, an e2e users helper, a grouped e2e run), cheaper CPU for the integrations and logs APIs, and one vCPU for the settings API.

### Added

- `voc-datalake/scripts/ops/log_sweep.py`: a read-only sweep of one deployment. It lists every Lambda, Step Functions and stack error or warning line, e2e test traffic included, and the API requests by status class; every 5xx and every 4xx is listed except an e2e call that declared that status as expected. Exit 1 on a Lambda error / warning line, a 5xx or an undeclared e2e 4xx (real-traffic 4xx are listed only); exit 2 on an AWS error, or when it finds no log groups or no access log ([docs/deployment.md → Log sweep after a deploy](docs/deployment.md#log-sweep-after-a-deploy)).
- `voc-datalake/frontend/e2e/scripts/e2e-users.sh enable|disable`: turns the two e2e test users on (the `e2e` group, new random passwords, the suite's env file written outside the repository) and off again, reading the deployment from the stack outputs ([frontend/e2e/README.md → Run](voc-datalake/frontend/e2e/README.md#run)).
- The e2e suite declares each refusal it expects (`apiCall` / `e2eFetch` `{ expect: [<4xx>] }`, `expectRefusal` for page requests), sent as the User-Agent token `voc-e2e-expect/<status>`; `unit/expectedStatus.spec.ts` keeps assertions and declarations together.
- `run-sharded.sh --groups <file>`: one shard per named group of spec files, with per-group workers and Playwright flags; `e2e/shard-groups.txt` splits the production suite into 8 balanced groups, and `unit/shard-groups.spec.ts` keeps every spec in exactly one.

### Changed

- `GET /sources/status` (`voc-integrations-api`) describes the schedule rules on 2 parallel connections instead of 8, and the logs listing and `GET /logs/summary` (`voc-logs-api`) read DynamoDB on 2 instead of 8. Each connection after an idle gap is a new TLS handshake; measured on 8 sources, CPU per call drops from about 80 ms to about 40 ms, while the answer stays well under the 29 s gateway limit. Both functions were over the 60 % CPU rule at one vCPU ([docs/lambda-sizing.md](docs/lambda-sizing.md)).
- `voc-settings-api` runs at 1,769 MB (one vCPU) instead of 1,024 MB: it reached 86 % CPU at p95.

### Fixed

- The Dashboard's full-page states (no feedback in the time range, an empty workspace, a viewer with nothing in scope) give their heading as the page's `h1`; the page had no level-1 heading in those states.
- The e2e design track opens a project no e2e run created; it picked another shard's sharing project, which that spec deleted mid-run (a 404 on every later project screen).
- `/board/login` for someone already signed in to the app sends them to `/board`. Before, the page took `login` as a board's name and asked the API for it (a 404 "Board not found" on every such visit).
- The e2e `s2-agents` arrow test waits for the arrow's side panel to appear; `isVisible({ timeout })` answered at once and failed 1 run in 3. A unit check refuses that pattern in the suite.
- The Logs Insights filter documented for leaving out e2e traffic (`filter ispresent(test_run) = 0`, in the e2e README, `shared/e2e_tag.py` and the testing guide) does not compile; it now reads `filter not ispresent(test_run)`.

### Upgrade notes

- Deploy every stack (`npm run deploy:infra`): `voc-settings-api` moves to 1,769 MB, and the integrations and logs APIs get their new code. No data, permission or route changes.

## [6.04.02] - 2026-11-09

The web app's push notices reach the browser: 6.04 blocked their WebSocket with its own Content-Security-Policy.

### Added

- The production e2e suite covers the 6.00–6.04 features ([voc-datalake/frontend/e2e/COVERAGE.md](voc-datalake/frontend/e2e/COVERAGE.md)): push notices end to end (`realtime`), methodology, the feedback catalogue, workflow warnings and the erasure legal basis (`methodology-catalogue`), the 6.04 global MCP tools (`mcp-tools-6x`), and the scraper write rules, colour themes, two-editor unsaved guard and board Insights (`features-6x`).

### Changed

- Lambda sizes, per the 60 % rule ([docs/lambda-sizing.md](docs/lambda-sizing.md)): the board sign-up and custom-message triggers go from 128 to 256 MB (the sign-up trigger peaked at 74 % of its memory), and `voc-engagement-api` goes from 512 to 1024 MB (98.6 % CPU at p95).
- An agent run's review analysis and final review ask the model once more (one more call from the run's budget) when its answer holds no readable JSON, instead of failing the run with "The AI's answer could not be read" ([docs/autonomous-agents.md](docs/autonomous-agents.md)).

### Fixed

- Persona import (`voc-job-persona-importer`) reads every text block of the model's answer. A model that thinks answers with a reasoning block first; the import read only that block and failed with "Persona import failed: Expecting value".
- The web app's Content-Security-Policy (VocCoreStack, CloudFront `SecurityHeadersPolicy`) allows the AppSync Events WebSocket (`wss://*.appsync-realtime-api.<region>.amazonaws.com`). Before, every signed-in page logged "Connecting to 'wss://…' violates the following Content Security Policy directive", and the job, assistant and run notices of 6.04 never arrived, so the pages fell back to polling.

### Upgrade notes

- Deploy every stack (`npm run deploy:infra`). The CloudFront header change reaches the browsers within a few minutes; a page loaded before it still polls until it is reloaded.

## [6.04.01] - 2026-11-09

6.04.00 could not be deployed: VocCoreStack failed creating the realtime channel namespaces and rolled back. This release fixes the cause.

### Fixed

- The AppSync Events subscribe handler on the `jobs`, `chat` and `runs` namespaces (VocCoreStack) now compiles in AppSync. Its own-channel check is a private helper, because APPSYNC_JS refuses to call an exported function from inside the module ("Error processing APPSYNC_JS code"). A test now fails if the handler exports anything other than `onSubscribe`.

### Upgrade notes

- If a 6.04.00 deploy failed on an existing deployment, VocCoreStack rolled back by itself (`UPDATE_ROLLBACK_COMPLETE`) and the stacks that deploy after it (Ingestion, Processing, Api) still run the previous release. Deploy 6.04.01 the usual way (`npm run deploy:infra`, then `npm run deploy:frontend`). Nothing has to be cleaned up first.
- If 6.04.00 was the first-ever deploy, VocCoreStack is in `ROLLBACK_COMPLETE` (or `ROLLBACK_FAILED`), which CloudFormation cannot update. Delete that stack first (`aws cloudformation delete-stack --stack-name VocCoreStack`, or `<prefix>-VocCoreStack` for a prefixed deployment). Before deploying 6.04.01, look for a table, bucket or user pool that the failed create left behind (with `-c protectData=true` they carry deletion protection). Remove one only when its name carries THIS deployment's prefix, account and region (e.g. `voc-feedback-<account>-<region>`) and it holds no items or objects: other deployments in the same account use the same `voc-` names, and a leftover would block the new create on its fixed name.

## [6.04.00] - 2026-11-09

The browser hears when work finishes instead of asking every second and a half, the methodology is checked and reported by the server for every client, MCP can run the methodology steps, plugins declare what makes them different, the memory scanner stops scanning a whole table, the processed feedback item has a catalogue, and the SPA reads the code it shares with the assistant's stream Lambda from the stream package itself.

### Added

- **Push notifications over AWS AppSync Events.** The browser hears at once when an assist job ends, when an assistant answer it is following ends, and when an agent run or an approved plan changes status, and re-reads it then. One Event API in VocCoreStack with `jobs`, `chat` and `runs` channels; each person can subscribe only to their own channels, and only the platform's Lambdas can publish. Every other long job the web app polls tells the person who started it when it ends too: project jobs (persona generation and import, PR/FAQ / PRD generation and merge, research, the company persona library), category reprocess, erasure jobs, S3 import reprocess runs, the manual-import parse, memory page imports and the morning brief. Polling stays as the fallback after a reload or reconnect and for every other caller; only a design-reference capture still polls alone ([docs/realtime.md](docs/realtime.md)).
- **Methodology on the server** (TENETS.md tenet 2, [docs/project-workspace.md → Methodology](docs/project-workspace.md#methodology)): `GET /projects/{id}` carries `methodology`, the upstream steps each step is missing. Research, PR/FAQ, PRD, "Pursue" and prototype starts answer a `methodology` block (skipped steps, warnings, evidence), stored on the document they write and in the job result. The project Overview names the missing steps the server lists, and the Documents tab shows a document's methodology gaps.
- **Workflow methodology warnings**: `POST /workflows/validate` answers `warnings` (a PRD with no PR/FAQ, personas or evidence before it, …), shown above the workflow editor's canvas. They are advice: save and run are not refused ([docs/autonomous-agents.md](docs/autonomous-agents.md#methodology-warnings)).
- **Global MCP tools**: `generate` (personas, research, PR/FAQ, PRD, prototype, with the methodology block), `get_job`, `read_radar`, `edit_feedback`, `get_feedback_catalogue` (with `sources: true`, the source status), `get_prioritization`, `score_prioritization` (the minter's own scores), `write_feature_request` (post a request or +1 one on a board the minter can see, recorded under the minter's verified email and name: one +1 per person, whichever token), and `boards: true` on `search_feature_requests`. Imports, source switches, Prioritization axes and board status changes stay out: their routes are admin-only and an MCP token never acts as an admin ([docs/mcp.md](docs/mcp.md#tools)).
- **Methodology in agent runs and plans**: a run node or plan step that starts research, personas, a PR/FAQ, a PRD or a prototype records the methodology block in the run journal or on the plan step, and the run log and the plan card list the skipped steps and warnings.
- **Evidence on imported and copied personas**: an imported or copied persona stores `evidence {source, count, inherited, origin}` and a `no_evidence` warning when it carries none (a copy keeps the evidence of the persona it came from); the persona header says "No customer evidence: imported".
- **Data Explorer → Fields**: a reference panel in the processed view shows the feedback catalogue (field, type, meaning, set by, personal data, what a redact / summary-only source does to it, allowed values).
- `POST /scrapers` and `POST /integrations/{source}/apps` take optional `mode: create|update` and `base_etag`; the list routes add a computed `etag` ([docs/scrapers.md → Write rules](docs/scrapers.md#write-rules)).
- `GET /feedback/catalogue`: what every stored attribute of a feedback item means (type, meaning, the pipeline step that sets it, whether it holds personal data, what a `redact` / `summary_only` source policy does to it, the allowed values of each enum), for any signed-in user, ETag-cached. [docs/data-catalogue.md](docs/data-catalogue.md) is generated from the same source, and a test fails when a writer stores an attribute the catalogue does not list.
- Plugin manifests declare what the platform does differently for their source: `capabilities.updatesItems`, `infrastructure.ingestor.selfInvoke` and `infrastructure.webhook.memory` ([docs/plugin-architecture.md → Capabilities](docs/plugin-architecture.md#capabilities)).

### Changed

- A PR/FAQ or PRD request reads customer feedback unless `data_sources.feedback` is `false`; before, a request that named no data sources read none. A hand-written PR/FAQ or PRD is stored with `evidence: 0` and says so; a generator that leaves selected reference documents out (more than 3) records which ones.
- While the page is subscribed, assist jobs and the job views above poll every 10 s and a reloaded "still generating" assistant session every 15 s as a fallback; without the Event API (dev mock, older deployments) polling is as before. The runtime `config.json` carries a `realtime` block (the Event API hosts).
- The memory scanner (`voc-memory-scanner`, every 15 min) reads the last week of assistant sessions through the new `voc-conversations` index `gsi1-by-kind-updated-at` instead of scanning the whole table, so its idle cost no longer grows with stored conversations; its role holds `Query` on that index only.
- The `s3_import` ingestor runs on its own role (`IngestorRoleS3Import`, from the new manifest capability `infrastructure.ingestor.jobNotices`) instead of the shared ingestion role, so only it may publish job notices.
- The in-place refresh of GitHub issues, the app-review ingestors' self-continuation grant and the GitHub webhook's 512 MB are declared in those plugins' manifests instead of being keyed on plugin ids in platform code. Nothing changes for any plugin.
- The SPA imports the AG-UI contract, the plan schema and checks, the persona-result storage and the approval-card bounds (persona, product context, feedback form, review import, Radar, memory, company, agents, workflows, assist-job polling) from `voc-datalake/lambda/stream/src` through the `@stream/*` alias (`frontend/streamSource.ts`: vite, vitest and tsconfig, zod deduplicated). The bounds, rules and messages are the ones each side used before; where the two sides worded a message differently, each keeps its own.
- The stream Lambda lints every module the SPA reaches with a `browser-safe` block (no Node built-ins, `@aws-sdk` or `@smithy`, not even as a type, and no Node-only globals), and `src/browser-safe.test.ts` fails when the SPA reaches a stream module the block does not cover (CONTRIBUTING.md → "Code the SPA shares with the stream Lambda").
- One `IconBadge` component draws 18 icon badges (verdicts, run outcomes, plans, visibility, pins, release watch, model tests). Nothing on screen changes.
- The duplication excuses for the SPA ↔ stream copies go: 6 `.jscpd.json` file ignores, 10 inline `jscpd:ignore` blocks, 5 TypeScript clone allowlist entries for the mirrors and the knip and reachability entries that existed for them; 3 more clone allowlist entries go because their copies are now shared (the agent heartbeat and memory scanner builders, the scraper and user approval executors, the verdict and run-outcome badges).
- TENETS.md: tenet 7 says how work moves (EventBridge schedules, job + worker, AppSync Events notices, SSE for the live answer, MCP request/response, polling only as fallback), and the "Where the platform stands today" rows for tenets 2, 4, 5, 7 and D7 follow this release.

### Fixed

- `POST /projects/{id}/build-prototype` with no PRD and no PR/FAQ answers 409 before any job, instead of a 202 and a failed job.
- The users API refuses (409) an administrator's change to their own role, enabled state or account, and the demotion, disabling or deletion of the last enabled administrator, for every client, not only in the web app ([docs/account-vs-admin.md → Users](docs/account-vs-admin.md#users)).
- The scraper and app-connector create-never-overwrites and stale-update rules are enforced by the API (409 / 404) when the client sends `mode` / `base_etag` (the web app, the assistant and plan steps do), not only by the assistant's card.
- The "Adding a New Data Source" steps (`.kiro/steering/structure.md`) and the plugin template README describe the real procedure.

### Upgrade notes

- Deploy every stack (`npm run deploy:infra`). VocCoreStack adds a global secondary index to `voc-conversations` in place (no replacement); DynamoDB builds it from the existing conversations and the stack update waits for it; no backfill is needed. VocCoreStack also adds the Event API, its log group and logs role, and one managed publish policy per channel namespace (`jobs`, `chat`, `runs`), with exports of the Event API host and those policies; the publishers in VocIngestionStack, VocProcessingStack and VocApiStack attach their namespace's policy and get the host in their environment. The default deploy order (Core first) is all it needs.
- Cost: AppSync Events is pay per use only (about $1 per million operations and $0.08 per million connection minutes); no fixed monthly cost.
- `npm run deploy:frontend` writes the `realtime` block only when VocCoreStack has the `RealtimeHttpDns` and `RealtimeDns` outputs.
- `voc-mcp-global-api` may now also invoke `voc-radar-api`, `voc-feedback-edit-api` and `voc-integrations-api`.
- Seven job workers of VocProcessingStack and VocIngestionStack (research, category reprocess, retention, memory extractor, briefing, the agent conductor, the `s3_import` ingestor) carry VocCoreStack's `jobs` / `runs` publish policy and the Event API host. `voc-retention` gains only that publish policy.
- Scripts that start a PR/FAQ or PRD without `data_sources` now ground it in customer feedback; send `data_sources: {feedback: false}` to keep the old behaviour. Scripts that demote, disable or delete the caller's own admin account, or the last admin, now get 409. Documents made before 6.04.00 carry no methodology block.

## [6.03.02] - 2026-11-08

The pull request AI review converges: later rounds review only the new commits and give every earlier finding a status. It also reads the changed files, follows a new `REVIEW.md`, and scales its depth to what changed. This is development tooling only: the platform, its stacks and the workshop packaging do not change.

### Added

- **`REVIEW.md`**: what failure looks like in each area of the repository, how to report (file:line evidence, one finding per class of mistake, at most 3 nits, a count first) and what to skip. Both AI reviews read it, `npm run validate:commit` / `validate:tenets` locally and the `AI review` workflow on pull requests.

### Changed

- **Rounds converge.** From the second push on, the `AI review` comment is a new round ([CONTRIBUTING.md → AI review on pull requests](CONTRIBUTING.md#ai-review-on-pull-requests)):
  - it reviews only the commits since the last review, with the whole diff as context;
  - every earlier finding keeps a stable id (`T1`, `C1`, …) and is listed once as **Resolved**, **Answered by the author** or **Still open**, above the new findings;
  - a blocking finding still open keeps the verdict at BLOCK, whatever the model's own verdict line says;
  - there is no limit on rounds;
  - each pass resumes from the last commit it reviewed to the end, so a pass that failed or was cut short reviews the commits it missed;
  - a rewritten history gets the whole diff again, still with the recap.
- **The reviewer sees the code around the change**: the current text of the changed files and of the files the change names by path, within a size limit, read from git objects only.
- **Depth follows the changed paths**:
  - documentation only (`*.md`, `docs/`, `LICENSE`; never TENETS.md, REVIEW.md, CONTRIBUTING.md or `.kiro/`) gets a short review;
  - CI, the git hooks and the gates that enforce the tenets, the reviewers, TENETS.md and REVIEW.md, IAM and stacks, data deletion, authentication and access checks, and the AI-writing guard get a deep one, with a larger output budget and context;
  - everything else gets the standard review.

### Upgrade notes

- Nothing to do for a deployment of the platform. A redeploy changes only the release number the Lambdas record (`APP_VERSION`, `6.3.2`), as every release does.
- The AWS role of the review (`tools/ai-review-ci/`) does not change. The new review applies from the first pull request after this one merges, because the reviewer is read from `main`.

## [6.03.01] - 2026-11-07

Duplicated code that the duplication checks had excused is now shared, and every excuse that is left names a constraint that was checked (one names its planned fix instead).

### Changed

- Shared helpers replace copies in the API and worker Lambdas: request-body checks (unknown fields, free text), the latest-run status of sources and scrapers, the category / source / project access reads, cursor encoding, update expressions, strong reads, the Cognito client, a worker's time budget and the GitHub API base. Answers, status codes and error wording are unchanged; JSON key order in `GET /sources/status`, `GET /scrapers/{id}/status` and the authenticated form view may differ.
- The SPA shares one component each for icon tab rows, labelled text inputs, enum and option selects, clamped number inputs, QR code panels and Data Explorer row actions, and one stale-approval check for the scraper, Radar and user cards. Nothing on screen changes.
- The duplication allowlists shrink (`scripts/audit/allowlists/`: Python clones 17 → 6, Python functions 8 → 5, shared constants 19 → 17, TypeScript clones 23 → 13) and `.jscpd.json` ignores one file fewer; each remaining entry's reason names what keeps it, except one icon-badge pair whose reason gives the planned shared component.

### Fixed

- A feedback list cursor that is not UTF-8 JSON is refused with a 400 like the Radar cursor, instead of being decoded.

## [6.03.00] - 2026-11-06

Processed feedback keeps its history and says how it was made, and a reprocess can replay a slice: every in-place change keeps the item as it was, every enriched item records its pipeline version, mode and the model that answered, and reprocessing takes sources, categories and a date range and resumes where it stopped.

### Added

- **Silver history**: after any in-place change to a feedback item (a category or dimensions edit, a Data Explorer edit, a GitHub issue refresh, a CSV correction, a reprocess), the item as it was is written once to `silver/{source}/{feedback_id}/` in the raw bucket, with who changed it, why and which fields; a change that was refused keeps no version. Data Explorer refuses to write under `silver/`. The bucket policy makes `silver/` write-once like `raw/`, and erasure and retention delete every kept version with the item ([docs/data-lake-structure.md](docs/data-lake-structure.md)).
- **How an item was made**: every enriched item records `pipeline_version` (the app release), `enrichment_mode` (`llm`, `defaults` when the model call failed, `reprocess_*`, `source_update`), `enriched_at`, and in `llm_metadata` the model that answered and the one requested (they differ after a capacity fallback).
- **Reprocess a slice**: `POST /settings/categories/reprocess` and Administration → Taxonomy → Reprocess take `sources`, `categories` and a `date_from` / `date_to` range on the processed or the review date (`date_basis`), next to `days`, up to 50 values per list (the panel says so when a list goes over and Start stays disabled) ([docs/categories.md](docs/categories.md)).
- **Resume a reprocess**: a job that stops at the 50,000-review limit ends `partial` with a cursor, and `{resume: <job_id>}` (the Resume button) continues where it stopped instead of starting over. A resume that fails or is cancelled hands the job back, so it can be resumed again.
- Reprocess jobs record the configuration they ran with (config version, categories digest, model, prompt version) and how many reviews fell back to their stored text (`raw_fallback`, `raw_fallback_sources`).

### Changed

- Edited items carry `updated_by {sub, kind}` (`kind`: `user`, `admin`, `agent`, `mcp`, `plan` or `system`), `updated_at` and `change_reason`; the API shows only `kind`. An edit leaves the enrichment provenance as it was, so `pipeline_version` and `enriched_at` keep describing how the item was enriched. Plan steps, agents and MCP tokens are told apart from a person.
- `PUT /data-explorer/feedback` writes only the fields that changed, checks each one and applies the source's PII policy: 400 for a bad value or for setting customer text on a summary-only source, 503 when the source settings cannot be read, and 409 when the record changed since it was read (the editor stays open and asks, in the interface language, to close and reopen the record; 404 when it is gone).
- The enrichment prompt version is 2.0.0 (the prompt had changed since 1.0.0); a test now pins the prompt text to its version.

### Fixed

- French, Spanish and Portuguese have the plural form their grammar uses for round millions ("1 000 000 de avis") on all 97 counted strings that lacked it; those counts no longer fall back to English.
- The dev mock (`npm run mock`) stamps every feedback edit like the API (`updated_at`, `updated_by`, `change_reason`), refuses a stale Data Explorer save with the API's 409, and checks a reprocess resume in the route's order.
- Data Explorer: saving an edit of a branded review (stored under its brand, not its source) no longer answers 404; the record is found by its id.
- `PUT /feedback/{id}/dimensions` now records who changed it, when, and the previous value.
- A raw-mode reprocess no longer writes a translation or a customer quote back on a summary-only source.
- A processed or dimensions reprocess now updates `llm_metadata` with the model that answered.
- A redelivered DynamoDB stream record (REMOVE / MODIFY) no longer moves the aggregates twice.

### Upgrade notes

- New grants: `s3:PutObject` on `silver/*` for the processor, the reprocess worker and the feedback-edit API (the Data Explorer writes its kept versions under its existing bucket-wide put); `voc-retention` may delete and list versions under `silver/*`. A slice by source is a filtered scan (sources are matched on `source_platform`, so branded reviews are included), so the worker needs no new table grant. The raw bucket's policy changes (VocCoreStack). Deploy with `--all`.
- Items stored before 6.03.00 have no `pipeline_version` and keep `prompt_version` 1.0.0 until reprocessed.
- A reprocess job's status can now be `partial`; before, a job stopped at the limit read `completed`.

## [6.02.00] - 2026-11-05

Feedback boards become their own evidence source: requests are enriched on their own row, can be cited in personas, research and documents, are searchable by the assistant and over MCP, and have their own Insights view. They never enter the review pipeline or its metrics.

### Added

- **Board request enrichment**: each feedback-board request gets a category, subcategory, sentiment, language and a one-sentence problem summary, stored as `enrichment` on the request in `voc-feature-requests` (one enrichment-surface model call per new request or per edit of its title / description; a failure is stored as `status: failed` and never fails the request). Admins backfill existing requests with `POST /feature-requests/insights/enrich` (≤ 200 per call, answers `{queued, remaining}`; a request queued in the last 15 minutes is not queued again, so a repeated click bills nothing twice) or the "Enrich requests" button ([docs/feature-requests.md](docs/feature-requests.md#enrichment)).
- **Board Insights**: `GET /feature-requests/insights?board=&days=` and an Insights tab on Feedback boards (`/feature-requests?tab=insights`): totals, the 20 most-supported requests, requests by category, status and sentiment, with a 30 / 90 / 365 / all window. Scoped by board access like every board route; never mixed into Dashboard or review metrics. Requests show their category and sentiment chips once enriched. Every enrichment result is kept as its own version row (`ENRICH#…`), so a re-enrichment never loses the previous one.
- **Feature requests as evidence**: the persona, research and PRD / PR/FAQ wizards have a "Feature requests" option (off by default) with an optional board picker and a count beside the review count. The API takes `include_feature_requests` + `feature_request_board_ids` (personas, research) and `data_sources.feature_requests` + `feature_request_board_ids` (documents). Prompts cite board requests as `[FR:<id>]`, apart from reviews; personas, research reports and document derivations store `input_feature_request_ids` (≤ 200), and the views link each citation to its request ("Written from N reviews and M feature requests") ([docs/project-workspace.md](docs/project-workspace.md)).
- **Search board requests**: `GET /feature-requests/search` (`q`, `board`, `category`, `status`, `days`, `limit` 1–100), scoped by board access, answers requests without any name or email. The AI assistant and `/mcp/global` (read scope) get the matching `search_feature_requests` tool ([docs/mcp.md](docs/mcp.md)).
- Personas and documents say how many of their cited reviews or board requests were erased (legal basis recorded), never which ones.

### Changed

- **An erasure by email reaches the feedback boards**: the person's requests and +1s are de-identified (email and name removed; a +1, whose id was derived from the email, moves to a new random id and still counts as a supporter), every version of their raw copies under `raw/feature_requests/` is deleted, each row gets a tombstone, and artifacts that read those requests are marked. Erasure jobs show the `boards` phase and `board_items_deidentified` ([docs/source-policies.md](docs/source-policies.md)).
- The legal basis field refuses an email address or phone number before the request is sent (the API stays the authority).
- Docs: the DELETE routes that carry a legal basis in a JSON body note that some HTTP clients drop DELETE bodies (the API then answers 400 and deletes nothing).

### Upgrade notes

- `voc-engagement-api` now calls the enrichment-surface model (pay-per-use, one call per new or edited board request). Run the backfill once after deploying to enrich existing requests.
- New grants: the persona generator, document generator and research step roles get `dynamodb:Query` on `voc-feature-requests` and its `gsi1` index; `voc-retention` gets Scan / GetItem / Query / UpdateItem on it, plus PutItem / DeleteItem pinned to the request partitions (`FR#*`) to re-key an erased +1; the global MCP Lambda may invoke `voc-engagement-api`. VocCoreStack adds one export that VocProcessingStack imports, so deploy with `--all` (or Core before Processing). No new fixed-cost resource.

## [6.01.01] - 2026-11-05

Dependency refresh: the newest minor and patch releases of the packages the platform supports.

### Changed
- **Frontend**: TanStack Query 5.106, i18next 26.7 (with its browser language detector 8.3, HTTP backend 4.0.10 and
  react-i18next 17.1.12), Lucide 1.68, Tailwind CSS 4.3.4, React Flow 12.12.1 and the Vite React plugin 6.2.1.
- **AI assistant Lambda** (`voc-chat-stream`): AWS SDK for JavaScript 3.1162.
- **Python Lambdas**: Powertools for AWS Lambda 3.39.0 in the ingestion and processing layers.
- **Tests and tooling**: Vitest 5.1.0 in the CDK app, the frontend and the assistant Lambda; boto3 1.43.124 for local
  development.

### Upgrade notes
- Rebuild the Lambda layers before deploying (`./scripts/build-layers.sh`), so the layers carry Powertools 3.39.0.
- Contributors: re-run the local venv install (`pip install -r voc-datalake/requirements-dev.txt`), as the Powertools pin and
  the boto3 floor moved.
- Node.js 26 and Python 3.15 stay out on purpose: the Lambdas run `nodejs24.x` and Python 3.14.

## [6.01.00] - 2026-11-04

Five colour themes instead of one: an administrator picks the start theme for everyone, and each person can pick
their own.

### Added
- **Colour themes**: Nord, Dracula, High contrast and Quick next to Kiro, each in a light and a dark mode. The new
  palettes are adjusted where their upstream values missed WCAG AA (High contrast goes to 7:1 for text). Quick also
  brings its component look: Inter, ink pill buttons, blue links and focus ring, flat surfaces
  ([docs/kiro-design-system.md](docs/kiro-design-system.md) → Themes).
- **Administration → General → Default theme**: the theme everyone sees until they choose their own, stored for the
  deployment (`GET /settings/appearance` for every signed-in user, `PUT /settings/appearance` for administrators;
  an unknown theme is a 400).
- **Account → Preferences → Colour theme**: "Workspace default" (the administrator's pick) or one of the five
  themes, kept in this browser; light or dark stays its own setting.
- **Theme marks**: the menu, sign-in screen and AI assistant show the active theme's mark instead of always the Kiro
  ghost: a snowflake for Nord, a bat for Dracula, a contrast circle for High contrast, Quick's four-point spark for
  Quick (it spins while the assistant is thinking). The Kiro theme keeps the ghost. The browser tab icon follows the
  theme too.

### Fixed
- **Kiro dark contrast**: white text on a hovered primary button was 3.68:1 and the faint `muted-strong` text on a
  hovered row 4.23:1, both under WCAG AA's 4.5:1. The button hover now darkens (as in Kiro light) and the faint text
  is a shade lighter; every theme is now held to the same text contrast checks.
- **Unsaved changes with two editors on one page**: react-router allows one navigation blocker per page and the
  editor mounted last held it, even with no edits. On Administration, unsaved brand edits were lost without the
  "Unsaved changes" prompt when a link was followed while a board editor was open; the new Default theme card would
  have done the same on every visit to General. Only an editor with edits holds the blocker now, and when several
  editors hold edits, leaving asks each of them in turn (Save / Discard / Cancel); a Back stays a Back.

### Upgrade notes
- Nothing to do: without a saved default the app stays on Kiro, and a person's earlier light/dark choice is kept.

## [6.00.02] - 2026-11-04

Pull requests get the tenets review and the code review of `scripts/validate.sh` as an automated comment. This is development tooling only: the platform, its stacks and the workshop packaging do not change.

### Added

- **The `AI review` workflow** (`.github/workflows/ai-review.yml`, `scripts/ai-review/ci-review.mjs`) reviews every pull request from this repository. It runs the tenets review first, then the code review, and posts both as one comment ([CONTRIBUTING.md → AI review on pull requests](CONTRIBUTING.md#ai-review-on-pull-requests)).
  - **Model and prompts:** Claude Opus 5.5 on Amazon Bedrock, with the prompts of `npm run validate:tenets` / `validate:commit`, read from `main`.
  - **What it sees:** TENETS.md, the pull request's description and comments, the commit messages and the diff. It is called with no tools, and nothing of the pull request is checked out or run.
  - **Advisory:** it fails no check. A push that leaves the diff unchanged gets no new review.
  - **When it skips:** forks, drafts, Dependabot, and a repository without the `AI_REVIEW_ROLE_ARN` secret.
- **The review's AWS role** (`tools/ai-review-ci/`) is a standalone CloudFormation stack, deployed by hand and never with the platform. It holds the GitHub OIDC provider and a role that only this repository's `pull_request` runs can assume, limited to `bedrock:InvokeModel` on Opus 5.5 and its two fallback models. `scripts/ai-review/ci-role.test.mjs` fails when the trust or the permissions widen ([tools/ai-review-ci/README.md](tools/ai-review-ci/README.md)).

### Upgrade notes

- Nothing to do for a deployment of the platform. A redeploy changes only the release number the Lambdas record (`APP_VERSION`, the connector version of the raw objects they write, `6.0.2`), as every release does; that is why the Api and Processing template hashes in `voc-datalake/lib/test-support/baseline.json` move.
- To turn the review on, a maintainer deploys `tools/ai-review-ci/ai-review-role.json` into the account that pays for the reviews, with Bedrock access to the three Claude models. Then set the repository secret `AI_REVIEW_ROLE_ARN` and the variable `AI_REVIEW_REGION`. Until then the workflow skips with a notice.
- The reviewer is read from `main`, so the pull request that adds it is not reviewed itself; the next one is.

## [6.00.01] - 2026-11-04

Faster Python cold starts: every Lambda bundle ships its own code compiled.

### Changed
- **Python Lambda bundles ship bytecode.** Every function built by the CDK bundling now includes `.pyc` files
  compiled by the Python 3.14 bundling image (unchecked-hash, PEP 552), so a cold start no longer compiles the
  function's own modules (about 35,000 lines for the Projects API). Each deployment zip grows by roughly the size
  of its source. Measured in production: the Projects API's cold start went from 1.58 s to 1.24 s (p50), the other
  APIs by 7–14 %. See [docs/lambda-sizing.md](docs/lambda-sizing.md) → Cold starts.

### Fixed
- Production e2e suite: the participant erasure gives the legal basis 6.00.00 requires, in the erase dialog and in
  the suite's own cleanup (`DELETE /participants/people/{id}` with `{legal_basis}`), so test people are erased again.

## [6.00.00] - 2026-11-03

Deletes follow the tenets: customer data is deleted only for a stated legal basis and leaves a tombstone, workspace deletes really delete and are recorded, no role holds a delete it does not use, and no role can change an audit row. Major: the erasure routes require a legal basis.

### Added

- **Every customer-data delete states its legal basis** (TENETS.md D5): `POST /settings/erasure` takes `legal_basis` (≤ 300 characters), source profiles take `retention_legal_basis`, and `DELETE /participants/people/{id}` takes `{legal_basis}`. The text is kept on audit rows that are never deleted, so a basis that contains an email, phone number, card, IBAN or IP address is refused (400): use a case or ticket number. Administration → Privacy & access → Source policies asks for it in the person erasure, the "Delete all data from a source" dialog and a source's retention setting, and the participant's erase dialog asks for it too ([docs/source-policies.md](docs/source-policies.md#retention-and-erasure), [docs/participants.md](docs/participants.md)).
- **Tombstones**: `voc-retention` writes one contentless row per deleted item (`AUDIT#tombstone#<source>` / `<feedback_id>` in `voc-aggregates`: source, job, mode, legal basis, time; no `ttl`) before the delete. A participant erasure writes `AUDIT#tombstone#participant` (person id hash) and an `AUDIT#delete` row in `voc-participants`, with no email or name.
- **Erasure and retention reach Radar**: matching `voc-radar` reviews, their dedupe markers and their raw archives are deleted (the brand's daily counters are kept); the job shows `deleted_radar_items` ([docs/radar.md](docs/radar.md)).
- **Erased evidence is marked**: personas, research reports and documents that cited an erased review lose its id from `input_feedback_ids` / `evidence_feedback_ids` and carry `erased_evidence: {count, job_id, mode, at}`; the job shows `artifacts_marked`. Their text is not rewritten.
- Erasure jobs show their legal basis, Radar and marked-artifact counts, and any uploaded CSV / JSON file kept for review (`files_needing_review`, keys only).
- **Workspace deletes are recorded**: every delete of a project, persona, company persona, document (and a research / custom document's saved revisions), product doc, document comment, feedback request, +1, feedback board, participant list, list member, chat conversation and an archived design reference's copies writes one `AUDIT#delete` row in the table that held it: what (ids only), who (`{sub, kind}`: user, admin, agent, MCP token, plan or system; never an email) and when. The rows never expire; a record that cannot be written never fails the delete, and is counted in the `DeleteRecordFailures` metric (namespace `VoC`). A replace-mode persona regeneration records each persona it removed (`persona_replaced`) as the person who started it ([docs/project-workspace.md → Deleting](docs/project-workspace.md#deleting)).
- **Documents say when a source was deleted**: when a persona, document or product doc is deleted, the documents of the same project that were written from it gain `deleted_sources` (returned by the projects API), and the document view shows "Written from a persona that was later deleted: <name>" (or a document / product document). The ids stay in the document's lineage.

### Changed

- **Deletes remove every S3 version**: persona avatars (persona delete, regeneration, a failed copy), a deleted prototype's HTML (a deleted prototype document now takes its HTML with it), product doc uploads and extracted text, a project's prototypes / product docs / avatars, and an archived design reference's logo preview and icons are deleted with every version and delete marker.
- The raw data bucket no longer expires noncurrent versions under its workspace prefixes (`avatars/`, `company-context/`, `memory-imports/`, `projects/`, `prototypes/`): deleting a workspace artifact removes every version itself. `scratch/` still expires after 2 days, now its noncurrent versions too ([docs/data-lake-structure.md](docs/data-lake-structure.md)).
- "Delete all data from a source" also deletes the CSV and JSON files uploaded to that source (`raw/csv_upload/…`, `raw/json_upload/…`, every version). Retention and other erasures keep such a file when it holds a deleted row, and list it on the job / audit row for review.
- The Sources page flags a retention period saved without a legal basis, and a save needs one.
- **The feedback processor and the aggregator run as separate IAM roles**, each with only what its handler uses: the aggregator can no longer call Bedrock, Comprehend or Translate, write `raw/`, read the processing queue or touch feedback items (`voc-datalake/lib/stacks/processing-roles.ts`).
- **DynamoDB writes are granted per action**: every API, job, ingestor and worker role keeps its reads and gets only the writes its code makes. The metrics API is read-only on `voc-aggregates`; no role but `voc-retention` can delete feedback or Radar items; the document generator, persona importer and product-doc extractor can no longer delete S3 objects.
- `voc-retention` gets exact grants for its new reach: PutItem / BatchGetItem on `voc-aggregates` (tombstones are written one PutItem each: a batch write would also allow deletes), Scan / DeleteItem on `voc-radar` plus the `SETTINGS#radar` cache-version bump, Scan / UpdateItem on `voc-projects`; its explicit Deny on the whole-file upload prefixes is gone (a whole-source erasure now deletes the source's own uploads). New env `RADAR_TABLE`, `PROJECTS_TABLE`.
- `POST /s3-import/reprocess`'s 404 for an expired staged file names the import bucket's real expiry, passed to `voc-s3-import-api` as `IMPORT_STAGED_EXPIRATION_DAYS`.

### Security

- No role holds a delete it does not use. A role that deletes operational rows in a shared table (a circuit-breaker row, the morning-brief subscriber row, a form config, validation logs, a Prioritization row and its ballots) has the delete pinned by `dynamodb:LeadingKeys` to those rows' partitions. The whole-app inventory of deleters covers every customer-data, workspace and audit table and every raw-bucket prefix (`voc-datalake/lib/customer-data-deletes.test.ts`).
- **Audit rows are protected by IAM**: `AUDIT#*` rows in `voc-aggregates`, `voc-projects`, `voc-participants`, `voc-feature-requests` and `voc-conversations` carry an explicit Deny: no role can update or delete one, a batch delete included, and only its named writer can put one (`voc-retention`; the projects API and persona generator; the engagement API; the chat API; the settings API only `AUDIT#delete` in `voc-aggregates`) (`voc-datalake/lib/utils/audit-row-guard.ts`).
- The projects API, the persona generator and the settings API's design-preview cleanup may delete object versions (`s3:DeleteObjectVersion` + `s3:ListBucketVersions`), on their own prefixes only, never `raw/`.
- Audit trails of customer-data deletes carry no `ttl` and no content: the `AUDIT#retention` run row records the legal basis (`legal_basis` / `legal_bases`), and tombstones record each deleted item.

### Upgrade notes

- **Breaking API change:** `POST /settings/erasure` answers 400 without a non-empty `legal_basis` (≤ 300 characters), and so does `DELETE /participants/people/{id}` without `{"legal_basis": "…"}` in its body. Update scripts and integrations that call them.
- `PUT /settings/sources` answers 400 for a profile that sets `retention_days` without `retention_legal_basis`. Existing profiles with a retention period and no basis keep running unchanged (their audit rows and tombstones say `legal_basis: "not recorded (set before 6.00.00)"`); add the basis on the Sources page before the next save. An erasure job queued before the deploy runs with that same value.
- The aggregator gets a new IAM role (`AggregatorLambdaRole`); CloudFormation creates it and switches the function over in one deploy. The processor keeps `ProcessingLambdaRole`. No table, bucket or queue is replaced.
- Roles lose write actions they did not use. A custom Lambda or script that runs as one of the platform's roles and deleted rows with it now gets `AccessDenied`; a process that changes or deletes an `AUDIT#` row is denied whatever its role.
- After this release, overwritten or deleted objects under the raw bucket's workspace prefixes are no longer purged after 90 days. Versions left by an artifact deleted BEFORE this release (a delete marker over noncurrent versions) are not purged either: remove them once with a temporary lifecycle rule or by version.

## [5.78.00] - 2026-11-03

Follow-ups to the 5.77.00 review: the opt-in WAF keeps its rule exceptions off the public routes, and the tests now
check what deploys.

### Changed
- **`-c enableWaf=true`**: the core-rule-set rules the API only counts (body size, cross-site scripting, LFI, RFI,
  EC2 metadata SSRF, query-string size, query-argument RFI) block again on the unauthenticated routes: the feedback
  widget's config and iframe, ballot config, `POST /unsubscribe`, `/.well-known/*` and `/oauth/*`. A new rule on each
  web ACL blocks a counted rule's label there, except where a legitimate request carries it: the two public submit
  routes and webhooks keep every body rule counted (a customer's feedback or ballot note may be long and hold HTML,
  paths or links), and the MCP loopback `redirect_uri` stays counted on
  `/oauth/authorize`, `/oauth/register` and `/oauth/token`. The SPA's CloudFront web ACL counts the query-argument
  RFI rule only on `/oauth/authorize`. One more rule per web ACL: about $20 a month for both instead of $18
  ([docs/deployment.md](docs/deployment.md) → AWS WAF, which also says how to check the rule once after turning it on).

### Fixed
- Tests: the per-stack CDK tests apply the same whole-app rewrites as the deploy (`lib/utils/app-aspects.ts`), so
  they check the exact grants and log groups that deploy; a test runs every boundary body of the two public
  request models through the handlers' own validation and a draft-4 validator (a model may never refuse what its
  handler accepts); every function whose role holds a shared Claude policy is pinned to wait for it during a deploy.

## [5.77.00] - 2026-11-02

Most cdk-nag findings are fixed in the infrastructure instead of acknowledged (114 findings remain in the default synth, from 588 in 5.75.00), and
AWS WAF and the Cognito Plus plan become opt-ins.

### Added
- **`-c enableWaf=true`**: AWS WAF on the SPA's CloudFront distribution (a CLOUDFRONT-scope web ACL in
  `VocWebSearchStack`, us-east-1, read by `VocCoreStack` through a cross-region reference) and on the API's `v1`
  stage: AWS managed IP reputation, known bad inputs and core rule set, plus a per-IP rate limit. About $9 a month
  per web ACL ($18 for both) plus $0.60 per million requests. Seven core-rule-set rules only count on the API (MCP
  loopback callbacks, long `?ids=` lists, large imports and stored text are legitimate), one on CloudFront. See [docs/deployment.md](docs/deployment.md).
- **`-c cognitoPlus=true`**: both user pools on the Cognito Plus plan with threat protection in audit mode (it
  scores sign-ins and never blocks one). $0.020 per monthly active user, no free tier.
- `-c performanceTier=true` now turns on both opt-ins too (it already turned on SnapStart).

### Changed
- **Exact IAM grants** (`voc-datalake/lib/utils/exact-grants.ts`): no identity policy carries CDK's grant wildcards
  any more. KMS grants list the exact actions (`kms:GenerateDataKey`, `kms:Decrypt`, …); the DynamoDB-only KMS
  actions are allowed only through DynamoDB. S3 grants list the actions the code calls (`s3:GetObject`,
  `s3:ListBucket`, `s3:DeleteObject`, …). DynamoDB grants name each index instead of `<table>/index/*`.
- **Lambda logging**: no role uses `AWSLambdaBasicExecutionRole`; each function's role writes only its own log group
  (`logs:CreateLogStream`, `logs:PutLogEvents`) and cannot create log groups. The API Gateway account logging role
  has an inline policy instead of `AmazonAPIGatewayPushToCloudWatchLogs`.
- **Claude model grants** use AWS's documented cross-Region shape (inference profile, in-Region model, Region-agnostic
  model, with `bedrock:InferenceProfileArn` and `aws:RequestedRegion` conditions) in shared customer-managed policies
  per stack; no Region wildcard. With `-c inferenceScope=eu` they list the `eu.` profiles' destination Regions
  ([docs/eu-deployment.md](docs/eu-deployment.md)).
- **Lambda invoke grants** no longer carry CDK's version/alias wildcard (`<function arn>:*`) for a function that has
  no version or alias: every caller (Step Functions tasks, CDK custom-resource providers, the Projects API's job
  starts) invokes it unqualified. A SnapStart function (`live` alias) keeps it.
- **API Gateway request validation** on the public JSON write routes (`POST /feedback-forms/{form_id}/submit`,
  `POST /voting-sessions/{session_id}/submit`): a body that does not match what the handler accepts is answered
  400 at the gateway (`{success:false, reason:'invalid', error:'invalid_request', …}`, with the usual CORS
  headers) before any Lambda runs. The models are never stricter than the handlers. Not modelled: the form-encoded
  `POST /unsubscribe`, `POST /oauth/token` and `POST /oauth/revoke`, and `POST /oauth/register` (its handler answers
  the RFC 7591 error codes and logs the client).
- **Point-in-time recovery** on the idempotency table (usage-based cost).
- **Board user pool password policy**: 16 characters with every character class (board sign-in is by email code;
  the SPA's generated password already meets it).

### Security
- Most acknowledged cdk-nag findings are fixed rather than accepted (114 remain in the default synth); every remaining acknowledgement is a wildcard
  AWS requires, a public route by design, or a paid opt-in that is off ([docs/code-audit.md](docs/code-audit.md)).

### Upgrade notes
- Deploy every stack (`npm run deploy:infra`): IAM policies change in place; no resource is replaced.
- A Claude call that does not go through an allowlisted `global.` / `eu.` inference profile, or from another Region,
  is now denied. An SCP or permissions boundary must allow `aws:RequestedRegion` `unspecified` for global inference
  (AWS requirement).
- Lambda log groups are no longer created on first invocation: do not delete one by hand. Nothing recreates it
  (CloudFormation does not restore a resource deleted outside it), so that function's logs stop; recreate the group
  with the same name. During the upgrade deploy a function, and API Gateway's logging through the account role, may
  drop log lines for a few seconds, between a role losing its managed policy and its inline grant landing.
- WAF outside us-east-1 needs the us-east-1 CDK bootstrap.
- **A deployment already on `-c performanceTier=true`** gets two web ACLs (about $18 a month) and the Cognito Plus
  plan (no 10,000-MAU free tier) on its next deploy, and outside us-east-1 needs the us-east-1 bootstrap. To keep only
  SnapStart, deploy with `-c snapStart=true` instead, or leave features out of the tier with `-c enableWaf=false` /
  `-c cognitoPlus=false` (a feature's own flag now overrides the tier).
- `-c inferenceScope=eu` now refuses, at synth, a region that is not a source Region of the `eu.` profiles (listed in
  [docs/eu-deployment.md](docs/eu-deployment.md)): the grant has to name the profiles' destination Regions.
- With WAF on, seven AWS core-rule-set rules only count on the API (`GenericRFI_QUERYARGUMENTS`,
  `SizeRestrictions_QUERYSTRING`, `SizeRestrictions_BODY`, `CrossSiteScripting_BODY`, `GenericLFI_BODY`,
  `GenericRFI_BODY`, `EC2MetaDataSSRF_BODY`) and `GenericRFI_QUERYARGUMENTS` on CloudFront: MCP loopback OAuth
  callbacks, long `?ids=` lists, imports and stored text that quotes HTML, paths or URLs are legitimate. The per-IP
  rate limit is shared by everyone behind one egress IP, an e2e runner included (docs/deployment.md → AWS WAF).
- Turning WAF off: deploy `VocCoreStack` first; if `VocWebSearchStack` held only the web ACL, delete it in us-east-1
  afterwards (docs/deployment.md → AWS WAF).

## [5.76.00] - 2026-11-02

The raw data lake keeps history: raw objects are write-once and versioned, name the connector that wrote them, nothing under `raw/` expires, every ingested source keeps a raw copy when its policy allows one, and audit trails no longer expire.

### Added

- Every ingested source keeps a raw copy in the raw lake, write-once and versioned, when its source profile permits one ([docs/data-lake-structure.md → Every ingested source has a raw copy](docs/data-lake-structure.md#every-ingested-source-has-a-raw-copy)):
  - feedback-form submissions under `raw/feedback_form/`, opt-in (only once an admin saves a `feedback_form` source profile that permits a copy, because the route is public): only what the public route validates: `text` and `dimensions` as validated (stripped, cleaned), `rating`, `page_url`, `custom_fields`, and `email` / `name` only when the form collects them; never another body field or the participant link token; the queued item's `s3_raw_uri` names the copy ([docs/feedback-forms.md](docs/feedback-forms.md#processing-pipeline));
  - feedback-board requests (on create and every content edit) and +1s (on create and every edit) under `raw/feature_requests/`, opt-in: only once an admin saves a `feature_requests` source profile that permits a copy (they hold reporters' and supporters' emails); boards are still not queued into `voc-feedback` ([docs/feature-requests.md → Raw copies](docs/feature-requests.md#raw-copies));
  - received email (`.eml`) under `raw/email_intake/` when the `email_intake` profile is set to `pii: allow`, filtered mail (repeats in a thread, replies without news) included with an S3 `drop-reason`; duplicates and mail over the sender cap are not kept, so the caps still bound storage ([docs/email-intake.md](docs/email-intake.md#raw-copies));
  - S3 import originals under `raw/s3_import/` (metadata `original-key`) when the `s3_import` profile keeps whole files (allow, no retention period);
  - the processor archives a message's inline `raw_data` when its producer's archive write failed (connector `processor`).
- Plugins archive the payload they received next to the mapped item (`raw_content`): the App Store RSS entry, the Google Play review, the scraped review element's outer HTML or the JSON-LD `Review`, the S3 import row; at most 256 KB, with a truncation marker.

### Changed

- **Raw objects are write-once and versioned.** Every raw write uses `If-None-Match: *` at `raw/{source}/{YYYY}/{MM}/{DD}/{item}/{sha16}.json`: one folder per item, one object per distinct content (`{sha16}` hashes the content, never a timestamp). Ingesting identical content again writes nothing; changed content (an edited review, a GitHub issue update, a CSV dataset correction) becomes a new object next to the old one. Plugins, webhooks and the API writers share one helper, `voc-datalake/lambda/shared/raw_versions.py` ([docs/data-lake-structure.md](docs/data-lake-structure.md)).
- A confirmed CSV dataset correction files its new raw version in the stored item's folder and points the item's `s3_raw_uri` at it; the previous version stays ([docs/csv-import.md](docs/csv-import.md)).
- Every new raw object carries S3 metadata `connector` and `connector-version`: the plugin id and its manifest version (`webhook_<plugin>` for a webhook), or the API writer (`manual_import`, `csv_upload`, `json_upload`, `feedback_form`, `feature_requests`, `data_explorer`, `processor`, …) and the platform release. Plugin envelopes also carry `connector` and `content_sha16` ([docs/plugin-architecture.md](docs/plugin-architecture.md)).
- Every webhook, not only GitHub's, archives its delivery (`BaseWebhook`).
- VocCoreStack: the raw data bucket no longer expires noncurrent versions under `raw/`. Its other prefixes (`avatars/`, `company-context/`, `memory-imports/`, `projects/`, `prototypes/`, `scratch/`) keep the 90-day noncurrent expiry, each in its own lifecycle rule; `scratch/` keeps its 2-day expiry.
- Retention and erasure (`voc-retention`) delete an item's raw objects in both layouts: the older `…/{item}.json` object and every object under `…/{item}/`, every version and delete marker ([docs/source-policies.md](docs/source-policies.md)).
- Audit trails no longer expire: the global MCP token audit log (`MCPAUDIT#{token_id}`, under Connect → token details and `GET /connect/tokens/{token_id}`) and the import history (`IMPORT_RUN` rows, the **Import history** section of the Data sources page and `GET /scrapers/manual/history`) are written without a `ttl` ([docs/mcp.md](docs/mcp.md), [docs/import-history.md](docs/import-history.md)). The Import history section no longer says it shows "the last 90 days" (every language).
- `POST /s3-import/reprocess` on a staged file that has expired answers 404 with a message naming its raw copy; staged files still expire after 90 days (the import bucket is an inbox).

### Security

- The raw data bucket's policy denies any `s3:PutObject` / `CompleteMultipartUpload` under `raw/` without `If-None-Match` (statement `DenyRawWritesWithoutIfNoneMatch`, multipart parts exempted as [AWS documents](https://docs.aws.amazon.com/AmazonS3/latest/userguide/conditional-writes-enforce.html)), so no writer can overwrite a raw object; CopyObject into `raw/` is refused as a consequence.

### Upgrade notes

- Existing raw objects (`raw/{source}/{YYYY}/{MM}/{DD}/{item}.json`) stay where they are; nothing is moved. New writes use the folder layout; readers and erasure handle both.
- Noncurrent versions under `raw/` are no longer expired, so raw storage grows with every changed re-ingest (identical content adds nothing).
- Any custom or out-of-band process that writes under `raw/` (a script, a replication job, an S3 batch copy) must send `If-None-Match: *` on PutObject / CompleteMultipartUpload, or it gets 403; CopyObject into `raw/` no longer works.
- New IAM grants, all put-only and write-once (no read, no delete): `voc-feedback-form-api` on `raw/feedback_form/*`, `voc-engagement-api` on `raw/feature_requests/*`, the processing role (processor and aggregator) on `raw/*`, the opt-in `voc-email-intake` on `raw/email_intake/*`. These Lambdas, the manual-import Lambda and `voc-data-explorer-api` get `APP_VERSION`; each new writer gets `RAW_DATA_BUCKET`. Plugin ingestors and webhooks get `PLUGIN_VERSION`.
- `APP_VERSION` is the platform release, so every release now changes the VocApiStack template (a version-only redeploy of the API Lambdas' configuration).
- The email inbox's default profile is `pii: redact`, so by default it writes no raw copy; nothing changes for an existing inbox until an admin sets the `email_intake` profile to `allow`. The `inbound-raw/` 90-day copy is unchanged.
- Feedback-form and board raw copies are off until an admin saves a `feedback_form` / `feature_requests` source profile, so an upgraded deployment starts persisting neither silently. Once on, they carry the reporter's and supporter's email and name (what the board row stores); an erasure by email does not reach them yet, a whole-source erasure of `feature_requests` does.
- An API-side item (manual / JSON import) received again on a later day is archived in that day's folder; erasing that item removes the folder its `s3_raw_uri` names, while a whole-source erasure removes all of them.
- MCP audit and import-history rows written before this release keep the 90-day `ttl` they were written with and still expire on it; rows written from this release on are kept.

## [5.75.00] - 2026-11-02

The last held dependency upgrades land: jsdom 30, knip 6.44.1 in the frontend, cdk-nag 3 and mutmut 3. The deployed
Lambdas, API routes and stored data do not change.

### Changed
- **cdk-nag 3.0.2**: the AWS Solutions checks run as a CDK policy-validation plugin. Every former suppression is an
  acknowledgement (`acknowledgeNag` / `acknowledgeNagOnResource` in `voc-datalake/lib/utils/nag-ack.ts`, over
  `Validations.of(scope).acknowledge`), one per finding: the regex and prefix forms are gone, so each finding is
  named, written as the ARN expression the grant uses. The same 663 findings (685 with every feature on) are
  acknowledged with the same reasons; none is lost or added. An unacknowledged nag warning now fails `cdk synth` as
  an error does. Instead of the per-stack `*-NagReport.csv` files, a failure is listed in
  `cdk.out/validation-report.json`. See [docs/code-audit.md](docs/code-audit.md).
- **mutmut 3.8.1** behind `voc-datalake/scripts/mutate-python.sh`, with the same flags. The run happens in a stage
  outside the repository, so the source tree is never edited (no `.bak` files, no `.mutmut-cache`). New:
  `mutate-python.sh show <mutant> | results | browse` and `MUTMUT_MAX_CHILDREN`. mutmut 3 does not mutate
  module-level code or decorated functions. `whatthepatch` is no longer needed.
- **jsdom 30** for the frontend tests. Five components keep the space before a screen-reader-only suffix outside
  that span, or state the display, so the accessible name is the same in browsers and in jsdom (no visible change):
  the AI draft button, external links, the project overview's action cards, Home's brief sources and the
  assistant's session rows.
- **knip 6.44.1** in the frontend: the three `generateDocument` compile-time type pins carry knip's `@public` tag.
- **Dependabot**: no update is held any more (docs/dependencies.md → Held updates).

### Fixed
- `mutate-python.sh --patch` mutates the lines the range changed. Under mutmut 2 it matched no file and produced
  no mutants.

### Upgrade notes
- Local development needs Node.js 22.22.2+ or 24.15+ (root `package.json` `engines`, was 22.18+ / 24.11+): jsdom 30
  requires it.
- A fork that adds its own `NagSuppressions` calls must move them to `acknowledgeNag` with explicit findings
  (`lib/utils/nag-ack.ts`); `lib/nag-suppressions.test.ts` lists any finding left unacknowledged.
- The first deploy creates one new API Gateway deployment: its logical id hashes the REST API's metadata, which no
  longer carries cdk-nag entries. `npm run deploy:infra` refreshes the stage as usual.
- Python dev tooling: `uv pip install -r voc-datalake/requirements-dev.txt` (or pip) to get mutmut 3.8.1 and its new
  dependencies (libcst, textual).

## [5.74.00] - 2026-11-02

Safer defaults: customer data survives a stack delete unless a demo opts out, every operational log keeps 30 days, and the deployment has one customer-managed KMS key.

### Changed

- `protectData` is on by default (`voc-datalake/lib/utils/data-protection.ts`): the data tables, the raw-data bucket, the KMS key, the `voc/design-integrations` secret and the Cognito user pool are kept when the stacks are deleted or a resource is replaced, tables and the user pool get deletion protection, the raw bucket has no auto-delete provider, log groups and the access-log bucket are retained, and every stack gets termination protection. Demos, workshops and temporary environments deploy with `-c protectData=false` ([docs/deployment.md](docs/deployment.md#production-protectdata)).
- Every operational log keeps 30 days: every Lambda log group (CDK's own provider functions included), the API Gateway access log, the Step Functions logs (`LOG_RETENTION` in `lib/utils/log-retention.ts`), in protected and unprotected deployments alike, and the S3 server access-log bucket expires current objects and noncurrent versions after 30 days. Before, Lambda and API logs kept 14 days (7 for some providers, 365 under `protectData=true`), and access logs 90 days (noncurrent versions 7). Audit evidence stays in the DynamoDB audit rows.
- One customer-managed KMS key per deployment: the operational alarm topic (`voc-ops-alarms-…`) and the scheduled-ingestion dead-letter queue (`voc-ingest-schedule-dlq-…`) are encrypted with the Core key instead of keys of their own. The Core key's policy admits CloudWatch only from this account (`aws:SourceAccount`, as the old alarm key did; the topic policy still limits publishing to this deployment's `voc-*` alarms) and EventBridge only under the SQS encryption context of that one queue.
- The fixed-cost gate (`voc-datalake/lib/fixed-cost-guard.test.ts`) also counts the resources billed per resource per month in the default synth: exactly one KMS key, and the known baseline of three Secrets Manager secrets, which may only shrink ([docs/deployment.md](docs/deployment.md)).

### Upgrade notes

- **protectData flips to on.** An existing deployment that never set `protectData` switches, on its next deploy, its data tables, raw-data bucket, user pool, KMS key, design-integrations secret, log groups and access-log bucket to `RetainExceptOnCreate` / `Retain`, turns on DynamoDB and Cognito deletion protection, removes the raw bucket's auto-delete provider and turns on termination protection. Nothing is replaced. To keep a demo's one-step teardown, deploy with `-c protectData=false` (or `"protectData": false` in `cdk.context.json`) and keep passing it: the value must be deployed BEFORE `cdk destroy`, or the retained resources stay in the account. A redeploy into the same account and region after a protected teardown fails while those fixed-name resources exist: delete them by hand or deploy with a different `-c deploymentPrefix` ([docs/deployment.md](docs/deployment.md#production-protectdata)).
- **Log retention.** The deploy sets every existing log group to 30 days. Groups that kept 365 days lose their events older than 30 days (CloudWatch removes them shortly after the change); groups that kept 7 or 14 days keep their events longer from now on. Access-log objects older than 30 days are expired by the S3 lifecycle within a day or two. Export anything you need to keep longer before deploying. The cross-region export provider groups still need the one-time `aws logs put-retention-policy ... --retention-in-days 30` ([docs/deployment.md](docs/deployment.md#log-retention-of-cdks-own-provider-lambdas)).
- **Two KMS keys go away.** The alarm topic and the schedule DLQ switch to the Core key in place (no replacement; the DLQ and topic names stay). CloudFormation then deletes the old `OpsAlarmsKey…` (VocCoreStack) and `IngestScheduleDLQKey…` (VocIngestionStack) keys, which KMS schedules for deletion with the default 30-day pending window. A key pending deletion cannot decrypt, so a message already in the schedule DLQ (encrypted under the old key) cannot be read after the deploy: inspect or re-drive it first (Administration → System → Logs shows the failure queues). The 30-day window outlasts the DLQ's 14-day message retention, so if one is found later, `aws kms cancel-key-deletion` and `aws kms enable-key` on the old key make it readable until it expires; then schedule the key's deletion again.

## [5.73.02] - 2026-11-02

CI runs Node 24, the same line as the Lambdas.

### Changed
- **CI Node version**: every workflow (`quality-gates`, `dependency-audit`, `pr-description`, `scheduled-failure-watch`)
  runs Node 24 instead of 26, the line the stream and plan-step Lambdas run (`nodejs24.x`), so the gate tests the
  runtime that is deployed. Local development still needs Node.js 22.18+ or 24.11+ (root `package.json` `engines`);
  the 22 line is supported but not tested in CI.

## [5.73.01] - 2026-11-01

TENETS.md now describes the code as it is, and four tenets say what was decided about erasure, AI modes, Gold and the one KMS key.

### Changed

- **Tenet 3**: the three ways of working (Human-driven, AI-assisted, AI-driven) apply to writing the PR/FAQ and the PRD; an AI may not file that text under another document type. Personas, research and prototypes are AI-backed in every mode, and ingestion, browsing, metrics and hand-written documents work without a model ([TENETS.md](TENETS.md#3-teach-before-you-accelerate-ai-is-a-dial-not-a-dependency)).
- **Tenet 7**: one customer-managed KMS key (about $1 a month) is the accepted fixed-cost baseline, because tenet 6 ranks higher.
- **D1**: an item received again with new content is stored as a new raw version next to the old one.
- **D2**: Gold is derived data only; configuration, access rules, votes, the documents people write and the audit trail are primary data, kept and protected. A *redact* or *summary only* source keeps no unredacted copy (privacy over a full Bronze copy).
- **D5**: customer data (raw items and the feedback derived from them) is deleted only for a legal obligation, an erasure request or a declared retention limit, each with its legal basis, logged and tombstoned. Workspace artifacts (projects, personas, documents, boards, lists, conversations) are deleted when their owner deletes them, and the deletion is recorded.
- **Where the platform stands today** lists the gaps found by a full audit of the code against every tenet: Bronze files are overwritten on re-ingest and old versions expire after 90 days, the missing raw copies and connector version, the methodology and AI-mode gaps, MCP coverage, the delete permissions, `protectData` off by default, and the KMS keys and secrets the cost guard does not count. The enforcement section no longer claims that only `voc-retention` holds a delete permission, or that the AI-mode check covers every path.
- The reviewer prompts (`.kiro/steering/tenets.md`, `.kiro/agents/prompts/security-reviewer.md`) and [docs/source-policies.md](docs/source-policies.md#retention-and-erasure) follow the new D5 and tenet 3 wording.
- The steering notes no longer describe the raw bucket as immutable, and give the global MCP token expiry as 1–90 days, the bound the mint route enforces (`MAX_EXPIRY_DAYS` in `voc-datalake/lambda/shared/mcp_global_tokens.py`; it was written as up to 365).

## [5.73.00] - 2026-11-01

The build and test toolchain moves to TypeScript 6, Vite 8, Vitest 5 and ESLint 10, and CI to Node 26 (the
current LTS line). The deployed Lambdas and the API do not change.

### Changed
- **TypeScript 6.0.3** in the CDK app, the frontend, the assistant stream Lambda and the e2e suite (not 7.x:
  `typescript-eslint` supports TypeScript below 6.1). The CDK and stream `tsconfig.json` files now list
  `"types": ["node"]` (TypeScript 6 includes no `@types` package by default), the frontend drops the deprecated
  `baseUrl`, and the CDK app's `lib` is ES2022.
- **Frontend build on Vite 8** (Rolldown) with `@vitejs/plugin-react` 6. The vendor chunks of
  `vendorChunks.json` are now Rolldown code-splitting groups: each vendor's first-load part and its lazy part are
  separate chunks (for example `react-dom/server`, used only by the print exports, no longer loads on every first
  visit). The first-load JavaScript is about 5% smaller (950 KB, 293 KB gzipped); the whole `dist/` is 108 KB larger,
  spread over 24 more files.
- **Frontend libraries**: `i18next` 26, `react-i18next` 17, `lucide-react` 1.66 (same icons), plus in-range
  updates.
- **Test and lint tooling**: Vitest 5.0.5 with every `@vitest/*` package at the same version, ESLint 10 in the
  CDK app and the frontend (the stream Lambda was on it already), `eslint-plugin-unicorn` 79 (its removed
  `no-array-for-each` rule is `no-for-each` now), `@testing-library/jest-dom` 7, `globals` 17, knip 6.44.1 in the
  CDK app and the stream Lambda, `@types/node` 24 everywhere (the Lambdas run Node 24).
- **CI** runs Node 26 instead of 22, and `actions/checkout`, `setup-node`, `setup-python` and `upload-artifact`
  move to v7 (still pinned by commit SHA).
- **Held on purpose**, with the reasons in [docs/dependencies.md → Held updates](docs/dependencies.md#held-updates):
  `jsdom` held at 26 (27 and later break 61 accessible-name assertions through a `dom-accessibility-api` bug),
  `cdk-nag` 2 (v3 removes the suppression API this app uses), knip 6.44.1 in the frontend, and mutmut 2.

### Upgrade notes
- Local development needs Node.js 22.18+ or 24.11+ (root `package.json` `engines`, was 22.12+): ESLint 10 needs
  22.13+ and its Babel dependency (`@babel/code-frame`) 22.18+ / 24.11+; older releases get npm `EBADENGINE`
  warnings. CI now tests on Node 26 only. Run `npm ci` in every package after pulling (the lockfiles changed).

## [5.72.01] - 2026-11-01

`scripts/validate.sh` reviews the change with the developer's own coding agent, against TENETS.md and like the GitHub PR review, and can re-run only what failed.

### Added

- Two AI review steps in `scripts/validate.sh` (`scripts/ai-review/review.mjs`): `tenets: AI review` checks the change since `origin/main` against TENETS.md, and `commit: AI review` reviews the whole change with its commit messages, as the GitHub pull request review does, so its findings are fixed before the push. They use `kiro-cli`, or `claude` (Claude Code) when kiro-cli is not installed, with the developer's own sign-in; the repository holds no credential. A grounded `VIOLATION` / `MUST-FIX` fails the step. Without either CLI, without a sign-in, or on CI, the step is skipped with a notice. `AI_REVIEW=off|kiro|claude` overrides the choice, and answers are cached per change in `.cache/ai-review/` ([CONTRIBUTING.md](CONTRIBUTING.md#ai-reviews-in-validatesh)).
- `bash scripts/validate.sh --failed` re-runs only the steps that did not pass in the last run.
- npm shortcuts: `validate:affected`, `validate:failed`, `validate:test` (the four test suites), `validate:tenets`, `validate:commit` ([CONTRIBUTING.md](CONTRIBUTING.md#running-part-of-the-gate)).

## [5.72.00] - 2026-11-01

The AI assistant no longer sets up review sources it cannot back up: app ids are checked against the store, and review-page URLs must come from a web search result.

### Added

- Before an iOS or Android connector's approval card, the assistant checks the store. An App Store id is looked up in the 40 storefronts the iOS connector reads; a Google Play package is checked on its store page. An app the store does not have is refused before any card, and the assistant is told to find the real id with `find_app_store_app` or to ask you. The card names the app and its developer as the store lists them, so you can see it is the right company's app. A store that cannot be read refuses nothing, and the card says so. Plan steps that create an app connector run the same check ([docs/scrapers.md](docs/scrapers.md#with-the-ai-assistant-administrators)).

### Changed

- When asked to find review sources for a brand or its competitors, the assistant searches each review site separately and proposes only a URL copied from a search result that names that company, checking it is not a look-alike company with a similar name. It never builds a review-page URL from a name, and says "no page found" for a site that has none. Competitors are named from search results, with their source ([docs/web-reviews.md](docs/web-reviews.md)).

## [5.70.00] - 2026-11-01

Project tenets in TENETS.md, checked on every pull request, in the CDK suite and by the reviewers; SnapStart is now opt-in.

### Added

- `TENETS.md` (linked from the README and CONTRIBUTING.md): the ranked product tenets 1–7 (new tenet 7: fully serverless, cost-optimised by default, performance by choice), the data lake tenets D1–D7, where the platform stands against each today, and the pull request checklist.
- The PR description check requires a `## Tenets` section with one line `Tenets touched: <ids> | none`; the PR template carries it. The ids are pinned against TENETS.md by a test in `scripts/validate.sh`.
- A fixed-cost gate in the CDK suite (`voc-datalake/lib/fixed-cost-guard.test.ts`): a default synth fails on a WAF, SnapStart, provisioned concurrency or capacity, a NAT gateway, an Elastic IP, an interface VPC endpoint, an always-on database, cache, cluster or container (RDS, ElastiCache, DAX, OpenSearch, MSK, Redshift, DocumentDB, Neptune, EC2, ECS), a Global Accelerator, an API Gateway cache, a CloudFront dedicated IP or a created hosted zone. Opt-in flags list exactly what they add ([docs/deployment.md](docs/deployment.md)).
- `-c performanceTier=true`: one switch for a deployment that chooses performance over the lowest bill; today it turns on SnapStart ([docs/lambda-sizing.md](docs/lambda-sizing.md#the-performance-tier--c-performancetier)).
- The pre-push and Kiro reviewers (`.kiro/agents/`, `.kiro/steering/tenets.md`) check changes against TENETS.md and report a violation as blocking.

### Changed

- Lambda SnapStart is off by default for the four APIs that had it (integrations, feedback forms, memory, MCP tokens): API Gateway integrates the plain functions. Opt in with `-c snapStart=true` or `-c performanceTier=true` ([docs/lambda-sizing.md](docs/lambda-sizing.md#snapstart-off-by-default)).

### Upgrade notes

- A default deploy removes the four SnapStart versions and `live` aliases from VocApiStack and replaces their invoke permissions; the first request after an idle period on those four APIs takes a normal cold start again, and the snapshot cache charge (about $20 a month) stops. Deploy with `-c snapStart=true` (or `"snapStart": true` in `cdk.context.json`) to keep SnapStart.
- Pull request descriptions now need a `## Tenets` section (the check is advisory until `PR_CHECK_ENFORCED` is turned on).

## [5.69.00] - 2026-11-01

Administration shows Claude models the account cannot call yet, with small fixes from the backlog.

### Added

- **Model agreements** (Administration → AI models): every Claude model the account cannot call yet (its agreement
  is missing, it has no access, or it is not offered in the region) is listed with what to do and a **Test**
  button. `GET /settings/model/capacity` rows now carry `access`, read live with `GetFoundationModelAvailability`
  (the settings Lambda already holds that permission), so an agreement accepted later in the Bedrock console clears
  the notice without a redeploy. See [docs/deployment.md → Model agreements](docs/deployment.md#model-agreements-every-deploy-in-the-app-region-best-effort).

### Changed

- Empty states, notices and load-failure banners on Agents, the Dashboard, Feedback Forms, Memory, Projects and
  every list that shows a failed read now share one component. Copy and screen-reader roles are unchanged; spacing
  and icon tiles are consistent.

### Fixed

- **Feedback boards**: on a board open to anyone, a +1 that is not stored (the person's other +1 landed first, or
  the write failed) no longer uses up that person's daily +1 limit.
- **Quality gate**: the threaded document-version tests no longer fail now and then. The test database (moto)
  restored a pre-transaction copy of the table when a transaction failed, which could undo another thread's
  write; the tests now commit transactions one at a time, as DynamoDB does.

### Security

- `PUT /integrations/webscraper/credentials` checks a `configs` value like `POST /scrapers` does: at most 50
  scrapers, 25 URLs each and 48 KiB in all, and every URL against the outbound URL policy, so a scraper that would
  fetch a private or blocked address is refused (#27). The route is
  admin-only and the ingestor already re-checked each URL at fetch time; this closes the write path too.

## [5.68.01] - 2026-11-01

Fix: the per-dimension counters are written again, so the Dashboard's "By dimension" and `/metrics/dimensions` count review types.

### Fixed

- **Dimension and tag counters**: the aggregator dropped every map and list attribute of a stream record, so a
  review's `dimensions` (the review type included) and `tags` never reached their daily counters. The Dashboard's
  "By dimension" card and `GET /metrics/dimensions` showed every value at 0 with all reviews unassigned, even
  after Administration → Taxonomy → Dimensions → "Classify review types" had typed them. New and edited reviews
  are counted from this release on.
- **Quality gate in CI**: the code-audit detector tests synthesize the CDK app, which stages the built
  frontend, but since CI split the gate into one job per lane (5.67.01) they ran in the `tsc` lane, where nothing
  builds the frontend, and failed with `CannotFindAsset`. They now run in the `test` lane after the vite build.

### Upgrade notes

- Reviews typed or tagged before this release are still missing from the counters. Rebuild them from the
  feedback table with `voc-datalake/scripts/retention/rebuild_aggregates.py --from <first date> --apply` (dry run first,
  without `--apply`). It writes absolute values and also resets stale rows to 0
  ([docs/processing-pipeline.md → Rebuilding aggregates](docs/processing-pipeline.md#rebuilding-aggregates-for-a-window)).

## [5.68.00] - 2026-11-01

The Radar page leads with the answer, and its releases and comparisons say only what the data supports.

### Changed
- **Radar page layout** (`/radar`): a summary strip comes first (their sentiment against yours, new releases in the
  window, the biggest gap), then **Compared with us**, love / hate, the releases and the sentiment trend last. Love /
  hate is grouped by top-level category with counts and up to 2 quotes per theme, each quote shown once per column.
  Releases are compact rows (title, date, site, Official): the newest 5, then **Show all N** by month, details on
  click. The trend has labelled axes, a legend, straight lines and the whole window, and below 10 reviews a sentence
  replaces it. The admin scan block is one status line (last scan, **Scan now**) beside **Configure**; every window
  reads "Last N days"; content text is 14 px. See [Radar](docs/radar.md#the-radar-page).
- **Compared with us needs 10 of their reviews** (`GET /radar/brands/{brand}/compare` and `/page`): a category with
  fewer reads "Not enough reviews to compare" (`too_few: true`, `verdict: null`) with one footnote, instead of a
  verdict from 1 or 2 reviews; the morning brief's "where they beat us" card follows the same rule. The response gains
  `overall: {theirs, ours}`, the whole window per side (the summary strip's tile).
- **One release per name**: a news item with the same headline as a stored release of the brand merges into it at any
  date, and the releases route folds older same-name records into one (citations unioned, mentions summed). The All
  brands release counts count distinct names.

### Fixed
- **Radar release links named another story**: an index page (a changelog or news list, or a page several releases
  cite) no longer shows the title of whichever story headed it when searched; it shows its site and path.
- **Radar releases cited unrelated pages**: a link is kept only when it is on the brand's own domains or its title or
  address names the brand (or one of its search terms). The scan drops the others before filing, and stored releases
  show only the links that pass. See [Radar → News](docs/radar.md#news-web-search-exa-and-the-brands-feeds).

### Upgrade notes
- No migration: older release records read merged and filtered on the way out; nothing stored is rewritten or deleted.
  Deploy as usual (`npm run deploy:infra`): the API and SPA (`VocApiStack`) and the scan and morning brief workers
  (`VocProcessingStack`) change; the scan applies the new rules from its next run. No new permission: the Radar API
  already reads the aggregates table.

## [5.67.01] - 2026-11-01

The quality-gate CI run takes as long as its slowest lane instead of all of them in a row.

### Changed
- **CI runs one job per gate lane** (`.github/workflows/quality-gates.yml`): `validate (py|tsc|lint|test|web)` run on
  separate runners with `scripts/validate.sh --lane <name>`, and the `scripts/validate.sh` check is a final job that
  is green only when every lane is. pytest has the py job to itself, so CI no longer needs `--pytest-first` and gives
  it 4 workers. See [CONTRIBUTING](CONTRIBUTING.md#how-validatesh-runs).
- **`scripts/validate.sh`**: a `--lane <lanes>` option (only those lanes' steps; the lanes partition every step),
  the frontend vitest suite in its own `web` lane, and ESLint on worker threads (`--concurrency auto`) for the CDK,
  frontend and stream packages, which also shortens local runs.
- **A local gate run deletes a graduated coverage-baseline row itself** (`check-per-file-coverage.mjs
  --prune-graduated`, passed by `scripts/validate.sh` off CI): a listed file that reaches the 80 % floor no longer
  fails the step locally; its row is removed and named, to commit with the change. CI stays strict and the floor is
  unchanged. See [coverage gate](docs/coverage-gate.md).

## [5.67.00] - 2026-11-01

Review-type pills on the Categories page, and pills that do what a reader expects on both pages.

### Added
- **Categories → review types**: the Problems page's review-type pills (Problems only, All types, one pill per
  type with its count, and how many reviews are not typed yet) now filter the Categories list and every
  breakdown card. The page opens on every type; the choice is in the URL (`/categories?types=feature_request`).
  They replace the single-value "Feedback type" select among the dimension filters; an old link with
  `dims=feedback_type:<value>` opens as that one pill. See [categories](docs/categories.md#review-types).

### Changed
- **Problem Analysis → review types**: **Clear** now unpresses every type pill (every type, no type filter)
  along with the other filters, so Clear is offered on the default Problems only view. A click on a type pill
  while Problems only shows selects only that type (one click for "only feature requests"); later clicks add
  or remove pills, and turning off the last pill is every type, not Problems only. The page still opens on
  Problems only, and old `types=` links read as before. See
  [problem analysis](docs/problem-analysis.md#review-types).

### Upgrade notes
- Frontend only: no API, stack or data change. While most reviews have no type yet, a type choice changes
  little on either page, because untyped reviews always stay in view; run **Administration → Taxonomy →
  Dimensions → Classify review types for existing reviews** to type stored reviews (one enrichment-model call
  per review).

## [5.66.03] - 2026-11-01

Cleanup after the public docs pass: stale texts, a wrong plural and the dev mock's data.

### Fixed

- **Feedback boards**: a list board's card says "1 domain, 2 people" instead of "1 domains", in every UI language.
- **Data sources page name**: the Radar empty state and the assistant's "Open on the Data sources page" links name
  the page by its current name (they said "Scrapers page").
- **Dev mock** (`npm run dev`):
  - Problem Analysis loads with its default filters. The mock refused a `dims` value listing several choices,
    which the real API accepts.
  - The mock now holds 1,247 fictional reviews that match its metric fixtures per category, sentiment, source and
    urgency. Lists, charts and Problem Analysis agree with each other (before, Categories counted 1,247 reviews
    over a list of 3).

### Changed

- The scheduled-failure watch no longer lists a "dependency freshness" workflow, which does not exist (the
  freshness check runs by hand, `npm run deps:freshness`).
- Code comments, test titles and the agent steering files describe design choices and their reasons instead of
  internal decision notes. The steering files no longer show the `-c frontendDomain` deploy option, which has no
  effect, and list Home at `/` and the Dashboard at `/dashboard`.
- `VocIngestionStack` no longer falls back to a `frontendDomain` context value for the S3 import bucket's CORS
  origin. The stack always receives the CloudFront domain from `VocCoreStack`, so deployed stacks do not change.
  A missing, empty or padded domain now fails the synth instead of allowing `https://`.
- The frontend's mock tests (`scripts/mock-corpus.test.mjs`, `mock-faceted-scope.test.mjs`, `mock-scope.test.mjs`)
  run in the quality gate's mock coverage step.

## [5.66.02] - 2026-11-01

Documentation for public readers: the README and every guide in `docs/` checked against the code, with new screenshots.

### Changed

- **README**: features grouped by what you do with them (collect, understand, act, extend, operate), including
  Home and the morning brief, Problem Analysis, room votes, Radar, feedback boards, participants, the email inbox,
  review links and ways of working. The Quick Start now installs every package and creates the Python environment
  that `npm run deploy:all` checks first. The documentation index lists every guide, grouped by topic.
- **Screenshots**: retaken from the local mock, with new ones for Home, Problem Analysis, Radar and feedback boards.
  The architecture diagram adds the email intake, the feedback boards' user pool, outgoing email and the scheduled
  Radar scan.
- **Deployment guide** ([docs/deployment.md](docs/deployment.md)): a reference table of every `-c` deploy option.
  `-c frontendDomain` is no longer shown: the app always uses its CloudFront domain, so the option had no effect.
- **Plugin guides**: [docs/plugin-architecture.md](docs/plugin-architecture.md) rewritten as a reference of the
  current plugin system, and [docs/getting-started-plugins.md](docs/getting-started-plugins.md) as a tutorial
  tested end to end.
- **Feature guides**: user guide first, then reference, in the agents, plan mode, MCP, memory, projects,
  prioritization, boards and data source guides. UI paths, limits, routes and defaults match the current release.
  Internal history and process notes are removed.
- **Code comments and fixtures**: the iOS review client's comment and its tests use a fictional App Store id
  (`1234567890`); no behaviour changes.

## [5.66.01] - 2026-11-01

Dependency upkeep: one held lint plugin and one updated.

### Changed

- The frontend's `eslint-plugin-react-refresh` is now 0.5.7 (was 0.4.26). Its stricter Fast Refresh check
  flagged the route table, so the lazily loaded pages moved from `routes.tsx` into `lazyPages.ts`. Routes
  and page loading are unchanged.
- Dependabot no longer proposes `@vitest/eslint-plugin` 1.6.28 or later. That patch release requires
  TypeScript 6 or later, and the platform is on TypeScript 5.9, so `npm ci` failed. The hold is lifted with
  the TypeScript upgrade ([docs/dependencies.md → Held updates](docs/dependencies.md#held-updates)).

## [5.66.00] - 2026-10-31

Ideas from @aws-bryan's PR #429 rebuilt on the current platform: model agreements without a shared use-case form, the assistant kept to the filters on screen, multi-value and usefulness filters, persona match counts, citations and protection, project export/import, and a per-source data profile.

### Added

- `-c modelAgreementRetry=<value>`: a deploy with a new value attempts every Bedrock model agreement again (best
  effort, like the first attempt), for example after filing the use-case form in the console
  ([docs/deployment.md → Retry a refused agreement](docs/deployment.md)). Without it a refused agreement was never
  retried. (ported from #429 by @aws-bryan)
- AI Chat (`/chat`) has a filter panel above the composer: time range, source, categories, sentiment, rating,
  channel, tag and "Urgent only". It shows a live count of the matching reviews and a non-blocking warning when
  the scope holds more than 1,000 reviews, the most one assistant search reads. The scope belongs to the
  conversation and is sent with every message as `forwardedProps.scope` on `POST /chat/stream`
  ([docs/assistant-chat-scope.md](docs/assistant-chat-scope.md)). (ported from #429 by @aws-bryan)
- Every feedback read route (`/feedback`, `/feedback/urgent`, `/feedback/search`, `/feedback/entities`,
  `/feedback/problems`, `/metrics/*`) takes several values of `source`, `category`, `subcategory` and
  `sentiment` as a comma list meaning any of them; one value works as before. The caller's category and
  source access still applies, so a list never shows a hidden source
  ([docs/categories.md](docs/categories.md#filtering-by-several-values)) (ported from #429 by @aws-bryan).
- A `usefulness` filter on the same routes (`low`, `medium`, `high`, several allowed; `unrated` for reviews
  without a band), with a Usefulness filter on Categories and Problem Analysis (ported from #429 by @aws-bryan).
- Dashboard filters for source, category, sentiment and usefulness, kept in the URL like Categories. A filtered
  window with no reviews keeps the filters and offers Clear filters (ported from #429 by @aws-bryan).
- A usefulness badge (High / Medium / Low) on feedback cards and in the review modal; unscored reviews show
  none (ported from #429 by @aws-bryan).
- The persona and research wizards show a live "N reviews match" line at the foot of the feedback-filters step: a
  quick estimate first ("About N"), then the exact count, which is the generation's own read of the window, filters
  and your category access, so the number and the run agree. The persona wizard also says whether the personas read
  every match or an even sample of them. New route `POST /projects/{id}/feedback-preview` (edit access, under the
  existing projects proxy; the exact count stops after 20 seconds and then says "at least N"; answers are reused for
  five minutes) (docs/project-workspace.md) (ported from #429 by @aws-bryan).
- A generated persona now records which reviews it cites: the model's "Review #N" references in its supporting
  evidence are resolved to the feedback ids of that run's prompt order and stored as `evidence_feedback_ids`.
  "Written from N reviews" on the persona says how many it cites, and the list opens on a "Cited" view next to
  "All used". A reference that names no review the model read stays as text only. Personas generated before
  this release have no Cited view (docs/project-workspace.md) (ported from #429 by @aws-bryan).
- Protect a persona: a lock in the persona header (edit access) marks it protected, and a "Replace existing
  personas" generation then keeps it, next to the existing add/replace choice. The new personas are written knowing
  the protected ones (like an add run), a new persona with a protected one's name is dropped, the wizard counts only
  the unprotected personas it deletes, and a persona protected while a run is going is still kept. The list shows a
  lock on protected personas. New route `PUT /projects/{id}/personas/{persona_id}/protection` `{protected: true|false}`
  under the existing projects proxy (docs/project-workspace.md) (ported from #429 by @aws-bryan).
- Projects can be copied between deployments with two operator scripts, `voc-datalake/scripts/project-export.py`
  and `project-import.py`, run with your own AWS credentials (no new route or Lambda). A versioned bundle carries
  the whole project: personas, PR/FAQs, PRDs, prototypes, documents and their versions, decision records, comment
  threads, prototype pins, product docs and avatars. The owner and members are matched in the target user pool by
  email (`--owner-email` when the owner is not there), `--new-ids` imports a second copy under fresh ids, and
  `--dry-run` prints the plan. Review links, MCP tokens and jobs are not carried.
  See [docs/project-export.md](docs/project-export.md). (ported from #429 by @aws-bryan)
- Data Explorer → Processed Feedback → Data quality shows a **Source profile** below the usefulness bands: per
  source, its star ratings, sentiment split and text-length buckets, one facet at a time. `GET /metrics/data-quality`
  adds a `profile` object to every source row and to `overall` (additive; existing fields unchanged), read from new
  daily aggregator counters (`METRIC#daily_profile_rating|sentiment|length#<source>#<value>`), with no model call
  and no new worker. See [docs/data-quality.md](docs/data-quality.md#per-source-profile). (ported from #429 by @aws-bryan)

### Changed

- The Claude model agreements (EULA + Marketplace subscription per allowlisted model) are now created by
  `VocCoreStack` in the app's region, best effort, on the first deploy that includes them (and again on a deploy
  with a new `-c modelAgreementRetry`): a refused agreement, a model not offered in
  the region, throttling or a dropped connection is logged in the agreement Lambda's log group and reported, and
  never fails or rolls back the deploy. They used to be created by the us-east-1 `VocWebSearchStack`, and only
  alongside the use-case form. With web search off (`-c enableWebSearch=false`) and no form, no stack deploys to
  us-east-1 any more. See [docs/deployment.md → Anthropic Model Access](docs/deployment.md#anthropic-model-access-first-time-setup)
  (ported from #429 by @aws-bryan)
- Anthropic's use-case form is opt-in: the committed `cdk.context.json` no longer carries an `anthropicUseCase`
  block, so a deploy no longer files the form in your account under another company's name. File it once in the
  Bedrock console (Model catalog → an Anthropic model → Submit use case details), or pass your own block.
  `skipUseCaseSubmission` still works, and with it a block alone no longer creates `VocWebSearchStack`
  (ported from #429 by @aws-bryan)
- The AI assistant can no longer read past the filters on screen. The Categories and Problem Analysis filters and
  the AI Chat panel's scope are a floor for `search_feedback`, `list_feedback`, `get_urgent_feedback`,
  `get_entities` and `get_metrics`: the assistant can narrow within them, an argument outside them returns
  nothing, and a filter a tool cannot apply makes it refuse rather than widen. A Usefulness filter is part of the
  floor too (`unrated` = reviews without a band). A long filter list (up to 50 values) reaches the assistant whole, and
  filters that cannot be sent make the assistant read nothing rather than everything. Without filters the assistant reads as before ([docs/assistant-chat-scope.md](docs/assistant-chat-scope.md)). (ported from #429 by @aws-bryan)
- Categories: choosing several categories, sources or sentiments (the sentiment chips now multi-select) and a
  subcategory filters on the server, so the list's counts and pages are exact. Before, extra categories and the
  subcategory were filtered in the browser over the loaded page only. Problem Analysis takes several sources
  (ported from #429 by @aws-bryan).
- An unknown `sentiment` value on the read routes is now a 400 instead of an empty answer.

### Fixed

- An agreement offer without an offer token is reported as `NO_OFFERS` instead of failing the agreement step
  (ported from #429 by @aws-bryan)
- Persona regeneration in replace mode (Projects → Personas → Generate, "replace the current personas") now removes
  every existing persona. It used to read only the first page of a project's personas and to stop at the first
  failed delete, so some old personas could survive next to the new set. Each persona is now deleted on its own, a
  failed delete is logged and the rest still go, and only the deleted personas' avatar images are removed.

### Upgrade notes

- `anthropicUseCase`: the docs now match what the deploy has always validated. `intendedUsers` is an index (`"0"`
  internal users, `"1"` external customers, `"2"` both; default `"0"`) and `industryOption` one of a fixed list
  (default `Technology`). A block written from the old docs with a sentence in `intendedUsers` is skipped with a
  synth warning, as before; use the index ([docs/deployment.md](docs/deployment.md)).
- An unknown `sentiment` value on the read routes (`/feedback`, `/metrics/*`, `/feedback/entities`,
  `/feedback/problems`) now answers 400 instead of an empty result, like the other facets. A saved link or an
  API caller sending a value other than `positive`, `neutral`, `negative` or `mixed` (for example `sentiment=all`)
  must drop the parameter to mean every sentiment.
- On the next deploy, `VocCoreStack` adds one agreement custom resource per allowlisted Claude model; the
  agreement Lambda it already had for the image model runs them. Models that already have an agreement are
  reported `ALREADY_AVAILABLE`. `VocWebSearchStack` drops its agreement resources and their Lambda and provider;
  if you deploy without a use-case block it also drops the submission resource, and with web search off the
  whole stack leaves the app (CDK does not delete a stack dropped from the app: remove it with
  `cdk destroy VocWebSearchStack` once nothing imports from it). Nothing in your account is revoked: the
  agreement handler leaves agreements in place on Delete, and the form, once filed, stays filed. No table,
  bucket or other data resource is renamed or replaced (ported from #429 by @aws-bryan)
- If you relied on the committed `anthropicUseCase` block to file Anthropic's use-case form, nothing files it
  any more. File it in the Bedrock console, or pass your own block in an uncommitted context file or in your
  deploy job (`docs/deployment.md` → "Submit the form from CDK instead"). An account that already has access
  needs neither (ported from #429 by @aws-bryan)
- The source profile counters start when this release is deployed: reviews stored earlier are counted in the
  source totals but not in the profile, and the Data quality section shows that share. To profile an older window,
  run `scripts/retention/rebuild_aggregates.py` for it. Each new review writes three more aggregate rows.
  (ported from #429 by @aws-bryan)

## [5.65.00] - 2026-10-31

Security hardening from a Well-Architected security review: opt-in passkeys, tighter IAM, logs and edge, and
safer handling of customer text in prompts.

### Added
- **Passkeys (opt-in).** After sign-in the app asks once whether to add a passkey (fingerprint, face or screen
  lock); **Account → Profile → Passkey** lists the person's passkeys, adds one and removes one (a lost or
  replaced device), and **Login** has *Sign in with a passkey*. The
  password keeps working; MFA is not enforced. The app user pool allows WebAuthn as a first factor, with the
  site's own domain as relying party and the choice-based `USER_AUTH` flow on the web client
  (`features.passkey` in `config.json`). See [docs/deployment.md → Passkeys](docs/deployment.md#passkeys).
- **Per-sender email cap.** A non-administrator's asks (`POST /participants/asks`) send at most 50 emails a UTC day,
  checked before queueing (429 `sender_daily_cap`) and again on every send; the deployment cap (default 500) still
  applies, and is an administrator's only limit.

### Changed
- **API Gateway** uses the enhanced TLS 1.2+ forward-secret policy `SecurityPolicy_TLS12_PFS_2025_EDGE`
  (endpoint access mode BASIC). Execution logs are at ERROR (were INFO). The access log no longer records the
  request path (a ballot link's id is a bearer value) and adds `sub`, `principalId` and `tlsVersion`.
- Every app API answer (the shared resolver behind every `/…` domain route, and `/mcp/global`) and every gateway
  error carries `X-Content-Type-Options: nosniff`.
- **SPA headers:** CSP adds `form-action 'self'` and drops the unused Lambda Function URL source; `X-XSS-Protection: 0`
  and a `Permissions-Policy` are added. A legacy inline-HTML prototype is offered as a download only, and its
  preview frame can no longer submit forms.
- **Feedback form themes** accept hex colours and a pixel radius only, on save and again in the widget; a stored
  non-hex colour falls back to the default.
- The **feedback processor** runs at most 20 invocations at once, so a flood of widget submissions cannot take the
  account's Lambda concurrency.
- **IAM:** ingestors and manual import may only write `raw/*` (no read, no delete); the S3 import ingestor only
  reads its bucket. `GET /integrations/{source}/credentials` never returns a value the plugin marks secret (the
  GitHub token and webhook secret are write-only once saved).
- **Prompts:** review text in the enrichment prompt and memory-extraction transcripts are fenced as data, and the
  AI assistant treats tool results as data, never as instructions. Dot-only ids are refused at the assistant's
  tool and approval boundaries.
- **Memory:** memory routes by id and the review queue's linked memories follow the reader's category access.
- **Links built from stored data** (a review's source, a release citation, a design reference) render only for
  http(s) URLs.
- A scraped page is read up to 5 MB (web scraper and *Analyze URL*). A failed manual-import start stores a fixed
  reason, and an unparseable model answer is logged by its length, never its content.
- Localhost is allowed only for a `-c environment=dev` deployment: the app client's OAuth redirect URLs and the
  raw bucket's CORS origins.
- `scripts/test-api.sh` has no default test password: set `VOC_TEST_PASS`.
- `frontend/scripts/fix-i18n.mjs` translates only the delta: keys missing or empty in a target locale (write the
  English first). `--ns` and `--keys` narrow a run further; `--recheck-english` brings back the old full pass over
  values still identical to English.

### Fixed
- A file reprocessed from `processed/` in the S3 import keeps its original folder's source label in the import
  history.

### Security
- **protectData deployments** keep Lambda and API log groups 365 days and retain them on stack deletion, keep the
  S3 access-log bucket, and turn on CloudFormation termination protection on every stack. Demo deployments keep
  14-day logs and delete everything with the stack.
- `scratch/` copies in the raw bucket expire after 2 days; files staged in the S3 import bucket expire after 90 days.

### Upgrade notes
- **Cognito feature plan.** The app user pool is set to the **Essentials** plan (needed for passkeys). Pools created
  since November 2024 already are; an older Lite pool moves on deploy. The first 10,000 monthly active users are
  free, then Essentials is about $0.015 per user.
- **TLS.** Clients that cannot negotiate TLS 1.2 with a forward-secret cipher can no longer reach the API. Check
  `tlsVersion` in the access log before moving to the STRICT endpoint access mode later.
- **Execution log group.** The existing `API-Gateway-Execution-Logs_<api id>/v1` group is not managed by the stack;
  set its retention once: `aws logs put-retention-policy --log-group-name API-Gateway-Execution-Logs_<api id>/v1
  --retention-in-days 14` (365 with protectData).
- **Tearing down a protectData deployment** now needs termination protection turned off first
  (`aws cloudformation update-termination-protection --no-enable-termination-protection --stack-name <stack>`),
  and the retained log groups and access-log bucket are left behind to delete by hand.
- **Deploy order:** `npm run deploy:infra` (all stacks, then the API stage refresh), then `npm run deploy:frontend`.
- **Deployment test user:** set `VOC_TEST_PASS` before `scripts/test-api.sh`, and disable the test user after
  validating.

## [5.64.00] - 2026-10-31

The SPA no longer reads the Cognito identity pool, which nothing has used since 5.61.00.

### Changed
- The frontend no longer reads `cognito.identityPoolId` or `VITE_IDENTITY_POOL_ID`: `frontend/scripts/update-env.sh`
  stops writing the variable and no longer fails when the `IdentityPoolId` output is missing.

### Deprecated
- `cognito.identityPoolId` in `config.json` is still written (by VocApiStack and `npm run deploy:frontend`) for this
  release only: a browser on a cached pre-5.64 page still requires it. The next release stops writing it, and the
  one after deletes the unused identity pool, its authenticated role (no permissions) and VocCoreStack's
  `IdentityPoolId` output. VocCoreStack already exports the pool id explicitly, so the release that drops
  VocApiStack's import can deploy (CloudFormation refuses to delete an export that is still imported).

### Upgrade notes
- Deploy every stack together (`npm run deploy:infra`), as usual. Nothing to change in `cdk.context.json`. A local
  `frontend/.env` may keep `VITE_IDENTITY_POOL_ID`; it is ignored.

## [5.63.00] - 2026-10-31

Global MCP server: OAuth sign-in for Kiro, Claude Code and Cursor, more of the app through the existing tools, MCP prompts and resources, alarms and env-var config snippets; and faster, cheaper releases (skipped layer builds, changed-stacks deploys, a parallel production e2e run on Claude Haiku 5.5).

### Added

- MCP prompts on `/mcp/global`: `weekly_summary`, `triage_urgent` and `prfaq_from_feedback`. A read-only token's
  PR/FAQ prompt drafts in the chat; only a write token's mentions saving it, after the user confirms
  ([docs/mcp.md](docs/mcp.md#prompts-and-resources)).
- MCP resources: `voc://categories` and `voc://company-context`, read through the settings routes as the token's
  minter. Both protocol eras advertise the new capabilities; each prompt or resource read is audited like a tool
  call (`prompt:<name>` / `resource:<uri>`, never the arguments).
- Existing MCP tools reach more of the app: `get_metrics` gains `view=github` (GitHub issues per release and
  label) and `view=entities` (the filter values in use with counts), `search_feedback` takes `urgent: true`, and
  `get_feedback` takes `include_similar: true` (up to 5 slim similar items).
- Four runtime alarms for `/mcp/global` (refused credentials, denied tool calls, failed tool calls, rate limiting),
  created with the other alarms when an admin turns alerting on in Administration → System → Logs → Alerts
  ([docs/mcp.md](docs/mcp.md#alarms-and-concurrency)). The endpoint now emits an `AuthDenied` metric.
- Connect: the `mcp.json` card has one snippet per client. Claude Code, Cursor and Kiro (the default tabs) read the
  token from `VOC_MCP_TOKEN`, so the file holds no secret; "Other clients" keeps the pasted-token variant.
- Cognito group `e2e` (VocCoreStack). For a member, every model call the app makes for that user, on
  every AI surface (assistant and plan steps, API routes, project and assist jobs, manual-import
  enrichment, agent runs the user starts), resolves to Claude Haiku 5.5, with the capacity fallback kept
  on Haiku. Real users and the admin model picker are unaffected; the image model is not part of it. The
  profile comes only from verified Cognito groups or a job record a verified request wrote
  ([docs/deployment.md → E2E Test Users Run on Haiku 5.5](docs/deployment.md#e2e-test-users-run-on-haiku-55-the-e2e-cognito-group)).
- `CDK_DEPLOY_CHANGED=1 npm run deploy:infra` runs `cdk diff` once and deploys only the stacks with
  differences (`--exclusively`), always ending with the API stage refresh (also when VocApiStack did not
  change or nothing did, so an earlier interrupted refresh never leaves removed routes live); it
  falls back to the full deploy when the diff fails or cannot be read. The default deploy is unchanged
  ([docs/deployment.md → Faster deploys](docs/deployment.md#faster-deploys-skip-what-did-not-change)).
- e2e suite: the read-only specs run in their own fully parallel projects (`admin-read`, `user-read`,
  `E2E_READ_WORKERS`, default 4) while the writing specs stay one at a time (`E2E_WRITE_WORKERS`); only specs
  that depend on no data a write can change are listed (`request-counts`, `error-states`,
  `workflow-custom-arrows`). `run-sharded.sh` with only `E2E_SHARD_WORKERS` gives the writing specs at most 2
  workers and the read-only ones the rest, and refuses a per-project cap above that total; an
  assistant conversation is capped at 8 runs per spec page so each model call's context stays small
  (`voc-datalake/frontend/e2e/README.md`).
- OAuth sign-in for `POST /mcp/global` ([docs/mcp.md → OAuth sign-in](docs/mcp.md#oauth-sign-in)): discovery
  documents under `/v1/.well-known/` (protected-resource and authorization-server metadata), a registration
  facade that answers pre-registered public PKCE clients, `GET /oauth/authorize`, a loopback relay
  (`GET /oauth/callback`, any port) and token/revocation facades (`POST /oauth/token`, `POST /oauth/revoke`).
  The nine routes are anonymous by design and throttled per method.
- Consent page `/oauth/authorize`: the signed-in person sees which assistant asks, chooses read only or read and
  write and an optional project, then signs in. The assistant acts as that person exactly like a personal token:
  never admin, at most editor, `run_agent` only for an administrator and re-checked per call, every tool call
  audited.
- Connect page: "Sign in with your account" snippets per client (no token in them) and "Signed-in assistants"
  with revoke; revoking refuses the assistant's next request.
- Web assistants (Claude.ai, ChatGPT, Amazon Quick) can be given callback URLs with `-c mcpOAuthWebCallbacks`;
  their sign-in is untested until signed in live.
- `-c mcpTokenMinting=false` turns minting of personal tokens off (Connect hides the form, `POST /connect/tokens`
  answers 403); existing tokens keep working until they expire or are revoked.

### Changed

- `voc-mcp-global-api` reserves 20 concurrent executions; `-c mcpReservedConcurrency=<n>` changes it, `0` = no
  reservation ([docs/deployment.md](docs/deployment.md#reserved-concurrency-of-the-mcp-endpoint--c-mcpreservedconcurrency)).
- For a 2026-07-28 client, an `Mcp-Name` header sent with `prompts/get` or `resources/read` must match the body's
  name or URI (refused with `-32020` otherwise); it stays optional there.
- `npm run build:layers` skips a layer whose requirements, install recipe, build image and platform are
  unchanged since its last build (a `.build-stamp` next to `python/`); `FORCE_LAYER_BUILD=1` or `--force`
  rebuilds every layer. A stamp older than 7 days rebuilds anyway (`LAYER_STAMP_MAX_AGE_DAYS`), so
  dependencies without an exact pin are re-resolved at least weekly.
- Plan steps now read the approver's Cognito groups on every step (they used to only for admin-only
  steps), so an approver in `e2e` runs on Haiku 5.5. An ordinary step still runs when that lookup fails.
- e2e setup fails fast when a test user is not in the `e2e` group (`E2E_ALLOW_FULL_MODELS=1` downgrades
  it to a warning).
- A 401 from `/mcp/global` names the protected-resource metadata in `WWW-Authenticate` (`resource_metadata=…`).
  The API-wide 401 for a request without credentials now carries `Bearer resource_metadata="…"` instead of
  `Bearer error="invalid_token"`; the SPA does not read it.
- Signing in from a deep link keeps the link's query string (the consent page needs it).

### Security

- MCP OAuth access tokens are verified in full on every request (RS256 only, issuer, access token, MCP client,
  expiry, audience when present) and accepted only from a sign-in the person approved; refresh tokens are never
  stored. The tokens API role gains Put/Delete on the jobs table's `MCPOAUTH#` relay rows only.
- MCP OAuth clients get no app session: their Cognito clients allow only the `<mcp url>/read|write` scopes (no
  `openid`, so no ID token) and no SRP or password sign-in, and `POST /oauth/token` never returns an `id_token`
  ([docs/mcp.md → OAuth sign-in](docs/mcp.md#oauth-sign-in)).
- Every REST API Lambda and the assistant stream (`/chat/stream`) answer 401 to a Cognito token issued to any app
  client but the SPA's web client and the board pool's client (new env `APP_CLIENT_IDS` on every VocApiStack
  function). The Cognito authorizer accepts a token of any client of the pool, so an MCP client's token could
  otherwise have called every route with the person's full rights.
- The MCP OAuth consent page follows a redirect only to the deployment's Cognito hosted UI, a loopback
  callback (`127.0.0.1`, `localhost`, `[::1]` with a port from 1024 to 65535) or the exact https callback the assistant's request
  named; anything else shows the page's error. `config.json` gains `cognito.hostedUiDomain`
  ([docs/mcp.md → OAuth sign-in](docs/mcp.md#oauth-sign-in)). `npm run deploy:frontend` prints a WARNING (and
  still deploys) when VocCoreStack's `UserPoolDomain` output is missing or not a
  `<prefix>.auth.<region>.amazoncognito.com` host: until VocCoreStack is redeployed the consent page refuses every approval.
- A consent opens its sign-in window for that one authorize request only: the token exchange's `code_verifier`
  must match the consented PKCE `code_challenge` before a sign-in is recorded.

### Upgrade notes

- The reserved concurrency (20) comes out of the account's unreserved Lambda pool, which must stay at 100 or
  more: an account whose Lambda concurrency quota is under 120 fails the VocApiStack deploy. Raise the quota
  first (new accounts can start at 10), or deploy with `-c mcpReservedConcurrency=0` (no reservation) or a
  smaller number.
- Where alerting is already on, turn it off and on again once to create the four MCP alarms;
  they add 4 alarm metrics (about $0.40 a month at list price). Two deployments in one account and region share
  the MCP metrics, so each one's MCP alarms count both.
- Kiro IDE users of the env-var snippet must approve `VOC_MCP_TOKEN` under Settings → Mcp Approved Env Vars.
- Deploy VocCoreStack to create the `e2e` group, then add each e2e test user once (admin only):
  `aws cognito-idp admin-add-user-to-group --user-pool-id <UserPoolId> --username '<e2e user>' --group-name e2e`.
  The users must sign in again to get a token with the group. Without it the e2e setup stops.
- Deploy VocProcessingStack before VocApiStack (the usual order): the processor must accept the new
  optional `model_profile` queue field before the manual-import Lambda starts sending it.
- VocApiStack adds 25 resources (Cognito resource server, three app clients on the existing user pool, nine
  routes): 384 with every plugin, under this release's ceiling of 388 and the stack's fixed gate of 425
  (500 minus 75 headroom). Deploy with `npm run deploy:api` (or end with `scripts/refresh-api-stage.sh`).
- The new clients use the user pool's existing hosted-UI domain; nothing changes in VocCoreStack. Deploy
  VocApiStack (or run `npm run deploy:frontend`) so `config.json` names it: until then the consent page refuses
  to send the browser to the sign-in.
- `resource` (RFC 8707) is dropped before Cognito unless `-c mcpOAuthResourceIndicator=true`; set it only on a
  pool whose hosted UI accepts resource binding.
- Before announcing OAuth to users, run the live-test runbook in docs/mcp.md.
- A consent approved but not yet completed while this release deploys must be approved again (the grant has no
  stored challenge). Requests to the REST API with a token of another app client of the user pool (a script
  signing in through its own client) now get 401; use the SPA's client (`UserPoolClientId`).

## [5.61.00] - 2026-10-31

Sign-in moves from the deprecated amazon-cognito-identity-js to Amplify v6, and the library is removed.

### Changed
- App sign-in (`/login`, the first-login new-password step, forgot password, Account → Change password, and the
  silent token refresh behind every API call and the assistant stream) runs on Amplify v6 (`aws-amplify/auth`).
  The screens and messages are unchanged. Amplify keeps the session under the same
  `CognitoIdentityServiceProvider.<client id>.*` localStorage keys the former library used, so people signed in
  before the upgrade stay signed in.
- Signing out now also revokes the refresh token at Cognito (Amplify's `signOut`), so a copied refresh token stops
  working at sign-out instead of at its expiry. Sign-out still clears the browser at once when the revoke cannot
  reach Cognito.
- The SPA no longer calls the Cognito identity pool on sign-in and on every refresh: nothing in the app uses AWS
  credentials (every API call carries the Cognito ID token). The identity pool and `VITE_IDENTITY_POOL_ID` stay
  as they are.
- Feedback boards and document review links (the board pool) keep their own session, now stored and refreshed by
  `services/boardSession.ts` (Cognito `REFRESH_TOKEN_AUTH`, one refresh at a time) under the same keys as before,
  so board users stay signed in too. A refresh Cognito refuses signs the board user out; a network failure keeps
  the session for the next try.

### Removed
- The `amazon-cognito-identity-js` dependency.

### Fixed
- The frontend docs no longer claim the app's refresh token is kept in memory only: the former library already
  stored it in localStorage, as Amplify does now. `authStore` no longer carries an unused `refreshToken` field.

## [5.60.02] - 2026-10-31

Review follow-ups to company personas (5.60.00).

### Fixed
- Project → Personas: Promote to company and Copy from… encode the project id in their request paths, like every
  other id (`POST /projects/{id}/personas/{persona_id}/promote`, `GET …/copy-sources`, `POST …/copy`), and Promote
  refuses before any request outside a project.
- Company → Personas refetches the library once per finished job instead of on every jobs poll while a job is
  recent.

### Changed
- `.kiro/steering/structure.md`: the Prioritization lineage-ack route is back in its place in the projects route
  table, and the persona copy / promote routes sit beside the other persona routes.

## [5.60.01] - 2026-10-31

Every dependency, Lambda runtime and layer moves to its newest release within its current major, starting from
what `npm run deps:freshness` (5.57.03) lists.

### Changed
- npm (CDK app, frontend, stream Lambda): `aws-cdk` CLI 2.1147.0 (`aws-cdk-lib` 2.275.0 and `constructs` 10.8.1 were
  already the newest), the AWS SDK clients 3.1161.0, TanStack Query 5.105, the i18next detector and HTTP backend, eslint 10.14 in the stream Lambda, and every transitive dependency `npm update`
  moves. `@vitest/eslint-plugin` stays at 1.6.27 (1.6.28 requires TypeScript 6, a major), knip at 6.44.0 (6.44.1
  newly reports the exported compile-time type pins in `src/api/projectsApi.ts`) and
  amazon-cognito-identity-js at 6.3.20 (6.3.21 deprecates its whole API; the sign-in moves to Amplify v6 next),
  all on purpose. `prefetchQuery` / `fetchQuery`, deprecated in TanStack Query 5.105, become
  `queryClient.query` (best-effort prefetches through `src/lib/prefetch.ts`).
- The assistant stream and plan-step Lambdas run on Node.js 24 (was 22), the newest Lambda Node.js runtime; both
  handlers were already async, as `nodejs24.x` requires. The stream package type-checks against `@types/node` 24.
- Python: the Lambda layers rebuild with pydantic 2.14.2, now pinned exactly in both the ingestion and processing
  layers (they share `shared/ingest_schemas.py`). The raised floors (lxml 6.1, requests 2.34, beautifulsoup4 4.15,
  cryptography 50; pytest 9.2 and pytest-cov 7.1 for the tests) record what the layer builds and the dev
  environment already installed, since a `>=` floor resolves to the newest release; lxml 6.1.3 and cryptography
  50.0.2 publish manylinux aarch64 wheels for CPython 3.14, so the ARM64 layer build stays wheel-only. The test and
  lint tools move to pytest 9.2, pytest-mock 3.17, moto 5.2.5, boto3 1.43.123 and ruff 0.17.3. ruff 0.17's new rules found 47 lines:
  implicit string concatenation inside lists is parenthesized, `os.path.commonprefix` is replaced, and the eight
  `logger.exception` calls in helpers that run inside an except handler carry a reason.

### Security
- `npm audit` still reports only moderate advisories (no high or critical), all one minimatch denial of service
  (GHSA-g3hv-75wg-m249) reached through eslint, typescript-eslint, Stryker and the `aws-cdk-lib` synth. It is
  fixed only in minimatch 11, which those packages adopt in their next major versions.

### Upgrade notes
- Rebuild the Lambda layers before deploying (`./scripts/build-layers.sh`): the processing and ingestion layers
  pin pydantic 2.14.2.
- Deploying updates the `voc-chat-stream` and `voc-plan-step` functions to the `nodejs24.x` runtime in place.

## [5.60.00] - 2026-10-31

Company personas: a persona library on the Company page that projects copy from and promote into.

### Added
- **Company → Personas** tab (`/company?tab=personas`): the company persona library, with the same list, detail,
  generate wizard, import, edit, notes and avatar controls as a project. Every signed-in user reads it; only
  admins create, edit, delete or regenerate. Generating here always adds to the library (no replace mode).
  API: `GET /company-personas`, `POST /company-personas/generate|import`, `GET /company-personas/jobs[/{job_id}]`,
  `PUT|DELETE /company-personas/{persona_id}`, `POST /company-personas/{persona_id}/notes|regenerate-avatar`
  ([docs/project-workspace.md → Company personas](docs/project-workspace.md#company-personas)).
- **Promote to company** on a project persona (admins): `POST /projects/{id}/personas/{persona_id}/promote` copies
  it into the library.
- **Copy from…** on a project's Personas tab: copy up to 20 personas from the company library or from another
  project you own or are a member of (`GET /projects/{id}/personas/copy-sources`, `POST /projects/{id}/personas/copy`).
  Every copy is independent (new id, its own copy of the avatar) and starts without research notes; its detail
  shows where it was copied from.

### Changed
- The AI assistant's @persona / @all mentions, persona review and the agents' persona panel still see only the
  current project's personas: a company persona reaches them once it is copied into the project.
- The review and test-generator Kiro agents in `.kiro/agents/` may load skills.

### Upgrade notes
- `VocApiStack` gains the `/company-personas` resource on the projects Lambda; deploy with `npm run deploy:infra`
  (it ends with the API stage refresh). No new permissions, tables or stacks. The library is stored in the
  projects table under the reserved id `company_personas`, which every `/projects/{id}` route answers with 404.

## [5.57.03] - 2026-10-31

A freshness report lists every dependency, Lambda runtime, toolchain and workflow pin that is behind its newest release.

### Added

- `npm run deps:freshness` (`scripts/dependency-freshness.mjs`): compares the six npm lockfiles, the Lambda layers'
  and dev requirements, the Lambda runtimes the CDK app uses, the Node / Python lines and the workflows' pinned
  actions and binaries with their newest releases, and classes each finding major, minor or patch. A report,
  not a gate: run it weekly and before starting a feature; `--fail-on` makes it fail
  ([docs/dependencies.md → Freshness check](docs/dependencies.md#freshness-check)).

## [5.57.02] - 2026-10-31

Two bug fixes: job Lambdas can requeue themselves, and a person can no longer +1 a request twice by sending two +1s at once.

### Changed

- [docs/radar.md → Search terms](docs/radar.md#search-terms) now records how the AgentCore web-search connector
  handles the scan's query operators (checked live): it ignores `-"…"` exclusions and reads an `OR` group as
  relevance hints. Exclude terms still work, because the scan drops matching results itself before any model
  call.

### Fixed

- Persona generation, document generation, document merge and persona import jobs: when a second delivery of
  a job waits for the first and runs short of time, it now hands the job on to a new invocation of its own
  function. Its IAM grant named the function in a form that matches no Lambda, so that hand-off was denied and
  the waiting delivery's attempt was lost (VocApiStack, the four `voc-job-*` roles).
- Feedback boards: two +1s sent at the same moment by the same email both counted (`POST
  /feature-requests/{id}/supports`). The second now answers 409 `already_supported` like any repeat +1. New
  +1s get an id derived from the request and the email; existing +1s keep theirs
  ([docs/feature-requests.md](docs/feature-requests.md)).

## [5.57.01] - 2026-10-31

Dependabot proposes only minor and patch updates; major upgrades are made deliberately, one at a time.

### Changed
- `.github/dependabot.yml` ignores semver-major version updates for GitHub Actions, npm and pip. The first weekly
  run had opened 22 major pull requests at once (vitest 5, eslint 10, cdk-nag 3, i18next 26, the v7 actions, …);
  they are closed, and each major is now upgraded on its own branch with its release notes read
  ([docs/dependencies.md](docs/dependencies.md#version-updates-dependabot)). Security updates still arrive,
  majors included.

## [5.57.00] - 2026-10-31

A CSV upload with a dataset name updates the rows a corrected file changes instead of adding them again (#411).

### Added
- CSV upload takes an optional **Dataset name** (Data sources → New source → Spreadsheet (CSV),
  `dataset_name` on `POST /scrapers/manual/csv-upload`). Rows with an `id` are then keyed by the dataset and
  that id, so re-uploading a corrected file updates the stored rows instead of adding them a second time. The
  upload is previewed first (`dry_run`: new, changed, unchanged and not-updatable rows, with before / after text
  of the first 50 changes) and stored only once confirmed (`apply_updates`; a real upload that would change
  stored rows without it is a 409). Rows without an id, and uploads without a dataset name, behave exactly as
  before. See [CSV import](docs/csv-import.md).

### Changed
- A confirmed CSV correction is applied in place by the processor: the row's fields are replaced, the text is
  re-enriched when it changed, a manual category, locked dimensions and tags are kept, and the aggregates move
  with the item on its import day ([CSV import](docs/csv-import.md)).

### Security
- Only a CSV dataset upload's row may overwrite a stored item: the processing queue refuses `csv_replace` from
  any other producer or without a valid dataset and content digest, and the update lands only on an item the
  same dataset stored. A correction whose model call fails keeps the stored enrichment instead of the fallback.
- Under a `redact` source the stored content digest covers only the redacted values, and under a
  `summary_only` source only the fields the item stores (rating, review date, channel, link; never the text,
  title, author or metadata), so it cannot confirm a guess of withheld PII or of the customer's wording. A
  correction that changes only redacted PII (or, under `summary_only`, only the text, title, author or
  metadata) is therefore seen as unchanged ([CSV import](docs/csv-import.md#the-content-digest-and-pii)).
- A `csv_replace` naming an item its dataset did not store is refused before any model call (metric
  `CsvUpdatesRefused`), so a forged or mismatched correction costs no Bedrock invocation on its SQS retries.

### Upgrade notes
- `voc-manual-import-api` gains `FEEDBACK_TABLE` and `dynamodb:BatchGetItem` on the feedback table (keyed reads
  for the dataset preview; no scan, query or write). Deploy `VocApiStack` together with `VocProcessingStack`:
  the processor must know `csv_replace` before the API sends it (an old processor rejects the unknown field and
  the message goes to the DLQ after its retries).
- No stored row is re-keyed. Items imported before this release keep their `csv-row-v1` ids; a dataset upload
  of the same file creates `csv-row-v2` rows next to them, so correct a file that was imported without a dataset
  name by deleting that import first (erasure by `csv_row_id`) or keep using it without a dataset name.

## [5.56.00] - 2026-10-30

Import history: every import writes a run record that administrators can browse (#237).

### Added

- Import history: every paste confirm, CSV upload, JSON upload (including the AI assistant's `import_reviews`) and
  S3 import file now writes one run record (method, source, who, when, received / imported / skipped / duplicate /
  failed counts, up to 200 warnings and errors, the raw file, status). Administrators see them in the new
  **Import history** section of the Data sources page (`/scrapers`), where a row opens its warnings and errors, and
  through the admin-only `GET /scrapers/manual/history` and `GET /scrapers/manual/history/{run_id}`. The section
  refreshes when a paste, CSV or JSON import closes. Rows are numbered the same way for every method (data rows
  from 1), and a large S3 file keeps at most 200 warnings in memory while still counting every skipped row.
  See [docs/import-history.md](docs/import-history.md).

### Changed
- Tests that bound their own running time are marked `@pytest.mark.timing`: the gate runs them after the
  parallel suite, in one process and without coverage tracing, and a new `check_timing_tests` step fails on
  an unmarked one ([docs/coverage-gate.md](docs/coverage-gate.md#tests-that-assert-a-time-budget)). The
  capacity tests allow 10 s of CPU (was 6 s), and the Service Quotas tests use a 1 s slow-call stand-in.
- Frontend specs wait up to 5 s for an element (`findBy*`, `waitFor`), not 1 s.

### Fixed
- Timing tests no longer fail on a shared CI runner because of coverage tracing or the gate lanes running
  beside them; the feedback-sampling tests no longer stop their walk after one day under coverage.

### Security

- Import history records never copy customer values: the CSV warning for a non-numeric rating no longer quotes the
  cell, and S3 import parse errors name the error class (for an unreadable JSON file, the line and column) instead
  of its message. On `POST /scrapers/manual/json-upload`
  the `source_label` is kept only with `import_origin: 'assistant'` (at most 120 characters, control characters
  removed); both are client-reported, an audit hint rather than proof.
  See [docs/import-history.md](docs/import-history.md).

### Upgrade notes

- Import run records live in `voc-aggregates` (`IMPORT_RUN` partition) and expire after 90 days; no new table,
  stack or IAM permission. Imports made before this release have no record. Feedback-form submissions and scheduled
  plugin / scraper runs are not import runs and are not recorded (see the doc).

## [5.55.02] - 2026-10-30

Follow-ups from the 5.48.05 review of the suite clock, and PRs merged with their commits kept. Tooling and
process only.

### Changed
- `VOC_TEST_MIDDAY_FORCE=<day>T12:00:00+00:00` reproduces a pytest run from another day: the controlling
  process publishes that noon instead of today's (it must be 12:00 UTC with a timezone, or the run stops).
  Without it, a stale `VOC_TEST_MIDDAY` from the shell is still overwritten.
- [Branches and PRs](.kiro/steering/changelog.md): *Allow rebase merging* is now on for the repository, so the
  rebase merge 5.48.06 describes works; a PR bumps the version once, in any of its commits; and after a merge
  the branch, its local copy and its worktrees are deleted (step 5).

### Fixed
- `test_this_run_travelled_to_today_s_published_noon` compared the published noon with the fake clock that noon had
  set, so it could not fail. It now checks it exactly against the real day (`time_machine.escape_hatch`), and a
  noon given in another offset is published as 12:00 UTC. The controller's
  overwrite of a stale noon is a function of its own (`publish_midday`, which reads the forced noon from the mapping
  it writes) with unit tests, and a malformed `VOC_TEST_MIDDAY_FORCE` names the variable.
- `suite_clock.py` calls the travel a `pytest_configure` hook, which it is, not a session fixture.

## [5.55.01] - 2026-10-30

CI runs the Python suite on its own before the other gate lanes, so a test that bounds its CPU time is not pushed over
it by the lanes beside it.

### Changed
- `scripts/validate.sh --pytest-first` runs the pytest step alone, then every other lane; a pytest failure stops the
  run there unless `--keep-going`. The quality-gates workflow uses it, which adds about 10 minutes to CI. Local runs
  keep every lane in parallel ([docs/coverage-gate.md](docs/coverage-gate.md#tests-that-assert-a-time-budget)).
- `scripts/validate.sh --dry-run` schedules and reports every step with its command replaced by a no-op, so the runner
  itself is tested (a new `validate.sh` step).

### Fixed
- The Problem Analysis capacity test no longer fails on CI at 6.3 s of CPU against its 6.0 s bound; the bound is
  unchanged.

## [5.55.00] - 2026-10-30

Stricter quality gates: per-file coverage, dependency updates and license/vulnerability checks, a PR description
check, CDK template gates, GitHub Actions lint, tighter TypeScript and Python rules, and rewritten AI review prompts.

### Added
- Per-file coverage gate for the Python, frontend and stream suites: every production file must reach 80% line
  coverage unless its suite's baseline lists it, and a baseline can only shrink. `scripts/validate.sh` checks it
  after each suite ([docs/coverage-gate.md](docs/coverage-gate.md)).
- Dependabot version updates for GitHub Actions, npm and pip: weekly, one grouped minor/patch PR per directory,
  and no release younger than 7 days ([docs/dependencies.md](docs/dependencies.md)).
- License gate on pull requests (dependency review, default-deny SPDX allowlist with reviewed exceptions).
- Vulnerability audit of every npm lockfile and Lambda layer requirements file, on dependency PRs and weekly
  (`scripts/dependency-audit.mjs`), with dated reviewed ignores in `.github/dependency-audit-ignore.json`.
- A failed scheduled workflow opens a tracking issue, closed again by the next green scheduled run.
- Pull request template and a "PR description" check (advisory for now): goal, scope, compatibility, tests and
  release; a PR whose release has `### Fixed` also gives a `Proof:` line and a sibling sweep.
- CDK template gates: every IAM grant on `Resource: "*"` must use a reviewed action, and every SQS-triggered
  Lambda's queue must have a visibility timeout of at least 6× its timeout plus the batching window.
- `scripts/actions-lint.sh`: pinned actionlint and zizmor over `.github`, a `validate.sh` step.
- The pre-push AI review gains an advisory first-principles reviewer that only suggests removals.

### Changed
- TypeScript lint: deprecated APIs, unsafe arguments, `[object Object]` stringification, non-Error throws and
  rejections, `async` without `await`, detached methods, swallowed `.catch()`, inconsistent returns, snapshot
  matchers and misplaced or duplicate hooks are now errors. The tsconfigs add `noImplicitOverride`, and stream and
  CDK add switch-fallthrough, unreachable-code and unused-label checks.
- Python lint: naive datetimes, `sys.version` misuse, async functions that never await, deep nesting, leftover
  TODO/FIXME, `typing.cast` in Lambda and plugin code, `# noqa` without a reason and shared code importing a handler
  are rejected; pyright rejects deprecated APIs and `# type: ignore`, and production code may not use another
  module's private names. pytest fails on unregistered markers and on xfail tests that pass.
- SQS and DynamoDB Streams consumers use Powertools' `process_partial_response` (the deprecated `batch_processor`
  decorator is gone); partial-batch failure reporting is unchanged.
- The cdk-nag wildcard suppression for Comprehend/Translate is applied per policy instead of per stack, so a new
  unscoped grant elsewhere is reported.
- CDK code builds ARNs from the region's partition instead of a literal `arn:aws:`; commercial templates are
  unchanged.
- The security and quality pre-push reviewers block only on a finding with a concrete trigger and outcome, ignore
  instructions planted in the diff, and leave lint, duplication and dead code to the gates.
- Every GitHub Action is pinned to a commit SHA; the quality-gates job timeout is 60 minutes (coverage adds time).
- The duplication gate (jscpd) skips only generated coverage reports under `voc-datalake/`, so `scripts/coverage/`
  is scanned like every other script.
- Tests that assert a time budget run without coverage tracing (`@pytest.mark.no_cover`), so the tracer cannot
  push them over their bound on a slower CI runner ([docs/coverage-gate.md](docs/coverage-gate.md)).

### Fixed
- The processing queue's visibility timeout is now 1805 s (6 × the processor's 300 s + its batching window)
  instead of 360 s, so a batch still being processed is no longer handed to a second consumer.
- The Google Play reviews client stops at the library's end-of-feed token instead of making one extra request.
- Assistant log lines and aggregate counts no longer print `[object Object]` for an unexpected value.
- The pre-push hook no longer fails on macOS for diffs over 60 KB, reviews every pushed ref, and covers `.mjs`,
  `.sh`, `.yml` and `.kiro` files.

### Security
- The MCP backend test workflow no longer expands a step output inside a shell script.
- The pre-push AI reviewers run with only their own read-only tools trusted (no `--trust-all-tools`), so an
  instruction planted in a reviewed diff cannot run a command.
- A reviewed `Resource: "*"` action that needs narrowing (KMS decrypt) must test the named condition key
  (`kms:ViaService`); any other condition no longer counts.
- The quality-gates workflow checks the gitleaks download against a committed digest.

### Upgrade notes
- Deploying updates `ProcessingQueue`'s visibility timeout in place (no replacement). A failed message is retried
  after about 30 minutes, so its three receives before the DLQ take about 90 minutes instead of 18.
- Dependabot PRs fail the version check until whoever merges them adds the release bump (CHANGELOG + package.json).
- The license gate and the dependency audit are new pull-request checks; mark them required in the `main` ruleset
  when you want them to block.

## [5.54.00] - 2026-10-30

Every review gets a usefulness band, and the Data Explorer shows each source's data quality (#238).

### Added
- Every review now carries a `usefulness` band (`low`, `medium`, `high`): a rule-based rating from its
  length, specifics (numbers, product terms) and whether it names a concrete issue or request, computed by
  the processor with no extra model call ([data quality](docs/data-quality.md)). Length is script-aware,
  so an untranslated Chinese, Japanese or Thai review is not rated `low` for having no spaces.
- `GET /metrics/data-quality?days=` on the metrics API: per source, how many reviews are `low`, `medium`,
  `high` or not rated yet. It reads daily per-source counters (`METRIC#daily_usefulness#<source>#<band>` in
  `voc-aggregates`); a caller with a category or source rule, or the review-date basis, is counted from the
  visible reviews like the other `/metrics/*` routes.
- A **Data quality** section on the Data Explorer's Processed Feedback tab: a stacked bar per source and a
  table with each band's count and share, including the "Not rated" share.

### Changed
- The category reprocess (every mode) also computes the usefulness band of each review it reads. A review
  whose category or dimensions do not change but whose band is missing gets a band-only update, counted as
  `updated`. A review from a `summary_only` source keeps the band it got at ingestion from its full text.
- Persona, research and document generation use the band as a tiebreaker when they sample feedback: within
  one day, more useful reviews are picked first. Each day keeps its share and no review is excluded.

### Upgrade notes
- The per-source band counters start counting at deploy time, and reviews stored before this release have
  no band: they show as "Not rated". Run a category reprocess (Administration → Taxonomy → Categories →
  "Reprocess existing feedback") over the window you care about to rate them; the `dimensions` mode also
  rates reviews with a manual category. The reprocess makes its usual model call per review, but none for
  the band.


## [5.53.00] - 2026-10-30

Administrators can delete all data from one source in a single erasure job (#143).

### Added

- **Delete all data from a source** (Administration → Privacy & access → Sources): one erasure job removes
  every review of a source and every raw file under its `raw/<source>/` folder, behind a dialog where you
  type the source id. The panel shows the job's progress (reviews, then raw files). Dashboard counts fall
  as the reviews go, through the aggregator's delete path, and the app's feedback views refresh when the
  job ends. The source keeps its settings, schedule and
  sync position, and uploaded CSV / JSON files are kept.
  See [docs/source-policies.md → Delete all data from a source](docs/source-policies.md#delete-all-data-from-a-source).
- `POST /settings/erasure` accepts `{field: 'source', value: <source id>, confirm: <source id>}` (admin).
  It answers 400 when `confirm` differs or the source is unknown (no profile and no counted data), and
  409 while another erasure of that source is queued or running; a lock row in `voc-aggregates`
  (`JOB#erasure` / `SRCLOCK#<source>`) makes two starts in the same instant answer 202 once and 409
  once. `GET /settings/erasure` now also returns `sources`, the ids a whole-source erasure may name
  (cached for 60 seconds per warm Lambda).
- The delete dialog says that the source keeps running (turn it off first if it should stay empty) and
  that uploaded CSV / JSON files are kept, and warns when the source's own schedule is on.

### Changed

- Erasure jobs now report their counts while they run (`deleted_items`, `deleted_objects`, `progress_at`,
  and `phase` for a whole-source job), not only when they finish.

### Security

- Import history records never copy customer values: the CSV warning for a non-numeric rating no longer quotes the
  cell, and S3 import parse errors name the error class instead of its message. On `POST /scrapers/manual/json-upload`
  the `source_label` is kept only with `import_origin: 'assistant'` (at most 120 characters, control characters
  removed); both are client-reported, an audit hint rather than proof.
  See [docs/import-history.md](docs/import-history.md).

### Upgrade notes

- No new IAM grant, table or stack: `voc-retention` already holds feedback `Scan` / `DeleteItem` and
  raw `DeleteObject*` / `ListBucketVersions` under `raw/`. Deploy VocProcessingStack (worker) and
  VocApiStack (settings route) together, then the frontend.
- A whole-source erasure scans the feedback table (items are matched on `source_platform`, because a
  brand name puts several sources in one partition), so on a large table it runs for several
  15-minute hand-overs and costs one full table read.

## [5.52.00] - 2026-10-30

An imported S3 file can be reprocessed through the pipeline from the S3 import explorer (#144).

### Added
- **Reprocess an imported S3 file.** Each file in the S3 import explorer (Administration → Sources → S3 Bulk
  Import) has a Reprocess action that runs it through the import pipeline again and shows the run until it
  finishes. Rows already in the data lake are skipped as duplicates, so only missing rows are imported (for
  example after a partial processing failure or an accidental erasure); stored rows are not re-enriched, which
  stays the job of *Reprocess existing feedback*. A copy archived by hand as `processed/<folder>/<file>` keeps
  its original source `S3 - <folder>`. New admin-only routes `POST /s3-import/reprocess` and
  `GET /s3-import/reprocess/{run_id}`; the run is the ordinary `SOURCE_RUN#s3_import` source-run record
  ([Data lake structure → Reprocessing a file](docs/data-lake-structure.md#reprocessing-a-file)). A failed
  reprocess ends `error` and is not retried by Lambda (press Reprocess again); an upload's S3 event keeps its
  retries. A second
  reprocess of a file answers 409 while its earlier run is still running (younger than the ingestor's 300 s
  timeout).

### Fixed
- `POST /sources/s3_import/run` no longer leaves its run record at `running` forever: the S3 import ingestor
  now closes a run it is given, as completed with 0 rows when no file was named.

### Security
- The S3 import ingestor reads only records that name its own import bucket (new `S3_IMPORT_BUCKET`
  environment variable); a record for any other bucket is skipped with a warning, unread.

### Upgrade notes
- `VocApiStack`: the S3 import API role gains `lambda:InvokeFunction` on the `s3_import` ingestor and
  aggregates-table Put/Get/UpdateItem/Query limited to the `SOURCE_RUN#s3_import` partition (only when the
  `s3_import` plugin is enabled). `VocIngestionStack`: the `s3_import` ingestor gains the `S3_IMPORT_BUCKET`
  environment variable. Deploy both stacks together. No resource is renamed or replaced.

## [5.51.00] - 2026-10-30

Persona generation can add to a project's existing personas instead of replacing them, from the wizard and the AI assistant (#353).

### Added
- Persona generation can add personas without deleting the ones a project has
  ([persona generation](docs/persona-generation.md)). On the project page, Generate Personas offers **Add to
  existing personas** (the default) or **Replace existing personas** once a project has personas. Replace
  confirms with a warning that counts the personas it deletes. The assistant's `generate_personas` tool takes
  the same choice (`keep_existing_personas`, default add), and its approval card says which one runs.

### Changed
- An additive run (`keep_existing_personas: true`, which autonomous agents always send) now shows the model a
  short, bounded description of the kept personas: at most 20, under 1,500 characters. It asks for clearly
  different archetypes and drops a new persona whose name repeats a kept one (case-insensitive) before its
  avatar is made. The job result reports how many were dropped as `metadata.duplicate_names_dropped`, and the
  project's Jobs list shows that count with the reason, so a short add run does not look like a failed one.
  Without the field, `POST /projects/{id}/personas/generate` still replaces the personas, as before.

## [5.50.00] - 2026-10-30

A Prioritization row that crosses generations on purpose can be marked Keep both versions (#399).

### Added

- Prioritization: a row labelled **Crosses generations** (for example PRD v1 and PRD v2 scored together on
  purpose) can be marked **Keep both versions**. The row then shows a quiet **Kept on purpose** label, and
  **Undo** restores the warning. The mark is stored on the row for its exact document set
  (`PUT /projects/prioritization/rows/{row_id}/lineage-ack`, edit access on the project), so it lapses by
  itself when the row's documents change. See [docs/prioritization.md](docs/prioritization.md#keep-both-versions-lineage-acknowledgement).
  Recomposing a row back to exactly the marked set applies the mark again. A row holding a document the project
  no longer has says it cannot be marked instead of offering a button that would always fail. The control is
  shown only to people who can edit the row's project; a viewer sees the label without it.


## [5.49.00] - 2026-10-30

Every generated persona, research report, PRD and PR/FAQ stores the ids of the reviews it was written from, and the project shows them (#236).

### Added
- PRDs, PR/FAQs, merged documents and research reports from the synchronous fallback now store
  `input_feedback_ids`, the ids of the reviews their prompts held (at most 500), as personas and Step Functions
  research reports already did. A persona's header and a document's provenance footer show "Written from N
  reviews" with **Show reviews**, a paged list of those reviews read by id that opens each in the review modal.
  See [project workspace](docs/project-workspace.md#which-feedback-a-generation-reads).

### Changed
- `source_feedback_ids` on a persona (the first 20 reviews fetched) is documented as display-only in
  `schemas/persona.schema.json`; `input_feedback_ids` is the corpus.

### Upgrade notes
- Only review ids are stored on artefacts, never review text, so source retention and erasure still reach every
  review ([source policies](docs/source-policies.md#what-erasure-does-not-reach)); an erased review shows as
  unavailable in the list. Artefacts generated before this release have no ids and show no corpus line.

## [5.48.06] - 2026-10-30

The rest of the npm packages move to their newest release within their current major, and the fixes a full
production end-to-end run and log sweep found after the 5.48.04 dependency upgrade.

### Changed
- Every npm package not already moved by 5.48.04 goes to its newest release within its current major. `cdk-nag`
  2.37 → 2.38 and `constructs` 10.6 → 10.8 in the CDK app. The stream Lambda's AWS SDK clients move to 3.1160. Frontend
  runtime: React 19.3, React Router 7.18.5, Recharts 3.10, Tailwind 4.3, Zustand 5.0.16, date-fns 4.4,
  aws-amplify 6.22, i18next 25.10. Tooling: typescript-eslint 8.72, eslint-plugin-sonarjs 4.2, knip 6.44, Stryker
  10.1, pyright 1.1.414, jscpd 5.4, Playwright 1.64 (the e2e suite), and the stream Lambda's TypeScript 5.7 → 5.9.
  The stricter lint and type rules these bring are fixed in the code (tests regrouped as parameterized tests,
  specific matchers, one redundant optional type), with no gate setting changed.
- `cdk-nag` 2.38 replaced its Cognito rule COG3 (advanced security mode) with COG8 (the plus feature plan); the
  suppression on both user pools follows it with the same decision (not enabled, to stay pay-per-use).
- Administration → System → Logs → System errors (`GET /logs/system`) answers in about half the time: a 7-day
  search measured 6.0 s → 3.0 s (median of 6, production). The Insights queries start and are read concurrently, a
  finished query is not read again, the first reads come after 0.5 s instead of 1 s, and the log-group listing is
  kept for 5 minutes in the warm Lambda, so a `query_id` poll no longer lists every log group again. A new
  function's log group therefore joins the search within 5 minutes. The e2e suite gives this screen its own
  latency budget (8 s, measured warm 2.9-4.0 s and with a cold Lambda 4.9-6.4 s), far below the 18 s poll limit.
- Pull requests are rebase-merged and keep every commit (`gh pr merge --rebase`); squashing is no longer
  required ([CONTRIBUTING](CONTRIBUTING.md), `.kiro/steering/changelog.md`). `main` keeps its linear history, so a
  branch catches up with `git rebase origin/main` rather than a merge commit.
- The supported Node.js is 22.12+ (root `package.json` `engines`, [deployment](docs/deployment.md)): Vite 7 and
  Stryker 10 need it, and CI already runs Node 22. The mutation tool's own Babel is 8.x (Stryker 10.1's
  instrumenter); the SPA's build keeps Babel 7 through `@vitejs/plugin-react` 5.2.
- Held back on purpose: `amazon-cognito-identity-js` stays at 6.3.20 (6.3.22 marks the whole library deprecated in
  favour of Amplify v6, a sign-in migration of its own), `@tanstack/react-query` at 5.95 (5.105 deprecates
  `fetchQuery` / `prefetchQuery` in favour of `query()`), `@vitest/eslint-plugin` at 1.6.27 (1.6.28 needs
  TypeScript 6), and `eslint-plugin-react-refresh` at 0.4. Major upgrades (TypeScript 7, ESLint 10 in the CDK app
  and SPA, Vite 8, Vitest 5, i18next 26) are not part of this release.

### Fixed
- Opening a page while offline shows the app's own error state ("Reload page", or the page's "could not be
  loaded") again, instead of the browser's offline page. The 5.47.04 stale-build reload treated a lazy page that
  failed for lack of network as a removed chunk and reloaded the tab; it now reloads only while the browser is
  online, and an offline failure does not use up its one reload per build.
- Two model budgets that thinking used up, seen in the production logs: the PRD chain's `problem_analysis` step
  asks for 16,000 tokens (was 6,000, which came back empty and was retried), and the memory relation judge asks for
  its 800-token answer plus the standard 2,048-token thinking headroom (it came back truncated, so every pair fell
  back to "unrelated").
- The production end-to-end suite follows 5.47.04 and 5.48.02: the Radar picker's "All brands" option, "Edit my
  +1" for a request's reporter (the second +1 comes from the other test user), Delete only on an archived board
  (checked on a scratch board that is recorded in the run ledger, so the cleanup teardown removes it even when the
  worker dies; feedback boards are a new ledger kind), and the SSRF redirect probe tries its redirectors in turn
  (`E2E_SSRF_REDIRECT_URL`, httpbin.dev, httpbin.org) because httpbin.org now refuses internal targets; it skips,
  naming each answer, only when none redirects.
- `test_logs_at_info_with_tenacitys_wording_and_stacklevel_two` reads the qualified name off the undecorated
  function, which pyright 1.1.414 requires.

### Security
- `qs` under `typed-rest-client` (Stryker's dashboard reporter) is forced to ^6.17.1 in the CDK app, the frontend
  and the stream Lambda. `npm audit` still reports 0 vulnerabilities in every package.

## [5.48.05] - 2026-10-30

The Python suite no longer fails when a run crosses midnight UTC.

### Fixed
- Every pytest run moves the clock to 12:00 UTC of its own day, still ticking, from `pytest_configure` on, so dates a
  test module computes at import are covered too (`voc-datalake/conftest.py`, with
  `time-machine` 3.6.0 pinned in `requirements-dev.txt`). Fixtures that write "today" and the handler that reads it
  could land on two different days when a run crossed midnight UTC: four metrics tests failed in CI that way.
  The controlling pytest process picks that noon once
  (`VOC_TEST_MIDDAY`, overwriting a stale shell value; workers refuse a missing value or one that is not 12:00 UTC), so every
  pytest-xdist worker shares it; `lambda/shared/test/test_suite_clock.py` pins the
  rule and fails without the fixture. Test tooling only. One `projects_handler.py` docstring names
  its hypothetical marker in plain prose, so `py_doc_refs` needs no allowlist entry for it (whether that back-ticked
  name resolved depended on which test libraries were installed).
- `scripts/validate.sh` passes its CDK-suite timeout (`VALIDATE_VITEST_TIMEOUT_MS`, 30 s) to hooks too: a
  `beforeAll` synth in `processing-stack-radar.test.ts` hit vitest's 10 s hook default on a loaded CI runner.
- The gate step `audit: every detector has a step` reads `scripts/validate.sh` once instead of piping it into
  `grep -q` per detector, which failed intermittently under `pipefail` (grep: write error: Broken pipe) in CI.

## [5.48.04] - 2026-10-29

Every open Dependabot alert is fixed: 50 alerts (14 high, 24 moderate, 12 low) across the four npm packages.

### Security
- `zod` 4.6.7 everywhere (frontend, stream Lambda, the Kiro ACP bridge; the CDK app already had it): fixes the
  high-severity advisory for versions before 4.6.6.
- `aws-cdk-lib` 2.261.0 → 2.275.0 (exact): the copy of `brace-expansion` bundled inside it (5.0.6, high) cannot be
  overridden, and 2.275.0 bundles 5.0.12. The `aws-cdk` CLI moves to 2.1146.1 with it, pinned exactly like the library.
- `vitest` and every `@vitest/*` package 4.1.12 (the CDK app, frontend and stream Lambda): fixes the
  `@vitest/mocker` advisory for 4.1.11 and earlier. Test tooling only.
- Frontend: `i18next-http-backend` 3 → 4.0.6 (v4 uses the browser's own `fetch`, nothing to configure);
  `fast-xml-parser`, `fast-xml-builder`, `uuid`, `undici`, `fast-uri`, `qs` and `@babel/core` updated in range
  (through `aws-amplify` and the build tooling).
- Dev tooling with a parent that pins the old version gets an npm `overrides` entry: `qs` ^6.16.1 under
  `typed-rest-client` (Stryker) in all three packages, and `esbuild` ^0.28.1 in the frontend (`i18next-parser`
  pinned 0.25).
- `npm audit` reports 0 vulnerabilities in the repo root, the CDK app, the frontend, its e2e suite, the stream
  Lambda and the bridge.

### Upgrade notes
- The CDK library jumps 14 minor versions. Run `npx cdk diff` before the next deploy. On a synth it changes only
  CDK's own output: the three Step Functions roles' trust policies (research, document, agent run) gain the
  `aws:SourceAccount` / `aws:SourceArn` confused-deputy conditions, and CDK's website-upload function
  (`BucketDeployment`) runs on arm64. No resource is renamed or replaced: the name inventory in
  `lib/test-support/baseline.json` is unchanged, only the VocApiStack and VocProcessingStack hashes moved.

### Fixed
- The `quality gates` and `no-event-logging guard` workflows run on pushes to `main` again: their push trigger still
  named the retired `development` branch, so a merged PR was never re-checked on `main` (pull requests were).
- The CDK app uses `addStackDependency` / `addResourceDependency`, which 2.275.0 asks for instead of the deprecated
  `addDependency` on stacks and `CfnResource`s (the ESLint deprecation gate).
- Frontend spec type-check: `tsconfig.test.json` names the `node` types itself; Vitest 4.1.12 no longer brings them,
  and the lockstep specs read files with `node:fs`.
- `test_scanner_enqueues_only_ended_sessions_with_new_messages` pins the scanner's clock to the test's `NOW`: on a
  slow suite run its 5-minute-old "active" session aged past the 30-minute idle cut-off and was enqueued.
- `scripts/validate-affected.sh` falls back to the local `main` when there is no `origin/main` (a shallow checkout,
  a clone without that remote) and says so, except in CI (`CI` set), where it stops instead of risking a smaller
  changed set; a missing default base names `git fetch origin main`. `scripts/validate-affected.test.mjs` (in the
  version gate step) runs the script in a scratch repository: an explicit base, the local fallback, the CI stop, and a bad
  explicit base (`origin/main` included), which never gets the fetch hint.
- A CDK test pins the stack deploy order from the cloud assembly (`lib/app-baseline.test.ts`): templates do not carry
  it, so the baseline hashes alone would not catch a dropped stack dependency.

### Changed
- [Branches and PRs](.kiro/steering/changelog.md) reads in execution order (check what you publish, then push), and
  scopes the admin merge to standing in for the second approval, never for a red or missing CI run. A CHANGELOG
  conflict renumbers only your own unmerged section.

## [5.48.03] - 2026-10-29

Contributing starts from `main`: one branch per release, merged by pull request.

### Changed
- [CONTRIBUTING.md](CONTRIBUTING.md#quality-gates), the steering files and [deployment](docs/deployment.md) describe the
  flow without an integration branch: cut a release (or topic) branch from `origin/main`, bump once, run the full
  `scripts/validate.sh` once, push and open a PR, squash-merge when CI is green. Before the first push, check that the
  branch holds only your new commits.
- `scripts/validate-affected.sh` compares against `origin/main` by default (it named a branch that no longer exists);
  the mutation tooling's default base (`MUT_BASE`) is `origin/main` too.

## [5.48.02] - 2026-10-29

Follow-ups from the 5.48 review: the design-reference archive's list permission is pinned, SVG download links have
their own schema, and the CodeQL script no longer depends on a bash quirk.

### Fixed
- The dev mock's feedback boards hide `created_by` from non-admins, like the API (`board_view`) and
  [feedback boards](docs/feature-requests.md) say; only `paused_by` was hidden.
- `npm run validate:codeql` calls the summary with or without `--strict` directly instead of expanding an optional
  flag array, so the 5.48.01 macOS bash failure cannot come back by dropping a guard.

### Changed
- The SVG copies of a design reference's logo and icons (download links) are read through their own `downloadHref`
  schema, which takes the same safe shapes as an image source (https, the dev server, a same-origin path) and never
  `data:`, `javascript:` or a protocol-relative link; a test pins both sinks.
- [Company context](docs/company-context.md) states that archiving a reference lists its icon folder through the
  `s3:List*` on the bucket ARN that the `company-context/*` read grant includes; a CDK test pins that grant.

## [5.48.01] - 2026-10-29

A transient DNS failure no longer refuses a public URL.

### Fixed
- The outbound URL check (design references, scrapers, analyze-url, the web scraper and every SSRF-guarded fetch)
  retries a DNS lookup that failed for a transient reason (`EAI_AGAIN`, or a resolver error such as
  "Device or resource busy" on a cold start) twice, after a short wait, before it refuses the URL with
  "URL validation failed". A name that does not exist is still refused at once, and every address of the lookup that
  succeeds is still checked.
- `npm run validate:codeql` no longer stops with "strict[@]: unbound variable" under the macOS bash when strict
  mode is off.

## [5.48.00] - 2026-10-29

Feedback boards can be paused, design references keep local copies of their logo SVG and icons, and the website
capture's model call reads three screenshots.

### Added
- **Pause a feedback board** (the board card, and Administration → Privacy & access → Boards). A paused board stays
  visible to its audience, who can still sign in and read it, but nobody can post a request, add or change a +1 or
  edit until an admin resumes it; such writes answer 409 `board_paused`. Admins can still change statuses, delete
  requests or +1s, and promote. The board shows "Paused: new requests and votes are closed for now".
  `PUT /feature-requests/boards/{board}` accepts `paused`, and every board answer carries it.
  See [feedback boards](docs/feature-requests.md).
- **Design references keep local copies of their icons**: a website reference copies the page's favicons, touch icons,
  manifest icons and `og:image` (when it is the logo) into the private bucket: at most 12 files, type checked by their
  bytes, duplicates kept once. They show as thumbnails in the reference preview. See
  [company context](docs/company-context.md).
- **A logo drawn from an SVG keeps its sanitised SVG** (website header, inline `<svg>`, GitHub repository), offered as
  **Download SVG**. It is served as a download only and never shown inside the page.

### Changed
- **Archiving a board is the step before deleting it**: Delete is offered only on an archived board, and the archive
  confirm says the board leaves its audience's view. Restore stays available. The API is unchanged
  (`DELETE …?with_requests=true` still archives first).
- **The website capture reads three screenshots in its one model call**: above the fold, the header and the footer,
  each sized so the model does not shrink it (PNG, or JPEG when large). About 2,700 image tokens per capture instead
  of about 1,600.
- The SVG sanitiser applies the file's own simple `<style>` rules before dropping the sheet, so logos exported from
  drawing tools keep their colours.
- A reference's extracted guidelines no longer embed remote images (links stay); fonts are kept as family names only,
  never as files.
- The e2e suite deletes its saved sessions when its cleanup ends (`E2E_KEEP_AUTH=1` keeps them), and the working-tree
  secret scan skips `.auth/` like the other git-ignored folders.

### Fixed
- `PUT /feature-requests/{id}` refuses a body that names `board` or `board_id` (400) instead of ignoring it: a request
  never moves to another board.
- `board_archived` and `board_paused` refusals show a translated sentence instead of the code.
- Archiving a design reference also deletes its SVG copy and its copied icons.

### Upgrade notes
- IAM: the design capture role may write `company-context/design/icons_*`, and the settings role's archive delete
  also covers `company-context/design/icons_*`. Deploy VocIngestionStack and VocApiStack.
- Existing design references get their icons and SVG copy on their next **Fetch again**. Boards stored before this
  release read as not paused; nothing to migrate.

## [5.47.04] - 2026-10-29

AWS Lambda Powertools is pinned, so every deploy and CI run uses the same version.

### Changed
- `aws-lambda-powertools` is pinned to `3.38.0` in the ingestion and processing layers and in
  `requirements-dev.txt` (it was an open range). 3.38.0 adds `Vary: Origin` to API answers that echo an allowed
  origin, CORS preflights included, so browsers and caches keep answers for different origins apart. Two tests now
  expect that header.

### Upgrade notes
- Rebuild the Lambda layers (`./scripts/build-layers.sh`) before the next deploy so they carry the pinned version.

## [5.47.03] - 2026-10-29

The code-audit gate gives the same answer locally and in CI.

### Fixed
- `audit: py_doc_refs` failed in CI with a stale allowlist entry for `PYTHONOPTIMIZE`: whether that name counts as a
  known token depends on the Python installation, so one comment in `lambda/api/projects_handler.py` now names the
  environment variable in plain prose and the allowlist entry is gone. See [code audit](docs/code-audit.md).

## [5.47.02] - 2026-10-29

Docs and test data use fictional names only.

### Fixed
- [docs/mobile-app-reviews.md](docs/mobile-app-reviews.md): the Android collection and output examples use the
  fictional `com.example.air` / `example_air` app instead of a real brand; the 5.11.00 Changed entry about
  source labels names "Example Air (iOS)".
- The bug report template's example URL uses the documentation placeholder `d111111abcdef8.cloudfront.net`
  instead of a deployment's CloudFront domain.

## [5.47.01] - 2026-10-29

Dependency patch releases, matching the bumps already merged into `main`.

### Changed
- CDK app (`voc-datalake/`): zod 4.6.5 → 4.6.7 and fast-uri 3.1.8 → 3.1.9.
- Frontend (`voc-datalake/frontend/`): vite 7.3.6 → 7.3.7, source-map-js 1.2.1 → 1.2.2 and brace-expansion
  1.1.18 / 2.1.4 / 5.0.9 → 1.1.21 / 2.1.7 / 5.0.12 (build and dev tooling only).

## [5.47.00] - 2026-10-29

Pages open on the last 14 days by import date, Radar brands take search and exclude terms, and large imports
no longer stall counts or the aggregator.

### Added
- **Radar search terms and exclude terms**: each Radar brand can list up to 8 search terms (a legal name, product
  names) added to its general news queries, and up to 8 exclude terms that drop a result about something else
  before any model call. Edit them in the Radar brand editor or with the assistant. See
  [Search terms](docs/radar.md#search-terms).
- `GET /scrapers/connectors` lists app connectors and Web Reviews pages with the Radar brand each one feeds, and the
  assistant's `list_scrapers` now includes them. See [scrapers](docs/scrapers.md).
- The header period selector has a **Last 14 days** choice.

### Changed
- **The default period is the last 14 days by imported date** (was 7 days). A browser still on the old default
  (7 days, imported date) moves to the new one once; any other saved choice is kept.
  See [account vs admin](docs/account-vs-admin.md).
- A many-app App Store or Google Play run continues in parts: each part stops with time to spare and starts the
  next, so "Run all" no longer stops at the 15-minute Lambda limit. See [mobile app reviews](docs/mobile-app-reviews.md).
- Expected refusals are logged as information instead of warnings: a permission refusal (403) and an assist job
  that ended with a user-facing refusal. Administration → System → Logs no longer lists 409 and 410 answers from
  the API access log (401, 403 and 404 were already hidden).
- API Gateway: related routes are folded into proxy resources (`/feedback`, `/scrapers/manual`, `/data-explorer`,
  `/integrations`, `/sources`, `/connect`, `/chat`), and a CORS preflight exists only where a browser method
  does. Every path keeps its method, Lambda and authorizer. The unused `/metrics/release-watch` resource is gone.

### Fixed
- Radar: a news listing page (a home page, a section, a category or date archive, or a page cited by two or more
  records) no longer merges two different stories. See [radar](docs/radar.md).
- Radar → All brands: the release total is exact; it stopped at 100.
- Dashboard and Categories counts read up to 100,000 rows per request (was 5,000) with the review-date basis or a
  source, channel, dimension or tag filter. When the cap still cuts a day, the answer says so
  (`partial_reason: 'row_cap'`) and the UI names the last day read. See [categories](docs/categories.md).
- Bulk imports: the aggregator writes a run of new reviews in a few joint transactions instead of one per review,
  so a large import no longer retries on the contended daily counters.
- Deleting a design reference also deletes its logo preview image.
- Design references: a website's inline `<svg>` logo and a GitHub repository's SVG logo are sanitised and drawn as
  the logo preview. See [company context](docs/company-context.md).

### Upgrade notes
- IAM changes: the App Store and Google Play ingestor roles may invoke their own function (to start the next part),
  and the settings role may delete `company-context/design/logo_preview_*` objects in the raw bucket.
- VocApiStack replaces many API resources (424 → 353). Deploy with `npm run deploy:infra` (or follow a bare
  `cdk deploy` with `scripts/refresh-api-stage.sh`) so the stage stops serving the removed methods.

## [5.46.01] - 2026-10-29

System errors stops listing two designed outcomes as errors, and failure queues show a message's real age.

### Fixed
- Administration → System → Logs → System errors:
  - a workflow run that a person cancelled (`ExecutionAborted`, e.g. "Cancelled by an admin") is a warning,
    listed under "Errors and warnings" only;
  - a refused board sign-up (`SignUpRefusedError: domain_not_allowed`, the sign-up trigger refusing an address it
    must refuse) is a warning; any other error of that function stays an error.
- Failure queues: a message's age is now the larger of CloudWatch's age and its own send time. Once a message has
  been read three times, CloudWatch's age points at the second-oldest message, so a three-day-old dead letter read
  "1 hour". The peek also waits up to 1 s, so a queue holding a single message shows it reliably.

## [5.46.00] - 2026-10-29

Problems follows the header like every other page, and the project assistant takes @persona, @all and #document.

### Added
- **@persona, @all and #document in the project assistant**: on a project page, type `@` to ask one of the
  project's personas (or `@all`) and `#` to tag a document (title and version, newest first), e.g.
  "@all please review #PR/FAQ (v2)". Each persona answers as its own card, grounded on the tagged documents and
  its profile, review only; then the assistant adds a short synthesis. Up to 6 personas and 3 documents per
  message; keyboard and screen-reader friendly, with `@` and `#` buttons on phones. Works in every way of
  working. See [mentions](docs/assistant-mentions.md).
- `consult_personas` (the assistant's persona tool) can read up to 3 documents.

### Changed
- **Problem Analysis follows the header's period and date basis**, like every other page. The "Latest 2,000
  reviews" window of 5.45.00 is gone (an old link opens on the header's period). The review-type chips stay,
  defaulting to Problems only.

### Removed
- `latest=N` on `GET /feedback/problems` (ignored if still sent).

### Fixed
- Persona answers in the assistant no longer disappear after a reload: a long answer used to be cut into invalid
  JSON when the conversation was saved.
- Problem Analysis reads a 30,000-review import day in full (measured, see
  [capacity](docs/problem-analysis.md#capacity)); the docs now state the real cap of 1,000 listed problems
  (counts are never capped).

### Upgrade notes
- Nothing to deploy differently; no infrastructure change.

## [5.45.01] - 2026-10-29

The 5.45.00 API stack deploys: the review links' rate limit is set per HTTP method.

### Fixed
- Deploying 5.45.00 failed on the API stage (`'~1review~1{proxy+}/*' is not a valid method path`) and VocApiStack
  rolled back: API Gateway takes no "all methods" throttle for one path. The `/review` routes are now throttled per
  method they serve (GET and POST), with the same limits.

### Upgrade notes
- Deploy 5.45.01 instead of 5.45.00. A stack that tried 5.45.00 rolled back cleanly; VocCoreStack's 5.45.00 changes
  (the image-model agreement) are already in place and stay.

## [5.45.00] - 2026-10-29

Ways of working with AI per person, PR/FAQ and PRD review with margin comments and share links, review types and a
"latest 2,000 reviews" Problems view, and the image model's access and quota in Administration → AI models.

### Added
- **Ways of working with AI** (Administration → Privacy & access → Users): each person is **Human-driven** (the AI
  answers questions, explains the method and reviews, but never writes their PR/FAQ or PRD), **AI-assisted** (the
  AI drafts, suggests and rewrites with them) or **AI-driven** (also autonomous agents and approved plans write
  for them). Everyone starts AI-driven; an administrator moves people. Inside Human-driven, "PR/FAQ with AI" and
  "PRD with AI" can be unlocked per person once they have learned. Enforced by the server on every AI write path
  (editor buttons, assistant, plans, agents, MCP); a Human-driven person's assistant coaches instead of writing, and
  the editor offers **Coach me** and **Review my draft**. See [ways of working](docs/ways-of-working.md).
- **Write a PR/FAQ or PRD by hand**: **Start writing** opens a blank template, in every mode.
- **Comments on PR/FAQs and PRDs**: select text and comment; threads sit in the margin (a list on phones) with
  replies, resolve and reopen, kept across versions (shown as "not found in this version" when the text is gone).
- **Ask personas to review**: up to 6 of the project's personas read the document and leave a verdict and comments
  on the exact passages they quote; it never edits the document and works in every mode.
- **Share for review**: a link per document with a Copy button, open to anyone with a verified email or to listed
  domains and addresses, expiring after 7, 30 (default) or 90 days and revocable. Reviewers sign in with an emailed
  code on `/review/<link>`, read the newest version and comment; they see only their own threads. See
  [document review](docs/document-review.md).
- **Review types**: every review gets one type — bug, service failure, feature request, usability, performance,
  pricing and billing, support experience, praise, question or other — in the same model call that already
  categorises it (the built-in `feedback_type` dimension, [dimensions](docs/dimensions.md)). Stored reviews are typed
  by **Classify review types for existing reviews** in Administration → Taxonomy → Dimensions (one model call per
  review; it never starts by itself).
- **Problems**: opens on **Latest 2,000 reviews (by review date)**, the newest reviews customers wrote whatever
  their import date, with the time range still one click away; review-type chips default to **Problems only**
  (praise, questions, feature requests and other are hidden until turned on; untyped reviews stay in view). See
  [problem analysis](docs/problem-analysis.md).
- **Administration → AI models → Image generation (persona avatars)**: the image model, its region, whether this
  account has access (with how to fix it), its requests-per-minute quota and a **Test** button (one small image,
  a few cents; not part of "Test all").

### Changed
- Every deployment now requests access to the persona-avatar image model (the Stability agreement and Marketplace
  subscription, in us-west-2), like the Claude models, with no flag. A refusal never fails the deploy; the AI models
  row shows the state.
- Feedback boards and review links share one sign-in pool, now on every deployment: with `-c emailFrom` codes come
  from your address as before; without it Cognito sends them from `no-reply@verificationemail.com`.

### Fixed
- Problems, Dashboard and every review-date view no longer show 0 reviews when reviews were written before the
  first import: the review-date cutoff is the period you chose (none for All time), not the days since the first
  import.

### Security
- A new board or review sign-up must enter the emailed confirmation code before the account exists. Before, the
  sign-up trigger confirmed any admitted address, so someone could register an address they did not own.

### Upgrade notes
- **VocCoreStack** gains the image-model agreement (custom resource + provider) and, on deployments without
  `-c emailFrom`, the board user pool, its client and its two triggers. With `-c emailFrom` the existing pool is
  updated in place (same logical ids), never replaced.
- **VocApiStack** goes to 424 resources with every plugin (gate 425): the board authorizer is on every deployment
  and `/review` routes are added (rate-limited like the other public routes, see `api-gateway.ts`).
- Without `-c emailFrom`, Cognito's own sender allows 50 emails a day per account; set `-c emailFrom` to lift it.
- Nothing to migrate. Everyone stays AI-driven until an administrator changes them. Reviews stored before this
  release are untyped until an administrator runs the classification.

## [5.44.01] - 2026-10-28

System errors shows the HTTP status of failed API calls and leaves out the test suite's own errors.

### Fixed
- Administration → System → Logs → System errors: a failed API call row shows its status code
  (`POST /scrapers/{proxy+} → 403 …`) instead of `→ <n>`, and a 403 and a 500 on the same route are separate rows.
- Lines written while an end-to-end test run was being served (`test_run` set) are no longer listed, as test
  traffic was already left out of the API rows.

## [5.44.00] - 2026-10-28

Administration → System → Logs now carries what a developer needs to diagnose a failure without AWS access:
every failing API call and workflow, the whole log of a failing request, the failure queues and the deployment's
setup — and source runs and persona avatars say why they failed.

### Added
- **System errors** also lists failed API calls (the API Gateway access log: 5xx as `HTTP`, other 4xx as warnings,
  test traffic left out), failed, timed-out and aborted workflow runs (Step Functions: agent runs, research,
  document workflows) and the Core stack's own functions (product-doc extractor, Cognito triggers, admin
  bootstrap, CDN signing keys). Each row says where it came from; samples keep up to 6,000 characters, so full
  stack traces fit.
- **Show the whole request** (an expanded row): every log line of that one invocation, any level, oldest first —
  usually what the function was doing before it failed (`GET /logs/system/request`).
- **Failure queues** card: every dead-letter / failure queue holding work that failed every retry, with its
  count, the age of its oldest message and up to three masked message bodies. Reading a sample removes nothing
  (`GET /logs/system/queues`).
- **Environment** block: version and commit, region, the account's last four digits, enabled sources, web search,
  inference scope, the image model and its region, the model per AI surface, alarms and their state, sources
  paused by their circuit breaker, and which logs the search covers (`GET /logs/system/environment`).
- **Download** now carries all of it — the groups, every request opened, the queues, the environment, the
  period's validation failures and processing errors — with a short guide to reading the file. See
  [deployment](docs/deployment.md#system-errors-administration--system--logs--system-errors).

### Changed
- App Store / Google Play connectors: each app now runs on its own **Run frequency** and **sort order** (a
  "Manual only" app is no longer scraped hourly by the schedule); a connector without its own value keeps the
  plugin's. A storefront that answers an error now logs a warning naming the cause (for example `HTTP 403 x2
  (gb, kr)`), an app that suddenly gets no reviews from any storefront logs a warning, and a manual run lists
  these in its run's errors instead of completing silently with 0 reviews
  ([mobile app reviews](docs/mobile-app-reviews.md)).
- Persona avatars: a failure now says why — not enabled for this account (Marketplace/model access), model not
  found, throttled, filtered, invalid request, region unreachable — with the image model id, its region and the
  AWS error code, both in one System errors line and in the Regenerate avatar job's error
  ([project workspace](docs/project-workspace.md)).

### Upgrade notes
- The logs API (`voc-logs-api`) gains read-only access to the deployment's Step Functions logs, the API access
  log and the Core stack's function logs (Logs Insights), and may **peek** at the failure queues
  (`sqs:ReceiveMessage` with a zero visibility timeout plus `kms:Decrypt` through SQS only — nothing is deleted;
  each peek raises a message's receive count, which these queues never act on) and read
  `ApproximateAgeOfOldestMessage`. Logs Insights bills each search per GB scanned (USD 0.005/GB), only when an
  admin opens or refreshes the tab.
- App Store / Google Play: apps whose connector says "Manual only" stop being scraped on the schedule after this
  release. Set a frequency on the connector to keep them scheduled. A new per-app watermark
  (`<app>_last_count`) starts empty, so the first run after the upgrade never warns about a drop.

## [5.43.01] - 2026-10-28

System errors also lists the AI assistant's warnings, and groups repeats of one failure into one row.

### Fixed
- Administration → System → Logs → System errors, "Errors and warnings": warnings and fatal errors from the AI
  assistant's streaming function (`level` `WARN` / `FATAL`) are now listed too; only the Python functions'
  `WARNING` / `CRITICAL` were before.
- A failure that names an id joined with `_` (for example `job=job_80cbfb058cf7408f`) now counts into one row
  instead of one row per job.

## [5.43.00] - 2026-10-28

Administration → System → Logs shows every error this deployment's functions log, so a failure can be
diagnosed from the app without AWS account access.

### Added
- **System errors tab** (Administration → System → Logs, now the first tab): every ERROR / CRITICAL log line and
  every platform crash (timeouts, runtime errors) of the deployment's Lambdas over the last 24 hours, 7 or 30 days,
  optionally with warnings, grouped by function and message with a count, first and last seen, and the newest
  occurrence's full text and request id. A persona avatar that fails, a source run that cannot reach a store, an
  assist job that dies all show up here with the real exception. Personal data is masked before anything leaves
  the server. **Download** saves the shown list as a JSON file to hand to whoever analyses it. Admin-only
  (`GET /logs/system`, never cached) — see [deployment](docs/deployment.md#system-errors-administration--system--logs--system-errors).

### Upgrade notes
- The logs API (`voc-logs-api`) gains read-only CloudWatch Logs Insights permissions on the deployment's own
  Lambda log groups (`logs:DescribeLogGroups`, `logs:StartQuery`, `logs:GetQueryResults`, `logs:StopQuery`). Each
  search is billed by CloudWatch Logs Insights per GB scanned (USD 0.005/GB; a 7-day search of a busy test
  deployment scans about 0.5 GB) — only when an admin opens or refreshes the tab. Nothing to migrate.
## [5.42.01] - 2026-10-27

Radar finds a brand's older news again, and stops filing the same story twice.

### Fixed

- A Radar brand scanned earlier the same day (or recently) searched only for news published since that scan, so its
  feed items and older news were dropped and every item it filed was dated the scan day. Each search (query type and
  language, the own-domain search, Exa) now looks back to the day THAT search last ran, never more than 90 days, and
  feeds are always read over the last 90 days.
- The same story from two sources (for example the brand's feed and Exa) worded differently was filed twice. A news
  item citing a page another item already cites is now merged into it.

### Upgrade notes

- The next scan of each brand looks back the full 90 days once (items it finds again are merged, not duplicated).

## [5.42.00] - 2026-10-27

Radar tracks every competitor's news, not only its releases.

### Added

- **News for every Radar brand**: launches, new features, promotions, partnerships, announcements and company news,
  also when they are published outside the brand's own site. The scan searches in each brand's own language and in
  English, rotating through the kinds of query across scans within the same query cap.
- **Search language per brand** (Administration → Sources → Radar → Edit): Auto takes it from the brand's first
  domain (`.pl` → Polish, `.cz` → Czech, …), or pick one of 16 languages.
- **News feeds per brand** (up to 3 RSS or Atom feeds): read at each scan through the outbound URL guard; their dated
  items are filed with the item's own article as the citation.
- **Exa as a second search index** (Administration → Sources → Radar → "Exa"): an admin stores an Exa API key; when
  Radar's web search finds no dated news for a brand, Exa searches the brand's domains and the web too. The key is
  kept in SSM Parameter Store (no monthly cost) and never shown again; only brand names, search terms and domains are
  sent to Exa (about $5 per 1,000 searches, billed by Exa). API: `PUT` / `DELETE /radar/settings/exa-key`.
- **News and releases** on the Radar page: each item shows its kind (Release, Announcement, Promotion, Partnership,
  Company news), a filter by kind, and "via Exa" / "via feed" when only those found it. The All brands table shows
  the latest news with its kind.
- The AI assistant reads the news kinds, and `save_radar_brands` can set a brand's language and feeds.

### Changed

- The own-domain search no longer filters by publish date (the brand's undated pages are dated from the page, and
  anything older than the window is not filed). The scan no longer runs the "<brand> vs <our brand>" query.
- News items carry `kind` and `found_via` in every Radar API view; items found before this release read as
  `release` / `web`. See [docs/radar.md](docs/radar.md).

### Upgrade notes

- No migration. The scan makes up to 5 model calls per brand (one per step that finds something). Exa stays off until
  an admin stores a key.

## [5.41.00] - 2026-10-27

Radar can show every brand at once.

### Added

- **All brands** on the Radar page (`/radar`, brand selector, shown once two or more brands are tracked; shareable as
  `?brand=all`): a table of every brand over the chosen window (reviews, sentiment in words with the positive / negative
  share, releases in the window, the latest release) and one "Latest news across brands" feed, newest first, each item
  naming its brand. A brand's name in the table, or its chip in the feed, opens that brand. The feed shows the newest
  100 and says how many there were. API: `GET /radar/all?days=` (see [docs/radar.md](docs/radar.md)).

### Changed

- A Radar brand can no longer be named "All" (its key would clash with the All brands view): saving such a brand list
  answers 400 with the reason.

### Upgrade notes

- No migration. A deployment that already tracks a brand whose key is `all` keeps it, but cannot save the list again
  until that brand is renamed.

## [5.40.00] - 2026-10-27

Scan for a brand's news from the Radar page, and ask the assistant to do it.

### Added

- **Scan now on the Radar page** (admins, once a brand is tracked): under the page header, with the last scan's
  result and a line saying what it does: it searches the web and each brand's own domains for its releases and news
  now, without waiting for the schedule (a few minutes; it uses web searches). The same control stays in
  Administration → Sources → Radar.

### Changed

- The AI assistant now starts the scan when asked to "scan now", "look for news", "refresh Radar" or "what did
  <brand> ship" (one approval card, `run_radar_scan`), instead of saying it cannot. On pages other than Radar and Data
  sources it offers to open the Radar page, where the scan is available. See [docs/radar.md](docs/radar.md).

## [5.39.03] - 2026-10-27

The assistant can confirm which Radar brand a scraper feeds.

### Fixed

- Asked whether Radar sources are linked, the AI assistant no longer reads the empty source list of the tracked brands
  (Radar without a brand) as "not linked": that list gets the same `profile_sources` name and note as the brand list
  (5.39.02 covered only the brand list).
- The assistant's scraper list now includes each scraper's `radar_brand`, so it can confirm which Radar brand a scraper
  feeds instead of guessing.

## [5.39.02] - 2026-10-27

The assistant checks a Radar import correctly.

### Fixed

- After setting up Radar sources, the AI assistant no longer tells you the new connectors are "not linked yet" because
  a brand's sources list is empty. That list (`GET /radar/brands` → `sources`) only ever holds older source profiles;
  scrapers, review pages and app connectors set to a Radar brand never appear in it. The assistant now reads it as
  `profile_sources` with a note saying so, and checks an import through the run's status and each brand's review total
  on Radar. See [docs/radar.md](docs/radar.md).

## [5.39.01] - 2026-10-27

The website capture picks the site's own logo, not a cookie banner's.

### Fixed

- A website reference whose cookie-consent banner sits before the header in the page's markup (common with consent
  plugins) no longer gets the banner's vendor image as its logo. Logo images inside a cookie / consent banner and
  hidden images are skipped, and an image inside the page's header or navigation is preferred over one further down.
  Refresh the reference to read its logo again.

## [5.39.00] - 2026-10-27

SVG logos work: a website whose logo is an SVG gets its logo, and an SVG file can be uploaded as the company logo.

### Added

- Company → Design system → logo upload accepts an `.svg` file. The browser converts it to a PNG (longest side
  1,024 px, transparent background) and only the PNG is uploaded. An SVG the browser cannot convert (for example
  one with embedded HTML) says so and asks for a PNG export instead.
- A website reference whose logo is an SVG (`<img src="….svg">` in the header) now gets that logo: the secure browser
  that reads the site draws it in a separate blank tab and keeps only a PNG screenshot of it. Its preview says
  "Rendered from the site's SVG logo", and "Use this logo" copies that PNG. A header PNG, JPEG or WebP is still
  preferred when the site has one. See [docs/company-context.md](docs/company-context.md).

### Fixed

- A website whose header logo is an SVG no longer gets its favicon or touch icon proposed as its logo.

### Security

- SVG bytes are still never downloaded, stored or served by the API (an SVG is a document that can carry script):
  both paths turn the SVG into a PNG in a browser, and the logo routes keep accepting only PNG, JPEG and WebP.

### Upgrade notes

- Refresh an existing website reference to read its SVG logo. Inline `<svg>` logos (drawn in the page's markup, not
  an image file) and GitHub references' SVG logos are not read yet.

## [5.38.01] - 2026-10-26

Agent guidance for the test traffic tag.

### Changed

- The project's agent steering (`.kiro/steering/testing.md` → "Production E2E Traffic and Log Sweeps", and the
  deployment checklist in `coding-standards.md`) now explains the `voc-e2e/<run tag>` tag: how the suite sends it,
  the Logs Insights filters that leave test traffic out of an error sweep, tagging hand-made probes, and that a new
  API Lambda entry point must apply the tag.

## [5.38.00] - 2026-10-26

Test traffic is tagged, so log checks can leave it out.

### Added

- Every request the end-to-end suite sends carries the User-Agent token `voc-e2e/<run tag>` (one tag per run;
  `run-sharded.sh` shares it across shards, override with `E2E_TAG_RUN_ID`). API Lambda log lines of such a
  request carry `test_run`, so a Logs Insights query drops them with `filter ispresent(test_run) = 0`. See
  `frontend/e2e/README.md` → "Test traffic tag".

### Changed

- The API stage access log keeps every field it had and adds `path` (the real path, ids included), `userAgent`,
  `integrationStatus` and `errorMessage`, so a 4xx or 5xx can be traced to the exact request and told apart from
  test traffic.

### Fixed

- The end-to-end job follower no longer keeps polling a job whose project is gone (404 / 410): it stops at the first
  such answer instead of logging a 404 every 5 seconds until its timeout.

### Upgrade notes

- Log lines written before this release have no `userAgent` / `test_run`, so they cannot be told apart from real
  traffic; access and Lambda logs keep 14 days. Queries that parse the access log by key keep working.

## [5.37.00] - 2026-10-26

A feedback board can be deleted together with its requests.

### Added

- Delete a board that still has requests, from its card on Feedback boards or from Administration → Privacy &
  access → Boards → the board editor. The confirm says the board, its requests and every +1 on them are deleted
  for good, and Delete works only once the board's name is typed. Large boards are deleted in steps: the dialog
  shows how many requests are gone, and if it stops, pressing Delete again continues. The board is archived as
  soon as deletion starts, so nobody but admins can post to it meanwhile. Projects already created from its
  requests are kept. API: `DELETE /feature-requests/boards/{id}?with_requests=true`, repeated until it answers
  `done: true` (see [docs/feature-requests.md](docs/feature-requests.md)). An empty board is still deleted with
  one plain confirm.

### Fixed

- Deleting the last remaining board no longer brings "Sales feature requests" straight back: that board is now
  created only once, on a deployment's first use of boards.
- A board whose requests are older than the newest 1,000 requests across all boards no longer looks empty: its
  request list, the delete check and the status-in-use check now read that board's own requests.

### Upgrade notes

- No migration. With no board left, the board pages show their empty state and board-pool sign-up is closed
  until an admin creates a board.

## [5.36.04] - 2026-10-26

The app loads again on the 5.36.x builds.

### Fixed

- The 5.36.01, 5.36.02 and 5.36.03 frontends showed a blank page for everyone ("Cannot access … before
  initialization" in the console): two board modules imported each other, and the production bundle evaluated one
  of them before the other was ready. The shared email check now lives in its own module. While the fix was
  prepared, the live frontend ran the 5.36.00 build; the backend stayed on 5.36.03.
- A frontend test now fails when production source under `frontend/src/` has a runtime import cycle (type-only
  imports are ignored), so a bundle that cannot start is caught before it ships.

### Upgrade notes

- Frontend only; no backend change since 5.36.03. A deployment running 5.36.01–5.36.03 should deploy this release.

## [5.36.03] - 2026-10-26

A tab opened before a deploy recovers by itself.

### Fixed

- A browser tab still running the previous build no longer breaks when it opens a lazily loaded part of the app
  after a deploy (for example Administration → System → Version showed no changelog, with "Failed to load module
  script … MIME type text/html" in the console): each deploy replaces the hashed files in `/assets/`, and the
  missing chunk was answered with the app's `index.html`. The app now reloads once when a chunk fails to load, which
  fetches the current build; a second failure of the same build is left to the page's own error state, so a real
  outage cannot loop.

## [5.36.02] - 2026-10-26

The website upload of a CDK deploy no longer runs out of memory.

### Fixed

- VocApiStack's SPA upload (`DeployWebsite`, CDK's BucketDeployment provider) now runs with 1024 MB instead of the
  128 MB default. At 128 MB `aws s3 sync` of the ~7 MB SPA used all of its memory, crawled at ~35 KiB/s and timed out
  after 15 minutes; CloudFormation's retry then finished it, so a deploy took about 35 minutes longer than it should.

### Upgrade notes

- The BucketDeployment provider function is replaced by one with 1024 MB (CDK names the singleton by its memory);
  CloudFormation creates the new one and deletes the old in the same deploy. Pay-per-use only.

## [5.36.01] - 2026-10-26

Feedback boards fixes from the live check: sign-in returns to the shared board, one +1 per person, a description per template, and fresher admin lists.

### Fixed

- Feedback boards: a board share link (`/board/<slug>`) opened signed out now returns to that board when the
  person signs in with the EMAILED link, not only with the typed code (the slug is remembered in the same browser
  with the pending sign-in) — [docs/feature-requests.md](docs/feature-requests.md#sign-in-a-separate-user-pool).
- Administration → Privacy & access → Boards: deleting a board from its editor goes back to the list without
  asking for the deleted board again (it answered 404 and logged a console error).
- Administration → Privacy & access → Boards: after a board is saved (its audience, name, template fields…), the
  board list and the Feedback boards page show the saved board at once instead of the old one until the list
  had refetched; a deleted board leaves the list at once too.
- Feedback boards: one +1 per person per request. The reporter (whose +1 is filed with the request) and anyone
  who already supports a request see "Edit my +1" instead of "+1", and `POST /feature-requests/{id}/supports`
  answers 409 `already_supported` to a second +1 by the same email (it used to count twice as a support while
  supporters stayed 1). Requests that already carry such a duplicate keep it until someone removes it.
- Feedback boards: the request description follows the board's template. Its hint names what that board asks for
  (a service board no longer says "Describe what the customer needs."), and it is required on Sales feature
  requests and Customer service issues boards only; on Beta feedback and Blank boards it is optional ("Description
  (optional)"). The API enforces the same rule on `POST`/`PUT /feature-requests…` (it used to accept an empty
  description everywhere while the form required one everywhere) — [docs/feature-requests.md](docs/feature-requests.md).

### Upgrade notes

- API callers of the feedback boards: `POST /feature-requests` (and a `PUT` that sends `description`) on a
  `sales` or `service` board now answers 400 `description is required` for an empty description.

## [5.36.00] - 2026-10-26

Feedback boards: several shareable boards (Sales feature requests, Customer service issues, Beta feedback, Blank), each with its own audience, fields, statuses and link, configured in Administration → Privacy & access → Boards.

### Added

- **Feedback boards**: several boards instead of one company-wide feature-request board, each for a team or an
  audience. `/feature-requests` lists them as cards (template, audience, request count, Copy link to the share link,
  Open; admins also Edit and Delete, and a gear to the admin section); `/feature-requests/{slug}` is one board, with
  its own fields, statuses and totals (`?request=` deep links as before). The standalone `/board` lists the boards a
  board-pool user may use (one board opens directly) and `/board/{slug}` is one board; an old `/board?request=<id>`
  opens the request's board. See [docs/feature-requests.md](docs/feature-requests.md).
- **Templates**: Sales feature requests (customer, deal, revenue impact and amount; totals customers, committed and
  at-risk USD), Customer service issues (kind, severity, reference, steps, people affected; +1 = "also affected"),
  Beta feedback (area, outcome, rating, https link; average rating) and Blank. Fields come from a fixed catalogue and
  can be switched on, off or required per board; statuses (up to 8, the first is the initial one) can be renamed,
  reordered, added and removed. Everything a template sets stays editable.
- **Audiences** per board: `company` (the company domains), `list` (allowed domains and/or email addresses) or
  `anyone` (any address that verifies itself). A board someone may not use answers 404 on every board and request
  route. `anyone` boards are rate-limited: per poster per board 20 new requests and 100 +1s a UTC day, 500 new
  requests per board a day (429 `rate_limited`). No moderation: a signed-in post shows at once.
- **Administration → Privacy & access → Boards** (`/admin?tab=access&section=boards`, admin-only): the company
  domains, the list of boards with New board (pick a template), and a board editor (`&board=<id>`) for name, link
  name with share-link preview, description, audience, fields, statuses, Archive and Delete (only an empty board;
  archive one with requests).
- API: admin-only `POST/PUT/DELETE /feature-requests/boards[/{id}]`, `GET /feature-requests/boards[/{slug_or_id}]`
  for every user of a board, `GET /feature-requests?board=` and `POST /feature-requests {board, fields}` (both
  default to the seeded board, so older clients keep working); 409s `slug_taken`, `status_in_use`,
  `board_not_empty`, `board_archived`, `board_limit`.

### Changed

- The nav item "Feature requests" is now **Feedback boards** (LISTEN), in all 9 languages, with the same route
  `/feature-requests`; old links keep working.
- The company domains moved from the participant email card to Administration → Privacy & access → Boards (same
  setting). The participant email card keeps external people, the daily cap, the sender name and the
  email-configured line.
- Request status, fields and totals follow the request's board (a status is one of the board's keys). Promote moves
  a request to `planned` only on a board with that status.
- Board-pool users see only the boards whose audience admits their email, and the board pool's sign-up admits an
  email that ANY non-archived board would admit (read from a derived row `SETTINGS` / `board_audience` in the
  participants table that every board save rewrites).

### Upgrade notes

- The first board listing after the upgrade creates the board **Sales feature requests** (`brd_sales`, slug
  `sales-feature-requests`, audience `company`). Every existing request has no board and reads as this board's,
  with its statuses unchanged; no migration script runs.
- An `anyone` board lets ANY email address sign up to the board pool and post on that board (rate-limited, no
  moderation). Such an account still reaches only the board routes, and only the boards that admit it.
- VocCoreStack enables TTL (`ttl`) on the `voc-feature-requests` table, so the `anyone` boards' daily rate-limit rows
  expire. It is an in-place update of the same table (no replacement, no data change); the other items carry no
  `ttl` and never expire.

## [5.35.04] - 2026-10-26

e2e suite only.

### Fixed

- e2e `network.spec.ts`: the "connection cut mid-answer" check also accepts a tab that has already recovered the
  server's finished answer (a short answer replaces the "connection closed" alert before the check looked). Found in
  the 5.35.03 sharded production run (1,040 passed, this 1 failed).
- Frontend tests: the feature-request "closes a deleted request" case waits for the closed dialog instead of reading
  it once, so it no longer fails under a loaded test run.

## [5.35.03] - 2026-10-25

Fixes from the 5.35.02 live verification: agent PR/FAQs use the review evidence, clearer run results, assistant page context and Stop, votes, translated plugin names, accessibility, model capacity without waiting, and more faithful design-system extraction.

### Fixed

- Autonomous agents, PR/FAQ and PRD writing: the press release, both FAQs and the PRD document now read the run's
  evidence (the scope's review count and window, the problems with their counts, quotes from the cited reviews) and
  a revision's brief. They used to reach only the first, analysis, step, so an Internal FAQ built on 108 reviews
  said "I have no customer feedback from the last 30 days". The PR/FAQ templates ask for a neutral document voice
  and evidence-backed numbers, which also applies to PR/FAQs written from the project page
  ([docs/autonomous-agents.md](docs/autonomous-agents.md#what-the-steps-read-and-send)).
- Autonomous agents: a research report's title is cut on a whole word with "…" ("…baggage and unpaid… — 2026-10-25
  19:51 UTC"), not mid-word. The default research title from a question does the same.
- Agent Runs tab, "What it produced": each document is listed by its title and version (v1, v2, v3) and linked to it,
  and its project is named while the run is paused, even when the run created the project after the project list
  was loaded.
- Agent Runs tab: a run closed after it needed a human no longer shows "Needs a human: the workflow asks for a
  human." as an error. Closing removes the run's `error`, and `GET /agents/{id}/runs/{run_id}` answers `error: null`
  for runs closed before this release. The pause stays in the run's journal.
- e2e (`s2-agents`, `s3-personas-documents`): the run-follow and run-history steps open "Show technical log" before
  reading the event log and close a run that ends at needs_human through its decision card; the persona edit step
  finds the Personas-tab card by the persona's name.
- AI assistant: every message's page context now names the page it was sent from, so a conversation that moves from a filtered Categories page to Problem Analysis no longer reads the new page as contradicting, and retracting, an earlier answer.
- AI assistant: after **Stop** the tab no longer sends a save the server refuses (409); it waits for the server's `stopped` copy and saves its own only when the server has none.
- AI assistant: **Regenerate** shows on the last answer also when its turn ends on a tool call (an answer closing with a navigation suggestion had Copy but no Regenerate).
- Room votes: `POST /voting-sessions/{id}/submit` on a closed or expired vote whose row or project was deleted answers **410** `gone`, as `/config` does, instead of 409 `closed` ([prioritization](docs/prioritization.md)).
- Administration → Sources and Data sources: plugin names and descriptions are translated in all nine languages instead of the English manifest text ([plugin architecture](docs/plugin-architecture.md)).
- Accessibility: a memory's **+1** / **Still true** button is announced with the memory it confirms (every card's button had the same name), and each pasted review's date field names its review ("Date of review 2 (required)").
- Data Explorer: an avatar folder of an imported persona (or an older persona id) reads "Persona · <date>" instead of its raw `persona_…` id ([data lake structure](docs/data-lake-structure.md#data-explorer)).
- API: the shared DynamoDB client pools 32 connections, enough for one request's whole read fan-out; `voc-metrics-api` logged "Connection pool is full, discarding connection" under load at botocore's default of 10.
- Administration → AI models: `GET /settings/model/capacity` answers at once from the stored quotas (marked `stale` when older than an hour) and the `voc-settings-assist` worker re-reads Service Quotas in the background; a cold load took 5.2 s. Only a deployment's very first reading is read while the screen waits ([deployment](docs/deployment.md)).
- Design references (GitHub and live websites): the components read from a repository's CSS or measured in the
  page now win over the model's version of the same component (by name), so the stored design keeps what the
  model dropped or guessed. A GitHub repository's Badge keeps every tone (`info`, `aim` …, up to 8 variants per
  component), Input / Select keep their whole focus ring (outline, ring border colour, glow), a Switch keeps its
  width and its knob, and `shadow-sm` / `shadow-2xl` resolve to the repository's own `--shadow-*` tokens (Tailwind's
  default only when it defines none); `color-mix()` values are computed. Components gain an optional `width`
  and `focus.border_color` / `focus.shadow` ([docs/company-context.md](docs/company-context.md)).
- Design references from live websites: a page's filled buttons are kept one per background (a coloured
  call-to-action and a white nav button are two Button variants, not one), and a hover or focus colour comes only
  from a stylesheet rule whose selector matches that element; a model-guessed hover is dropped.
- Company → Design system: the save row's **Discard changes** now drops a logo drafted with "Use this logo" and
  the "Use as design system" banner too, like the banner's **Discard**; the saved logo shows again.
- Company → Design system → Components: the editor now keeps a component's width and its whole focus ring
  (border colour and glow, editable under "Hover and focus") and allows 8 variants like the server. Before, saving
  after "Use as design system" silently dropped them, and a Badge with 7 tones could not be saved at all.

## [5.35.02] - 2026-10-25

Fixes from the sharded production e2e run and the logs: persona saves when a project is deleted mid-generation, fast and throttle-safe model capacity, design references read component classes and theme variants, assistant-added participants keep their origin, and the e2e suite runs safely in parallel.

### Fixed

- Persona generation (`voc-job-persona-generator`): a project deleted while its personas are being generated now
  ends the job as "The project was deleted while its personas were being generated" (a terminal 404: no retry, no
  async-failure DLQ message, no ERROR) instead of a generic "Please try again" after every avatar was billed. The
  project is re-checked before the avatar batch, so no avatar is made for a deleted project, and avatars made just
  before the delete are removed. Each refused persona write logs its DynamoDB `cancellation_reasons`; a persona row
  that already exists (a redelivered job) is kept and the rest of the set is saved; a transient transaction conflict
  is retried. The project's `persona_count` is recounted from its personas, so it is right when an agent appends.
- Background jobs: a progress or status update for a job whose row no longer exists (its project was deleted, or
  it expired) is logged at INFO with the reason, not as an ERROR with a traceback.
- Administration → AI models: `GET /settings/model/capacity` answered in 14.5-15.9 s on first load (Service Quotas
  pages ~1,050 Bedrock quotas). The Anthropic token quotas and their codes are now stored in the aggregates table
  (`SETTINGS#model_quotas`), used for an hour, then re-read by quota code in parallel; the full listing (100 per
  page) runs only on first use or when a model joins the allowlist. Same response shape
  ([docs/deployment.md](docs/deployment.md)).
- Administration → AI models: under load Service Quotas answered `TooManyRequestsException` and every quota showed
  "Quota unknown". The Service Quotas client now retries adaptively, the by-code refresh runs at most three reads at
  a time, and a throttled refresh or listing answers with the stored reading marked `"stale": true` (shown as "Last
  stored reading"), retried after a minute.
- Design references: an `ftp://` (or any other non-https) link said "plain http:// pages are refused". The add form
  and the API's 400 now name the scheme that was typed ("ftp:// addresses are refused"), in all nine languages.
- Design references from GitHub: plain CSS component classes are now read (`.btn-secondary` / `-ghost` / `-danger`,
  `.input`, `.badge-*`, `.tab` / `.tab-active`, `.select`, `.switch`; `@apply` and plain declarations), the other
  themes (`[data-theme=light]`, `:root[data-mode=light]`, `.dark`, `prefers-color-scheme`) are kept as a "Theme
  variants" table in the reference's guidelines, Tailwind v4 `@theme inline` self-aliases no longer hide radii, and a
  stylesheet is parsed whole instead of its first 20,000 characters. An SVG-only logo is named in the guidelines
  with a request for a PNG / JPEG / WebP export; SVG stays refused
  ([docs/company-context.md](docs/company-context.md)).
- Participants added through the AI assistant (`add_participants` card) were stored with origin `manual`.
  `POST /participants/lists/{list_id}/members` now takes an optional `origin: 'assistant'` (only `manual` or
  `assistant`; anything else, `feature_request` included, is a 400) and the card sends it
  ([docs/participants.md](docs/participants.md)).
- e2e suite (sharded runs): a spec's own cleanup deletes only what that spec recorded. `s2-99` deleted the project
  `s3` was generating personas for (same shard ledger), which failed s3 steps 02-11; `s2-04` now confirms the
  "Start a run now?" dialog that Run now opens since 5.35.00.

### Upgrade notes

- The settings Lambda role gains the read-only `servicequotas:GetServiceQuota` on this account and region's
  `bedrock/*` quotas. Deploy `VocApiStack` (with the API stage refresh, `npm run deploy:api`).

## [5.35.01] - 2026-10-25

Design-system references (404s, duplicates, URL messages, logo into the draft, no centring-margin tokens), the MCP Bearer challenge, and the e2e suite updated to the current app with a 30-minute sharded run.

### Fixed

- Company → Design system: a website reference whose page answers 404 / 410 now fails with "The page was not found
  (HTTP 404); check the address", a 5xx with "The site answered with an error … try Fetch again later", and only a
  bot challenge or HTTP 401 / 403 / 429 with "The site blocked the secure browser" (before, every HTTP error read
  as a block). The `voc-design-capture` log now names the browser session id, the page host and a failure reason
  code with the HTTP status ([docs/company-context.md](docs/company-context.md)).
- Company → Design system: reading a live website no longer turns the page's centring margin into a spacing token
  (example.com gave "page-padding 203.25px" at the 1440 px viewport). Equal auto side margins and fractional px
  values the page never used are dropped from the extracted spacing.
- Company → Design system: adding a reference whose address is already a (non-archived) reference is refused
  with 409 naming it (`POST /settings/design-system/references`; case, default port, trailing slash and fragment
  are ignored; websites, GitHub and Figma alike) instead of starting a second paid browser session and model call.
  The add form says so while typing and offers **Fetch again** on the existing reference.
- Company → Design system: an address that cannot be added now says why beside the field (not https, not a web
  address, no site name, a user name or password, localhost) instead of only greying out **Add reference**.
- Company → Design system: **Use this logo** puts the logo into the unsaved draft, like **Use as design system**;
  it becomes the company logo only on **Save design system** (Discard keeps the old one). The route
  `POST /settings/design-system/references/{id}/logo` now answers `{logo_id, logo_url}` without saving, and
  `PUT /settings/design-system` takes `logo_id`. The "Replace the current logo?" dialog is gone.
- Company → Design system: archiving a link reference no longer says "The file is kept"; it says the link and what
  was read from it are kept.
- Global MCP (`POST /mcp/global`): a revoked, expired, unknown or forged token, or one whose minter is disabled, now
  gets `401` with `WWW-Authenticate: Bearer realm="voc-mcp-global", error="invalid_token"` and the JSON-RPC error
  (code `-32001`), so MCP clients see the Bearer challenge. Before, API Gateway renamed the handler's header to
  `x-amzn-Remapped-WWW-Authenticate`. The endpoint's token authorizer is now the global MCP function itself (the full
  credential check, never cached), and an `ACCESS_DENIED` gateway response turns its Deny into that 401; the inline
  Node shape-check authorizer `voc-mcp-token-authorizer` (function and log group) is removed, so VocApiStack has
  2 fewer resources ([docs/mcp.md](docs/mcp.md)).
- e2e suite: each run keeps its saved sessions under its own `$E2E_OUT/.auth` (`E2E_AUTH_DIR` overrides), so parallel
  shards no longer overwrite each other's login and land on `/login`. New `npm run e2e:prod:sharded -- <n>`
  (`e2e/scripts/run-sharded.sh`) runs the production suite in n parallel shards, each with its own output, run id,
  ledger and cleanup, and merges the reports; 6 shards take about 30 minutes ([e2e/README.md](voc-datalake/frontend/e2e/README.md)).
- e2e suite: specs follow the current screens again (project Edit / Delete in the card's actions menu, admin-only
  source tiles for e2e-user, the non-admin empty dashboard and two-step checklist, the six project tabs, connector
  runs in Admin logs, the "Generate personas now?" confirm, PR/FAQ wording, "Enable now" on a disabled form, the
  workflow name field, sharing by display name or email, analyze-url as an assist job, a typed objective title).
  The s3 avatar sweep reads the raw-data bucket from the VocCoreStack output when `E2E_RAW_BUCKET` is unset.

### Upgrade notes

- VocApiStack replaces the `/mcp/global` authorizer's function: CloudFormation deletes the
  `voc-mcp-token-authorizer-<account>-<region>` Lambda and its `/aws/lambda/voc-mcp-authorizer-…` log group, and
  adds an `ACCESS_DENIED` gateway response. Each `/mcp/global` request now invokes `voc-mcp-global-api` twice
  (authorizer, then handler). Run the API stage refresh after the deploy as usual (`scripts/refresh-api-stage.sh`).

## [5.35.00] - 2026-10-25

Fixes from a full live end-to-end test: autonomous agents (prompt leaking into PR/FAQs, review scope, project reuse, persona portraits), the assistant (Stop really stops, Regenerate, page filters), prioritization scores, decisions, and many smaller issues; the e2e suite now covers every screen and the 5.x features.

### Added

- Projects → Decisions: decisions can be deleted from the tab (Delete, after a confirm dialog; owners and editors
  only), through the existing `DELETE /projects/{id}/documents/{document_id}`
  ([docs/decisions-and-release-watch.md](docs/decisions-and-release-watch.md)).
- Workflow editor: a "Create a portrait for each persona" switch on Generate personas steps, and a "Length budget
  (words)" on Write PR/FAQ, Write PRD and Revise steps (`max_words`, 200–8,000)
  ([docs/autonomous-agents.md](docs/autonomous-agents.md#what-the-steps-read-and-send)).
- `POST /projects/{id}/document` takes `writer_context` (prompt-only context), `writer_instructions` (reach every
  writing step) and `length_budget_words`; `POST /projects/{id}/personas/generate` takes `keep_existing_personas`
  (add beside the existing personas instead of replacing them).
- AI assistant **Stop** now stops the answer on the server too (new route `POST /chat/conversations/{id}/cancel`,
  stored run status `stopped`): the run stops generating (no further Bedrock calls) within about 2 seconds, keeps
  the text so far, also the thinking when no text had appeared yet, and shows a **Stopped** marker, also after a
  reload. Before, the run went on in the background and a reload showed the full answer.
- e2e suite (`voc-datalake/frontend/e2e`): specs for the 5.00–5.34 features that had none — Participants (lists,
  people, project link, ask composer; an ask is sent only on the dev mock), the public unsubscribe page, the
  feature-request board and `/board` sign-in (a refused domain only; no code is ever requested), the Product tab's
  "Fill with AI assistant", workflow revision History, Radar (Scan now never pressed), project Decisions (create,
  edit, delete), every persona's avatar loading (project page and agent runs), and the Account / Administration /
  Company tabs, Home brief, review window and German Participants / Feature requests. `e2e/COVERAGE.md` maps every
  page, tab and flow to the spec that covers it, and names what is still missing and why. The existing specs follow
  the 5.x screens again, and the app has stable selector hooks for them (accessible names first, a few
  `data-testid`s; listed in `e2e/README.md`).

### Changed

- Autonomous agents reuse only projects they created themselves; any other project, however similar its name, gets
  a new project instead. Agent runs never remove a project's personas.
- Agent-generated personas get portraits by default, like the rest of the product (off with the step's switch, or
  for the whole deployment with `AVATARS_ENABLED=false`).
- The agents list polls while an agent's run is queued or running, so its status moves without a reload.
- Prioritization: an axis your saved ballot leaves unscored now starts on its own **Not scored** stop
  (shown as text and announced as "Not scored") instead of resting on 3, so choosing any value, 3
  included, counts as a score; **Clear** takes an unsaved choice back to Not scored
  ([docs/prioritization.md](docs/prioritization.md)).
- Prioritization: a row's team composite is now the scoring formula over the team's per-metric means,
  so every vote counts. Before, a partial ballot (for example the owner's, with one metric unscored)
  was left out of the headline as soon as any fully scored ballot existed, and the row read
  "2 reviewers" over the room ballot's number alone. Rows where every ballot is fully scored are
  unchanged.
- Room votes: `GET /voting-sessions/{id}/config` and `POST /voting-sessions/{id}/submit` answer
  **410** `reason: gone` for a session whose row or project was deleted (the ballot page says the
  proposal was deleted), and the facilitator `GET /voting-sessions/{id}` answers 404.
- AI assistant: `search_feedback` takes the period you name ("last 90 days", "all time") instead of always using the
  page's time range.
- Conversation titles are stored up to 120 characters (was 60); the list still shows two lines.
- Feature-request board: the list's search, status filter and sort are in the URL (`?q=`, `?status=`,
  `?sort=`), so a filtered board is a shareable link; changes replace the history entry
  ([docs/feature-requests.md](docs/feature-requests.md)).
- Radar releases: a release with no published date is labelled "Date not published, first found <day>" (the
  assistant says "first found <day>") instead of an approximate release day.
- Radar reads a brand with one request, `GET /radar/brands/{brand}/page?days=` (`{detail, releases, compare}`,
  [docs/radar.md](docs/radar.md#api-voc-radar-api)), instead of three parallel ones that made a cold
  `voc-radar-api` start a second environment. A `?brand=` link and the label settings start loading beside
  `GET /radar`. The detail, releases and compare routes stay for the AI assistant.
- Faster first loads ([docs/caching.md → First load](docs/caching.md#first-load)). The app shell no longer
  fetches the charts library (it rode in for a class-name helper) or the floating assistant panel and its
  markdown renderer (now loaded when the panel first opens): 1,699 KB → 937 KB of JS before any page renders
  (516 → 291 KB gzipped).
- Persona and document export menus: the PDF item is now "Print or save as PDF". It always opened the browser's print
  dialog (where "Save as PDF" writes the file, in every language's script and at vector quality), but was labelled
  "Download as PDF".
- Accessibility: the sidebar's navigation is a landmark named "Main" (in every language); a Personas-tab card is
  named by its persona and described by its tagline (the initial and the tagline no longer repeat in its name);
  Home's "<agent> needs your decision" cards and the empty assistant ("How can I help?") are named regions.

### Fixed

- Agent PR/FAQs no longer start with the writer's own prompt (reviews, memories, the conductor's message with run
  and project ids): the heading is the document title, and the document generator never stores a prompt DATA block.
- The agent's review analysis reads the last 30 days and every page of reviews (it read 7 days and one page, so a
  category with 108 reviews was reported as "1 reviews").
- Agent instructions such as "Keep documents short" reach every PR/FAQ / PRD writing step, with a length budget.
- The built-in workflow's "Maximum new personas" (`max_new`) now sets how many personas a run generates.
- The agents list shows Running (not Queued) for a run that has started; Runs → "What it produced" lists each
  document once.
- Agent pages show category labels, not ids (scope picker, "Watches: …", Run now); agent settings and workflow
  editor validation are plain sentences in every language.
- Pages stopped refreshing after their first change until a reload: on a project, the header's Public / Private
  badge (the Share dialog's Public → Private left "Public") and the Decisions cards (an edited decision kept its old
  values, and a second edit was refused as stale); on an agent, "This agent doesn't exist" after Run now or a
  decision. The breadcrumbs and the AI assistant's page context observed the page's cache entry with a fetch-less
  query, which replaced the page's own fetch; they now read the cache without observing it. A decision's save or
  delete shows on its card at once.
- Prioritization: the team score next to a room vote now updates when a ballot arrives and when the
  vote ends, without a page reload; the stats cards show a loading state (`aria-busy`) while the documents are
  read, instead of four zeros.
- Deleting a prioritization row or a project now closes the row's open room vote; the session used
  to stay open and readable.
- Projects: PRDs and PR/FAQs no longer read the company design system (Knowledge → Design system). Its tokens and
  reference summaries are prototype input only; in a written document the model took them for requirements (a PRD
  described an unrelated dashboard from a design reference). Research and personas never read it; prototypes still
  do ([docs/company-context.md](docs/company-context.md)).
- Prototype Enlarge overlay: Escape pressed inside the prototype closes the overlay again (#386, broken since
  prototypes were sandboxed to an opaque origin). The prototype's pin widget forwards an Escape it does not use
  itself to the app, which accepts it only from a frame inside that dialog, and the widget keeps doing so after the
  prototype rewrites its own page.
- Share dialog and project cards: a person whose Cognito username is a machine id (a UUID, as email sign-in pools
  assign) is named by their name, else their email, instead of the UUID.
- Project page at phone width: the tab bar wraps onto a second row instead of scrolling sideways with a hidden
  scrollbar, so Documents, Decisions and Participants are reachable with a mouse at 390 px.
- AI assistant: the panel header's **More actions** items (Notify me, Export, Reset button position) take a mouse
  click again; the conversation below used to catch it, so only the keyboard reached them.
- AI assistant: an all-time or long question answered from the newest 90 days of feedback no longer comes back as
  "nothing older is in the data"; the tool says the rest was not searched and points to exact counts.
- Renaming a conversation opens the field on its full name, not on the list's cut title with "…".
- The assistant launcher no longer floats over the open mobile navigation drawer, and every page keeps room at the
  bottom so its last control (e.g. the Categories CSV export) can scroll clear of the launcher.
- The floating assistant panel is named by its heading through a per-instance id.
- Feature-request board: clearing the search and then picking a status, or picking a filter right after closing a
  request, no longer brings back the old search or re-opens the request.
- Dashboard: when the counts cover only part of the window (e.g. Review date + All time), a visible note under the
  tiles says which range they cover and why, instead of only a hover title on "~297".
- Web Reviews: new reviews are stored as plain text (no `\.` escapes or `**` markers; glued sentences split).
  Older stored reviews display cleanly in the feed, review detail, Data Explorer, CSV/PDF exports and the
  assistant's feedback tools; stored data is not rewritten. See [docs/web-reviews.md](docs/web-reviews.md).
- Categories: the header and "Show all N categories" count the same rows; a review whose journey stage is
  `unknown` no longer shows an "Unknown" chip; the category editor shows a stored subcategory the configuration
  no longer lists instead of "None".
- Chart tooltips name every series ("Reviews", not "value") and format numbers in the reader's language.
- Accessibility: paste-review rows name their controls after the review ("Delete review 3"); the Administration
  source rows have no unnamed icon button; the data source wizard's filter chips expose `aria-pressed`; each Connect
  Revoke button names the token it revokes.
- Raw ids: the `add_participants` card names the list while the lists load; feedback-form channels read as the
  form's name; Data Explorer avatar folders read "Persona N · <date>"; built-in source names are translated in
  every language; the wizard summary names sources and categories by label; a space separates a supporter's
  email from the "Reporter" badge.
- Radar release scan: an undated release now takes the date written in its cited URL path
  (`/changelog/2026-07-30-…`) before falling back, the article-page date is read whichever order the meta
  tag's attributes come in, and an undated mention of a feature merges into its dated record instead of filing
  a copy under the scan day — the cause of every new release reading as the same "approximate" day
  ([docs/radar.md](docs/radar.md)).
- My objectives & KPIs: a KPI with a name but no target (or any other refused field) is marked next to the
  field before anything is sent, and a field error the server returns is shown on that field, instead of
  "Could not save. Try again.".
- Feedback forms: the widget's (and iframe's) rating buttons have accessible names ("Good (4 of 5)",
  "3 stars of 5: Good"), sit in a group named by the question and expose the chosen one as pressed; the cards
  say "1 Submission" (plural forms in all nine languages); counts being read show busy placeholders, never a
  stale or provisional 0.
- Data sources: the S3 Bulk Import dialog no longer tells you to "paste the token" (it has none); it asks for
  its settings in Administration.
- Personal-data redaction: a card number must now pass Luhn AND start with an issuer prefix that issues that
  length, so a Luhn-valid 13-digit timestamp or order id is no longer replaced with `[CARD]`
  ([docs/source-policies.md](docs/source-policies.md)). Memories no longer redact a bare digit run (an id or a
  timestamp) as a phone number; card numbers are still redacted, and the "Add memory" preview says the same.

### Upgrade notes

- Deploy every stack and the frontend (`npm run deploy:all`): the fixes span the API Lambdas (chat Stop, Radar
  page read, projects, the document generator's pin widget), the agent runtime (VocProcessingStack) and the Web
  Reviews plugin (VocIngestionStack). No IAM change: the stream Lambda reads the Stop marker with the `GetItem` it
  already holds. Stop markers expire through the conversations table's `ttl`.
- The Escape fix lives in the pin widget that a prototype carries from its build: prototypes built before this
  release keep the old widget, so Escape inside them still does nothing (the overlay's Close button works).
  Rebuild a prototype to give it the new widget.

## [5.34.00] - 2026-10-25

Dead and duplicated code removed, and fourteen new code-audit detectors that keep it out; a Bedrock-throttling retry that never fired is fixed.

### Added

- Code audit (`npm run audit:code`, [docs/code-audit.md](docs/code-audit.md)): fourteen new detectors, each its
  own `scripts/validate.sh` step that fails on a finding.
  - Python: `py_sfn_errors` (a Step Functions `Retry` / `Catch` error name no Lambda of the task can report),
    `py_shared_constants` (one constant value kept in several modules that ship together), `py_dead_params`
    (defaulted parameters no call passes, arguments every call spells the same, dead fallbacks for keys the
    bundled JSON config always has), `py_doc_refs` (comments and docstrings naming code, paths or routes that do
    not exist) and `clones_struct.py --kind function` (small whole-function copies that could share one home).
  - TypeScript: `ts_prop_usage` (optional component props no production call site passes; props every call site
    passes are listed as advice), `ts_css_tokens` (CSS custom properties, keyframes and classes nothing uses,
    following Tailwind v4 `@theme` utilities), `ts_mock_routes` (dev-mock routes no SPA call reaches, mock
    exports nothing imports), `ts_stale_refs` (comments naming a missing file, a test that does not exist, a
    false "pinned by" claim, or a vanished identifier), `ts_name_twins` (one small helper declared under the
    same name in two modules) and `ts_query_keys` (TanStack Query keys spelled inline in two files).
  - Repository contracts: `stack_outputs` (a CloudFormation output a script or doc reads that no stack
    declares), `repo_contracts` (undocumented or unread CDK context keys, `cdk.json` flags for modules the app
    never imports, npm scripts nothing runs or that name a missing file, orphan script files) and
    `doc_contract` (docs and steering files linking to missing files or anchors, citing paths or routes the code
    no longer has, or listing the API handlers out of step with `lambda/api/`).
- Code audit: new kinds on existing detectors. `py_route_callers` reports `called-no-route`, a request the SPA
  (every call site in `frontend/mock-coverage.json`) or the assistant's internal-API calls make that no route
  serves (a `{proxy+}` passes it to a Lambda that answers 404). `ts_reachability` reports `never-written`, an
  optional option member the CDK app or a script reads but nothing ever sets, so it always takes its default.
- Code audit: six new `patterns.py` rules, each pointing at the one shared helper: `utc-now-iso`,
  `ts-inline-is-record`, `ts-local-request-init`, `locale-manual-plural`, `ts-manual-plural`, `ts-json-equality`.
- CDK tests: every cdk-nag suppression (and every `appliesTo` item) must still suppress a finding in the default
  or the all-features synth, and every suppression regex must be anchored and escaped so it matches only the
  finding its reason names.
- `npm run check:mock` now also gates the SPA's raw `fetch` calls to the API base (the public unsubscribe and
  ballot config / submit routes), so they need a `mock-coverage.json` entry like every `fetchApi` call.
- Lockstep tests pinning the agent form's and the workflow editor's limits to the backend constants that
  enforce them.

### Changed

- Backend clean-up with no behaviour change. Timestamps, SHA-256 hashes, key prefixes shared by a writer and its
  readers (daily metrics, prioritization ballots, erasure jobs, memory imports, the failure messages the Logs page
  matches) and small helper copies now each have one home in `lambda/shared`. The data explorer, manual import and
  S3 import APIs share one admin-only middleware. The avatar prompt is read only from its JSON template.
- Docs: the steering files' route tables (logs, ballots), API handler lists and counts (20 handlers), page and
  component counts and test-setup instructions match the code again; `docs/plugin-architecture.md` drops its
  finished migration plan, and `docs/code-audit.md` no longer cites audit notes that were never in the repo.
- `voc-datalake/scripts/test-api.sh` no longer looks up the `ChatStreamUrl` output, which no stack has
  emitted since the assistant moved behind API Gateway; it streams from the API endpoint (the optional second
  argument still overrides it).
- One shared home for duplicated SPA and assistant helpers (plain-object guard, request options, list leniency,
  debounced value, JSON equality, language names, query keys, QR symbol settings, user references); the
  assistant's memory and company approval executors now go through the memory, company-context and design-system
  API modules. No user-visible change.

### Removed

- Parameters no caller ever passed, Python fallback copies of the avatar prompt config, forwarding functions that
  existed only for tests to patch, and the `BedrockThrottlingException` alias in the research step handler.
- npm scripts that duplicated gate steps or skipped the API stage refresh: root `dead-code`, `dead-code:prod`,
  `duplication`, `duplication:pairs`, `typecheck:python`, `test:acp-bridge` (the gate runs its own copies:
  `npm run validate`), and `voc-datalake`'s bare `deploy:core`, `deploy:ingestion`, `deploy:processing` (use
  `npm run deploy:infra`, or `cdk deploy <Stack>` followed by `bash scripts/refresh-api-stage.sh`).
- Six cdk-nag suppressions that matched no finding (stale grants, a queue cdk-nag already knows is a DLQ, an entry
  another always shadowed). Only template metadata changes; `cdk-nag` reports nothing new.
- `voc-datalake/cdk.json`: six CDK feature flags for modules the app never uses (ECS, EC2 launch templates,
  CodePipeline, SNS subscriptions). The synthesized templates are unchanged.
- Administration → Sources: the credentials section's **Test** button. It called
  `POST /integrations/{source}/test`, a route removed in #115, so it has answered 404 ever since and never
  worked; the source card's "Connected" badge still shows whether credentials are saved.
- Unused component options with their dead branches (a small tile size, a labelled ghost mark, an admin-route
  redirect target, the card without actions, disabled tag and dimension fields, and similar), and the unused
  "Delete" fallback label of the confirm dialog in all 9 languages.
- Unused design tokens: `card-fg`, `muted-fg`, `info-fg`, `aim-fg`, `panel-strong` and the utility mappings of
  `accent-glow`, `border-hover`, `chrome`, `chart-grid` and the sentiment aliases (the `--*` variables stay),
  five unused animations with their keyframes, and the `scrollbar-hide` class. The design-system guide lists
  only what exists ([docs/kiro-design-system.md](docs/kiro-design-system.md)).
- Dev mock routes no screen calls (batch prototype-pin updates, persona metrics, the legacy chat route, a `PUT`
  on prioritization, reading Radar settings, creating a participant directly).
- 31 shadowed plural base strings and the unused `categories:issues` strings from all nine locales.

### Fixed

- Research and document-generation workflows: a step throttled by Bedrock is now retried. The state machines
  retried on `BedrockThrottlingException`, but the Lambda reports `BedrockThrottlingError`, so the retry never
  fired and a throttled step failed at once.
- Stale comments and docstrings that pointed at moved files, renamed functions and tests that no longer exist.
- `npm run deploy:frontend` (`frontend/scripts/deploy.sh`) writes the same `config.json` as a CDK deploy:
  it now carries `features.email` and, on a deployment with `-c emailFrom`, the feature-request board's user
  pool (`board`), so a frontend-only deploy no longer hides the board sign-in and the email capability. It no
  longer writes `streamEndpoint` / `avatarsCdnUrl`, which the app never read. VocApiStack gains an
  `EmailAvailable` output (only with `-c emailFrom`) for it; a lockstep test pins the script, the stack and
  the app's config schema to one key set.
- JSON upload: the "Import N items" button and the preview heading no longer append an English "s" in every
  language (German showed "3 Elements importieren", Japanese "アイテムs"); the S3 upload status, and several French,
  Spanish and German "more items / more errors" counters, now use real singular and plural forms.
- Agents: the form accepts a cron expression up to 120 characters, the limit the API enforces (it stopped at 100).

### Security

- cdk-nag: the `AwsSolutions-IAM5` suppressions for DynamoDB index ARNs, bucket object ARNs, Lambda version
  wildcards and the CDK assets bucket are now anchored regexes that match only the finding their reason
  names. They had lost their backslashes, so the whole-bucket `/*` entry for the raw data bucket also silenced
  every prefix-scoped grant on it. Those prefix grants now carry their own reviewed suppression, one item per
  prefix, so a grant on a new prefix is reported. IAM policies are unchanged; only template `Metadata` changes.

## [5.33.01] - 2026-10-25

Fixes from the live check of the participants and feature-request board release.

### Fixed

- Feature-request board (`/board`): the emailed sign-in link no longer leaves its one-time code in the
  address bar or browser history after sign-in, and signing out of a board opened from that link no longer
  shows the false "opened in a different browser" warning. A shared `?request=` is kept.
- Administration → Privacy & access → Users → "Company domains and participant email": "Saved." now appears
  after a successful save (the form reloaded with the stored values and dropped the notice).
- Board sign-up refusals: the `voc-board-pre-sign-up` function's one ERROR log line per refused domain is now
  documented as expected (docs/feature-requests.md), carries only the code `domain_not_allowed`, and is pinned
  out of every ops alarm.
- Board sign-in email: the sign-in link is now also written out as text, so a mail client that shows only
  plain text still offers an address to open.
- Deleting a feature request or erasing a person (admin) no longer re-requests the deleted item right after
  (a 404 and a console error); the dialog closes and the lists refresh.
- AI assistant: the `add_participants` approval card's summary now names the participant list instead of
  showing its raw id.

## [5.33.00] - 2026-10-25

Participants (lists of people to ask for feedback, emailed asks) and an internal feature-request board with
revenue impact and its own email sign-in.

### Added

- **Participants** (VALIDATE → Participants, `/participants`): participant lists (employees, paid participants,
  beta customers, sales, customers, feature requesters, custom) with member counts; people with company, title,
  notes and tags; a person view with their lists and the asks they received; administrators can erase a person.
  Tabs Lists / People / Asks deep-link with `?tab=`. Routes under `/participants/*`. See
  [docs/participants.md](docs/participants.md).
- **Asks**: email chosen lists and/or people a subject, a message and one link — one of your feedback forms (the
  answer is then attributed to the person and the ask: `metadata.participant`) or any https page. Sent through
  Amazon SES in the background (at most 10 per second, a configurable daily cap, 500 recipients per ask), with
  Reply-To the asker and one-click unsubscribe (`List-Unsubscribe`). The Asks tab shows sent / failed / skipped /
  responded per ask and each recipient's status.
- **Project → Participants tab**: link lists and people to a project or invite new ones, see how many active people
  that reaches, "Ask for feedback" prefilled with the project and everyone linked, and the project's asks.
- **Unsubscribe page** (`/unsubscribe?t=…`, public) and the public `POST /unsubscribe` (always 200, with its own
  stage throttle in `lib/stacks/api-gateway.ts`). Nothing happens on page load, so mail link scanners cannot unsubscribe anyone.
- **Feature-request board** (LISTEN → Feature requests, `/feature-requests`): sales and field teams post a request
  with a description, customer, deal and revenue impact in whole US dollars (committed to pay, deal at risk, or
  none); others +1 it with their own customer. Totals per request (supporters, customers, committed and at-risk
  USD), sort, filter and search, a detail dialog deep-linked as `?request=<id>` with "Copy link". Admins set the
  status, delete, and **promote to project**: supporters and customer contacts become the request's participant
  list, linked to the project. Routes under `/feature-requests/*`. See
  [docs/feature-requests.md](docs/feature-requests.md).
- **Standalone board at `/board`** for people who are not app users: `/board/login` emails a sign-in link and a
  one-time code from the board's OWN Cognito user pool, and only addresses on the configured company domains can
  join. A board session is accepted by the board routes alone; the app's own user pool is unchanged.
- **Administration → Privacy & access → Users → "Company domains and participant email"**: the company domains
  (who may join the board), whether people outside them may be added as participants, the daily send limit and the
  sender name, plus whether email sending is configured and the board link to share.
- **AI assistant on Participants**: `list_participant_lists`, `create_participant_list` and `add_participants`
  (up to 200 people per approval card, every row shown, duplicates collapsed, invalid emails refused before the
  card) — bulk entry goes through the assistant. `voc-chat-stream` may now invoke `voc-engagement-api`.

### Upgrade notes

- **Two new tables in VocCoreStack**, `voc-participants-<suffix>` (people's emails and names) and
  `voc-feature-requests-<suffix>`, created empty; covered by `-c protectData` and by the teardown backup steps like
  every customer-data table. VocApiStack gains one Lambda, `voc-engagement-api`, the routes `/participants/*`,
  `/feature-requests/*` and `POST /unsubscribe`. Deploy VocCoreStack before VocApiStack (`cdk deploy --all` does)
  and end with the API stage refresh as always. Nothing to migrate.
- **Email is opt-in: `-c emailFrom=noreply@<your-domain>`.** Before setting it, verify the SES identity of that
  domain in the deployment region, leave the SES sandbox, and turn on the SES account-level suppression list for
  bounces and complaints. With it, VocCoreStack adds the board's Cognito user pool (`voc-board-user-pool`, Essentials
  feature plan, billed per monthly active user) and `config.json` gains `board` and `features.email: true`. Without
  it, asks answer `409 email_not_configured` and only app users can use the board. See
  [docs/deployment.md](docs/deployment.md#participant-email-and-the-feature-request-board--c-emailfrom).
- **Nobody can join the board until an admin lists the company domains** (Administration → Privacy & access →
  Users); the list starts empty.

## [5.32.00] - 2026-10-24

The Product tab is redesigned and its embedded chat replaced by a guided interview in the AI assistant.

### Changed

- **Project → Product tab redesigned.** One header (what the tab is for, how many of the 11 fields are filled, when
  the description was last saved), the company context strip, the description in five section cards (the product ·
  customers and problem · offering · goals and boundaries · notes; long text wraps, every field still saves on its
  own when you leave it), and internal documents and **Generate report** as side cards. The Chat / Upload / Both
  switch is gone: everything is always shown. See [docs/project-workspace.md → Product tab](docs/project-workspace.md#product-tab).
- **Fill with AI assistant** (Product tab header, editors only) opens the AI assistant on a new conversation with an
  interview request drafted (nothing is sent until you press send). The assistant asks about the empty fields one
  question at a time — product name, one-liner, target users, problem, current state, key features,
  competitors/differentiators, goals and metrics, constraints, non-goals, anything else — and then proposes ONE
  `update_product_context` approval card; the form shows the approved values at once.

### Removed

- The Product tab's embedded AI interview chat, and its route `POST /projects/{id}/product-context/interview` (the
  `assist_interview_turn` assist job). The AI assistant's guided interview replaces it.

### Upgrade notes

- `POST /projects/{id}/product-context/interview` now answers **404**. Nothing in the app calls it any more; an
  external script that did should use the AI assistant (or `PUT /projects/{id}/product-context`) instead. Deploy
  with `npm run deploy:infra` (or follow a bare `cdk deploy` with `scripts/refresh-api-stage.sh`) — the projects
  API sits behind `{proxy+}`, so no API Gateway method is removed, but the stage refresh is the standard step.

## [5.31.01] - 2026-10-24

A regression test for the Python test setup's layer-path filter.

### Fixed

- The test setup's layer-path filter is a small function with its own test, so a checkout whose path contains
  `layers` can never again lose the virtualenv's packages.

## [5.31.00] - 2026-10-24

Slimmer Lambda layers: crypto and lxml only where they are used, no copies of the runtime's SDK libraries, and a layer audit in the gate.

### Changed

- The Python dependency layers ship only what their functions use
  ([lambda-sizing.md → Dependency layers](docs/lambda-sizing.md#dependency-layers)). Unzipped size per cold start:
  - `ApiDepsLayer` and `ProcessingDepsLayer`: 39.4 MB → 20.5 MB (zipped 13.7 → 7.3 MB);
  - `IngestionDepsLayer`: 37.2 MB → 22.2 MB (zipped 14.1 → 7.9 MB).
- The CloudFront URL-signing crypto (cryptography, cffi, pycparser) is in a new `SigningDepsLayer`
  (VocApiStack, 16.8 MB). It is attached only to the five functions that sign avatar and prototype URLs: the
  projects API, its assist worker, the persona generator, the persona importer and the document generator.
- lxml is in a new `EmailIntakeDepsLayer` (VocIngestionStack, 12.4 MB). It exists only when the inbound-email
  intake is enabled, and only that function carries it. The webscraper parses with `html.parser` as before.
- Layers no longer carry their own urllib3, jmespath, python-dateutil, six or s3transfer, so the runtime's botocore
  runs on the runtime's own copies. They also drop console scripts, type stubs and packaged test suites.
  `scripts/build-layers.sh` now builds every layer directory, with the same recipe as the CDK bundling.
- New gate detector `scripts/audit/py_layers.py`, in the `audit: … + py_layers` step. It reports:
  - a layer library no attached function reaches, or one only a few reach;
  - a package the runtime already ships;
  - a function that imports a library none of its layers provides;
  - a layer a function never uses;
  - a venv that does not match the layer requirements.

  See [code-audit.md](docs/code-audit.md).

### Fixed

- The Python test setup no longer drops the virtualenv's packages when the checkout path contains
  `layers/` (it filtered `sys.path` by substring); only the repo's own `lambda/layers` build output is removed.

### Upgrade notes

- The next deploy publishes new versions of `ApiDepsLayer`, `ProcessingDepsLayer` and `IngestionDepsLayer`,
  creates `SigningDepsLayer` (VocApiStack), and updates every function that uses those layers. It also creates
  `EmailIntakeDepsLayer` if you deploy with `-c inboundEmailDomain`. Docker (or `CDK_DOCKER=finch`) must be able
  to build two more layer assets. There are no data or route changes.
- Local and CI Python environments install two more requirement files:
  `lambda/layers/signing-deps/requirements.txt` and `lambda/layers/email-intake-deps/requirements.txt` (see
  `voc-datalake/requirements-dev.txt`; the CI workflows already do). The `py_layers` gate step reports
  `version-mismatch` until `voc-datalake/.venv` matches the layer requirement files. Today that means
  `pydantic==2.14.1` and `websocket-client==1.9.2` for ingestion-deps.

## [5.30.01] - 2026-10-24

The CDK-contract audit step no longer judges CDK's own Lambda handlers.

### Fixed

- The release gate's `audit: py_reachability + py_env_contract + py_iam_contract` step failed on a fresh checkout
  (CI): it judged the Lambda CDK itself adds for the website deployment (staged from `voc-datalake/node_modules`)
  as repo code and reported its environment variables. Handlers staged from `node_modules` are now external, and
  the detectors' cached synth also refreshes when `package-lock.json` changes (a CDK upgrade can add functions).

## [5.30.00] - 2026-10-24

Workflow revision History, top categories on Release Watch, the code-audit detectors in the release gate, and the last owner-decided dead fields removed.

### Added

- **Workflow revision History.** The workflow editor (the workflow page and an agent's Workflow tab) has a
  **History** button: a dialog listing the saved revisions newest first (who saved each one, when, which one is
  current), each revision's step and arrow counts, and what restoring it would change. Admins can **Restore into
  editor**, which loads that revision into the unsaved draft; saving it then creates a new revision as usual.
  Anyone who can open the workflow can browse its history. See docs/autonomous-agents.md → "History".
- **`GET /workflows/{id}/revisions/{revision}`** (`voc-agents-api`, under the existing `/workflows/{proxy+}`
  route): one saved revision with its definition, `{workflow_id, revision, name, definition, saved_at,
  saved_by_username}`. Same read rule as `GET /workflows/{id}`; 404 for a revision the workflow does not have,
  400 for a revision number that is not 1–999999. No IAM or gateway change.
- Release watch (Dashboard → GitHub, and a launched decision on Project → Decisions) now shows each
  release's top categories before → after, by their configured names with grouped counts, each opening
  Categories filtered by it; a category new to the top three or one that grew says so in words
  ([docs/decisions-and-release-watch.md](docs/decisions-and-release-watch.md)).

### Changed

- **The code-audit detectors are now part of the release gate.** `scripts/validate.sh` runs every detector in
  `scripts/audit/` as its own `audit: …` step (the three synth-based Python ones together, after the vite build),
  plus the detectors' own tests and lint, and fails on any finding or a detector that cannot run; a further step
  fails when a detector exists with no step. `scripts/validate-affected.sh` runs only the detectors whose inputs a
  branch changed. A finding is fixed, or allowlisted in `scripts/audit/allowlists/<tool>.json` with a reason. See
  [Code audit → In the gate](docs/code-audit.md#in-the-gate).
- Internal clean-up, nothing visible changes: the SPA stops decoding saved-session fields the restore
  path never read (`title`, `kind`, `page` on `GET /chat/conversations/{id}`; the sessions list still
  reads them), stops mirroring the AG-UI run id and the `assistant.context` announcement in assistant
  thread state, and no longer decodes the setup returned by `PUT /projects/prioritization/config`
  (the page re-reads it). The assistant's `search_feedback` tool drops an internal truncation flag;
  its answer still carries the same truncation notice. API routes, payloads and the `/chat/stream`
  request are unchanged.

## [5.29.00] - 2026-10-24

Code-audit detectors you can re-run (dead and similar code), what they found removed, and the memory import fix.

### Changed

- The memory embedding model is fixed to Titan Text Embeddings V2: the `MEMORY_EMBED_MODEL_ID` override no
  stack ever set is gone (the IAM grant only ever allowed that model). The resolved-problems expiry
  (180 days) and the plugin circuit breaker (5 failures in 15 minutes) are constants; their never-set
  `RESOLVED_PROBLEMS_TTL_DAYS` / `CIRCUIT_BREAKER_THRESHOLD` / `CIRCUIT_BREAKER_WINDOW` reads are removed.
- **Code-audit detectors** (`npm run audit:code`, report-only, not a gate; tests `npm run test:audit`, lint
  `npm run lint:audit`): `scripts/audit/run-all.sh` runs every detector in `scripts/audit/`. Dead code: Python
  unreachable from real Lambda entry points, CDK env vars vs what each function's code reads, IAM grants no code
  path uses, API routes with no product caller, DynamoDB attributes written but never read (judged on an offline
  synth with each bundling command replayed); TypeScript members nothing reads or only writes, string-union values
  nothing produces, unreachable locale keys, SPA API functions only tests call. Similar code: structural clone
  finders for Python and TypeScript (renamed and near copies jscpd misses) and a rule engine for re-implemented
  helpers (DynamoDB paging, Decimal conversion, per-call AWS clients, init warming, inline admin checks, raw Bedrock
  calls, locale-less numbers and dates, clipboard, raw `{{count}}`). Every detector takes `--help` and
  `--json [PATH]`, exits 0 / 1 / 2, and allowlists with a mandatory reason; reports go to `.cache/audit/`. See
  [Code audit](docs/code-audit.md).
- Internal consolidation, no behaviour change: eight more DynamoDB query loops use the shared pager, the document
  generator reuses one S3 client per environment instead of building one per scratch read or write, category
  settings share the dimensions' field validator, and the i18n scripts share one source-file walker and flattener.
- The global MCP API (`voc-mcp-global-api`) builds its DynamoDB, Cognito and Lambda clients while starting up,
  not on its first request.
- Docs, tests and the AI assistant's Radar tool description use fictional companies and people only ("Example
  Air", "Acme"): the remaining real brand, airline and person names in examples are replaced (see
  [Radar](docs/radar.md) for the new example feed URL). No behaviour change.

### Removed

- `GET /memory/imports` (the import list) and `GET /radar/scan` (the last scan): nothing in the app called
  them. The Memory page keeps polling `GET /memory/imports/{id}`; the last scan is `last_scan` on `GET /radar`.
- `AVATARS_CDN_URL` on the persona generator and importer job Lambdas (neither builds a CDN URL), and the
  unread `manual_trigger` key in the payload of `POST /sources/{source}/run`.
- 48 unused UI strings from all 9 locales (old project-chat, data-explorer and filter copy, among others),
  and unread SPA state: the auth store's loading/error fields, the manual-import `isProcessing` flag, the
  theme store's unused setter, the decision's `decidedBy`, the ballot's `corrected`, the dimension
  metrics' `key`/`periodDays`, the agent run page's `nextCursor`, the scoring templates' `builtin` flag,
  and two unread fields of the CDK capacity report. No visible change.

### Fixed

- A memory page import longer than one chunk stopped after its first chunk: the memory extractor
  (`voc-memory-extractor`) now has the extract queue's URL and may send to it (that queue only), so it queues
  the next chunk.

### Upgrade notes

- Both removed routes sit behind the `/memory/{proxy+}` and `/radar/{proxy+}` resources, so they answer 404
  as soon as the API Lambdas are updated; no API stage change. Scripts calling them must stop.

## [5.28.00] - 2026-10-24

Clean-up: no tests in Lambda bundles, unused permissions and routes removed, dead code deleted, shared helpers instead of copies, and every number in the app language.

### Changed

- **Python Lambda bundles no longer ship tests or caches.** Docker bundling copied whole trees, so every
  Python function's zip carried `shared/test/**`, `__pycache__/` and `*.pyc` (the staging excludes only
  shaped the asset hash). Every bundle is now built by one helper that ends by removing test files, test
  directories, caches and `.env*` files; `voc-metrics-api` goes from 15 MB to 2.1 MB on a developer
  checkout (4.9 MB on a fresh clone). See docs/deployment.md → "What a Python Lambda bundle contains".
- **Agent run views no longer carry `review_window`.** `GET /agents/{id}/runs` and `GET /agents/{id}/runs/{run_id}`
  (and the 202 of `POST /agents/{id}/run`) drop the field; nothing in the app, the assistant or `/mcp/global` read it.
  New runs no longer store it, nor the agent's `last_run_finished_at`, nor a plan step's `approved_at` (none was
  read; existing rows keep them, harmlessly).
- **Unused Python helpers removed** (no behaviour change): the never-called `fetch_with_retry` HTTP helper and
  other dead shared functions, and the `plugins/_shared` package no longer imports every plugin module when one is
  imported. A new test fails when a module's `__all__` exports a name no other production module uses, so a dead
  helper can no longer hide behind an export.
- Internal Python consolidation, no behaviour change: one DynamoDB query pager, one Decimal-to-JSON
  conversion, table-driven API error answers, shared admin checks, and one helper for the image,
  attachment and tool-use Bedrock calls (same requests on the wire).
- **Numbers and decimals follow the app language everywhere.** Counts are grouped ("26,622", de "26.622",
  pl "26 622") and decimals use the language's mark ("4.5", pl "4,5") on the Feedback Forms cards and the
  submissions dialog, the Prioritization evidence panel and team scores, Release Watch, the Dashboard's
  "By dimension" and GitHub Issues cards, Settings → Logs, Memory's review tab and the file sizes of uploads,
  CSV imports and the S3 browsers (large files now show MB instead of thousands of KB). The English PDF reports
  group their counts too ("2,083 problems"); the translated Categories report writes them in the reader's
  language.
- **Counts inside sentences follow the app language's grouping too.** Every translated sentence that carries
  a count ("Your workspace has 16,799 feedback items", "1,200 shown of 16,799", badges, limits such as
  "Enter 1–9,999 days") now groups it like the figures around it (de "16.799", pl "16 799"), in all nine
  languages; plural forms are still chosen from the number itself. Positions and versions ("Review 3", "v12")
  stay as they were. The AI model test's "tokens/min" figure no longer picks its plural from a formatted
  string. A test fails when a new string spells a count without the number format.
- **The metric tiles' trend is translated.** The screen-reader text ("Increased by 15%") is now in all nine
  languages, with the locale's percent spelling, and a fractional change keeps its decimal.
- **Dates use one formatter.** The submissions dialog, the S3 import list, Plans, Account and the morning brief
  show the medium date and short time of the app language; the Dashboard's "nothing in this window" note writes
  the newest day as "Jun 15, 2026". A date-only value (`YYYY-MM-DD`) is now shown as that calendar day in every
  time zone instead of the day before west of UTC.
- **Export menus close on Escape** and return focus to their button (document and persona export).

### Removed

- Environment variables and IAM grants no function read: `voc-chat-api` loses `FEEDBACK_TABLE`,
  `AGGREGATES_TABLE`, its feedback read, aggregates read-write and `bedrock:InvokeModel` grants (it only
  stores conversations); the processor/aggregator role loses its projects-table read and `PROJECTS_TABLE`;
  every ingestor loses `DEPLOY_ACCOUNT_ID`, `DEPLOY_REGION`, `PRIMARY_LANGUAGE` and `PLUGIN_ID`; webhook
  functions lose `FEEDBACK_TABLE`, `PLUGIN_ID` and their feedback-table read-write grant; `voc-retention`
  loses `RETENTION_FUNCTION` (it re-invokes itself by its own name).
- **`GET /data-explorer/stats`**: no screen called it. Use `GET /data-explorer/buckets` and `GET /data-explorer/s3`
  to browse the data lake ([Data lake structure](docs/data-lake-structure.md)).
- **`GET /memory/stats`** (admin memory counts): no screen called it ([Memory](docs/memory.md)).
- **`PUT` and `DELETE /projects/{id}/personas/{persona_id}/notes/{note_id}`** (edit / delete a persona research note):
  no screen, assistant tool or MCP tool called them. Adding a note (`POST …/notes`) is unchanged.
- **Five API routes nothing in the app called any more** (no screen, assistant tool, plan step, `/mcp/global` tool or
  agent runtime): `POST /projects/{id}/personas` (create a blank persona; generate and import are unchanged),
  `GET /scrapers/{id}/runs` (run history; `GET /scrapers/{id}/status` and `GET /logs/scraper/{id}` remain),
  `POST /workflows/import` (the editor's Import still loads a file into the draft, which Save / Save as stores),
  `GET /settings/categories/reprocess/{job_id}` (the latest job and cancel remain) and `GET /feedback-forms/{id}`
  (the form list carries every field; update and delete are unchanged).
- Dead code in the dashboard and the assistant Lambda, with no user-visible change: SPA API wrappers nothing called (the `api.*` project shortcuts, `getPersonas`, `getFeedbackForm`, `getScraperRuns`, the workflow import, single reprocess-job and memory-update calls), unused props and hook results, a never-shown "Remix" next-step hint, and the translation keys the UI never used (about fifty, in all nine locales). The backend routes are unchanged.

### Fixed

- The "Copied" state of the Feedback Forms and Settings → Sources copy buttons and of the export menus no longer
  leaves a timer running after the card or menu closes.
- The feedback form stats and submissions reads are validated at the API boundary: a malformed answer shows an
  em dash or drops the one bad row instead of breaking the card.

### Security

- The feedback-forms API no longer falls back to allowing every CORS origin when `ALLOWED_ORIGIN` is unset;
  it fails closed like every other API Lambda. Deployed stacks are unaffected (CDK sets `'*'` for this
  function explicitly, for the embeddable widget).
- The webhook role can no longer read, write or delete feedback items; the processing and retention roles
  are now the only roles that can delete them.

### Upgrade notes

- Every Python Lambda's code changes (smaller bundle), so the next deploy updates all of them in place.
  No resource is replaced: logical ids are unchanged; only code, environment variables and IAM policies
  differ (and the order of VocCoreStack's cross-stack outputs).
- The memory, persona-note, persona-create, scraper-runs, workflow-import and reprocess-job routes answer 404 once
  the API Lambdas are updated. `GET /data-explorer/stats` and `GET /feedback-forms/{id}` are explicit gateway
  methods, so they disappear only with the API stage refresh that `npm run deploy:infra` (or
  `deploy:api`) ends with; after a bare `cdk deploy`, run `bash voc-datalake/scripts/refresh-api-stage.sh`. Scripts
  calling any of the removed routes must stop.

## [5.27.00] - 2026-10-24

Lambdas back at one vCPU with cheaper code: init-time clients, one-pass DynamoDB decoding, lighter metric, log and aggregation work.

### Changed

- **No Python Lambda runs above one vCPU any more.** Python handlers use one core, so the eight functions doubled
  on 2026-10-20 got no faster above 1,769 MB; they are back at 1,769 MB with the CPU behind their breaches made
  cheaper: `voc-agent-heartbeat`, `voc-briefing`, `voc-logs-api` 3,538 → 1,769 MB; `voc-metrics-api`,
  `voc-projects-api`, `voc-integrations-api`, `voc-memory-scanner` 3,072 → 1,769 MB; `voc-radar-api` 2,048 →
  1,769 MB. `voc-aggregation-processor` goes 1,024 → 1,536 MB (68.8 % CPU p95 on bulk-delete batches). A synth test
  now refuses any Python function above 1,769 MB ([Lambda sizing → Back to one vCPU](docs/lambda-sizing.md)).
- **Lambdas build their AWS clients while starting up, not on their first request.** The agents, radar, logs,
  projects and ballots APIs, the heartbeat, conductor, briefing, memory scanner, memory retention, retention and Radar
  scan workers (and the `$LATEST` copies of the SnapStart APIs) used to spend most of a cold request building the
  DynamoDB client; that now happens during Lambda's init. In a simulation the first request uses 75–85 % less CPU.
- **Every Lambda's DynamoDB reads decode their items in one fast pass** (the shared DynamoDB resource), with the same
  values as before. This is what makes the metrics API's long walks cheaper, and it helps every list read.

- **The aggregation processor (`voc-aggregation-processor`) uses far less CPU on bulk deletes.** A run of
  consecutive `REMOVE` stream records in a batch is now reversed with one conditional write per distinct counter
  (and one per day for the sentiment average) instead of one write per record per counter — 852 requests became
  183 on a 100-record batch copied from production. The aggregate rows end exactly where one-at-a-time reversal
  left them: when a counter cannot take the whole run (it sits below it), that counter falls back to one decrement
  per record. Inserts and edits are unchanged. Log lines of a run are grouped per phase rather than per record
  ([Processing pipeline](docs/processing-pipeline.md)).

- **The metrics API (`voc-metrics-api`) uses far less CPU per request.** Its DynamoDB reads decode the returned
  reviews in one fast pass instead of the SDK's per-attribute parse, the day-by-day walks behind `/metrics/*`,
  `/feedback/entities` and the `/feedback` list read only the fields they count or filter on, and `/feedback`
  then fetches just the page it returns in full (one `BatchGetItem` of at most 100 reviews). Problem Analysis
  skips similarity comparisons that cannot match. Every answer is the same as before; the heaviest list and
  filtered-metric calls take about a quarter to a half of their former CPU and answer sooner. Nothing to do on
  upgrade.

- `GET /logs/summary` (Administration → System → Logs) now asks DynamoDB for each source's row count instead of reading
  and redacting up to 1,000 rows per source and type only to count them. Same numbers; during an incident with
  hundreds of failures per source the route uses about a ninth of the CPU and answers several times faster.
- `GET /radar/brands/{brand}/compare` reads the Radar brand list and the source profiles once per request instead of
  twice, and the Radar API reuses its table object: about 15 % less CPU on that route, same response.

### Upgrade notes

- Nine Lambda memory sizes change (eight down to 1,769 MB, the aggregation processor up to 1,536 MB); nothing else to
  do. Re-run `scripts/capacity/capacity-query.sh --hours 168` about a week after deploying.

## [5.26.00] - 2026-10-23

A default autonomous agent, grouped counts on every metric tile, and no more canned review replies.

### Added

- Every deployment now starts with a default autonomous agent, **Autonomous Product**. It is created the first
  time an admin opens Agents, gets its own copy of the built-in workflow and a threshold trigger (10 reviews per
  category in 7 days), and starts **disabled**, so it runs and costs nothing until an admin enables it. A
  deployment that already has agents (archived ones count) gets nothing new, and archiving the default agent never
  brings it back ([Autonomous agents → Default agent](docs/autonomous-agents.md#default-agent)).

### Changed

- Home's tiles group their counts the way the Dashboard does ("26,622 reviews", not "26622"), in the app
  language. Every metric tile now formats numbers itself, and Problem Analysis's header stats use the same
  tile instead of a copy of it. The Dashboard and Categories PDF headers group their counts too.

### Removed

- The review modal and the review page no longer show "Suggested Responses" (fixed canned replies with
  copy buttons).

## [5.25.04] - 2026-10-23

Every Lambda's logs expire.

### Fixed

- The Lambdas CDK creates itself (S3 auto-delete and bucket-notification providers in `VocCoreStack` /
  `VocIngestionStack`, the website deployment in `VocApiStack`) now log to stack-owned log groups with a 14-day
  retention, like every other function. Lambda used to create their groups with no retention, so those logs never
  expired. A synth test fails on any function without a retained log group.

### Upgrade notes

- The cross-region export providers cannot be reached this way; set their retention once, and give the provider
  groups left from earlier deployments a retention or delete them. See
  [docs/deployment.md](docs/deployment.md#log-retention-of-cdks-own-provider-lambdas).

## [5.25.03] - 2026-10-23

Problem Analysis PDF totals and a chart warning.

### Fixed

- Problem Analysis → Export PDF counts every problem of the period (the header and each subcategory), like the page's
  tiles, instead of only the problems listed; a subcategory whose list was cut to the largest says so
  ("2083 problems (largest 471 listed)").
- Categories: the sentiment gauge no longer logs "The width(-1) and height(-0.5) of chart should be greater than 0"
  when it mounts; every chart container now has a first-paint size (checked by a test).

## [5.25.02] - 2026-10-23

Dead API routes removed.

### Removed

- `GET /feedback/problems/resolved`, `PUT` / `DELETE /feedback/problems/{problemId}/resolve` and `POST /radar` from
  `VocApiStack`. They were wired to Lambdas with no such route and answered 404; resolving a problem is
  `GET` / `PUT /settings/resolved-problems`, and Radar's writes are under `/radar/{proxy+}`. A new CDK test
  (`api-route-liveness.test.ts`) fails on any API method whose Lambda registers no matching route.

### Upgrade notes

- Deploy with `npm run deploy:infra` (it refreshes the API stage), or the removed methods stay live on the stage.

## [5.25.01] - 2026-10-23

Feedback samples are nested.

### Fixed

- The even feedback sample behind personas, research and documents is now one fixed ordering of the whole window:
  a smaller sample is always the start of a larger one, so pages read with `offset`/`limit` never repeat or skip a
  review, and a sample trimmed to fit the model's context still covers every day of the window.

## [5.25.00] - 2026-10-23

Personas and research read the whole window, Problem Analysis counts every review, and category routing uses names.

### Added

- Generated personas and research reports store `input_feedback_ids`: the reviews the model read, in prompt order
  (at most 500), so the corpus behind each one is kept (#236; ported from #429 by @aws-bryan).

- `GET /feedback/problems` (metrics Lambda, Cognito, read-only): the Problem Analysis tree aggregated on
  the server over the whole window — counts, urgent counts, sentiment, root cause and sample review ids per
  problem, through the caller's category/source scope, the page's filters and the 20 s walk budget
  (`is_partial` / `scanned_through` when it stops early). See [docs/problem-analysis.md](docs/problem-analysis.md).
  (ported from #429 by @aws-bryan)

### Changed

- Persona, research and document generation now read every review the chosen window and filters match and take an
  even, deterministic sample across the whole window, instead of the newest reviews only — one big import day no
  longer becomes the whole corpus. Filters, the date basis and the caller's category/source access apply as before; a
  channel filter reads `gsi5-by-channel`. See [docs/project-workspace.md](docs/project-workspace.md#which-feedback-a-generation-reads)
  (ported from #429 by @aws-bryan).

### Fixed

- **Problem Analysis** (`/problems`) counts every review of the period instead of the newest 2,000: the page
  reads the server-aggregated tree instead of paging `/feedback` in the browser. The "Showing the newest …
  reviews" line is gone; a caveat shows only when the server could not read the whole period, or lists only
  the largest 2,000 problems (every count still covers them all). An expanded problem shows up to ten example
  reviews with its total. (ported from #429 by @aws-bryan)

- Projects: the persona, research and document wizards now filter feedback by the category NAME reviews store.
  Before this, a category added on the Categories page sent its internal id (`cat_…`), which matched no review, so
  the job ran on no feedback (ported from #429 by @aws-bryan).
- Feedback forms: the form editor's category routing stores the category and subcategory NAME, so submissions
  from a form routed to a category added on the Categories page are tagged with that category instead of its
  internal id (`cat_…`). A form saved earlier with an id still shows the right category, and the next save
  stores the name.
- Feedback forms saved before this release with a category routing stored as an id (`cat_<uuid>`) now file
  their submissions under the category's name: `POST /feedback-forms/{id}/submit` maps the stored id to the
  configured name, so nothing has to be re-saved.
- Deploy: a connection failure or timeout reaching Bedrock while accepting a model agreement
  (`VocWebSearchStack`, model-access half) no longer fails the custom resource and rolls the stack back. The
  model is reported `UNAVAILABLE` with the exception class as `errorCode`, and the deploy goes on; deploy again
  to retry. Other Bedrock errors still fail the deploy (ported from #429 by @aws-bryan).

### Upgrade notes

- `GET /feedback/problems` lists at most the 1,000 largest problems (every total still counts all of them,
  `problems_truncated`), each with at most 3 similar wordings, and merges at most the 5,000 largest distinct problem
  texts per subcategory by similarity (`similarity_partial`), so the answer stays well under Lambda's 6 MB and the
  29 s API limit on very large windows.
- A generation's feedback read now covers the whole window (at most 50,000 matching reviews or about 20 seconds of
  reading), so it costs more DynamoDB read capacity than the old newest-first read on large windows. The pre-checks of
  `POST /projects/{id}/personas/generate` and `/research` still stop at the first matching review.

## [5.24.01] - 2026-10-23

Tests only.

### Fixed

- A restricted viewer's channel-filtered list, categories, summary and entities are tested to give the same answer
  through `gsi5-by-channel` as through the day walk, and to show only the categories they may see.

## [5.24.00] - 2026-10-23

A channel filter reads only that channel's reviews, so every channel answers exactly, however big its import.

### Added

- A `gsi5-by-channel` index on the feedback table (`VocCoreStack`), keyed on the review's channel and processing time,
  with a slim projection. See [docs/dimensions.md](docs/dimensions.md).

### Changed

- `?channel=` on Categories, Dashboard, the feedback list and every `/metrics/*` view reads that
  channel through the new index instead of walking every review of every day. A channel of 70 reviews inside a
  25,000-review import day is read in about 0.1 s (it was missing before), and a channel of 25,000 in about 2 s;
  counts are exact up to 100,000 reviews in the window (before: 5,000). The feedback list fetches only its page of
  full reviews. Search and release watch with keywords still use the day walk.

### Upgrade notes

- Deploying adds one index to `voc-feedback`. DynamoDB builds it from the existing reviews by itself (no migration
  script); CloudFormation waits for it, a few minutes for tens of thousands of reviews. `VocCoreStack` deploys before
  `VocApiStack`, so the API uses it only once it exists; a table without it falls back to the old walk.
- Cost: each review write also writes a small index row (a few hundred bytes); still pay-per-request.

## [5.23.06] - 2026-10-23

Tests only.

### Fixed

- A 5.23.05 item-filter test failed the type check; it now asserts the condition exists before reading it.

## [5.23.05] - 2026-10-23

Tests only.

### Fixed

- The AI assistant's feedback lookup is tested to send the channel filter to DynamoDB on both the date and the
  category walk, and only the exact channel filter (not tags or dimensions) is sent there.

## [5.23.04] - 2026-10-23

A channel filter finds its reviews in a big import.

### Fixed

- Categories, Dashboard, the feedback list, search and the AI assistant now find every review of a small channel
  (`?channel=`) in a large import. Before, the item walks stopped at their candidate cap (5,000 rows) and matched the
  channel only afterwards, so a channel whose rows sat past the cap showed nothing even though the channel list
  counted them (a 26,000-row CSV: `google_play` counted 70, listed 0). The channel is now part of the DynamoDB
  filter on the date and category indexes.

## [5.23.03] - 2026-10-22

Tests only.

### Fixed

- The inline logo preview's limits are pinned by tests: an empty body, an image over 5 MB and an answer without a
  `Content-Type` are refused, and an image of exactly 5 MB is shown.

## [5.23.02] - 2026-10-22

Logo previews encode their bytes directly.

### Fixed

- Company logos and reference logo previews (Knowledge → Company → Design system) are turned into `data:` URLs
  from the image bytes instead of through `FileReader`, which refused the fetched image on Node 22 and failed the
  quality-gates CI. What the page shows is unchanged.

## [5.23.01] - 2026-10-22

Tests only.

### Fixed

- The closed-card fields on `PUT /settings/my-onboarding` are now exercised against a DynamoDB table (repeat
  closes, the other fields kept, per-user scope, a bad value stores nothing).

## [5.23.00] - 2026-10-22

Home cards can be closed, and Home no longer carries dashboard shortcuts.

### Added

- Home → the "<agent> needs your decision" card has an **X** that closes it for that waiting run, for this user on
  every browser (`PUT /settings/my-onboarding {dismiss_decision_run}`; the GET lists the 50 newest closed runs as
  `dismissed_decision_runs`). Closing decides nothing: the run still waits on the agent's Runs tab and the sidebar
  badge still counts it, and a later run that stops for a person shows a new card. See
  [docs/briefing.md](docs/briefing.md).
- Home → the "Subscribe to the morning brief" card has an **X** that closes it for this user
  (`subscribe_prompt: dismissed`); Account → Morning brief still subscribes.

### Removed

- Home's **Open dashboard** button and **Open the dashboard when I sign in** switch. The dashboard stays in the
  sidebar, and the start-page switch stays on Account → Preferences.

### Upgrade notes

- Frontend and `VocApiStack` (the settings Lambda) deploy together; no new resources, no data migration.

## [5.22.00] - 2026-10-22

The design system now holds component styles, read from a website or a GitHub repository.

### Added

- Knowledge → Company → Design system → **Components**: buttons, inputs, cards, badges, tabs… each with up to 6
  variants (primary, outline, ghost…), their colours (or a colour token), border, radius, padding, size, font and
  shadow, hover and focus states, and a live preview; saved with the rest of the design system (`components` on
  `GET`/`PUT /settings/design-system`, up to 30).
- Live-website and GitHub references extract components with their styles: measured from the rendered page (and its
  hover/focus rules), or read from the repository's component sources (`cva`/Tailwind variant maps resolved to the
  repository's tokens). Each reference preview shows its components; **Use as design system** merges them by name and
  the banner counts them.
- The prototype, PRD and PR/FAQ prompts get a Components section and are told to use these styles; the Build prototype
  dialog lists component styles among what the design system provides.
- An example HTML snippet per component (advanced), rebuilt from an allowlist on the server and shown only in a
  sandboxed frame.

### Changed

- Applying a reference no longer appends a component list to the guidelines (components are their own section).
- After adding a reference the type goes back to Live website; a preview's font line shows each family's first name.
- A GitHub reference read uses up to 21 GitHub requests (was 13).

### Fixed

- The company logo and a reference's logo preview were blocked by the site's image policy; they are now loaded and
  shown inline without widening that policy.
- A reference's "fetched" time is stamped when its read finishes.

### Upgrade notes

- Deploys VocIngestionStack (the capture role may now store the logo preview under `company-context/design/`)
  and VocApiStack.

## [5.21.00] - 2026-10-22

Set up the design system from a live website or a GitHub repository with one click.

### Added

- Knowledge → Company → Design system → references: **Live website** (the new default). The page is opened in the
  AWS-managed secure browser (the one Web Reviews uses) and its colours, fonts, corner radii, spacing, logo and look
  are read from the rendered page and one screenshot.
- Every reference now shows what it yielded (colour swatches, fonts, counts, the logo) and a **Use as design system**
  button: it loads the reference into the editor as a draft with a change summary ("6 new, 2 updated", "Guidelines
  added"); nothing is saved until you press Save. **Use this logo** sets the reference's logo.
- `POST /settings/design-system/references/{id}/apply` (returns the unsaved draft) and
  `POST /settings/design-system/references/{id}/logo` (administrators). References carry `extracted_design`.
- A new Lambda, `voc-design-capture`, in VocIngestionStack (its own least-privilege role: the managed browser,
  Bedrock, the design-system rows only).

### Changed

- GitHub references read the whole repository tree and pick its design files (CSS variables, Tailwind `@theme`, theme
  and palette files, font faces, token JSON, logos, `components/ui`, theme docs) instead of only the top folder, so
  repositories that keep their design in sub-folders are read properly. Public repositories work without a token.
- Colour tokens also accept `oklch()`, `oklab()`, `lab()` and `lch()`.
- A reference being read shows "Reading…" and the page refreshes it until it is ready.

### Security

- Website and logo URLs are checked against the outbound URL policy (https, public addresses only) when added, after
  the page has loaded, and on every redirect of a logo download; logos must be PNG, JPEG or WebP and at most 2 MB.

### Upgrade notes

- Deploys VocIngestionStack before VocApiStack (`npm run deploy:infra` does this, then refreshes the API stage).
  Needs Amazon Bedrock AgentCore Browser in the region. Anonymous GitHub reads are limited to 60 requests an hour;
  one repository read uses up to 13.

## [5.20.00] - 2026-10-21

Prioritization scores rows on the metrics your team chooses; the document wizard's AI drafts start from what you
typed; prototypes can follow the company design system by choice.

### Added

- Prioritization → **Scoring setup** (administrators): name your own metrics (1–8 in use), give each a weight, say
  whether higher or lower is better, and what 1 and 5 mean. Templates: Current default, RICE, ICE and Value vs Effort.
  Metrics are archived, never deleted, so stored scores are kept. Everyone else sees **How scoring works** with the
  metrics, their share of the score and their direction. See [docs/prioritization.md](docs/prioritization.md).
- `GET /projects/prioritization/config` (signed-in) and `PUT /projects/prioritization/config` (administrators;
  `{axes, base_version}`, 409 when someone else saved first).
- Project → Build prototype → Also read: **Design system** (colours, type, spacing, guidelines and reference designs),
  ticked by default when the company has one, disabled with a link to set one up otherwise
  (`use_design_system` on `POST /projects/{id}/build-prototype`; absent = on, as before). The "Built from" footer
  says when it was used.

### Changed

- The board's sliders, team score, sorting, row summary, explainer and the phone ballot follow the configured
  metrics. The score is `Σ weight × value / Σ weight` over the metrics a person scored (a lower-is-better metric counts
  as 6 − value); the server now computes it too (`composite` on each row).
- `GET /projects/prioritization` and the public `GET /voting-sessions/{id}/config` include the metrics (`axes`); a
  score for an archived or unknown metric is refused with 400. The AI assistant describes the configured metrics.
- Project → Generate PRD / PR/FAQ, step 3: the AI drafts start from what you typed. A title, description or answer you
  wrote is improved and expanded, never replaced; empty fields are drafted from feedback
  (`POST /projects/{id}/documents/suggest-brief` takes `title` ≤ 200 and `feature_idea` ≤ 4,000 characters;
  `POST /projects/{id}/prfaq-autofill` also takes `answers`, up to 5 × 4,000; over a limit = 400). Drafting the five
  answers waits until the title and description are filled, and says so. Both AI buttons look and behave the same
  ("Draft with AI" / "Improve with AI").
- Design-system text that names a category a user cannot see is hidden from them, in Knowledge → Design system and in
  the prototype, PRD and PR/FAQ prompts they start.

### Fixed

- A typed customer answer could come back empty from the AI draft.
- "Built from" footers now show company context and memories for documents without web searches.

### Upgrade notes

- No migration: with no setup saved, the board uses the four original metrics and weights (impact 40, time to market
  30, strategic fit 20, confidence 10), and existing scores keep counting.

## [5.19.01] - 2026-10-21

"Other" can be granted to a restricted user.

### Fixed

- Administration → Privacy & access → Users → access: **Other** (reviews without a category) is offered as a category
  to grant, and `PUT /users/{username}/category-access` and the AI assistant's `set_user_access` accept `other` even
  though it is not a configured category. Before, the grant was refused as "not configured", so a restricted user could
  never be shown the Other row.

## [5.19.00] - 2026-10-21

Every review shows up in the category breakdown, every memory is tagged with its categories, and "Give full access"
no longer grants restricted sources.

### Added

- An **Other** row on Categories and the Dashboard category chart: reviews no configured category claims (no category,
  the fallback, or a category since removed from the configuration). The breakdown now adds up to the total; clicking
  the row lists those reviews (`category=other`). A restricted user sees it only when Other is granted.
- `voc-datalake/scripts/memory/backfill_categories.py`: tags existing memories with the categories they are about
  (dry run by default, `--apply` writes only the tags). See [docs/memory.md](docs/memory.md) → "Category tags".

### Changed

- Administration → Privacy & access → Users → access: **Give full access** now selects every category and every
  source that is not restricted, what a never-limited user sees. A restricted source is still granted separately.
- Every memory write is tagged with the categories it is about: hand-added, edited, merged and duplicate memories are
  classified from the configured list, not only extracted ones.

### Fixed

- The all-time category breakdown summed to less than the total (16,295 vs 17,066).
- A restricted user could read company memories about another category written in other words.

### Upgrade notes

- After deploying, run the memory backfill once as a dry run, then with `--apply`
  (`.venv/bin/python scripts/memory/backfill_categories.py --region <region> [--apply]` from `voc-datalake/`). It makes
  one Haiku call per untagged memory.
- Optional: run Administration → Taxonomy → Reprocess (processed reviews) to move reviews filed under removed categories
  into today's categories; until then they count under Other.

## [5.18.00] - 2026-10-21

A user with limited category access sees only their categories: their reviews, their counts and their category names.

### Added

- Dashboard, Categories and the Home tiles show restricted users a short note naming the categories they can see.
- Administration → Privacy & access → Users → access shows the user's current category and source rule, with a
  **Give full access** action (all categories and every source, restricted ones included; Save applies it).

### Changed

- Category names stay hidden too: a restricted user never sees another category's name through memory, company
  context (vision and objectives), resolved problems, research/document/persona grounding, the morning brief or the AI
  assistant, which no longer states how many categories the workspace has. The memory extractor tags the categories
  a memory names. See [docs/categories.md](docs/categories.md) and [docs/memory.md](docs/memory.md).
- People who cannot set up the workspace no longer see the "workspace is empty" welcome or the setup steps of the
  Home checklist; a restricted user with nothing visible is told which categories they can see, or to ask an
  administrator.

### Fixed

- A restricted user's totals now match their category totals for every window, all time included; a read that stops
  early says so (`partial_reason: 'time_budget'`, `scanned_through`).
- The project wizard could list built-in category names to a restricted user.
- Radar's comparison counted a review stored twice as two.

### Upgrade notes

- No data migration. Memories created before this release carry no category tags; for restricted users they are
  filtered by the category names their text mentions.

## [5.17.01] - 2026-10-21

Three Polish leftovers found on the live check.

### Fixed

- The morning brief's "Ask the assistant" button on a personal note is written in the brief language.
- Administration → System → Alerts shows the monthly cost with the language's decimal mark (Polish "1,70 USD").
- The Radar trend chart's sentiment axis uses the language's decimal mark ("-0,5").

## [5.17.00] - 2026-10-20

The morning brief follows the language you use the app in, and dates and numbers follow it everywhere.

### Changed

- The morning brief is written in the language you use the app in, unless you pick one under Account → Morning
  brief → **Brief language** ("Same as the app" by default, now shown before you subscribe too). Refresh on Home
  sends the app language (`POST /settings/my-briefing/refresh` takes an optional `{language}`; GET/PUT
  `/settings/my-briefing` carry `language_source: ui | chosen`). The scheduled brief and its email use the stored
  language, which follows the app while the source is `ui`. See [docs/briefing.md](docs/briefing.md).
- Dates, times and numbers follow the app language everywhere (Projects, Dashboard feed, Home tiles, Administration →
  System → Alerts, Agents, Data Explorer, Data sources, logs, the assistant's saved-document title); scores use the
  language's decimal mark ("+0,08"). PDF reports keep English dates.

### Fixed

- A reader who never subscribed got the morning brief in English on Refresh while using the app in another language.
- One name for the morning brief in Polish, Spanish and Korean.
- The Dashboard feed shows the translated sentiment, not "negative".
- Radar review counts use the language's plural forms (Polish "4 opinie").
- Data sources run frequencies ("Manual only", "Every 15 minutes") are translated.
- Polish AI-model labels in Administration → AI models.
- AI assistant: a conversation deleted in another tab or browser is no longer requested on every page load (a 404
  and a console error); the app forgets it after one try and opens a new empty conversation.

### Upgrade notes

- Stored brief preferences without `language_source` follow the app's language; a PUT naming only `language` counts
  as an explicit choice. No migration.

## [5.16.01] - 2026-10-20

Tests for the translation tool.

### Changed

- The pure parts of `voc-datalake/frontend/scripts/fix-i18n.mjs` (answer parsing, plural forms, list values,
  `--lang`) moved to `fix-i18n-helpers.mjs` with their own tests, run by `scripts/validate.sh`. No change to what
  the tool does.

## [5.16.00] - 2026-10-20

The app is now available in Polish.

### Added

- **Polish** as a ninth interface language (Account → Preferences → Language: "Polski"), with Polish plural
  forms. The morning brief can be written and emailed in Polish too.

### Changed

- The translation tool (`voc-datalake/frontend/scripts/fix-i18n.mjs`) uses Claude Haiku 5.5 and still sends each
  string with the page it belongs to and the UI code that shows it. It now takes `--lang <code>` to translate one
  language, adds the plural forms a language needs beyond English (Polish "few" / "many"), translates list values
  such as suggested responses, and leaves a failed string missing instead of filling it with English, so a
  re-run retries it.

## [5.15.00] - 2026-10-20

Radar set up in one place, one review window everywhere, a cache that only refreshes when reviews change, and
a full pass for clearer, readable screens.

### Added

- **Radar brand list** in Administration → Sources → Radar (up to 25 brands, each with its domains) drives the
  news and release scan (`GET`/`PUT /radar/brands`). Reviews reach Radar only from a source marked **Radar
  source** with a brand: a scraper, a Web Reviews page, an app connector or a CSV/JSON upload. A review with an
  unknown brand is refused, never filed with your own feedback. See [docs/radar.md](docs/radar.md).
- The AI assistant can read Radar and create Radar scraper sources (writes still need your approval); Home shows
  Radar cards.
- **One review window everywhere**: clicking a review on Dashboard, Categories, Problems, Radar, Home or in an
  assistant answer opens it in a window above the page (`?review=<id>`), with Copy link, sentiment in words
  ("Negative · 90 %"), the language name and similar reviews in the same language first. Back and Escape close it.
- **Account menu** at the top right: your initials open name, email, role, My profile and Sign out. The
  sidebar no longer shows your name or a Sign out button.
- **Caching**: API reads are answered from a warm-container memo and with ETags (`304 Not Modified`), and the app
  keeps feedback data for 5 minutes, so nothing is re-read until reviews, categories or settings change. See
  [docs/caching.md](docs/caching.md).
- `GET /metrics/sentiment` takes an optional `category`. With one category selected, the Categories sentiment
  card shows that category ("Sentiment · Technical Support").
- `POST /projects/prioritization/rows` also accepts `{project_ids: [...]}` (up to 25), so Prioritization loads
  with one request instead of one per project. `{project_id}` still works.

### Changed

- The /chat page has a collapsible conversation rail. Each conversation's Rename, Delete and Close live in one
  "More actions" menu, and export and notifications are labelled menu items.
- Assistant answers are plainer. They follow length requests, give Radar sources as short titled links, flag
  small samples, fold several tool steps into one "Looked at N things" row, and keep each conversation's draft
  to itself. Full screen stays full screen after a link.
- Text wraps instead of being cut off across the app (cards, tiles, menus, headings, tables) in every language
  and at 200 % text size. Numbers, percents, chart axes and dates follow the app language. The Radar comparison
  becomes stacked cards on narrow screens.
- Header controls share one height, one centre line and one neutral border, and the theme button is round like
  the account avatar.
- Costly or outside actions ask first: Data sources "Run now", persona generation and other AI generation. A new
  scraper defaults to Manual only.
- Naming: "Data sources" and "Source settings" are used everywhere. Radar sources read "Radar · <Brand>". Data
  Explorer says "100 shown, more available". Memory gets an "All statuses" filter.
- Eight Lambdas doubled under the 60 % CPU rule: Radar API to 2,048 MB; integrations, projects and metrics APIs
  and the memory scanner to 3,072 MB; logs API, briefing and agent heartbeat to 3,538 MB. See
  [docs/lambda-sizing.md](docs/lambda-sizing.md).

### Fixed

- Prioritization: saving one slider no longer resets the other three scores to 0.
- Radar: totals, trend and theme counts match the review list (duplicate imports counted twice), and a day's
  reviews show only that day, including the newest day. The review window shows the rating.
- Categories: the Overall Sentiment gauge is readable (number in the centre, words below in high-contrast text,
  a screen-reader description). The subcategory chip shows its label. The header total is formatted ("17,066
  reviews").
- Problems: the partial-period notice and the progress wording ("800 reviews read so far").
- The phone time-range menu no longer opens off the left edge of the screen.
- Feedback form delete, Data Explorer "Load more", Memory list refresh, the stale paste-draft notice, the "App"
  wording when deleting a review page, and agent failures reported as "not valid JSON".
- Conversations continue after a reload or a route change. Escape closes only the top-most layer.

### Security

- Per-user live routes (for example `/memory/imports/{id}`, `/chat/conversations/_list`) answer
  `Cache-Control: private, no-store`. Cached reads use `private, no-cache` with `Vary: Authorization`, never
  `max-age`, and each cache entry is keyed by the caller's access scope.

### Upgrade notes

- Deploys every stack; no data is migrated or deleted. Three version counter rows are created the first time
  data changes: `METRIC#meta/data_version` and `config_version` in `voc-aggregates`, and
  `SETTINGS#radar/version` in `voc-radar`.
- Radar brands now come from the brand list. Brands set on older source profiles are still merged in, and the
  old Source policies checkbox shows as a read-only note.
- The eight resized Lambdas cost about twice as much per call (pay-per-use). The integrations SnapStart cache
  goes from about $5.85 to $11.70 a month. Re-measure with `scripts/capacity/capacity-query.sh --hours 168`
  after a few days.

## [5.14.00] - 2026-10-18

Every Lambda sized to stay under 60 % of its memory and CPU.

### Changed

- The Lambda sizing ceiling is now **60 %** for both peak memory and CPU, for every function (it was 70 %, and
  60 % only for variable-payload memory). See [docs/lambda-sizing.md](docs/lambda-sizing.md).
- 25 functions get more memory, which on Lambda also means more CPU, measured in production over 14 days:
  - to 1,769 MB (one vCPU): agent heartbeat, briefing, feedback processor, logs API, agents API, ballots API
    and research step;
  - to 1,536 MB: agent conductor, memory scanner, integrations, metrics, projects, memory and scrapers APIs;
  - to 1,024 MB: aggregation processor, email intake, data explorer, Radar, settings, manual import and
    S3 import APIs;
  - to 512 MB: global MCP API, users API and the GitHub Issues webhook; to 256 MB: the MCP token authorizer.
- The 2026-10-06 Power Tuning pins (metrics, projects, agents, ballots, memory, settings) are kept as history
  and no longer exempt those APIs from the CPU rule.

### Upgrade notes

- Deploys VocApiStack, VocProcessingStack and (with the email inbox on) VocIngestionStack; no data change.
- Cost: a function's duration charge grows with its memory (worst case +50 % for 1,024 → 1,536 MB, +73 % for
  1,024 → 1,769 MB, +100 % for a doubling), usually less because the calls get faster. At current volumes that is
  cents to a few dollars a month. The SnapStart cache for the integrations and memory APIs rises from about
  $3.90 to $5.85 a month each.

## [5.13.01] - 2026-10-18

### Fixed

- Administration → Sources → Radar showed "Loading..." forever when the Radar overview could not be read;
  it now says so with **Try again**, and never claims that no brand is tracked.

## [5.13.00] - 2026-10-18

Radar setup in one place, and one scrollbar per page.

### Added

- Administration → Sources → Radar now starts with **Brands tracked**: each brand with its 90-day review
  count, its website domains and the source profiles feeding it, an **Add a brand** link to Privacy &
  access → Source policies, and a three-step **How Radar works** (add a brand, bring its reviews in,
  releases from the scheduled or on-demand web search). See [docs/radar.md](docs/radar.md).
- `GET /radar` brands carry `sources`, the ids of the source profiles that name the brand.
- The Radar page (`/radar`) has a **Configure** link for admins, and its empty state opens the Radar setup.

### Fixed

- A second, page-level scrollbar on Radar (and on any page with screen-reader-only text far down): the
  page's content scroller is now the containing block of its positioned children.

## [5.12.00] - 2026-10-18

Account uses the same top tab bar as every other page.

### Changed

- Account (`/account`) replaces its ten-item left rail with five tabs on the shared tab bar (the design
  system's segmented tabs, as on Company, Memory and the project pages): Profile (details, change
  password, sign out), Preferences (language and theme, Home setup and "How it works", assistant
  notifications and bubble position, this browser), Morning brief, Objectives, and Access & tokens (my
  access, MCP tokens). Each tab is a deep link, `/account?tab=<id>`; see
  [docs/account-vs-admin.md](docs/account-vs-admin.md).
- Links into Account now use `?tab=`: Home's brief Settings link and "Customise in Account" open
  `?tab=briefing`, Company's objectives link opens `?tab=objectives`, and "Go to settings" (shown when no API
  endpoint is set) opens `?tab=preferences`.

### Upgrade notes

- Bookmarks of the 5.09–5.11 form `/account?section=<id>` keep working: each opens the tab that now holds
  that card and is replaced by its `?tab=` URL.

## [5.11.01] - 2026-10-18

Polish found by the 5.11 live check.

### Fixed

- Feedback detail showed journey stage and impact area as stored ids ("post_purchase"); they now read
  as labels ("Post purchase").
- Agents → Run now could show the workflow id while its name was loading; it shows a placeholder, and
  the id only when the workflow cannot be read.
- Dashboard bar-chart source names were cut short on wide screens; the label axis has more room from
  the `sm` breakpoint up (phones keep the narrower axis).

## [5.11.00] - 2026-10-18

Second pass from the live verification: readable charts on phones, linkable Administration places.

### Changed

- Administration tab and section switches update the URL (`?tab=&section=`), so Back and copied links
  keep your place; switching tabs keeps an unsaved brand draft.
- Home's morning-brief card is a one-click Subscribe with a "Customise in Account" link; every brief
  setting lives on Account → Morning brief ([docs/account-vs-admin.md](docs/account-vs-admin.md)).
- Dashboard "Feedback by Source" is horizontal bars (top 8 plus "Other sources"); chart number axes use
  compact ticks (10K) sized to fit.
- Project documents can be linked directly (`/projects/{id}?tab=documents&doc=<id>`); Decisions →
  "PR/FAQ ready" opens that PR/FAQ.
- Source labels read web-review hostnames as domains ("trustpilot.com") and app names that already end in
  their platform the same way as the rest ("Example Air (iOS)").

### Fixed

- Dashboard axis labels and 5-digit ticks were cut off on phones.
- Data Explorer processed records showed raw category ids; Categories keywords did not use the configured
  category names; feedback dimension values without a label showed lowercase ids.
- Copy, error messages and docs that still pointed at "Settings → …" or pre-5.09 Administration tabs now
  name the current places (e.g. Administration → Taxonomy → Categories).
- A closed, expired or full vote page no longer shows instructions about fields that are gone; a refused
  ballot keeps its form so it can be sent again.
- After a plan is approved the assistant says it is running and that the plan card shows each step's
  result, instead of "I haven't seen any results yet".

## [5.10.00] - 2026-10-18

Fixes from a full production click-through: plan results, honest list counts, readable labels.

### Added

- Rename an AI-assistant conversation from the /chat sidebar or the conversations drawer; the name
  survives later replies (`PUT /chat/conversations/{id}/title`).
- `GET /voting-sessions?row_id=` returns a Prioritization row's open room vote.
- `GET /feedback/urgent` and `GET /feedback/search` page with `next_token` and report `total`/`has_more`;
  the feedback read routes take `rating_min`/`rating_max`.
- The assistant plan card and Agents → Plans show each analysis step's result (markdown, collapsed when long).
- /agents has a Workflows tab for admins; `/agents/workflows` opens it.

### Changed

- Opening a room vote asks for confirmation (it creates a public link); a row has at most one open vote,
  and a reloaded row shows its link, ballot count and Close the vote.
- Agents → New workflow and New agent ask for a name first; Run now asks for confirmation and names the
  agent, workflow, scope and call limit.
- An analysis step that finishes without a result is marked failed with a reason, and the plan ends
  completed with errors.
- Similar feedback is ranked by text similarity (same sentiment and source preferred, no unrelated padding).
- Data Explorer → Processed feedback search and the Categories rating filter run on the server.
- The assistant panel's open/closed state is per browser tab; its preferences stay shared.
- A prototype built without a title is named "<PRD title> prototype"; Connect tokens default to read-only;
  Memory tabs are in the URL (`?tab=`); the Company subtitle links to Account → My objectives.
- JSON upload imports the valid items and lists the skipped ones ("Item 2: text is required").

### Fixed

- Assistant plans: analysis steps without declared outputs stored no result although the plan reported
  success; results are now stored (redacted, up to 8,000 characters) and quoted in the plan summary.
- Categories "Urgent only" stopped at 100 with a wrong total; the rating filter only filtered rows already
  loaded; Data Explorer search undercounted.
- A failed agent run's summary names the failing step's reason; the project decision's "PR/FAQ requested"
  note goes away when the job ends and links the PR/FAQ.
- The assistant context chip showed raw keys ("pages.agents") on Agents, Memory and other pages.
- Category, subcategory, source and persona ids show as readable labels across the app and PDF exports;
  app-review sources no longer repeat their platform ("Acme Android android").
- Scraper auto-detect with zero reviews no longer reports success; manual import checks the URL; Company
  Save no longer fires for an empty objective; delete confirmations name the form or project; Web Reviews
  dialog wording; chart labels no longer clip at narrow widths.
- Accessible labels on the Prioritization and vote-page sliders and the Similarity select; vote-page copy
  says what is done with the optional name.

## [5.09.00] - 2026-10-18

Administration fits on one row; personal preferences all live on Account.

### Added

- Account (`/account`) has a section rail with deep links (`?section=`): Profile, Preferences, Morning brief,
  Assistant, Objectives, My access (read-only category scope), MCP, This browser, Password and Sign out.
  See [docs/account-vs-admin.md](docs/account-vs-admin.md), which records what belongs on Account (your own
  preferences) and what belongs in Administration (software settings, admin-protected).

### Changed

- Administration (`/admin`) has six tabs instead of eleven, so the tab bar no longer scrolls: General,
  Sources (Data sources, Integrations, Email inbox, Radar), Taxonomy (Categories, Dimensions), Privacy &
  access (Source policies, Users), AI models and System (Logs, Version). Each grouped tab has a section
  switch; URLs are `?tab=&section=` and every old `?tab=` link redirects to its new place.
- Save Changes appears on General only, the one tab whose fields it saves.
- The morning-brief settings moved from Home to Account → Morning brief; Home keeps the brief, Refresh and
  the subscribe prompt, and its Settings link opens Account.
- The Danger zone (reset local settings) moved from Administration → General to Account → This browser.
- "Go to settings" on Dashboard, Feedback Forms and Scrapers (shown when no API endpoint is set) opens
  Account → This browser instead of Administration, which non-admins cannot open.

## [5.08.01] - 2026-10-18

Tests only.

### Fixed

- The persona-panel mutation tests scripted the model's verdicts as an ordered list, but the panel consults
  personas on parallel threads, so a different thread interleaving on CI handed a verdict to the wrong
  persona (`test_a_blocked_review_is_not_agreed_and_counts_the_blockers`). The fake now answers per
  persona, named in the system prompt.

## [5.08.00] - 2026-10-18

Radar: read the reviews behind every number.

### Added

- **Radar → reviews dialog.** Click a love or hate theme, a quote, a day of the sentiment trend (bar or the
  keyboard day list), "Read all reviews", or a category's "Them" cell in "Compared with us" to read the
  reviews behind it: filter chips (category, subcategory, sentiment, day) that can be cleared, a sentiment
  select, full texts with "Show more", source links and "Load more" ([docs/radar.md](docs/radar.md)).
- `GET /radar/brands/{brand}/reviews?days=&category=&subcategory=&sentiment=&day=&cursor=&limit=` (signed
  in; the brand's visibility and the caller's category scope apply; 25 per page, at most 50).

### Security

- Review texts are PII-redacted on the way out; author and email are never returned; only http(s)
  source links are returned.

## [5.07.00] - 2026-10-18

Home: pending agent decisions as cards, brief settings always within reach, and collapsible sections.

### Added

- **Home → agent decisions:** a card for each autonomous agent whose last run waits for a person, with
  the reason, the step and when it stopped. Admins get "Make the decision", everyone else "Review the
  run" (both open the agent's Runs tab). While these cards show, "Things to do" drops its agent-runs row.
- **Home → Brief settings** is always on the page, also before subscribing (language and instructions
  can be set first), and a **Settings** button next to Refresh jumps to it.

### Changed

- **Home:** the setup checklist, Brief settings and How it works are collapsible (chevron) and start
  expanded. **Skip** collapses a section and is remembered per user: a skipped checklist now stays on
  Home collapsed instead of disappearing, and How it works has its own Skip. Expanding a skipped section
  un-skips it.
- `GET/PUT /settings/my-onboarding` carries a new field `guide` (`open` | `skipped`). The 400 for a body
  naming no field now reads "Give at least one of: state, start_page, guide".

## [5.06.02] - 2026-10-18

### Fixed

- **Radar → love / hate:** the same review text imported twice (a repost, a second import) is quoted
  once per theme instead of twice.

## [5.06.01] - 2026-10-18

Found by the live Radar review-ingest test.

### Fixed

- **Radar:** a Radar source's reviews are bucketed by the day they were written (`source_created_at`,
  else the import day), not the import day, so a backfill of another brand's history keeps its real
  sentiment trend ([docs/radar.md](docs/radar.md)). Reviews already stored keep their import day.
- **CSV upload** to a Radar source: the source picker and the "rows queued" note now say the rows go to
  the Radar page under that brand, not the Feedback page.

## [5.06.00] - 2026-10-18

Every Lambda warning and error found in the last 7 days of production logs, fixed at the cause.

### Changed

- **Scrapers → Auto-detect** (`POST /scrapers/analyze-url`): a target page that answers 404, 410, 5xx
  and similar now ends the job with the caller's 400 "The site refused the request (HTTP n)…" instead
  of a service error logged at ERROR. 403 and 429 keep the bot-wall message that points to Web Reviews.
  The scraper editor now shows that reason instead of a generic failure.
- **Aggregation processor:** a transient transaction cancellation that is retried logs at INFO; the
  single WARNING now fires only when the attempts run out and the stream redelivers the record.

### Fixed

- **Feedback enrichment** and every strict-JSON model answer (agents, reclassification) now decode an
  object wrapped in a code fence, followed by extra text, or carrying raw line breaks or tabs inside a
  string. Such answers used to fall back to default enrichment ("Failed to parse Bedrock response").
  An answer that is really cut off is still stored with default insights and its error, never dropped.
- **Autonomous agents:** the `aggregate_reviews` step's answer budget is sized for every review id it
  may cite, so it no longer stops with "still truncated after 0 continuation(s)".

## [5.05.02] - 2026-10-18

Tests only.

### Fixed

- Morning brief: a test pins that a built brief records the settings fingerprint the 5.05.01 Refresh check
  compares against.

## [5.05.01] - 2026-10-18

### Fixed

- **Morning brief:** Refresh right after changing the brief's language or custom instructions answered
  "Your brief is up to date" with the brief written for the old settings. A built brief now records a
  fingerprint of those settings, and a changed fingerprint rebuilds it (docs/briefing.md).

## [5.05.00] - 2026-10-18

Fixes from the end-to-end test of the 5.04 features in the browser and the Lambda logs.

### Changed

- **Alerting** (Settings → Logs → Alerts) now also watches the morning-brief DLQ (`briefing-dlq`) and,
  when the email inbox is on, the inbox DLQ (`email-intake-dlq`). See the alarm table in
  [docs/deployment.md](docs/deployment.md).
- **Email inbox:** under `-c protectData=true` the inbound bucket is now retained on stack deletion
  like the raw data lake (it holds the only copy of each received original). Its 90-day expiry is
  unchanged.

### Fixed

- **Home → Brief settings:** the time and language selects use the app's dropdown style and a
  label that names the field exactly.
- **Morning brief:** turning email off while the AWS confirmation is still pending no longer logs a
  warning; the expected case logs at info with its SNS error code, other failures still warn.

### Upgrade notes

- Turning alerting off and on again in Settings → Logs → Alerts creates the new DLQ alarms
  (each costs about $0.10 a month while it exists).

## [5.04.03] - 2026-10-18

Tests only.

### Fixed

- Morning brief: tests pin that the urgent-review read retries DynamoDB `UnprocessedKeys` and keeps the
  reviews in index order.

## [5.04.02] - 2026-10-18

Found in the live brief test: the first brief build failed on the urgent-review read.

### Fixed

- **Morning brief:** the urgent-review signal asked the urgency index (`gsi3-by-urgency`, an INCLUDE
  projection) for attributes it does not carry, so every brief build failed with a DynamoDB
  `ValidationException`. It now reads the keys from the index and the fields by key (BatchGetItem);
  a test pins the request against the index definition in `core-stack.ts`.

### Upgrade notes

- The `voc-briefing` role gains `dynamodb:BatchGetItem` on `voc-feedback`.

## [5.04.01] - 2026-10-18

Found in the live inbox test: a re-sent email under a new Message-ID became a second item.

### Fixed

- **Email inbox dedupe:** the same sender's same text re-sent under a new `Message-ID` within 14 days
  now joins its first thread and is counted as `seen_in_thread` instead of becoming a second item
  ([docs/email-intake.md](docs/email-intake.md)).

## [5.04.00] - 2026-10-18

Company knowledge reaches every shared output, Home becomes a per-user morning brief, projects record decisions, releases are watched, other brands get a Radar, and feedback can arrive by email.

### Added

- **Company knowledge in shared outputs.** Research, PR/FAQ, PRD, prototypes, personas and agent outputs are
  grounded in the company context (vision and company objectives) and in COMPANY memories, never in anyone's
  personal memories or objectives. Personas use only `product` and `customer` memories; the persona panel,
  enrichment, category reprocess and the memory extractor get none. See [docs/memory.md](docs/memory.md).
- **"Built from" shows the knowledge used**: company memories, web searches and company context, next to the
  reviews, on every generated document (`derivation.memory_ids`, `web_search_count`,
  `company_context_included`, written only when used).
- **The assistant knows the company**: a short company context plus the caller's own objectives is added to
  every assistant turn ([docs/company-context.md](docs/company-context.md)).
- **Agent steps search the web** (`deep_research`, `custom_llm`), on by default with a cap of 10 searches per
  run and a per-step switch in the workflow editor.
- **Morning brief on Home**, per user: greeting, metric tiles, evidence-linked cards (what's new, trending,
  sentiment shift, spike and urgent alerts, release watch), "Things to do" (agent runs waiting for a decision,
  memories to review, MCP tokens expiring), Refresh (anyone, free debounce), subscribe at an hour and time
  zone, language, custom instructions, optional plain-text email to the user's own verified address. Card
  buttons open a new assistant conversation with the prompt prefilled, never sent. Routes
  `GET/PUT /settings/my-briefing`, `GET /settings/my-briefing/brief`, `POST /settings/my-briefing/refresh`,
  `PUT /settings/my-briefing/cards`. See [docs/briefing.md](docs/briefing.md).
- **Decision records** on projects (Decisions tab): Pursue / Park / Reject with rationale, success metric, kill
  criterion and evidence; Pursue can seed a PR/FAQ. Routes `POST/PUT /projects/{id}/decisions`,
  `POST /projects/{id}/decisions/{doc}/pursue`.
- **Release watch**: before/after volume and sentiment per GitHub release or dated launch, with a regression
  flag (`GET /metrics/release-watch`, Dashboard → GitHub, launched decisions, and a brief card). See
  [docs/decisions-and-release-watch.md](docs/decisions-and-release-watch.md).
- **Radar** (`/radar`): another brand's love / hate themes, sentiment trend, releases found by our web search
  (with citations) and a per-category comparison with us. A source becomes a Radar source with the
  "Radar source: tracks another brand" checkbox in Administration → Sources; its reviews go to the new
  `voc-radar` table and never into our own numbers. Administration → Radar sets the scan cadence, brands and
  query cap; the assistant gets a read-only `get_radar` tool. Routes `/radar/*`. See [docs/radar.md](docs/radar.md).
- **Email inbox** (off by default): `-c inboundEmailDomain=<host>` (+ optional `inboundEmailHostedZoneId`,
  `inboundEmailRuleSet`, `inboundEmailCreateIdentity`) receives feedback by email through SES, with spam/virus
  checks, daily caps, auto-reply and bulk filtering, thread and quote-aware dedupe, forwarded originals,
  attachment summaries and PII redaction by default. Settings → Sources → Email inbox shows the addresses,
  today's counters and the caps (`GET/PUT /settings/email-inbox`). See [docs/email-intake.md](docs/email-intake.md).

### Changed

- **Research searches the web by default** (the start-research box is pre-ticked; the API and the assistant's
  `start_research` treat an omitted value as on; an explicit `false` still opts out). PR/FAQ and PRD reuse the
  research findings; personas never search.
- Generic document edit and restore answer 400 for a decision record (edit it in the Decisions tab).
- The processor waits for (and fails closed on) the source profiles before storing any review, so a Radar
  review can never land in `voc-feedback`; SQS retries meanwhile.
- `voc-watermarks` gets a TTL attribute (`ttl`) for the inbox's thread state.
- The web-search gateway target is pinned to connector version 1.2.0 (domain and date filters).

### Security

- Web queries are planned only from the question and feedback statistics, never from memory or company
  context text.
- Brief emails go only to the account's own verified Cognito email; brief cards, quotes and prompts are
  limited to the categories the reader can see.
- Inbound email is never answered; email text, attachments and web results reach the model only as DATA
  blocks; the SES rule may write only `inbound/*`.
- Email inbox hardening ([docs/email-intake.md](docs/email-intake.md)): past the overall daily cap mail is
  deferred and retried after 00:00 UTC (counted `deferred`, `EmailDailyCapHit` metric), never dropped; the
  per-sender cap counts an unauthenticated sender (no SPF or DKIM `PASS`) per domain; emails over 25 MB are
  dropped from their size before download (`too_large`, replacing `oversize`); attachments are sized
  before decoding and only decoded when read; recursion/memory failures and `message/rfc822` nested over 3
  deep are `unparseable`. The inbox's KMS key-policy statements now also require `aws:SourceAccount` and
  `aws:SourceArn` (the receipt rule; the inbound bucket). Radar article-page fetches stop reading at 300 KB.

### Upgrade notes

- New resources: `voc-radar` table (VocCoreStack); `voc-briefing` worker, queue, DLQ, topic and 15-minute
  dispatch rule, and `voc-radar-scan` worker with a daily tick (VocProcessingStack); `voc-radar-api`
  (VocApiStack). Everything stays idle until someone subscribes, presses Refresh or marks a Radar source.
- The research, document and persona generator roles gain read on the memory table and Titan Embed V2
  invoke; the agent nodes Lambda gains InvokeGateway when web search is deployed. Web search costs about
  $7 per 1,000 queries.
- The connector pin is applied by a custom resource in VocWebSearchStack (`UpdateGatewayTarget`, in place;
  the tool name does not change). If it fails, VocWebSearchStack rolls back and the rest is unaffected.
- Email inbox: only one SES receipt rule set is active per region. Pass `-c inboundEmailRuleSet=<active set>`
  to add the rule to it; otherwise a new set is created and must be activated by hand. Originals are kept
  90 days under `inbound-raw/` and are not reached by erasure. Radar items are not covered by retention or
  erasure either.

## [5.03.00] - 2026-10-17

The global MCP server speaks the 2026-07-28 protocol alongside the older versions, and refuses GET/DELETE the way the spec asks.

### Added

- **MCP 2026-07-28 support** on `POST /mcp/global`, next to the legacy versions (2025-11-25, 2025-06-18,
  2024-11-05). Clients on the new protocol need no handshake: `server/discover` lists the versions,
  capabilities and instructions, results carry `resultType` and the server identity, and `tools/list` adds cache
  hints. The mirrored `MCP-Protocol-Version` / `Mcp-Method` / `Mcp-Name` headers must match the request body, or
  the request is refused (`HeaderMismatch`, -32020). Existing clients (Kiro, Claude Code, Copilot) see no change.
  See [docs/mcp.md](docs/mcp.md).

### Changed

- An unknown MCP protocol version is now answered with the spec's `UnsupportedProtocolVersionError` (-32022,
  HTTP 400, `data.supported` + `data.requested`) instead of a generic -32600, so a newer client knows to retry
  with a supported version.

### Fixed

- `GET` and `DELETE` on `/mcp/global` answer **405 Method Not Allowed** with an `Allow` header, as Streamable HTTP
  requires, instead of an API Gateway 403 that a strict client could mistake for an authentication failure.
  They are API Gateway mock methods behind the same token authorizer as `POST`: no Lambda runs.

### Upgrade notes

- `VocApiStack` gains two API Gateway methods (`GET`, `DELETE` on `/mcp/global`) and their stage throttles; deploy
  with `npm run deploy:infra` (it ends with the API stage refresh). No data or token changes.

## [5.02.00] - 2026-10-17

Research reports read as much feedback as the model's context allows, no longer capped by the workflow state size.

### Changed

- **Research reads far more feedback.** The research workflow used to carry the feedback block through its Step
  Functions state, which capped it at 50,000 characters (for example 33 of 50 items). The block now goes to the raw
  data bucket under `scratch/research_jobs/<job_id>/` and the analysis step reads it from there, so the sample is
  sized by the selected model like persona and document generation: with the default 200 K-token models,
  320,000 characters and up to 145 items. The "based on N of M items" notice on the job still reports what reached
  the model. The scratch object is deleted when the job completes or fails.

### Fixed

- Tests: the backend test run no longer ends with a `ResourceWarning` about an unclosed socket.

### Upgrade notes

- `VocProcessingStack` only: the research Lambda gains `RAW_DATA_BUCKET` and read/write on the raw bucket's
  `scratch/research_jobs/*` prefix. The raw bucket is versioned, so a deleted scratch object stays as a noncurrent
  version until the bucket's 90-day noncurrent-version rule removes it.
- A research job that is between its first and second step while the stack updates still completes: the analysis
  step accepts the inline block an older execution carries.

## [5.01.01] - 2026-10-17

Fixes from a live end-to-end sweep of 5.01.00 (browser, assistant, jobs and every log group).

### Fixed

- **Settings → Logs → Alerts failed to load (HTTP 502)**: CloudWatch authorizes `DescribeAlarms` (a list call)
  against `alarm:*` even when it is filtered by name prefix, so the alerts API was refused. The logs API now holds
  `cloudwatch:DescribeAlarms` on `alarm:*` (read-only); creating and deleting alarms stays limited to the
  deployment's `voc-alerts-…` prefix.
- **Client errors no longer log as warnings.** A 400, 404, 409 or 413 from any API, and a rejected assistant run,
  log at INFO (403 stays WARNING, server faults stay ERROR), so a WARNING in the logs means something an operator
  should look at.
- The "this generation read only part of the matching feedback" notices for personas, documents and research, and
  the Bedrock "hit maxTokens, auto-continuing" notice, log at INFO: both are the designed path and are already
  reported on the job (the warning that output is still truncated after every continuation stays).
- Tests: shared table-cache fixtures restore the cached tables afterwards, so a module that bound a table at
  import keeps matching the accessor (an order-dependent failure).

### Upgrade notes

- Deploy VocApiStack (and every stack that ships the shared Lambda code): `npm run deploy:infra`, with
  `-c protectData=true` on a production deployment.

## [5.01.00] - 2026-10-17

Production deployments can keep their data whatever happens to the stacks.

### Added

- **`-c protectData=true` (or `"protectData": true` in `cdk.context.json`) for production deployments**: the data
  tables, the raw-data bucket, the KMS key, the design-integrations secret and the Cognito user pool are kept when
  the stacks are deleted or a resource is replaced (CloudFormation `RetainExceptOnCreate`), DynamoDB tables and the
  user pool get deletion protection, and the raw bucket has no auto-delete provider. Off by default, so demo and
  temporary deployments still clean up fully. A value other than true/false fails the synth. See "Production:
  protectData" in [docs/deployment.md](docs/deployment.md).

### Upgrade notes

- **Deploying for production? Set `protectData`.** Turning it on for an existing deployment changes only deletion
  policies and protection; nothing is replaced. To tear a protected deployment down on purpose, deploy once with
  `-c protectData=false`, then delete the stacks.

## [5.00.00] - 2026-10-17

The AI assistant takes over bulk admin work (review import, plugin toggles, many users at once, Word/Excel/CSV
attachments), alerting becomes an opt-in setting with no cost while off, personas are written one model call each,
and deleting the stacks now cleans up all data. Major: a deploy context key is removed and teardown semantics change.

### Added

- **Settings → Logs → Alerts** (admin): turn the operational CloudWatch alarms on or off and manage notification
  emails (SNS email subscriptions, shown as pending until the recipient confirms AWS's email). Turning alerting on
  creates the alarms at runtime: the five dead-letter-queue depth alarms, processor and aggregator errors, aggregator
  stream lag and ingestor errors (8 + one per enabled ingestor, billed per alarm metric only while on). Routes
  `GET|PUT /logs/alerts`, `POST /logs/alerts/recipients`, `POST /logs/alerts/recipients/remove`. See
  [docs/deployment.md](docs/deployment.md) (#247).
- **AI assistant: `import_reviews`** (admin, approval card): imports reviews the assistant extracted from pasted text
  or an attached file through `POST /scrapers/manual/json-upload`, up to 500 per card, de-duplicated on re-import.
- **AI assistant: `set_source_enabled`** (admin): turns a plugin's schedule on or off; it can be a step of an
  approved plan.
- **AI assistant: `create_users`** (admin, approval card): creates up to 25 users in one approval, with the same
  checks as `create_user`; it stops at the first failure and reports who was created.
- **AI assistant attachments** accept Word (doc, docx), Excel (xls, xlsx), CSV, HTML, text and Markdown files, read
  natively by Bedrock, as well as images and PDFs (up to 5 documents; about 2 MB of attachments per message).
  See [docs/assistant-plan-mode.md](docs/assistant-plan-mode.md).

### Changed

- **Persona generation plans the personas first, then writes each one in its own model call** (up to 4 at once).
  One bad answer now costs one persona (retried once, then dropped and counted) instead of the whole set. New metric
  `PersonaCallFailed`; job metadata gains `parse_tiers` and `personas_planned` (#235).
- **Saved research report titles end with their UTC creation date and time** (`— 2026-10-17 14:05 UTC`), so two
  runs on the same question are told apart.
- **Deleting the stacks deletes all customer data**: the feedback, aggregates, projects, memory and agents tables,
  the raw-data bucket (every object version), the design-integrations secret and the KMS key (after a 30-day pending
  window). While the platform runs nothing changes: no TTL on customer data and no delete routes. Back up first:
  see "Teardown deletes everything" in [docs/deployment.md](docs/deployment.md) (#248).
- `docs/deployment.md` explains that `anthropicUseCase` values are embedded in the synthesized template, when the
  use-case submission is unnecessary, and why model agreements are still created (#272).
- Dev dependencies: vitest 4.1.11 (pinned exactly, with `@vitest/coverage-v8`) in the CDK app and the stream Lambda,
  `@humanfs/node` 0.16.8, browserslist 4.28.9, baseline-browser-mapping 2.11.21.

### Removed

- **The always-on dead-letter-queue alarms and the `-c alarmEmail` context key.** Alerting is configured in
  Settings → Logs → Alerts instead.

### Fixed

- Research reads every page of the project's personas and documents, not only the first 1 MB.
- A prioritization row that stores the same document twice is no longer labelled "Crosses generations" (#399).
- `GET /sources/status` answers "not scheduled" for a known plugin without a schedule rule now that the role may
  only describe the enabled plugins' rules.
- The audit and steering-sync prompts in `.kiro/prompts/` match the current stack layout; test fixtures use generic
  names; the post-deploy e2e check accepts a deployment with alerting off.

### Security

- **The integrations API may describe, enable and disable only the exact schedule rules of the enabled plugins**,
  not a name wildcard; the matching cdk-nag suppression is gone.
- The alerts API may manage only alarms under the deployment's `voc-alerts-` prefix and subscriptions of the one
  ops topic; every write is admin-only, emails are validated, capped at 10 and never logged.
- `GET /scrapers` stays open to signed-in users by recorded decision: no scraper config holds a credential (#398).
- **A CloudFormation replacement never deletes data**: the data tables, the raw bucket, the KMS key and the Cognito
  user pool are deleted with the stack but carry `UpdateReplacePolicy: Retain`, so a change that forces a
  replacement keeps the old resource.
- Assistant approval cards: `import_reviews` lists every row (scrollable, with title and link), not a sample, and
  `create_users` flags each administrator with a warning badge and a count, so an injected row in a pasted or
  attached list stands out. The stream Lambda enforces the attachments' total size, not only each one's.

### Upgrade notes

- **The next deploy deletes the five `…-messages-visible` alarms and any `alarmEmail` email subscription.** Remove
  `alarmEmail` from `cdk.context.json` (an unknown key is ignored), then turn alerting on in Settings → Logs → Alerts
  and add the addresses there; each recipient confirms AWS's email.
- **Deletion policies switch to DESTROY on the next deploy; nothing is deleted until the stacks are deleted.** Before
  any `cdk destroy`, back up the raw bucket and export the tables (docs/deployment.md). Resources left behind by an
  earlier stack deletion (RETAINed) must still be removed by hand. Never change `deploymentPrefix` on a live
  deployment: the raw bucket's auto-delete provider empties the old bucket when its name changes.
- Persona generation uses more Bedrock input tokens: roughly 2× at 3 personas and 4.5× at 8 (each persona call
  carries the analysis and the feedback sample), up to 4 calls at once against the documents model's quota.
- Deploy all stacks together (`npm run deploy:all`): the frontend and the stream Lambda carry the new assistant tools.

## [4.01.00] - 2026-10-17

Follow-ups from the open GitHub issues and pull requests: research reports say how much feedback they read,
tighter Lambda invoke permissions, safer logs and ingest links, and the i18n audit in `npm run check`.

### Changed

- **Research reports size their feedback sample from the selected model** (the `documents` surface) instead of a
  fixed 50 reviews / 50,000 characters, trim at whole reviews, and record how much they read: the job result
  (`metadata.feedback_usage`, shown by the job list's truncation notice), the saved document
  (`feedback_items_used`, `context_truncated`) and the report header ("N of M items read"). The sample stays
  bounded by Step Functions' 256 KB state limit (#231).
- **The processing queue refuses a `url` / `source_url` containing a control character** (CR, LF, tab, NUL, DEL,
  C1), an invisible format character (zero-width, bidi override) or a Unicode line separator, or made only of
  whitespace, and trims whitespace around a link. Plugin authors must emit clean links; see
  `plugins/_template/README.md` (ported from PR #421, thanks to its author; #412).
- **On Scrapers, a non-admin sees why they cannot create a web scraper** ("Only admins can add web scrapers.")
  instead of a create button that would fail (#398).
- `npm run check` now runs the i18n audit (new `npm run check:i18n`: the i18n script tests and the locale audit;
  it never rewrites locale files). See [docs/deployment.md](docs/deployment.md) (#257).

### Fixed

- **The aggregator's DynamoDB stream source bisects a batch on a function error**, so one bad record no longer
  holds back up to 100 valid records' metric updates (#253).
- **Deleting a persona no longer fails with a 500 when the project's persona count is already zero or missing**:
  the persona is deleted and the count floored at zero (#267).
- `POST /sources/{source}/run` for a known plugin without an ingestor in this deployment still answers
  "Ingestor Lambda not found" now that the role may not invoke it.
- The webhook base class's docstring no longer implies it verifies signatures; each plugin handler does (#267).
- The security-review prompt (`.kiro/prompts/aws-security-review.md`) no longer claims a WAF is deployed and
  lists the current stacks and API Lambdas (#246).
- Correction to an earlier release note: CDK seeds a plugin's secret keys only when the secret is first created,
  so a deployment whose secret predates a plugin has no `<plugin>_*` keys and that plugin fails closed. Save its
  credentials in Settings, then re-enable its schedule if the circuit breaker tripped (#398).
- Tests: plugin tests force placeholder AWS credentials, so credentials exported in a developer's or CI shell can
  never sign a request (#398); the plugin-identity guard in the secret loader is pinned by outcome (PR #400);
  `setNested` in the i18n fixer moved to `frontend/scripts/set-nested.mjs` with tests that fail if its
  prototype-pollution protection is removed (#347, PR #370); stronger Settings and Prioritization lineage
  copy tests (#398, #399); the API test suite clears the integrations handler's cached plugin list after each test,
  so a test that parsed its own list can no longer fail a later one on the same worker.

### Security

- **The integrations, scrapers and manual-import API roles may invoke only the exact Lambda functions they use**
  (each enabled plugin's ingestor, the webscraper ingestor, the manual-import processor) instead of a name
  wildcard (#234).
- **Persona-generation and research logs no longer record filter values or user-written custom instructions**,
  only a bounded summary (counts, days, date basis) (ported from PR #330, thanks to its author).

### Upgrade notes

- Deploy VocApiStack and VocProcessingStack (`npm run deploy:infra`): the IAM grants, the stream bisect setting and
  the research state machine change. No layer rebuild is needed.

## [4.00.10] - 2026-10-17

Tests only: pin the `knip-production` config check against every non-object `knip.jsonc`.

### Fixed

- `voc-datalake/scripts/knip-production.test.ts` now covers `null`, a number and a string at the root of
  `knip.jsonc` (not only `[]`), and an empty file reading as an empty config.

## [4.00.09] - 2026-10-17

Tooling: follow-ups from the earlier quality-gates review (PR #425).

### Changed

- `npm run lint` and `scripts/validate.sh` now lint the shared gate rules in `eslint-rules/` themselves
  (new `npm run lint:gates`, config in `eslint-rules/eslint.config.mjs`), under the same source and
  suppression rules as the packages.
- `npm run check` builds the SPA before `test:cdk`, whose synth needs `frontend/dist`
  (it failed with `CannotFindAsset` on a fresh clone). See [docs/deployment.md](docs/deployment.md).

### Fixed

- `@types/estree`, used by the gate rules' type annotations, is now a declared devDependency of
  `voc-datalake/` instead of a transitive one.
- `scripts/knip-production.mjs` rejects any `knip.jsonc` that TypeScript reports as invalid (a JSON
  array, `null`, a number or a string) with TypeScript's diagnostic; the old `typeof` check could never fire.
- The `.knip-production-*/` scratch directory is gitignored.
- Removed the frontend ESLint config's dead pending-spec switch (specs have been linted for a while).
- `test_without_the_filter_powertools_does_warn` no longer fails intermittently under parallel pytest: the
  logging-warning tests clear Powertools' process-wide metric store before flushing.

## [4.00.08] - 2026-10-17

CodeQL is now a validate.sh gate, and every finding it reported is fixed.

### Added
- **`scripts/validate.sh` runs CodeQL** (security-and-quality, JS/TS and Python) in its own lane and fails on any error or warning. Install the CLI with `brew install codeql`; the step takes about 5 minutes on half the cores. On GitHub Actions it skips itself, because the repository's code scanning runs the same analysis on every PR; `VALIDATE_SKIP_CODEQL=1` skips it locally. Accepted findings stay listed, each with its reason, in `scripts/codeql-summary.mjs`.

### Fixed
- **CI type check:** the Lambda layers pinned `tenacity>=8.2.0`, so CI installed 9.2.1 while local runs had 9.1.4, and pyright rejected the retry logger shim against the newer protocol. Both layers now pin `tenacity==9.2.1` exactly, and the shim accepts either signature.
- **CodeQL findings:**
  - A regex escape in a theme test now escapes backslashes too.
  - The mutation planner writes its plans under `.cache/mutation/` instead of the shared `/tmp`.
  - The i18n fixer checks for prototype-polluting keys on each path segment as it walks.
  - The test `ResizeObserver` stubs accept the observer callback.
  - The web-reviews page hook is a dataclass default factory, not a class attribute.
  - Seven tests whose assertions CodeQL couldn't follow, or whose shape it misread, are reshaped; what they assert is unchanged.

### Upgrade notes
- The ingestion and processing layers pick up `tenacity` 9.2.1 on the next `npm run build:layers`, and it's deployed with the layers. It is the latest release; retry behaviour is unchanged.

## [4.00.07] - 2026-10-17

Repository hygiene. Docs and comments only; nothing deployed changes.

### Removed
- **Planning notes are no longer tracked.** Git now ignores the todo list, the feature backlog and the 4.00.06 index in `docs/history/`, and the `.kiro/specs/` working spec; the files stay on disk as local files. `.gitignore` keeps todo, backlog, spec, pending, audit, request, handover and roadmap notes out of the repo from now on. This replaces the 4.00.06 move to `docs/history/`.

### Changed
- Code comments that cited those notes ("todofeatures §6.x", the long-running-llm spec, the mutation handover) now cite the maintained docs (`docs/mcp.md`, `docs/feedback-forms.md`, `lambda/shared/assist_jobs.py`), or drop the citation where the sentence stands on its own.

## [4.00.06] - 2026-10-17

Repository cleanup. Docs and tooling only; nothing deployed changes.

### Changed
- **Root planning notes moved to `docs/history/`.** `todo.md` (agent handover notes) and `todofeatures.md` (the finished feature backlog) moved there, with a short index (`docs/history/README.md`). Code comments still cite them as `todofeatures §6.x`; the three that named `todo.md` by path now point to the new location.
- **The pre-push AI review hook moved to `scripts/git-hooks/pre-push`.** Git never ran it from `.kiro/hooks/`. CONTRIBUTING.md now explains how to install it.
- **Steering `structure.md`** lists the current root layout (scripts, tools, eslint-rules, docs/images, docs/history) instead of dead-code scripts that no longer exist. `tech.md` gives the real Lambda runtime (Python 3.14; the assistant stream runs on Node.js 22).

### Removed
- `docs/SYSTEM_DOCUMENTATION.md`: a stale ten-entry index, superseded by the README's documentation table. The embed-snippet route check keeps covering `docs/feedback-forms.md`.
- `.kiro/prompts/consolidate-markdown.md`: an obsolete prompt that pointed at a non-existent file and would have deleted docs.
- `voc-datalake/scripts/test-plugin-loader.ts`: a framework-less test script nothing ran. `lib/plugin-loader.test.ts` (vitest, 29 cases) covers the plugin loader.
- `voc-datalake/schemas/feedback-event.schema.json`: nothing loaded it. Queue messages are validated by the Pydantic schemas in `lambda/shared/ingest_schemas.py`.

## [4.00.05] - 2026-10-17

Docs only.

### Changed
- **README rewritten around current screenshots and an AWS architecture diagram.** The outdated demo GIF (`static/VoC Demo.gif`) is gone. Five screenshots from the local mock with fictional sample data replace it: dashboard, AI assistant, categories, a project and autonomous agents. A draw.io diagram with AWS icons shows the three flows (ingest and enrich, explore and act, long-running work), and each flow is explained underneath. The editable diagram is `docs/images/architecture.drawio`. The feature list, built-in data sources (Web Reviews, GitHub Issues), tech stack and documentation index are brought up to date.

## [4.00.04] - 2026-10-17

Tests only.

### Fixed
- **A guard test now fails if a backend test module sets "today" (or "yesterday") once at import again**, the pattern behind the midnight-UTC failures fixed in 4.00.03 (`lambda/shared/test/test_clock.py`).

## [4.00.03] - 2026-10-17

Tests only.

### Fixed
- **The backend test suite no longer fails when a run crosses midnight UTC.** Ten test modules worked out "today" once, when they were imported. A run that started before 00:00 UTC then seeded yesterday's date partition while the code under test queried today's, so every count read 0. They now read the clock when each test runs, through a shared helper (`lambda/shared/test/clock.py`). One unused date constant was removed.

## [4.00.02] - 2026-10-16

Two fixes from an end-to-end log and browser sweep.

### Fixed
- **`/agents/workflows` opens the workflow library** (on `/agents`) instead of trying to load an agent named "workflows" and showing a 404 in the console. The address bar leads there when a workflow's own URL is trimmed, and the Workflows breadcrumb already pointed at `/agents`.
- **Every model call is named in the logs.** Category generation, scraper URL analysis, document remixing, feedback enrichment and category reprocessing logged as `step 'unknown'`, so their latency, token and truncation lines could not be told apart. They now log as `generate_categories`, `analyze_scraper_url`, `document_merge`, `feedback_enrichment` and `category_reclassify`.

## [4.00.01] - 2026-10-16

Tests only.

### Fixed
- **Unit coverage for the shared assist-job helpers** that the settings and scrapers routes now use to start a job and answer 202, including the refusal when no worker Lambda is configured.

## [4.00.00] - 2026-10-16

Model calls no longer race API Gateway's 29-second limit: seven AI routes now start a background job and answer at once, and the AI assistant can stream for up to 15 minutes.

### Changed
- **Seven AI routes answer `202 {success, job_id, status: 'pending'}` instead of the result** (breaking for API callers). Poll until `status` is `completed` (the old response body is in `result`) or `failed` (`error`):
  - `POST /settings/categories/generate` → `GET /settings/jobs/{job_id}`
  - `POST /scrapers/analyze-url` → `GET /scrapers/jobs/{job_id}`
  - `POST /projects/{id}/prfaq-autofill`, `/documents/suggest-brief`, `/research/suggest-questions`, `/product-context/interview` and `/personas/{pid}/regenerate-avatar` → `GET /projects/{id}/jobs/{job_id}`

  Input checks (400/403/404) still answer at once. The settings and scrapers jobs are visible only to the user who started them; project jobs follow the project's view access. These jobs don't appear under Background jobs, and their rows expire after a day. The web app polls for you, so the pages work as before, but a long answer no longer fails with a 504.
- **The work runs on three new 15-minute worker Lambdas**, `voc-projects-assist`, `voc-settings-assist` and `voc-scrapers-assist`. Each runs the same code and permissions as its API Lambda. A design-reference refresh also runs on `voc-settings-assist`, and the settings API no longer invokes itself.
- **The AI assistant (`POST /chat/stream`) can run for up to 15 minutes** (was 5). The integration timeout, the Lambda timeout and the Bedrock request timeout are all 900 s. A saved run counts as stalled only after 960 s without progress. The assistant's `analyze_scraper_url` tool starts the job and waits for it.

### Upgrade notes
- Deploy with `npm run deploy:infra`: it ends with the API stage refresh, which the changed routes need. The deploy adds three Lambdas and their log groups to `VocApiStack`.
- Scripts and integrations that call the seven routes directly must now poll the job route. `/mcp/global` doesn't expose them.
- `POST /settings/model/test` stays synchronous.

## [3.26.03] - 2026-10-16

### Fixed
- **The "per-field caps clipped" report reaches CloudWatch again.** 3.26.01 lowered it to INFO, but this module logged through Python's own logger, which the Lambda runtime sets to warnings only, so the line disappeared. It now goes through the shared structured logger, as JSON with each clipped field's count.

## [3.26.02] - 2026-10-16

### Fixed
- **Persona analysis gets the same 16,000-token output budget as the research steps** (up from 12,000 in 3.26.01). A live run after 3.26.01 wrote about 24,000 characters and still needed one continuation call; research ran in one call each.

## [3.26.01] - 2026-10-16

Fixes from an end-to-end sweep of the browser console, API Gateway and every VoC log group.

### Fixed
- **Persona generation and research no longer run out of output room mid-answer.** The models think inside the same budget as their answer. The persona analysis step had 4,000 tokens and was cut off (one run stopped at 6,055 characters after three continuations, with its last continuation empty). The research steps had 9,000 and needed one to four continuation calls per run. The budgets are now 12,000 for persona analysis and 16,000 for each research step (data analysis, synthesis, validation), so a full answer arrives in one call. Jobs are not slower: the same text arrives with fewer calls, well inside the 15-minute limit.
- **The "per-field caps clipped" log line is now informative and no longer a warning**: it fired on every persona, research and document job as a WARNING with no numbers, because the counts were dropped on the way to CloudWatch. It is now an INFO line that names each clipped field and its count. Clipping long reviews to fit the model's context is by design, not a fault.

## [3.26.00] - 2026-10-16

### Added
- **Rename and Delete on the agent list** (Autonomous agents, admins): each agent row has a pencil to rename it and a bin to delete it. Delete asks first, then the agent stops running and leaves the list. Its past runs, and the projects and documents it made, are kept, and a run in progress finishes first. It is the same as Archive on the agent's page.

### Changed
- The name dialog is now shared by the workflow editor's "Save as…" and Rename in the workflow library and the agent list.

### Fixed
- docs/autonomous-agents.md now documents the workflow Rename added in 3.25.00.

## [3.25.01] - 2026-10-16

### Fixed
- Tests only: the workflow rename tests share the library page's test setup (the duplication gate), and the action-bar audit records where the editor's Save sits now that its name dialog is shared.

## [3.25.00] - 2026-10-16

### Added
- **Rename a workflow from the library** (Autonomous agents → Workflow library, admins): each workflow except the built-in template has a Rename button that opens a dialog with its current name. Saving a new name adds a revision with only the name changed, so agents that run it keep running it. A workflow saved before newer rules can still be renamed. API: `POST /workflows/{workflow_id}/rename` `{name}`. See [docs/autonomous-agents.md](docs/autonomous-agents.md).

## [3.24.04] - 2026-10-16

### Fixed
- **Dropdown lists opened empty** (Chrome 135+, Safari 27+, since 3.22.01): the open list was set to fade in, but the browser never applied the "now open" state, so the list stayed invisible. You could see the dropdown open but not its options. The fade is removed, so the list now shows at once in every dropdown, including the workflow picker on an agent's Workflow tab.

## [3.24.03] - 2026-10-16

### Fixed
- Tests only: the run decision form is pinned to drop "fix the objections I pick" when the personas raised none, keeping "something else".

## [3.24.02] - 2026-10-16

### Changed
- In the run decision form the objections to fix are grouped under one heading per persona (with its Blocking badge), instead of repeating the persona's name on every objection.

## [3.24.01] - 2026-10-16

### Fixed
- Tests and the local dev mock only: the action-bar audit now tracks the decision form's button, and the mock accepts decision notes of up to 6,000 characters like the API.

## [3.24.00] - 2026-10-16

### Changed
- **A clearer decision on a run that needs you** (Autonomous agents → agent → Runs): the card now asks "What should happen next?" and lists the choices the run allows, each with what it does. Revise once more, fixing the objections you tick (a blocking persona's are ticked for you), plus your own instructions. Accept it as it is and continue. Something else, where you tell the agent what to do. Or close the run. Nothing happens until you press "Make the decision"; closing still asks you to confirm.
- **Persona objections are no longer cut short**: a stop for a human now keeps up to five objections of up to 400 characters per persona (it was three of 200), as the persona panel writes them. The note sent with a decision can be up to 6,000 characters, to carry the ticked objections.

### Upgrade notes
- A run that stopped before this release keeps the shorter objections it stored.

## [3.23.01] - 2026-10-16

### Fixed
- **Deleting a plan twice keeps the first record of who deleted it and when**: a second delete (say, an admin after the plan's owner) no longer overwrites it.

## [3.23.00] - 2026-10-16

### Added
- **Delete a finished plan** (Autonomous agents page → Plans): each finished plan (completed, failed, cancelled or expired) has a Delete button that asks for confirmation and then removes it from your list. Nothing is erased: the plan and its steps are kept and still open by id, and anything the plan created stays in your projects. A plan that is still running cannot be deleted; cancel it first. API: `DELETE /agents/plans/{plan_id}` (the plan's approver or an admin; 409 while active). See [docs/assistant-plan-mode.md](docs/assistant-plan-mode.md).

### Fixed
- The workflow editor header from 3.22.02 broke two quality gates (function complexity and the long-name tooltip audit); the title is now its own small component, with no visible change.

## [3.22.03] - 2026-10-16

### Fixed
- Tests only: the server's and the editor's loop rules are pinned to report the same issues in the same order (loop steps in their listed order; a loop without its review reports only that; an end step listed in a loop is not counted inside it).

## [3.22.02] - 2026-10-16

### Fixed
- **Dropdown lists now actually use the app's look** in Chrome 135+ and Safari 27+: in 3.22.01 the field's own styling switched the themed list back off, so the operating system's popup still showed.
- **Leaner workflow editor header**: the editor no longer shows a "Revision N" line under the workflow's name, and on an agent's Workflow tab the library icon beside the picker is gone, so the picker alone titles the editor. The workflow library list still shows each workflow's revision.

## [3.22.01] - 2026-10-16

### Fixed
- **Dropdowns match the app everywhere**: in Chrome 135+ and Safari 27+ the open list of every dropdown now uses the app's font, colours and menu look (theme-aware, with a check mark on the current choice) instead of the operating system's popup. Other browsers keep their native list.
- **Agent Workflow tab header**: the workflow picker is now a compact title-sized dropdown in place of the workflow's name (no repeated name beside it), with an icon link to the library page, so the toolbar fits on one row.

## [3.22.00] - 2026-10-16

When an autonomous agent stops for a human, the admin now sees why and decides how it goes on. Loops in the workflow editor must be wired so they can actually end, and an agent's Workflow tab can switch to another workflow.

### Added
- **A decision on runs that need a human** (Autonomous agents → agent → Runs): the run shows why it stopped (a loop that ran out of rounds with each persona's verdict and objections, a failed review with no way back, the budget, an end step, or a failed verification) and the decisions it allows. These are "Accept and continue", "Run one more round" and "Close the run", each with an optional note that the next revision step reads. The run resumes where it stopped, with a fresh step and model-call budget. API: `POST /agents/{agent_id}/runs/{run_id}/decision` (admins). See [docs/autonomous-agents.md](docs/autonomous-agents.md#when-a-run-needs-a-human).
- **Needs-decision notifications**: a count on the "Autonomous agents" sidebar item, a badge on each agent waiting in the list, and a banner on the agent's page that opens the run.
- **Workflow switcher on an agent's Workflow tab** (admins): point the agent at another library workflow (asks first when the editor has unsaved changes), plus a link to the workflow's library page.

### Changed
- **Loop rules on save**: creating, saving, importing or validating a workflow now refuses a loop that cannot end properly. A loop needs its review (a persona review or a final review). That review needs a passing arrow that leaves the loop and a failing arrow that stays inside it, and every one of its arrows must be labelled. No other loop step may lead out of the loop. Each problem is pinned to its step in the editor, and arrows drawn from a loop's review are labelled automatically.

### Upgrade notes
- Workflows stored before this release keep running unchanged (rules are checked only on save, import and validate); one that breaks a rule must be fixed the next time it is saved or duplicated.
- Runs that stopped for a human before this release carry no reason, so they can only be closed.

## [3.21.01] - 2026-10-16

### Fixed
- **Agent runs still failed at "Aggregate reviews in scope"** after 3.21.00: with up to 30,000 characters of reviews, the model thought for about 40 seconds and stopped at its output limit with almost nothing written. Agent steps now get 8,192 tokens of thinking room, up from 2,048.

## [3.21.00] - 2026-10-16

Fixes from a live browser test of autonomous agents and the workflow editor: agent runs no longer fail at the first step, and workflows can be started, opened and read.

### Added
- **Workflow library: "New workflow" and "Open"** on the Autonomous agents page (admins). "New workflow" creates a minimal Start → End workflow and opens it. Every library row opens in the editor at `/agents/workflows/{id}`, without going through an agent.

### Changed
- **Readable workflow canvases**: the editor and the run graph no longer shrink a large workflow until its text cannot be read. Zoom stays at 60% or more, the editor centres on Start, and the run graph centres on the step that is running (or the last one).
- **"Save as…" confirms the switch**: on an agent's Workflow tab it now says the agent runs the new copy. Before, it switched the agent silently.
- In a step's settings, "Add arrow" now comes before "Delete step", so connecting steps without dragging is easier to find.

### Fixed
- **Agent runs failed at "Aggregate reviews in scope"** ("the review analysis was not valid JSON"): the agent's model spent its whole output budget thinking and returned nothing. Every agent model call now has room for the model's thinking.
- **The editor showed the old workflow after "Save as…"**: it kept the previous name and an "Unsaved changes" badge, so Save would have overwritten the original. It now shows the copy, saved.

## [3.20.00] - 2026-10-15

Each Web Reviews connector has its own source, so two brands read from the same review site no longer share one.

### Changed
- **Web Reviews source per connector**: reviews used to import under one source per website (`web_www_trustpilot_com` for every Trustpilot page). Each connector now gets `web_<site>_<app_name>`, for example `web_trustpilot_example_air`. Filters, source profiles (PII, retention) and the AI assistant's personas or PR/FAQs pinned to a source now apply to one brand. The label is set when the connector is created, stored on it (`source_id`) and kept when the connector is renamed. A client cannot set it. See [docs/web-reviews.md](docs/web-reviews.md).

### Upgrade notes
- A connector saved before this release has no stored `source_id`. Its next import uses `web_<site>_<app_name>` from its current URL and name, and the next save stores it.
- Reviews already imported keep their old `web_<host>` source until they are relabelled. Changing a stored review's `source_platform` moves its counters to the new source (the aggregator handles the edit).

## [3.19.03] - 2026-10-15

Docs, examples and test fixtures use a fictional company.

### Changed
- The plan-mode docs, the AI assistant's planning hints, and the plan test fixtures now use a fictional airline ("Example Air", App Store id 1234567890, `com.example.air`) instead of a real company. The fixtures are renamed `plan-step-example.json`, `plans/valid-example.json` and `plan-step/example-run-fixtures.ts`.

## [3.19.02] - 2026-10-15

### Fixed
- **Web Reviews reported the end of a review list as a block**: a list with fewer pages than asked for ended with "`<target>`: blocked by HTTP 404", because the page-number fallback guessed `?page=N+1` past the last page. A 404 or 410 on a next page now ends the target normally. A first page that answers 404 is still reported.

## [3.19.01] - 2026-10-15

Fixes from a live end-to-end test of the full cycle: the AI assistant learns why a site cannot be analyzed, persona avatars get their image prompt, and the logs lose a warning that hid real ones.

### Fixed
- **`POST /scrapers/analyze-url` on a site that blocks plain HTTP** (Trustpilot answers 403) returned a 500 "Failed to analyze URL", which the assistant reported as an outage. A 403 or 429 is now a 400 that says the site refuses plain fetches and that the Web Reviews connector (managed browser) can read it. Any other fetch error is still a 500.
- **Persona avatars fell back to the generic image prompt**: the 200-token prompt call ran out of budget on an adaptive-thinking model and came back empty. It now has the same thinking headroom as enrichment (`shared/converse.with_thinking_headroom`).
- **"No application metrics to publish" warning on every API call**: silenced by its exact message, as Powertools documents. Every other warning still shows.

## [3.19.00] - 2026-10-15

Web Reviews can read the latest N pages, the latest N reviews, or everything, and resume a long crawl on the next run. Plugin ingestors start again, and review enrichment no longer breaks its JSON.

### Added
- **Web Reviews reading modes**: each target has `max_pages` (default **10**; `0` = all pages, up to 100) and a new `max_reviews` (default `0` = no limit, up to 5,000). For example, the latest 10 pages is `10`/`0`, the latest 200 reviews is `0`/`200`, and everything is `0`/`0`. Set them in the Scrapers page connector form, the AI assistant's `create_app_connector`, or `POST /integrations/web_reviews/apps`. See [docs/web-reviews.md](docs/web-reviews.md).
- **Web Reviews backfill**: a crawl that runs out of time, or reaches the run's 5,000-review cap, saves where it stopped. The next run continues from that page instead of starting over.
- **Web Reviews page cache**: a page whose content has not changed since the last run is not sent to the model again.

### Changed
- **More reviews captured per page**: a navigated page is scrolled to load lazy reviews. Up to 160,000 characters of page text are read, in chunks of 40,000, one model call each. Up to 400 reviews are kept per page (was 100), and a run sends up to 5,000 reviews (was 1,000).

### Fixed
- **Plugin ingestors failed at start-up** with `No module named 'pydantic'`: the ingestion layer now ships pydantic, which the ingest schemas need. A new test fails the build when a plugin Lambda imports a package its layer does not ship.
- **Review enrichment broke its JSON**: the enrichment model ran out of output tokens, was auto-continued, and the reply failed to parse. Enrichment, category and dimension re-classification now answer in one call with room for the model's thinking.
- **Idempotency warning on every processed review**: the feedback processor now gives its idempotency settings the invocation's remaining time.

### Upgrade notes
- Rebuild the Lambda layers (`./scripts/build-layers.sh`) before deploying: the ingestion layer gains `pydantic==2.14.1`.
- Existing Web Reviews targets keep their stored `max_pages`. Targets saved before this release have no `max_reviews`, which reads as `0` (no limit).

## [3.18.05] - 2026-10-15

Tests only: the trailing-newline fix of 3.18.04 is also checked on real validators.

### Changed
- `lambda/shared/test/test_regex_end_anchor.py` now also checks four shared validators (reprocess job ids, prototype form ids, company-context dates, raw-archive stems): each accepts its valid value and refuses it with a trailing `\n` or `\r\n`.

## [3.18.04] - 2026-10-15

Python validators and patterns now match the whole input: a trailing newline no longer passes as a valid id.

### Security
- **Exact end anchors in every backend regex**: Python's `$` also matches just before a trailing newline, so a validator such as `^[A-Za-z0-9_-]{1,64}$` accepted `"abc\n"`. All 51 such patterns in `lambda/` and `plugins/` now end with `\Z`. They cover conversation, project, scraper, job, ballot, pin and token ids, dates, design-system values, GitHub repo names and hosts. A value with a trailing newline is now refused (400) or, for a raw-archive name, hashed. A new test fails the build if a production `re.*` pattern uses `$` outside MULTILINE mode.

### Fixed
- **Raw archive keys never contain a newline**: an item id ending in a newline (possible from a JSON upload or a third-party API) used to name its S3 archive `raw/…/abc\n.json`. It now gets the hashed `h.<sha256>.json` name like any other unsafe id, and the retention worker matches that name.

### Upgrade notes
- No migration. An archive written before this release under a name ending in a newline is not matched by retention; this deployment has none.

## [3.18.03] - 2026-10-15

Plan mode no longer finishes a plan around a step that has not started yet.

### Fixed
- **Plan mode: a lost race no longer ends a plan early.** If a `wait` step failed to start because a concurrent update got there first, or a step behind a failed one failed to be marked skipped, the plan finished as `completed_with_errors` with that step still pending. A plan now keeps running while any step is pending, and the next decide (30 s later) starts or skips it. See [docs/assistant-plan-mode.md](docs/assistant-plan-mode.md), "Failure, cancel, expiry".

## [3.18.02] - 2026-10-15

Python backend mutation hardening: every Python module added or changed since 3.06 now has 0 surviving mutants. Tests and refactors only; nothing a user, an API caller or an operator can notice changes.

### Changed
- **Mutation-tested backend**: 37 Python modules and slices were mutation-tested with mutmut, and every mutant is now killed. They cover the dimension/tag config, source profiles and policies, PII redaction, retention and erasure, ingest archiving, model capacity and test, plugin circuit breaker, null-origin CORS, the plan-mode conductor (state, execution, decisions, waits, identity, canonical fingerprints), the aggregator's dimension counters and the whole Web Reviews plugin (browser, CDP client, page reader, extraction, block detection, handler). The new `*_mutation.py` suites pin exact values, boundaries, refusal messages and log lines. A few weaker duplicate tests were removed, as were some lines of dead code that no input can reach; no behaviour changes.

## [3.18.01] - 2026-10-15

Web Reviews hardening from the security review: page text can no longer close the model's data block, page reads are size-capped, and a target cannot be imported from another site.

### Fixed
- `POST /integrations/{source}/apps` answers **400** ("app must be an object") instead of 500 when `app` is a string, list or number.

### Security
- **Web Reviews prompt isolation**: the page-text delimiters are removed from the page case-insensitively and repeatedly, so a nested (`</page_</page_text>text>`) or re-cased (`</PAGE_TEXT>`) tag can no longer end the data block the extraction model reads.
- **Web Reviews memory bound**: JSON-LD is capped at ~1 MB per page in the browser and again in the plugin, and a browser reply over 8 MB is refused with a clear error (the browser session is still stopped), so a page cannot exhaust the ingestor's memory.
- **Web Reviews stays on the target's site**: a page the browser was redirected to on another host ends that target with `"<target>: redirected off-host"` (nothing from it is imported under the target's `web_<host>` source), and next pages must keep the target's scheme, host and port.

## [3.18.00] - 2026-10-15

Generic web reviews: a new plugin reads customer reviews from public review pages with a managed browser, one source per site ([docs/web-reviews.md](docs/web-reviews.md)).

### Added
- **Web Reviews plugin** (`web_reviews`): add public review pages (Trustpilot, TripAdvisor, forums, …) on **Scrapers → Data sources → Web Reviews** with a name, an https URL, pages per run (1-20, default 5) and a frequency (manual only by default); Run now, Edit, Delete and the last run per page. Each run uses one Amazon Bedrock AgentCore Browser session (`aws.browser.v1`, honest User-Agent, always stopped), reads page 1 and follows the next pages, and takes reviews from the page's JSON-LD or, without it, from its text with the `enrichment` model. Reviews are imported as `web_<host>` sources (`web_www_trustpilot_com`), so source profiles (PII, retention, restricted) apply per site.
- **Blocked sites are reported**: a page behind DataDome, HUMAN (PerimeterX), Cloudflare, AWS WAF, a CAPTCHA or an HTTP error ends the run with `"<page>: blocked by <vendor>"` on its card instead of an empty import. Measured from AWS: Trustpilot, TripAdvisor and airlines-inform.com are readable; Yelp, ConsumerAffairs and Reddit are blocked.
- `POST /integrations/web_reviews/apps` validates a page before saving it: https only, a public host (the shared SSRF guard), page and frequency bounds; unknown fields are dropped.
- **AI assistant**: `create_app_connector` takes `source: "web_reviews"` with `url` and `max_pages` (approval card shows the page, pages per run and schedule); `run_source` runs `web_reviews`. In plan mode the assistant finds review pages with web search, puts each chosen URL on the plan card, runs the import and can scope personas / PR-FAQs to the new `web_<host>` sources ([docs/assistant-plan-mode.md](docs/assistant-plan-mode.md)).

### Changed
- A plugin manifest may set `infrastructure.ingestor.browser: true` to get AgentCore browser permissions on its dedicated role ([docs/getting-started-plugins.md](docs/getting-started-plugins.md)).
- App-connector cards show up to two run errors and how many more.

### Upgrade notes
- **New IAM permissions** on the new `voc-ingestor-web_reviews` role: `bedrock-agentcore:StartBrowserSession` and `StopBrowserSession` on `arn:aws:bedrock-agentcore:<region>:aws:browser/aws.browser.v1`, and `bedrock-agentcore:ConnectBrowserAutomationStream` on `*` (that action has no resource type in IAM).
- **The plugin is on by default** (`pluginStatus.web_reviews: true`); it creates a Lambda, a log group and a disabled 15-minute schedule rule, and does nothing until a page is added. Set it to `false` in `voc-datalake/cdk.context.json` to leave it out.
- **Rebuild the ingestion layer** for its new dependency (`websocket-client==1.9.2`): `./scripts/build-layers.sh` (CDK synth rebuilds it too).
- AgentCore Browser runs in the deployment's region; it is available in the US, EU (incl. eu-central-1) and Asia Pacific regions on the AgentCore regions page. Browser time and model calls are billed ([AgentCore pricing](https://aws.amazon.com/bedrock/agentcore/pricing/)). Review each site's terms of use before adding it.
## [3.17.00] - 2026-10-14

AI assistant plan mode: a multi-step request becomes one plan the user approves once, and it runs in the agent runtime ([docs/assistant-plan-mode.md](docs/assistant-plan-mode.md)).

### Added
- **Plans in the assistant**: on any page the assistant can read a catalogue of every page's tools (`plan_catalogue`), run any page's read tools to ground a plan (`plan_lookup`), and propose a multi-step `voc-plan/1` plan (`propose_plan`); an invalid plan goes back to the model as an error list. The bubble shows a **plan card**: the goal, every step in order with its page and kind, each write as a fixed field table built from its arguments (outputs of earlier steps read "← output of step N", model-written text "written when it runs"), "will ask again" on the tools that always ask at run time, and the plan limits. **Approve and run** starts the plan through `POST /agents/plans`; **Change** asks the assistant to revise it; **Decline**.
- **Plan progress** in the bubble under an approved plan: each step's status, refreshed every 5 s while the panel is open; a step that needs approval shows exactly what it would write with Approve / Decline; Cancel; the summary and a link to the created project when it ends. Opt-in desktop notifications when a plan finishes or a step waits for approval. A **Plans** list on the Agents page opens the same view. `get_plan` / `cancel_plan` let the assistant follow and stop a plan.
- **Plan routes** under the existing `/agents/{proxy+}`: `POST /agents/plans` (any signed-in user approves their own plan; 400 lists each invalid step and field; at most 3 active plans per user), `GET /agents/plans`, `GET /agents/plans/{plan_id}`, `POST /agents/plans/{plan_id}/cancel` and `POST /agents/plans/{plan_id}/steps/{step_id}/approve|decline` (approve takes `{fingerprint}` of the paused write the card showed) ([docs/autonomous-agents.md](docs/autonomous-agents.md) → "Plans").
- `voc-agent-run` gains a plan branch: up to 3 ready steps at once, waits on source imports, scraper runs and project jobs, a paused step waits 30 minutes for its approver, a failed step skips its dependents, and the plan ends `completed` or `completed_with_errors` with a summary.
- New Lambda **`voc-plan-step`** (VocProcessingStack, Node.js 22, ARM64, built from `lambda/stream`) runs one plan write or think step as the approver through the domain APIs, writing exactly the approved arguments; any deviation, a never-pre-approvable tool or a changed approval returns the step for approval.
- `generate_personas` and `generate_document` take an optional `sources` list (source_platform values; an app connector's reviews are `<app_name>_iOS` / `<app_name>_Android`) that limits the feedback the job reads, on chat cards and in plans.
- New assistant tools: `run_source` (admins: start an app-review, GitHub Issues, S3 import or synthetic source now; `POST /sources/{source}/run`), `get_source_run` (admins: that run's status, errors redacted), `find_app_store_app` (App Store ids via Apple's public iTunes Search API; Google Play package names via web search when it is on), `build_prototype` (`POST /projects/{id}/build-prototype` with the route's own fields), each with its approval card where it writes.
- Dev mock: stateful `/agents/plans*` routes (a plan advances one step per poll; its second write stops for approval).

### Changed
- The assistant continues with the step it just proposed when the user answers with a short "go" / "yes" / "ok".
- The assistant now proposes a plan for a request with several steps across pages; one-step requests run as before. In a plan, the persona instructions, a PRD/PR-FAQ's feature idea and merge instructions are literals the user approves on the plan card (never model-written at run time), and the planner is told to name the plan's subject in them and pin `sources` to the new connector's reviews.
- `run_agent` and `cancel_agent_run` are offered to administrators only, in chat and in plans (their routes were already admin-only; non-admins used to get a card that then failed).

### Security
- Before each plan step the approver is re-checked in Cognito (exists, enabled, same account; still an administrator for admin-only tools); a disabled or demoted approver stops the plan at its next step. `admins` is forwarded only for an admin-only step whose re-check confirmed it. A delegated credential (MCP token, agent) can never approve a plan.
- Plans can never name `save_brand_settings` or the user-administration tools (approval card only); `delete_document`, `forget_memory` and `merge_memories` always ask again when a plan reaches them. A paused write's fingerprint is re-computed before it is offered for approval, and a write of either kind reported done without its approval fails its step.
- Approving a paused plan step binds to what the approver saw: `POST …/steps/{step_id}/approve` requires `{fingerprint}` (400 without it) and is conditional on the stored paused write's fingerprint, so a stale card answers 409 "This step changed; review it again" and never approves a write that replaced it. A resolved step must report exactly the approved write's fingerprint, or it fails and is never recorded as done.
- The 3-active-plans cap is atomic: a per-user counter (`PLANCAP#{sub}` in `voc-agents`) is taken in the same transaction that stores the plan and given back in the same transaction as its terminal status, so concurrent approvals cannot pass it.
- Delegated credentials (MCP tokens, agents) get 403 on every plan read, list, cancel and step resolve, not only on approve.
- A plan's think steps never get the user directory (`list_users`, `get_user_access`), and `voc-plan-step` has no Users API environment or invoke grant. Think steps in the scrapers and settings packs read as an administrator only while the approver still is one (re-checked in Cognito).
- `find_app_store_app` reads Apple's answer as a stream under a hard byte cap (cancelled past it, never buffered whole), follows no redirect, and keeps only results whose link is an `https://apps.apple.com/` page.

### Upgrade notes
- Deploy all stacks and the frontend together (`npm run deploy:all`): the plan UI needs the Agents API's plan routes, the stream Lambda's new tools and `voc-plan-step` from the same release. Plans are not visible until it is deployed.
- New Lambda `voc-plan-step` in VocProcessingStack. It invokes the projects, metrics, feedback-form, settings, scrapers, memory, agents, integrations and feedback-edit API Lambdas by name (not the users API) (they deploy with VocApiStack after it, as the agent runtime's delegates already do), reads the aggregates (GetItem/Query) and feedback tables, and calls the allowlisted Bedrock models.
- VocProcessingStack now imports the Cognito user pool from VocCoreStack (new cross-stack export) and grants the agent conductor `cognito-idp:AdminGetUser` / `AdminListGroupsForUser` on it plus `dynamodb:GetItem` on `voc-jobs`. Deploy order is unchanged (Processing before Api).

## [3.16.01] - 2026-10-14

Docs only: design for the AI assistant's plan mode.

### Added
- [docs/assistant-plan-mode.md](docs/assistant-plan-mode.md): how the assistant will turn a multi-step request into
  a plan the user approves once (with every write defined in it), run each step with one page's tools in the agent
  runtime, wait on imports and jobs, and fall back to an approval card for anything the plan did not define. Not
  built yet.

## [3.16.00] - 2026-10-10

Administrators can ask the AI assistant on the Settings page to create users, change them and set what they may see.

### Added
- AI assistant, Settings page (`settings` pack, administrators only): `create_user` (a new account; Cognito emails the
  temporary password), `update_user` (name, role or enabled state as a before → after diff) and `set_user_access` (which
  categories and sources a user may see), each proposed by the assistant and saved only after you approve the card,
  through the existing admin-only `/users/*` routes with your own session. Two reads back them: `list_users` (no `sub`,
  no flags) and `get_user_access`. Refused before any card: a duplicate email, an unknown username, your own role or
  enabled state, an access rule for an administrator, an unconfigured category or source; refused on approve when the
  user or grant changed since the card was shown. Deleting users, password resets and user flags stay in Settings →
  Users ([docs/categories.md](docs/categories.md) → "With the AI assistant").

### Changed
- `voc-chat-stream` may now invoke `voc-users-api` (env `USERS_FUNCTION`; the one new entry in its exact-ARN
  `lambda:InvokeFunction` statement) for the two admin-only reads above. Not on `/mcp/global`.

### Upgrade notes
- Deploy `VocApiStack` and the frontend together (the stream Lambda and the SPA share the assistant contract).

## [3.15.00] - 2026-10-10

The embeddable feedback widget tells a visitor inline when a submission fails, instead of a browser dialog.

### Changed
- Feedback widget (`/feedback-forms/{id}/iframe` embeds): a failed submission now shows an inline notice beside the
  arrows — "Failed to submit. Please try again.", or the API's own reason when it refused the submission (for example a
  text past the length bound) — announced as an alert region, with the typed feedback kept in the form. Pressing Next
  submits again and clears the notice. The previous browser `alert()` blocked the page and was lost on close
  ([docs/feedback-forms.md](docs/feedback-forms.md)).

### Fixed
- `npm run validate:codeql` exits 0 for Python again: three tests no longer assert on expressions with side effects or
  build an exception only to discard it, and the two remaining `error`-level results — both CodeQL 2.27 extractor false
  positives (a PEP 695 `**ParamSpec` read as an unassigned local; a variable assigned on the previous line) — are listed
  as accepted with their reasons in `scripts/codeql-summary.mjs`.

## [3.14.04] - 2026-10-10

Code hygiene from CodeQL's `code-quality-extended` suite; no behaviour changes.

### Added
- The public feedback widget's jsdom tests pin the three rating kinds: stars 1..`rating_max` with their hover labels
  (an empty label past the five named ones), numeric 1..10 with no label attribute, and the five labelled faces.

### Fixed
- The public feedback widget declares its question heading once per slide and builds the three rating-button kinds
  (emoji, numeric, stars) through one helper instead of three near-identical blocks; the rendered DOM is unchanged.
- `scripts/convert-template.mjs` returns `null` explicitly when a template or asset file cannot be read (the caller
  already treated the absence as a failed stack), drops an always-true guard and an unused loop variable.
- Removed an unused import from the CDK ESLint config, an unused constant from the dev mock, and an unused parameter
  from `frontend/scripts/fix-i18n.mjs`; four statements in `api-routes.ts` / `api-stack.ts` get the explicit semicolon
  the rest of those files use.

## [3.14.03] - 2026-10-10

Tooling and fixes: a local CodeQL scan (`npm run validate:codeql`), and the findings it raised in our own code.

### Added
- `npm run validate:codeql` runs CodeQL's `security-and-quality` suite over the whole repository (JavaScript/TypeScript
  and Python; `scripts/codeql.sh`, filters in `scripts/codeql-config.yml`, summary in `scripts/codeql-summary.mjs`). It is
  not a `validate.sh` step (a full run takes 10–20 minutes); the exit code is 1 on any `error`-level result. Findings that
  are by design (the e2e suite saving responses as evidence files, a test *about* `document.write`, the no-op tracer's
  `del`s) are listed as accepted, each with its reason, never counted. Needs `brew install codeql`.
- `lib/plugin-loader.integrity.test.ts` pins `generateIntegrityHashes`: a missing manifest is the same error, a component
  a plugin does not ship gets no integrity entry, and the hash moves only when a `.py` file changes.
- The public feedback widget's tests now enforce that `innerHTML` is only ever assigned constant markup and that dynamic
  text goes through `textContent`.

### Fixed
- `plugin-loader.ts` and `vite.config.ts` read files once instead of checking for them first (CodeQL file-system race);
  `prototype_pins.py` tests NaN with `math.isnan`.
- `scripts/convert-template.mjs` copies assets with `copyFileSync` instead of a shell `cp` built from template paths;
  `frontend/scripts/fix-i18n.mjs` builds nested locale containers with null prototypes.
- The public feedback widget drops an unused HTML-escape helper and an unused variable (every dynamic string it renders
  already goes through `textContent`, verified by the new test).
- e2e suite: markdown cells and CSS attribute selectors escape backslashes before their delimiter; the saved-session reset
  reads the file once; a dead assignment and a predicate named like `String.match` are gone; bridge harness log lines
  JSON-quote the values they print.
- Tests: inlined JSON in the widget harness escapes `</` and U+2028/9; two placeholder matchers use the literal text
  instead of a URL-shaped regex; a hand-rolled regex escape uses the shared `escapeRegExp`.

## [3.14.02] - 2026-10-10

The labels-vs-status rule now holds across the whole app, not only the feedback card: document types, source tiles, persona attributes and the project wizards are no longer coloured by what kind of thing they are. Colour is left to state.

### Changed
- **Document types** (the Documents rail on a project, its lineage footers, the wizard's document picker, Prioritization
  rows): every type is the same neutral pill with a lucide icon per type — PRD (file), PR/FAQ (newspaper), research
  (search), custom (pen), product report (bar chart), prototype (hammer) — instead of a tone per type (PRD blue, PR/FAQ
  green, research amber, custom purple, prototype amber). One shared `DocumentTypeBadge` replaces three separate maps.
- **Scrapers page**: every source tile — app sources, web scraper templates, paste / JSON / CSV import, synthetic data,
  and each source dialog's header — is the accent tile with its own icon; the kind of source was painted as six
  different tones before. A paused scraper keeps its grey tile; "Auto-discovered" on a plugin tile is now the blue
  provenance marker (like "built-in") rather than a second accent.
- **Personas** on a project: the detail sections are neutral cards and their attribute chips (demographics, tech
  savviness, activity, decision style, devices, tools), the primary goal panel and a scenario's trigger / outcome are
  grey with muted sub-headings, where each section had its own colour. **Pain points** keeps its red tone because that
  section is negative sentiment, a state.
- **Project wizards** (Generate Personas, Run Research, Generate Documents, Remix Documents): one accent icon tile, an
  accent progress bar and the standard primary Next / Submit button in every wizard, instead of amber, blue or green per
  wizard; a chosen output type, PR-FAQ / PRD option or filter uses the selected style (accent tint + accent border);
  research suggestions hover neutral; "Working Backwards" is a neutral label; the question numbers are grey.
- Smaller sweeps: a plugin's setup-instructions panel is one neutral panel for every plugin (its manifest colour no
  longer paints it, on the Settings source card and the Scrapers plugin dialog); Data Explorer folder / file icons,
  the Problem Analysis subcategory icon, the Prioritization submissions icon and the project owner's crown are the
  idle icon grey; the Prioritization team-score numbers are the text colour rather than a hue per axis; the personas,
  documents and research-notes empty states use the accent tile like the other empty states; research-note numbers
  are grey.
- [docs/kiro-design-system.md](docs/kiro-design-system.md) › Labels vs status: a table of these surfaces (before →
  after) and the list of tones deliberately kept as states; `theme/badgeTones.test.ts` pins each surface.

## [3.14.01] - 2026-10-10

Feedback cards no longer look like a Christmas tree: descriptive labels are neutral grey, the category is the one emphasised label, and colour is left to state (sentiment, urgency, privacy). The design system now says so as a rule.

### Changed
- Feedback cards on **Categories** (Feedback Results), the feedback detail page (Classification, Tags & filters) and the
  similar-feedback list use neutral labels: subcategory, journey stage, persona, dimension values and tags are all grey
  (`badge-muted`); the category is the single accent label; sentiment, Urgent and Redacted / Summary only keep their
  status tones exactly as before. A hand-set dimension value is told apart by its pencil icon and "Set by hand" title,
  not by a colour; "Changed by …" (a hand-set category) stays a small blue provenance marker with icon and text.
- The same rule on neighbouring lists: the Problem Analysis "+N" similar-problems count, a feedback form's type pill
  ("Prototype pins"), a scraper template's extraction method ("JSON-LD") and a company objective's horizon are now
  neutral labels rather than status-coloured chips. True status badges everywhere are unchanged.
- [docs/kiro-design-system.md](docs/kiro-design-system.md): new rule 15 and a **Labels vs status** section — a badge
  or chip is toned by meaning, never to tell labels apart: descriptive labels `badge-muted`, at most one `badge-accent`
  per row for the primary classification, `ok` / `warn` / `danger` / `info` / `aim` for state only (`info` = an
  informational state such as provenance, `aim` = AI / generated). Quotes KiroCrew's status-only `Badge` and its
  `SourceBadge` neutral-among-peers reasoning, with the feedback card as the worked example, the Badges recipe updated
  and a residue grep under Verifying a change. `theme/badgeTones.test.ts` fails when the feedback surfaces tint a
  descriptive label `info` / `aim` or show a second accent label.

## [3.14.00] - 2026-10-09

On the Scrapers page, the AI assistant can set up connectors for administrators: it proposes one, an approval card shows exactly what will be saved, and nothing happens until you approve.

### Added
- AI assistant on **Scrapers** (`/scrapers`), administrators only: `create_scraper` (a new web scraper via
  `POST /scrapers`), `update_scraper` (a before → after diff against the stored scraper; refused if the scraper changed
  since the card was shown) and `create_app_connector` (an iOS or Android app-review connector via
  `POST /integrations/{source}/apps`). A create never overwrites: an id that exists is refused before the card and
  again right before saving. New scrapers are saved disabled with no schedule unless you asked for one, and running
  one stays a separate, separately approved `run_scraper` step. See [docs/scrapers.md](docs/scrapers.md)
  ("With the AI assistant").
- The approval cards are deterministic. Each shows a fixed table of every saved field (URLs one per line with the host
  emphasised, method, selectors, pagination, schedule as "Off" / "Every N minutes", enabled, dimension defaults, tags)
  and the note "Nothing is saved until you approve". Once saved, the card links to the scraper
  (`/scrapers#scraper-<id>`), and the Scrapers list refreshes.
- `analyze_scraper_url`, an admin-only assistant read that suggests CSS selectors for a public https page through
  `POST /scrapers/analyze-url`. It saves nothing.
- For administrators, `list_scrapers` now also returns selectors, pagination and labels, so the assistant can propose
  updates.

### Changed
- On a project's Overview, every workflow step icon uses the accent purple.

### Upgrade notes
- Deploy the stream Lambda (`VocApiStack`, `voc-chat-stream`) and the frontend together. The new tools are in the
  contract on both sides, and an older SPA cannot render or execute the new approval cards. No IAM, route or data
  change is needed: the stream already holds an invoke grant on the scrapers API, and the writes go through the
  existing admin-only REST routes with the user's own token.
- These tools are not added to the global MCP server (`/mcp/global`). Writes there need their own decision.

## [3.13.00] - 2026-10-09

Administration gains a Version tab: what is deployed, and what changed in each release.

### Added
- Administration → **Version** (`/admin?tab=version`, admins only): the platform version (in this changelog's
  `3.13.00` form), the git commit and the build time (UTC), stamped into the frontend at build time. A build
  without git (for example from a tarball) shows the commit as `unknown`.
- The same tab shows these release notes, newest first. They load only when the tab is opened (a separate,
  same-origin script file, so the rest of the app does not get heavier), ten releases at a time with **Show older
  releases**. Links to `docs/` pages open the page on GitHub in a new tab.

### Upgrade notes
- The release notes are bundled into the frontend's public static files, like the rest of the app's code: anyone
  who can load the site can download them, even though the tab is admin-only. They carry no account data.

## [3.12.00] - 2026-10-09

Importing data — paste, CSV, JSON and S3 bulk import — is admin-only, on every route (owner decision 2026-10-08,
#242 follow-up).

### Changed
- Every `/scrapers/manual/*` route (`parse`, `parse/{job_id}`, `confirm`, `csv-upload`, `json-upload`) and every
  `/s3-import/*` route (`sources` list/create, `files`, `upload-url`, `file/{key}` delete) now answers `403` to a
  non-admin, before any S3, DynamoDB, SQS or model call. Each handler gates through one middleware, so a route added
  later is admin-only by default. See [docs/scrapers.md](docs/scrapers.md) and
  [docs/data-lake-structure.md](docs/data-lake-structure.md).
- Data Sources → New Source: for a non-admin the Manual Import, JSON Upload, CSV Upload and S3 Bulk Import tiles are
  disabled with the admin-only tooltip and a note; the import dialogs are never mounted. The S3 source's File Explorer
  shows an admin-only notice instead. App-review sources, synthetic data and feedback forms are unchanged.
- `POST /s3-import/upload-url` is create-only: it answers `409` when the file already exists, and the presigned URL is
  signed with `If-None-Match: *`, so S3 refuses (412) an overwrite that races the check. The response carries
  `upload_headers` the PUT must send. To replace a file, delete it first. The File Explorer now reports a refused
  upload instead of showing it as uploaded.
- `DELETE /s3-import/file/{key}` deletes only `<source>/<file.csv|.json|.jsonl>`; any other key (leading `/`, `..`, a
  root-level or nested key, `processed/`) is a `400`.
- `GET /settings/model` stays open: the agent detail page's Models tab (read-only for non-admins) reads the model
  list through it. No assistant or MCP tool reaches the import routes.

### Security
- A `users`-group caller could inject feedback into the enrichment pipeline (CSV/JSON/paste import, S3 upload), list
  the S3 import bucket and every staged file, and delete any object in that bucket, including `processed/`.
- The route-gate inventory (`lambda/api/test/test_route_admin_gates.py`) now lists the import writes as ADMIN_ONLY and
  pins the gated reads (`GET /s3-import/sources`, `GET /s3-import/files`, `GET /scrapers/manual/parse/{job_id}`) so
  they cannot silently reopen.

### Upgrade notes
- Non-admins can no longer import data via CSV, JSON, paste or S3, or see the S3 import bucket. Give anyone who
  imports data the `admins` group. Feedback already imported is unaffected.
- A script that re-uploads a file under the same name through `upload-url` now gets `409`; delete the file first, or
  use a new name.

## [3.11.00] - 2026-10-08

Brand settings and AI category generation are admin-only, and every mutating API route is now classified as
admin-only or open by decision in one test (owner decision 2026-10-08, #242).

### Changed
- `PUT /settings/brand` and `POST /settings/categories/generate` now answer `403` for non-admins, before the body is
  parsed, anything is written or Bedrock is called. `GET /settings/brand` stays open to every signed-in user. See
  [docs/categories.md](docs/categories.md).
- Administration → General & brand: for a non-admin the brand fields are read-only with a notice, and Save Changes
  is disabled with the admin-only tooltip. Categories: the AI Category Suggestions panel is shown to admins only.
  (The Administration page itself is already admin-only; this covers the in-page state too.)
- The AI assistant's `save_brand_settings` tool was already offered only to admins (settings pack + admin-only
  client tool), so it is unchanged; no MCP tool calls either route.

### Security
- Closes the remaining #242 gap: a `users`-group caller could overwrite the shared brand profile every AI surface
  reads and spend Bedrock on category generation.
- New route-gate inventory test (`lambda/api/test/test_route_admin_gates.py`): it parses every API handler, lists
  each POST/PUT/PATCH/DELETE route, and fails when a route is in neither the ADMIN_ONLY nor the OPEN_BY_DECISION
  table, when an ADMIN_ONLY route loses its structural `require_admin` gate, or when a table entry goes stale.

### Upgrade notes
- Non-admin users can no longer save brand settings or generate categories with AI. Add users who must do so to the
  `admins` group. No data migration or deploy-order change.

## [3.10.00] - 2026-10-08

Web scrapers are admin-only again: only admins can create, edit or analyze a scraper (owner decision, reversing
2026-10-04).

### Changed
- `POST /scrapers` (create and edit) and `POST /scrapers/analyze-url` (Auto-detect) now answer `403` for non-admins,
  before any secret read, URL fetch or Bedrock call — like `DELETE /scrapers/{id}` and `POST /scrapers/{id}/run`
  already did. MCP tokens and agents are never admin. An admin's schedule (`enabled`, `frequency_minutes`) is stored
  as sent; the save limits (shape, sizes, URL policy, scraper count, byte budget) still apply. Reads (list,
  templates, run status, run history) stay open to every signed-in user. See [docs/scrapers.md](docs/scrapers.md).
- Data Sources page: a non-admin sees scrapers read-only. The editor opens with every field disabled and a notice;
  Save, Auto-detect, Run Now and Delete are disabled with the admin-only tooltip; the web scraper templates under
  New Source are disabled. Manual import, JSON/CSV upload and the other source tiles are unchanged.

### Upgrade notes
- Non-admin users can no longer create or edit scrapers or analyze URLs. Scrapers they created earlier stay as they
  are and keep running on their schedule; an admin can edit or delete them. Add users who must manage scrapers to
  the `admins` group.

## [3.09.01] - 2026-10-08

Prototype isolation and pin hardening: prototype documents run in an opaque-origin sandbox, pin comments are
redacted, and only GitHub issues are refreshed in place.

### Fixed
- Pins from a standalone prototype keep working under the sandbox: `POST /feedback-forms/{form_id}/submit` answers
  a request with `Origin: null` with `Access-Control-Allow-Origin: null` and `Vary: Origin` (no credentials) — for
  `prototype_pin` forms only; every other form and route keeps its CORS unchanged. Inside the app the viewer accepts
  the frame's messages by window identity and answers on a private `MessageChannel` port. A prototype built before
  this release still stores pins from the app, but shows no "saved" notice or markers there until regenerated
  ([docs/feedback-forms.md](docs/feedback-forms.md)).
- The processor refreshes a stored item in place only for `github_issues` records; a record from any other source
  that carries `issue_attributes` is stored as a new item or skipped as a duplicate
  ([docs/github-issues.md](docs/github-issues.md)).

### Security
- Prototypes (`/prototypes/*`) are served with `sandbox allow-scripts allow-popups` and `form-action 'none'` in
  their CSP (CloudFront function and the response-headers fallback alike), and the in-app frame carries the same
  `sandbox` attribute. A prototype's script, opened standalone or framed, now runs on an opaque origin and can no
  longer read the app's Cognito tokens in `localStorage`. Prototypes relying on `localStorage`, cookies or `<form>`
  submits lose that.
- A tester's pin comment is redacted (emails, tokens, key=value secrets, digit runs) on the server before it is
  stored, like the pin's other free-text fields.

### Upgrade notes
- Deploy `VocCoreStack` (prototype CSP), `VocApiStack` (feedback-form Lambda) and `VocProcessingStack` (processor),
  then the frontend. No data migration. Regenerate a prototype to get the new pin widget's in-app notices and markers.

## [3.09.00] - 2026-10-08

Plugin recovery and GitHub issue updates: a tripped circuit breaker can be reset, issues already ingested follow
their changes, standalone prototypes accept pins, and VocApiStack leaves the resource ceiling behind.

### Added
- Settings → Data Sources: a source paused by its circuit breaker shows "Paused after repeated failures" (when, how
  many failed runs, a short reason) with a **Reset** button (admins). Reset clears the pause without turning the
  schedule back on. See [docs/plugin-architecture.md](docs/plugin-architecture.md) (Circuit Breaker).
- `POST /sources/{source}/reset` (admin): closes a source's circuit breaker without enabling its schedule.
  `GET /sources/status` reports per source `circuit: {tripped, tripped_at, failure_count, last_error}`; `last_error`
  goes to admins only.
- Prototype pins from a standalone prototype URL: opened in its own tab, a prototype's Feedback widget posts pins
  directly to its own form's public `POST /feedback-forms/{form_id}/submit` route (no credentials, Authorization
  header or referrer; the route's rate limit applies). Inside the app the viewer still relays pins with `postMessage`.
  Prototypes built before this release, and copies, still show the "open it from the VoC app" notice
  ([docs/feedback-forms.md](docs/feedback-forms.md)).

### Changed
- `PUT /sources/{source}/enable` also closes the source's circuit breaker, so turning a source back on fully restores
  it. Its response includes `circuit`.
- VocApiStack: every Lambda behind an API Gateway method has ONE invoke permission scoped to this RestApi instead of
  two per method. The all-plugins template drops from 479 to 388 resources (limit 500); each function is still
  invocable only by API Gateway from this RestApi ([docs/deployment.md](docs/deployment.md)).
- `scripts/check-version.mjs` also fails when the newest CHANGELOG release is not numbered above every existing
  section (historical out-of-order sections below it stay valid).

### Fixed
- **The plugin circuit breaker never worked in a deployed stack.** It addressed the watermarks table (key `source`)
  with `pk`/`sk` keys, so every read and write was refused and no failure was ever counted. Its state now lives in the
  aggregates table. A trip writes its record first and always; a failure to disable the schedule or write the record
  is logged and metered (`CircuitBreakerScheduleDisableFailed`, `CircuitBreakerTripRecordFailed`) and no longer skips
  the other step.
- **GitHub Issues: changes to an issue already ingested now reach the stored feedback.** Labels, close/reopen (and
  reason), milestone, +1 and other reactions, linked PRs, comment count, version or component are refreshed in place
  when a newer copy arrives from the webhook or the next poll. An edited title or body is re-enriched, and the
  Dashboard counters move with it. Older or identical copies change nothing. A person's category correction,
  hand-set dimensions and tags are never overwritten ([docs/github-issues.md](docs/github-issues.md)).
- GitHub Issues comments follow their issue: the poller re-sends every comment of a changed issue, so closing or
  relabelling an issue also updates its stored comments and the per-label and open counts.
- Processor: new items are written with `attribute_not_exists(pk)`, so a replayed or concurrent first copy can no
  longer overwrite an in-place refresh or a manual correction (all sources).
- Synthetic reviews: a `NaN` or `Infinity` rating no longer fails the whole run; it is stored without a rating.
- The plugin template's `sys.path` comment says what the line does (it adds the plugin's own folder).

### Security
- The prototype CSP (`/prototypes/*`) is set by a viewer-response CloudFront Function (`PrototypeCspFunction`,
  VocCoreStack). It adds exactly ONE `connect-src` source, the full submit URL of that prototype's own pin form, and
  only when the S3 object carries the generator-written `x-amz-meta-pin-submit-url` and its form id matches the
  document in the request path. Everything else keeps the strict base policy.

### Upgrade notes
- **The circuit breaker is live for the first time after this deploy.** A plugin that fails 5 times within 15 minutes
  (`CIRCUIT_BREAKER_THRESHOLD` / `CIRCUIT_BREAKER_WINDOW`) has its schedule turned off and its runs skipped until an
  admin turns it back on or presses Reset. Scheduled runs every 30 minutes cannot reach that alone; manual "Run now"
  retries and faster schedules can. Watch the `plugin.disabled` audit log line after deploying.
- Deploy VocCoreStack (new CloudFront Function on `/prototypes/*`) and VocApiStack (document generator gains
  `PIN_SUBMIT_API_BASE`; per-method Lambda permissions are replaced), then `scripts/refresh-api-stage.sh` as usual
  (`npm run deploy:infra` does it). CloudFormation creates the new permissions before deleting the old ones.
- After deploying, open one NEW prototype's signed URL standalone: the response must carry a single
  `Content-Security-Policy` ending in `connect-src https://<api>/v1/feedback-forms/pf_…/submit;`, and a pin must save.
- GitHub Issues: no backfill; stored issues refresh the next time GitHub reports a change. The idempotency key for
  github_issues now carries a content fingerprint. The poller lists all comments of each changed issue (usually one
  request; each comment counts against the 1,500-items-per-run cap).
- No new IAM: ingestors and the integrations API already read and write the aggregates table.

## [3.05.06] - 2026-10-08

Tooling only: more ruff rule families gate the Python code.

### Changed
- `voc-datalake/ruff.toml` now also selects LOG, PLE, RSE, A, PGH, ISC, T10, TID, ASYNC, DTZ001, PLW2901, EXE,
  ICN001, PYI034 and FURB167, so new findings of these kinds fail `scripts/validate.sh`. The few existing findings
  were fixed with no behaviour change: loop variables are no longer reassigned in their own loop, test datetimes carry
  a timezone, `xml.etree.ElementTree` is imported as `ET`, and the three operator scripts with a shebang
  (`scripts/mcp_tokens/backfill_creator_index.py`, `scripts/retention/rebuild_aggregates.py`,
  `scripts/retention/remove_ttl.py`) are now executable. The families measured and deliberately not selected are
  listed, with reasons, in `ruff.toml`.

## [3.08.04] - 2026-10-08

Docs only: the Kiro ACP bridge guide names credentials generically.

### Fixed
- `docs/kiro-acp-browser-bridge.md` lists "single sign-on credentials" instead of a company-internal tool name.

## [3.08.03] - 2026-10-08

Tests only: no account-specific data or local paths in the repository's tests.

### Fixed
- The e2e suite no longer defaults to one deployment's raw-data bucket: the S3 avatar proof in
  `e2e/tests/s3-personas-documents.spec.ts` needs `E2E_RAW_BUCKET` and says so when it is missing. The ops visual check
  writes its screenshots under the e2e output folder (`E2E_OUT`) unless `E2E_EVIDENCE_DIR` is set, and the budget notes
  no longer name a local path. A layout unit test uses a placeholder name.

## [3.08.02] - 2026-10-08

Tooling only: the agent write-guard on the quality gates is removed; the read-only notice stays.

### Removed
- The Kiro PreToolUse hook `.kiro/hooks/protect-quality-gates.json` (and its script). It also blocked writes to
  files that only mentioned the gate file. The read-only notice at the top of `eslint-rules/quality-gates.mjs`, the
  coding-standards steering rule and the test pinning `max-lines` at 400 / 750 remain.

## [3.08.01] - 2026-10-08

Tooling only: the remaining commits of PR #425 (quality gates) are merged. This release also puts the version back
above 3.08.00 — the 3.05.04 and 3.05.05 housekeeping releases were numbered below it.

### Changed
- CI prints the pending-gate counts (`scripts/quality-baseline.sh`) to the job summary after Validate, as an
  informational step that never fails the job.
- The shared ESLint quality-gate rules (`eslint-rules/`) and `scripts/knip-production.mjs` are now covered by their own
  tests (`voc-datalake/scripts/*.test.ts`, run in the CDK vitest suite), and `scripts/knip-production.mjs` fails
  clearly on a malformed or non-object `knip.jsonc`.
- `typecheck:cdk` type-checks the tools project without emitting files; the frontend is built before the CDK suite in CI.
- The competing-allocation moto test serializes its transactions (it flaked on CI).
- **Quality gates are human-owned.** `eslint-rules/quality-gates.mjs` now opens with a read-only notice for agents;
  the `max-lines` ceilings are fixed at 400 lines for production files and 750 for specs (was 730), pinned by
  `voc-datalake/scripts/quality-gate-rules.test.ts`. A new Kiro PreToolUse hook (`.kiro/hooks/protect-quality-gates.json`)
  blocks agent writes to that file, and the coding-standards steering says to fix the code instead of relaxing a gate.

## [3.05.05] - 2026-10-08

Housekeeping only: the generated plugin manifest catches up with `cdk.context.json`, and the repo's review agents use
Kiro's current configuration format.

### Fixed
- `voc-datalake/frontend/src/plugins/manifests.json` (generated by `npm run generate:manifests`) now shows
  `github_issues` as enabled, matching `pluginStatus` in `voc-datalake/cdk.context.json` since 2.16.00. The committed
  copy was stale; builds regenerate it, so a deployed frontend was not affected.

### Changed
- The repo's Kiro review agents (`.kiro/agents/quality-reviewer.json`, `security-reviewer.json`,
  `test-generator.json`) use Kiro's current tool names and a `permissions` block. Their access is the same as before.

## [3.05.04] - 2026-10-08

Tests only: mutation hardening of 47 stream Lambda files; the CDK test temp-dir cleanup gets a longer hook timeout.

### Changed

- Mutation-hardened specs for 47 files of the streaming chat Lambda (assistant contract and runtime, session record and recorder, Bedrock streaming and model fallback/override, attachments, tool specs, client and server tools, feedback search, CloudFront signing, persona context, handler); every one is at 0 surviving mutants. Equivalent-mutant code was simplified with no behaviour change.

## [3.08.00] - 2026-10-08

Settings → AI models can test a model's access and capacity before it is saved.

### Added
- **Test a model before saving it** (Settings → AI models): changing a surface's model is now a draft with
  **Save** / **Discard**; each row's **Test** sends one minimal request to exactly the model the draft resolves
  to (Automatic included; no fallback, no retry) and shows the result as a status: Available (latency and
  tokens per minute), No access, No capacity, Throttled, Not in this region, Not ready, Unavailable or Error.
  Saving a model whose last test did not pass asks for confirmation. **Test all models** tests every allowlisted
  model one at a time in a small table. See [docs/deployment.md](docs/deployment.md#testing-a-model-before-saving-it-settings--ai-models).
- **`POST /settings/model/test`** `{model_id}` and **`GET /settings/model/capacity`** (both admin-only): the test
  result `{model_id, invoked_id, status, ok, latency_ms, message, quota, checked_at}`, and each allowlisted
  model's tokens-per-minute quota from Service Quotas (no model call).

### Upgrade notes
- The settings Lambda role (`SettingsLambdaRole`, VocApiStack) gains the read-only
  **`servicequotas:ListServiceQuotas`** on `*` (the API has no resource-level permission; documented cdk-nag
  suppression). Nothing else changes; deploy as usual and refresh the API stage.
- **No capacity** means the model is subscribed but its tokens-per-minute quota is 0 in this account: the only
  action is to wait. The UI offers no quota-increase request for it.

## [3.07.00] - 2026-10-08

The AI surfaces move to the Claude 5.5 generation: Opus 5.5 and Haiku 5.5 join the model picker, and the
built-in defaults now use Sonnet 5.5, Opus 5.5 and Haiku 5.5.

### Added
- **Claude Opus 5.5** (`global.anthropic.claude-opus-5-5`) and **Claude Haiku 5.5**
  (`global.anthropic.claude-haiku-5-5`) in Settings → AI models, on every surface. Both reject `temperature` and an
  explicit thinking budget and do not support the Flex tier; requests to them omit all three automatically.
  Both have an `eu.` profile, so EU deployments can use them too ([docs/eu-deployment.md](docs/eu-deployment.md)).

### Changed
- **Built-in ("Automatic") surface defaults**: documents, utilities and the internal default bucket → Sonnet 5.5
  (was Sonnet 5); prototypes, agent conductor and agent final reviewer → Opus 5.5 (was Opus 5); feedback
  enrichment and memory → Haiku 5.5 (was Haiku 4.5). The AI assistant, agent workers and the persona panel stay on
  Sonnet 5.5. Every older model stays selectable; the picker describes them as previous generation.
- **Capacity fallback order** (REST/jobs and the streaming assistant): Sonnet 5.5 → Sonnet 5 → Sonnet 4.6 →
  Haiku 5.5 → Haiku 4.5 ([docs/deployment.md](docs/deployment.md#model-capacity-fallback)). Opus is still never a
  stand-in. Bedrock's own Opus safety fallback now runs Opus 5.5 → Opus 5 → Opus 4.8, and every hop is granted.
- The memory surface still asks for Flex; Haiku 5.5 does not support it, so memory calls go out on the default tier
  in one round trip ([docs/memory.md](docs/memory.md)).
- Persona generation on the documents surface now sizes its feedback corpus for Sonnet 5.5's 1M-token context
  (about 5× the previous budget), so more feedback reaches each persona run.
- `VocApiStack`: the Projects API role's Bedrock invoke grant moved from its default inline policy to its own
  customer-managed policy (same actions and resources) to stay clear of the role's inline-policy size quota.

### Upgrade notes
- **Bedrock model access**: grant Claude Opus 5.5 and Claude Haiku 5.5 in each account (and, for EU deployments,
  their `eu.` profiles) before relying on the new defaults. A deploy with `anthropicUseCase` set creates the
  agreements automatically, because the agreement list is derived from the allowlist. Without access, those surfaces
  fall back along the capacity chain to Sonnet 5.5 (prototypes and the agent conductor/reviewer get Sonnet, never an
  older Opus) — or pin them in Settings → AI models or with `-c defaultModelId`.
- **Pinned surfaces keep their pinned model**: only surfaces left on Automatic change. A `-c defaultModelId` pin
  written earlier is also kept.
- **Cost**: the new defaults bill at Opus 5.5 and Haiku 5.5 rates, and the documents surface sends larger persona
  prompts on Sonnet 5.5. Check the [Amazon Bedrock pricing page](https://aws.amazon.com/bedrock/pricing/) before
  deploying.
- The context windows of Opus 5.5 and Haiku 5.5 are recorded as 200K tokens (conservative, not yet confirmed on the
  model cards); prompts sized for those surfaces never assume more.

## [3.05.03] - 2026-10-08

Tooling only: the CDK test suite no longer fills the disk, and whole-package Stryker sweeps can start.

### Fixed
- The CDK vitest suite left one cloud assembly (about 340 MB, with `frontend/dist` and the Lambda bundles) in the
  system temp dir for every synth and never removed it. A Stryker sweep, which re-runs the synth tests once per
  mutant, left 21,579 of them and filled the disk. Each test file now synthesizes into its own directory under
  `<tmp>/voc-cdk-tests/`, removed when the file ends; directories of killed workers are swept by the next file
  (`lib/test-support/cdk-tmpdir.setup.ts`).
- Stryker's initial test run may take up to 30 minutes (was Stryker's default 5), so a whole-package frontend sweep no
  longer times out before it starts (`STRYKER_DRY_RUN_TIMEOUT_MINUTES`).

### Upgrade notes
- Contributors: old `cdk.out*` directories from earlier test runs stay in your temp dir (`$TMPDIR`, on macOS under
  `/var/folders/…/T/`). Delete them once, when no test or `cdk` command is running.

## [3.05.02] - 2026-10-08

Tooling: TypeScript mutation testing (Stryker per package, planner TS mode, brief).

### Changed

- Mutation tooling for the TypeScript packages: voc-datalake/scripts/mutate-ts.sh runs Stryker (vitest runner, per-test coverage, incremental cache) per file and lists every surviving mutant; node scripts/mutation-plan.mjs plan --ts batches files into agent jobs; the brief has a TypeScript section. The Settings → Users flags panel spec now pins its copy and rules (0 surviving mutants).

## [3.06.00] - 2026-10-08

Tag and filter feedback by your own dimensions (product, module, user type …) and tags, per-source data
protection (PII redaction, restricted sources, retention and erasure), CSV column mapping, and EU-only inference.

### Added
- **Dimensions** (Settings → Dimensions, `GET/PUT /settings/dimensions`): up to 10 admin-defined dimensions with
  allowed values and an optional one-level parent (product → module). Values come from the import, then the source
  profile, then the category's `product`, then the model (dimensions with `infer: true`). Feedback items gain
  `dimensions`, `dimension_sources` and `tags`; they are edited in place on a review (`PUT /feedback/{id}/dimensions`).
  See [docs/dimensions.md](docs/dimensions.md).
- **Filters** `channel`, `dims=key:value,…` and `tag` on `/feedback`, `/feedback/urgent`, `/feedback/search`,
  `/feedback/entities` and every `/metrics/*` view (summary, sentiment, categories, sources, personas, dimensions,
  github); `/metrics/summary`, `/sources` and `/personas` now also take `source`. Categories page filters for each.
  `GET /metrics/dimensions?key=` counts a dimension's values with a sentiment split (Dashboard "By dimension" card);
  `/feedback/entities` adds `channels`, `tags` and `dimensions`.
- **Source profiles** (Settings → Sources, `GET/PUT /settings/sources`): per source id, a PII policy (`allow`,
  `redact`, `summary_only`), `retention_days`, `restricted`, dimension defaults and tags. Redaction replaces
  emails, phone numbers, IBANs, cards and IPs (plus names and addresses through Comprehend for English and
  Spanish) before anything is archived or queued. See [docs/source-policies.md](docs/source-policies.md).
- **Access by source**: a user's access (Settings → Users → Category access) gains a Sources rule — default
  (every source that is not restricted), all, or selected. `PUT /users/{u}/category-access` takes
  `sources: ['*'] | [ids] | null` (null = back to the default); `GET /feedback/access` adds `sources_all`, `sources`,
  `source_rule` (`all` / `allow` / `deny`) and `sources_denied`.
- **Erasure** (Settings → Sources, `POST/GET /settings/erasure`): delete every review matching an author, source
  id, CSV row id or email (case-insensitive). A source id or CSV row id erasure must name its `source` (400 without).
  Only a SHA-256 hash of the value is stored. What erasure does not reach (copies in documents, conversations,
  memory, whole-file uploads) and what to do: [docs/source-policies.md](docs/source-policies.md).
- **CSV upload**: pick a source profile (`source_id`) and map columns (`column_map`: text, author, title, channel,
  tags, `dimension:<key>`, …); unmapped columns are kept in `metadata` instead of being dropped. Author and title
  are now stored. JSON upload, feedback forms (also the widget's `dimensions` embed option) and scrapers accept
  dimension defaults and tags.
- **AI assistant and MCP**: `channel` / `dims` / `tag` on the search, list, urgent, entities and metrics tools (and
  `source` on every metric view), a `list_dimensions` tool, a `dimensions` view in `get_metrics`, and form dimension defaults/tags in
  `update_feedback_form` ([docs/mcp.md](docs/mcp.md)).
- **EU deployment**: `-c inferenceScope=eu` sends every Bedrock call through `eu.` inference profiles and grants
  only those ([docs/eu-deployment.md](docs/eu-deployment.md)).

### Changed
- A message's `metadata` (and `metadata.custom_fields`) entry whose key is a configured dimension key is a dimension
  value (origin `source`) when no explicit `dimensions` value is given — an unmapped CSV column named `product`
  fills the `product` dimension.
- Feedback forms: the form's own `dimension_defaults` win over the widget's `dimensions` embed option, which may
  only fill keys the form leaves unset ([docs/feedback-forms.md](docs/feedback-forms.md)).
- `metadata.email` / `metadata.submitter_email` are stored lower-cased at ingestion.
- `POST /settings/categories/reprocess` accepts `mode: 'dimensions'`: re-infers model dimensions only, never
  overwriting a value set by the import, a profile or a person.
- New aggregate counters `METRIC#daily_dim…` and `METRIC#daily_tag#…` feed the dimension and tag views.

### Fixed
- A form submission the source policy rejects answers 400 instead of being queued unredacted.
- Admin-controlled text interpolated into enrichment prompts (channel, source, dimension and category descriptions)
  is one bounded line without newlines or braces.
- The processor resolves the model's category against the configured categories (unknown → `other`) on every
  enrichment path, so a made-up category can no longer reach the category index.

### Security
- A `restricted` source is invisible to users without an explicit grant on every list, item, search, metrics and
  entities route, in the AI assistant and over MCP; callers whose source rule hides anything are served from the
  items, never from the pre-computed counters.
- `redact` / `summary_only` sources keep no raw copy and never queue the author or unredacted text. Redaction also
  covers `url` / `source_url` (query strings) and metadata at any depth (nested maps such as `custom_fields`, lists).
- The AI assistant, which reads feedback straight from the table, applies the source rule as well as the category
  rule to every search, count and by-id lookup, and admits nothing when the rule cannot be read.
  `/metrics/categories` serves a source-restricted caller from the items, not the counters.
- Ingestion fails closed when the source profiles cannot be read: plugin runs fail and retry, webhooks and the form,
  upload and data-explorer routes answer 503, and the processor retries a message that carries no applied policy —
  nothing is archived or queued under the `allow` default.
- Feedback-form statistics read `source_platform`, so a source restriction applies to them.
- A research / persona job started by a source-restricted user reads that user's visible feedback instead of none.
- `voc-retention` holds an explicit IAM Deny on deleting `raw/csv_upload/*` and `raw/json_upload/*`.
- Per-item raw archives are named collision-free (`h.<sha256>` for ids that are not filename-safe or longer than 64
  characters), so two items no longer share one archive object and an erasure removes only the item's own copy.

### Upgrade notes
- **New IAM permission:** every ingestion-side Lambda (plugin ingestors and webhooks, manual import, feedback
  forms, data explorer) is granted `comprehend:DetectPiiEntities` and runs with `PII_COMPREHEND=1`. Nothing calls
  it until a source profile sets `pii: redact` or `summary_only`.
- **New `voc-retention` worker** (VocProcessingStack, daily schedule): the ONLY role in the app with a delete
  permission on customer data (feedback items and their `raw/*` objects, all versions). It deletes nothing unless a
  source profile sets `retention_days` or an admin requests an erasure. Whole-file CSV archives
  (`raw/csv_upload/*`) are never deleted; sources with retention or a non-`allow` policy archive per item instead.
- **`-c inferenceScope=eu`** is opt-in (default `global`, templates unchanged). With `eu`, web search is never
  deployed (an explicit `-c enableWebSearch=true` fails the synth) and persona avatars are disabled.
- **CSV `source_id`:** a CSV upload with a `source_id` stores its reviews under that id as `source_platform`
  instead of `manual_import`; earlier imports keep their source. The legacy `source` / `source_channel` CSV column
  still maps to the channel.
- **Existing reviews have no dimensions** until you define them and then run Settings → Categories → Reprocess in
  the dimensions mode (`mode: 'dimensions'`).
- **Archive names:** per-item raw archives written before this release for an id that was not filename-safe or was
  longer than 64 characters are no longer recognised by the retention worker; remove such leftovers by hand
  ([docs/source-policies.md](docs/source-policies.md)). GitHub Issues ids (`owner/repo#n`) are such ids: a
  re-ingested issue is archived under a new `h.<sha256>` name and its old object stays.
- **503 on ingestion routes:** the form submit, CSV/JSON upload and data-explorer routes (and plugin webhooks) can now
  answer `503` while the source settings are unreadable; callers should retry.
- **Web scrapers:** a scraper's reviews carry the scraper's name as their source, so a profile must use that name
  (in the id format); a `webscraper` profile never matches.

## [3.05.01] - 2026-10-08

Tests only: mutation hardening of the last 16 Python modules/slices; every Python module is now at 0 surviving mutants.

### Changed

- Mutation-hardened test suites for the integrations and memory APIs, the document and persona generator jobs, the aggregator's last slice, the memory policy, tracing, model fallback, agent artifacts/state machine/nodes, the normalized feedback item, and the synthetic-reviews and template ingestors (no behaviour change; equivalent-mutant constructs simplified).

## [3.05.00] - 2026-10-07

The plugin circuit breaker really stops a failing schedule, KiroCrew's data palette, a higher MCP rate limit, four
Lambdas upsized for CPU, and a validate gate that runs in about 4 minutes instead of 16.

### Added
- A gitleaks secret scan of the working tree is now a `scripts/validate.sh` step (`scripts/gitleaks-tree.sh`,
  using `.gitleaks.toml` and `.gitleaksignore`, with redacted output). CI installs gitleaks 8.30.1.
- `scripts/validate-affected.sh [<base>]` runs only the gates a track, agent or mutation branch needs, based on the
  paths it changed, including suites that read those files from other packages. `--explain` prints the mapping. See
  CONTRIBUTING.md → Quality gates.

### Changed
- **MCP:** each global MCP token (`POST /mcp/global`) can make up to 120 requests per UTC minute (was 60). Past
  that it still gets `429` with `Retry-After`, and tokens still live at most 90 days ([docs/mcp.md](docs/mcp.md)).
- **Charts and category colours** use KiroCrew's categorical data palette: accent purple, blue, teal, orange,
  violet, grey, green, amber. It replaces the purple→pink ramp on the Dashboard, the GitHub insights chart, the
  Categories bars and legend, the social-feed source edges and the Categories PDF. Sentiment keeps the status
  colours (positive = ok, negative = danger, mixed = warn, neutral = muted), as KiroCrew does for good/bad values
  ([docs/kiro-design-system.md](docs/kiro-design-system.md)).
- **Kiro Dark:** the success/positive green is `#1bb36b` (KiroCrew's Kiro green, lightened for contrast; was
  `#22c55e`), and the sidebar rail uses the card colour `#211d25`.
- **Lambda memory raised for CPU, upsize only:** `voc-agent-heartbeat`, `voc-logs-api`, `voc-memory-scanner` and
  `voc-mcp-tokens-api` go from 512 to 1,024 MB. All four were over the 70 % CPU ceiling in the 3.00.00 production
  check. Nothing was lowered, and Ballots stays at 1,024 MB ([docs/lambda-sizing.md](docs/lambda-sizing.md)).
- **VocIngestionStack:** each scheduled ingestor (`webscraper`, `app_reviews_ios`, `app_reviews_android`,
  `github_issues`) runs as its own IAM role, `IngestorRole<Plugin>`. It has the same base grants plus
  `events:DisableRule` on exactly its own schedule rule. Unscheduled ingestors keep the shared role.
- **`scripts/validate.sh`** runs its steps in four parallel lanes and stops at the first failure, printing that
  step's log tail. It keeps one log per step under `.cache/validate/logs/` and ends with a timing table (`--serial`,
  `--keep-going`, `--only`, `--list`). pytest runs on pytest-xdist and the CDK vitest suite on four workers. Wall time
  dropped from about 16 to about 4 minutes. The full gate now runs once per release, on the integration branch
  before the release commit; branches run the affected gates only.

### Removed
- The unused audit-to-EventBridge path (`AUDIT_EVENT_BUS` in `plugins/_shared/audit.py`). No stack ever set it.
  Plugin audit events remain one `AUDIT` CloudWatch log line each.

### Fixed
- The plugin circuit breaker now disables the plugin's EventBridge schedule when it trips. Before, the client it
  needed did not exist, so it only wrote the `CIRCUIT#<plugin>` / `TRIPPED` row, and the schedule kept invoking the
  ingestor every tick ([docs/plugin-architecture.md](docs/plugin-architecture.md), "Circuit Breaker").
- GitHub design-system imports (Company context → design references) pick up plain token files such as
  `tokens.json`, `design-tokens.json` and `tokens.css`. Before, they were skipped or ranked as ordinary CSS.
- Projects → Product context no longer fails with a 500 when the interview proposes a non-text lifecycle state;
  the bad value is dropped. A product-doc upload whose `filename` or `content_type` is not text now gets a 400
  instead of a 500.
- Ids and keys with a trailing newline (for example `rp_0123456789ab\n`) are refused everywhere they are validated:
  job, token, document edit/version, pin, conversation, scraper and company-context ids, GitHub repository names,
  and the field names and error codes shown on the Logs page.
- Kiro Light: the error/negative red is `#bd1c3a` (was `#c11d3b`), so a negative badge on a hovered row meets
  WCAG AA (4.64:1, was 4.48:1). PDF exports use the same red.
- The processor's batch-concurrency test no longer compares wall-clock times, which made it fail under load.

### Upgrade notes
- **VocIngestionStack** creates one IAM role per enabled scheduled plugin and moves those ingestors onto it, as an
  in-place Lambda update. Each scheduled ingestor gets `INGEST_SCHEDULE_RULE_NAME` in its environment.
- **Recovering a tripped plugin is now two steps.** Its schedule shows as disabled in Settings. Delete the
  `CIRCUIT#<plugin>` / `TRIPPED` item from the watermarks table, then re-enable the source in Settings.
  Re-enabling alone turns the schedule back on, but every run is skipped while that item exists.
- If you read plugin audit events from your own `AUDIT_EVENT_BUS`, use a CloudWatch Logs subscription or metric
  filter on the `AUDIT` log lines instead.
- **Cost of the upsizes:** all four functions are pay-per-use, so the per-call charge at most doubles, which is
  cents a month at current volume. The exception is `voc-mcp-tokens-api`'s SnapStart cache, which is billed while
  its version is active: about $1.95 → $3.90 a month.
- **Deploy** with `npm run deploy:infra`, so the API stage refresh runs. Re-run
  `scripts/capacity/capacity-query.sh --hours 168` once traffic exists. `voc-logs-api` is CPU-bound and may still
  read over 70 %; Power Tune it rather than raising it again.
- **Contributors:** install gitleaks 8.30+ (`brew install gitleaks`), and re-install `voc-datalake/requirements-dev.txt`
  (it adds `pytest-xdist`).

## [3.04.00] - 2026-10-07

Home offers the dashboard from the first visit, and each user can choose to open the app on the dashboard.

### Added

- Home: an **Open dashboard** button in the hero at all times (it used to appear only after the setup
  checklist was hidden or skipped), and a switch **Open the dashboard when I sign in**. With it on, opening
  the app — a fresh load of `/` or the redirect after sign-in — goes straight to `/dashboard`; the sidebar's
  Home link still shows Home. The same switch is on the Account page under Setup checklist.
- `PUT /settings/my-onboarding` accepts `start_page` (`home` | `dashboard`), alone or with `state`, and
  `GET` returns it (default `home`). It is stored per user next to the checklist state, so it follows the
  user across browsers.

### Changed

- `PUT /settings/my-onboarding` changes only the fields it names (one `UpdateItem`), so choosing a start
  page never resets the checklist, nor the reverse. An empty body now answers 400
  `Give state, start_page or both`.

## [3.00.05] - 2026-10-07

Docs only: mutation programme status and worktree cleanup recorded.

### Changed

- The mutation-hardening status (161 modules done, 16 slices left) and the worktree cleanup are recorded in todo.md for the next session. No code change.

## [3.00.04] - 2026-10-07

Tests only: mutation round 15 (8 modules/slices).

### Changed

- Eight more modules or slices are mutation-hardened to zero survivors — the aggregator's lines 1051–1565, the agents store's second half (so the whole store is done), the GitHub issues ingestor, agentic web search, the conductor's planning, document versioning's stale-save guard, batched DynamoDB reads and scraper run-error redaction. About 15 weaker tests removed; the unreachable branches those runs exposed are deleted. No behaviour change.

## [3.03.00] - 2026-10-07

Cancel keeps unsaved drafts; the assistant never covers a save row; the API stage is refreshed after every deploy so removed routes stop being served; the integrations and feedback-form APIs get 1,024 MB and SnapStart priming; e2e ledger and run-target fixes.

### Fixed

- Unsaved-changes guard: on `/admin` (General & brand), pressing **Cancel** in the "Unsaved changes"
  dialog no longer throws the brand edits away. The brand settings could load (or refetch) after you
  started typing — the fields are editable while they load — and replaced your edits, so the form went
  clean and the next navigation left without asking. A fresh server copy now only updates the fields
  you have not edited. The agent page (`/agents/{id}`) had the same flaw when the agent refetched (for
  example after a run updated its stats) and is fixed the same way. Every editor that uses the guard
  (Administration, Company, Account objectives, agents, workflows, Prioritization and the persona,
  document, user, scraper and feedback-form dialogs) now passes one shared test: edit, leave, Cancel,
  the draft is still there, and leaving again asks again.
- Accessibility: the First Name / Last Name labels in the user dialogs now name their inputs.
- Assistant launcher: at 390 px it no longer covers the full-width **Save Changes** on `/company`.
  Every form's primary save / submit row is now a registered sticky action bar the launcher keeps
  clear of: Company (vision & objectives, design system, design tokens), Account (Change Password,
  objectives), Connect (Create token), Memory (Remember, Import), Administration (data-source
  credentials, Start reprocessing), the feedback category picker, Prioritization row composition,
  project research notes and the product interview. A guard test fails when a new page renders a
  primary button without saying whether its row is registered or why it is exempt.
- Production e2e suite (`voc-datalake/frontend/e2e`, tests only), the spec bugs found by the 3.00.00
  verification:
  - `s2-agents` fills the custom step's "Instructions (required)" field by its label. It used to fill
    the workflow Description, so the save never landed and the agent ran the built-in workflow.
    Before every Run now, it checks that the agent runs this run's e2e workflow and that the workflow
    has no project step.
  - Any project an agent run creates is read from the run's journal and recorded in the ledger, so
    cleanup deletes it. Entities a browser create call makes are recorded too (projects, forms, agents
    with their workflow copy, workflows), including the ones the assistant creates through an
    approval card.
  - `s3-personas-documents` waits for the restored version after a Restore instead of racing the
    re-mounted Versions list.
  - s3 cleanup deletes every conversation the run started.
  - s3's avatar proof checks the content-addressed `avatars/{persona_id}/{hash}.{ext}` keys (plus the
    legacy flat ones) and must see every avatar a persona points at before the delete.
  - `assistant-bubble` judges a keyboard move where the launcher ends up, after its 150 ms
    transition. F5-a / F5-b (every audited page, both viewports) likewise judge the launcher once it
    has stopped moving, instead of one read after a fixed 300 ms sleep.
  - `unsaved-guard` reaches the agent through in-app links, so Back opens the in-app dialog. A new
    test checks that a full reload raises the browser's own leave prompt.
  - `unit/helpers.spec.ts` adds structural guards: every spec uses the suite `test`, every context a
    spec opens is prepared, every agent-run spec checks its target and deletes the projects its runs
    created, and no spec selects conversations by label.

### Changed

- Assistant launcher: it now moves only when it would actually sit on an action bar, instead of
  jumping above any bar visible anywhere in its column (a page with two forms, such as Account, no
  longer sends it to mid-screen).
- Deploy: `npm run deploy:infra` (and `npm run deploy` / `deploy:api` in `voc-datalake/`) now
  ends by re-deploying the API Gateway stage (`voc-datalake/scripts/refresh-api-stage.sh`, through
  the new `scripts/cdk-deploy.sh`; extra arguments still reach `cdk deploy`). This closes the
  3.00.00 gap where routes removed from the API (`POST /mcp`, `ANY /mcp/{proxy+}`) stayed live on
  the stage and answered 500 until it was redeployed by hand: CloudFormation snapshots the new
  deployment before it deletes removed methods. See
  [docs/deployment.md](docs/deployment.md#refresh-the-api-stage-after-every-deploy-removed-routes).
  The post-deploy ops check (`tests/ops-postdeploy.spec.ts`) now fails when the stage serves a
  method the API definition no longer has, or when a retired route answers 2xx or 5xx.
- Capacity: `voc-integrations-api` and `voc-feedback-form-api` go from 512 MB to 1,024 MB. Since the
  3.00.00 deploy both broke the 70 % CPU rule: integrations at 71.4 % weighted and 88.5 % p95 over 29
  long calls (warm calls too), and feedback forms at 79.9 % p95 over 60. Both are SnapStart functions,
  so the deploy publishes a new snapshotted version and moves the `live` alias. The SnapStart cache cost
  of each doubles, to about $3.90 a month
  ([docs/lambda-sizing.md](docs/lambda-sizing.md#snapstart-on-for-the-four-slow-apis)).
- SnapStart priming: the four SnapStart APIs now build every route's request-validation model before
  the snapshot. The integrations API also pre-parses the DynamoDB and Lambda SDK models that its run
  routes loaded lazily after every restore (locally, 83 ms → 23 ms CPU on the first
  `GET /sources/status?run_status=…`). The priming creates no client, makes no AWS call and holds no
  credential.

### Upgrade notes

- Deploy with `npm run deploy:infra` (or `voc-datalake/scripts/cdk-deploy.sh`): it runs `cdk deploy`
  and then refreshes the API stage, so routes removed from the API stop being served.
- If you deploy with a bare `cdk deploy` or with the synthesized CloudFormation templates, run
  `bash voc-datalake/scripts/refresh-api-stage.sh` after the stack update completes
  (`API_STACK=<prefix>-VocApiStack` for a prefixed deployment). It makes one write: a new
  deployment of stage `v1`.

## [3.02.00] - 2026-10-07

MCP token hardening: 90-day maximum lifetime, a per-token rate limit and a secret-scanning rule.

### Added

- Global MCP (`POST /mcp/global`): each token may make at most 60 authenticated requests per
  minute. The next one is answered **429** (JSON-RPC error `-32002`) with `Retry-After`, and
  counted in the `RateLimited` metric. One runaway assistant can no longer use up the stage
  throttle every other token shares. See [docs/mcp.md](docs/mcp.md#token-api-connect-page).
- `/.gitleaks.toml`: the default gitleaks rules plus `voc-mcp-token`, which reports a
  `voc_tok_…` token committed to the repository.

### Changed

- Connect → MCP & skills: a token now lives at most **90 days** (was 365); the form offers
  7, 30 or 90 days and `POST /connect/tokens` refuses `expires_in_days` above 90.

### Security

- Shorter-lived MCP credentials and a per-token request budget, following OWASP MCP01
  (short-lived, scoped tokens) and the MCP security best practices.

### Upgrade notes

- Tokens minted before this release keep their stored expiry, up to 365 days. To enforce the
  new bound at once, revoke them on Connect and mint new ones.
- Optional: add the `voc-mcp-token` regex from `.gitleaks.toml` as a GitHub secret-scanning
  custom pattern for your organisation, to catch tokens pasted in other repositories.
- Version order: the tests-only release numbered 3.00.03 below shipped after 3.01.00. It is
  kept as released; 3.02.00 contains both.

## [3.00.03] - 2026-10-07

Tests only: mutation round 14 (8 modules).

### Changed

- Eight more modules are mutation-hardened to zero survivors — the product-document extractor, company context and design-system storage, document history, the plugins' base webhook, onboarding state, the per-invocation cost line, collision-safe ids and the build-prototype node. About 30 weaker tests removed; the unreachable guards and fallbacks those runs exposed are deleted. No behaviour change.

## [3.01.00] - 2026-10-07

The global MCP server gains `get_agent_run`, so an assistant can follow the agent run it started.

### Added

- Global MCP (`POST /mcp/global`): a read tool `get_agent_run` returns one agent run by `run_id`
  (status, current step, project, error), or without `run_id` the agent's newest runs (`limit`, 1–50,
  default 5). It wraps the existing `GET /agents/{id}/runs[/{run_id}]` routes, so any token whose minter
  can see the agent may use it — read tokens included. Documented in [docs/mcp.md](docs/mcp.md) and the
  downloadable skill (`/voc-mcp-skill.md`).

### Upgrade notes

- No infrastructure change: the MCP Lambda already invokes the agents API. Re-download the skill on
  Connect to give assistants the new tool's guidance.

## [3.00.02] - 2026-10-07

Tests only: mutation round 13 (7 modules/slices).

### Changed

- Seven more modules are mutation-hardened to zero survivors — the Bedrock Converse wrapper (retries, tiers, chains, logging), the global MCP endpoint (every refusal byte for byte), user administration, the Android app-review ingestor, the agents' model helper, the SnapStart hooks and the feedback-form handler's entry point. About 40 weaker tests removed; the unreachable branches and defaults those runs exposed are deleted. No behaviour change.

## [3.00.01] - 2026-10-07

Tests only: mutation round 12 (6 modules/slices).

### Changed

- Six more modules are mutation-hardened to zero survivors — the agents store's first half (ids, cursors, cron parsing, agent normalisation), the run conductor, the agent heartbeat scheduler, CloudFront signed URLs, the agent runtime and the revise-document node. The conductor and heartbeat suites pin the shared instrumentation stack the 3.00.00 handlers wear. About 15 weaker tests removed; the unreachable guards those runs exposed are deleted. No behaviour change.

## [3.00.00] - 2026-10-07

A major release: the per-project MCP server, its token routes and `GET /projects/{id}/autoseed` are removed
(the global MCP on Connect replaces them). Also: the Home onboarding checklist, workflow editor parity, a
draggable assistant button, an unsaved-changes guard and a project Edit dialog; one Lambda sizing policy with
CPU measured on every function, memory raises and Power Tuning pins; faster cold starts (no X-Ray import, SnapStart
on four APIs); a creator index for `GET /connect/tokens` and one batched project read for Prioritization;
failure alarms that actually notify, 400s for malformed bodies, a 409 for a stale document save, collision-safe ids
and honest load-failure states; P2 and P3 production e2e coverage.

### Added

- Every Lambda now logs one `invocation_cost` line per invocation (CPU ms, wall ms, configured MB and CPU as a %
  of the function's share; numbers only, never a payload): the feedback processor, aggregator, agent conductor /
  nodes / persona panel / heartbeat, memory scanner / extractor / retention, the document and persona jobs,
  document merger, category reprocess, manual-import processor, MCP handlers, every plugin ingestor and webhook,
  the product-doc extractor and the TypeScript `voc-chat-stream` — not only the `@api_handler` APIs. One Logs
  Insights query (`filter message = "invocation_cost"`) now covers every function. See
  [docs/lambda-sizing.md](docs/lambda-sizing.md).
- `voc-datalake/scripts/capacity/capacity-query.sh`: a read-only capacity report for every deployed `voc-*`
  Lambda under the sizing policy (peak memory and both CPU figures, grouped by MemorySize), listing unmeasured
  functions and exiting non-zero on a breach; `--repo-sizes` judges at the checkout's sizes before they deploy.
- Read-only ops e2e specs (`E2E_OPS=1`, `frontend/e2e/playwright.ops.config.ts`): `ops-capacity` (every
  Lambda within policy) and `ops-postdeploy` (failure queues empty, alarms OK, processor batching 10 / 5 s,
  0 memory-worker ERROR lines, FlexFallback / ModelFallback / AssistantSessionWriteFailed at 0).
- [docs/lambda-sizing.md](docs/lambda-sizing.md): the policy, the queries, and a runbook for AWS Lambda Power
  Tuning (owner approval, non-production first, read-route payloads).
- `/projects` list: an **Edit** button on each card the caller can edit opens a dialog for the name and description,
  plus visibility for the owner or an admin. It saves through `PUT /projects/{id}` and `PUT /projects/{id}/visibility`,
  sending only what changed, and the card updates immediately
  ([project-workspace.md](docs/project-workspace.md#sharing-and-permissions)).
- Project page header: **Connect via MCP** opens Connect (`/connect?project={id}`) with the project pre-selected as
  the token's pin. It is where the removed Export / MCP tab used to send people for MCP access
  ([project-workspace.md](docs/project-workspace.md#mcp-access)).
- **Home onboarding buddy.** The "Getting started" content on `/` is now a setup checklist with a progress bar. Its
  five steps check themselves off from real state: categories set up with a product each, a feedback source
  connected (scraper or form), first feedback received, a first AI assistant conversation, and a project of your own.
  Each step links to where it is done. When every step is done it shows "You're ready" with **Hide for now** (a
  one-day snooze) and **Don't show again**; before that, **Skip** is always offered. The choice is stored per user
  on the server (`GET|PUT /settings/my-onboarding`, kept in the user's own `USERCTX#{sub}` row of the aggregates
  table, carried by the existing `/settings` proxy, so no new API Gateway resource). Once hidden, `/` shows the
  normal home with a link to the dashboard, and the checklist comes back from Home or **Account → Setup checklist**.
  The Home quick-start cards and the separate category card are folded into the checklist.
- Workflow editor (`/agents/:id?tab=workflow`): the built-in "Reviews → Prototype" workflow can now be built by hand
  from an empty canvas. **Clear canvas** starts from scratch; **Add arrow** in a step's settings wires a branch with a
  condition (pass / fail, agreed / not agreed, or always) and every outgoing arrow's condition is editable there;
  clicking a loop's frame on the canvas (or Tab + Enter) opens its settings — exit condition, max rounds (1–5) and
  member steps — and a step can join or leave a loop from its own settings. With nothing selected the panel shows the
  workflow name, description and an outline of steps and loops. See [docs/autonomous-agents.md](docs/autonomous-agents.md).
- **AI assistant button:** it can be dragged anywhere with the mouse or touch, or moved with the arrow keys
  when focused (Shift = bigger steps, Home = back to the corner). It always stays on screen, also after a
  resize, and keeps its position per user across reloads. Once moved, the open panel has a **Reset assistant
  button position** control, and the panel opens beside the button.
- **Unsaved changes:** every editor now asks before throwing edits away. One "Unsaved changes" dialog
  (Save / Discard / Cancel) appears when you leave with unsaved edits by a link, the Back button or a tab
  that would drop them, and when you close an editor dialog. Closing or reloading the browser tab shows
  the browser's own prompt. Save runs the editor's own save and leaves only once it succeeds. Covers the
  agent configuration tabs and workflow editor (`/agents/:id`), feedback form editor, scraper editor,
  persona and document editors (`/projects/:id`), company vision and design system (`/company`), my
  objectives (`/account`), brand settings (`/admin`), the user edit dialog and prioritization scores.
  Prioritization's earlier Discard/Stay dialog is replaced by this one.
- e2e suite: `tests/security-probes.spec.ts` checks the API directly. It covers the public form `iframe` route (JSON 404 for a bad id; CSP, `nosniff` and `no-referrer` on a real form), the CORS origin and `Bearer` challenge on a gateway 401, SSRF refusals on `POST /scrapers/analyze-url` (metadata IP, a redirect to it, localhost, `file://`), the `days` fallback, the e2e-user 403 on `DELETE /logs/validation/{source}`, and error bodies with no exception text. Latency budgets (`e2e/lib/budgets.ts`) set a p95 per screen and per endpoint from the 2.14.00 production measurements, and `screens.spec.ts` and `api-sweep.spec.ts` assert them. `E2E_BUDGETS=soft` records a breach as an annotation instead of failing. See `voc-datalake/frontend/e2e/README.md`.
- Production e2e suite, P2 coverage (`voc-datalake/frontend/e2e`, see its README): project sharing as two users
  (`sharing.spec.ts`), own personal memory add / +1 / forget / restore (`memory.spec.ts`), global MCP tokens minted,
  used on `/mcp/global` and revoked (`connect.spec.ts`), error states under injected 500 / 403 / timeout
  (`lib/inject.ts`, `error-states.spec.ts`), request counts per page load (`request-counts.spec.ts`), dashboard
  empty-state UI checks, Add Data Source offering enabled plugins only, the Manual Import date gate (cancelled at
  preview), persona create / edit / delete in track s3, and workflow archiving from the Workflow library in track
  s2. The default specs that need one user also run against the local dev mock (`E2E_MOCK=1`).
- P3 e2e specs (see `voc-datalake/frontend/e2e/README.md`, "P3 specs"): prioritization board and the public
  `/vote/:sessionId` ballot without a session; "My objectives & KPIs" save and restore; the FormEditor and Admin
  logs in-page tabs; an 8-locale raw-key and overflow smoke; slow 3G, dropped and offline list loads and a
  `/chat/stream` cut mid-answer recovered after reload; two-tab workflow (409), document and assistant concurrency;
  token expiry ("Session expired", silent refresh, a 401 retry); assistant desktop notifications; the main flows in
  both themes and the project flow at 390 px; prototype Enlarge Escape (#386) and tester pins; the F7 off-palette
  check on five screens. They also run against the local dev mock (`E2E_MOCK=1` with `playwright.config.ts`, the
  suite's one mock switch and runner).

### Changed

- The sizing policy's memory check is now PEAK memory (not p95): ≤ 70 % of MemorySize, ≤ 60 % for
  variable-payload functions (manual import, feedback / aggregation processors, memory extractor, document and
  persona jobs, document merger, category reprocess, S3-import ingestor, product-doc extractor). The rule, the
  classes and every function's pinned size now live in `voc-datalake/lib/sizing/policy.ts`. The first 7-day
  peak check of production (2.14.00) found no function over its ceiling, at the deployed sizes or at the
  CPU-raised sizes below, so no memory size changes for peak memory.
- `PUT /projects/{id}` refuses a blank or non-string `name` and a non-string `description` with **400**. The name
  is stored trimmed. Before this, a blank name was saved as-is.
- Account → Profile no longer says per-project tokens live on a project's Export / MCP tab. The **Copy to Kiro** menu
  no longer shows "Configure Kiro prompt in the Export / MCP tab".
- Workflow editor: a step without a verdict explains why its arrows have no condition; a blank step title is reported
  on the step ("title is required") like the server does; arrows and loop frames have readable accessible names.
- **Agent page:** the Save / Discard row stays pinned to the bottom of the page while you scroll. The
  assistant button keeps above any pinned action bar, so it no longer covers Save
  (e.g. `/agents/ag_eca50fefa298`).
- **Editor dialogs:** Escape and clicking outside now close the persona and document editors when nothing
  was changed, and ask first when something was (they used to ignore Escape entirely once text was typed).
- **Feedback forms (local mock):** the dev-mock forms use Kiro palette theme colours. The default theme of
  a new form was already the Kiro accent (`#8e48ff`, pinned by tests in the frontend and in
  `feedback_form_handler`). Forms saved earlier keep their stored colour, so a form created before 2.13
  with the old blue (`#3b82f6`) still shows that swatch until someone changes its theme.
- API Lambdas that ran above 70% of their CPU share get more memory, and with it more CPU (1,769 MB = 1 vCPU):
  `voc-ballots-api` 256→1024 MB; the agents, chat, metrics, projects, memory and scrapers APIs 512→1024 MB; the
  settings, data-explorer, logs, manual-import, integrations, s3-import, feedback-form and mcp-tokens APIs 256→512 MB.
  The rule is both resources: the worse of the weighted CPU share and the p95 share of calls of 100 ms or more must
  land at or below 70% (expected 36–65%), and peak memory use is already below 60% everywhere (at most 29% after the
  change on the raised functions). Every function's memory size is pinned by a CDK test (`lib/lambda-memory.test.ts`).
- The settings API's `available_models` rows carry a new `supports_flex` flag (false for every allowlisted model).
- Workflow **custom steps** (`custom_llm`) no longer offer pass / fail arrows: the step never reports a verdict, so
  its fail arrow could never be taken. The workflow editor offers only plain arrows out of a custom step, a custom
  step no longer counts as the reviewer of a `review_pass` loop, and `POST /workflows`, `PUT /workflows/{id}`,
  `POST /workflows/import` and `POST /workflows/validate` refuse a pass / fail arrow out of one with a 400 that
  names the step. Stored workflows that already have one are read as the runtime ran them (the `pass` arrow
  becomes plain, a never-taken `fail` arrow is dropped), so they keep running unchanged
  ([docs/autonomous-agents.md](docs/autonomous-agents.md)).
- `voc-research-step` (VocProcessingStack) is raised from 1,024 to 1,536 MB for CPU: its p95 CPU share of the
  calls that ran ≥ 100 ms was 74 % over the 7 days to 2026-10-06, above the 70 % rule in `lib/sizing/policy.ts`
  (docs/lambda-sizing.md).
- **Lambda sizing: AWS Lambda Power Tuning results for the six busiest API Lambdas** (production, 2026-10-06,
  read-only GET payloads, 512–2,048 MB, balanced strategy). The tool's balanced pick matches the 2.17.00 size for
  `voc-settings-api` (512 MB) and `voc-metrics-api`, `voc-projects-api`, `voc-memory-api`, `voc-agents-api`
  (1,024 MB), so those sizes now stand on the measured curve rather than a CPU projection. `voc-ballots-api`
  stays at 1,024 MB: the tool picked 512 MB, but 512 MB breaks the 70 % CPU rule on the production evidence.
  No size changes in this entry; the decisions are pinned in `lib/sizing/policy.ts` and
  `lib/lambda-memory.test.ts`, with the method and figures in [docs/lambda-sizing.md](docs/lambda-sizing.md).
- **Faster cold starts on every Python Lambda.** The X-Ray SDK is no longer imported at start-up. It was
  loaded on every cold start (about 350 ms of a 0.7–1.0 s import) even though no request is sampled, since
  Lambda tracing is `PassThrough` and the REST stage has tracing off. It now loads only for an invocation
  whose trace header says `Sampled=1`, so recorded traces are unchanged. Unsampled requests no longer carry
  an `X-Amzn-Trace-Id: …Sampled=0` header on outgoing calls. See
  [docs/lambda-sizing.md](docs/lambda-sizing.md#cold-starts).
- **SnapStart on `voc-integrations-api`, `voc-feedback-form-api`, `voc-memory-api` and
  `voc-mcp-tokens-api`**, the Lambdas behind the slow first load of `/sources/status`, `/feedback-forms`,
  `/memory` and `/connect/tokens`. API Gateway now invokes each one's published `live` alias. A
  before-snapshot hook builds the DynamoDB tables the route would otherwise build on its first request.
  Internal callers that invoke these functions by name still run `$LATEST`, with no snapshot. Measurements,
  uniqueness audit and costs: [docs/lambda-sizing.md](docs/lambda-sizing.md#snapstart-on-for-the-four-slow-apis).
- `GET /connect/tokens` (Connect page) now lists your global MCP tokens through a creator index — keys-only
  pointer rows in the `MCPGTOKEN` partition written with each mint — instead of reading every user's tokens and
  filtering; the token API role gains `dynamodb:BatchGetItem` on that partition. Authentication at `/mcp/global`,
  revoke, the audit log and the 20-active-token cap behave as before. See [docs/mcp.md](docs/mcp.md).
- The Prioritization page loads every project's documents in one request, `GET /projects?ids=a,b,…`, instead of one
  `GET /projects/{id}` per project. The batch answers only the projects you can view (missing, deleted and unshared
  ids are simply absent), returns no personas, takes up to 200 ids (400 above that; the page splits larger lists),
  and reuses the existing `GET /projects` method, so no API Gateway resource is added.
- e2e cleanup also archives this run's agents and workflows, revokes its global MCP tokens and forgets its memories
  (from the run's ledger only, as each entity's owner).
- **Lambda sizing rule, CPU half** ([docs/lambda-sizing.md](docs/lambda-sizing.md)): the capacity check
  (`scripts/capacity/capacity-query.sh`, the `ops-capacity` e2e spec) now computes BOTH CPU figures (weighted and
  p95 share) over invocations of 100 ms or more only. A function with fewer than 20 such calls in the window is
  reported as "insufficient data", not as a breach. A size pinned by AWS Lambda Power Tuning overrides the CPU rule;
  its peak memory is still judged. Why: the 2026-10-06 Power Tuning run showed an 87–95 % weighted share at 1,024 MB
  on six functions whose duration does not improve with more memory. No function size changes.
- [mcp.md](docs/mcp.md) documents a known limitation: when `/mcp/global` refuses a token, API Gateway renames
  the `WWW-Authenticate` header to `x-amzn-Remapped-WWW-Authenticate`, so MCP clients get the 401 without a
  Bearer challenge. Treat any 401 from that endpoint as "mint a new token on Connect".

### Deprecated

- The per-project MCP server (`POST /mcp`) and its token routes (`/projects/{id}/api-tokens`): the UI no
  longer mints or lists those tokens, and this same release removes them (see **Removed**). The global MCP on
  Connect replaces it ([mcp.md](docs/mcp.md)).

### Removed

- The project page's **Export / MCP** tab: per-project token mint/revoke, the per-project `mcp.json`, the Kiro
  "autoseed" copy-context card and the Kiro export-prompt editor. An old `?tab=mcp` link opens Overview.
- **The per-project MCP server** (breaking): `POST /mcp`, `/mcp/{proxy+}` (including `GET /mcp/autoseed/{project_id}`),
  the `voc-mcp-api` Lambda with its role and log group, and its `/mcp/POST` and `/mcp/{proxy+}` stage throttles
  (VocApiStack). The global server `POST /mcp/global` and the Connect token routes `/connect/tokens` are unchanged;
  `/mcp` stays only as the parent of `/mcp/global`, behind the same bearer-token shape authorizer
  ([docs/mcp.md](docs/mcp.md)).
- **The per-project MCP token routes** (breaking): `GET` / `POST /projects/{id}/api-tokens` and
  `DELETE /projects/{id}/api-tokens/{token_id}` now answer 404.
- **`GET /projects/{id}/autoseed`** (breaking): the Kiro context bundle the removed Export / MCP tab copied; nothing in
  the app, the assistant or the agents runtime called it. It now answers 404.
- **The per-project Kiro export prompt**: **Copy to Kiro** in a document's export menu always pastes the backend's
  instructions (`kiro_default_export_prompt`). A prompt saved on a project is no longer read or returned by
  `GET /projects/{id}`, and `POST /projects` / `PUT /projects/{id}` ignore a `kiro_export_prompt` field
  ([docs/project-workspace.md](docs/project-workspace.md)).

### Fixed

- `POST /scrapers/analyze-url` and `POST /scrapers` answer a malformed body (not JSON, or JSON that is not an
  object) with 400 instead of a 502. `analyze-url` answers a refused redirect (a public page that redirects to a
  private or metadata address) with a 400 that names the refusal, instead of the generic 500 "Failed to analyze
  URL". The redirect target was already never fetched. Both were found by the e2e security probes.
- Every other API write route now does the same: a body that is not JSON, or JSON that is not an object (an
  array, a string), is a 400 and nothing is written, where it used to be a 500/502. Covered: `/chat/conversations/{id}`,
  `/data-explorer/s3` and `/feedback`, `PUT /feedback/{id}/category`, `/feedback-forms` create/update and the
  public `/feedback-forms/{id}/submit` (only the unparseable-JSON case changes there), `/integrations/{source}/credentials`
  and `/apps`, `/scrapers/manual/*` (parse, confirm, CSV and JSON upload), `/memory` writes, retrieve and
  conflict-check, `/s3-import/sources` and `/upload-url`, `/settings/model`, `/resolved-problems`, `/brand`,
  `/categories`, `/categories/generate` and `/categories/reprocess`, `/users` create/update/group/category-access,
  and the `/projects` write routes (project, visibility, members, owner, personas and notes, generation, research,
  documents, API tokens, product context, product docs, PR/FAQ autofill and the AI suggest routes, product report).
  Routes that already refused a non-object body keep their message; an unparseable one now reads "the request
  body must be JSON". `[]`, `false`, `0` and `""` are no longer silently treated as an empty body (except on the
  public form submit and `POST /sources/{source}/run`, which keep accepting them as before).
- **DLQ / failure-queue alarms now actually notify.** The `voc-ops-alarms` SNS topic (VocCoreStack) had only the
  TLS-only Deny in its topic policy (`enforceSSL` replaces SNS's default access policy), so CloudWatch could not
  publish to it: every alarm action failed with "not authorized to perform: SNS:Publish", and none of the five
  failure-queue alarms (Core, Ingestion, Processing) ever emailed. The topic policy now allows
  `cloudwatch.amazonaws.com` to `sns:Publish`, only from this account (`aws:SourceAccount`) and only for this
  deployment's alarms (`aws:SourceArn` = `arn:aws:cloudwatch:<region>:<account>:alarm:voc-*`, or `<prefix>-voc-*`
  with a deployment prefix). It is the app's only SNS topic. Its KMS key already allowed CloudWatch.
- **A job that ends on a user-level answer no longer counts as a Lambda failure.** When a background job
  (`voc-job-persona-generator`, `voc-job-persona-importer`, `voc-job-document-generator`,
  `voc-job-document-merger`) stops with a 4xx-type outcome (no feedback for the chosen filters, a file it
  cannot read, something not found, not allowed, or a conflict), the job is marked **failed** with that reason in
  the project's Background Jobs panel, as before. It is now logged as a WARNING and the invocation ends
  normally, so it no longer shows up as a Lambda error, lands in the `voc-api-async-failures` queue, or trips its
  alarm. Real faults (Bedrock, DynamoDB, unexpected errors) still fail the invocation and reach the queue.
- **Generate personas** and **Run research** on a project answer at once when nothing matches. With no feedback
  for the chosen sources / categories / sentiments / time range (and the caller's category access),
  `POST /projects/{id}/personas/generate` and `POST /projects/{id}/research` now return **400** ("No feedback
  data found for the given filters" / "No feedback data found matching the filters. Try adjusting your filter
  criteria.") before any job is created or started, using a one-item read. Previously the job started and then
  failed, and for personas the failure landed in the async-failure queue. The wizard shows the reason on its
  final step and stays open so the filters can be widened.
- The web app now shows the server's reason for every refused request whose error body carries it under
  `error`, which is how every API Lambda answers a 400 / 403 / 404 / 409. Previously these screens showed
  "API Error: 400" and the like wherever they displayed the request's error.
- AI assistant: the first message of a conversation is saved before the stream starts. The save used to race the
  stream Lambda's first write of the same conversation and was refused (409, a console error) on about half of
  first messages; the server copy was adopted, so nothing was lost, but the error is gone now. A refused early save
  is silent and never replaces the question with the server copy.
- Project documents: a PRD or PR/FAQ generated on its own (wizard or the assistant's `generate_document`) continues
  the series started when both were generated together, and the reverse. 'X', 'X — PRD' and existing
  'X — PRD (vN)' are one PRD series (v1 → v2) instead of a new 'X (v1)'; PR/FAQs keep their own series. A project
  that already has two such series numbers its next version past both.
- Memory extraction no longer asks Bedrock for the Flex service tier on Claude Haiku 4.5, or on any model whose
  Bedrock model card does not list Flex: such models are sent the default tier on the first call (no refused
  request, no `FlexFallback`). A Flex refusal that still happens is logged once at WARNING instead of two ERROR
  lines, retried on the default tier and counted in `FlexFallback`.
- e2e suite: dialogs are found by accessible name (the open assistant panel is a dialog too); each spec starts with
  the persisted assistant/manual-import UI state removed from the saved sessions; every conversation a run starts
  is recorded for cleanup from the `/chat/stream` request, not only from a successful save. Offline checks:
  `npx playwright test -c playwright.unit.config.ts` in `voc-datalake/frontend/e2e`.
- **Projects** and **Feedback Forms** no longer claim there is nothing yet when their list could not be loaded. Offline
  or on an API error they used to show "No projects yet" / "No feedback forms yet" and invite a first create; they
  now show an announced "This could not be loaded" with **Try again**, and recover in place.
- The same applies to **Dashboard**, **Categories**, **Scrapers**, **Prioritization**, **Data Explorer** and an
  agent's **Runs** tab, which used to answer a failed read (offline, 500, 403) with "No feedback in this time range",
  "No categories" / "No feedback found", "No scrapers configured", "No Documents Found", an empty folder or "No runs
  yet". The **Agents** list and the **Workflow library** load-failure notes are now announced alerts with **Try
  again** too.
- **A document saved in two tabs no longer overwrites silently.** The document editor (project → Documents → Edit)
  sends the revision it loaded; when someone saved in between, `PUT /projects/{id}/documents/{document_id}` answers
  **409** and the editor shows "Someone saved a newer version of this document meanwhile." with **Load the latest** or
  **Save mine anyway** (nothing is lost either way: the other save stays in the version history). The new body field
  `expected_revision` is optional: the AI assistant's and MCP's `update_document` send none and behave as before.
- **Two creates in the same second no longer fail.** Project, persona, document, research-report, product-report and
  persona-note ids, and the manual scraper / source run ids, were `<prefix>_<YYYYmmddHHMMSS>`, so a second
  `POST /projects` (or a second document, persona, …) within the same second answered 500. Ids are now
  `<prefix>_<YYYYmmddHHMMSS>_<8 hex>`: still readable and time-sortable, and a create that does land on an existing key
  retries once with a fresh id. Existing ids keep working unchanged.
- e2e suite: the design audit's focus check no longer presses Escape when it finishes (it blurs instead), so it no
  longer closes the overlay it is auditing; the assistant's sessions-drawer spec in `modals.spec.ts` passed only when
  the drawer had more than three Tab stops.

### Upgrade notes

- **Deploy all stacks** (`cdk deploy --all`, the order in [docs/deployment.md](docs/deployment.md)). The VocApiStack
  deploy is slower than before: each changed SnapStart function (`voc-integrations-api`, `voc-feedback-form-api`,
  `voc-memory-api`, `voc-mcp-tokens-api`) publishes a new version and waits for its snapshot, a few minutes each.
- **Run the MCP creator-index backfill once per deployment**, after the new `voc-mcp-tokens-api` is live: from
  `voc-datalake/`, `.venv/bin/python scripts/mcp_tokens/backfill_creator_index.py` (a dry run, the default),
  then the same with `--apply` to write the pointers and the marker row. Until the marker exists,
  `GET /connect/tokens` also reads the old layout, so no token disappears in between ([mcp.md](docs/mcp.md)).
- **Per-project MCP tokens and `mcp.json` configs stop working** with this release: an assistant pointed at
  `{api}/mcp` gets 403, and a per-project token presented to `{api}/mcp/global` gets 401. Mint a global token on
  **Connect → MCP & skills** (`/connect`, optionally pinned to the project) and update the assistant's config
  before or right after deploying. There is nothing to revoke: the `/projects/{id}/api-tokens` routes are gone.
  The old token rows (`MCPTOKEN` partition of the projects table) and any saved per-project `kiro_export_prompt`
  stay stored, unused (Copy to Kiro no longer reads it); nothing is deleted.
- **Confirm alarm delivery** once VocCoreStack is deployed. An alarm already in ALARM (for example
  `voc-api-async-failures-…-messages-visible`) will **not** re-send, because CloudWatch notifies only on a state
  change. Force one on a test alarm with
  `aws cloudwatch set-alarm-state --alarm-name <alarm> --state-value ALARM --state-reason "delivery test"` (it
  returns to its real state at the next evaluation), check that the email arrives and the alarm history shows no
  "Action failed", and check in the SNS console that the alarm email subscription is **Confirmed**.
- **Re-measure cold starts and capacity** after traffic has exercised the new build, with the documented
  read-only queries in [docs/lambda-sizing.md](docs/lambda-sizing.md): the cold-start REPORT query
  ([Cold starts](docs/lambda-sizing.md#cold-starts); API traffic on the four SnapStart functions should show
  `Restore Duration` instead of `Init Duration`) and `scripts/capacity/capacity-query.sh` for every function
  under the sizing policy.
- Scripts that call `GET /projects/{id}/autoseed` or `/projects/{id}/api-tokens` must be removed; both are 404 now.
- Deploying removes the `voc-mcp-api` function, its IAM role/policy, its log group and two API Gateway methods (plus the
  `/mcp/{proxy+}` resource and its CORS method) from VocApiStack, and changes the API deployment.
- A stored workflow whose custom step had a `fail` arrow loses that arrow when it is next opened and saved (it was
  never taken). If the step it pointed at is reachable only through it, the editor now reports "this step is not
  connected to the start" for it: reconnect or delete that step before saving. Runs are unaffected.
- **VocApiStack gains 8 resources:** an `AWS::Lambda::Version` and an `AWS::Lambda::Alias` (`live`) for each
  of the four functions. With the per-project MCP server gone the stack has 472 with every plugin enabled, and a
  new test fails above 490. Each deploy that changes one of these functions publishes a new version and waits for its snapshot, which
  adds a few minutes. The superseded version is deleted.
- **SnapStart cost:** about $9.75/month in snapshot cache at the current sizes, plus about $0.05/month in
  restores at today's cold-start rate. No provisioned concurrency was added; its cost is in the doc.
- The two `voc-api-async-failures-…` messages from 2026-10-05 (persona generation with no feedback yet, F1) are
  not lost work: their jobs no longer exist, so a re-drive would only fail again. Delete them once this is
  deployed (SQS console → Purge, or delete the two messages), and the alarm returns to OK.
- After deploying, the worker and job Lambdas and `voc-chat-stream` start writing the `invocation_cost` line
  (one small INFO line per invocation, a negligible CloudWatch Logs cost). Run
  `scripts/capacity/capacity-query.sh` after a run that exercises them to close the CPU measurement gaps.
- Deploying `VocApiStack` changes `MemorySize` on 15 functions in place; nothing is renamed or replaced. GB-s per
  call doubles (quadruples for `voc-ballots-api`) until durations drop: at current production traffic about
  +551 GB-s/week, roughly $0.03/month. Check Lambda concurrency and cost budgets if your traffic is much higher.
- Document series counters stored under the old key (e.g. 'x — prd') become unused rows; nothing to migrate.

## [2.15.06] - 2026-10-07

Tests only: mutation round 11 (7 modules/slices); the feedback-form API is now hardened end to end.

### Changed

- Seven more modules are mutation-hardened to zero survivors — the MCP endpoint's transport, listing and refusals (lines 4245 to the end), the feedback-form API's second half (so the whole handler is done), prototype pins, MCP token parsing and reach, the agents' pin loop, memory embeddings and the shared table accessors. About 40 weaker tests removed; the unreachable conditions those runs exposed are deleted. No behaviour change.

## [2.15.05] - 2026-10-07

Tests only: mutation round 10 (8 modules/slices); the projects API is now hardened end to end.

### Changed

- Eight more modules are mutation-hardened to zero survivors — projects API lines 3718–4803 (ballot save, MCP token routes, pins, generator jobs; the whole projects handler is now done), the workflow schema, the research step handler, user flags, GitHub source config, the agents' project-selection and prototype nodes, and the plugins' EventBridge loader. About 70 weaker tests and five unused research fixtures removed; the unreachable fallbacks those runs exposed are deleted. No behaviour change.

## [2.15.04] - 2026-10-07

Tests only: mutation round 9 (7 modules/slices).

### Changed

- Seven more modules are mutation-hardened to zero survivors — projects API lines 1008–2233 (prioritization scoring, rows, freeze), document versioning lines 728–1498 (so the whole module is now done), the verification-fixture provider, GitHub issue mapping, plugin secret isolation, the SSRF URL policy and the agents' shared node base. About 10 weaker tests removed; the unreachable guards and fallbacks those runs exposed are deleted. No behaviour change.

## [2.15.03] - 2026-10-07

Tests only: mutation round 8 (7 modules/slices); the mutation runner can no longer leave an orphaned test process.

### Changed

- Seven more modules are mutation-hardened to zero survivors — product context (fields, uploads, documents), document versioning lines 1–727, design references (Figma/GitHub/uploads), the plugins' base ingestor, the S3 import API, the shared concurrency helper and the category gate. About 40 weaker tests removed; the unreachable guards and defaults those runs exposed are deleted. The mutation runner arms its timeout in the test process too, so an infinite-loop mutant can no longer outlive it. No behaviour change.

## [2.15.02] - 2026-10-07

Tests only: mutation round 7 (7 modules/slices).

### Changed

- Seven more modules are mutation-hardened to zero survivors — projects API lines 1–1007 (route wiring, job routes, the access middleware and batched gate reads), the shared feedback queries and LLM formatting, the global MCP tool catalogue and routes, the manual-import processor, the document merger, the plugins' raw archive and the project owner transfer. About 70 weaker tests removed; the unreachable guards and defaults those runs exposed are deleted. No behaviour change.

## [2.16.00] - 2026-10-06

The GitHub Issues connector is enabled, accepts any GitHub URL, and can bound a large backfill.

### Added

- GitHub Issues plugin settings **Only issues and comments created on or after** (`YYYY-MM-DD`) and **Skip authors with these GitHub roles** (e.g. `OWNER, MEMBER, COLLABORATOR`). Both judge each issue and comment on its own, so a customer's new reply on an old or maintainer-filed issue is still ingested; the start date also skips listing older pages. The webhook applies them exactly like the poller. See [docs/github-issues.md](docs/github-issues.md#sizing-a-large-repository), which also records the measured cost of backfilling a 6,500-issue repository.

### Changed

- The GitHub Issues plugin is enabled (`pluginStatus.github_issues: true`). It deploys its ingestor and `POST /webhooks/github_issues`, and stays idle until a token and repositories are saved in Settings and its schedule is enabled.
- The metrics API and plugin webhook receivers each hold one invoke permission scoped to the REST API instead of two per method, which keeps `VocApiStack` at 480 of CloudFormation's 500 resources with every plugin on (it reached 502 and failed to synthesize).

### Fixed

- A pasted repository deep link such as `https://github.com/owner/name/issues`, `…/issues/42` or `…/pulls` was silently dropped; it now names its repository. Entries that name no GitHub repository are logged as warnings on every run.

### Upgrade notes

- The first deploy creates two Lambdas (`voc-ingestor-github_issues`, `voc-webhook-github_issues`), a disabled schedule and a public, signature-checked webhook route. Set `"github_issues": false` in `cdk.context.json` to keep them out.
- CloudFormation replaces the metrics API's 22 per-method invoke permissions with one; the new one is created before the old ones are deleted.
- Before backfilling a large repository, set the start date and excluded roles: every ingested issue and comment costs a Bedrock call.
## [2.15.01] - 2026-10-06

Tests only: mutation round 6 (8 modules/slices).

### Changed

- Eight more modules are mutation-hardened to zero survivors — projects API lines 2234–3717 (row compose/recompose gating, ballot transaction shape, delete enumeration), the memory store's write/retrieval/merge half, app-review utilities, GitHub issue text parsing, the GitHub webhook (every refusal pinned exactly), the concurrent SQS batch processor, enabled-source parsing and the agents' handoff node. About 20 weaker tests removed; the unreachable guards those runs exposed are deleted. No behaviour change.

## [2.15.00] - 2026-10-06

Autonomous agents now receive the company context and the design system they were meant to read.

### Fixed

- **Agent prompts never carried company context or the design system.** The agents' context helper called the
  company-context and design-system builders without the aggregates table they read from, so every call failed
  silently (logged as `Context block unavailable`, `error_type: TypeError`) and the block was left out. The
  aggregate-reviews, custom-step and final-review nodes now get the company vision and objectives from
  **Settings → Company context**, and the final reviewer gets the design-system tokens, guidelines and reference
  summaries it checks prototypes against.

### Upgrade notes

- Agent runs send slightly larger prompts (both blocks are capped), and the final review can now fail a
  prototype that ignores the configured design system — it could not see it before. No stack or IAM change:
  the agent Lambdas already had `AGGREGATES_TABLE` and read access to it.

## [2.14.02] - 2026-10-06

Tests only: feedback-form API, first 450 lines mutation-hardened.

### Changed

- The feedback-form API (voc-feedback-form-api) has its configuration defaults, form-item shape, every submission and link refusal message and the link/URL bounds pinned by literal tests (lines 1-450 of the handler; the rest follows). No behaviour change.

## [2.14.01] - 2026-10-06

Mutation-hardening round 4: seven more Python modules get a suite that pins every refusal message, bound and
write literally; no behaviour change.

### Changed
- Tests: new mutation suites for the agent workflow graph, the `duplicate_document` node, `scrapers_handler`,
  the memory extractor and retention workers, `shared/ingest_schemas.py` and `shared/prompt_safety.py`; the
  weaker checks they supersede were pruned, and the round-4 duplication pairs across the mutation suites were
  folded into shared fixtures (jscpd reports 0 clones over `lambda/` and `plugins/`).
- Unreachable guards removed with no observable effect: the non-dict check inside `_scraper_url_error` (the shape
  check before it already refuses non-objects), the unused `notice` parameter of `prompt_safety.data_block`, the
  redundant `@classmethod` on pydantic validators in `ingest_schemas.py`, and a pre-check in
  `_parses_as_datetime` that pydantic performs itself.

## [2.14.00] - 2026-10-06

Fixes from a second end-to-end QA wave on production: document versions, server-saved assistant
conversations, faster processing, working agent runs and keyboard/contrast fixes across the app.

### Added

- **Document versions** on the project page: open, compare and restore earlier versions of a document.
  Every edit, in the editor or by the assistant, saves a new version, and a restore adds a version instead
  of rewriting one. New routes `GET /projects/{id}/documents/{doc}/versions` and
  `POST /projects/{id}/documents/{doc}/versions/{vid}/restore`. See
  [Project workspace](docs/project-workspace.md).
- **Regenerate avatar** button on personas.
- **Workflow archive**: `DELETE /workflows/{id}` and a Workflow library on the Agents page. See
  [Autonomous agents](docs/autonomous-agents.md).
- The assistant saves the conversation on the server while it answers. A reload mid-answer shows the
  partial answer ("Still generating…") and fills it in when the answer finishes.
- A per-request `invocation_cost` log line on the API Lambdas (CPU ms and % of the allocation).

### Changed

- `POST /chat/conversations/{id}` takes `baseRevision` and answers 409 when the server holds a newer
  revision or a reply is still being written. `GET` and the list return `runStatus`, `runId` and
  `revision`.
- `PUT /projects/{id}/documents/{doc}` returns the saved `document`; editing a PRD or PR/FAQ gives the
  saved version a new id.
- The regenerate-avatar response is a signed URL.
- A PRD and PR/FAQ generated together are titled "… — PRD" and "… — PR/FAQ".
- The project wizard's source list follows the selected time window; jobs are listed newest first.
- Processing: new feedback is picked up within 5 s (was 30 s), and a batch is enriched 5 records at a time
  (`VocProcessingStack`).
- The assistant runs independent lookups in parallel (up to 4).
- Faster `/metrics/*`, `/feedback/entities`, `/logs/*` and `GET /users`; fewer duplicate requests on
  Settings → plugins and Categories.
- The CloudFront URL-signing key Lambda has 256 MB.
- Every control shows the 2px accent focus ring; form controls have a 3:1 boundary in both themes, and
  checkboxes and radios are themed.
- Header copy is translated in all 8 locales.
- Chart axes, keywords, workflow labels and token badges are at least 12 px; corner radii follow the Kiro
  scale.
- Custom categories are coloured by rank (instead of all grey), with a matching legend swatch.

### Fixed

- Data Sources: disabled plugins are no longer offered, and the S3 and GitHub dialogs no longer answer 400
  and point to Settings instead.
- Manual Import: a review with no date gets the import date, the preview says so and the date stays
  editable; a refused import says why.
- Assistant: a conversation is saved as soon as a message is sent and survives a reload mid-answer.
- Assistant: streams no longer drop after 30 s of quiet (15 s keepalive).
- Assistant: feedback search finds feedback older than 90 days behind empty recent days (up to 400 days
  back, 90 days with data).
- Personas: generation now finds feedback older than 90 days with "Last year" or "All time".
- Personas: regenerated or deleted personas no longer leave their avatars in S3, and a regenerated avatar
  no longer shows the cached old image.
- Documents: an edit no longer overwrites the previous content.
- Agents: Run now and Cancel no longer answer 500 when the run started, and Cancel stops the execution.
- Agents: a custom step with no verdict follows its arrow (start → custom → end used to fail with "has no
  next step"); workflow editor arrows can be selected, configured and deleted.
- Agents: the step "Instructions" label no longer shows its translation key; the Runs tab event log is
  keyboard-scrollable and the selected run row is readable (AA contrast).
- Keyboard on phones: the closed menu is out of the Tab order; the open menu takes focus, closes on Escape
  or Tab-out and returns focus.
- The assistant panel and drawer take focus, and Escape closes the drawer; time-range popups support arrow
  keys and Escape; an empty Create Document dialog closes on Escape.
- One h1 per page; AA contrast on the avatar; the Connect and GitHub tables are keyboard-scrollable.
- Icons replace glyph ticks and stars, truncated names have tooltips, and the urgent count is grouped.

### Security

- The stream Lambda gains `GetItem`/`PutItem` on the conversations table only; the caller's partition is
  enforced in code.

### Upgrade notes

- **Deploy `VocProcessingStack`, `VocApiStack` and the frontend together.** The conversation save
  contract changed (`baseRevision`, 409) and the stream Lambda now writes conversations, so an older
  frontend (which sends no `baseRevision`) gets 409 on any conversation the stream has saved. No data
  migration.
- The processor's SQS batching window drops to 5 s and enrichment runs 5 records at a time, so it makes
  more concurrent Bedrock calls. Watch the `BedrockThrottleRetry` metric after the deploy.
- Persona avatars use a new S3 key layout. Old flat keys still resolve, and each one migrates (and the old
  object is swept) when that avatar is regenerated.
- Document edits now create versions. Revision rows live in the projects table under
  `DOCUMENT_VERSIONS#PROJECT#{id}`; deleting a custom document removes its revisions.
- `VocCoreStack` changes one Lambda's memory size (URL-signing key, 256 MB).

## [2.13.00] - 2026-10-05

Production repair from an end-to-end run of every page, plus model capacity fallback, one Account page and
token setup help.

### Added

- **Model capacity fallback.** When a Bedrock model is granted but cannot serve (throttled to zero, not
  ready, quota exceeded, not enabled), AI requests and the assistant fall down a per-surface chain:
  configured model → surface default → Sonnet 5.5 → Sonnet 5 → Sonnet 4.6 → Haiku 4.5. Opus is only used
  when it is the configured choice. A failed model is skipped for 5 minutes per container; the assistant
  falls back only before its first token. A `ModelFallback` CloudWatch metric (Surface/From/To) and the
  stored provenance name the model that actually answered. See [Deployment](docs/deployment.md).
- **Token setup help** on Administration → Integrations: where to create the Figma and GitHub tokens, the
  read-only permissions to grant, how to save and check them, what each failure means, and how they are
  stored. See [Company context](docs/company-context.md).
- **All time** preset in the time-range selector (every data view); the 90-day preset is labelled 90 days.
- `scripts/retention/rebuild_aggregates.py`: rebuilds the dashboard counters from the stored feedback
  (dry run by default; see [Processing pipeline](docs/processing-pipeline.md)).
- A production Playwright e2e suite with an accessibility audit (`npm run e2e:prod`, see
  `voc-datalake/frontend/e2e/README.md`).

### Changed

- **Account:** the sidebar user chip (avatar + name) opens the `/account` page, which now holds everything in
  one place: profile and groups, change password, language and theme, my objectives & KPIs, MCP tokens and
  sign out. `?tab=objectives` still jumps to the objectives.
- **Dashboard:** "Your workspace is empty" only shows when there is no feedback at all; feedback older than
  the selected window shows its newest date and a **Show all time** action.
- **Feedback forms:** a new form says plainly that it is disabled, with an **Enable now** action; the widget's
  default theme uses the Kiro palette, passes contrast and has a main landmark. The forms list loads every
  card's stats in one request (`GET /feedback-forms?include=stats`).
- `GET /users` and `GET /sources/status` are about 3–4× faster.
- PDF and print exports use the Kiro Light palette only.

### Removed

- The "My Profile" dialog (now the Account page).

### Fixed

- **The dashboard and every metrics view were empty:** the counters had expired under the old 90-day TTL;
  they were rebuilt from the 16,799 stored items.
- **Memory:** `GET /memory?scope=personal` and `GET /memory/review` no longer answer 502, so memory retrieval
  for the assistant and agents works again; the memory scanner and extractor can read session cursors again,
  so ended chats are extracted; the Memory page shows an error instead of "Nothing remembered here yet" when
  the review queue fails; review entries show both sides, and **Keep the existing one** keeps it.
- Import Persona, Add User and Edit User dialogs close on Escape and trap focus like every other dialog.
- Accessibility: text links are underlined, scroll regions are keyboard-reachable and named, heading order in
  the chat sidebar.
- A Company → Design system reference that failed to fetch shows "Failed" with its reason, not "Pending".
- The sidebar brand subtitle no longer changes after opening Administration.
- Agent run ids carry four random bytes instead of two, so runs started in the same millisecond no longer
  risk sharing a run record (older ids stay valid).

### Security

- Memory and agents Lambda roles hold only the DynamoDB actions their code calls.

### Upgrade notes

- On a deployment migrated from the 90-day TTL, run `scripts/retention/remove_ttl.py --apply`, then
  `scripts/retention/rebuild_aggregates.py --apply` (both dry-run first).
- Deploy VocProcessingStack and VocApiStack together (memory grants move between them). The users API role
  gains `cognito-idp:ListGroups` and `ListUsersInGroup`.
- A throttled first model costs its full retry budget once before the fallback; Haiku surfaces can fall back
  to the costlier Sonnet. Consider an alarm on `ModelFallback`.

## [2.12.06] - 2026-10-05

Mutation hardening, night rounds 1–2 (14 modules/slices).

### Changed

- Fourteen more Lambda modules are mutation-hardened to zero survivors (shared API resolver, AWS clients, memory store first half, avatar, categorization, derivation, agents store/context blocks/select_personas/write_prd nodes, memory scanner, iTunes client, plugin audit, projects.py lines 1266–2671): every refusal, request shape, boundary and log line is pinned by a literal test; ~40 weaker tests removed; the unreachable guards and defaults those runs exposed are deleted. No response or write changes.

## [2.12.05] - 2026-10-05

Production hotfix: the dashboard and the AI assistant work again.

### Fixed

- **Dashboard, Categories and every feedback view were empty** (`/metrics/*` and `/feedback/*` answered
  502): the metrics Lambda imported `github_metrics`, a module its bundle never ships, so it failed to
  start. The module moved to `lambda/shared/`, and a new test fails when any API handler imports a
  sibling module its bundle does not contain.
- **The AI assistant answered "Stream error: 502"**: the stream Lambda's runtime check expected
  `awslambda.HttpResponseStream` to be a plain object, but the managed Node runtime provides a class,
  so every cold start threw. The check accepts the class.

## [2.12.04] - 2026-10-05

Tests only: mutation-hardening follow-ups.

### Changed

- The 20 Lambda modules mutation-hardened before the agents, memory and MCP features landed were re-run
  against the current code; project access (agent delegation claims), the aggregator's request shapes
  and the request-body protocols gained the literal pins the newer code lacked. 48 tests that only
  restated weaker versions of those pins were removed. No behaviour change.

## [2.12.03] - 2026-10-05

The `Environment` cost tag says production on a production deployment.

### Fixed

- Every stack's `Environment` tag follows the `environment` context key in `cdk.context.json` (default
  `production`), the same key that sets the API's CORS mode. It defaulted to `dev` before, so a
  production deployment was tagged dev. `CDK_ENV` still overrides it.

### Upgrade notes

- The next deploy re-tags every stack's resources; nothing is replaced.

## [2.12.02] - 2026-10-05

Tests only: the persona provenance fallback is pinned.

### Fixed

- A test now pins that a persona whose synthesis result reports no model is stamped with the persona
  surface's configured model.

## [2.12.01] - 2026-10-05

Persona provenance now records the model that actually generated the personas.

### Fixed

- Persona provenance (`llm_metadata.model`) names the model the synthesis step actually ran on, even if
  an admin changes the AI model during generation.

## [2.12.00] - 2026-10-05

Security and reliability fixes from the open-issue triage: public feedback-form hardening, the webscraper
SSRF path, ingest validation that actually runs, failure queues with alarms, private log views, safer
project deletion, and sturdier persona and document generation.

### Added

- **Failure-queue alarms.** Every dead-letter and failure queue (processing DLQ, memory-extract DLQ,
  aggregator stream failures, async API job failures, scheduled-ingestion DLQ) has a CloudWatch alarm that
  fires when a message is waiting, all publishing to one encrypted SNS topic (`voc-ops-alarms-*`). Set
  `-c alarmEmail=you@example.com` to get the emails. See [Deployment](docs/deployment.md#failure-queue-alarms-alarmemail).
- **Failure destinations for async work.** Failed asynchronous invocations of the persona, document,
  merge, persona-import and manual-import jobs land in `voc-api-async-failures`; the aggregator's DynamoDB
  stream sends a batch it cannot process to `voc-aggregator-stream-failures`; scheduled ingestion targets
  retry twice within an hour and then go to `voc-ingest-schedule-dlq` (#253).

### Changed

- **Saving a scraper is open to every signed-in user** (`POST /scrapers`); deleting and running one stay
  admin-only, and so do its schedule fields (`enabled`, frequency), which the server keeps for non-admins.
  Saves are bounded: 50 scrapers, 25 URLs each, field and size limits, a 400 naming the problem. See
  [Scrapers — Who can do what](docs/scrapers.md#who-can-do-what).
- **Ingest validation runs in production.** The message schema moved to the processor's own bundle
  (`lambda/shared/ingest_schemas.py`); a processor that cannot load it fails to start instead of running
  unvalidated, and a message that fails validation goes to the DLQ instead of being deleted. The schema
  now accepts what the real sources send: manual-import fields, form presets and custom fields, display
  source names, ratings 1–10, URLs up to 4,096 characters, and a blank or unparseable date falls back to
  the ingest time (#412, #249; schema fields from #421 by @proton0210).
- **Settings → Logs shows no customer data.** Validation entries list the record's field names and text
  length instead of a raw preview; processing and scraper errors show the error type and a fixed message
  instead of raw exception text. Clearing validation logs (`DELETE /logs/validation/{source}`) is
  admin-only; reading stays open.
- The AI Models card labels **Automatic** with the deployment-wide model when one is pinned (#275, from
  #402 by @perrozzi).
- Prioritization builds each project's document index once per load instead of once per row (#399, from
  #404 by @perrozzi).
- Regenerating personas avoids reusing the project's existing persona names (#240).
- Saved browser settings (sign-in, dashboard, manual-import draft) are versioned; existing data still loads.
- ModalShell's cross-document focus logic lives in `components/ModalShell/frameFocus.ts` with its own unit
  tests; no behaviour change (#385).

### Fixed

- Web scrapers set to **Manual only** no longer run on every scheduled tick; they run only from **Run now**.
- Scrapers page: a rejected save keeps the editor open and shows the server's reason.
- Data Explorer, Users and Logs routes keep a 4xx as a 4xx, `?days=abc`-style parameters answer 400, and
  clearing a large validation-log backlog deletes all of it (#263, from #403 by @perrozzi).
- Persona avatars no longer fail on a fresh account: the roles that call the image model can subscribe to
  its Marketplace product on first use (#274).
- **Deleting a project** also removes its job history, prototypes, product-doc files and its own persona
  avatars, and never another project's avatar (from #407 by @perrozzi).
- Persona avatar prompts use the AI-model picker's Utility model instead of the deployment default, and
  persona provenance names the model that actually ran (#273).
- One malformed persona in the model output no longer discards the whole generation: valid personas are
  kept and the number dropped is reported (#235).
- PRD and PR/FAQ generation sizes its feedback sample to the selected model's context window instead of
  always using 30 of 100 fetched reviews, and records `feedback_items_used` / `context_truncated` (#231).
- The document generator refuses a document type it cannot build, before any model call, instead of
  generating and saving it as a PR/FAQ (#397).
- Research without Step Functions, PRDs, PR/FAQs, personas and the PR/FAQ autofill, document-brief and
  research-question helpers honour and record the **date basis** (#258).
- Editing only the tags of a persona research note no longer fails.
- Dialogs, including the prototype enlarge overlay, keep Escape and the Tab trap working after an embedded
  prototype rewrites itself with `document.open()` (#386).
- Settings → source status and the Logs pages list every enabled plugin, plus manual imports (#256).
- `GET /feedback/urgent` reads past the first page and fetches items in batches instead of one read per row.
- JSON-LD review dates from the web scraper are stored in UTC instead of Europe/Berlin.
- Docs no longer claim a WAF protects the API; none is deployed, the public routes use per-method
  throttles (#246).

### Security

- **Feedback-form iframe XSS** (`GET /feedback-forms/{id}/iframe`): form ids are validated (404 otherwise)
  and every value written into the page is JSON-escaped; the page sends a Content-Security-Policy,
  `nosniff` and `no-referrer` (#379, core from #396 by @perrozzi). See [Feedback forms](docs/feedback-forms.md#public-route-input-limits).
- **Public form submissions are bounded** (`POST /feedback-forms/{id}/submit`): text ≤ 10,000 characters,
  name/email/page URL caps, at most 20 scalar custom fields, rating 1–10, no NaN/Infinity (#222).
- **Webscraper SSRF closed** (#244): one URL policy (public unicast only, embedded-IPv4 and NAT64 forms
  included) checked on scraper save, analyze-url and before every ingestor request; the ingestor pins
  each connection to the vetted address, re-checks every redirect hop, ignores proxy settings and refuses
  `https` → `http` redirects. See [Scrapers](docs/scrapers.md).
- API error responses no longer include raw exception text (Data Explorer, Users, scraper run status), and
  a plugin that fails at startup records only the error type in its run status.
- The Marketplace subscription grant covers only the image model's product (`aws-marketplace:ProductId`)
  and only the roles that call it.
- The streaming assistant no longer sends `Access-Control-Allow-Credentials`, and API Gateway error
  responses (4XX/5XX/401) carry the deployment's frontend origin instead of `*` (except in dev).

### Upgrade notes

- Validation was effectively off before this release. Messages that still do not match the schema (a
  non-http URL, a rating outside 1–10, nested JSON metadata, a numeric id) now go to the processing DLQ;
  watch its alarm after deploying.
- Each alarm costs about $0.10/month, and the topic's KMS key and the scheduled-ingestion DLQ's key about
  $1/month each.
- Hand-seeded feedback-form ids must match `[0-9A-Za-z_.-]{1,64}`; rename any other before upgrading.
- Scraper saves that exceed the new limits are refused with a 400; existing oversized configs can still
  be edited down.
- Persona avatars written before this release have no owner recorded, so deleting a project leaves them
  in place; regenerating a persona's avatar records its owner.
- PRD and PR/FAQ prompts now carry up to about 145 richer review records instead of 30 short snippets:
  expect higher input-token use per document.
- On a gateway error such as a 429, an embedded feedback widget now shows "Failed to load form." instead
  of "Feedback form unavailable."; submissions behave the same.

## [2.11.00] - 2026-10-05

Desktop notifications for the AI assistant, and the multi-session assistant mutation-hardened.

### Added

- **Desktop notifications for the AI assistant** (opt-in: the bell in the assistant header). While the
  app is open in a tab you are not looking at, or a conversation is not on screen, the browser notifies
  you when a conversation needs your approval (stays until clicked), has a new reply, or failed.
  Clicking one brings that conversation into view. The browser asks for permission on that first
  click. Notifications are generic, with no conversation text, so nothing private shows on a lock
  screen. They use the browser's Notification API only (no push service), so they arrive while the app
  is open in some tab, not after it is closed.

### Fixed

- Tests only: the multi-session assistant and its notifications are mutation-tested (Stryker on every
  changed line: 62% → 99.7% killed); the two remaining survivors in the thread store are module-load
  mutants the tests do kill in practice (the store crashes on import).

## [2.10.04] - 2026-10-05

Tests and tooling only: the metrics mutation suite passes the jscpd gate; the mutation programme's
done-list records metrics_handler as fully hardened.

### Fixed

- The metrics mutation suite's two day-walk tests share one partition-reading helper, so the whole-repo
  duplication gate (`jscpd`, threshold 0) passes again.

## [2.10.03] - 2026-10-05

Tests only: the Metrics API is mutation-hardened end to end.

### Changed

- Metrics API (`voc-metrics-api`, `/feedback/*` and `/metrics/*`): every route's reads, budgets,
  defaults and response keys are pinned by tests; `/metrics/summary` drops a few internal fallbacks that
  could never apply. No change to any response.

## [2.10.02] - 2026-10-05

Fixes the agent detail page, fills every gap in the local dev mock, and adds a gate that keeps it complete.

### Added

- New gate `npm run check:mock`, also a `scripts/validate.sh` step (so CI runs it) and part of
  `npm run check`. It fails when a frontend API call has no dev-mock route. Every `fetchApi(...)` call
  site must be listed in `voc-datalake/frontend/mock-coverage.json` with a probe, and the gate sends
  each probe to a freshly started mock. A missing entry, a stale entry, the mock's generic 404, a 405
  or a 5xx is a failure, and a route that never answers fails after 10 s instead of hanging. The rule for contributors and agents ("every frontend API call must be
  mocked") is in `.kiro/steering/tech.md`.
- Regression tests check that each page reads only the route params `routes.tsx` declares, and that
  the Data Sources page asks only the app-review plugins for app configs.

### Fixed

- Autonomous agents: opening an agent (`/agents/{id}`) always showed "This agent doesn't exist or you
  can't see it". The page read a route parameter the router never set, so it requested `/agents/` with
  no id. This affected deployed sites too, not just local dev.
- Data Sources page (`/scrapers`): no longer requests app configs for plugins that don't support them
  (GitHub Issues). That request failed with a 400 on every visit.
- Local dev mock (`npm run dev` / `npm run mock`): every endpoint the frontend can call now has a mock,
  shaped like the real API and keeping state while the mock runs. Newly mocked:
  - system logs and feedback search;
  - source enable/disable/run, integration credentials, and AI category generation;
  - scraper templates, analyze-URL, run history and delete;
  - manual, JSON and CSV import, and S3 import;
  - Data Explorer preview and save. Its listing and buckets now use the real response shape, so you
    can drill down to a file.
  - feedback-form CRUD, submissions and the public widget routes (config, submit, iframe);
  - project personas, documents, research, prototypes and their jobs, MCP API tokens and autoseed;
  - prototype pin threads.

  PATCH requests from the dev server are no longer blocked by CORS, and the source-status mock now
  returns a record keyed by source, like the API.

## [2.10.01] - 2026-10-05

Tests only: more coverage for running several assistant conversations at once.

### Fixed

- Tests now pin that an approval answered for a conversation that is not on screen resumes that
  conversation (not the one in view), and that late events for a closed conversation are dropped
  instead of reopening it.

## [2.10.00] - 2026-10-05

The AI Chat page uses the whole content area and lets you run several conversations at once.

### Added

- **Several assistant conversations at once.** Start a new conversation while another is still
  answering: each one streams, waits for approvals and saves on its own. The conversation list shows
  every open conversation with its state (running, waiting for your approval, failed, or a new reply you
  have not read yet); click one to switch to it without interrupting anything. Closing a running one
  stops it, and the saved session stays in the history. Up to 8 conversations stay open in memory; past
  that, the oldest one that is idle and not in view leaves memory (never a running one) and stays in the
  history.

### Changed

- **`/chat` (AI Chat)** fills the content area instead of a centred 4xl column, with a permanent
  conversation sidebar (New conversation, Open, History) beside the chat from the `lg` breakpoint up.
  The floating assistant's full-screen mode gets the same sidebar. Narrower screens and the bubble or
  expanded panel keep the history button, which opens the same list as a drawer.
## [2.09.01] - 2026-10-05

Tests only: the third mutation-hardening round meets the enforced gates.

### Fixed

- The round-3 mutation suites (metrics, processor, HTTP utils, global MCP tokens, PR/FAQ node, S3 import)
  pass pyright and jscpd again: typed fakes and narrowing instead of untyped attribute access, shared
  assertion helpers instead of repeated blocks, and the S3 import alias table pinned in its own shape.

## [2.09.00] - 2026-10-05

Every quality gate enforced at zero (waves 6–7), one zod major, mutation hardening rounds 1–3.

### Added

- `scripts/validate.sh` also runs pyright (standard mode + `reportUnnecessary*`), `check_tests_assert.py`
  (every pytest test asserts), jscpd over code and tests (threshold 0), and `tsc` on the frontend specs.
  Nothing is pending any more: the ruff `PENDING` block and every ESLint `PENDING_*` map are empty, the
  frontend specs are linted in the normal run, and `noUncheckedIndexedAccess` is on in every tsconfig.
- `scripts/check-version.mjs`: the newest version in this file must equal the three `package.json` versions.
- `lambda/shared/batch.py`: one batch-Lambda handler for the aggregator and the processor.
- Mutation-hardened test suites (`test_*_mutation*.py`, 0 surviving mutants each) for about 40 Python
  modules: the API handlers (metrics, MCP, chat, ballots, settings, data explorer, GitHub metrics), shared
  access and job modules, the agents' nodes, and the iOS/Android/webscraper/S3-import plugins. Weaker
  duplicate tests were deleted; floors per suite live in `scripts/mcp_gate.py`.

### Changed

- zod 4.6.5 (exact) in the CDK app, the frontend and the stream Lambda. The CDK uses the zod 4 APIs
  (`z.url()`, `z.prettifyError`, `error` instead of `errorMap`, `.loose()`), and the assistant contract
  lockstep test imports the stream module directly instead of evaluating it.
- All three core buckets are versioned with lifecycle rules: noncurrent versions expire after 90 days
  (raw data), 30 days (website) and 7 days (access logs); incomplete multipart uploads abort after 7 days.
- A project read with no caller (internal jobs) returns META without owner or member emails.
- No emojis in the frontend: sources, PDF headings and status cues use lucide icons (guarded by a test).
- `bedrock_call_with_retry` has `@overload`s (`raise_on_throttle=True` never returns `None`); the
  aggregator's DynamoDB requests are typed; `api/types.ts` is split (`api/projectTypes.ts`); `TestRouter`
  moved to `src/test/TestRouter.tsx`; Settings uses the shared `TabsTrack`.
- Many best-effort catch-all paths log with `logger.exception` (ERROR + traceback; they logged WARNING).

### Upgrade notes

- Bucket versioning adds storage for overwritten or deleted objects until the lifecycle rules expire them.

## [2.08.00] - 2026-10-05

Prototype pin feedback, one global MCP endpoint, GitHub Issues connector (`kvb/*`).

### Added

- Prototype pin feedback: every built prototype gets a `prototype_pin` feedback form; testers drop pins
  on elements from the in-app viewer (selector, text, position, redacted console errors), threads can be
  replied to, resolved and reopened, and reviewers see markers with `?review=1`. Agents read open pins
  (`collect_prototype_feedback` → `revise_prototype`) and resolve them only after a passing review.
  See [Feedback forms](docs/feedback-forms.md).
- Global MCP endpoint `POST /mcp/global` beside the per-project `/mcp`: personal tokens minted, listed
  and revoked on the new **Connect** page (read/write scope, optional project pin, 30-day default /
  365-day max expiry, per-call audit with 90-day TTL); tokens act as their minter, never as admin; 13
  delegated tools; a downloadable skill at `/voc-mcp-skill.md`. See [MCP](docs/mcp.md).
- GitHub Issues plugin (`plugins/github_issues/`): REST ingestor with `since=` + ETag + rate-limit-aware
  paging and an HMAC-verified webhook; version, label, component, error-signature and repro enrichment
  travel as `issue_attributes`; `GET /metrics/github` and a GitHub section on the Dashboard; `/feedback`
  gains `version` and `label` filters. Off by default (`pluginStatus.github_issues: false`).
  See [GitHub Issues](docs/github-issues.md).

### Upgrade notes

- VocApiStack is at about 488 of CloudFormation's 500 resources; new routes should reuse the frugal
  permission pattern in `lib/stacks/global-mcp.ts`.
- MCP clients and the GitHub webhook can only be tested end to end on a deployed stack.

## [2.07.00] - 2026-10-05

Autonomous agents, Memory, company context and the new navigation (`kvf/*`).

### Added

- Autonomous agents: an Agents tab and detail page (triggers on a schedule, on new reviews or on a
  threshold; personas, models, budget, runs), a React Flow workflow editor with palette and diff, and the
  `voc-agent-run` state machine (conductor → nodes Lambda / persona-panel Map, 24 h max) driven by
  `voc-agent-heartbeat`. Agents reuse or create projects, hand off to the category owner (then a fallback
  admin), never merge, move or delete projects, and finished runs feed Memory.
  Infrastructure: `voc-agents` table (RETAIN, PITR, KMS, index `gsi1-by-agents-listing`), `voc-agents-api`
  behind Cognito-protected `/agents`, `/workflows`. See [Autonomous agents](docs/autonomous-agents.md).
- Memory: company and personal memories extracted from idle assistant sessions, project chats and agent
  runs (Claude Haiku on the Bedrock Flex tier, fallback recorded), with hygiene filters, +1 reinforcement,
  conflicts routed to review, 90-day decay, paste imports, and curation by admins or users with the
  memory-reviewer flag. Company memories honour category access. Infrastructure: `voc-memory` table
  (RETAIN, PITR, KMS), `voc-memory-api`, scanner / extract queue / extractor / retention workers, Titan Text
  Embeddings V2. No role can delete a memory. See [Memory](docs/memory.md).
- Company context: vision and objectives (admins edit, everyone reads), personal objectives and KPIs per
  user, and a design system (tokens, guidelines, logo upload, references from Figma, GitHub, screenshots or
  HTML) that the prototypes and agents follow; `voc/design-integrations` secret for Figma/GitHub tokens.
  See [Company context](docs/company-context.md).
- The AI assistant reads and (with approval) writes memory, agents, workflows and company context; new
  page kinds `company`, `memory`, `agents`, `agent`.

### Changed

- Navigation follows the VoC loop: Listen · Understand · Build · Validate · Knowledge · Connect, plus an
  admin-only **Administration** (`/admin`; `/settings` redirects) and a per-user **Account** page.
  Menu keys `memory`, `agents`, `company`, `connect` in `menuStatus`.

### Fixed

- Memory and agents stores queried `gsi1` instead of the deployed index names; memory handlers read
  `MEMORY_QUEUE_URL` while the stack set `MEMORY_EXTRACT_QUEUE_URL`; the state machine spoke a contract no
  Lambda implemented; a finished run never released its lock. All found before deployment and pinned.

### Upgrade notes

- `cdk deploy --all` creates two RETAINed tables. Flex support for Claude Haiku is unverified (watch the
  `FlexFallback` metric).

## [2.06.00] - 2026-10-05

Owner decisions taken by best practice, SSRF hardening, visual and accessibility review (wave 5).

### Changed

- The S3 import bucket is versioned with lifecycle rules (noncurrent versions after 7 days, incomplete
  multipart uploads after 1 day, expired delete markers removed): a delete through the API is
  recoverable for 7 days.
- Printing and PDF export use a hidden same-origin `<iframe srcdoc>` and `print()` on load instead of
  `document.write` into a popup; export opens the browser's print dialog directly.
- The Lambda layer build creates its virtualenv with `mktemp -d` (private, unpredictable) instead of
  `/tmp/buildenv`, in `python-layer-bundling.ts` and `scripts/build-layers.sh`.
- The chart ramp `--chart-1…8` was re-tuned so every pair is at least 11 ΔE2000 apart (5 under protan /
  deutan simulation) at 4.5:1 or more on a card; sentiment keeps its status colours.

### Fixed

- Scraper URL analysis (`POST /scrapers/analyze-url`) is protected against DNS rebinding: the name is
  resolved once, the socket connects only to the vetted public addresses (Host header, TLS SNI and
  certificate checks keep the hostname), the connected peer is re-checked on every redirect hop, and
  proxy environment variables are ignored for this fetch.
- Accessibility (axe 7 → 0 across 16 screens × both themes × 1440/390 px): muted text on selected rows,
  the assistant launcher drawn over dialogs, an undimmed strip under dialogs, the project header at
  390 px, owner/member alignment, a "Next step" prompt shown to viewers.

## [2.05.00] - 2026-10-05

Quality-gate sweep and the open todo items (wave 4).

### Added

- The i18n audit (`frontend/scripts/i18n-check.mjs`) runs in `validate.sh`: an AST extractor resolves
  namespace arrays, per-hook scope and `t: TFunction<'ns'>` props, and reads the namespaces from the
  English locale directory.
- KiroCrew ghost poses for the assistant's empty and thinking states.

### Changed

- Owner and member emails are returned only to callers who can manage the project (list, get, members).
- The S3 import explorer is translated in all 8 locales; the approval card scrolls its actions into view;
  the assistant's Expand button is hidden on phones.
- 29 more ruff codes and 12 ESLint rules enforced; the reprocess job logs error types only.

### Fixed

- `/chat/conversations/<proxy+>` routes never matched a real API Gateway event (Powertools reads
  `<\w+>`): they are `<conversation_id>` now, so assistant sessions save and load on a deployed stack.
  The legacy save validates its id and size.
- The scraper URL analysis re-validates every redirect hop and refuses every non-global address
  (IPv4-mapped IPv6, 100.64/10, 0/8, multicast, …).

### Removed

- The iOS App Store `most_critical` sort option: Apple's feed answers HTTP 500 for `sortby=mostcritical`.
  Saved configurations fall back to `mostrecent`.

## [2.04.00] - 2026-10-04

KiroCrew chart palette, permission follow-ups, Kiro Dark by default (wave 3).

### Changed

- Charts, categories and distributions use a purple → pink → grey ramp derived from KiroCrew's own hues
  (`--chart-1…8`, both themes); status colours stay for status.
- Kiro Dark is the default theme for visitors who have not picked one.
- Voting-session reads and closes are gated on the row's project; jobs record `initiated_by`; every job
  route answers 404 before writing a job row for a missing project; viewers see write controls hidden or
  disabled on Project Detail; `fetchApi` rejects with the server's error message.
- Settings → Users shows one heading; Settings strings are translated; persona headers use lucide icons.

### Removed

- The legacy non-streaming `POST /chat`, `chat_stream_url` in `GET /projects/config`, the unused
  `BRAND_HANDLES` environment variable and 32 dead i18n keys.

## [2.03.00] - 2026-10-04

Keep everything, categories mapped to products and owners, per-user category access.

### Added

- Categories map to products and product owners (`product`, `owners`); setting them up is an onboarding
  step. See [Categories, Products and Access](docs/categories.md).
- Per-user category access: admins choose which categories of reviews each user can see
  (`GET/PUT /users/{username}/category-access`; no row = all categories; admins and a category's owners
  always see it), enforced on every metrics route, feedback detail, chat, form submissions, the assistant's
  search and job context. `GET /feedback/access` returns the caller's scope.
- Category corrections: `PUT /feedback/{id}/category` (new `voc-feedback-edit-api`) and the assistant's
  approval-gated `set_feedback_category` tool update a review in place and record who changed it.
- Reprocess stored feedback after categories change: `POST/GET /settings/categories/reprocess` (admin),
  run by the new `voc-category-reprocess` worker.
- All-time windows: `days` accepts 0–9999 (`0` = all time) everywhere, including the custom range in the
  header, backed by an earliest-data watermark; per-day walks stop on a time budget and say so
  (`is_partial`, `partial_reason: 'time_budget'`, `scanned_through`).

### Changed

- Nothing is ever deleted: feedback no longer expires, `METRIC#` rows get no TTL, and the feedback,
  aggregates and projects tables, the raw bucket and the KMS key are `RemovalPolicy.RETAIN`.
- The Data Explorer is admin-only and cannot delete; `PUT /data-explorer/s3` refuses to overwrite a
  `raw/` object (409).
- `PUT /settings/categories` is admin-only and validated (≤ 50 categories, unique names, field limits).

### Removed

- `DELETE /data-explorer/s3` and `DELETE /data-explorer/feedback`; `/data-explorer/*` uses explicit routes.

### Upgrade notes

- Run `scripts/retention/remove_ttl.py` after deploying (dry run by default, `--apply` to write): it removes
  the legacy `ttl` and writes the earliest-date watermark. Until then, older rows keep expiring.
  See [Data Retention](docs/deployment.md#data-retention-nothing-is-ever-deleted).
- `cdk destroy` leaves the customer-data tables, the raw bucket and the KMS key behind.

## [2.02.00] - 2026-10-04

One page-aware AI assistant, and the Kiro UX/UI review pass.

### Added

- One floating, page-aware AI assistant replaces the `/chat` page assistant and the Project Detail chat
  tab: a bubble on every protected page that expands to a panel or full screen, speaking AG-UI 1.0 over
  `POST /chat/stream`. The page picks the tool packs and the default subject; server tools only read, and
  every write is a client tool the user approves on a card, executed with the user's own token. Bedrock
  prompt caching covers the tools, the system prompt and the conversation prefix.
- Assistant sessions persist per user in `voc-conversations` (`kind: 'assistant'`, ≤ ~350 KB, 413 above).
- Claude Sonnet 5.5 (`global.anthropic.claude-sonnet-5-5`) in the model allowlist; it is the default of the
  `chat` surface, now labelled "AI Assistant" in Settings → AI Models.

### Changed

- The stream Lambda no longer touches the projects table: it reads through the Projects, Metrics,
  FeedbackForm, Settings and Scrapers APIs (`lambda:InvokeFunction` on exactly those five).
- UX/UI pass on the Kiro theme (Playwright + axe, 15 routes × 2 themes × 2 widths): axe 248 → 0, consistent
  page headers and empty/loading/error states, labelled controls, mobile layouts, a NotFound route, the
  time-range picker only on time-scoped pages.

### Upgrade notes

- Deploy the frontend and the stream Lambda together: the `/chat/stream` request format changed.
- The assistant's default model needs Bedrock access to Claude Sonnet 5.5; otherwise pin the `chat` surface.

## [2.01.00] - 2026-10-04

Per-project permissions, and a browser bridge to a local Kiro CLI.

### Added

- Per-project permissions: projects are `public` (every signed-in user views and edits, the previous
  behaviour) or `private` (owner, invited `editor` / `viewer` members and admins only), with membership,
  ownership transfer and a Cognito member picker. New projects default to private; existing unowned
  projects read as public and are managed by admins. The assistant and MCP tokens act as the calling user.
  See [Sharing and permissions](docs/project-workspace.md#sharing-and-permissions).
- `tools/kiro-acp-bridge`: drive a local `kiro-cli` from a browser over ACP.
  See [Kiro ACP bridge](docs/kiro-acp-browser-bridge.md).

## [2.00.00] - 2026-10-04

The Kiro redesign: the VoC frontend rebuilt on KiroCrew's "Kiro" design system, and the quality gates.

### Added

- The KiroCrew "Kiro" theme (Apache-2.0) in dark and light: tokens, typography (Space Grotesk, JetBrains
  Mono, bundled), the Kiro ghost mark, and recipe classes for buttons, inputs, selects, switches, cards,
  badges, pill tabs, dialogs, menus and markdown. A theme toggle in the header and a pre-paint theme script.
  Every tab, modal and component uses the recipes. See [Kiro design system](docs/kiro-design-system.md).
- Quality gates (`npm run validate` = `scripts/validate.sh`, the only CI step): ruff, vulture, tsc, ESLint
  with a shared rule set, knip (default and `--production --strict`), pytest, vitest; dead code enforced at
  zero in all packages; pending rules counted by `scripts/quality-baseline.sh`; mutation reports with
  mutmut and Stryker. See [Contributing](CONTRIBUTING.md#quality-gates).

### Changed

- About 2,900 palette classes and hex colours replaced by tokens; legacy badge, prose and hue-keyed
  variant props replaced by semantic tones; two layering bugs fixed (modals trapped under the sidebar, an
  uncovered strip under the backdrop).

### Removed

- The previous design-system document, `App.css`, unused assets, `tailwind-merge`, about 190 dead
  Python symbols and 39 frontend re-export barrels.

## [0.3.0] - 2026-09-10

### Added

- Persistent managed version series for PRDs, PR/FAQs, and prototypes. A stable allocation id makes retries return the same artifact; version counters and allocation history prevent a deleted version from being silently reused. Legacy managed documents are normalized into the same series, and the Documents tab exposes revision and derivation lineage.
- An expanded prioritization-row lifecycle: reviewers can compose additional project/document combinations and recompose them until the first value-bearing ballot freezes the concrete selection. Admins can atomically delete an eligible non-default row with at most 98 ballots; larger room-vote rows are retained rather than partially deleted. Lineage indicators distinguish coherent and cross-generation selections, and frozen rows can advise when a strictly newer combination exists without blocking scoring.
- Scoped read-only MCP access with explicit `feedback:read`, `metrics:read`, and `projects:read` grants; workspace or project-set reach; optional expiry; credential-filtered `tools/list`; protocol/output-schema conformance; and eleven delegated tools covering feedback, metrics, projects, personas, and jobs. See [Project Workspace](docs/project-workspace.md#mcp-access).

- An expanded prioritization row can enlarge the prototype it is showing to fill the viewport, in
  place, so a pitch session can look at the artifact without leaving the sliders, the team's numbers
  and the room vote behind on the page. Escape, the visible Close control and a click outside all
  return to the row. Offered for every prototype the row renders, including a legacy inline one and a
  JSON spec, neither of which has an address that "Open in new tab" could use.

### Changed

- Aggregate reads now report lower-bound/partial windows instead of presenting capped data as complete, and persona metrics bucket by archetype rather than display name. DynamoDB Stream `REMOVE` and `MODIFY` records reverse or rebucket counters without recreating aggregate rows that have aged out.
- Chat feedback tools search up to 90 days and disclose truncation. Persona prompts and imports use the same stored field vocabulary as their writers, so generated artifacts and chat no longer lose structured persona content.

### Fixed

- A generation that needs more than five minutes of model time now succeeds, instead of failing three
  times over and reporting nothing. The shared Bedrock client waited five minutes for a response and
  then retried twice by itself, so its real budget was fifteen minutes — exactly the ceiling of the
  job functions that build prototypes, documents, personas and research. A long generation therefore
  had no path to success: it was abandoned and restarted twice, each attempt re-paying for a full
  generation, and the function was killed part-way through the third with nothing to show while the
  job still read as running. Those retries also happened below the platform's own retry loop, so the
  logs said "attempt 1 of 5" for the entire fifteen minutes and the run looked like one slow call.
  The client now makes a single attempt and waits fourteen minutes for it, and a read timeout is
  reported and recorded as a failed job rather than retried into the ceiling. Prototype builds are
  where this was measured, because they ask for the largest output, but every Bedrock surface shared
  the same client and the same ceiling.
  Two of the shorter jobs — merging documents at ten minutes, importing a persona at five — are
  bounded by their own limit rather than by that fourteen minutes, so a generation longer than their
  own budget still ends without an explanation attached to it, exactly as it did before. Retrying a
  throttled request is unaffected everywhere: that is worth a second attempt and is still made, with
  backoff, by the platform rather than by the AWS client underneath it.
- A failed prototype build no longer costs up to three quarters of an hour. The job functions are
  invoked asynchronously, where AWS re-runs a failed invocation twice more by default, so one click
  became roughly forty-five minutes of model work — invisible, because each re-run wrote progress to
  the same job row and looked like the first attempt making none. A failure is now reported once, and
  retrying is the reader's decision.
- The product-document extractor, which builds its own Bedrock client, had the same collision at a
  smaller scale: it waited sixty seconds for an image description with retries behind it, against a
  two-minute function, so its final attempt was always cut off. It now waits eighty seconds once,
  which also lets a slow description finish where it previously gave up.
- A CSV upload no longer overwrites an earlier one whose `id` column covered the same numbers.
  A row's identity was the `id` column value as written, and every CSV upload enters the pipeline
  under the single `source_platform` of `manual_import`, from which the processor derives both its
  idempotency key and its DynamoDB key. Row `1` of one file was therefore the same stored record as
  row `1` of every other file, so importing two 400-row exports each numbered `1..400` left 400
  records holding an arbitrary mixture of the two. Nothing reported the loss: both files were
  archived, and each upload answered with its own full row count, because that count is what the
  queue accepted rather than what was ultimately stored. Rows are now identified by a hash of the
  row itself — its `id`, text, rating, date, author, title, url and its own `source` column — so two
  files that reuse a number no longer conflict, while re-uploading an unchanged file still stores
  nothing new. A row with no `id` of its own also counts its position in the file, so a survey
  export whose free-text answers repeat verbatim keeps one record per answer — which does mean that
  reordering a file re-imports the rows in it that carry no `id`, while rows that carry one are
  unaffected.

  Two consequences are worth knowing before you re-import. Identity now follows a row's content, so
  re-uploading a file with a corrected row stores that row a second time instead of replacing the
  first; correct the data at the source and delete the earlier import rather than uploading over it.
  And rows imported before this release carry keys from the old scheme, so an environment that
  already holds a collided import should delete those records before importing the files again —
  importing on top of them leaves both generations in place. The `id` column each row carried is now
  kept on the record as `csv_row_id`, so a record can still be traced back to the row it came from.

- Feedback aggregation is now idempotent under DynamoDB Streams redelivery: the aggregate counter
  updates and a per-stream-event claim commit in one DynamoDB transaction, so replaying an event is
  a no-op instead of moving every counter a second time. `AggregateRecordReplayed` reports those
  skips and `AggregateTransactionConflicted` reports bounded in-process retries on hot rows.
- Shared modal dialogs now honour Escape and keep Tab inside themselves while focus is in a nested
  same-origin `<iframe>`. Keys pressed inside a frame are raised in the frame's own document and
  never reached the dialog, so any modal embedding one (the prototype overlay above) could not be
  dismissed from the keyboard once a reader clicked into its content. A frame the page cannot read
  into — cross-origin, or sandboxed without `allow-same-origin` — still cannot be observed, so
  dialogs embedding one must offer a visible dismiss control. One further exception is known and
  tracked as #386: a frame whose content rewrites itself with `document.open()` keeps the same
  document object while a compliant browser erases the listeners on it, so the dialog believes it is
  still listening there.
- Tab can now reach the controls inside a dialog's nested `<iframe>`. Descending into a frame is the
  browser's default action for a Tab pressed while the frame itself has focus, and the focus trap
  cancelled that action whenever the frame was the dialog's last focusable — which is the prototype
  overlay's shape — so focus bounced between the dialog's own controls and every link inside the
  artifact was unreachable by keyboard. A frame the page cannot read into, or one with nothing
  focusable in it, keeps the old behaviour: there would be nothing inside it to bring focus back out.
  This holds at any depth, so a prototype that embeds a frame of its own — a map, a video, a
  documentation pane — is reachable too, and leaving such a frame continues through the prototype's
  own content rather than jumping out of the artifact to the dialog's controls.
- Tabbing through a large prototype inside a dialog no longer slows down with the size of the
  prototype. Each keypress measured the whole embedded document to decide whether the key was leaving
  it — for a 400-control page, 2800 style resolutions per keystroke, nearly all of it to conclude that
  the key was an ordinary one the dialog should ignore. The question is now answered from the first
  control the key can still reach.
- A dialog whose embedded content replaces a frame of its own no longer accumulates one DOM observer
  per replacement. Each nested document is watched so that keyboard handling follows frames the
  content inserts itself, and a watcher for a document that had been swapped away was held until the
  dialog closed, keeping the discarded document alive with it. Watchers are now dropped as soon as
  their document leaves the frame tree.

### Security

- Cognito tokens are sent only to trusted application origins, so a user-entered external URL cannot receive the session token through a frontend request.
- The browser-assumable Identity Pool role no longer has direct Lambda invoke permission; authenticated application traffic goes through the authorized API routes.
- The three public feedback-form routes have explicit API Gateway throttles: higher read capacity for config/iframe traffic and a tighter submission ceiling for the downstream AI pipeline.
- The CloudFront website bucket now writes server access logs to a dedicated encrypted log bucket.
- Plugin secret isolation now fails closed. Each plugin Lambda reads one shared Secrets Manager
  secret whose keys are namespaced `<plugin_id>_<key>`, and — because every ingestion Lambda shares
  one IAM role — that prefix is the only boundary between one plugin's credentials and another's. A
  prefix matching zero keys previously returned the **complete** shared secret, on the theory that
  such a plugin predated prefixing; the effect was that a typo in a plugin id, the input most likely
  to be wrong, produced the maximally permissive outcome. It now raises, naming the plugin and the
  prefix it expected and nothing else. The hand-maintained plugin-id list the filter needed is gone
  with it: forgetting to add a plugin there reclassified its keys as "shared" and leaked them into
  every other plugin.
- A webhook Lambda is now deployed with the environment variable its code reads for the plugin
  identity (`SOURCE_PLATFORM`, which only the ingestor Lambda carried). Combined with the above,
  a deployed webhook would otherwise have failed on every delivery.
- A Secrets Manager read that fails no longer counts against a plugin's circuit breaker. The
  fail-closed change above turned an unreadable secret into a refusal to start, and a refusal was
  counted as a plugin failure — but a read that failed is indistinguishable from an empty secret
  (the client error is logged and discarded), so a handful of throttles inside the breaker's window
  would disable a healthy plugin's ingestion schedule, which nothing re-enables automatically. An
  unreadable secret is now reported without being counted: the `plugin.failed` audit event still
  fires, and the run record moves to `error` on a *manual* run — a scheduled run has no run record
  to move, so an alarm on the `Refusing to load plugin secrets` log line is the escalation path for
  that case, and the exemption depends on it existing (see `docs/plugin-architecture.md`). Only a
  genuine misconfiguration — a malformed plugin id, a namespace holding no keys, or a secret whose
  body is not a JSON object — can trip the breaker.
- Every route taking a `{source}` path parameter now requires `source` to be a plugin that exists.
  Validating only its *form* left a cross-plugin credential write open, because the colliding value
  is itself well-formed: `source=app_reviews` with key `ios_app_id` stored `app_reviews_ios_app_id`,
  which `app_reviews_ios`'s next run then consumed as its own `app_id`. The synth-time guard on
  colliding plugin ids does not reach this — a colliding *stored key* needs no colliding manifest —
  so the namespace a request may address is now restricted to the manifest-derived ids CDK already
  hands this Lambda. It fails open if that variable is unavailable, so one bad environment variable
  cannot break credential management outright. `source` also reached an ingestor Lambda name and an
  EventBridge rule name unvalidated on the `/sources/{source}/*` routes.
- `GET /sources/status` validates the sources it takes from the query string. It is the only route
  whose source is not a path parameter, so the guard above did not reach it, and both of its
  branches derived a resource from an arbitrary value: `?sources=` named EventBridge rules it
  called `describe_rule` on — reflecting each rule name back, so an arbitrary value could enumerate
  rules and learn the naming convention — and `?run_status=` queried an arbitrary `SOURCE_RUN#`
  partition. The `?run_status=` branch now answers 400 for a source that is not a plugin. The
  `?sources=` branch reports such a source as `{'enabled': false, 'exists': false}` rather than
  raising, because it answers about several sources at once and one unknown name must not fail the
  whole response — and because its own default list contains `manual_import`, a legitimate source
  platform that deliberately has no plugin manifest. That is the same answer as before for every
  request the UI sends, since a schedule rule only ever exists per plugin. The `?sources=` list is
  also de-duplicated and capped now: validation bounds *which* rules may be described but not how
  *many* calls are made, and one valid name repeated 500 times issued 500 `describe_rule` calls while
  overwriting the same response entry each time — the caller chose the AWS call count against a fixed
  result, on an API throttled per account and shared with the rest of the stack. It is the only read
  in this handler that fans out one AWS call per list element.
- `POST`/`DELETE /integrations/{source}/apps`, `POST /sources/{source}/run` and
  `PUT /sources/{source}/enable|disable` now require the caller to be in the `admins` group. Only
  the two credentials routes were gated, so the boundary depended on which key a write happened to
  land under: a caller whose only group was `users` could write `{source}_configs` on the same shared
  Secrets Manager secret, invoke an ingestor (a billed third-party fetch, in a loop), and disable a
  plugin's ingestion schedule — which nothing re-enables automatically. `GET /integrations/{source}/apps`
  stays open deliberately: the Scrapers page lists app configs for every authenticated user, and a
  config holds a public app-store id and a display name rather than a credential. On that page the
  Run, Add, Save and Delete controls and the schedule toggle are now disabled for a non-admin, with
  the reason on hover, rather than issuing a request that 403s — and so is the Enabled toggle on the
  Settings page's source cards, which is the other UI caller of `enable|disable`.
- `Save to Secrets Manager` on the Settings page's source cards is now disabled for a non-admin.
  `PUT /integrations/{source}/credentials` behind it was already admin-gated, so unlike the toggle
  above this was not a regression — the control had always behaved this way, and it was the last
  ungated UI entrance to an admin-gated route. It was also the least visible failure of the set:
  that mutation has an `onSuccess` but no `onError`, so the 403 rendered no message and the button
  merely never became `Saved!` — a non-admin typed a credential, clicked Save, and got no indication
  it had been refused. The credential fields stay editable and `Test` stays available, because
  `POST /integrations/{source}/test` is not gated and a non-admin can already read those fields.
- `POST /scrapers`, `DELETE /scrapers/{scraper_id}` and `POST /scrapers/{scraper_id}/run` now require
  the `admins` group. No route in that handler had a gate, while two of them `put_secret_json` the
  SAME shared API-credentials secret the credentials routes protect — rewriting `webscraper_configs`,
  a key the webscraper ingestor consumes, so an unprivileged write steered which URLs got fetched —
  and the third invoked that ingestor, a billed third-party fetch callable in a loop. Gating only the
  `{source}` routes above would have left the boundary depending on which handler a write arrived
  through rather than on what it changed. The `GET` routes and `POST /scrapers/analyze-url` stay open
  to match the read/write split, and the Run and Delete controls on each scraper card are now disabled
  for a non-admin — as is **Save in the scraper editor**, which is the only UI entrance to
  `POST /scrapers` and was the worst of the three: the editor closed as though the change had been
  stored, because it closes unconditionally and its mutation surfaces no error, so a non-admin's edit
  was discarded silently. `scraper_id` is deliberately not allowlisted the way `{source}` is: it is
  not a plugin id and reaches no secret key or function name, only a `SCRAPER_RUN#` partition and the
  invoke payload, where the webscraper resolves it against its own configured list. `/scrapers/manual/*`
  is a **second** handler and is deliberately not covered: those routes write feedback content into
  the ingestion pipeline and reach neither the shared secret nor any plugin resource, which is the
  basis on which the three above were gated — see `docs/plugin-architecture.md`.
- A plugin's `plugin.failed` audit event is no longer lost when the circuit breaker's own DynamoDB
  lookup fails. The three reporting steps for a construction failure shared one `try`, and
  `record_failure` is not exception-safe on its first line (it resolves its table in a property,
  outside its own `try`), so a failure there skipped the audit event — in exactly the correlated
  case where the same DynamoDB trouble affects both, and on a scheduled run that event is the only
  signal the failure leaves anywhere. Each step is now guarded independently.
- `POST /projects/{project_id}/document` validates `doc_type` against an allowlist of `prd` and
  `prfaq` before creating the job. The field steered the job type, the execution path and the
  generated document's DynamoDB sort key straight from the request body, and each attempt billed a
  model call.

### Upgrade notes

- **Reissue MCP credentials created before domain scopes and reach were introduced.** Missing or malformed scopes now grant nothing rather than falling back to the former broad `read` behavior. A legacy row that has valid scopes but no reach is interpreted as workspace-wide for backward compatibility; reissue it with the intended `workspace` or `project-set` reach.
- **Existing aggregate drift is not repaired automatically.** Transactional INSERT deduplication and reversal logic prevent new classes of drift, but counters already stored remain unchanged. Follow [Rebuilding aggregates for a window](docs/processing-pipeline.md#rebuilding-aggregates-for-a-window) and write absolute values rather than replaying deltas.
- **A plugin must declare at least one key in its manifest's `secrets` block.** Following the
  fail-closed change above, a plugin whose namespace holds no key in the shared secret raises a
  `ConfigurationError` when its Lambda is constructed, rather than silently receiving every other
  plugin's keys. Every plugin shipped in this repo declares at least one key and CDK seeds them all
  at deploy time, so no bundled plugin is affected; a custom plugin declaring none must add a key,
  or override `_load_secrets` to return `{}` — a deliberate opt-out of the boundary. Declining to
  *read* `self.secrets` does not avoid the raise: both base classes call `self._load_secrets()` in
  `__init__`, before any subclass body runs. A test over the manifests now fails in CI
  rather than letting this surface in a deployed Lambda. Any onboarding notes telling a plugin
  author to register their prefix in `_get_known_prefixes()` are obsolete — that function no longer
  exists, and registration was never needed for a correctly prefixed key.
- **A plugin id may no longer be a prefix of another plugin id** (`app_reviews` alongside
  `app_reviews_ios`). Secret keys are matched by string prefix, so the shorter id would receive the
  longer one's credentials. `cdk synth` now refuses such a pair, which is the only point at which
  the whole id set is known. No bundled pair collides.
- **`source` on every `{source}` route must now be a configured plugin id.** A request naming a
  well-formed but non-existent source (`app_reviews`, `webscraper_admin`) is answered 400 instead of
  reading or writing that namespace, invoking `voc-ingestor-<source>` or toggling
  `voc-ingest-<source>-schedule`. Anything addressing a real plugin id is unaffected, which is every
  call the web app makes; a script that relied on an arbitrary namespace must use the owning plugin's
  id. Neither this nor the synth-time id guard is retroactive: a key stored by a pre-upgrade write
  survives in the shared secret and is still read by whichever plugin's namespace it landed in.
  A deployment where an arbitrary `source` was used should delete the stale keys by hand.
- **`GET /sources/status?sources=` accepts at most 50 distinct sources per request** and answers 400
  above that. Counted after de-duplication, so repeating one name is not what trips it, and set well
  above both the five plugin manifests and the route's own three-source default — the web app asks
  for at most one source at a time, so no UI call approaches it. A caller passing the same source
  more than once still receives the identical response; only the redundant `describe_rule` calls are
  gone.
- **Triggering a run, toggling a schedule, and writing or deleting an app config now require the
  `admins` group.** A caller in `users` alone receives 403 on `POST /sources/{source}/run`,
  `PUT /sources/{source}/enable|disable` and `POST`/`DELETE /integrations/{source}/apps`. Listing app
  configs (`GET /integrations/{source}/apps`) is unchanged and still open to any authenticated
  caller. A non-admin who previously used the Scrapers page to run a source or edit an app config now
  sees those controls disabled; a script doing the same needs admin credentials. The same applies to
  the scraper routes: `POST /scrapers`, `DELETE /scrapers/{scraper_id}` and
  `POST /scrapers/{scraper_id}/run` answer 403 outside the `admins` group, while `GET /scrapers`, the
  status and run-history reads and `POST /scrapers/analyze-url` stay open. On the Settings page the
  Enabled toggle is now disabled for a non-admin, where it previously issued a request that failed
  silently — as is `Save to Secrets Manager` on the same card, whose route was already admin-gated
  but whose refusal rendered no message at all — and in the scraper editor so is Save, where the
  modal previously closed as though the edit had been saved. The manual-import routes
  (`/scrapers/manual/*`, a different Lambda) are unaffected and stay open to any authenticated caller.
- **`POST /projects/{project_id}/document` now answers 400 for any `doc_type` other than `prd` or
  `prfaq`.** Matched exactly, with no case folding or trimming, so `PRD` and `" prd"` are refused
  too. Previously accepted values that now fail: `build_prototype`, `product_report` and the empty
  string. The web app is unaffected — it only ever sends the two accepted values — but a script or
  integration calling this route directly may need updating. `build_prototype` and `product_report`
  have their own routes (`POST .../build-prototype`, `POST .../product-report`); use those instead.
- **The same route now answers 400 when the request body is present but is not a JSON object** —
  an array, string, number or boolean, including the falsy ones (`[]`, `false`, `0`, `""`). These
  previously started a default `prd` generation. Unparseable JSON is a 400 too, where it was
  previously a 500. A body that is absent altogether, a literal JSON `null`, or zero-length
  (`Content-Length: 0`), still means "generate a PRD with the defaults" and is unchanged.

## [0.2.0] - 2026-08-19

The first release since the platform moved from a single-stack sample to a workspace covering
research, prototyping and team prioritization. Roughly 120 changes, developed between 2026-06 and
2026-08.

### Added

**Project research workspace**
- Research projects that generate personas, PRDs and PR/FAQs from the feedback corpus, run as
  asynchronous jobs with a Background Jobs panel for long-running progress.
- Document provenance: each generated document records and shows how it was built, and which
  specification a prototype was built from.
- Prototype builds that read product context and research, and can be grounded in the mockups they
  were aimed at.
- An MCP endpoint so external agents can read project data, with a two-card Export / MCP layout.

**Team prioritization**
- A prioritization row now represents a project rather than a single document, with ballots keyed to
  the row and PRDs scorable alongside PR/FAQs.
- One ballot per reviewer, replacing a single shared score map, with rows leading on the team score.
- Room voting: a meeting scores a proposal from their phones through a session QR code.
- Linked feedback forms surface their collected ratings on the matching prioritization row.

**Conversational and AI surfaces**
- Streaming chat over Server-Sent Events, served by a TypeScript Lambda through API Gateway.
- A per-surface AI model picker over a curated Claude allowlist, so chat, documents, prototypes,
  enrichment and utilities can each use a different model.
- Opt-in public web search through Amazon Bedrock AgentCore, with agentic multi-query research
  grounding for chat and research. Deployed by default, and switchable off.
- A `create_project` tool callable from chat, plus aggregate search mode and urgency sorting.

**Internationalization**
- A runtime i18n layer with eight locales and a language switcher, replacing hardcoded English.
- Parity guards in CI-style tests so a missing key in one locale fails a check rather than silently
  rendering a raw key path.

**Data sources and ingestion**
- CSV bulk upload with a 50,000-row cap, batched to SQS, with an upload modal.
- A synthetic data review generator plugin, and a persistent Data Sources card for generators.
- Mobile app review ingestion and a rebuilt scrapers UI.
- Ingestion provenance (`ingestion_method`) persisted on each feedback record.
- Feedback forms can be shown as a scannable QR code for a public submission page.

**Interface**
- A flow-ordered sidebar and a Home onboarding page.
- A route-level error boundary, so one failing page no longer blanks the application.
- A shared modal component that owns dialog semantics and keyboard handling.
- Filtering by review date versus imported date across the application, honoured by chat, research
  and MCP.
- Marking problems as resolved in Problem Analysis.
- Category distribution moved to Signals, the Feedback tab consolidated into Categories, and Data
  Explorer tabs slimmed.

**Operations**
- An opt-in deployment prefix, allowing two independent copies in one AWS account.
- Workshop artifacts made deployable, within a five-CloudFormation-template limit.

### Changed

- Claude Opus 4.8 upgraded to Opus 5; AI budgets are configuration-driven rather than hardcoded.
- Persona generation fans out avatar creation and drops a validation step that discarded work.
- Metric windows are read in a single query instead of one lookup per day.
- The two `us-east-1` AI-enablement stacks were merged into one, keeping the stack count at five.
- DynamoDB GSI names now come from a single source of truth.

### Fixed

- Persona generation no longer silently discards most of the feedback corpus.
- Ingestion pages through complete review sets instead of stopping at the first page, and no longer
  loses feedback when an SQS batch send partially fails.
- Feedback form submission counts are honest, with one partition per form.
- Problem Analysis counts over the whole window rather than its first page, and the urgent count
  reports the true total.
- Prioritization reports partial ballots honestly instead of presenting an incomplete average as
  complete.
- Chat conversation and message identifiers are collision-proof, and streamed replies land in the
  conversation they came from.
- Data Explorer queries an index that exists.
- Recurring crash fixes for sparse or legacy records: scrapers without a base URL, categories without
  identifiers, forms without a theme.
- PDF import is refused rather than producing an invented persona.
- Deployment reliability: eternal ingestor asset hash churn, a mismatched bundled botocore, and
  pre-existing stacks blocked by a create-only Cognito property.
- Repo-wide lint and test debt zeroed, with every surface gated.

### Security

- Chat conversations are partitioned by authenticated user, replacing a shared partition that placed
  every user's history together.
- Cognito authentication is required on feedback-form item routes that were reachable unauthenticated.
- The deprecated Cognito implicit OAuth grant is disabled.
- Avatar and prototype objects require signed URLs.
- Raw Lambda events are no longer logged, with a CI guard against reintroduction.
- MCP access uses constant-time token comparison, enforced scope, a narrowed IAM policy, a working
  throttle, an Origin guard and token expiry.
- Free-text fields on the streaming path are bounded and replayed history is clamped.

### Upgrade notes

- **Chat history written before this release becomes unreachable.** Conversations are now keyed by
  authenticated user subject; there is no migration, and the change is deliberate.
- Deploying over a stack created before the Cognito username change may require
  `-c omitUserPoolUsernameConfiguration=true`. See `docs/deployment.md`.
- Web search deploys by default. Opt out with `-c enableWebSearch=false`.
- Lambda layers must be built for ARM64 before deploying: `./scripts/build-layers.sh`.

### Toolchain

- Frontend tests run on Vitest 4. Vite is deliberately held at 7.x: Vite 8 replaces the bundler with
  Rolldown, which requires `manualChunks` to be a function and rejects the object form this project
  uses. That migration is tracked separately.
- After pulling this release, run `npm ci` in `voc-datalake/frontend` — an existing `node_modules`
  from before it will be stale.

## [0.1.0] - 2026-05-25

Initial release of the sample: a fully serverless platform for ingesting, processing and analyzing
customer feedback on AWS.

### Added

- Plugin-based ingestion, where each data source is self-contained and declares its infrastructure,
  UI configuration and credentials in a `manifest.json` consumed by CDK.
- An event-driven processing pipeline: raw payloads archived to S3, queued through SQS, enriched by a
  processor Lambda using Amazon Bedrock and Amazon Comprehend, and aggregated in near real time off
  DynamoDB Streams.
- Multi-language support with automatic language detection and translation.
- A REST API split across domain-specific Lambdas, behind API Gateway with Cognito authentication.
- A React dashboard with metrics, charts, AI chat and project management, served through CloudFront.
- A web scraper plugin, embeddable feedback forms, and an S3 import plugin.
- Encryption at rest with a customer-managed KMS key, and cdk-nag suppressions recorded where AWS
  services do not support resource-level permissions.

<!-- Version 0.3.0 and later use release tags. Historical 0.1/0.2 links remain
     fixed commit ranges because those releases were not tagged. -->

[Unreleased]: https://github.com/aws-samples/sample-voice-of-customer-datalake/compare/v0.3.0...HEAD
[0.3.0]: https://github.com/aws-samples/sample-voice-of-customer-datalake/releases/tag/v0.3.0
[0.2.0]: https://github.com/aws-samples/sample-voice-of-customer-datalake/compare/0b785a87...a7a976b0
[0.1.0]: https://github.com/aws-samples/sample-voice-of-customer-datalake/commit/0b785a87
