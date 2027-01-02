# AI assistant plan mode

Plan mode lets the AI assistant carry out a request with several steps, for example *"connect Example Air's iOS
and Android apps, import the reviews, tell me what Example Air does wrong, and make an ancillaries project with
personas, a PR/FAQ and a prototype"*. In ordinary chat the assistant only has the tools of the page it is on and
answers one turn at a time. In plan mode it proposes a plan that can use the tools of every page you are allowed
to use. You approve the plan once, and it then runs in the background in the autonomous-agent runtime
([autonomous-agents.md](autonomous-agents.md), state machine `voc-agent-run`). It keeps running when you close
the browser, and it can wait for imports and generation jobs before it continues.

Any signed-in user can approve a plan. Every existing permission check still applies to every step.

## Using plan mode

1. **Ask.** Ask for something with several steps on any page, or say "plan this". The assistant answers one-step
   requests normally.
2. **Planning.** The assistant looks up the facts the plan needs (does the project exist, which App Store id
   belongs to Example Air's iOS app, which categories exist) with read-only tools only. It writes nothing while
   planning.
3. **Plan card.** The assistant shows the plan as a checklist. Each write is a fixed field table built from its
   arguments, with no model prose. A value that comes from an earlier step reads "← output of step 2". The buttons
   are **Approve and run**, **Change** (you say what to change, the assistant proposes a revised plan, and you
   approve that one again) and **Decline**. A plan card that is not approved within 30 minutes expires: the card's
   rule, by design, since approval validates the whole plan again on the server and every write is checked by its
   route when it runs ([autonomous-agents.md](autonomous-agents.md), "Expiry").
4. **Run.** On approval the plan starts. The assistant bubble shows each step as pending, running, waiting, done,
   failed, skipped or needs approval, and notifies you when the plan finishes. The Agents page (`/agents`) lists
   your plans under Runs, or under Automations if you have no Runs tab.
5. **Deviation.** If a step needs a write that is not in the plan, or with arguments that differ from what you
   approved, the step pauses as **needs approval** and the bubble shows an ordinary approval card for it. Approve
   it and the step continues. Decline it, or leave it unanswered for 30 minutes, and the step fails.
6. **A failed step.** A step that fails shows its error and pauses on one retry: **Retry step** runs it again,
   exactly the write the card shows (or, when the step failed before it built one, as the plan has it), and the
   plan goes on; **Don't retry** fails it, and the steps that need it are skipped ("Failure, cancel and delete").
7. **Finish.** The summary lists what ran, what was skipped and why, with links to the project, documents and
   prototype.

You can **cancel** a running plan from the bubble or the Plans list: no new step starts, a running write finishes
and waits stop. You can **delete** a finished plan from the Plans list. Deleting only removes it from your list;
its results stay in your projects. To run a plan again, ask again and approve the new plan.

### What a plan can and cannot do

- **Admin-only work needs an admin approver.** Creating a connector, running a source and the other `scrapers`
  writes are admin-only, as they are in chat. The `settings` and `participants` packs are offered to administrators
  only. In a plan, an administrator is the deployment's `admins` group in every scope, as `POST /agents/plans`
  validates it (a chat's own tools follow a workspace's admin role inside one).
- **Some writes always ask again.** `delete_document`, `forget_memory` and `merge_memories` can appear in a plan,
  but they always show an approval card when they run. The plan card marks them "will ask again".
- **Some writes are never part of a plan** (`CARD_ONLY_WRITE_TOOLS`): `save_brand_settings`, `create_user`,
  `create_users`, `update_user`, `set_user_access`, `import_reviews`, `save_radar_brands`, `run_radar_scan`,
  `create_participant_list`, `add_participants`, `draft_prototype_revision`, `set_prototype_walkthrough`,
  `propose_knowledge_refresh`, `save_categories`, `draft_feedback_form` and (8.00.00) `restore_document_version` and
  `update_prototype_pin`, which act on what a person made (an earlier version, a tester's pin). They stay ordinary
  chat writes with their own card, because their cards re-check what you saw, send several requests, carry rows from the conversation, or
  write to an API the plan runner only reads (Radar, participants). A prototype draft is for the person on the
  prototype's page, who applies it there ([prototype-builder.md](prototype-builder.md), part 2), a walkthrough's steps
  are written against the version the card previews (part 1), a knowledge refresh starts an engineering run, which
  only an administrator's Approve on its own card may do, and on a categories or feedback-form card you edit the
  categories or the form before they are saved ([categories.md](categories.md#proposed-by-the-assistant),
  [feedback-forms.md](feedback-forms.md)).
- **PR/FAQ, PRD and custom document writing follows your way of working with AI.** A plan step that writes a PR/FAQ
  or PRD, or (8.00.00) creates, merges into or edits a custom document, is autonomous AI writing: the Projects API
  refuses it unless you (and the project owner) work AI-driven, and the assistant does not propose such a step for
  anyone else ([ways-of-working.md](ways-of-working.md)).
- **Android package names need web search.** `find_app_store_app` finds iOS apps through Apple's public iTunes
  Search API. Google Play has no public search API, so Android package names come from `web_search`. When web
  search is off for the conversation, or deployed off (`-c enableWebSearch=false`), the tool returns no Android
  candidate and the assistant asks you for the package name (`com.example.air`).
- **Plans start only from the assistant.** The global MCP server has no plan tool, and an MCP token or an agent
  principal gets 403 on every plan route.
- **At most 3 active plans per user.** A fourth approval answers 409.

## Plan format (`voc-plan/1`)

The assistant proposes a plan with the `propose_plan` client tool. Its arguments are the plan:

```json
{
  "schema": "voc-plan/1",
  "goal": "Example Air: import iOS + Android reviews, find problems, ancillaries project with personas, PR/FAQ, prototype",
  "steps": [
    { "id": "s1", "pack": "scrapers", "kind": "write", "title": "Connect the Example Air iOS app",
      "write": { "tool": "create_app_connector",
                 "args": { "source": "app_reviews_ios", "app_id": "1234567890", "app_name": "ExampleAir iOS" } },
      "produces": ["app_config_id"] },
    { "id": "s2", "pack": "scrapers", "kind": "write", "after": ["s1"], "title": "Import the iOS reviews",
      "write": { "tool": "run_source", "args": { "source": "app_reviews_ios" } },
      "produces": ["execution_id"] },
    { "id": "s3", "pack": "scrapers", "kind": "wait", "after": ["s2"], "title": "Wait for the import",
      "wait": { "for": "source_run", "source": "app_reviews_ios", "execution_id": "{{s2.execution_id}}",
                "timeout_minutes": 60 } },
    { "id": "s4", "pack": "insights", "kind": "think", "after": ["s3"], "title": "What Example Air does wrong",
      "think": { "brief": "Summarise the main problems in the Example Air reviews, with counts and quotes." },
      "produces": ["summary"] },
    { "id": "s5", "pack": "core", "kind": "write", "title": "Create the ancillaries project",
      "write": { "tool": "create_project",
                 "args": { "name": "Example Air – Ancillaries", "description": "{{free}}" } },
      "produces": ["project_id"] },
    { "id": "s6", "pack": "project", "kind": "write", "after": ["s4", "s5"], "title": "Generate personas",
      "write": { "tool": "generate_personas", "args": { "project_id": "{{s5.project_id}}", "persona_count": 4,
                 "custom_instructions": "Example Air customers, from the ExampleAir iOS app reviews only",
                 "sources": ["ExampleAir iOS_iOS"] } },
      "produces": ["job_id"] },
    { "id": "s7", "pack": "project", "kind": "wait", "after": ["s6"], "title": "Wait for the personas",
      "wait": { "for": "project_job", "project_id": "{{s5.project_id}}", "job_id": "{{s6.job_id}}" } }
  ]
}
```

Step kinds:

| Kind | Runs | Model? | Notes |
|---|---|---|---|
| `write` | exactly one write tool with its declared arguments | no, unless it has `{{free}}` fields | most steps |
| `wait` | polls a background job until done, failed or timed out (default timeout 60 minutes, at most 1440) | no | `source_run` (`SOURCE_RUN#{source}` rows written by `POST /sources/{source}/run`; `WS#{ws}#SOURCE_RUN#{source}` for a plan approved in a workspace), `scraper_run` (likewise in the plan's workspace), `project_job` (`voc-jobs`: the workspace's `WS#{ws}#PROJECT#{id}` partition when the projects are per workspace, `workspacesNative`, else the deployment's; its job's `document_id` once done, for a document job of the plan: "Outputs"), `agent_run` (`AGENT#{agent_id}` / `RUN#{run_id}` in `voc-agents`: the run a `run_agent` step it runs after started, `run_id` as `{{sN.run_id}}` and `agent_id` exactly that step's; a run waiting for a person's answer stays pending until the timeout, which names the run; a run a person stopped fails the wait; in a workspace, the plan's workspace's run, `lambda/agents/plan_waits.py` `WORKSPACE_KINDS`) |
| `think` | a focused agent with read-only server tools and the step's brief | yes | produces text (summaries, findings) for later `{{free}}` fields; with `choose_from`, a choosing step that picks one of 2-8 approved candidates (below) |

Argument values in a `write`:

- **Literals** (`"1234567890"`, `4`, `"prfaq"`) are approved as shown and must match exactly.
- **References** `{{<step>.<output>}}` are filled only from that earlier step's recorded output (ids, execution
  ids). A reference to a step outside the step's `after` chain is invalid. A reference to a `think` step's output
  may only fill a free-text field, so text a model wrote never becomes an id or a target.
- **`{{free}}`** marks a text field the model writes at run time, such as a project description, a document body
  or a persona note. It is allowed only on the fields listed per tool in `FREE_TEXT_FIELDS`: project content only
  (project description, a document's title, body and change summary, a persona note and persona prose,
  product-context prose, a research question and title, a generated or merged document's title, a prototype's title
  and feedback). Memory, company and design context, agent and workflow instructions and feedback-form copy are
  excluded because they feed later prompts or are published on customer sites. Ids, targets, roles, sources, scopes,
  flags and a job's scoping text ("Scoping a job") are never free.
- Any other string containing `{{` or `}}` is invalid. A `wait` takes literal ids or references, never `{{free}}`.

### Outputs

A step's `produces` names only outputs the step records (`stream/src/assistant/plan/step-outputs.ts`, in
`lambda/shared/plan_contract.json` for `lambda/shared/plan_outputs.py`). Both validators refuse any other name, at
proposal and again at approval (`POST /agents/plans`, 400 at the step and `produces`), so a reference to an output
nothing records cannot reach run time (8.00.00: a plan declared `document_id` on `generate_document` for a later
`build_prototype`, passed both checks and failed at run time with "An earlier step did not record …").

- A **write** records the ids its route's answer carries: `create_project` `project_id`; `create_app_connector`
  `app_config_id` and `source_platform`; `run_source` and `run_scraper` `execution_id`; `create_scraper` and
  `update_scraper` `scraper_id`; `create_document` and `update_document` `document_id`; `add_persona_note` `note_id`;
  the memory writes `memory_id`; the agent writes `agent_id`; `run_agent` and `cancel_agent_run` `run_id`; the
  workflow writes `workflow_id`; every job write (`start_research`, `generate_personas`, `generate_document`,
  `merge_documents`, `build_prototype`) `job_id` only. The other writes record nothing.
- A **wait** records `status`; a `source_run` or `scraper_run` wait also `items_found`; a `project_job` wait also
  `document_id`, the document its job wrote (the job row's `result.document_id`), only when its `job_id` is
  `{{sN.job_id}}` of a `generate_document`, `merge_documents`, `start_research` or `build_prototype` step it runs
  after: the job the plan started as the approver. A literal job id could be anyone's job, so its wait learns only
  that it ended (`lambda/agents/plan_waits.py`).
- A **think** step's outputs are its text, under any name (a choosing step's: below).

So a later step reads a document the plan wrote through its job's wait: a PRD's `document_ids`
`["{{sN.document_id}}"]`, a prototype's `source_prfaq_id` and `source_prd_id`.

Limits, checked when the assistant proposes the plan and again at approval:

| Limit | Value |
|---|---|
| Steps | 20 |
| A step's title | 120 characters (the refusal names the step, the field, the limit and the title's length; the limit is also in `propose_plan`'s step schema and the plan rules) |
| Writes | 12 |
| Waits | 7 (6 before 8.00.00) |
| Think steps | 4 |
| Model calls per plan (planning excluded) | 60 |
| Background jobs a plan may start | 7 (6 before 8.00.00) |
| Steps running in parallel | 3 |
| Run time | 24 h (the state machine timeout) |
| Approved plan not started | expires after 24 h |
| Active plans per user | 3 |

A background job is a write step of `run_source`, `run_scraper`, `run_agent`, `start_research`, `generate_personas`,
`generate_document`, `build_prototype` or `merge_documents` (`plan/schema.ts` `JOB_TOOLS`). The jobs
cap is counted when the plan is proposed, like the others; the conductor still refuses one more start at run time.

The plan must also have a dependency graph without cycles, use only packs the caller may use (every pack except
`settings` and `participants` for non-admins), put each write tool in its step's pack, and give every literal a value its tool's zod
schema accepts.

### One plan for import, analysis and build

A request such as "import Example Air's reviews, find the top issue and make a project with personas, a PR/FAQ and a
prototype for it" is one plan and one approval (the assistant's guidance, `stream/src/assistant/tools/guidance.ts`):

1. a `create_app_connector` step for each app or review page, producing `source_platform`;
2. one `run_source` per kind of source (`app_reviews_ios`, `app_reviews_android`, `web_reviews`), after all its
   connectors, and a `source_run` wait on its `execution_id`. A run imports every configured app or page of its kind,
   and the step's title on the card and the assistant's message say so, per kind ("Import every configured App Store app", "Import every configured Google Play app", "Import every configured review page"). The imports are steps of the approved plan, with no approval of their own;
3. one `insights` choosing step after every wait, its candidates the issues the assistant writes out, its brief telling
   it to read each new source with `list_feedback {source}` (the source's stored name) and to quote what it counts;
4. `create_project`, then `generate_personas` (`custom_instructions` from the pick, `sources` the connectors'
   `{{sN.source_platform}}`), `generate_document` `prfaq` (`feature_idea` from the pick, the same sources),
   `generate_document` `prd` (the same `feature_idea` and sources; since 8.00.00), which reads the PR/FAQ
   (`document_ids` its wait's `{{sN.document_id}}`), and `build_prototype` (`source_prfaq_id` and `source_prd_id`
   those waits' `{{sN.document_id}}`), each followed by its `project_job` wait.

The PR/FAQ is written for the personas the plan makes: a persona job answers with its job id only,
and its wait learns a status, never the persona ids, so no step can name them. `propose_plan` sets `all_personas: true` on
each `generate_document` step that names no personas and runs after the `project_job` wait of a `generate_personas`
step of the same project, when the plan creates that project (`create_project`), before the card, so the step is
approved as it runs (`stream/src/assistant/plan/plan-personas.ts`). Its request turns personas on with none named,
which the job reads as every persona of the project: in a project the plan made, the plan's own. A persona job adds
to an existing project's personas, so a document of a project the plan did not create is left as it is. The
flag is `propose_plan`'s alone: one the model wrote on any other document step is dropped before the card.
`all_personas` is not an exception to the reviews check below: those personas do not exist when the plan is proposed.
A plan with no personas step, or a document not after the personas' wait, is unchanged but for a flag the model
wrote there, which is dropped.

The PRD builds on the PR/FAQ the plan writes (8.00.00; before, every plan's PRD said "This PRD is made without a
PR/FAQ: it was not selected"). `propose_plan` wires each `generate_document` `prd` step that runs after the
`project_job` wait of a `generate_document` `prfaq` step of the same project: that wait produces `document_id`, and
the PRD's `document_ids` gains `{{<wait>.document_id}}` unless it names it already. It is set before the card, like
`all_personas` (`stream/src/assistant/plan/plan-documents.ts`). The PRD's request then reads documents with the
PR/FAQ selected (`selected_document_ids`), as the Project page's wizard sends it, so its methodology block records the
PR/FAQ as read. A PRD whose `document_ids` is full (20), or whose wait already declares 8 outputs, is left as it is.

The caps leave room for three imports and four connectors (the guidance computes both from them): with more apps or
pages, the assistant proposes the four the user ranks first and says the others can follow. Since 8.00.00 the plan
writes the PRD, the methodology's step between the PR/FAQ and the prototype (TENETS.md tenet 2): the jobs and waits
caps rose from 6 to 7 for it, and the writes and steps caps stayed, so a plan takes one connector fewer than before
(five). The shared fixture `valid-one-plan-three-imports.json` is that plan at the jobs, waits, writes and steps caps;
`invalid-eight-jobs.json` (three connectors, the same jobs and a `merge_documents` job) is refused.

When an agent fits, the same request goes to it instead: the imports as above, then `run_agent`
after every import wait and an `agent_run` wait on its run (`timeout_minutes` 240), with no choosing step or jobs of
the plan's own; the run step's title names the agent and what it does. An agent fits when all of these hold, which
the assistant checks with `plan_lookup` (`list_agents`, `get_workflow`, `get_metrics` `sources` over 30 days) before it
proposes:

- the user is an administrator (`run_agent` is theirs);
- its workflow is Reviews → Prototype (the default Autonomous Product's; a manual run starts it while it is
  disabled), which reads the last 30 days of reviews by review date (unless its `aggregate_reviews` step sets
  `days`), picks the recurring problem, may reuse a project that fits, makes personas and research, writes the
  PR/FAQ until the personas agree, writes the PRD from it (8.00.00) and builds and reviews the prototype. Imported reviews older than that window are
  left out, which the assistant says;
- the agent's scope keeps out every other product's reviews: since 8.00.00 every step of its run reads exactly its
  scope (`scope.sources` and its subcategories, never the whole category), so an agent with no `scope.sources` reads
  every source and, when another product's source is in that window, the plan above (scoped by source) is the one
  to use;
- its project will be the user's: its output is public, or the user says it is their agent (a private agent's run
  and project are its owner's);
- inside a workspace, the agent is that workspace's own: since W1 its agents run there, and since 8.00.00 the
  conductor waits on the run in the plan's workspace (`lambda/agents/plan_waits.py`), and `propose_plan` takes the plan
  there as outside one (`stream/src/assistant/plan/agent-route.test.ts`).

The assistant says which path it took and why, and names every condition that fails. The shared fixture
`valid-agent-route-after-imports.json` is that plan.

Personas, a document and research read the reviews the workspace imported in the jobs' window (the plan's 30 days).
When it holds none, their routes answer 400 (a document only when the feedback is its one source: with personas,
documents or research too it is written from those). So the plan imports first when there are none, and never plans
those jobs from the brief alone. Before such a plan, the assistant reads `get_metrics` `sources` over
30 days. With no reviews, the plan puts the connectors, `run_source` and its `source_run` wait before the jobs, or the
assistant asks which app or review page to import. `propose_plan` holds it to that before any card
(`stream/src/assistant/plan/review-rules.ts`):

- a `generate_personas`, `generate_document` or `start_research` step with no import in its `after` chain (a
  `source_run` or `scraper_run` wait), except a document step whose `persona_ids` or `document_ids` is a
  non-empty list (it has
  evidence beside the feedback, which the route re-checks; the plan refuses no more than the route), makes the tool
  read `GET /metrics/sources` over 30 days, in the caller's workspace. That is the dashboard's own read: for an
  unrestricted caller one query of the source counters' partition, for a restricted one a walk of the window's
  feedback in their categories and sources, both bounded, a cut-short count marked partial;
- when that count is whole and holds no review, each such step comes back as an error, and the assistant puts the
  import first;
- a plan with an import first, or with none of those jobs, reads nothing. A failed read or a partial count refuses
  nothing, as the routes still refuse an empty window. The counters trail an import by
  seconds, so a plan proposed just after an import made outside it may be told to import first.

The shared fixture `valid-jobs-without-import.json` is that plan's shape: valid by every validator, and refused by
`propose_plan` only in a workspace with no reviews.

Since 8.00.00 a workspace refuses no plan step for sharing the deployment's data: the participants, the automations
and the plans are each workspace's own on every deployment ([multi-workspace.md](multi-workspace.md)), so a step that
creates an automation or a flow (`create_agent`, `create_workflow`, `duplicate_workflow`), a project's create and an
agent step (a run and its wait, an enable, a run's cancel) go to the card and act in the plan's own workspace. The
server's own refusals still stand behind the card, and the plan step refuses an automation create only from a
workspace the approver may not enter (answered as not found). After a failed `plan_lookup` the assistant quotes the
error, states its assumption (in the shaped step's title too, so the card shows it) and still proposes the plan; a
refusal that names the workspace is not a failed lookup. `plan_catalogue` lists `web_search` only while web search
is on for the conversation (asked for and configured).

### Scoping a job

`generate_personas.custom_instructions`, `generate_document.feature_idea` and `merge_documents.instructions` decide
what a job writes about, so they are always **literals** you approve on the plan card. Neither `{{free}}` nor a
think step's text can fill them. The assistant is told to name the plan's subject in them, for example
`custom_instructions: "Example Air customers, from the ExampleAir iOS app reviews only"`. The one exception, for
`generate_document.feature_idea` and `generate_personas.custom_instructions` only, is a choosing step's pick among
texts you approved on the card.

A **choosing step** is a `think` step with `choose_from`: 2-8 candidates, each an id (`a-z`, `0-9`, `_`, at most 32)
and a `feature_idea` (at most 4000 characters) and/or `custom_instructions` (at most 2000), with no `{{` or `}}`. The
plan card shows every candidate in full. At run time the step reads with its tools, then picks one candidate by its id
through a `choose_candidate` tool whose ids are an enum (`plan-step/choose.ts`). It produces `choice` (the id), the
picked candidate's own texts (at least one) and `reason` (the model's one-line why). `{{sN.feature_idea}}` may fill
only `generate_document.feature_idea`, `{{sN.custom_instructions}}` only `generate_personas.custom_instructions`, each
whole, `reason` only a free-text field, and `choice` nothing; only a choosing step may produce `choice`
(`plan/choice-rules.ts` and its Python mirror). Before the answer is recorded, the conductor checks it against the
definition: the choice must be one of the ids, and each text byte for byte the picked candidate's. A pick outside the
list, edited text or no pick fails the step for good, so the write that would have used it is skipped
(`agents/conductor/plan_execution.py`). What it stores is the definition's own text, so a later step gets exactly what
you approved, and always the choice and (when the model gave one) the reason; the finished step shows the option
picked, its text and the reason, each labelled and shown as written.

The feedback a job reads is pinned with `sources` (optional on `generate_personas`, body `sources`, and on
`generate_document`, body `feedback_sources`; at most 20 ids; omitted means every source you can see). Values are
`source_platform`s:

- An app connector's reviews carry `"<app_name>_iOS"` / `"<app_name>_Android"` (`source_platform_override` in
  `plugins/app_reviews_*/ingestor/handler.py`; `app_name` exactly as given to `create_app_connector`, trimmed and
  NFKC-normalised by `ingest_schemas.py`). The connector `app_name: "ExampleAir iOS"` is
  `sources: ["ExampleAir iOS_iOS"]`.
- A `web_reviews` connector's reviews carry `"web_<site>_<app_name>"`, minted once when the connector is created and
  stored on it as `source_id` (app_name "Example Air" on a www.trustpilot.com page is `web_trustpilot_example_air`;
  [web-reviews.md](web-reviews.md)). To import reviews from the web, the assistant finds review pages with
  `web_search` (through `plan_lookup`), lists each chosen URL as a literal
  `create_app_connector {source: "web_reviews", url, app_name}` write, then adds `run_source web_reviews` and a
  `source_run` wait.
- When the plan creates the connector itself, its `create_app_connector` step can produce `source_platform`: the
  save answers the source its reviews will be stored under (`shared/source_platforms.py`, which each app-review
  plugin's test pins its stored key to). A later job then names it by reference,
  `sources: ["{{s1.source_platform}}"]`, rather than by spelling it out. The save refuses an app-review connector
  whose name could never be stored (a `#`, too long with its suffix, not text, invisible characters only), so the
  reference always resolves.
  After a rename the answer is where reviews go from then on; those already imported keep the old name's source.

Without `sources`, personas and PR/FAQs mix in every other source's feedback. With it, the plan card shows which
reviews the job reads: the source by name, or by reference to the connector step whose reviews it reads. The same
argument works on an ordinary chat card. `merge_documents` has no feedback scope (it merges documents;
`use_feedback` stays false).

## How a write is checked

The runner enforces the approved plan in code, not the model. When a step's write is about to run, the runner:

1. resolves references from the stored outputs of earlier steps (a missing or failed output fails the step);
2. if the step has `{{free}}` fields, asks the step agent for those values only, in one model call, and validates
   them against the tool's schema (length caps, no control characters);
3. builds the final arguments and checks them: same tool, every literal identical, every reference equal to its
   resolved value, every other field one of the step's declared `{{free}}` fields;
4. computes the request fingerprint (sha256 of the canonical JSON of tool and arguments) and records it on the step;
5. sends the write through the same REST route the SPA uses for an approval card, as the approver.

Any mismatch, any extra write the step agent tries, and any always-ask tool pauses the step as `needs_approval`. A
think step has no write tools. Text the agent read (reviews, web pages, documents) can therefore change at most the
content of a declared free-text field, never what is written or where.

**Approving a paused step** binds to what you saw. The step view carries `pending.fingerprint`, the card sends it
back (`POST …/steps/{step_id}/approve {fingerprint}`), and the update is conditional on the stored fingerprint. A
stale card (the step was re-run and paused on a different write) gets 409 "This step changed; review it again" and
the SPA reloads the plan. The runner executes an approved write only when its schema parse leaves the approved
arguments unchanged, and the conductor fails a step whose result reports another fingerprint. A failed step's retry
offer is approved the same way, with its own fingerprint ("Failure, cancel and delete").

Writes keep their REST validations. A precondition that no longer holds (the app connector already exists, you can
no longer edit the project) fails the step with the domain API's reason.

## Identity and permissions

A plan runs as `plan:{plan_id}` acting as the approver (claim `voc:acting_subject`), the same delegation the agent
runtime and MCP tokens use.

- Before each write and each think step, the conductor re-checks the approver in Cognito: the user exists, is
  enabled and is the same person. For an admin-only step it re-checks membership of `admins` and forwards `admins` in
  the claims for that step only. A user who is demoted or disabled mid-run stops the plan at the next step, and a
  directory that cannot answer fails the step (`agents/plan_identity.py`).
- Project writes go through the Projects API, which applies per-project access (`shared/project_access.py`).
- Every write a step makes records it as the plan's: its actor is `{sub, kind: plan, plan_id}`, the approver's `sub`
  beside the plan that made it (`shared/delete_audit.py` `actor_from_event`, from the `voc:principal` claim; kept by
  every stamp that rebuilds an actor, `shared/actor_stamp.py`; since 8.00.00, TENETS.md D4).
- Every read uses the approver's category and source scope (`shared/category_access.py`).
- Think steps get the read-only server tools of their pack plus `core`. They never get web search, the plan tools,
  the user directory (`list_users`, `get_user_access`) or the import history (`list_import_runs`: `voc-plan-step` may
  not invoke the manual import API): `THINK_EXCLUDED_TOOLS` in `plan-step/think.ts`, so `voc-plan-step` has no Users
  API grant. Since 8.00.00 they read Radar (`get_radar`), the participant lists (`list_participant_lists`, only for an
  approver in `admins`, below) and the feedback boards (`search_feature_requests`) as the approver: `voc-plan-step` invokes the Radar and engagement APIs by
  name (`PLAN_STEP_DELEGATES`, `lib/stacks/plan-step-lambda.ts`), read only, since every write to either is an approval
  card in the chat, never a plan step.
- The board search needs what a board route knows its caller by: the app user pool's issuer and a verified email
  (`shared/engagement_identity.py`, [feature-requests.md](feature-requests.md#sign-in-a-separate-user-pool)). The
  step's claims never carry an email, because the step's event stays in the Step Functions execution history for 90
  days. So `voc-plan-step` asks Cognito at the call: `AdminGetUser` on the app user pool (its one Cognito action) for
  the approver's account, which must be enabled, be the same person (its `sub` is the step's) and have a verified
  email. It adds the issuer and that email to the claims of that one engagement call only (`plan-step/board-identity.ts`,
  `withBoardIdentity` in `plan-step/think.ts`), and never logs, stores or returns the email. Otherwise (a disabled
  account, an unverified email, a directory fault) the tool answers the model that the boards are unavailable in this
  step and calls nothing, and the step goes on without them. In a workspace the call names the plan's workspace, so
  the route reads that workspace's boards for a member only. A write step never gets the identity. The global MCP
  server does the same for a token's minter. In `scrapers` and `agents` (its admin-only read, `get_engineering_run`)
  a think step reads as an admin only while the approver still is one: the conductor re-checks `admins` in Cognito
  before the step (a directory it cannot reach stops the step), and the step's other reads of that pack then see what
  an administrator's chat on the page would. `settings` and `participants` (`list_participant_lists`) are admin-only
  packs, in a workspace too: only an approver in `admins` may approve a step of theirs (`validate_plan`), and the
  re-check before the step stops the plan when the approver no longer is one, so a think step reads the participant
  lists only for an admin approver (inside a workspace the route reads them for the workspace's admin only).
- `run_agent` and `cancel_agent_run` are admin-only tools, matching their routes.
- The workspace (docs/multi-workspace.md, "Request flow"): the approval's own `X-Workspace-Id` is kept on the plan
  (`workspace_id` on its META row; none when the request names no workspace). A malformed id, an unknown or deleting
  workspace or an approver who is not a member is the one 404, before anything is written or started. The conductor
  re-checks the approver's membership before every step and every wait, and stops the plan once it no longer holds.
  Each step sends the workspace as the `X-Workspace-Id` header of the domain calls it makes (never as a claim; the
  Agents API's automation calls go without it, `assistant/tools/internal-api.ts` `deploymentScoped`), and each route
  that resolves a workspace judges it as for the approver's own request (`lambda/shared/request_workspace.py`). A plan
  approved with no workspace acts on the deployment's rows.
- Since 8.00.00 a plan is listed, read, cancelled, removed from the list and its paused step decided only in the
  scope it was approved in (`lambda/shared/plans_store.py` `in_scope`): `GET /agents/plans` with `X-Workspace-Id`
  lists the caller's plans approved in that workspace (the caller a member; the one 404 otherwise), without it the
  deployment's. A plan of another workspace, of the deployment seen from a workspace, or of a workspace seen without
  its header, is 404 and nothing changes. Inside a workspace its admin may read and cancel a member's plan; the
  deployment's `admins` group grants nothing there. An `agent_run` wait reads the run in the plan's workspace
  (`lambda/agents/plan_waits.py` `WORKSPACE_KINDS`).

## Failure, cancel and delete

- **A failed step pauses on one retry** instead of ending its branch, while the plan runs. It pauses
  when `voc-plan-step` answers `failed`, its Lambda stops on an error, or the user directory cannot confirm the
  approver before the step runs. The step goes to `needs_approval`, and the view's `pending` is a retry offer:
  `{retry: true, pinned, tool, args, reason, fingerprint}`, `reason` being the error.
  - **Pinned** (`pinned: true`): `args` are the exact write, which a Retry runs as its approved write, held to it by
    the tripwire that fails any other. That is the write the approver already approved, if the step had one, else the
    one `voc-plan-step` built and sent when a fault that may pass stopped it: the API unavailable, a timeout, a
    network error (its failed answer's `tried`: references resolved, free fields written).
  - **As planned** (`pinned: false`): the step failed before it built a write (the model's fill, a Lambda error, the
    directory), or it is a think step. `args` are the plan's own (a think step's brief), and a Retry runs the step as
    the plan has it, writing its free fields again. The card says so.
  - How it is signed: the fingerprint is the sha256 of the canonical offer with its step id, so a write's card never
    approves a retry, nor the other way round.
  - What the person sees: the same card as a paused write, with Retry step / Don't retry, and a notice "A plan step
    failed". The steps after it stay `pending` and independent branches continue.
  - Retry (the approve route with that fingerprint) runs the step again, and the steps after it resume.
  - Don't retry (decline), a second failure, or no answer within 30 minutes fails the step with its error.
  - One retry per step: `retry_offered` stays on the row, and the offer's update requires it absent, so a retry never
    loops. A second record of the same failure leaves the pause as it is and journals nothing.
  - The wait and job limits are unchanged. A paused retry holds its plan open, and its active-plan slot, for up to 30
    minutes.
  - A pinned retry's card warns that a write which reached the API before it failed is written again. A Lambda that
    stopped may have written too (the `Map` retries only throttles), so its offer also says to check. Neither text
    appears where no retry is offered.
  - **Not offered** for a failure a retry would meet again, which `voc-plan-step` marks `final`: a refusal the API
    made (invalid, not permitted, not found, too large, not configured) or the write's precondition made, a tool that
    cannot run as a plan step or needs an administrator, an earlier step's output missing (a retry reads the same
    stored outputs; since 8.00.00 both validators refuse a reference to an output its step never records, so this is
    caught before approval: "Outputs"), a write that cannot be built. Nor for
    what the conductor itself refuses (an unexpected answer, an empty analysis result, the approval tripwires, a
    paused write it could not verify, a cap, a refused approver), for an offer too large to store, for a wait, or in
    a plan that no longer runs: a plan stopped while the offer was written ends it again.
- **The error is reported.** A step's error is the text the person reads on the step, in the journal (`step_failed`,
  `step_retry_offered`: the error, not the step's title) and in the summary. Every path stores it the same way
  (`plans_store.error_text`): redacted (no e-mail, phone, card number or credential-shaped token:
  `shared/memory_policy.py`), trimmed and at most 500 characters. A state-machine error is named, never its Cause.
- An erasure by email declines a step still waiting for its approver on a write that names the erased address
  (8.00.00; docs/source-policies.md, plan mode's approvers): the step fails with the erasure's reason and a
  `step_declined` journal event, as if its approver had declined it. The write itself is never rewritten. A write
  already approved, or a write step about to run, is checked just before it runs (8.00.00,
  `lambda/agents/conductor/plan_erasure.py`): when what it is handed (the step, the approved write, the earlier
  steps' outputs) names an address an erasure by email ran on since the plan was approved, it fails with "Not run:
  the write named a person whose data was erased after the plan was approved." and its dependents are skipped; when
  that cannot be checked, it pauses on its retry.
- A failed or declined step marks every step that depends on it `skipped`. Independent branches continue. The plan
  ends `completed_with_errors` and the summary names each failed and skipped step and why.
- A plan never finishes while a step is still `pending`: a wait or skip that lost a race is retried by the next
  decision instead of ending the plan around an unstarted step.
- Cancel (`POST /agents/plans/{plan_id}/cancel`) starts no new step; a running write finishes; waits stop.
- Delete (`DELETE /agents/plans/{plan_id}`, finished plans only) hides the plan from its approver's list. Nothing is
  deleted: the plan, its steps and its journal are kept with `hidden_at` / `hidden_by`, and the plan still answers by
  id. Since 8.00.00 it moves to its approver's hidden listing (`gsi1pk` `PLANSHIDDEN#{sub}`, which no list reads), so
  an erasure of the approver still finds it. A plan that is still active answers 409; cancel it first.

## Runtime

Plans reuse `voc-agent-run` and its conductor rather than a second orchestrator:

- A plan is stored in `voc-agents` (encrypted with the customer-managed KMS key): `PLAN#{plan_id}` / `META` (the
  approved plan, approver, fingerprint of the approved JSON, status) and `PLAN#{plan_id}` / `STEP#{step_id}` (status,
  outputs, fingerprint of the executed write, error), plus the `EVT#` journal. The active-plan cap is an atomic
  counter (`PLANCAP#{sub}`), taken in the create transaction and given back with the terminal status. A plan approved
  in a workspace is also listed in `WS#{ws}#AGENT_REGISTRY` / `PLAN#{plan_id}`, so that workspace's export and hard
  delete find it. Since 8.00.00 a plan approved in a workspace is keyed in that workspace's layer,
  `WS#{ws}#PLAN#{plan_id}`, and listed on `WS#{ws}#PLANS#{approver_sub}`; one it approved before stays at
  `PLAN#{plan_id}` and still reads, lists, cancels, and goes with the workspace's export, erasure and delete
  (`find_plan`: the workspace's key first, then `PLAN#{plan_id}` only while its `META` names that workspace). Its run
  names the workspace in its execution input, so the conductor reads the plan's rows there. Nothing is stored before
  approval (`shared/plans_store.py`). An approval sent by the e2e suite
  (its `voc-e2e/<run id>` User-Agent token) also stores that run id on `META` (`test_run`, never read from the body,
  never served or exported), so the conductor's lines of the plan and each `voc-plan-step` event and its lines carry
  it, and a log sweep's `filter not ispresent(test_run)` drops them (.kiro/steering/testing.md).
- The conductor's `plan_decide` picks the next ready steps (all `after` steps done), `plan_prepare` re-checks the
  approver, and `plan_record` stores each result. The state machine invokes `voc-plan-step` for `write` and `think`
  steps inside a `Map` (at most 3 at once). The conductor never runs a write itself. The `Map` retries only
  throttles: any other Lambda error might have written, so it is recorded as the step's failure.
- `wait` steps use the state machine's wait/poll loop: every 30 s for the first hour or while a step waits for its
  approver, then every 120 s.
- **`voc-plan-step`** (Processing stack, Node.js, built from `lambda/stream/src/plan-step/handler.ts` so tool
  definitions exist once) loads the step's read-only server tools and builds each write with
  `lambda/stream/src/assistant/plan/write-requests.ts` (`buildWriteRequest`, with `write-preconditions.ts` for the
  reads a write needs first). The SPA's approval-card executors build the same requests, pinned by
  `frontend/src/assistant/plan/writeRequests.lockstep.test.ts`. Its answers carry `model_calls` (counted against the
  per-plan cap) and, for an executed write, its `fingerprint`. When the write was a methodology step (research,
  PR/FAQ, PRD, prototype) the route's `methodology` block (skipped steps, warnings) rides on the answer too;
  `plan_record` stores it, bounded, on the step row and on its `step_finished` journal row, `GET /agents/plans/{id}`
  answers it on the step (`steps[].methodology`), and the plan's progress card lists its gaps under the step
  (TENETS.md tenet 2).
- **The page's context** (8.00.00). The approval sends the window, reply language and date basis the plan card was
  shown with (`POST /agents/plans` `env`: `{days?, response_language?, date_basis?}`, the SPA's time range, UI
  language and date-basis picker, `frontend/src/assistant/approvals/planEnvironment.ts`); the plans store keeps it on
  the plan's `META` (`env`, `lambda/shared/plan_env.py`; a value outside its bound is a 400) and the conductor hands it
  to each step in the plan-step event's `env`, so a plan's persona, research and document jobs read what the person
  saw. A field the approval did not send (a plan approved before 8.00.00 sends none) falls back to the runner's
  default: a 30-day feedback window, the route's default response language and the imported-date basis.

## Tools used by plans

The assistant plans with three `core` tools that ordinary chat also has: `plan_catalogue` lists every tool of every
pack you may use, one line each; `plan_lookup {tool, args}` runs any of those packs' read-only server tools,
validated by the tool's schema and admin rule; `propose_plan` shows the plan card. Ordinary chat still loads only its
page's packs. `propose_plan` and `cancel_plan` (`PLAN_CONTROL_TOOLS`) are never a step of a plan.

These tools are also usable in ordinary chat:

| Tool | Pack | Kind | Calls | Notes |
|---|---|---|---|---|
| `run_source` | `scrapers` | client (admin) | `POST /sources/{source}/run` | returns `execution_id` |
| `set_source_enabled` | `scrapers` | client (admin) | `PUT /sources/{source}/enable` or `/disable` | turns a scheduled plugin's schedule on or off (`app_reviews_ios`, `app_reviews_android`, `github_issues`, `web_reviews`, `webscraper`); enabling also closes a tripped circuit breaker |
| `import_reviews` | `scrapers` | client (admin), card only | `POST /scrapers/manual/json-upload` | reviews the model extracted verbatim from pasted text or an attached file: `{source_name, source_id?, items: [{text, rating?, author?, created_at?, url?, title?}]}`, at most 500 per card (text up to 10,000 characters each, 200,000 in total). The card shows the count, how many rows carry a rating or a date, and the first 10 rows. The SPA derives each row's de-duplication id from its source name, text, author and date, so re-importing stores a review once |
| `create_users` | `settings` | client (admin), card only | `POST /users`, once per person | up to 25 people in one approval; every email is checked first, then they are created in order and the first failure stops the rest (the result names who was created) |
| `get_source_run` | `scrapers` | server (admin) | `SOURCE_RUN#{source}` / `{execution_id}`; in a workspace, a verified member's `WS#{ws}#SOURCE_RUN#{source}` (refused for anyone else, `assistant/tools/read-scope.ts`) | status, items, errors (redacted) |
| `build_prototype` | `project` | client | `POST /projects/{id}/build-prototype` | the route's body names: `project_id`, `title?`, `feedback?`, `base_prototype_id?`, `source_prd_id?`, `source_prfaq_id?`; returns a job id |
| `find_app_store_app` | `scrapers` | server | Apple's iTunes Search API; Google Play via `web_search` | returns candidate ids for `create_app_connector`. Apple's answer is read under a 512 KB cap, with no redirects, keeping only `https://apps.apple.com/` links |
| `get_plan` / `cancel_plan` | `core` | server / client | plan routes below | progress for the bubble |

## API

The plan routes sit under the Agents API's existing `/agents/{proxy+}` resource. Plan ids are `pl_<12 hex>` and
cannot collide with agent ids (`ag_<12 hex>`). Delegated callers (MCP tokens, agent principals) get 403 on every
plan route, and another user's plan answers 404 (admins excepted, as the table says).

| Method | Path | Who | Description |
|---|---|---|---|
| POST | `/agents/plans` | any signed-in user | Validate and approve `{plan, conversation_id?, env?}` (`env`, 8.00.00: the page context its steps run in, see Runtime); 202 `{plan_id, status}`. 400 lists `errors` with step and field; 404 when `X-Workspace-Id` names a workspace the approver is not an active member of; 409 at 3 active plans |
| GET | `/agents/plans` | any signed-in user | The caller's newest plans (summaries), `?limit=` (1-50, default 20) |
| GET | `/agents/plans/{plan_id}` | the approver, admins | Plan, step statuses, outputs (ids only), pending approval |
| POST | `/agents/plans/{plan_id}/cancel` | the approver, admins | Cancel (409 once the plan has finished) |
| DELETE | `/agents/plans/{plan_id}` | the approver, admins | Remove a finished plan from the list (kept; 409 while active) |
| POST | `/agents/plans/{plan_id}/steps/{step_id}/approve` / `decline` | the approver | Resolve a `needs_approval` step (409 unless the step needs approval) |

The rest of the Agents API stays admin-only for writes. `lambda/api/test/test_route_admin_gates.py` classifies the
plan routes as open with an owner check (the approver's own plan).

## Models

Planning runs in the ordinary chat run, on the `chat` surface's model. Step agents (free-text fields and think
steps) use the `agent_worker` surface. Both default to Claude Sonnet 5.5 and can be changed in Administration → AI
models (`/admin/ai`).

## Contract files

The stream Lambda's TypeScript is the source of the plan contract; the SPA and the Python runtime are pinned to it by
tests.

| File | What it is |
|---|---|
| `voc-datalake/lambda/stream/src/assistant/plan/schema.ts` | `voc-plan/1`: zod shape (`planSchema`), `PLAN_LIMITS`, `PLAN_FIELD_LIMITS`, id and reference patterns, `PLAN_STEP_STATUSES`, `PLAN_STATUSES`, `NEVER_PREAPPROVABLE_TOOLS`, `CARD_ONLY_WRITE_TOOLS`, `FREE_TEXT_FIELDS`, `planWriteTools(pack)` |
| `…/plan/validate.ts` | `validatePlan(plan, {isAdmin, packsAllowed, argsSchemaFor?})` → `{ok: true, plan}` or `{ok: false, errors: [{step?, field?, message}]}` |
| `…/plan/canonical.ts`, `…/plan/fingerprint.ts` | canonical JSON and `canonicalWriteFingerprint(tool, args)` (sha256 hex) |
| `…/plan/catalogue-args.ts` | `catalogueArgsSchemaFor(catalogue)`: the tools' own zod schemas for the literal check |
| `…/plan/contract-json.ts` + `lambda/stream/scripts/write-plan-contract.mjs` | generate `lambda/shared/plan_contract.json` |
| `voc-datalake/lambda/stream/src/assistant/contract.ts` | `PLAN_TOOL_NAMES` (empty: every plan tool is built), `INTERRUPT_REASON_PLAN_APPROVAL` (`plan_approval`), `PLAN_INTERRUPT_ID_PREFIX` (`plan:`), `CUSTOM_EVENTS.plan` (`assistant.plan`) |
| `voc-datalake/frontend/src/assistant/plan/planFixtures.test.ts` | the SPA imports the stream's `plan/schema.ts` and `plan/validate.ts` through `@stream`; this spec runs the shared fixtures through `validatePlan` with the SPA's own tool argument schemas |
| `voc-datalake/lambda/shared/plan_schema.py`, `plan_canonical.py` | Python: `validate_plan(plan, *, is_admin, packs_allowed)` → `(plan, [])` or `(None, errors)`, `canonical_write_fingerprint`, tables read from `plan_contract.json` |
| `voc-datalake/lambda/shared/test/fixtures/plans/*.json`, `plan-fingerprints.json` | the fixtures all three validators must agree on |

**Literal check.** Placeholders are replaced by the dummy `"x"`, the arguments are parsed with the tool's own schema,
and only issues at or under a placeholder are ignored (those values are checked at run time). The Python validator
skips this check, by design (8.00.00): it holds the plan's structure, packs, admin rights, placeholders and the
fields' limits (`plan_contract.json`), and each tool's own argument schema is the TypeScript catalogue's, which the
stream and the SPA check before the card; the REST route of every write then validates its arguments when it runs, as
the approver, so a literal the Python side did not parse is refused there and changes nothing. Porting every tool's
zod schema to Python would be a second copy to keep in step for no check the route does not already make.
