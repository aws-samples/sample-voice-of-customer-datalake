# Ways of working with AI

Each person has a **way of working with AI** for PR/FAQs and PRDs, and (with the engineering agents) for whether those
agents may push and open pull requests for them. An administrator sets it per person in **Administration → Privacy & access → Users**:
the person's editor (Edit on their row, a side sheet at `/admin/access/users/<username>`), section **Way of working with AI**
(in 7.09.05 and earlier, the Users page's ways-of-working panel). The Users table shows each person's in its **Way of
working** column. Every other document type (research, custom, prototypes, decisions) behaves the same in every
mode for the person, with one rule for the AI's own text: since 8.00.00 an agent, an approved plan step or an MCP
client writes a **custom document** (MCP `documents_create`, the agent `custom_llm` step, a merge into `custom`, an
edit of one) only for people working AI-driven, as it does a PR/FAQ or a PRD. A person's own custom document, and a
merge they start, is allowed in every mode.

**Synthetic documents, by design.** A saved persona focus group (`focus_group`), a voice interview's transcript
(`persona_interview`) and the Validate step's plan, report and synthetic run (`validation_plan`, `validation_report`,
`validation_run`) are not gated: each is stored and labelled `synthetic: true` or as the Validate step's own artifact,
none is a PR/FAQ or a PRD, and no methodology step counts any of them as evidence
([project-workspace.md](project-workspace.md)).

| Mode | What the AI does for a PR/FAQ or PRD |
|---|---|
| **Human-driven** | Answers questions, explains the Working Backwards method and reviews. It never writes the document for the person. |
| **AI-assisted** | Also drafts, suggests and rewrites with the person, in the editor and in the chat. |
| **AI-driven** (default) | Also lets autonomous agents and approved assistant plans write documents for the person. |

For the engineering agents (8.00.00, [autonomous-engineering.md](autonomous-engineering.md) "The way of working in a
flow"): a Human-driven person's run stops before any step that commits; an AI-assisted person's run waits at each
committing step for a person's go (**Give the go** on the run); an AI-driven person's runs to its pull request. A run
follows the mode its starter had when it started.

The modes are cumulative: each one adds to the one before it. **AI-driven is the default for
everyone, admins included**, so nothing changes on upgrade until an administrator moves someone.
There is no deploy flag.

**The same in every workspace, by design.** A way of working is the person's own preference, not a workspace's
setting: it is one row per person (`USERFLAGS#{sub}` / `ai_mode`, `shared/ai_mode.py`), read whichever workspace a
request names, and set by a deployment administrator on the deployment's Users page. So is their role playbook
([playbooks.md](playbooks.md#data-and-routes)). The person's two other flags, `memory_reviewer` and `fallback_owner`
(`shared/user_flags.py`), act outside any workspace only: inside one, its own roles decide who curates its memory, and
an agent run there falls back to the agent's own owner.

**Not set.** The default is for documents only. The engineering agents' dial
(`lambda/engineering/connectors/dial.py`) fails closed: a run pushes and opens a pull request only for a person whose
AI-assisted or AI-driven was **saved**. So the Users table shows a person with nothing saved as **Not set** (the editor:
"Documents use AI-driven · automations won't push until you choose", with no option selected; one click on any mode,
AI-driven included, saves it), and the Administration home's **Needs attention** counts the enabled people with
nothing saved ("N people have no way of working set", with **Open Users**), only on a deployment that
runs the engineering agents (on unless `-c engineeringAgents=false`): elsewhere nothing reads it. The `ai_mode` block
of `GET /users`, `PUT /users/{username}/flags` and `GET /users/me/ai-mode` carries `saved` (false: nothing stored).
Readiness's `dial` check says "Not set yet: choose <the modes the flow runs in> for <name>" for it (it passes when the
flow runs in Human-driven, since a run then pushes nothing), and "Human-driven" only when Human-driven was saved. The
engineering agent's Set up dialog offers **Set mine to AI-driven**, which saves the caller's own
(`PUT /users/me/ai-mode`, administrators only), never another person's.

Inside Human-driven, the administrator can unlock **PR/FAQ with AI** and/or **PRD with AI** for a
person once they have learned. An unlocked type behaves as AI-assisted for that person (editor and
chat). Agents and plans still may not write it, because that needs AI-driven. The unlocks are
kept when the mode changes, so moving someone to AI-assisted and back does not lose them. Nothing
unlocks automatically.

## Writing by hand

Anyone, in every mode, can start a PR/FAQ or PRD from a blank template: in the project's document
wizard, a Human-driven person sees **Start writing** instead of **Generate**. The document is
filed as the next version of its series, exactly like a generated one, with `origin: human` and
the creator's `created_by_sub`. Editing, versions, compare and export work the same.

`POST /projects/{id}/documents` accepts `document_type: 'prfaq' | 'prd'` with `{title, content?,
create_id?, cited_feedback_ids?}`. The web app sends the blank outline in the reader's language (all nine, since
8.00.00: `frontend/src/pages/ProjectDetail/blankTemplates.ts`, from `projectDetail.json`'s `documents.blank.template`).
Without `content` (an API or MCP caller), the server's blank template is used, in English.
`create_id` is the client's idempotency key for one click. `cited_feedback_ids` (8.00.00, at most 200) are the reviews
the writer cites: those they may see are stored as the document's evidence (`input_feedback_ids`, counted in its
methodology block), so a hand-written document can cite customer evidence like a generated one
([project-workspace.md](project-workspace.md#methodology)).

## What a Human-driven person sees

- **Document wizard**: a "Human-driven: you write, AI coaches" notice, no "Draft with AI"
  buttons for the brief or the five customer questions, and **Start writing** (only a title is
  required).
- **Document view** (PR/FAQ or PRD they may edit): the same notice with **Coach me** and
  **Review my draft**. Both open the assistant on a new conversation with a coaching or review
  prompt. Nothing is sent until the person presses send.
- **Assistant**: the system prompt tells it to coach. It answers questions (also ones outside the
  document), explains the method, asks a reviewer's questions and reviews the draft with quotes
  and feedback evidence. It never drafts, rewrites or produces paste-ready PR/FAQ or PRD text. If
  asked to write, it declines in one sentence and coaches instead. `generate_document` is not
  offered when neither type is unlocked. `merge_documents` into a locked type and `update_document`
  on a locked PR/FAQ or PRD are refused before any approval card. Since 8.00.00 the stream refuses the same text
  under another type too, on the server and before any card: while either type is locked, `create_document`,
  `merge_documents` into `custom` and `update_document` on a custom document are refused (the model reads why and
  coaches instead). With both types unlocked they behave as for AI-assisted. The chat's own answer text follows the
  coaching instruction; what can be saved goes through those tools. Asking personas
  (`consult_personas`) stays available, and so do `@persona` / `@all` mentions on a project page:
  the personas only review and comment, so they answer in every way of working, and the
  assistant's own short reply after them still follows this person's way of working
  ([assistant-mentions.md](assistant-mentions.md)).

For anyone who is not AI-driven, the assistant also does not propose a plan with a step that
generates or merges into a PR/FAQ or PRD, or (8.00.00) creates or merges into a custom document: `propose_plan` with
one is refused before its card, and the Projects API refuses the step at run time.

## Enforcement (server side)

The UI only follows the mode. The Projects API enforces it in `lambda/shared/ai_writing.py`
(`require_ai_writing`), and it fails closed. A refusal is a **403** with a coaching message.

| Call kind | Who | Allowed when |
|---|---|---|
| interactive | the person in the SPA, and assistant cards they approve (the SPA runs them with their own token) | AI-assisted, AI-driven, or Human-driven with the type unlocked |
| autonomous | an agent (`agent:` principal), an approved plan step (`voc:principal = plan:…`), an MCP token (`mcp:`) | AI-driven only, for the person it acts as **and** for the project's owner when that is someone else |

Gated routes (PR/FAQ / PRD; for autonomous callers also a custom document, since 8.00.00):

- `POST /projects/{id}/document` (generate; agent nodes `write_prfaq`, `write_prd` and
  `revise_document` go through it, and so does MCP `projects_generate` with `step` `prfaq` / `prd`);
- `POST /projects/{id}/decisions/{doc}/pursue` (seeds a PR/FAQ);
- `POST /projects/{id}/documents/merge` with `output_type` `prfaq` / `prd`, and `custom` for autonomous callers;
- `POST /projects/{id}/prfaq-autofill` and `POST /projects/{id}/documents/suggest-brief`;
- `PUT /projects/{id}/documents/{doc}` and `.../versions/{v}/restore` of a PR/FAQ, PRD or custom document, for
  autonomous callers only: a person's own edit is their text and stays allowed in every mode. This covers MCP
  `documents_update` and plan `update_document` steps;
- `POST /projects/{id}/documents` with `document_type` `prfaq` / `prd` / `custom` (a body naming no type is a custom
  document) for autonomous callers: MCP `documents_create` and the agent `custom_llm` step (a person writing by hand
  is always allowed);
- the Product tab's product description, which PRD and PR/FAQ generation read, for
  autonomous callers only: `PUT /projects/{id}/product-context` and
  `POST /projects/{id}/product-proposals/{proposal_id}/accept` (MCP `product_write` `accept`, a plan
  or agent step) are written only when the person it acts as and the project's owner work
  AI-driven, else 403 `ai_writing_refused` (`shared/ai_writing.py` `require_autonomous_writing`).
  A person's own edit or accept passes in every mode.

A refused agent step fails with a plain sentence in the run log. A refused MCP call is audited as
`denied`.

**A person's own memory** (8.00.00, the owner's decision of 2026-12-26). An engineering flow's memory write of scope
`person` adds a short note of what the run did to the memory of the person who started it, through the memory API
(`POST /memory`, `shared/memory_run_notes.py`). The same dial decides how it lands
(`shared/ai_writing.py` `autonomous_write_is_live`): live for a person working AI-driven, else `proposed`, waiting in
their **Needs review** until they keep or forget it; a way of working that cannot be read is `proposed` too. It is
never a refusal: a note waiting for its owner changes nothing they use ([memory.md](memory.md#who-writes-what)).

## Revise from comments

[Revise from comments](document-review.md#revise-from-comments) on a PR/FAQ or PRD is never refused for
the way of working: it does as much as the mode allows, and the outcome is decided when the pass starts
(an MCP token starts it with `documents_revise_from_comments`).
The route asks the gate above itself (the same check, the owner rule included): if the gate would
refuse the write, the pass recommends; if it would allow it, the caller's own mode, as the gate read
it (one read), picks `applied` (AI-driven) or `proposal`.

| Caller | Human-driven | Human-driven, type unlocked | AI-assisted | AI-driven |
|---|---|---|---|---|
| interactive (the person in the SPA) | `recommendations` | `proposal` | `proposal` | `applied` |
| autonomous (agent, plan step, MCP token) | `recommendations` | `recommendations` | `recommendations` | `applied` (the project's owner too must be AI-driven, else `recommendations`) |

- `recommendations`: one suggestion per thread; nothing is written (like persona review).
- `proposal`: the changes come back to the canvas; the person accepts or rejects each and saves the
  version themselves (their own save, so allowed in every mode, sent with the pass's `revise_job_id`; the
  server checks the pass and records it like an applied pass: `edit_kind` `revise`, the person in `edited_by`,
  and the pass's model and prompt version in `llm_metadata`).
- `applied`: the server writes the next version itself (who asked, and the model and prompt version
  that wrote it, are recorded on it) and marks the
  threads addressed; History restores the previous one, and the canvas's Undo also clears the marks
  (`POST …/comments/addressed` with `addressed: false`).

No person to evaluate (a blank or synthetic subject) gives `recommendations`. An unreadable
mode row (the caller's, or for an autonomous call the owner's) fails the start with the gate's
"Could not check your way of working with AI. Please retry." (403), as on every gated route: it is
not a decision about the person, so it never quietly downgrades the pass.

The read fails closed: an unreadable mode row refuses the write (Projects API) or locks AI writing
for the run (assistant). There is no mode row = AI-driven.

## Storage and routes

- Row: aggregates table `USERFLAGS#{sub}` / `ai_mode` `{mode, ai_writing_prfaq, ai_writing_prd,
  updated_at, updated_by}` (`lambda/shared/ai_mode.py`). It sits next to the user flags row
  (`USERFLAGS#{sub}` / `config`, `shared/user_flags.py`), so neither writer overwrites the other.
- `PUT /users/{username}/flags` (admin) also accepts `ai_mode` (`human_driven | ai_assisted |
  ai_driven`), `ai_writing_prfaq` and `ai_writing_prd`; the answer carries `ai_mode`.
- `GET /users` rows carry `ai_mode` `{mode, ai_writing_prfaq, ai_writing_prd}`.
- `GET /users/me/ai-mode` (any signed-in user, `no-store`): the caller's own mode, which the SPA
  uses to shape the editor. `PUT /users/me/ai-mode` `{ai_mode}` (admins only, never a delegated credential) saves
  an administrator's own mode and keeps the stored unlocks.
- The assistant (`voc-chat-stream`) reads the caller's row once per run with its aggregates read access.
- (8.00.00) What the AI makes records the way of working it was asked in: a job the projects API starts reads the
  caller's mode once and stamps it on the job's config, and the persona, research report, PR/FAQ, PRD, prototype,
  merged document or AI revision it writes stores it as `ai_mode` (an agent, plan step or MCP client: `ai_driven`).
  The leadership view splits its "With AI" count by it ([leadership-view.md](leadership-view.md)); an artifact made
  before 8.00.00 counts as unknown. A failed read records nothing and never refuses the job.

## Limits

- Nobody can stop a person from pasting text written by an AI outside this platform. The mode
  shapes what this platform's AI does; it is a learning aid, not a proof of authorship.
- An `update_document` card the person approves in the chat is checked by the assistant before
  the card is shown. The API cannot tell it from the person typing, because the SPA runs it with
  their own token.
- An API or MCP caller that sends no `content` gets the English outline; the web app sends it in the reader's
  language. The person's own text can be in any language.
