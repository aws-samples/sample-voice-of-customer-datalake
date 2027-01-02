# Memory: company and personal

The platform remembers what it learns from assistant chats (a project page's included), agent runs and pages a curator imports,
and recalls it in the AI surfaces listed under [Who recalls what](#who-recalls-what). A memory is one short
statement, such as "Our customers compare prices before checkout" or "I like short answers". There are two scopes:

| Scope | Who sees it | Who can change it |
|---|---|---|
| **Company** | every signed-in user, except that a user restricted to some categories never sees a memory about, or naming, a category outside their access ([Category access](#category-access)) | curators: admins and users with the **memory reviewer** flag; inside a workspace, its admins only, and its viewers read only ([multi-workspace](multi-workspace.md)). Anyone else's company add is stored as `proposed` |
| **Personal** | its owner only (admins never see its content) | its owner |

The extractor files generic knowledge about the product, customers or projects as **company** and anything
specific to one user as **personal**. "I like you to reply in short" is personal; "Our customers demonstrated
they compare prices before checkout" is company.

**The autonomous engineering agents' part** (`lambda/engineering/agent_memory/`: the learning loop, a flow's learning
steps and the cross-run pass draft lessons, a flow's memory write of scope `repo` saves what a run learned of its
repository (approved at once, 8.00.00), a run's board and a flow's memory steps recall the approved ones; an
administrator curates them on Agents → Skills, a connection's **Agent memory**, since 8.00.00) has three more scopes, a repository connection's, an agent role's within a connection, and a person's, and
follows this layer's rules: the same statement hygiene (`shared.memory_policy.clean_statement`), the same 0.8
confidence for an automated write, proposed until approved, forget = archived and restorable, nothing deleted
but a person's own memories on their erasure (with its legal basis, a tombstone and an `AUDIT#delete` row; their
id is de-identified where other scopes name them), and a prompt gets memories only as a fenced DATA block. It is stored in the `voc-engineering` table rather than in
`voc-memory`, because this layer's company memories reach every shared generator and have no connection in their
keys, edit in place, and are curated by memory reviewers, where a repository's lessons must stay inside their
connection, each edit is a new version, and a connection's administrators approve them. See
[autonomous-engineering.md, "Agent memory"](autonomous-engineering.md#getting-better-skills-the-coach-the-learning-loop-memory).

## Using the Memory page

Open **Memory** in the sidebar (`/memory`). It has these tabs, each a path (`/memory/company`, `/memory/personal`,
`/memory/review`, `/memory/imports`):

| Tab | Who | What |
|---|---|---|
| Company | everyone | shared memories. Anyone can **+1** a memory (one supporter per person). Curators also edit, forget, restore and merge |
| Personal | everyone | your own memories. **Still true** refreshes one against the 90-day decay without counting you as a supporter |
| Needs review | curators | proposed company memories and conflicts side by side, with supporter counts and a suggested resolution: keep this one, keep both, merge into one, or keep the existing one |
| Imports | curators | **Import a page**: paste a document or web page (up to 200,000 characters, optional source link); what it teaches is published under the usual confidence rules |

**Add memory** stores a statement for the whole company or for you, with a retention: **Fades when unused**,
**Long-term** or **Until a date**. A
non-curator's company memory goes to review first. Before saving, the dialog shows which personal details will be
hidden for privacy. Whoever can change a memory edits its statement inline (pencil, then Save or Cancel;
`PUT /memory/{id}`). **Forget** archives a memory and stops automation from learning it again; **Restore** brings it
back. **Merge selected** replaces several memories with one statement; the originals are archived and their
supporters carry over.

**Names, not ids.** A statement names categories, subcategories and sources the way the dashboard does, never by
their ids. The extractor's prompt lists the configured categories as `Label (id: …)` lines (`shared/memory_categories.py`).
A memory's `categories` stay **ids**, because category access is checked against them: the model's answer is
mapped back to ids, whether it gave an id or a label, and anything else is dropped. Without a category config,
the names the model saw in the text are kept.

## Category tags

A memory's `categories` are the configured category ids it is ABOUT; category access is checked against them
(see "Category access" below). They are set on every write (`shared/memory_categories.py`), always from the
same closed list — the configured categories, given to the model as `Label (id: …; subcategories: …)` lines:

- **Extracted** memories (sessions, project chats, agent runs, imports): the extraction call answers
  `categories` per memory. An id, a label or a subcategory label maps to its category id; anything else is dropped.
- **Added by hand** (`POST /memory`), **edited** (`PUT /memory/{id}` or a review "replace" with a new
  statement) and **merged** (`POST /memory/merge`, review "merge"): one extra model call on the `memory`
  surface (`classify_statement`) tags the statement. A person's own `categories` are kept when configured.
  An edit only adds tags; it never removes one. A merge keeps every side's tags.
- **Every path** also adds each configured category the statement names (`shared/scope_names.py`). A write
  that lands on an existing memory (a duplicate +1) adds its tags to that memory.
- A memory about the company in general (strategy, working style, customers as a whole) gets no tags.
- A model failure never blocks a write: the name match is used alone. Without a category config, tags are kept as given.

**Backfill** (memories written by releases before 5.19.00 have no tags): `voc-datalake/scripts/memory/backfill_categories.py`
scans every memory without tags (company and personal, every status) and classifies it with the same
function. Its default is a dry run: it prints id, scope/status, the first 80 characters and the proposed
tags, then a summary (scanned, would be tagged, left untagged, model failures). `--apply` writes ONLY
`categories`, with a condition that the memory still exists and still has no tags. It never overwrites a
tag and touches nothing else. It is idempotent and resumable: a re-run revisits only what is still untagged.
Each memory costs one Haiku call. The model answers can differ a little between runs.

```bash
cd voc-datalake
.venv/bin/python scripts/memory/backfill_categories.py --region <region>            # dry run
.venv/bin/python scripts/memory/backfill_categories.py --region <region> --apply    # write
# table names: --memory-table / --aggregates-table, else $MEMORY_TABLE / $AGGREGATES_TABLE,
# else the outputs of --stack (default VocCoreStack: MemoryTableName, AggregatesTableName)
```

It needs read access to both tables and Bedrock `InvokeModel` (plus `UpdateItem` on `voc-memory` with
`--apply`). The model is the one the admin picked for the `memory` surface.

## Category access

A user restricted to some categories ([categories.md](categories.md#category-access-who-sees-which-reviews))
never receives another category's name through memory — not in `GET /memory` (company and personal), `POST
/memory/retrieve` (the assistant's recall, `search_memory`, `/mcp/global` as the minter, plan steps as the
approver, agent steps as the agent's owner), `GET /memory/conflict-check`, `GET /memory/review` (a restricted
memory reviewer curates only what they can read; the brief's review count follows) or prompt grounding. Two
checks, in order (`shared/memory_store.visible_to`, `shared/scope_names.py`):

1. **Provenance.** A memory tagged with categories is shown only when the reader can see every one of them.
   The tags are set on every write (see "Category tags" above).
2. **Names (fallback, for untagged and older memories).** A statement that names a category outside the
   reader's access is withheld: its id and display label, and its subcategories' ids and labels, matched
   case-insensitively on word boundaries, with any separators between words (`software_firmware`,
   "Software & Firmware" and "software/firmware" are one name). Not matched: `other`, a name a visible
   category also uses, names under 3 letters. A one-word name ("Pricing") matches that word anywhere — the
   rule errs towards hiding.

The same rule applies to the company context (vision paragraphs and company objectives) for restricted
readers. Admins and unrestricted users see everything. If the categories configuration cannot be
read, `GET /memory` answers 500 and prompt grounding includes no memory or company context for a restricted
reader (fail closed).

## Lifecycle

```
assistant session idle 30 min ─┐
agent run (the conductor) ─────┼─▶ SQS voc-memory-extract (+DLQ) ─▶ memory-extractor ─▶ voc-memory
POST /memory/imports ──────────┘        (Haiku 5.5, Titan Embed V2)
EventBridge every 15 min ─▶ memory-scanner (finds idle sessions past their cursor, last 7 days)
EventBridge daily 03:15 UTC ─▶ memory-retention (decay / dated → archived; long_term never)
```

Write rules (following KiroCrew): an automated write needs confidence ≥ 0.8 (else dropped, or `proposed` when
company-relevant); user-explicit beats automated; an automated statement that contradicts an active
user-explicit or confirmed memory becomes a `conflict` (both kept and linked); a forgotten (tombstoned) memory is
never re-created by automation — a match goes to review; cosine ≥ 0.86 within a scope is a duplicate (+1
supporter, once per person). Every write is screened for prompt injection, and memories reach prompts only as
`<memory>` DATA blocks, never as system prompt. Profanity, judgments about people and personal data are stripped.

**Nothing is hard-deleted by the memory layer.** Forget = tombstone + archive (restorable); retention archives; no
memory worker or API role holds `dynamodb:DeleteItem` on `voc-memory` (pinned by
`lib/stacks/memory-agents-stack.test.ts`). Two deleters outside it: a workspace's hard delete removes that workspace's
memory, and (8.00.00) an **erasure by email** deletes the erased person's own personal memories
(`lambda/jobs/retention/person_own_data.py`, [source-policies.md](source-policies.md#what-erasure-does-not-reach)):
the person is the account whose email is verified and equals the address (case aside; never a partial or an
unverified match), their partition `MEM#user#{sub}` in the deployment and `WS#{ws}#MEM#user#{sub}` in every
workspace (the deployment's erasure) or in that workspace only (a workspace's own erasure), every row a tombstone
first (`AUDIT#tombstone#memory`, the job's legal basis, never the sub), counted `person_memories_erased`. Their
conversations go the same way (`person_conversations_erased`). A memory's audit events hold no content and stay;
the company memory is the workspace's, never one person's, and stays.

**Erasure of a review a memory was learned from** (8.00.00, W7b; [source-policies.md](source-policies.md)). Every
memory the extractor writes or reinforces is indexed by the reviews the text it read cites (a session's messages and
tool results, an agent run's journal: `lambda/shared/review_citations.py`, voc-aggregates `MEMCITE` /
`WS#{ws}#MEMCITE`), and so is a merged memory, by its memories'; it carries `citations_indexed` and the ids it is
indexed by, `cited_feedback_ids`. The memories written before 8.00.00 are indexed by voc-retention's walk from their
`sources` (`lambda/jobs/retention/memory_sources.py`). When an erasure deletes such a review, each memory found by
Query of the index is kept: its statement loses the review's quotes and `[fb:<id>]` citations (then `search_text`
follows and its embedding, made from the old words, is removed; since 8.00.00 its re-embedding is queued on the
memory-extract queue, and the extractor embeds the new statement, so it is retrieved again: `lambda/shared/memory_reembed.py`;
a queue that fails is logged and counted, `MemoryReembedNotQueued`, and that memory is not retrieved until it is
edited) and it is marked `erased_evidence`
either way, counted `memories_redacted` on the job. A memory written after the erasure from a session that still held
the review meets the erasure's mark and is taken out as it is written. Nobody else's memory is deleted. A memory
someone typed or imported is their own words and is not indexed by review.

Retrieval: `cosine × (1 + ln(1+supporters)) × exp(-0.01 × days since reinforced/used) × 1.2 if aligned with a
company objective`, top 8 (company + the caller's personal), updating `last_used_at`.

## Storage — `voc-memory` (Core stack, on-demand, KMS, PITR, kept on stack deletion unless `-c protectData=false`)

| pk | sk | Row |
|---|---|---|
| `MEM#company` \| `MEM#user#{sub}` | `MEM#{memory_id}` | memory item (`gsi1pk=MEMSTATUS#{scope}#{status}`, `gsi1sk={rank_key}`) |
| `MEMEVT#{memory_id}` | `{iso}#{n}` | audit event |
| `MEMCURSOR` | `SESSION#{session_id}` | extraction cursor `{owner_sub, extracted_count, updated_at}` |
| `MEMIMPORT` | `{import_id}` | page import record (original text in the raw bucket under `memory-imports/`) |

A workspace's memories are the same rows inside its partitions: `WS#{ws}#MEM#company`, `WS#{ws}#MEM#user#{sub}`
(`gsi1pk=WS#{ws}#MEMSTATUS#{scope}#{status}`), `WS#{ws}#MEMEVT#{memory_id}`, `WS#{ws}#MEMCURSOR` and
`WS#{ws}#MEMIMPORT` (`lambda/shared/memory_store.py`; [multi-workspace](multi-workspace.md)); a workspace's imported
page is under `ws/{ws}/memory-imports/` in the raw bucket.

**Extraction inside a workspace.** The scanner also finds the sessions of a workspace's conversations
(`WS#{ws}#USER#{sub}`, one index for both) and queues each with its workspace (`workspace_id`, from the
conversation's key) and its cursor in `WS#{ws}#MEMCURSOR`, only while that workspace is active (one strongly
consistent read per workspace a run sees; one whose read fails waits for the next run, logged and counted as
`MemoryScanWorkspacesSkipped`, and never stops the deployment's scan); a key that starts `WS#` but names no workspace is never mined. The extractor reads the workspace a message names (a message naming something that is not a workspace id is
dropped and counted, `MemoryMessagesRefused`, never processed as the deployment's), reads the conversation only in
that workspace and writes what it learns there. Nothing is written in a workspace that is no longer active (being
deleted: `lambda/shared/workspace.py` `is_active`, read strongly consistent), not even a cursor, and an import's
chunks stop there. It learns from a session only while its owner still writes there (an editor or an admin,
`stored_role`): a removed member's and a viewer's (who adds no memories there through the API either) sessions give
nothing, and their cursor is advanced so they are not queued again. A page imported inside a workspace is kept,
queued and extracted there, each chunk's message naming the workspace. A finished agent run in a workspace is
queued naming it (the run's bound scope, `lambda/agents/run_memory.py`) and its lessons are written in that
workspace's company memory (`WS#{ws}#MEM#company`), never the deployment's, while the workspace is active; a project
chat that names a workspace is learned there only while its owner still writes there, as a session. Inside a workspace the extractor tags
memories with that workspace's own categories (`categories_config(workspace=…)` in the extractor), as the API does
there; outside one, with the deployment's. While the workspace migration's freeze is set, or once the deployment has
moved, the scanner and the retention sweep leave the deployment's memories and still handle every workspace's
([Quiescence](multi-workspace.md#quiescence)).

Index: `gsi1-by-memory-status` (`gsi1pk`/`gsi1sk`). Embeddings are Titan Text Embeddings V2 (1024 floats,
compressed binary); the model is fixed (`EMBEDDING_MODEL_ID` in `lib/utils/model-allowlist.ts`), not a picker
choice, because vectors from two models are not comparable. No vector database: brute-force cosine per scope.

## API — `voc-memory-api` (`memory_handler.py`, all routes Cognito)

Every route acts in the workspace a request names (`X-Workspace-Id`, resolved first) on that workspace's memories,
and on the deployment's without one ([multi-workspace](multi-workspace.md)).

`GET /memory?scope=&status=&kind=&q=&cursor=`, `POST /memory`, `POST /memory/{id}/confirm`, `PUT /memory/{id}`,
`POST /memory/{id}/forget`, `POST /memory/{id}/restore`, `POST /memory/merge`, `GET /memory/review`,
`POST /memory/review/{id}/resolve`, `POST /memory/imports` (≤ 200k chars → 202), `GET /memory/imports/{id}`,
and two internal routes: `POST /memory/retrieve` (called by the assistant stream Lambda,
`/mcp/global`, the agent nodes Lambda `voc-agent-nodes` — not the conductor — and, since 8.00.00, the engineering
runtime for a flow's memory step) and `GET /memory/conflict-check`. `POST /memory` also takes one delegated caller
since 8.00.00, the engineering runtime's run principal (below).

## Who writes what

| Writer | Scope | How | Lands as |
|---|---|---|---|
| A person (the Memory page, the assistant's approved `remember` card) | company or their own personal | `POST /memory` as themselves | personal: `active`; company: `active` for a curator, else `proposed` |
| The extractor (idle assistant sessions, project chats, page imports) | company, and the session owner's personal | `voc-memory-extract` queue | the write rules below (`active` at 0.8+, else `proposed` or dropped) |
| An autonomous agent's run (`voc-agent-run`, its conductor) | company only, never anyone's personal memory | its journal queued as an `agent_run` source | the same write rules |
| An engineering flow's memory write of scope `person` (`voc-engineering-runtime`, 8.00.00, the owner's decision of 2026-12-26) | the personal memory of the person who started the run, and no one else's (in the run's workspace for a workspace's run) | `POST /memory` as `agent:engineering-run-<run>` acting for that person (`shared/memory_run_notes.py`): a short note of what the run did (the run, its repository, its goal, how far its flow got, its pull request's link; never repository content or customer text), kind `agents`, source `agent`; one note a run and step | `active` for a person working AI-driven, else `proposed`, waiting in their **Needs review** to keep or forget (`shared/ai_writing.py` `autonomous_write_is_live`, [ways-of-working.md](ways-of-working.md#enforcement-server-side)); an unreadable way of working is `proposed` too |

Every other delegated caller (an MCP token, any other `agent:` principal) writes nothing here: `POST /memory` answers
it 403. The engineering agents' own memory (repositories, roles, people's pull request preferences) is not here but in
`voc-engineering` ([autonomous-engineering.md](autonomous-engineering.md#getting-better-skills-the-coach-the-learning-loop-memory));
a flow's memory write of scope `repo` saves there.

## Who recalls what

Two policies, one helper each side (`lambda/shared/grounding.py`; the generators use it through
`lambda/shared/job_knowledge.py`):

- **SHARED** — outputs other people read. Company context (vision + company objectives, never anyone's own) and
  **company** memories only, limited to the job starter's category scope (tags and names, see "Category access"). Personal memories and "My objectives &
  KPIs" never reach these.
- **PRIVATE** — what one person reads. Adds that person's own objectives and their **personal** memories.

| Surface | Policy | Memory | Company context | How |
|---|---|---|---|---|
| Research (Step Functions) | SHARED | company | yes | `voc-research-step` reads voc-memory directly (query = the research question); the text rides the scratch claim-check `scratch/research_jobs/<job_id>/grounding.txt`, only `grounding_included` rides the state |
| PR/FAQ, PRD, prototypes (document generator) | SHARED | company | yes (+ design system for prototypes only) | direct read (query = feature idea / title) |
| Persona generation | SHARED | company, kinds `product` and `customer` only | yes | direct read, on the analysis step only |
| Agent steps (`voc-agent-nodes`) | SHARED (agent principal) | company | yes | `POST /memory/retrieve` as the `agent:` principal (company scope only) |
| Engineering flows' memory steps (`voc-engineering-runtime`, 8.00.00) | SHARED (agent principal) | company (+ the engineering agents' own memory, `lambda/engineering/agent_memory/`) | no | `POST /memory/retrieve` as `agent:engineering-run-<run>`, acting for the person who started the run, query = the run's goal; inside a workspace that workspace's company memory only ([autonomous-engineering.md](autonomous-engineering.md#the-flow-a-run-follows)) |
| Assistant (`/chat/stream`) | PRIVATE | company + the caller's personal | yes, + the caller's own objectives (auto-injected as one block of ≤ 2,000 characters, `runtime/company-brief.ts`) | `POST /memory/retrieve` as the caller |
| MCP (`/mcp/global`) | PRIVATE | company + the minter's personal | via tools | `memory_search` |

**No memory at all:** the persona panel (agent `persona_review`) and persona chat — they role-play customers, and
internal facts would turn a customer critique into an insider's; feedback enrichment (processor, category
reprocess) — cost per item, and a loop where memories would re-colour how new feedback is categorised; the memory
extractor — it would loop on its own output.

The generators read voc-memory directly (Query + GetItem, UpdateItem for `last_used_at`, KMS decrypt, Titan V2
`InvokeModel`; `lib/utils/memory-recall-grant.ts`, env `MEMORY_TABLE`) rather than through the memory Lambda: a
delegated call without a human subject resolves to the NOTHING scope and would recall nothing.

Every SHARED generator records what reached the prompt in the document's `derivation` (`memory_ids` — company ids
only —, `web_search_count`, `company_context_included`; omitted when empty), shown in the Documents tab as
"Built from: … company memories · … web searches · Company context". Feedback stays the evidence: the system
prompt says memory and company context are background, and a disagreement with the feedback is stated, never
silently resolved.

### Web search defaults

| Surface | Default |
|---|---|
| Research | ON (wizard box pre-ticked; `POST /projects/{id}/research` treats an omitted `use_web_search` as true; an explicit `false` turns it off). Skipped, and not disclosed, when the gateway is not deployed |
| PR/FAQ, PRD | OFF — they reuse the research findings already in the project |
| Personas | always OFF |
| Agent steps `deep_research`, `custom_llm` | ON, per-step switch in the workflow editor (`params.use_web_search: false`), at most **10 searches per run** across all steps (`MAX_WEB_QUERIES_PER_RUN`, counted on the RUN row as `web_queries`) |

**Privacy guard:** web queries are planned from the question and the feedback statistics only — never from memory
or company context text, so internal facts (codenames, targets) never become web queries.

## Infrastructure and IAM

| Lambda | Stack | Trigger | Grants (exact) |
|---|---|---|---|
| `voc-memory-api` | Api | API Gateway `/memory`, `/memory/{proxy+}` | memory Get/Put/Update/Query; the stack's workspace-resolution managed policy and Cognito `AdminListGroupsForUser`/`AdminGetUser` (a workspace's members, a platform admin's live-checked entry); aggregates Get, PutItem of the review-citation index (`MEMCITE`, a workspace's `WS#{ws}#MEMCITE`) and the write audit (`AUDIT#write#*`) only, BatchGet of the citation index only; raw `memory-imports/*` read+put and `ws/{one id}/memory-imports/*` put; SendMessage memory-extract; Bedrock allowlist + Titan V2 |
| `voc-memory-extractor` | Processing | SQS `voc-memory-extract` (batch 5, partial failures) | memory BatchGet/Get/Put/Update/Query; conversations Get; aggregates Get, PutItem and BatchGet of the review-citation index only (`MEMCITE`, a workspace's `WS#{ws}#MEMCITE`); voc-workspaces Get of `WS#*` rows only (a workspace session's owner still writes there); raw `memory-imports/*` and `ws/{one id}/memory-imports/*` read; SendMessage memory-extract (an import's next chunk); Bedrock allowlist + Titan V2 |
| `voc-memory-scanner` | Processing | EventBridge `rate(15 minutes)` | conversations Query on the `gsi1-by-kind-updated-at` index only (no Scan, no base-table read); memory BatchGet/Get/Update (cursors; a workspace's read one Get each); voc-workspaces Get of `WS#*` rows only (a workspace still active) and of the migration's freeze row and mark (named attributes); aggregates PutItem of its scheduled-run row; SendMessage memory-extract |
| `voc-memory-retention` | Processing | EventBridge `cron(15 3 * * ? *)` | memory Query/Update/Put; voc-workspaces Query of the `WORKSPACES` listing only (each workspace's memories) and Get of the migration's freeze row and mark; aggregates PutItem of its scheduled-run row |

The queue's visibility timeout is 6× the extractor timeout (30 min); 3 receives then the DLQ (14 days).

**How the scanner finds sessions.** Every 15 minutes it reads one key range of the
`voc-conversations` index `gsi1-by-kind-updated-at` (partition `kind = assistant`, sort `updated_at`
between 7 days and 30 minutes ago, projection `message_count`), paged and stopped on its time budget.
Its cost follows the sessions active in the last week, not every conversation ever stored (TENETS.md
tenet 7). The index is keyed on attributes both writers already store (`chat_handler.py` and the stream's
session recorder), so no backfill is needed. A session already queued is not queued again for 2 hours
(`enqueued_at` on its cursor). Every assistant session sits under one index partition (`kind = assistant`), and
each session save updates it: fine at this platform's scale; a deployment with thousands of concurrent assistant
runs would need a sharded key (`kind#<n>`, queried n times).
Workers bundle `lambda/memory/` + `lambda/shared/` (path-style handlers, e.g. `memory/extractor/handler.lambda_handler`);
no other Lambda's asset hashes the `memory/` or `agents/` tree (`WORKER_TREE_ASSET_EXCLUDES`).

The `memory` model surface defaults to Claude Haiku 5.5 and asks for the Flex service tier. Flex is sent only to a
model whose `supports_flex` flag is set; Haiku 5.5 (like every allowlisted Claude model) does not support it, so
the call goes out on the default tier in one round trip. If Bedrock still refuses Flex for a model flagged as
supporting it, the call is retried once on the default tier and a `FlexFallback` metric (dimension `Surface`) is
emitted — never silent.
