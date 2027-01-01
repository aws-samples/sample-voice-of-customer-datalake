# Project workspace

A project turns customer feedback into research artifacts: personas, research reports, PRDs, PR/FAQs, product
reports and prototypes. Product teams use it to work from evidence, compare concrete combinations of artifacts on
the Prioritization board, and hand the result to an external agent through the app-wide MCP server on **Connect**
([mcp.md](mcp.md)). Projects are private to their owner and invited members by default; see
[Sharing and permissions](#sharing-and-permissions).

Open **Projects** in the sidebar (`/projects`). A project page (`/projects/{id}`) has these tabs, each a path (`/projects/{id}/<tab>`):
**Overview**, **Personas**, **Focus groups** ([persona focus groups](#persona-focus-groups)), **Product**, **Documents**,
**Validate** (`/validation`, [Validate](#validate)), **Decisions** ([decision records](decisions-and-release-watch.md))
and **Participants** ([participants](participants.md)). An unknown tab path, such as an old `mcp` or `chat` bookmark,
opens the Overview. The AI assistant knows which project you are on and can use its personas and documents
([mentions](assistant-mentions.md)).

With `workspacesNative` on ([multi-workspace.md](multi-workspace.md)), a project lives in a workspace
(`WS#{ws}#PROJECT#{id}`) and every route below acts in the workspace the request names; a request that names none is
refused (409 `workspace_required`). With it off, projects are the deployment's.

## Workflow

1. Create a project and select the feedback window and filters that ground it.
2. Generate or import personas and run research.
3. Create PRDs, PR/FAQs, product reports, and prototypes from project context.
4. Review each artifact's provenance and revisions in the Documents tab.
5. Compose project artifacts into Prioritization rows and collect ballots.
6. Hand the project to an external agent: **Connect via MCP** in the project header opens Connect with a token pinned to the project, and a PRD or PR/FAQ's export menu still offers **Copy to Kiro**.

Long-running research, persona, document, merge, and prototype operations run as background jobs. Their status appears in the project.

## Methodology

The platform teaches one path: customer evidence → personas → PR/FAQ → PRD → prototype → review (TENETS.md, tenet 2),
the last step labelled **Validate** ([Validate](#validate)).
Steps may be done out of order, because a document without its upstream still has value, but no client skips a step
silently. The server says which steps were skipped, in one module, `lambda/shared/methodology.py`, so the web app,
the AI assistant, agents and MCP clients all see the same list.

**The per-step overview.** `GET /projects/{id}` carries `methodology: {order, steps}`. `steps.<step>` is
`{missing: [upstream steps the project has not produced], count}` for `personas`, `research`, `prfaq`, `prd`,
`prototype` and `validation`. `prototype` also has `blocked` (no PRD and no PR/FAQ); `validation` has `skipped`, true when
the project holds a decision and a prototype but no validation report (reported, never refused). `validation`'s count is
its plans and reports: a synthetic run never counts. The upstream of each step:

| Step | Reads |
|---|---|
| personas | (customer feedback) |
| research | personas |
| PR/FAQ | customer feedback, personas |
| PRD | customer feedback, personas, the PR/FAQ |
| prototype | the PRD and/or the PR/FAQ |
| validation | the prototype, and the PRD (its Success Metrics are the criteria) |

The Overview cards render this list: the research card's hint and the PR/FAQ + PRD card's hint name the missing
steps ("Generate personas first", "Write the PR/FAQ before the PRD"), and the prototype card is disabled while
`blocked`. The Validate card shows a hint while `validation.skipped` is true.

**The block a step answers and stores.** `POST /projects/{id}/research`, `POST /projects/{id}/document`
(PR/FAQ, PRD; also "Pursue" on a decision) and `POST /projects/{id}/build-prototype` answer, next to `job_id`,
`methodology: {step, skipped, warnings, evidence}`:

- `skipped`: `[{step, reason: missing | not_selected}]`, an upstream step the project lacks, or one it has that the
  request does not read (research without selected personas, a PR/FAQ / PRD without personas or without the PR/FAQ
  among its documents);
- `warnings`: `[{code, message, …}]`, one per skipped step (`missing_upstream`, `upstream_not_selected`, with
  `step`), `no_evidence` when no customer feedback reached the document, `reference_documents_skipped`
  (`document_ids`, `cap`) when more reference documents were selected than the generator reads (3),
  `no_source_document` for a prototype with no source, (8.00.00) `personas_without_evidence` (`persona_ids`, at most
  20, and `count`) when the personas a research, PR/FAQ or PRD start reads include imported ones or copies without
  reviews (kept and marked, never refused: below), and `legacy_document` on a document made before 6.04.00 (below).
  The messages are English for headless clients; the SPA renders by `code`;
- `evidence`: the number of feedback items (and board requests) that reached the prompts; `null` in the start answer
  (the job has not read anything yet), `0` for a hand-written document that cites none (else the reviews it cites).
  A legacy block's `evidence` is `null`: unknown, never 0.

Since 8.00.00 the documents a model reads are budgeted by its context window, with no fixed per-document cap
(`lambda/shared/prompt_budget.py`): (window − a reserve of the output plus 24,000 tokens, at least 40,000) × 0.5 × 4
characters, 1,920,000 characters on Claude Sonnet 5.5 and Opus 5.5 (1,000,000 tokens each). A PR/FAQ or PRD prompt
reads the document the methodology puts upstream of it (a PRD's PR/FAQ, `UPSTREAM` in `lambda/shared/methodology.py`)
first and whole; the other selected reference documents each keep at most an equal share, with the feedback corpus, of
what is left, and the feedback corpus takes the rest. The chain's steps each read only the previous step's answer, so that upstream
document also reaches every step whose text is the document (a PRD's `prd_document`; `with_upstream_documents` in
`lambda/shared/document_writer_brief.py`), not only the first, analysis step. A merge reads its documents, a research run its reference
documents (an equal share with the corpus), the persona review the reviewed document, the walkthrough draft the PRD
and PR/FAQ, and Validate's criteria the PRD the same way. A document is cut only when it alone passes its share, and
the prompt then says so after it ("… is clipped for this prompt: its first N of M characters"), so the model does not
judge it truncated. Each call's input tokens are on its `bedrock_usage` log line (`lambda/shared/usage_meter.py`).

The document generator stores the final block on the PR/FAQ, PRD or prototype it writes (and in the job result,
so `GET /projects/{id}/jobs/{job_id}` and MCP `projects_get_job` show it). The Documents tab shows a document's warnings under
it ("Methodology gaps"). A document made before 6.04.00 stored no block; since 8.00.00 the one-off backfill
(`scripts/projects/backfill_legacy_methodology.py`, [deployment.md](deployment.md#upgrading-to-80000-the-legacy-methodology-backfill))
gives each such research report, PR/FAQ, PRD and prototype `methodology.legacy_block`: `legacy: true`, nothing
skipped, `evidence: null` and a `legacy_document` warning ("Made before the platform recorded its methodology"). It
adds that one attribute and nothing else. Until it has run, such a document shows nothing.

A merged PR/FAQ or PRD (`jobs/document_merger`) stores its block since 8.00.00 (Q3), assessed when it is written
(`methodology.assess`): the customer feedback counts as read when reviews reached its prompt, the personas when it
read some, a PRD's PR/FAQ when one of the merged documents is a PR/FAQ; `evidence` is the reviews its prompt held (0,
with `no_evidence`, when "use feedback" is off: the merged documents' own evidence is theirs), plus its quotations'
counts (Lineage, below). A merged one made before 8.00.00 stored no block, so the legacy backfill marks it
`legacy_document` even when it was made after 6.04.00.

**Feedback by default.** A PR/FAQ or PRD request reads customer feedback unless its `data_sources.feedback` is
`false` (an explicit `false` is honoured and reported as `upstream_not_selected` / `no_evidence`).

**Hand-written documents.** A PR/FAQ or PRD written from a blank template (`POST /projects/{id}/documents` with
`document_type: prfaq | prd`, `origin: human`) may cite reviews (8.00.00): `cited_feedback_ids`, at most 200 review
ids. The ones the writer may see in the request's scope (their categories and sources, in their workspace; checked as
a saved focus group's are) are stored as the document's `input_feedback_ids`, which an erasure reaches as a generated
document's, and counted as its `methodology.evidence`, with no warning; an id they may not see, or that is not there,
is dropped. A document that cites none is stored with `methodology: {evidence: 0}` and a `no_evidence` warning; the
Documents tab says "Written by hand: cites no customer feedback yet."

**Imported and copied personas.** A persona imported from an image, a PDF or pasted text
(`POST /projects/{id}/personas/import`, `POST /company-personas/import`, the persona importer job) or copied (`POST /projects/{id}/personas/copy`, promote to
the company library) is not generated from feedback, so it stores an evidence marker
(`lambda/shared/persona_evidence_marker.py`):

- `evidence: {source: import | copy, count, inherited, origin}`: `count` is the number of customer reviews behind
  it (always 0 for an import); a copy keeps its source's reviews (`input_feedback_ids` / `evidence_feedback_ids` are
  copied with it), counts them and sets `inherited: true`; `origin` says where the source's evidence came from
  (`generated`, `import`, `unknown`). Where it was copied from stays in `copied_from`;
- `methodology: {step: personas, skipped: [], warnings, evidence: count}`, with a `no_evidence` warning when
  `count` is 0.

The import START answer carries the same `methodology` block. They are kept and marked, never refused, by design
(TENETS.md tenet 2: an import is a learning aid and a start, and a copy carries what its source had): what reads them
says so. Since 8.00.00 a research, PR/FAQ or PRD start whose personas (the selected ones; for a PR/FAQ or PRD every
one when none is selected) include some with no evidence answers the `personas_without_evidence` warning naming them
(the route reads the markers with the artifacts' keys, `_methodology_items`), and a PR/FAQ or PRD stores it on the
document, shown as "N of the personas it read are not based on customer feedback". Evidence is never invented: the
marker repeats no
review id (the ids stay in the two existing fields, which an erasure already clears). The persona header shows
"No customer evidence: imported" (or "copied from an imported persona" / "copied from a persona without reviews").
An imported persona with no marker still shows the imported note from its `imported_from`.

**A persona from a PDF** (8.00.00): `input_type: 'pdf'`, the file base64 in `content` and `media_type:
application/pdf` (at most 4.5 MB). The projects API reads its text before any job exists, with the Documents
Library's extraction (`lambda/shared/persona_import_pdf.py`: pypdf, never a model on the request path), and the
importer job gets that text (at most 60,000 characters), marked `pdf_text`, never the file; the persona records
`imported_from: pdf`. A PDF with no text layer (scanned pages), a locked or broken one, or a file that is not a PDF
is refused with a 400 in words that say what works instead (an image, or the pasted text); nothing is guessed.

**The one methodology refusal.** `POST /projects/{id}/build-prototype` on a project with no PRD and no PR/FAQ answers
**409** `No PRD or PR/FAQ found for this project. Generate at least one first.` before any job row. Apart from the
methodology, a run with nothing to read is refused with a 400 before any job row: persona generation and research
when no review matches (`ensure_persona_feedback`, `ensure_research_feedback` in `lambda/api/projects.py`), and a
PR/FAQ or PRD whose only evidence is the feedback when no review matches (`ensure_document_feedback`).

Workflows (agents) get the same advice at design time: see [autonomous-agents.md → Methodology warnings](autonomous-agents.md#methodology-warnings).

## Product tab

The **Product** tab (`/projects/<id>/product`) holds the project's product description, which PRD, PR/FAQ,
product-report and prototype generation read as context. It shows one header (what the tab is for, how many of the
12 fields are filled, when it was last saved), the company context it inherits (read-only, edited in Knowledge →
Company), the description in five sections (the product · customers and problem · offering · goals and boundaries
· notes; every field saves on its own when you leave it; "What the product does", `product_summary`, is the first
field of the product), and beside it three cards: **Sources**, **Questions** and **Generate report**. A viewer sees
the fields, the sources, an open proposal and the questions read-only, without the assistant button, uploads, links,
Extract, accepts, answers or the report; the project gate refuses each of those writes anyway (a POST is an edit).

### Sources, Extract and the review

**Sources** takes at most 20 sources in all, 10 links among them: a working-set
limit, checked as each add is written (the project's set of sources carries a version that every add moves, so
two adds at once cannot both take the last place: the second is refused, or 503 `busy` if it keeps losing the race;
a voice interview the project filled up during is saved past it, not lost). What an extract costs is bounded by the characters and images it sends
and by the read and extract counters below, never by how many sources there are:

- **files**: PDF, Word (`.docx`) and PowerPoint (`.pptx`) up to 25 MB, Markdown and text up to 10 MB, and PNG, JPEG,
  GIF and WebP images up to 3.75 MB (downscaled in the browser first), by drop, pick or paste. Inside a workspace a
  file is kept under the workspace's own prefix, and an image or a scanned PDF is read with the workspace's model picks
  (8.00.00). A PDF, DOCX or PPTX
  declares its SHA-256 at `POST …/product-docs/upload-url` (required: 400 `sha256_required` without it), which is
  signed into the presigned PUT as its checksum (`x-amz-checksum-sha256`), so S3 refuses any other body, and its
  reading checks it again (a record that declares none is not read: it fails as not the file announced);
- **links**: one public `https://` page each (the page only, its links are not followed; a page behind a sign-in or
  rendered by scripts fails with its reason: save it as PDF and upload that instead; the fetch's guard is in
  [source-policies.md → Product source links](source-policies.md#product-source-links));
- **answers**: the gaps panel's typed answers and the voice interviewer's transcript, each one `interview` source (a
  question at most 200 characters, the extract's and the voice interviewer's cap too).

Reading costs are capped a UTC day: 30 link reads a project (an add or a Fetch again) and 60 a person across every
project, both counted together or neither, and 60 reads of a PDF, DOCX or PPTX a person (an announced upload or a
Retry); a person's caps are one across the deployment and every workspace (since 8.00.00); past one, 429 `rate_limited` with its reason. A count that meets another request counting the same limits at
that moment answers 503 `busy` (nothing counted): try again.

Each source shows its own status: uploading, waiting to be read, reading (a link: fetching), then **Ready** with the
characters read, its pages and "cut at the reading limit" when its text was cut, or **Failed** with its reason; a
failed PDF, DOCX or PPTX offers Retry, a link Fetch again, and any other failed file Delete only (it is read once,
when it is added: add it again). A refused Retry or Fetch again, or a refused delete, says why on the card in the
server's words (a day's reads used up, a read under way); Retry and Fetch again wait, off, while one is under way. A
source whose text reads like instructions to an AI model gets a note that it is read as data only; it is never
refused. The card reads its list every 3 s for a minute after a source starts reading, then every 15 s up to 16
minutes, and a list it could not read says so with **Try again**, never as an empty card. The prototype card's visual
picker reads the same list.

**Extract product description** (the card's foot) starts one background job, listed in Background Jobs as "Product
Description Extract": it reads every ready source and the form and proposes a value for each of the 12 fields, each
with its citations (the source, the page, a quote). It is off until a source is ready, and with sources still being
read it asks first, since those are left out. While it runs the card shows its step (reading the sources, thinking
with the time so far, checking the citations). A failed extract says why and offers Try again: the model refused (its
reason), it ran out of room, or its answer could not be read; after a time-out (12 minutes) it also offers **Retry at
xhigh**, a lower reasoning effort that finishes sooner, which runs only when you choose it; both wait, off, while
their start is under way. An extract that reports no progress for 10 minutes (the Background Jobs panel's threshold)
reads as stopped, with Try again; the project's extract lock still holds it until about 16 minutes after it started,
and a Try again before then says so and when to try again. A second Extract while one runs, or more than 1 a minute
(any 60 s, not the clock's minute) and 10 a day per project (20 a day per person, across every workspace), is refused with its reason.

When the extract finishes, its proposal is reviewed full width above the form, and each field it proposes shows a
**Proposed** badge that scrolls to its row. The rows are grouped as Proposed, Conflicts (a value someone typed that a
source contradicts), Gaps (no source answered) and Unchanged. A row shows the current value and who wrote it (typed
by you or a teammate, the assistant's approval card included since you approved it; from an extract; or from the AI
assistant, an MCP client, an agent or a plan), the proposed value, which you can edit before you accept it, the
confidence, and the citations; a quote is verified only when it is at least 4 words or 20 characters and found in its
source as sent (a shorter one verifies nothing); one that is not stays, marked unverified, and its value is low
confidence ("no verified source"), and a source deleted since is marked. **Accept selected**, **Accept all proposed**
and **Dismiss**: nothing is written until you accept, and an accept writes a field only while it still holds the
value the proposal was made against. **Accept all proposed** takes the Proposed rows only: a conflict is accepted
only when you select it on its own. A field changed since the extract says so: Accept all leaves it out, and
selecting it on its own accepts it against its new value. A row you selected (or that started selected) whose field
then changes (someone typed in the form, and the proposal was read again) is unselected until you select it again, so
Accept selected never writes over a value nobody chose to replace. A value you edit before you accept it is recorded
as yours (`by: person`, the proposal and its sources kept), not the extract's. After an accept the form shows the new
values at once, and the review says each field that was not written and why; a proposal replaced or dismissed
meanwhile says so in words of its own, above the review (the answer reads the proposal again, which removes the
review or shows the newer one: "replaced by the newer proposal below" when that one is open, else extract again),
until the next accept or dismiss or another proposal arrives. A proposal that could
not be read says so with **Try again**. A later Extract replaces an open proposal. Two accepts at once never lose
each other's marks (each is conditional on the proposal as it read it, and read again once), and a race lost twice
answers 503 `busy`.

Deleting a source takes its citations, and so the words they quoted from it, out of every proposal of the project
(open, applied or dismissed alike), and out of the proposal of an extract that was reading it then, once that
proposal is written. That is all it removes: each proposal keeps its values, notes and questions, and the source's
name, marked deleted. An erasure by email judges the proposals and the product description's text fields, and lists
one that holds the address for review ([source-policies.md](source-policies.md#retention-and-erasure)).

An MCP client, an agent or a plan never replaces a value a person typed: not by accepting a proposal, and not through
`PUT /projects/{id}/product-context` either. A value a person typed is one whose `field_meta` says `by: person`, or one
with no `field_meta` entry at all (a value written before `field_meta` recorded who wrote it, in a deployment upgraded
from 7.09.05 or earlier, is taken for a person's): one
rule, `shared/product_proposals.py` `person_typed`, for an accept, a PUT, both writes' conditions and the extract's
Conflicts. Such a field is answered as a conflict (`person_value`) and left as it is, the rest of the write applies,
and when every field is one the write is refused (409 `conflict`, the conflicts in the body). Each field records who
last wrote it (`field_meta`, read by `GET …/product-proposals/latest`). `shared/product_proposals.py` is the context's
one reader (`context_state`) and one writer: the PUT is an accept of the values it just read.

**The way of working decides an autonomous write too** (tenet 3, [ways-of-working.md](ways-of-working.md)). An MCP
client's or an agent's accept, and an agent's, a plan step's or an MCP client's `PUT …/product-context`, write the
product description only for people working **AI-driven**: the person the caller acts as and, when that is someone
else, the project's owner. Otherwise the write is refused, 403 `ai_writing_refused` ("Agents and plans write a product
description only for people working AI-driven…"), nothing written; a way of working that cannot be read refuses it too
(fail closed). A person's own accept and PUT (the Product tab, the assistant's approval card) pass in every way of
working, as a hand-written document does. The extract itself, adding a source and typed answers make no change to the
description and are not gated.

The structured fields reach the PRD, PR/FAQ, product-report and prototype prompts inside a `product_context` DATA
block (`shared/prompt_safety.py`), never as prompt lines of their own: an accepted value is someone's text.

### Questions, and the assistant's interview

The **Questions** card lists the questions for the fields the extract could not fill (one a field: the extract keeps
at most one per field, and a voice interview started with two for one field asks the first), or,
before any extract, one default question for each empty field. Answer them by typing (**Type answers**, then **Save
answers**: one `interview` source) or, with the voice personas (on by default where Nova Sonic runs), by voice
(**Talk it through**: an AI interviewer
asks the same questions out loud, consent first, within the voice sessions' own limits and budget; at the end the
transcript, both the person's turns and the interviewer's (it repeats what it heard) through the personal-data
redaction, becomes one `interview` source, never a document: [voice-personas.md → The product
interviewer](voice-personas.md#the-product-interviewer)). Either way the card then offers **Extract again**.

**Fill with AI assistant** (the header, and **Answer in the AI chat** on the Questions card; editors) opens the AI
assistant on a new conversation with the request "Interview me to fill in this project's product description."
drafted; nothing is sent until you press send. The assistant then reads the current description
(`get_product_context`) and asks about the fields that are still empty, one question per message, in this order:
product name, one-liner, what the product does, target users, problem solved, current state (idea, MVP, beta,
generally available, mature), key features, competitors/alternatives and differentiators, goals and success metrics,
constraints and known limitations, non-goals, anything else. After the last answer it proposes ONE
`update_product_context` approval card with every answer; nothing is saved until you approve it, and the form shows
the approved values at once. Its questions live in one place, the assistant's guidance
(`lambda/stream/src/assistant/tools/product-interview.ts`), offered only when the caller may edit the project; the
Questions card's default questions cover the same fields in the nine languages.

## Which feedback a generation reads

A persona, research or document job can put only a few hundred reviews in front of the model (the limit follows the model's context window), while the chosen window often matches tens of thousands. The job therefore reads EVERY review the window and filters match — sources, categories, sentiments, channel, dimensions, tag, the date basis and your category/source access — and takes an **even sample** across them, so each day (and source, category, …) is represented in proportion to how much of the match it holds. The sample is deterministic: the same filters over the same data pick the same reviews, and one big import day cannot become the whole corpus. In a workspace the job reads that workspace's feedback only.

Limits: the window read covers at most 90 days that hold feedback (within 400 calendar days for "All time"), at most 50,000 matching reviews and about 20 seconds of reading. Past either of the last two the sample covers the newest part of the window only, and the job's log line `[FEEDBACK] Sampled N of M matching reviews (at least; the read was capped)` says so. A channel filter reads the channel index (`gsi5-by-channel`), so a small channel inside a big import is found in full.

**The corpus is stored with the result.** Every artefact generated from feedback carries `input_feedback_ids`: the ids of the reviews its prompts held, in prompt order, at most 500 (`MAX_INPUT_FEEDBACK_IDS`, `lambda/shared/feedback_sampling.py`). That covers:

| Artefact | Written by | Ids stored |
|---|---|---|
| Persona | persona job (`api/projects.py`) | the reviews the persona-writing step read |
| Research report | research workflow (`research/research_step_handler.py`), the only path since 8.00.00 | the reviews the research prompt held |
| PRD, PR/FAQ | document generator, single-shot and Step Functions paths (`jobs/document_generator`), so also "Pursue" on a decision and the agents' write-PRD / write-PR/FAQ nodes | the reviews the chain's feedback block held, after the character budget |
| Merged document | document merger (`jobs/document_merger`), when "use feedback" is on | the 20 reviews the merge prompt quotes |
| Hand-written PR/FAQ, PRD | `POST /projects/{id}/documents` (`shared/human_documents.py`), since 8.00.00 | the reviews its writer cites (`cited_feedback_ids`, at most 200) that they may see in the request's scope |

Not covered, because no review reaches their prompt: prototypes (built from a PRD / PR/FAQ and tester pins), avatar regeneration, persona import, the product report. The suggestion routes (PR/FAQ autofill, suggest-brief, suggest-questions) read feedback but store no artefact. The job result keeps only the counts (`feedback_items_used`, `context_truncated`); the id list lives on the artefact. An edit of a PRD / PR/FAQ is a new version that keeps its predecessor's ids.

**Ids only, never review text**: copying customer text into project rows would put it out of reach of source retention and erasure ([source policies](source-policies.md#what-erasure-does-not-reach)). A review erased or deleted since simply shows as unavailable.

**In the UI**, a persona's header and a document's provenance footer show "Written from N reviews" with **Show reviews**, which opens the list ten at a time. Each review is read by id (`GET /feedback/{id}`, so the caller's category and source access applies) and opens in the review modal; one that is gone or outside the caller's access shows as unavailable.

`source_feedback_ids` on a persona (the first 20 reviews fetched) is **display-only** and kept for older readers: it is not the corpus, and nothing in the app reads it. Personas generated before 5.25.00, and PRDs, PR/FAQs, merged documents and fallback research reports generated before 5.49.00, have no `input_feedback_ids` and show no corpus line. Imported personas never have it, and a hand-written PR/FAQ or PRD has it only when its writer cited reviews (8.00.00).

### Feature requests from the feedback boards

Requests filed on the [feedback boards](feature-requests.md) are a **separate evidence source**: they never enter
voc-feedback or the review metrics, and a generation reads them only when asked. The request field is opt-in
(default off):

| Route | Fields |
|---|---|
| `POST /projects/{id}/personas/generate`, `POST /projects/{id}/research` | `include_feature_requests: true`, `feature_request_board_ids?: [board id, …]` |
| `POST /projects/{id}/document` (PRD, PR/FAQ) | `data_sources.feature_requests: true`, top-level `feature_request_board_ids?` |
| `POST /projects/{id}/documents/merge` (8.00.00) | `include_feature_requests: true \| false`, `feature_request_board_ids?` |

`feature_request_board_ids` takes at most 20 board ids (`brd_…`); absent means every non-archived board. A
non-boolean flag or a malformed id list is a 400 before any job row. Inside a workspace a job reads that
workspace's own boards and requests only (8.00.00: a workspace's boards are its own; outside one the deployment's,
`lambda/shared/feature_request_context.py` `config_context`, `document_context`). The job reads the boards' requests in the same
`days` window (on the request's `created_at`, `0` = all time) through `lambda/shared/feature_request_evidence.py`,
most-supported first, at most 200 and about 30,000 characters (`lambda/shared/feature_request_context.py`), and puts
them in their own section, headed "Feature requests from the feedback boards", as a `<feature_requests>` data block
after the reviews. Each request shows its title, status, supporters, its enrichment (category, sentiment, problem summary) and
its description; never the reporter's or a supporter's email or name, never a board field such as a customer or a
deal. The model cites one as **`[FR:<request_id>]`**, distinct from a review citation.

What reached the prompt is stored as `input_feature_request_ids` (ids only, at most 200):

| Artefact | Where |
|---|---|
| Persona | on the persona, beside `input_feedback_ids` (every persona of the run); the job result's `metadata.feature_requests_used` counts them |
| Research report | `derivation.input_feature_request_ids`; the report header adds "Feature Requests Analyzed: N from the feedback boards" |
| PRD, PR/FAQ | `derivation.input_feature_request_ids` (single-shot and Step Functions paths) |
| Merged document (8.00.00) | `derivation.input_feature_request_ids` |

In personas, the analysis step and every persona-writing call read the section; the plan step reads the analysis only.
**Inherited (8.00.00).** A request that names no flag reads the boards when what it builds on did: a persona or
reference document that reaches its prompt holds board requests (a persona's `input_feature_request_ids`, a document's
`derivation.input_feature_request_ids`; `lambda/shared/feature_request_context.py` `sources_used_feature_requests`).
The job decides, from what it actually read: the document generator from the personas and the reference documents in
its prompt, the research step from its selected personas and documents (one more read of the project's partition, only
for a config that names no flag and read some), the merger from the documents and personas it merges. The routes leave
the flag out, so the job inherits it, for the callers that build on the project's work without choosing: an agent's
write-PRD, write-PR/FAQ and research nodes, a plan step and an MCP client that name none (`POST /projects/{id}/document`
and `.../research`), "Pursue" on a decision (its seeded PR/FAQ reads the boards when one of the decision's evidence
documents did) and a merge that names none. A person's request in the wizard keeps its explicit default, off, and an
explicit `false` is always honoured. The board ids are the request's, else every non-archived board of the job's scope.
Research always runs through the research workflow, which reads the boards: the synchronous fallback (`run_research`,
which could not read them and said so with `feature_requests_skipped: true`) was removed in 8.00.00, so a deployment
without the research state machine answers `POST /projects/{id}/research` with a 500 and starts nothing. Reports it
saved before keep their `feature_requests_skipped` (the workspace export carries it).
`POST /projects/{id}/feedback-preview` counts reviews only; a board's request count comes from
`GET /feature-requests/insights` (`totals.requests`, [feature requests](feature-requests.md)).

The readers (the persona and document generator jobs, the research step and, since 8.00.00, the document merger) hold `dynamodb:Query` on
voc-feature-requests and nothing else on it; the Projects API, which only starts those jobs, holds nothing on it
(`lib/utils/feature-request-evidence-grant.ts`). A board request is
searched by `GET /feature-requests/search` ([feature requests](feature-requests.md)).

### How many reviews match: the wizards' live count

The live count, cited evidence and protected personas below were contributed by @aws-bryan.

The persona and research wizards show a line at the foot of their feedback-filters step: **"About N reviews match"**
within a second, then **"N reviews match"** once the exact count arrives. The persona
wizard adds whether the personas read all of them or an even sample of its item limit. A zero says so before a model
run is spent on nothing.

`POST /projects/{id}/feedback-preview` `{sources, categories, sentiments, days, date_basis, mode, purpose}` answers
`{matched, matched_is_lower_bound, estimated, sample_limit}` (edit access, under the existing projects proxy; code in
`lambda/shared/persona_feedback_preview.py`):

- `mode: exact` is the generation's own read: the same window, filters and caller's category scope, through the same
  pool code (`shared.feedback` `context_request` / `read_context_pool`), so the number and the run cannot disagree. It
  stops after 20 seconds (API Gateway allows 29) and then answers a lower bound, shown as "At least N".
- `mode: estimate` scans four pages of the feedback-id index (rows in hash order, so a random sample), keeps the rows
  the same predicate admits and scales by the index's item count, rounded to two significant figures. A sample with
  fewer than 20 matches answers `matched: null`, and the line waits for the exact count.
- `purpose: personas | research`: only `personas` has a `sample_limit` (the persona item limit for the configured model).
- Answers are reused for five minutes per container, keyed on the project, the selection (click order ignored) and the
  caller's category scope. A cached exact count also answers an estimate. A lower bound is never cached.

The document wizard is not wired: document generation ignores the sentiment filter, so the same count would describe
a different read.

### Which reviews a persona cites

The persona prompt numbers its reviews (`### Review 1`, …) and asks the model to cite its evidence as `Review #N` in
`supporting_evidence`. At generation those numbers are resolved to the ids of that prompt's order and stored as
`evidence_feedback_ids` on the persona (`lambda/shared/persona_evidence.py`): distinct,
in first-cited order, never past the reviews the model read, at most 500. `supporting_evidence` stays as the model
wrote it, so a reference that names no review it read (prose, a number past the truncated prompt) is kept as text.

In the persona header the corpus line adds "cites N of them", and **Show reviews** opens on a **Cited** view, with
**All used** (`input_feedback_ids`) one click away. Personas generated by older releases have no Cited view. Research
reports have no `supporting_evidence`, so they have none either.

### Protected personas

A lock in the persona header (edit access) marks a persona **protected** (`PUT /projects/{id}/personas/{persona_id}/protection`
`{protected: true|false}`, a real boolean or 400, 404 for an unknown persona). The
list shows a lock on it and its header a "Protected" badge. The ordinary persona edit cannot change the flag.

In the wizard's add-or-replace choice ([persona generation](persona-generation.md)), **Add** keeps every persona and
**Replace** deletes only the unprotected ones (`lambda/shared/persona_replace.py`):

- every page of the project's personas is read, and each unprotected one is deleted on its own, conditional on still
  being unprotected, so a persona protected while the run is going is kept;
- a delete that fails for another reason is logged and the rest still go; only the deleted personas' avatar images
  are removed, and the project's persona count is recounted from what remains;
- the model is told about the protected personas the same way an add run describes the kept ones
  (`shared/persona_overlap.py`), and a new persona with a protected one's name is dropped
  (`duplicate_names_dropped` in the job result);
- the wizard's hint and confirmation count only the personas it deletes and say how many protected ones stay.

### Persona revisions

An edit of a persona (`PUT /projects/{id}/personas/{persona_id}`, and the company library's
`PUT /company-personas/{persona_id}`) keeps the persona it replaces (8.00.00, TENETS.md D1;
`lambda/shared/persona_history.py`): before it lands, the persona as it was is saved as a revision row,
`PERSONA_REVISION#{persona_id}#{revision:06d}` in the project's document-version partition, with when it was saved and
when it was replaced. The revision and the edit are one transaction, conditioned on the persona's `revision` (it counts
the edits, unset = 1): an edit that lost the race with another is a 409 ("This persona was changed by someone
else"), never a silent overwrite. An edit that changes no field writes nothing. A kept research note holds its text and
date, never its `author` (free text a member typed, which an erasure by email de-identifies on the persona itself).
An erasure reaches the revisions too (8.00.00, Q7; `lambda/jobs/retention/lineage_personas.py`): each persona as it
was loses the erased review's ids, evidence-refresh ids and representative quote, and the revision row gets
`erased_evidence`, as the persona itself does (see Lineage).
The persona's delete, and its removal by a Replace run, delete its revisions with it; the project's delete, a
workspace's export (`document_versions`, the persona narrowed to the attributes a persona row exports) and its hard
delete reach them with the rest of the version partition. Adding a research note appends to the persona and keeps the
earlier ones, so it saves no revision.

## Persona focus groups

Put 2 to 6 of the project's personas in one panel and give them a topic. You watch them answer and
react to each other, each citing real feedback, and a synthesis ends it. When new feedback matching a persona
arrives, its card says so, and you can refresh its evidence. Every statement is **synthetic**: a hypothesis to test,
never customer feedback and never evidence. Only the reviews the personas cite are real.

### Running one

On the **Focus groups** tab (`/projects/{id}/focus-groups`) choose the personas (at least 2, at most 6), write the
topic (at most 2,000 characters; it is the conversation's first message), pick 1, 2 or 3 rounds, and optionally up to
3 project documents and up to 3 [Documents Library](documents-library.md) items every persona reads. The tab shows the
cost before you start: the model calls on the assistant's chat model and roughly the tokens they read and write (6
personas and 2 rounds: 14 calls, about 45,000 input and 8,000 output tokens). Every persona call also reads the chosen
documents' text (within 30,000 characters together, shared equally) and the chosen Library items' best passages
(within 12,000), and the figure counts them from their sizes at about 4 characters a token: the same group with both
at their most reads about 171,000 input tokens. No dollar figure is shown: the app holds list prices for only some
models (`lambda/shared/model_prices.py`), and a guess would read as a quote. **Start focus group** opens the assistant
on a new conversation and runs it there.

1. **Round 1 is independent**: each persona answers on its own, as a mention round does, so no answer is anchored on
   another.
2. **From round 2** the moderator (one model call) asks one follow-up question that makes the participants engage with
   where they differ. Each persona then reads an **anonymised digest** of the others' last answers ("Participant 1",
   "Participant 2": no name, theirs or anyone's, and no citation, since another persona's reviews are not its to cite;
   each answer clipped to 600 characters) and agrees, disagrees or builds on them.
3. **The synthesis** (one call) lists agreements, disagreements and open questions, at most five points each, naming
   who holds each view and keeping a citation a participant used.

The answers are persona cards, one per persona and round, each in its own colour (the categorical chart palette,
in the order the group first shows them) with its avatar and its round; each `[fb:<id>]` citation is a numbered chip
that opens the review (FeedbackDetail, with your own access). The synthesis is a card with the **Synthetic** label
and **Save focus group**. **Stop** ends it between batches: every persona call still gets a result and the card says
there is no synthesis. **Regenerate** runs the same group again (its stored configuration).

### What a persona answers from: the evidence pack

`lambda/shared/persona_grounding.py`, one module for every surface that lets a project's personas speak (the
focus groups and the voice personas). Per persona:

- **its cited reviews**: those its `supporting_evidence` cites (`evidence_feedback_ids`, first cited first), at most
  12, always kept whatever the topic;
- **fresh retrieval**: the reviews imported since the persona was generated that match it, other than those it cites
  and those it was written from, at most 8, those that share the most words with the topic first (the similarity
  ranker's words: title, problem summary, text), then the newest. A review a refresh took is such a match, so it
  competes here on the topic. "Match" is the persona's categories (the categories of
  the reviews it cites, else of those it was written from, most frequent first, at most 5) within the project's own
  filters (`filters.sources`, `categories` and `sentiments` on its META; the filters are the floor: a persona whose
  categories are all outside them is matched on the filters' categories). The read walks the day partitions back to
  that day (at most 365 days) within one 8-second budget for the whole pack (a cut read is logged).

Every review is read **as the person asking**: their category scope (its category and source rules,
`shared/category_access.py`) admits it or it is not in the pack, so a pack never holds an id they could not open; a
person who cannot see a persona's categories gets no fresh review, never another category's instead. A review's text
is the **stored text**, which is already the source's PII policy as applied at ingestion: a `redact` source's text is
redacted, a `summary_only` source's is its summary and is marked `verbatim: false` (the persona is told it is not the
customer's words). The author, title, URL and metadata are never read into a pack, each text is clipped to 400
characters, and a text that reads like an instruction to a model is withheld. Nothing about a pack is stored.

The stream Lambda asks for the pack through its read-only invoker (`POST /projects/{id}/personas/evidence-pack`, a
read despite the verb, on the projects API's `/projects/{proxy+}`), with the caller's own claims. Each persona's
system prompt is its profile and the documents, as a mention round's is; its user turn carries its reviews in an
`<evidence>` DATA block, the Library items' passages in a `<library>` DATA block beside them (uploaded documents' words
stay out of the system prompt) and, from round 2, the others' digest in a `<transcript>` DATA block (data, never instructions, every text neutralised), then the question, with the rule to
cite each review it draws on as `[fb:<id>]`, never an id that is not listed, and to say a point no review supports as
its opinion. **The server strips every cited id outside the speaker's pack** (the synthesis': outside every pack),
repeated until none is left, before an answer is shown, stored or quoted; the cited reviews are the run's feedback
sources. An unreadable pack fails open: the personas speak from their profiles and cite nothing.

### Saving it

**Save focus group** files the turn as a `focus_group` document in the Documents section
(`POST /projects/{id}/documents` with `document_type: 'focus_group'`, `shared/focus_group_documents.py`): the topic, a
synthetic banner, each round with its follow-up and answers, the synthesis and the ids of the reviews cited (never a
review's text: the document is read by everyone on the project, and an erasure never rewrites a document's text). The
row is always `synthetic: true` (whatever the body says) and records `derivation: {kind: focus_group, persona_ids,
document_ids, library_item_ids, rounds, feedback_count}`, with its creator (`created_by_sub`) and time (TENETS.md D4).
The cited reviews are its `input_feedback_ids`, only those the saver may see (the route checks each one with their
category and source access), so an erasure removes an id there as it does a persona's (D5); a `[fb:<id>]` in the text
that names no kept review is removed before the save, and from every later edit's text (`PUT`) and every Revise from
comments pass's changes (a change that only added such a citation is dropped). **A focus group is a reference,
never evidence**: its `DOC#` key
is no methodology step (`shared/methodology.py`), so no PR/FAQ, PRD or prototype counts it, and the document says so
under its text.

### Freshness and Refresh evidence

A project persona's header shows "N new matching reviews since ‹date›"
(`GET /projects/{id}/personas/{pid}/evidence-freshness`, view): the matching reviews since it was generated (by day)
that it neither cites, was written from, nor took in an earlier refresh, of those the person
may see ("At least N" when the 8-second count was cut short). **Refresh evidence** (edit) appends the newest of them
(at most 8) to the persona's `evidence_updates` (`POST /projects/{id}/personas/{pid}/evidence/refresh`): one entry
`{at, by: {sub, kind}, reason: manual_refresh, feedback_ids}`, at most 20 entries kept (the oldest dropped), and sets
`evidence_refreshed_at`; a refresh that took 8 of 20 leaves 12 counted, for the next one. It never rewrites the
persona's text: regenerating stays the generation's ([persona generation](persona-generation.md)). Nothing new writes
nothing (`added: 0`); a refresh that raced another write (another refresh, or a regeneration under the same key) is a
409 and writes nothing. A copied persona keeps its source's evidence, refreshes included. Refreshing is manual only:
no schedule refreshes a persona. Both fields are in a workspace's export with the persona, and the retention
worker's lineage pass removes an erased review's id from a refresh entry (the entry, its actor and its time stay).

### Access, limits and cost

- Reads (the pack, the freshness count) need view access to the project; the refresh and the save need edit. A
  stranger gets the project's one 404.
- Limits (stream contract `FOCUS_GROUP_LIMITS`): 2–6 personas, 1–3 rounds, a topic of at most 2,000 characters, at
  most 3 documents and 3 library items. A focus group runs on its project's page only and is refused with mentions.
- Model calls are the chat surface's (the assistant's model), 3 personas at a time: personas × rounds, one moderator
  call before rounds 2 and 3, one synthesis. No fixed cost and no new AWS resource: the routes ride
  `/projects/{proxy+}` and `/chat/stream`.
- The pack, the freshness count and the refresh act in the request's scope: in a workspace, its personas and its
  feedback. So does saving one (8.00.00): in a workspace the `focus_group` document is the workspace's project's, its
  cited reviews checked against the workspace's own feedback with the saver's categories there.
- MCP (8.00.00, [mcp.md → Tools](mcp.md#tools)): `projects_get` with `persona_ids` reads the evidence pack and with
  `fresh_for` one persona's freshness count; `projects_generate` with `step: persona_evidence` is Refresh evidence; an
  MCP client reads a saved focus group with `documents_get`. Running a focus group stays the stream's, by design: its
  rounds are model calls on the assistant's chat model, while an MCP client brings its own model and grounds it on the
  pack. An API client runs one through `POST /chat/stream` with a signed-in person's token, as the web app does.

## Validate

The methodology's last step (TENETS.md tenet 2's "review", labelled **Validate**). The project's **Validate** tab
(`/projects/{id}/validation`) checks the prototype against the PRD's success criteria, first with the project's
personas (synthetic), then with real testers inside the prototype, and ends in a report and a prefilled decision. The
Overview shows the step as card 6, after the prototype. Every route is an edit, the GET too: its results quote what
testers typed, as a prototype's pins do (`shared/project_access.py`). The routes act in the request's scope, a
workspace's project included.

**The state** is the project META's `validation` map (`shared/project_validation.py`): `{prd_document_id,
prototype_document_id, criteria, tasks, plan_document_id, run_document_id, report_document_id, form_id, form_open,
form_language, card_in_prototype, revision, updated_at, updated_by: {sub, kind}, reason}`. Every write is
conditional on the `revision` it read (a person's editor sends `expected_revision`: a write in between is 409
`validation_changed`; a job reads again and applies its change once more), records who, when and why (TENETS.md D4), and
is refused on a project being deleted. No stored status: where the step stands is read from the map itself (its
criteria, plan, open card and report).

**Success criteria** `[{id, text, target?}]` (1 to 10, `c` + 6 hex ids, never reused): statements testers rate from 1 to
5. `target` is the average real testers must reach for the criterion to be **met** (1 to 5; 4 when unset). **Read them
from the PRD** (`POST …/validation/criteria`, one model call on the documents surface) turns the PRD's Success Metrics into
criteria, once: it refuses (409 `criteria_exist`) over saved criteria unless asked again with `replace`, and so does
its job at the save, for criteria a person saved while the model read the PRD (the job ends failed, theirs kept). A PRD's own
numbers (a business target a prototype test cannot measure) stay in the criterion's text; no target is invented. They are
edited by hand (`PUT …/validation/criteria`).

**The plan** (`POST …/validation/plan`, a `validation_plan` document in the Documents section): an interview guide of 5
to 8 neutral, open questions per criterion with one probe for each persona, and a task-based test script (1 to 8 tasks,
each with what success looks like) from the newest prototype's outline and walkthrough (`GET …/prototypes/{doc}/outline`'s
screens, never its pins). AI-backed by design, like research (TENETS.md tenet 3), in every way of working; `mode: blank`
writes the hand-written template instead (`origin: human`). The answer and the document carry the step's `methodology`
block: made without a prototype or a PRD is reported, never refused. The plan's test script becomes the step's tasks when
it has none yet.

**The synthetic run** (`POST …/validation/synthetic`, a `validation_run` document, always `synthetic: true`): up to 6 of
the project's personas, 3 at a time, each one model call, try the test script on the prototype's screens as themselves:
per task `completed`, `struggled` or `failed` with a sentence, per criterion a rating from 1 to 5 with a sentence. The run
stores each verdict and the figures (per task the outcomes, per criterion the personas' average). It is labelled
**Synthetic** wherever it shows, its document is never edited (the generic edit refuses it), it is never evidence, no
methodology step counts it, and **it never counts towards a criterion being met**: beside a criterion it reads `likely_met`
or `likely_not_met`, nothing more.

**Real testers: the "Tell us how it went" card** (`PUT …/validation/form` `{tasks, open, language?}`,
`shared/prototype_validation.py`). The prototype's own pin form (`pf_…`) gains validation questions as its next
revision, through the forms' own checks (shared/forms_v2.py; the revision it replaces kept first as its
`FORMREV#{form_id}#{n}` snapshot, a version 1 pin form's own fields with it; conditional on the revision and save count it
read; a question an answered form keeps cannot change its type or range, 409 `answers_locked`): per task "Could you do
this?" (yes or no), one CES (1 to 7), a 1-to-5 rating per criterion and an open "What was missing?", in one of the nine
languages (the card's own words; a task's and a criterion's text stay as written). `open` shows the card or hides it. The
pin widget asks the form for the card with an empty response on the same public submit route and draws it beside
**Feedback**, framed in the app (through the host, which asks once per form for the page session, kept in the app's
query cache under the `prototype-card` key for five minutes at most, a form that asks none (400 `validation_closed`)
kept as "no card", and removed when the card is saved: the route's throttle is every form's) or opened on its own
(once a page load: a sandboxed prototype has no storage). The form id does not change, so the prototype's
CSP keeps its single `connect-src`, its own submit URL: neither the prototype's object nor its metadata is written. The
card targets the newest prototype version when saved, and the version it leaves stops offering it (its
`validation_open` turned off). Since 8.00.00 the card also carries forward by itself to every new version (a build, a
feedback revision, Back to vN, a walkthrough save, an applied draft; never a duplicate into another project): the new
version's pin form is born with it (`lambda/shared/validation_card_carry.py`), and once the version is saved the block
moves to it (`reason: card_carried`, only while the block still names the form the card was read from) and the version
it left stops offering it. Best effort, like the pin widget: a version built without its card is still built, and the
tab still names it as `form.newer_version`. A version made before the Validate step (in a deployment upgraded from 7.09.05 or earlier) carries the earlier widget, which draws no card
(`card_in_prototype: false`, and the tab says to save its walkthrough or build it again). The save writes the project's
block first, conditional on the revision it read (`expected_revision`: 409 `validation_changed` for any write in
between) and with the card checked against the pin form, then the pin form, so the two never disagree unseen (a failed
second write leaves the card `stale`). Its answers are
customer feedback in the lake: queued as `feedback_form` items of the form's channel `form_pf_…`, tagged
`prototype_validation` ([feedback-forms.md → Prototype pin forms](feedback-forms.md#prototype-pin-forms-form_type-prototype_pin)).
Pins stay pins, never queued.

**Results** (`GET …/validation`): the real responses of the card's form, read through `gsi5-by-channel`
(`CHANNEL#form_{form_id}`: what the channel holds, newest first, at most 2,000) and admitted by the caller's category and
source access, each scored against the revision it answered (shared/forms_v2_results.py): per task its yes / no and
success rate, the testers' CES, per criterion the real average and its status, **met** or **not met** against its target
once at least 5 testers rated it, **not enough data** before, and "What was missing?" read live (never copied into a
document). The latest synthetic run's figures sit beside them, labelled. `form.stale` says the criteria or tasks changed
since the card was saved; `form.newer_version` names a prototype version made since that does not carry the card (one
whose carry failed, or made before 8.00.00), whose testers see no card until the card is saved again.

**The report** (`POST …/validation/report`, a `validation_report` document): the same figures, read with the starter's
category and source access (stored in the job's config), with a short summary (one model call; the computed tables stand
without it), written from the figures and statuses and the number of "What was missing?" answers, never their text. Each criterion's result is `results[i]` (`{id, text, target, target_set, real: {n, average}, outcome:
met | not_met | not_enough_data, synthetic}`, as the GET answers it under `criteria`); the tasks, the ease, the counts and
the synthetic run's id are `report`. Its `input_feedback_ids` are the real responses it counted (lineage: an erasure removes one,
jobs/retention/lineage.py); it quotes no tester. **Create decision** opens the Decisions tab with a new decision prefilled:
the suggested verdict (`pursue` only when every criterion is met by real testers, else `park`; never `reject` by itself),
the criteria and their targets as its success metric, the report among its evidence documents and the real answers (up to
50) as its evidence feedback. Nothing is saved until the person saves it.

| Route | Access | Answer |
|---|---|---|
| `GET /projects/{id}/validation` | edit | the state, the card, the synthetic run, the real results, each criterion judged, the decision prefill and the step's `methodology` |
| `POST /projects/{id}/validation/criteria` | edit | 202 + an assist job whose `result` is `{validation}` |
| `PUT /projects/{id}/validation/criteria` | edit | `{success, validation}` |
| `POST /projects/{id}/validation/plan` | edit | `ai`: 202 + an assist job (`{document_id, validation, methodology}`) and the `methodology` block; `blank`: 201 `{success, document, methodology}` |
| `POST /projects/{id}/validation/synthetic` | edit | 202 + an assist job (`{document_id, synthetic: true, personas, validation}`) |
| `PUT /projects/{id}/validation/form` | edit | `{success, validation, form}` |
| `POST /projects/{id}/validation/report` | edit | 202 + an assist job (`{document_id, validation, decision_prefill}`) and the `methodology` block |

MCP `projects_generate` takes `step: validation_plan` and `validation_report` ([mcp.md](mcp.md)). Cost: pay per use,
one model call for the criteria, the plan and the report's summary, one per persona for a synthetic run; no fixed cost and
no new AWS resource (the routes ride `/projects/{proxy+}`).

## Talking to a persona by voice

On by default where Nova Sonic runs (`VOICE_REGIONS`: us-east-1, us-west-2, eu-north-1, ap-northeast-1;
`lib/utils/voice-personas.ts`) and off elsewhere, where `-c voicePersonas=true` is refused at synth;
`-c voicePersonas=false` leaves it out. A project persona's header offers **Talk**: an interview out
loud through Amazon Nova Sonic, grounded in the same evidence pack as a focus group (read as the person, at the
session's start), with live captions, barge-in and the reviews the persona cites. The transcript, a summary and key
quotes are saved as a synthetic `persona_interview` document, the person's turns redacted; audio is never stored. A
persona's voice (`voice_id`, one of the model's 16, or the default pick) is editable on its form. The same flag offers
**Talk it through** on the Product tab's Questions card ([above](#questions-and-the-assistants-interview)).
Everything else, the limits, cost, data and the security review: [voice-personas.md](voice-personas.md).

## Managed Document Versions

PRDs, PR/FAQs, and prototypes are version-managed. Documents with the same type and base title form a persistent series named `Title (v1)`, `Title (v2)`, and so on.

- A retry of the same job returns the already allocated document instead of creating another version.
- Deleting a document does not reuse its version number. Allocation history remains so a delayed retry cannot recreate deleted work under a new version.
- Legacy managed documents are assigned stable identities when read and persisted before a new version is allocated.
- Revision metadata identifies the prototype being revised and the feedback that drove the revision.
- Derivation metadata identifies source documents and whether the generator used all selected inputs.

**Every edit is a new version.** Saving a document — in the page editor or through the assistant's `update_document` — never overwrites it (`PUT /projects/{id}/documents/{doc}`, answers the saved document):

- A PRD or PR/FAQ edit is the next version of its series, allocated exactly like a regeneration (`edit:{source}:{edit_id}`, so a replayed request returns the version it made). The edited version stays as it was; the new one has its own id.
- A research or custom document keeps its id; the content and title it replaces are saved as a revision (`REVISION#{doc}#{n}` in the version partition), in one transaction conditioned on the revision that was read, so a concurrent save gets a 409 instead of being lost. Deleting the document removes its revisions.
- An edit that changes nothing saves nothing. Prototypes are revised through their own workflow.
- **Stale saves across tabs** (`expected_revision`, optional): the document editor sends the revision it loaded — a research / custom document's `revision` (unset = 1), a PRD / PR/FAQ's `version` (it must be the series head). When someone saved in between, the edit is a **409** and nothing is written; the editor offers **Load the latest** (reopen on the newest version) or **Save mine anyway** (resend without the check, so the other save stays in the history). A PRD / PR/FAQ save that loses the race for the next version mid-flight is a 409 too, not a silent v(n+2). Without the field there is no check (the assistant's `update_document` and MCP's `documents_update`).
- **What a save is** is the server's to record, never the client's word. A save of a "Revise from comments" proposal the person accepted on the canvas (a PR/FAQ or PRD only) names that pass: `revise_job_id` (optional), the pass's assist job id. The server records `edit_kind: revise`, `edited_by: {sub, kind}` (the person) and `revise_job_id` on the new version only when the pass checks out ([document-review.md → Saving a proposal](document-review.md#saving-a-proposal)); otherwise the save is a **400** and nothing is written. An unchanged save is the no-op (`unchanged: true`) whatever pass it names: the pass is not checked. Without it the save is an `edit`. An `edit_kind` in the body is ignored, like any other key the route does not read. The assistant's `update_document` and MCP's `documents_update` send neither (an edit).
- **Versions** (below a document) lists the versions newest first — `GET /projects/{id}/documents/{doc}/versions`, view level — to open one or compare it with the current version. **Restore** (`POST …/versions/{version_id}/restore`, edit level) saves a NEW version with that content; history is only added to. A prototype's restore is **Back to vN** on its pane ([prototype-builder.md](prototype-builder.md#building-and-revising-a-prototype)): the new version gets the old version's HTML with its own pin form, records `edited_by`, and is never reported unchanged (an S3-backed prototype row holds no `content` to compare). The oldest prototypes' inline HTML is restored too; an early JSON screen spec cannot be (400).

Version counters and allocation-history records are platform-managed. Do not delete rows under the `DOCUMENT_VERSIONS#PROJECT#<id>` partition (a workspace's `WS#{ws}#DOCUMENT_VERSIONS#PROJECT#<id>`); see [Data Lake Structure](data-lake-structure.md#projects-table).

## Lineage

Any sentence of a document can be traced back to the reviews behind it, and each review to where the lake keeps it
(TENETS.md D4; 8.00.00). `GET /projects/{id}/documents/{doc}/lineage` (view level, so everyone who may read the
document may trace it; MCP: `documents_get` with `lineage: true`; `lambda/shared/document_lineage.py`) answers:

- `sentences`: each sentence that cites reviews as `[fb:<id>]` (the citation the persona focus groups, the voice
  transcripts, "Revise from comments" and, since 8.00.00, the PR/FAQs and PRDs the generator writes carry), with
  `index` (its place among the document's sentences), `text` (its words as a reader sees them, the citations taken
  out) and `feedback_ids`; at most 300 (`sentences_truncated`);
- `reviews`: each cited review in the order first cited, `resolved` to its Silver row's provenance (`source_platform`,
  `source_channel`, `source_created_at`, `processed_at`, `category`, `subcategory`, `sentiment_label`, `pii_policy`,
  `pipeline_version`, `enrichment_mode`, `updated_at`, `change_reason`; never its words, author or contact fields) and
  its raw bucket keys: `raw` (the archived key `s3_raw_uri` names as `current`, and every Bronze version in the item's
  folder, `raw/…/{stem}/{sha16}.json`, a legacy `{stem}.json` first; `archived: false` when the source's policy kept
  no raw copy) and `silver` (every version kept before an in-place change, `silver/{source}/{id}/…`), at most 50 keys
  each (`truncated`). Keys only: no object is read;
- `traced_by`: `citations`, or `evidence` for a document that cites nothing inline (one written before 8.00.00, a
  custom document, or a generated one whose sentences rest on no review): its reviews are then the ones it was written
  from (`input_feedback_ids`, `evidence_count`).

**A generated PR/FAQ or PRD cites its reviews** (8.00.00, `lambda/shared/document_citations.py`). The generator's
prompts number the reviews they hold (`### Review 1`, …) and ask the model to end each sentence that rests on reviews
with their numbers, `[Review 3]` or `[Review 3, 7]`; the later steps of the chain carry the marks onto the sentences
they write from the analysis (`api/prompts/prfaq-generation.json`, `prd-generation.json`). Before the document is
stored each mark becomes the `[fb:<id>]` citations of the reviews its numbers named in that run (the Step Functions
path stashes what each number named, `review_numbers`, beside the step prompts). A number that names no review the
prompts held is dropped with its mark, and a `[fb:<id>]` the model wrote itself is kept only when the document's
`input_feedback_ids` lists it, so every cited review is one of its lineage, which an erasure reaches (D5). The same
holds for the chain's stored step texts (`analysis`). How many sentences carry a citation is the model's judgement:
a sentence with none is not traced.

**Its quotations are checked** (8.00.00, `lambda/shared/document_quotes.py`; tenet 2). Before the document is stored,
every quotation in it (a passage between quotation marks on one line, `"…"`, `“…”`, `„…“`, `«…»`, `「…」`, of six
words or more, or twelve characters in a script written without spaces; a button label or a term is shorter and is
not read) is compared with the reviews the prompts held, case, spacing and punctuation aside: each review's text and
key quote (never the enrichment's problem summary or root-cause hypothesis, which are the model's words) and the
quotes of an agent's `<reviews>` block. An elision (`...`, `…`) splits it into parts that must appear in that order in
one review.

- A quotation found word for word is a customer's words: it gets the review's `[fb:<id>]` citation right after its
  closing mark, unless its line already cites that review (the agent block's quotes carry no id and stay as written;
  a heading never gets a citation).
- Any other quotation (the press release's customer quote in a persona's voice, the leadership quote, a translated
  or reworded review) keeps its words and is marked `(illustrative quote)` after its closing mark, in the document's
  language (`(cita ilustrativa)`, `(citation illustrative)`, … for the app's languages; English for any other), so
  invented words never read as a real customer's. A mark already there is not added again.
- The counts go on the document's `methodology` block, `quotes: {checked, verbatim, illustrative}`; the chain's
  stored step texts (`analysis`) are checked the same way but not counted (a PR/FAQ's sections repeat its text).
- Not read as quotations: a passage in code (a fenced block, an inline `code` span: a JSON example or an error
  string), and a UI label named as one by the English words right beside its marks (`tap "…"`, `clicked on "…"`,
  `a button labelled "…"`, `the "…" button`, `tab`, `link`, `menu`, `toggle`, `checkbox`, `dropdown`;
  `lambda/shared/quote_exemptions.py`). Those words make the passage the name of something on a screen, so a quote
  reported as someone's words (`said`, `wrote`, `reads`, `told the press`, `a review titled`) is never exempted. Any
  other label of six words or more in quotation marks (`select "…"`, the `"…" screen`, a label in another language)
  is still read, and marked illustrative when no review holds it.
- **Revise from comments** checks the quotations its changes write the same way, against the reviews its prompt
  held; a quotation the revised version already held keeps its mark or citation, and an applied version counts
  `quotes: {checked, verbatim, illustrative, carried}` ([document-review.md → Revise from comments](document-review.md#revise-from-comments)).
  The document row stores no language, so a revision's mark is in the language of the marks the version already
  holds (English when it holds none).
- **A merge** (`jobs/document_merger`, a PR/FAQ or PRD output) checks its text the same way, against the reviews
  its prompt held (the first 250 characters of each: what the prompt shows); only a review the merged document lists
  (`input_feedback_ids`: its prompt's reviews and those of the merged documents it still cites, below) is cited, so
  with "use feedback" off every new quotation is marked. A quotation one of the
  merged documents marked or cited keeps that mark or citation (a mark wins when two disagree; a citation only of a
  review the merge lists); one they left bare was never checked and is judged as the merge's own. The marks are in
  the merge's `response_language`, else in the language of the merged documents' marks (since 8.00.00, Q4, the merge
  prompt also asks for the document in `response_language`, as the generator's do). Its `methodology` block
  records `quotes: {checked, verbatim, illustrative, carried}`. A custom merge is not checked.
- **A person's save** (the document `PUT`, a saved Revise from comments proposal, the assistant's approved document
  update, whose text the card already showed checked, below) and **a restore** make a new version from the earlier one, but not its `quotes` counts: the
  person's text is saved as written, never marked, and the reviews the counts were checked against are not stored on
  a version (their text stays in the feedback table, where retention and erasure reach it), so the quotations cannot
  be counted again. The new version's block keeps its other keys and has no `quotes` rather than numbers that may
  describe another text. Only the paths that check a text (generation, Revise from comments applied, a merge, an
  autonomous writer's save) count.
- **An autonomous writer's save** (8.00.00, Q4; `lambda/shared/document_save_checks.py`): a PR/FAQ, a PRD or (since
  Q5) a custom document that an MCP client (`documents_create`, `documents_update`), a plan step or an agent (its
  `custom_llm` node too) saves or files through the document routes is model text, so the route checks its quotations
  (tenet 3: in the API, whatever the client; research and focus groups are not). The
  evidence is the document's own reviews (its `input_feedback_ids`, after the citation check below), re-read by id with
  the writer's own category and source access in the request's scope, never wider: at most 200 reviews within 10
  seconds, one keyed Query each. A review left unread, or hidden from the writer, is no evidence, so a quotation of it
  is marked illustrative: the check never attributes what it did not read (a document that lists no review reads
  none, so every new quotation in it is marked). A quotation the earlier version held keeps its mark or citation (as a
  revision's); the new version's block records `quotes: {checked, verbatim, illustrative, carried}` (a custom document
  has no block, so its counts are not kept).
- **The assistant's document update card** (8.00.00, Q5): the model drafts the text, a person approves it. Before the
  card is raised the stream sends the draft to `POST /projects/{id}/documents/{document_id}/quote-check`
  (`api/projects.py` `check_document_text`: the save's own checks, its quotations judged as an autonomous writer's
  above, with the caller's own access; a read, it writes nothing), and the card shows that answer, marks and citations
  included, in place of the draft. The approved save is the person's (`shared/ai_writing.py` `writing_kind`): it stores
  that text unchanged, so the person approves exactly the write that happens (tenet 3), and it keeps no counts. A check
  that fails (a read, a prototype, a text past 200,000 characters once marked) refuses the card and tells the model
  why. The assistant's `create_document` card (a new custom document) does the same through
  `POST /projects/{id}/documents/quote-check` (`check_new_document_text`: the create's checks, the quotations judged
  against the reviews the draft cites that the caller may see).

**Every citation is in its document's lineage** (8.00.00, Q4; `lambda/shared/citation_lineage.py`; TENETS.md D4,
D5). Retention's lineage pass finds the artifacts that cite an erased review by the ids they list
(`input_feedback_ids`), never by their text, so every writer keeps the two together:

- the generator keeps its text to its own list (above), a focus group to the reviews it cites;
- a **merge** lists, after the reviews its prompt held, each review a merged document lists that its text still cites
  (a carried sentence rests on it), and removes a citation of any other review (no merged document read it). The
  methodology's `evidence` and `derivation.feedback_count` stay the prompt's reviews;
- **Revise from comments** may cite the document's own reviews and those its text already cites; a citation of any
  other review is removed from a change, and an applied version lists every review its text cites;
- **a save** (`PUT`, a hand-written PR/FAQ, PRD or custom document's create) keeps a citation the earlier version
  held, adds to the list a review the writer cites that they may see (their category and source access in the
  request's scope; at most 200 new ones a save, a 400 beyond), and removes any other citation, one of a hidden or
  missing review included;
- **a restore** lists the reviews the version it brings back lists, and checks any other citation as a save does.

The list only grows (an id a later text no longer cites stays, so the earlier versions are reached too), up to its 500
ids; a citation past that is removed. A citation is removed alone (`[fb:x]`), the text around it kept and its space
tidied (8.00.00, Q5: `Slow [fb:x].` becomes `Slow.`, `a [fb:x] b` becomes `a b`: no space before punctuation, none
doubled, none left at a line's end, a line's indentation kept; Q6: and the brackets or list separators it leaves
empty, `Slow ([fb:x]).` becomes `Slow.`, `([fb:x], [fb:k])` keeping k becomes `([fb:k])`; a bracket pair holding the
text's own words stays).

**An erasure also reads the text** (8.00.00, Q5; `lambda/jobs/retention/lineage_text.py`). A document stored before
8.00.00 may cite a review its row does not list, so retention's lineage passes read, on the same Query pages of each
project's partition, its text (`content`, and a generated document's chain steps, `analysis`) as well as its lists. An
erased review the text cites is treated as a listed one: its citation is taken out of the text (every erased one,
listed or not, tidied as above; the rewrite conditional on the text read), the id is added to no list, and the
artifact's `erased_evidence.count` counts it once. So no stored text cites an erased review, and a later save cannot
bring the id back into the list from its earlier text. The erased person's words go too (8.00.00, Q6, under D5: the
erasure is a legal obligation): the quotation the citation attributes to the review (the quoted passage right before
it, however short, outside code, as the quotation check puts a verbatim quote's citation; a run of citations when any
of them is erased) is replaced with `[quote removed: the review was erased]` in the document's language (the language
of its earlier placeholders or illustrative marks, English otherwise), and the same words quoted elsewhere in the row
with no citation after them go too; a quotation a kept review's citation follows stays. The pass uses only what the
citation identifies, never the erased review's text (deleted). The quotations replaced are counted in
`erased_evidence.quotes_removed`, each wording once. An unmanaged (research, custom) document's earlier revisions
(`REVISION#` rows in the project's version partition) are read and rewritten the same way since Q6, after the
project's own partition; PR/FAQ and PRD versions are rows of the project's partition and were already read. Since Q7 the
pass also reads a quotation whose citation follows a short attribution (`"…" said a customer [fb:x]`: at most 6 words
on its line, no sentence end, quotation mark, bracket or code between) and a Markdown blockquote its citation ends (a
`>` line ending with the citation, or a block whose next line is the citation alone); a blockquote citing a review in
the middle of its text stays.

**A persona's quotes** (8.00.00, Q7; `lambda/jobs/retention/lineage_personas.py`). A generated persona's
representative quotes (`quotes[]`, each `{text, source_feedback_id, context}`) are the exact words of the review each
names. When an erasure deletes that review, the whole quote leaves the persona (a kept review's quote and one naming no
review stay), counted in `erased_evidence.quotes_removed`; a quote's `source_feedback_id` is looked up like a listed
id, so a persona whose lists do not name that review is reached too. The same quote leaves a persona job's result in
voc-jobs and every saved revision of the persona (`PERSONA_REVISION#` rows, marked as the persona is). A persona left
with no quote shows none. Not reached: the quote's words repeated in the persona's other fields, and
`source_feedback_ids` (a display list of ids, no words).

The reviews are compared as they are stored, under their source's policy, so a quotation is verbatim only in its
redacted form: one holding an address or a name the redaction removed is not found, and is marked illustrative,
never attributed to the review. The prompts say the same (`QUOTING CUSTOMERS`, and the press release's customer
quote is asked for as an illustrative quote in a persona's voice); the check does not rely on the model following them.
A quotation the model writes without quotation marks (a reworded sentence, a blockquote) is not read: it is a
sentence like any other, traced by its citation. A Step Functions execution gathered before this release stashed no
evidence (`quote_evidence` beside `review_numbers`) and is saved unchecked.

A review the caller may not see (their category and source access, in the request's workspace), one erased since and
an unknown id all answer `{feedback_id, status: unavailable}` alike, so the read never tells that a hidden review
exists; its keys are listed only under the review's own scope (`raw/` and `silver/` for the deployment's,
`ws/{ws}/raw/` and `ws/{ws}/silver/` for a workspace's). One call resolves at most 25 reviews within 15 seconds; the
rest are `pending_ids` (at most 500, with `pending_count`), to ask for with `?ids=a,b` (each one the document cites or
was written from, else a 400). Load per resolved review: one by-id Query and at most two one-page ListObjectsV2.

**In the app** (8.00.00): a document's page has **Lineage** on its evidence rail, beside "Show all" (for a PR/FAQ or
PRD, in the comments panel's Evidence tab), for every reader of a document that cites reviews (`[fb:<id>]`) or records
the reviews it was written from (`components/DocumentCanvas/lineage/`). It opens a side sheet: each cited sentence with
the reviews it cites (a document that cites nothing inline: the reviews it was written from). A resolved review shows
its source, date, category and sentiment, **Open review** (the review modal), and, under "Where the lake keeps it", its
Bronze versions (the current one marked) and its Silver history. A review the reader may not see, or one erased
since, reads "Unavailable", with no link and nothing else, as the route answers it. The keys are shown to every reader
the route resolves a review for, admins or not: the route gives them to anyone with view access who may see that
review, and the sheet keeps that rule rather than one of its own. A review left for later reads "Not traced yet"; the
sheet's **Load more** asks for the `pending_ids`, 25 at a time, until none is left. The dev mock serves the route
(`frontend/mock-document-lineage.js`).

## Prioritization rows

A Prioritization row is a concrete set of scorable documents from one project, not a moving pointer to "the latest"
artifacts. Once a score lands, the row's document ids stay fixed; when a newer combination exists, add a new row
instead of changing the one whose ballots describe the older artifacts. Composing, scoring, room votes and lineage
labels are described in [prioritization.md](prioritization.md).

## Sharing and permissions

Every project has a visibility, an owner, and an optional list of invited members. The policy lives in `lambda/shared/project_access.py` and is enforced centrally by the Projects API.

- **Public** — every signed-in user can view and edit the project.
- **Private** — only the owner, invited members, and admins can see it. To anyone else the project does not exist: list results omit it and direct requests return `404 Project not found`.

That is the deployment's policy, where an admin is a member of the Cognito `admins` group. A project kept in a workspace is decided from the caller's membership of that workspace: the admin bypass is the workspace's admin role (a platform admin's audited entry included), never the deployment's `admins` group; **public** means every member of the workspace; the owner and invited members count only while they are still members, and the workspace's viewer role caps anyone at view; a non-member gets the project's 404.

New projects are **private** by default and owned by their creator. Only callers with *manage* access can change a project's sharing.

| Role | View | Edit | Manage |
|------|:----:|:----:|:------:|
| Owner | ✓ | ✓ | ✓ |
| Admin (Cognito `admins`; in a workspace, its admin role) | ✓ | ✓ | ✓ |
| Editor (invited member) | ✓ | ✓ | — |
| Viewer (invited member) | ✓ | — | — |

*Manage* covers changing visibility, inviting, re-roling and removing members, transferring ownership, and deleting the project. On a public project every signed-in user is effectively an editor; a viewer invitation does not lower that. A caller who can view but not act gets `403` (`You do not have permission to edit this project` / `... to manage this project`). Members may always remove themselves.

**Legacy projects** created by releases before project permissions have no owner and no visibility. They read as public, so nobody loses access on upgrade, and only admins can manage them until an admin transfers ownership to a user.

**Editing from the list.** On `/projects`, each card the caller can *edit* has an **Edit** button. It is decided by the `access.can_edit` that `GET /projects` returns for every row, and a row without `access` gets no button. The dialog changes the name and description (`PUT /projects/{id}`, edit level; a blank name is a `400`). Callers who can *manage* the project also get the visibility choice (`PUT /projects/{id}/visibility`). Only the fields that changed are sent, so an editor's rename never makes the manage-level call. The card updates immediately and rolls back if the save fails.

| Method | Path | Level | Purpose |
|--------|------|-------|---------|
| PUT | `/projects/{id}/visibility` | manage | Set `public` or `private` |
| GET | `/projects/{id}/members` | view | Visibility, owner, members, and the caller's access (emails for managers only) |
| GET | `/projects/{id}/members/candidates?q=` | manage | Prefix search of enabled Cognito users (username or email, at least 3 characters, max 20; in a workspace, its current members only): `{users, more}`, the directory read 60 users a page and at most 3 pages a prefix, `more` when more people match than are listed (8.00.00) |
| POST | `/projects/{id}/members` | manage | Invite a user as `editor` or `viewer` (max 100 members) |
| PUT | `/projects/{id}/members/{sub}` | manage | Change a member's role |
| DELETE | `/projects/{id}/members/{sub}` | manage, or self | Remove a member, or leave |
| POST | `/projects/{id}/owner` | manage | Transfer ownership; the previous owner stays as an editor |

Project objects returned by list, get, and create carry computed `visibility`, `owner`, `access` (`role`, `can_view`, `can_edit`, `can_manage`), and `member_count` fields. Every other `/projects/{id}/...` route requires *view* for `GET` and *edit* for anything else, except the overrides in `_ROUTE_OVERRIDES` (`lambda/shared/project_access.py`): the chat context and the personas' evidence pack (POSTs that read) and a document's comments, replies, resolve, reopen and delete are *view*; a prototype draft, a prototype's feedback and `GET …/validation` (they show model text or what testers typed) are *edit*.

**Emails are for managers only.** Project list and get responses and `GET /projects/{id}/members` include the owner's and each member's `email` (and the raw `owner_email` on a project object) only when the caller has `can_manage` — the owner or an admin. Editors and viewers get the same `owner` and `members` entries with the `email` key omitted (not blanked). Usernames, roles, and `sub`s are visible to everyone who can view the project.

**Signed media URLs outlive a removal until they expire.** Persona avatars (`/avatars/*`) and prototypes (`/prototypes/*`) are served through CloudFront signed URLs minted at read time by `lambda/shared/cloudfront_signing.py` (and `lambda/stream/src/lib/cloudfront-signing.ts` for the assistant). Their TTL is `CDN_SIGNED_URL_TTL_SECONDS`, which no stack sets, so the fallback of **3600 s (1 hour)** applies — matched to the 1-hour Cognito ID/access token lifetime. A member who is removed, or a project made private, loses API access immediately, but any signed URL they already hold keeps working until its `Expires`, at most an hour later. Shortening the TTL is possible but of limited value: it only narrows that window for media the user has already been shown, while the frontend never re-signs a URL on expiry and relies on the 60 s query `staleTime` of project data (the `standard` family, `frontend/src/api/queryPolicies.ts`) plus refetch-on-focus to pick up fresh ones. Keep it well above 60 s; lower it (for example to 15 minutes) only if prototypes carry content sensitive enough that a one-hour tail after revocation matters.

**Each avatar image has its own key.** An avatar is stored at `avatars/{persona_id}/{sha256-prefix}.{ext}` (under `ws/{ws}/` in a workspace; older ones at the flat `avatars/{persona_id}.{ext}`), stamped with its project as S3 metadata. Objects are cached `immutable` and the `/avatars/*` cache key ignores the query string, so a regeneration must never reuse a key: **Regenerate avatar** (the refresh button on a persona's detail, `POST /projects/{id}/personas/{persona_id}/regenerate-avatar`, edit level) writes a new key, saves it on the persona, answers the new signed URL, then removes the images it superseded. Persona delete, persona regeneration and project delete sweep both layouts, and only ever objects stamped with their own project (persona ids are not unique across projects).

**Thumbnails (8.00.00).** Beside each new image the generator stores a 256 px copy, `{sha256-prefix}.thumb.webp` (JPEG where the image library has no WebP) under the same persona prefix with the same owner stamp, and the persona row names that copy, so a page of personas downloads about 10 KB per avatar instead of the 1536 px original (a 330-510 KB JPEG measured 8-12 KB). The original is kept, never overwritten; every sweep above lists the prefix, so it removes the pair together, and a workspace delete takes both with its `ws/{ws}/` objects. The library (Pillow) is in `lambda/layers/signing-deps`, on the projects API, its assist twin and the persona generator and importer jobs; where it is missing or the thumbnail cannot be stored the row names the original, as before. Avatars made before 8.00.00 get theirs from a one-off operator script run once after the deploy (`scripts/projects/backfill_avatar_thumbnails.py`, [deployment.md](deployment.md#upgrading-to-80000-the-avatar-thumbnails-backfill)): it makes the copy with the generator's own function, beside the original with the original's owner stamp, and points the row at it only while the row still names that original; until then, or for an avatar it leaves (a legacy flat key, an unstamped original), the row names the original.

**A failed avatar says why.** Generation never fails the persona (it is saved without an avatar), but every failure writes ONE ERROR line, `[PERSONA_AVATAR] Avatar generation failed (<reason>, <AWS error code>): <plain words>`, with `persona_id`, `avatar_failure_reason`, `error_code`, `model_id`, `region`, `stage` (`config` / `invoke` / `upload`) and the AWS error text (≤ 500 chars) — never the persona's name, bio or image prompt — so Administration → System → Logs shows the cause without AWS access. Reasons (`lambda/shared/avatar_failure.py`): `no_access` (AccessDenied, or the Marketplace subscription a Stability model needs on first use), `model_not_found` (retired / legacy / invalid model id), `throttled` (throttling or quota), `content_filtered` (the model's filter, also a 200 answer with no image), `validation`, `region_unavailable`, `not_configured` (no `RAW_DATA_BUCKET`), `disabled` (`AVATARS_ENABLED=false`; INFO, not an error) and `error`. An S3 failure while storing the image is reported as the bucket's (`stage: upload`), never as a model access problem. **Regenerate avatar** shows the same reason as its job error, e.g. "Avatar generation failed: the image model stability.stable-image-core-v1:1 is not enabled in us-west-2 for this account, or the role may not invoke it (AccessDeniedException). …".

**The AI assistant acts as the calling user.** Streaming chat forwards the caller's own Cognito claims to the Projects API, so it can never read or change more than the person chatting with it:

- **View-only project on screen** — the run preloads the project and, when it reports `can_edit: false`, drops every project write tool (`CLIENT_TOOLS.project`: document, persona, product-context, research and generation writes) before the first model turn. Reads stay available.
- **Writes to another view-only project** — a project write whose `project_id` belongs to a project a read in this run reported as view-only is refused back to the model *before* any approval card is shown (`lambda/stream/src/assistant/runtime/tool-calls.ts`). A project the run has not read is "unknown", never assumed read-only.
- **REST is the authority** — an approved write is executed by the SPA against the normal Projects API, which re-checks *edit* access; the two checks above only avoid showing a card that would fail.
- **Sharing is never an assistant action** — visibility, invitations, role changes, member removal and ownership transfer are not assistant tools at all; they happen only in the project's sharing UI.

An MCP token acts as the user who minted it — never as an admin, and never above editor — and its read reach still applies on top. Tokens cannot create projects.

To copy a project to another deployment (owner and members remapped by email), see
[Moving projects between deployments](project-export.md).

## Deleting

Deleting a project or one of its artifacts really deletes it, and it is recorded (TENETS.md D4, D5; customer data itself is deleted only by `voc-retention`, [source-policies.md](source-policies.md)).

- **Every S3 version goes.** The raw-data bucket is versioned, so a plain delete would only hide an object behind a delete marker. Deleting a persona (its avatars), a prototype document (its HTML), a product doc (its upload and extracted text), a project (every prototype, product doc and its own avatars), a superseded avatar and an archived design reference's logo preview and icon copies removes every version and delete marker (`lambda/shared/s3_versions.py`). The roles that do it hold `s3:ListBucketVersions` and `s3:DeleteObjectVersion` on those prefixes only. Since 8.00.00 a persona's delete removes its avatar objects (those its project or the company library owns: another project's stamp is kept) and its saved revisions BEFORE its row (`lambda/shared/persona_delete.py`): an object the bucket refuses fails the delete with the persona kept, so its retry deletes again, and nothing is left for good. After the row, each comment thread the persona filed in a persona review is marked `author_deleted_at` (a company persona's in every project of its scope that has no persona of that id), as documents written from it carry `deleted_sources`; the threads stay.
- **A project's links to lists and people go with it** (TENETS.md D5). Its delete removes its links in voc-participants (`LIST#…` and `PERSON#…` rows of `PROJECT#{id}`, a workspace's `WS#{ws}#PROJECT#{id}`): each linked list's and person's `project_ids` loses the project, then the link goes (`lambda/shared/participants_lists.py` `delete_project_links`), after the review links and before the `deleted` tombstone, so a stopped delete's retry finishes them. The lists and people stay. Without voc-participants configured the delete refuses before its fence, deleting nothing. Since 8.00.00 a link route (a project's participants, a board request's promote) puts each link in one transaction with a check of the project's `META` in voc-projects (`participants_lists.py` `link_while_project_stands`, the project's own `META` in a workspace): a link committed before the delete's fence is read and removed by the delete, and one sent after it is refused whole (the route answers 404), so no link outlives its project, a writer killed mid-call included. A list or person gone meanwhile is not linked. A project deleted before a deployment's upgrade from 7.09.05 or earlier kept them: `scripts/projects/backfill_deleted_project_links.py` (a dry run; `--apply --operator ID` removes them, refused while such a delete has no `AUDIT#delete` row) finds each finished delete through the registry.
- **A deleted project is gone for its admins too.** The deployment's admins are decided without the project's
  roles, but the gate reads the project's `META` for them as for anyone (`lambda/shared/project_gate.py`
  `require_project_level`; the projects API's routes), so a missing or deleted project answers
  `404 Project not found` on every route the gate guards: the projects API's, the ballots', the documents library's
  links and an MCP credential's pin. Two exceptions, both the delete's own: the project's `DELETE` still reaches a
  delete that began and stopped (its retry finishes it) and a finished one whose audit row is
  missing (the retry writes only that row, below), and the routes that tidy what a delete leaves behind (the
  board admin's delete of a deleted project's row, a vote's close and its status read) keep the admin's pass. A
  workspace's admin is decided on the project's `META` (`require_project_level` with the caller's membership).
- **Every delete leaves a record.** One row per deleted artifact, `pk AUDIT#delete`, in the table that held it (`lambda/shared/delete_audit.py`): `kind`, `target` (ids only, never content), `actor` (`{sub, kind}`, kind `user`, `admin`, `agent`, `mcp`, `plan` or `system`; never an email), an optional `reason` and `deleted_at`. The row has no `ttl` and is never overwritten. A workspace's delete (its `target` names `workspace`) is also copied into that workspace's own audit, `AUDIT#WS#{ws}` in voc-workspaces, with `record` and `record_sk` naming the row (since 8.00.00, `workspace_twin`): the workspace's export carries it and its hard delete keeps it; a copy that cannot be written is logged and counted (`DeleteRecordCopyFailures`), never failing the delete. Kinds in the projects table: `project` (its tombstoned `META` row is kept as well; since 8.00.00 it also says how many of the project's objects S3 refused to delete, `objects_left`, which the projects API's assist twin sweeps again and then clears, `objects_cleared_at`, or records as still left, `objects_retried_at`, `lambda/shared/project_object_retry.py`), `persona`, `persona_replaced` (a replace-mode regeneration's deletes, recorded as the person who started it), `company_persona`, `document`, `document_revisions` (a research / custom document's saved revisions), `product_doc`, `document_comment`, `review_link` (a project's delete, one per link). With `-c enableProjectsTtl=true` DynamoDB's TTL removes an expired review link, its routing row and a reviewer's rate rows on their `ttl`; since 8.00.00 each removal has its row too, kind `ttl_expired`, written from the table's stream by `voc-projects-ttl-audit` (ids only: the key's digest, never the link's id; [deployment.md](deployment.md#enableprojectsttl)). Elsewhere: `conversation` (voc-conversations), `design_reference_copies` (voc-aggregates), the feedback-board and participant-list kinds ([feature-requests.md](feature-requests.md#deleting), [participants.md](participants.md#data-model)). Every row is written BEFORE what it records is deleted (8.00.00; until then most kinds were written after, best effort), and a row that cannot be written deletes nothing: the route answers `503` `{"code": "delete_not_recorded"}` ("The delete could not be recorded, so nothing was deleted. Try again."), and the failure is counted (`DeleteRecordFailures`, namespace `VoC`); `record_before_delete` in `lambda/shared/delete_audit.py`. An artifact deleted once keeps one row however often its delete is retried: `sk <kind>#<ids>` (a workspace's ids start with its own, `scoped_record_id`), for a project, a persona (one a replace regeneration removes is kept when its row cannot be written), a document and its revisions, a product doc, a document comment, a review link and a library item; a delete that can happen again to the same id (a conversation, a +1, a list member, a board, a design reference's copies, a form's test responses) writes a new row each time, `sk <iso time>#<uuid>`. A row records the decision to delete: a delete that stops part way keeps it, and its retry finishes the delete. In the projects table: a review link's row (`sk review_link#<digest>`) and a project's own row. The project's is `sk project#<id>`, written once at the decision, right after the delete's fence and before any sweep, and a delete that cannot write it stops with nothing deleted (the project hidden as `deleting`; a deployment admin's retry finishes it). The row records the decision to delete, not its end: a delete that stops later has the row while its `META` still says `deleting`, and the retry finishes it without a second row, keeping the actor who decided it. A stopped delete resumed with no row yet (stopped before a deployment's upgrade from 7.09.05 or earlier, or its row's write failed) gets it from that run, saying the actor is who resumed it, not necessarily who decided it: its `deleted_at` is the delete's own start (`deletion_started_at`, in UTC; `unknown` if unusable) and its `recorded_at` the resume. A finished delete whose row is missing (a delete made before a deployment's upgrade from 7.09.05 or earlier whose write failed) gets it from a deployment admin's retry of `DELETE /projects/<id>` (`{"success": true, "recorded": true}`): that row's `deleted_at` is the delete's own (its `META`'s, in UTC; `unknown` if the `META` kept none), its `recorded_at` the retry's, its `actor` the admin who retried (not the person who deleted, unknown by then), and its `reason` says so. When the row is there (the new key, or an older row of kind `project` for the project, written at the end of the run that finished the delete: from 5 minutes before its `META`'s `deleted_at` to an hour after), the retry answers 404 and writes nothing. Nobody else can reach a finished delete.
- **A document that cited a deleted source says so.** When a persona, a document or a product doc (a visual) is deleted, each document of the same project that was written from it (its `derivation` `persona_ids`, `sources`, `visual_document_ids`, or the older `source_documents` / `source_prd_id` / `source_prfaq_id`) gains a `deleted_sources` entry `{kind, id, deleted_at}`, plus `name` for a persona (a fictional archetype, not personal data); at most 50 are kept. The ids stay in `derivation` for lineage. The projects API returns the field with the document, and the document view shows "Written from a persona that was later deleted: <name>" (or a document / product document). One Query of the project partition per delete; best effort, a failure is logged.

## Company personas

The **Company** page (`/company`) has a **Personas** tab (`/company/personas`) beside Vision and Design system: one shared library of personas. Every signed-in user reads it; **only admins write it** (generate, import, edit, notes, regenerate the avatar, delete, and promote a project persona into it), never through a delegated credential. In a workspace the library is the workspace's own (`WS#{ws}#PROJECT#company_personas`, avatars under `ws/{ws}/avatars/`): its members read it and only its admin role writes it, never the deployment's `admins` group. Every reader sees every persona (an archetype is the library's), but never a review they may not open: for a reader whose category or source access is limited, a persona's review ids (`source_feedback_ids`, `evidence_feedback_ids`, its evidence refreshes' ids) are held to those their access admits in that scope, a quote from a review they may not open is left out, and the corpus (`input_feedback_ids`, up to 500 ids, which would cost a read each) is not sent (`shared/company_personas_routes.py` `as_reader_sees`; nothing is read for a reader who sees every category, or when no persona names a review).

**Copy, never link.** Moving a persona between the library and a project always makes an independent copy with a new id, its own avatar image, and a `copied_from` record (`{scope: 'project' | 'company', project_id?, project_name?, persona_id, copied_at, copied_by}`, replaced on a copy of a copy). **Research notes are never copied**, in either direction: the copy starts with no notes. Later edits to either side do not reach the other. Deleting a company persona is a hard delete, like a project persona.

- **Promote to company** (Project → Personas, admins only): `POST /projects/{id}/personas/{persona_id}/promote` → `201 {success, persona}`. It needs edit on the project and admin; a non-admin gets `403`.
- **Copy personas in** (Project → Personas, edit on the target project): `GET /projects/{id}/personas/copy-sources` (view) lists the library and the OTHER projects you **own or are a member of** that have personas (at most 100, by name). `POST /projects/{id}/personas/copy` with `{source: {scope: 'company'} | {scope: 'project', project_id}, persona_ids: [1–20 ids]}` → `201 {success, personas}`. A public project you are not a member of is not a source, also for an admin; such a project, a missing one, and the library's own id answer `404 Project not found`. A persona id that is not in the source answers `404 Persona not found`; a bad body or this project as its own source answers `400`.
- **Avatars are copied** to `avatars/{new persona id}/…` and stamped with the target as their owner, so deleting the source project never removes a copy's image. A failed image copy saves the persona without an avatar.

| Method | Path | Who | Answer |
|---|---|---|---|
| GET | `/company-personas` | every signed-in user | `{personas, can_edit}` (newest first; `can_edit` = an admin acting for themselves) |
| POST | `/company-personas/generate` | admin | Same body as project generation; always **adds** to the library (never replaces) → `{success, job_id, status: 'running'}` |
| POST | `/company-personas/import` | admin | Same body as project import → `{success, job_id, status: 'running'}` |
| GET | `/company-personas/jobs` | every signed-in user | `{success, jobs}` like `GET /projects/{id}/jobs` |
| GET | `/company-personas/jobs/{job_id}` | admin | Like `GET /projects/{id}/jobs/{job_id}` (polls generation, import and avatar jobs) |
| PUT / DELETE | `/company-personas/{persona_id}` | admin | Edit (same body as the project route) / hard delete with its avatar |
| POST | `/company-personas/{persona_id}/notes` | admin | Add a research note |
| POST | `/company-personas/{persona_id}/regenerate-avatar` | admin | `202` assist job; poll `GET /company-personas/jobs/{job_id}` |

Generation reads the same feedback and SHARED company knowledge as project generation (never personal memories), with web search off.

**The assistant stays project-scoped.** `@persona` / `@all` mentions, `consult_personas` and the agents' persona panel only see the current project's personas. To use a company persona there, copy it into the project. One exception: a document's **persona review** of a project with no personas of its own is done by up to six company personas of the project's own scope, and says so ([document-review.md](document-review.md#ask-personas-to-review)).

**Storage.** The library is a reserved persona container, `company_personas` (`lambda/shared/company_personas.py`): rows `PROJECT#company_personas` / `PERSONA#{id}`, a META row created on the first write and never listed as a project, and jobs under the same partition in voc-jobs. The id is not a project: every `/projects/company_personas/...` route answers `404 Project not found`, for admins too, and `GET /projects?ids=` leaves it out.

## MCP access

External assistants reach projects through the **global MCP server** (`POST {api}/mcp/global`). Tokens are minted on **Connect** (`/connect`) and act as the minting user — their project access, never admin, at most editor — optionally pinned to one project. See [mcp.md](mcp.md).

The project header's **Connect via MCP** link opens `/connect?project={id}`, which pre-selects that project as the token's pin.

### Upgrading from a release before 3.00.00

The project page no longer has an **Export / MCP** tab, and the per-project MCP server behind it is gone:
`POST {api}/mcp`, the `/projects/{id}/api-tokens` routes and `GET /projects/{id}/autoseed` answer 404, and a
per-project token is a 401 at `/mcp/global`. Mint a global token on Connect instead. **Copy to Kiro** in a document's
export menu always pastes the backend's instructions (`kiro_default_export_prompt` on `GET /projects/{id}`); a Kiro
export prompt saved on a project by an older release is never read, and `POST /projects` and `PUT /projects/{id}`
ignore a `kiro_export_prompt` field.
