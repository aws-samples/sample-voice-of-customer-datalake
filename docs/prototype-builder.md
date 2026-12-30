# Prototype builder

A project's prototype is a self-contained HTML page the AI builds from the project's PRD and PR/FAQ. This page
covers how a prototype is built, stored, shown and given feedback, and the four tools around it:

1. **Guided walkthrough (skippable)**: popups on the prototype that walk people through it.
2. **Edit a prototype from the chat bubble**: ask for a change in words, preview it as a draft, apply it.
3. **Feedback into the prototype**: see all of a prototype's tester feedback, select what to incorporate, and
   have the prototype revised.
4. **Documents in sections**: the project's documents listed as PR/FAQ, PRD, Prototypes and Documents (tenet 2's
   order since 8.00.00; PRD first before it).

The methodology this serves is the one in [TENETS.md](../TENETS.md) (tenet 2): customer evidence → personas →
PR/FAQ → PRD → prototype → review. Parts 1 to 3 make prototype and review a loop people run on the prototype's
page; part 4 shows the step each document belongs to.

Paths below are relative to `voc-datalake/`.

## How a prototype works

### Building and revising a prototype

- **The route.** `POST /projects/{id}/build-prototype` (`api_build_prototype` in
  `lambda/api/projects_handler.py`) answers 202 with a `job_id` and hands the work to the document-generator job
  (`lambda/jobs/document_generator/handler.py`, `_generate_prototype`). Its body: `title`, `response_language`,
  `brand`, `source_prd_id` / `source_prfaq_id` (default: the newest of each), `use_product_context`,
  `use_research` + `selected_research_ids`, `selected_product_doc_ids` (visual grounding), `use_design_system`
  (default on), and for a revision `feedback` + `base_prototype_id`. Every id is checked against the project
  before the job exists. A project with no PRD and no PR/FAQ is refused with 409 before any job
  (`lambda/shared/methodology.py`, [project-workspace.md → Methodology](project-workspace.md#methodology)).
- **The generator.** One model call on the `prototype` surface (up to 32,000 output tokens) returns one
  self-contained HTML document with inline CSS and JS. A revision adds a "USER FEEDBACK" section and the previous
  prototype's HTML (capped, with the pin widget and walkthrough stripped first), and asks for the full revised
  document. Every revision regenerates the whole file.
- **Storage.** The HTML is written to the raw-data bucket (`RAW_DATA_BUCKET`) at
  `prototypes/{project_id}/{document_id}.html` (`prototype_s3_key` in `lambda/shared/prototypes.py`; inside a
  workspace the same key under `ws/{ws}/`) with `IfNoneMatch='*'`: a prototype object is write-once
  (`put_prototype_html` in `lambda/shared/prototype_versions.py`). The row is a `PROTOTYPE#{document_id}` item in
  the project's partition with `document_type: prototype`, `prototype_format: html`, the object's
  `prototype_etag` / `prototype_version_id`, `source_prd_id` / `source_prfaq_id`, a `derivation` block, a
  `methodology` block and `job_id`. No HTML and no URL are stored on the row. Older prototypes keep their HTML
  inline in `content`, and the oldest are JSON specs rendered natively (`frontend/src/components/prototypeSpec.ts`).
- **Versions and lineage.** A prototype is a version-managed type (`VERSIONED_DOCUMENT_TYPES` in
  `lambda/shared/document_versions.py`), like a PRD or PR/FAQ: every build or revision is a **new document row**
  with its own id, in a series titled `Title (v1)`, `Title (v2)`, … ([project-workspace.md → Managed Document
  Versions](project-workspace.md#managed-document-versions)). Nothing is overwritten (D1). A revision through
  `build-prototype` records `revised_from_id` (the prototype it revises) and `revision_feedback` (the first 2,000
  characters of the feedback); the SPA reads them with `resolveRevision` (`frontend/src/api/documentLineage.ts`) for
  the revision footer. `GET /projects/{id}/documents/{doc}/versions` lists a prototype's series like any managed
  series (`list_document_versions` in `lambda/shared/document_history.py`; an S3-backed prototype's `content` is
  empty there). `PUT /projects/{id}/documents/{doc}` refuses a prototype's `content` ("Use the prototype revision
  workflow", `lambda/api/projects.py`). The restore route,
  `POST /projects/{id}/documents/{document_id}/versions/{version_id}/restore`, is a prototype's Back to vN (part 2).
- **Provenance fields.** Versions record how they were made (`lambda/shared/document_history.py`): `edit_kind`
  (`edit`, `restore`, `revise`), `edited_by` (`{sub, kind}`), `edited_from_id`, `restored_from_id`,
  `restored_from_version`, and for a model-written version `llm_metadata: {model, prompt_version}`
  (`pass_llm_metadata`). Back to vN, an applied draft and a walkthrough save set them (part 2, "What an applied
  version records"); a build sets none of them but `edited_by` on a revision, below.
- **The actor on a built row.** Since 8.00.00 a build records who asked for it: the route puts the caller's
  `{sub, kind}` (a plan step's also its `plan_id`) in the job config as `requested_by` (`shared/actor_stamp.py`), and
  the version keeps it as `created_by`, and a revision through `build-prototype` as `edited_by` too
  (`_requested_by_fields` in `lambda/jobs/document_generator/handler.py`). The job row, which also names them, expires;
  the version does not. A build started before the upgrade names nobody (no guess).

### Showing a prototype

- **Signed URLs.** The projects API signs a fresh CloudFront URL for each S3-backed prototype on every project
  read (`_with_signed_prototype_url` in `lambda/api/projects.py`, `prototype_signed_url` in
  `lambda/shared/prototypes.py`, `lambda/shared/cloudfront_signing.py`); `/prototypes/*` is restricted to a trusted
  key group and the URL lasts an hour ([project-workspace.md](project-workspace.md), "Signed media URLs").
- **The sandbox and its CSP.** `/prototypes/*` is a behaviour of the SPA's own distribution
  (`lib/stacks/core-cdn.ts`) with its own response-headers policy (`PROTOTYPE_BASE_CSP` in
  `lib/utils/prototype-csp.ts`): `default-src 'none'`, inline script and style only, `img-src data:`,
  `font-src data:`, no `connect-src`, `frame-ancestors 'self'`, `form-action 'none'` and
  `sandbox allow-scripts allow-popups` (never `allow-same-origin`). A viewer-response CloudFront Function adds one
  `connect-src`, the full URL of the prototype's own pin-form submit route, and only when the S3 object's
  `pin-submit-url` metadata names exactly that form. That metadata is written by the document generator and by
  the projects Lambda (version from HTML, part 2), both through `prototype_object_metadata` with their
  `PIN_SUBMIT_API_BASE` (set in `lib/stacks/api-stack.ts` on the document generator, the projects Lambda and its
  assist twin). A workspace's prototypes are served at `/ws/{ws}/prototypes/*` with the same policies and
  function. The in-app frame carries the same `sandbox` attribute (`HtmlPrototypeFrame` in
  `frontend/src/components/PrototypeRenderer.tsx`; pinned by `PrototypeRenderer.sandbox.test.tsx`).
- **The page.** In the project's **Documents** tab (`frontend/src/pages/ProjectDetail/DocumentsTab.tsx`) a
  prototype opens in its preview pane, not on the document canvas: `PrototypeView`
  (`frontend/src/pages/ProjectDetail/DocumentPrototypeView.tsx`) shows the live preview; for editors **Revise with
  feedback** (one text box that starts a revision through `build-prototype` with the base prototype's sources
  inherited), **Edit with the assistant**, **Feedback**, the tester pins panel
  (`frontend/src/components/PrototypePins/PrototypePinsReview.tsx`), **Walkthrough** and Back to vN; for everyone
  the open / download links and, on a version with steps, **Show walkthrough**. Viewers see the preview read-only.

### Feedback on a prototype

- **Pins** are a prototype's feedback. Every version gets its own feedback form of type `prototype_pin`
  (`lambda/shared/prototype_pins.py`, form id derived from the document id) and a self-contained widget the server
  injects between two HTML comments (`lambda/shared/static/prototype-pin-widget.js`, no third-party code). A tester
  clicks an element and writes a comment; the pin records a CSS selector, the element's text, its bounding box,
  viewport, scroll, the in-prototype route, the user agent and recent console errors. It goes to the public
  `POST /feedback-forms/{id}/submit` route: standalone through the one `connect-src`; in the app through the host
  frame's `postMessage` bridge (`frontend/src/components/PrototypePins/usePinBridge.ts`), which forwards the pin to
  the pin form of the version being shown (its `pin_form_id`, which `GET /projects/{id}` computes on read for each
  prototype, `pin_form_view` in `lambda/shared/prototype_pins.py`) and to no other: a message naming another form is
  answered as failed and nothing is sent. Pins live in the aggregates table (`PINS#{form_id}` /
  `PIN#{pin_id}`; a workspace's under `WS#{ws}#PINS#{form_id}`) with a status `open` / `addressed` / `resolved`, an
  `addressed_by` revision id and up to 50 replies. A pin records no author: the submit route is public and
  unauthenticated. A person's reply is `{by, name, text, at}`, written by the signed-in editor who posts it
  (`reply_to_prototype_pin` in `lambda/api/projects_handler.py`); the name is the username, never an address. An
  AI reason written by Incorporate is marked as such (part 3). The same widget also shows the Validate step's
  card ([project-workspace.md → Validate](project-workspace.md#validate)).
- **Screening.** The comment, element text and route are redacted (emails, tokens, long digit runs), and the
  comment is screened for prompt injection (`injection_findings`, `lambda/shared/prompt_safety.py`); a flagged pin
  is kept but never reaches a model.
- **Reading pins needs EDIT on the project**, because a pin may quote what a tester typed. The gate's default
  for a GET is VIEW (`required_level` in `lambda/shared/project_access.py`, unless the route is listed in
  `_ROUTE_OVERRIDES`); the pin routes check EDIT in the handler (`_pin_form_for` in
  `lambda/api/projects_handler.py`). A job's status, `GET /projects/{id}/jobs/{job_id}`, is a GET at VIEW. The
  routes ([feedback-forms.md](feedback-forms.md), "Prototype pin forms"):

| Method | Path | Purpose |
|---|---|---|
| GET | `/projects/{id}/prototypes/{document_id}/pins` | List pins (`?status=`), oldest first, a page of at most 200 (`MAX_PINS_LISTED` in `lambda/shared/prototype_pins.py`, `list_pins_page`): `truncated` says the list was cut and `next_cursor` (the last listed pin's id) reads the next page as `?cursor=`; the review panel's **Show more pins** does |
| POST | `/projects/{id}/prototypes/{document_id}/pins/{pin_id}/replies` | Reply |
| POST | `/projects/{id}/prototypes/{document_id}/pins/{pin_id}/resolve` | Resolve |
| POST | `/projects/{id}/prototypes/{document_id}/pins/{pin_id}/reopen` | Reopen |
| POST | `/projects/{id}/prototypes/{document_id}/pins/addressed` | Mark open pins addressed by a revision |
| POST | `/projects/{id}/prototypes/{document_id}/pins/resolve` | Resolve addressed pins |

- **Agents** close the loop on their own: `collect_prototype_feedback` reads open, unflagged pins;
  `revise_prototype` (`lambda/agents/nodes/revise_prototype.py`, on the start / finish helpers in
  `lambda/agents/nodes/prototypes.py`) puts them in a `<prototype_pins>` DATA block of its revision prompt
  (`pins_block` in `lambda/agents/pins.py`: at most 15 pins, numbered, without their pin ids, 600 characters per
  comment, 6,000 per block), starts a revision through `build-prototype`, and marks them addressed
  (`mark_prototype_pins_addressed` in `lambda/api/projects_handler.py`, `addressed_by` the revision's document id);
  a later passing review resolves them. An agent's revision is written straight away, with no draft: drafts are
  for people.
- **Not feedback on a prototype.** Comment threads and share-for-review links exist only on PR/FAQs and PRDs
  (`lambda/shared/document_comments.py`, [document-review.md](document-review.md)). A standard feedback form can
  name a `project_id` and a `document_id`, documented for a PRD or PR/FAQ; its answers are ordinary feedback items
  in `voc-feedback`, and nothing ties them to a prototype's page. The agents' reviews of a prototype (the persona
  panel, `lambda/agents/persona_panel/`, and `final_review` in `lambda/agents/nodes/final_review.py`) stay in the
  agents' own runs.

### The assistant, MCP and the AI-mode gate

- **The assistant** is mounted once in the layout (`frontend/src/assistant/components/AssistantRoot.tsx`): a
  draggable launcher bubble and a floating panel, the same thread as `/chat`. Its page context
  (`frontend/src/assistant/page/pageContext.ts`, `pageContextSchema` in `lambda/stream/src/assistant/contract.ts`)
  carries the project, the tab and an open prototype (`documentId`). Its server tool `get_project` lists documents
  with a `prototype: true` flag; `get_documents` says "Prototype HTML is not available as text"
  (`lambda/stream/src/assistant/tools/server/project-shape.ts`) and points to `get_prototype_outline`. Its client
  tool `build_prototype` (`lambda/stream/src/assistant/tools/client/plan-writes.ts`) starts a build or a
  feedback revision through `build-prototype` after the person approves its card.
- **MCP** (`lambda/shared/mcp_global_tools.py`, `lambda/shared/mcp_global_tools_steps.py`, [mcp.md](mcp.md)):
  `projects_get` lists documents in `document_sections` ([Part 4](#part-4-documents-in-sections));
  `documents_get` reads one (not a prototype's HTML); `documents_update` refuses prototypes; `projects_generate`
  with `step: prototype` builds one from the newest PRD or PR/FAQ, with only a `title` (no revision). The prototype
  tools of parts 1 to 3 are listed under each part. `documents_update_prototype_pin` (8.00.00) replies to, resolves
  or reopens one pin (`action`), through the pin routes the page uses; its answer is the pin's status, never its text.
  The assistant's twin is the `update_prototype_pin` card, and Back to vN is `documents_update` `restore_from` and the
  `restore_document_version` card (`lambda/stream/src/assistant/tools/client/document-versions.ts`; both card-only).
- **The AI-mode gate does not cover prototypes.** `lambda/shared/ai_writing.py` gates only `prfaq` and `prd`
  (`GATED_DOC_TYPES`); TENETS.md tenet 3 says prototypes are AI-backed by design, in every mode.
- **The project export** is two operator scripts, not a route ([project-export.md](project-export.md)): the
  bundle's `manifest.json` holds one summary per project (rows, object counts and `document_sections`, a count per
  section), and `items.jsonl` every row, as stored.

## Part 1: guided demo (skippable)

### Behaviour

A prototype version can carry a **walkthrough**: one to ten steps, each a small popup anchored to an element of
the prototype, with a title (at most 80 characters) and a body (at most 280 characters, plain text). The popup has
**Next**, **Back**, **Skip** and **Don't show again**; the last step's Next reads **Done**. A step shows "Step 2 of
5".

- **Anchors.** A step is anchored by the element's CSS selector or, when no selector fits, by a position: the
  bounding box as a share of the viewport plus the in-prototype route (the hash of the prototype's location
  without `#`, `""` for any screen). When the selector matches nothing on the current screen, the popup falls back
  to the recorded position; when the step's route is not the current one, the step waits until the prototype
  reaches it and says so ("Open the Checkout screen to continue").
- **When it shows.** In the app, it starts by itself the first time a person opens a version that has steps: the
  SPA keeps a per-person, per-version "seen" flag beside the series' "Don't show again" flag, sets it when the
  walkthrough starts, and starts it by itself only on a version not yet seen. Opened standalone, the prototype has
  no storage (an opaque origin), so it shows the walkthrough on every load. **Show walkthrough** in the preview's
  header replays it at any time. A version with no steps shows nothing.
- **"Don't show again"** is remembered per viewer and per prototype series (all versions of `Title (vN)`): once
  set, no version of the series starts the walkthrough by itself; **Show walkthrough** still replays it. In the app
  the SPA stores the flag for the signed-in person and tells the walkthrough whether to start, over the private
  port the runtime hands it ([Security boundary](#security-boundary)). Standalone, "Don't show again" lasts for
  that page load only, and the popup says so.
- **Keyboard and screen reader.** The popup is a non-modal `role="dialog"` named by the step's title, its body as
  the description; focus moves to it when it opens and back to where it was when it closes; Tab moves through
  Back, Next, Skip and Don't show again; Left and Right are Back and Next; **Esc skips**. The step change is
  announced through a polite live region. The anchored element gets an outline that does not rely on colour alone.
  With reduced motion asked for, nothing animates.
- **Phone.** Below 480 px wide, or when the anchor leaves no room beside it, the popup is a sheet at the bottom of
  the prototype's frame, with the anchor scrolled into view above it. No sideways scroll.
- **Writing the steps.** Editors get **Walkthrough**, an editor beside the preview
  (`frontend/src/components/PrototypeWalkthrough/`): add a step by clicking an element in the preview (the element
  picker lives in the walkthrough runtime), reorder by dragging or with Alt+Shift+Up / Down, edit the text, preview
  from any step. **Draft with the assistant** asks the model for steps (below); the draft lands in the editor and
  is saved only when the editor saves.

### Data model

- **One copy of the steps: the one that runs.** The steps live only in the version's HTML, as a JSON data block
  (`<script type="application/json">`, never executed, every `<` written as `\u003c`, so step text cannot close the
  block or open a tag) next to the walkthrough runtime, both injected by the server between their own two HTML
  comments before the last `</body>`, as the pin widget is. No row field holds them.
- **Model output never carries a block.** Every model output (a build, a revision, a draft) has any walkthrough
  markers, and what lies between them, stripped before it is stored (`strip_walkthrough` in
  `lambda/shared/prototype_walkthrough.py`). The strip repeats until nothing changes (markers written inside
  markers cannot rebuild a block) and also removes a steps data block outside the markers (a decoy), so the only
  block in a stored object is the one the server injected.
- **Every version the server writes carries the block**, `{"steps":[]}` when it has none, because the editor's
  element picker lives in the runtime (with no steps the runtime starts nothing). A draft's object carries none
  (no bridge reaches a draft's frame), and prototypes written on 7.09.05 or earlier have none.
- **Reading.** The server extracts only the last block (the one it injects) and re-validates it (schema, the caps
  below, `injection_findings`); a block that fails gives no steps. The editor, MCP and the assistant read a
  version's steps through the GET route below; the project export carries them inside the HTML objects it exports.
- **The runtime** (`lambda/shared/static/prototype-walkthrough.js`) is inlined in a script element, so it may never
  contain a script end, an HTML comment opener or a marker: `runtime_source` refuses one that does. It sets every
  text with `textContent`.
- **What a model sees.** The block is stripped from any HTML a model is given, as the widget is. The outline (part
  2) and the walkthrough draft's input go to the model as `lambda/shared/prompt_safety.py` DATA blocks, never as
  instructions: `prototype_outline` (the outline, wherever a model gets it) and `walkthrough_source` (the PRD / PR/FAQ
  text given to the walkthrough draft) are in `DATA_BLOCK_TAGS`, so the existing neutralising of those tags inside
  data applies to them.
- **The text lives in the markup** (8.00.00). The outline, the agents' persona and final reviews, the walkthrough
  draft and Validate read a prototype's HTML without running its scripts, so the builder's system prompt (a build, a
  rebuild, a draft and an incorporation alike) asks for every visible word in the markup: scripts show, hide and
  update screens but never fill in text the markup leaves empty. A rebuild that drew its buttons from a translation
  table at load time read as "most buttons are unlabelled" to every persona.
- **Revisions keep the steps.** A Revise through `build-prototype` strips the block from the prior HTML before the
  model sees it, strips any markers from the model's output, and re-injects the base version's steps on the new
  version, so agents' revisions keep them too. Version from HTML (part 2) keeps the steps the same way: Back to vN
  keeps the restored version's, an applied draft its base's, a walkthrough save the new ones; a fresh build has
  none.
- **Saving a walkthrough is a new version** of the prototype (D1), written by version from HTML: the server takes
  that version's HTML, replaces the block with the new steps and persists the next version of the series with
  `edit_kind: edit`, `edited_by` the saver's `{sub, kind}` and `edited_from_id` the version it came from (D4). The
  previous version keeps its own steps. A version's pins stay on its own pin form, so the new version starts with no
  pins; part 3's view reads them across the series.
- **"Don't show again" and "seen"** are a viewer's preferences, not part of the prototype: per-person flags in the
  browser's `localStorage`, the first keyed by the series, the second by the version
  (`frontend/src/components/PrototypePins/walkthroughFlags.ts`); nothing on the server. "Don't show again" is the only
  thing the host stores because of a message from the frame; the host sets "seen" itself when it starts the
  walkthrough.

### API

Routes in `lambda/api/projects_handler.py`; the steps' rules in `lambda/shared/prototype_walkthrough.py`.

| Route | Who | What |
|---|---|---|
| `GET /projects/{id}/prototypes/{document_id}/walkthrough` | view | `{steps}` extracted from the version's HTML and re-validated (`[]` when it has none or its block fails) |
| `PUT /projects/{id}/prototypes/{document_id}/walkthrough` | edit | `{steps, edit_id?}` → 201 `{success, document}`, the new version (`edit_kind: edit`, `edited_by`, `edited_from_id`; signed as the project read signs it). `edit_id` as the prose saves send it (`validated_edit_id`, else a digest of the steps): a retry with the same `edit_id` answers the same version with 200. 409 when the series moved past `{document_id}`'s version (`expected_last_version` of `persist_versioned_document`). `steps: []` writes a version with the empty block |
| `POST /projects/{id}/prototypes/{document_id}/walkthrough/draft` | edit | `{response_language?}` → 202 assist job (`assist_walkthrough_draft`) whose result is `{steps}`; nothing is written. The steps are written in `response_language` (a language tag; anything else is ignored), else in the prototype's own language. The model (the `documents` surface) gets the version's outline in a `<prototype_outline>` block and the PRD / PR/FAQ it was built from (`source_prd_id` / `source_prfaq_id`) in a `<walkthrough_source>` block, never pins. It answers a title and body per step; each step gets route `""` (any screen: the outline's screen ids are not the location hash the runtime compares) and a box in the middle of the viewport, for the editor to point at an element with the picker. A step that fails validation is dropped; when none is left the job fails with that reason. 400 for an early JSON spec and 404 for a lost object, before the job |

Validation: at most 10 steps, the caps above, a `selector` or an `anchor` (`{route?, bbox: {x, y, w, h}}`: the
route is the hash of the prototype's location without `#`, one leading `#` dropped, `""` for any screen; the box
in shares of the viewport, 0 to 1), selectors at most 512 characters and routes 300 (the pins' caps), each text
screened by `injection_findings` (a flagged step is refused with 400 naming it, "step 2: body reads like an
instruction to the AI; rephrase it"); text whitespace is collapsed and unknown keys are dropped.

### Tools (tenet 4)

- MCP (`lambda/shared/mcp_global_tools_steps.py`): `documents_get_prototype_walkthrough` (read, project: the GET),
  `documents_set_prototype_walkthrough` (write, project: the PUT) and `documents_draft_prototype_walkthrough`
  (write, project: the draft job; read with `projects_get_job`).
- The assistant: a client tool `set_prototype_walkthrough` (`{project_id, document_id, steps}`,
  `lambda/stream/src/assistant/tools/client/prototype-walkthrough.ts`; card-only, never a plan step:
  `CARD_ONLY_WRITE_TOOLS`) whose approval card previews the steps. Drafting has no assistant tool: the model writes
  the steps itself from `get_prototype_outline` and the PRD / PR/FAQ (`get_documents`), and the card shows them
  before anything is saved.

## Part 2: edit a prototype from a chat bubble

### Behaviour

On the prototype's page an editor uses the assistant, the same launcher bubble and panel as everywhere, opened
with **Edit with the assistant** in the preview's header, which puts the prototype in the panel's context (a chip,
"Editing: Checkout prototype (v3)").

1. The editor asks for a change in words ("make the summary a sticky footer on phones").
2. The assistant proposes a **draft revision** through an approval card that shows the exact instruction the
   revision gets (Approve / Decline). Approving starts a job; the panel stays usable.
3. When the job finishes, the pane shows a banner, **Draft ready: applied to a preview, not saved**, with the
   instruction, the model's summary of what changed (by screen), a **Draft** / **Current** switch for the preview,
   **Apply as v4** and **Discard**. Another change is another instruction, drafted on the newest saved version.
4. **Apply** writes the draft as the next version of the series; earlier versions are kept. Applying the same
   draft twice (a double click, a retry) gives the same version. If the series moved past the draft's base in the
   meantime, Apply answers 409 and the banner says to ask again on the newest version. A draft can be applied for 7
   days after it is ready (its job's lifetime); after that it is gone.
   **Discard** deletes the draft's job, so the draft is gone at once, over every surface.
5. **Back to vN**: the newest version's pane has **Back to v3**, an older version's **Restore v2** (editors only).
   It writes the next version from that version's HTML (a restore is a new version, as for prose documents);
   nothing is deleted.

Only people who may edit the project see **Edit with the assistant**, the drafts, Apply and Back to vN. A viewer
sees the preview, can leave pins and can ask the assistant about the prototype; the assistant offers them no edit,
and the server refuses one with 403.

### Data model

- **A draft** is a finished draft job (`doc_type: draft_prototype` in the document generator) plus one S3 object in
  the raw-data bucket, inside the project's own prototype prefix: the candidate HTML at
  `prototypes/{project_id}/drafts/{job_id}.html` (`prototype_draft_s3_key` in `lambda/shared/prototypes.py`; under
  `ws/{ws}/` in a workspace), write-once, with no pin-submit metadata (`put_draft_html` in
  `lambda/shared/prototype_drafts.py`). Its detail is the job row's `draft` attribute (`{summary,
  base_document_id, base_version, instruction, llm_metadata}`; for a feedback draft also its kind and per-pin
  outcomes, part 3). The summary is the model's `<change_summary>` block as plain text, tags and angle brackets
  dropped, at most 12 lines of 240 characters and 2,000 in all. No job route returns the detail
  (`_project_job_row` in `lambda/api/projects_handler.py`); only the draft GET reads it. The draft id is the job id. A
  draft's base is always a saved version, never another draft. The draft's pin widget is inert: no pin form exists
  for it, and the object names none. No row exists until Apply, so a draft is in no list, no project read and no
  Prioritization row.
- **Why under `prototypes/`.** Every rule that guards prototype objects covers that key with no extra grant: the
  document generator's read and put on `prototypes/*` (`lib/stacks/api-job-lambdas.ts`), the projects Lambda's
  object access, to sign and delete (`grantWorkspaceObjects` in `lib/stacks/api-projects-lambda.ts`), the Data
  Explorer role's explicit DENY of put and delete on `prototypes/*` (`lib/stacks/api-assistant-lambdas.ts`) and its
  handler's own guard (`_reject_read_only_prefix` in `lambda/api/data_explorer_handler.py`), the `prototypes/`
  entry of `RAW_BUCKET_WORKSPACE_PREFIXES` (`lib/stacks/core-buckets.ts`), the cdk-nag acknowledgements
  (`lib/utils/nag-stack-acknowledgements.ts`), and the project delete, which removes everything under
  `prototype_project_prefix` (`prototypes/{project_id}/`, `lambda/api/projects.py`). The agent nodes and the persona
  panel can read `prototypes/*` (`lib/stacks/agent-runtime.ts`), so they could read a draft: a read of the same
  project's data, with no write. The project export (`scripts/project_bundle/exporter.py`) skips `drafts/`, so a
  draft is in no bundle.
- **Served by its own behaviour.** `/prototypes/*/drafts/*` on the same distribution (`lib/stacks/core-cdn.ts`;
  `/ws/{ws}/prototypes/*/drafts/*` in a workspace), added before `/prototypes/*` so a draft never gets the live
  policy, with the same origin, trusted key group and cache policy, the draft policy `PROTOTYPE_DRAFT_CSP`
  (`lib/utils/prototype-csp.ts`: no `allow-popups`, no `connect-src`) and no CSP function. Pinned by
  `lib/stacks/core-cdn-drafts.test.ts`; `lib/stacks/core-stack.test.ts` holds it to a signature with every other
  private path.
- **The job result holds only `draft_id`.** The job status route is a GET at VIEW, so a viewer polling a draft's
  job sees its status and `draft_id`, never the summary or outcomes. The job row also keeps what the draft was made
  from (the base version, the instruction, or the pins the server accepted and the ones it withheld), which Apply
  trusts instead of the request.
- **A draft lives as long as its job row.** A finished job expires 7 days after it ends (the job's TTL,
  `lambda/shared/jobs.py`), and an editor may delete it sooner (Discard). Once the row is gone, the draft GET and
  Apply answer 404; they never fall back to a key built from the request. DynamoDB removes an expired row late, so
  both also treat a row whose `ttl` has passed as gone (`usable_draft`). Since 8.00.00 a Discard (the draft DELETE,
  or the job DELETE on a draft job) deletes the draft for real (TENETS.md D5): it first records the delete
  (`AUDIT#delete` / `prototype_draft#{[ws#]project#job}` in the projects table, once however often it is retried,
  its target naming the workspace, so a workspace's record is also copied into its own audit `AUDIT#WS#{ws}`), then
  deletes every S3 version of the draft's object (its one key; the projects API's version deletes on its prototype
  prefixes), then the job row (`lambda/shared/prototype_draft_discard.py`). A Discard whose record cannot be written
  deletes nothing; one whose bucket call fails keeps the job row, so it can be asked again. An expired draft's
  object, and one discarded in the instant between its job recording the draft and writing its object, stay until
  the project is deleted; no app route reaches them.
- **Bound to its job.** The draft GET and Apply accept a draft only when the job row is a finished draft job of this
  project whose base is a version of this series; the GET signs only that job's draft key.
- **The drafting job** (`_draft_prototype` in `lambda/jobs/document_generator/handler.py`): the base is the head of
  the series when the drafts POST arrives, re-read by id; one call on the `prototype` surface (up to 32,000 output
  tokens) with the build's system prompt and grounding (its output rule replaced: the `<change_summary>` block
  first, then the whole HTML) and the base's HTML (pin widget and walkthrough stripped, capped as a revision's is).
  The detail is written to the job row first, then the object (widget and walkthrough stripped again), so a retried
  job that finds both completes without a second model call. `llm_metadata` is `pass_llm_metadata` of the model that
  answered (`answering_model`) and `DRAFT_PROMPT_VERSION` (`lambda/shared/prototype_drafts.py`, 1.1.0). No HTML in
  the answer fails the job; a job discarded while it runs ends without an object.
- **Apply is idempotent.** Apply persists the version through `persist_versioned_document`
  (`lambda/shared/document_versions.py`) with the allocation id `apply:{draft_id}`. That function returns the
  version that landed when the same allocation is replayed, before any new write, and also when a concurrent write
  of the same allocation wins the race; an Apply refused as stale because the draft's own version landed meanwhile
  answers that version (`apply_draft` in `lambda/shared/prototype_drafts.py` re-reads the allocation before it says
  409). So a replayed Apply answers 200 with the same version, and two Applies at the same moment give one version
  (both may answer 201). The object write is idempotent too: `put_prototype_html` treats S3's `PreconditionFailed`
  (or `ConditionalRequestConflict`) on the new version's key as an earlier attempt's write, so an Apply whose first
  attempt wrote the object but not the row succeeds on retry. The pins' marks and replies (part 3) are idempotent
  each, so every Apply call, a replay included, finishes the set and writes nothing twice. Apply passes the base's
  version as `expected_last_version`, so when the series moved past the base it is 409 (a replay of an Apply that
  landed is checked first and still returns its version).
- **What an applied version records** (D4): `edit_kind: revise`; `revised_from_id` the base (the revision footer
  reads it, `resolveRevision`); `revised_from_draft_id` the draft (the project read returns it, so a client tells an
  applied draft by id); `revision_feedback`; `edited_by` the applier's `{sub, kind}`; and `llm_metadata: {model,
  prompt_version}`. No `edited_from_id`: `revised_from_id` already names the base.
- **`revision_feedback` stays a short string** (at most 2,000 characters, shown by the revision footer): for a chat
  draft the editor's instruction; for a feedback draft "Incorporated N pins (k done)". It holds no pin text and no
  model note (the project read returns it to viewers). The per-pin outcomes live on the pins (part 3).
- **Version from HTML** (`version_from_html` in `lambda/shared/prototype_versions.py`; the walkthrough save, Back to
  vN and Apply all use it): from the given HTML, strip the pin widget (`strip_pin_widget`) and every walkthrough
  marker and block; re-inject the walkthrough and the pin widget with the **new** document's pin form id
  (`inject_pin_widget`); create that form (`ensure_pin_form`); write the object at the new version's key with the
  `pin-submit-url` metadata (`prototype_object_metadata`) using `put_object(IfNoneMatch='*')` (those steps are
  `page_with_own_form`, which the duplicate route's `_copy_prototype_html` in `lambda/api/projects.py` uses too since
  8.00.00, so a duplicated prototype gets its own form and widget as well). So a restored, applied, walkthrough or
  duplicated version's pins land on its own form, never on the version it came
  from. These routes are synchronous routes of the projects Lambda, which has `PIN_SUBMIT_API_BASE`, the same value
  as the document generator's (pinned by `lib/stacks/api-stack-jobs.test.ts`); its assist twin shares the
  environment (`lib/stacks/api-stack-assist-workers.test.ts`). The projects Lambda is therefore a second writer of
  object metadata the CloudFront function trusts ([Security boundary](#security-boundary)). A version made from one
  of the older prototypes whose HTML is inline in `content` takes that HTML; an early JSON screen spec has no HTML
  and is refused (400), and a version whose object is gone is a 404.
- **Back to vN** is the restore route, `POST /projects/{id}/documents/{document_id}/versions/{version_id}/restore`.
  For a prototype, `restore_document` (`lambda/api/projects.py`) calls `restore_prototype_version`: it reads vN's
  HTML, runs version from HTML, and persists the next version with `edit_kind: restore`, `edited_from_id` (the newest
  version), `restored_from_id`, `restored_from_version` and `edited_by`; a retry with the same `edit_id` answers the
  version it made. The prose restore's no-op check compares
  `content`, which is empty on an S3-backed prototype row, so a prototype skips it: restoring a version whose HTML
  matches the newest writes one redundant version (D1 keeps it).

### API

| Route | Who | What |
|---|---|---|
| `POST /projects/{id}/prototypes/{document_id}/drafts` | edit | `{instruction}` (kind `chat`: stripped, 1 to 2,000 characters) or `{pin_ids: [1..50]}` (kind `feedback`: [part 3](#part-3-feedback-into-the-prototype)), optional `response_language`; both or neither is a 400 → 202 `{success, job_id, status: pending, message}`, the job's result `{draft_id}`. 404 unless `document_id` is a prototype of the project; its series' head is the base, and a head whose HTML cannot be read is refused before any job (400 for an early JSON spec, 404 for a lost object) |
| `GET /projects/{id}/prototypes/{document_id}/drafts/{draft_id}` | edit (listed in `_ROUTE_OVERRIDES`) | `{draft_id, kind, base_document_id, base_version, instruction, summary, preview_url, completed_at}`: `kind` `chat` or `feedback`; `preview_url` the draft's signed URL (its own key only; null when signing is unavailable). A feedback draft adds `outcomes`, `withheld` and `ignored` |
| `POST /projects/{id}/prototypes/{document_id}/drafts/{draft_id}/apply` | edit | No body: the base and its version come from the job row → 201 `{success, document}` (the new version, signed as the project read signs it); 200 and the same version on a replay; 409 when the series moved past the base; 404 when the job row is gone. A feedback draft's answer adds `incorporation` (part 3) |
| `DELETE /projects/{id}/prototypes/{document_id}/drafts/{draft_id}` | edit | Discard → `{success: true}`: the draft's job row deleted, as `DELETE /projects/{id}/jobs/{job_id}` deletes it. 404 unless the row is a `draft_prototype` job of this project whose base is a version of `document_id`'s series, in any state (a draft still being made can be discarded), so it deletes nothing but drafts. MCP calls it; the page uses the job DELETE |
| `GET /projects/{id}/prototypes/{document_id}/outline` | view | `{document_id, version, title, screens: [{route, headings, text}], truncated}` of that version (`outline_of` in `lambda/shared/prototype_outline.py`), extracted on the server from its HTML (`version_html`). Left out: the pin widget and walkthrough, `script`, `style`, `svg`, `template`, `noscript` and `head` (but the head's own `<title>`), and hidden text (`hidden`, `aria-hidden="true"`, an inline `display: none`; a screen itself is kept, as an inactive screen is hidden until shown). A screen is an element with `data-screen` / `data-route` / `data-page`, or an `id` on a `<section>` or on an element with a class `screen`, `page` or `view`; text outside every screen is the screen `""`. The first 512 KB of HTML are read, elements nest at most 256 deep; at most 40 screens, 200 lines of 300 characters and 12,000 characters in all (`truncated`); every line, route and the title have their DATA-block tags defanged. Never pins. 400 for an early JSON spec, 404 for a lost object or a document that is no prototype of the project |

The drafting job runs in the document generator, not on the assistant's SSE path: a whole-file revision takes
minutes (tenet 7, "How work moves"). "Draft ready" reaches the browser as the person's AppSync Events job notice;
polling the job is the fallback. The outline is a GET at VIEW: it holds only what a viewer of the prototype
already sees.

### Tools (tenet 4)

- The assistant: `draft_prototype_revision` (client tool, project pack,
  `lambda/stream/src/assistant/tools/client/prototype-draft.ts`): `{project_id, document_id}` and exactly one of
  `instruction` (1 to 2,000 characters) and `pin_ids` (1 to 50, part 3), both ids defaulting to the page. Its
  approval card shows the exact instruction (or the selected pins) and the prototype's title and version; on
  approval the SPA calls the drafts POST and reports the job id. Card-only, never a plan step
  (`CARD_ONLY_WRITE_TOOLS`). A server tool `get_prototype_outline` (`tools/server/prototype-outline.ts`) reads the
  outline route and gives the model the result inside a `<prototype_outline>` DATA block; the stream Lambda
  neutralises DATA tags with its own list (`DATA_BLOCK_TAG` in `lambda/stream/src/assistant/runtime/page-context.ts`),
  which holds `prototype_outline`. The assistant has no apply tool: Apply is the page's banner, beside the full
  preview.
- The page context's `documentId` (`pageContextSchema`, at most `MAX_ID_LENGTH`; set by the SPA's
  `frontend/src/assistant/page/pageContext.ts` on a prototype's page only) names the version on screen, so the
  chip and both tools default to it. It is a hint only: every route a tool calls checks access itself.
- MCP (`lambda/shared/mcp_global_tools_steps.py`, [mcp.md](mcp.md)): `documents_draft_prototype_revision`,
  `documents_apply_prototype_draft` and `documents_discard_prototype_draft` (write, project; the last is the draft
  DELETE, never the bare job DELETE), the job polled through `projects_get_job` (status and `draft_id`), the draft
  read through `documents_get_prototype_draft` (the draft GET) without its `preview_url`: `public()` in
  `lambda/shared/mcp_global_kit.py` drops every key holding `url`, and Apply's answer drops the version's signed
  `prototype_url` the same way. `documents_get_prototype_outline` (read, project: the outline GET).
- Back to vN (8.00.00): `documents_update` with `restore_from` on MCP and the assistant's `restore_document_version`
  card, both through the restore route the page uses, for every document type (a PR/FAQ / PRD only for people working
  AI-driven when the caller is autonomous, as on the route).
- `build_prototype` and the `build-prototype` route keep revising straight to a new version, as agents and plans
  use them.

## Part 3: feedback into the prototype

"The feedback" here is the prototype series' own pin forms: its pins, and their replies as the comments. Other
feedback forms' answers and agents' reviews are not read.

### Behaviour

**Feedback** on the prototype's pane (editors) opens one view of everything testers said about the series
(`frontend/src/components/PrototypeFeedback/`):

- **Sources**: the pins of every version of the series (each with its version) and their replies.
- **Grouped and deduplicated, deterministically, with no model**: by screen (the pin's route), then by element
  (selector; a pin without one by its position). Two pins fold into one item ("3 testers said this") when they are
  at the same place (the same route and selector, or, both without a selector, bounding-box centres within 5 % of
  the viewport) and their texts are equal or near-equal after normalising (lower case, whitespace collapsed,
  punctuation dropped; a word-set Jaccard overlap of at least 0.8). Groups and items are ordered by route,
  selector, then the earliest pin's time, ties by pin id, so the same pins always give the same view.
- **Each item** shows who ("Tester": a pin records no author), where (screen, element, version), when, its status
  and its replies. Flagged items (instruction-shaped text) are listed with a "Not sent to the AI" note and cannot
  be selected.
- **Selecting**: a checkbox per item and **Select all in this group**; a count ("7 selected, 12 pins") and
  **Incorporate**. Nothing is selected by default. At most 50 pins per incorporation; an item that folds several pins
  counts each of them, and Incorporate is off while a refetch has folded the selection past the cap.
- **Incorporate** starts a draft of kind `feedback` (part 2's drafts route with the items' pin ids, the same
  banner, Draft / Current, Apply and Discard), with an outcome per pin: **Done** and what changed, or **Not done**
  and why (it contradicts the PRD, needs data the prototype does not have, conflicts with another selected item).
  **Nothing is applied without the editor's selection and their Apply.**
- **After Apply**, the Done pins are marked addressed by the new version, shown as **Incorporated in vN**; the Not
  done ones stay open with the reason as a reply, shown as "AI reason, approved by an editor". The marks are
  visible to anyone who can see the prototype's feedback (EDIT on the project). A pin is anonymous, so its author
  cannot be told.

### Data model

No new storage; the existing pin loop is reused.

- **Reading**: the pins of each version's form, as `GET …/pins` reads them (`list_pins` in
  `lambda/shared/prototype_pins.py`), merged across the series (`read_feedback` and `group_pins` in
  `lambda/shared/prototype_feedback.py`). `list_pins` stops at 200 pins per form and does not say so, so the feedback
  route lists, in `cut`, every version whose list reached that cap (the view says "Showing the first 200 pins of
  v2"); a version with exactly 200 pins is reported the same way.
- **Scale.** One pin query per version of the series: the route reads at most the newest 25 versions
  (`VERSION_LIST_LIMIT` in `lambda/shared/document_history.py`) and counts the rest in `older_versions_unread`. Each
  query is its own form's partition, so there is no new hot key.
- **Selecting pins** (`selected_pins` in `lambda/shared/prototype_incorporation.py`): 1 to 50 ids, duplicates
  folded, from the pins the Feedback view lists (`series_pins`). An id that is no pin of the series is a 400 naming
  how many ("2 of the selected pins are not pins of this prototype"); a flagged pin is withheld, and a request
  whose every pin is withheld is a 400. The job config keeps `kind: feedback`, the accepted pins (`{pin_id, form_id,
  document_id, version}`), the withheld ids and the server's instruction, "Incorporate the selected tester
  feedback".
- **The pins DATA block.** The job reads the accepted pins again by key and gives them to the model only inside a
  `<prototype_pins>` DATA block built by `incorporation_pins_block` (`lambda/shared/prototype_pins.py`): up to 50
  pins with their ids and their newest 5 replies, a comment capped at 600 characters, a reply at 300, the block at
  20,000, an equal share per pin, a pin flagged since withheld again, an unsafe anchor field left out. The agents'
  `pins_block` is separate; the document generator never imports from the agents package.
- **Outcomes.** The model answers a `<pin_outcomes>` block before the HTML, one line per pin id,
  `pin_id: Done: what changed` or `pin_id: Not done: why`. The draft's detail gains `kind`, `outcomes: [{pin_id,
  outcome: done | not_done, note}]` for the accepted pins only (the first answer per id; an unanswered pin is Not
  done, "The AI gave no answer for this pin."; notes plain text, 500 characters), `withheld`, and `ignored` (ids the
  model answered that were not accepted: made up, another series', withheld). Nothing in the request widens the set.
- **Apply's marks and replies** (`incorporate` in `lambda/shared/prototype_incorporation.py`), after the version, on
  every call:
  - each Done pin of the accepted set marked addressed by the new version (`addressed_by` its document id), from
    open, once per draft: a mark id derived from the draft and the pin, kept in the pin's `mark_ids`, so a replay
    never marks again a pin an editor reopened since (it reports it `reopened`);
  - then one reply per Not done pin, written once (an id derived from the draft and the pin, kept in
    `reply_ids`): `{id, by: 'ai', name: 'AI', text, at, kind: 'ai', llm_metadata, approved_by: {sub, kind}}`,
    `approved_by` being the applier (the person in the app, the token's minter over MCP). A person's reply keeps
    its four keys.
  - The answer adds `incorporation: {marked, replied, not_written: [{pin_id, reason}]}`, the reasons `pin_gone`,
    `already_addressed`, `already_resolved`, `reopened`, `thread_full` (a thread at its 50 replies) and
    `note_withheld` (an instruction-shaped note is not posted). The version stands whatever is not written.
  - Resolving stays a person's or a later review's step.

### API

| Route | Who | What |
|---|---|---|
| `GET /projects/{id}/prototypes/{document_id}/feedback` | edit (listed in `_ROUTE_OVERRIDES`) | `{document_id, versions_read, partial, cut, older_versions_unread, pin_count, groups}`: every item of the series, grouped, with status and marks (`?status=`, `?version=`); `partial` when a version's pins reached the 200 cap or the series has more versions than are read. An AI reply is listed with `kind`, `llm_metadata` and `approved_by` |

Incorporate is part 2's `POST …/drafts` with `{pin_ids}`: **pin ids, never text**. Apply is part 2's
`…/drafts/{draft_id}/apply`. Reading feedback is EDIT on the project, as reading pins is: an item may quote what a
tester typed.

### Tools (tenet 4)

- MCP: `documents_list_prototype_feedback` (read, project; `lambda/shared/mcp_global_tools.py`), then
  `documents_draft_prototype_revision` with the chosen `pin_ids` and `documents_apply_prototype_draft`.
- The assistant: a server tool `get_prototype_feedback`
  (`lambda/stream/src/assistant/tools/server/prototype-feedback.ts`), then `draft_prototype_revision` with
  `pin_ids`, never feedback text; its card lists the selected pins. Apply is the page's banner (part 2).
- Both feedback tools cap a pin's text at 600 characters and send its newest 5 replies (300 each). A flagged item
  or pin keeps only its ids, version, status and the parts of its place not judged unsafe: the element text,
  selector and route are judged one by one (`unsafe_fields` per item, `route_unsafe` per group), and one that reads
  like an instruction is left out. A pin is flagged on its comment alone.
- Agents keep `collect_prototype_feedback` and `revise_prototype`, which write versions directly.

## Part 4: documents in sections

### Behaviour

The project's documents list (`frontend/src/pages/ProjectDetail/DocumentList.tsx`) groups its documents in four
sections, always in this order:

1. **PRD** (`prd`)
2. **PR/FAQ** (`prfaq`)
3. **Prototypes** (`prototype`)
4. **Documents**: everything else (`research` reports, `custom` documents, `product_report`s, `decision`
   records, saved `focus_group`s, the Validate step's `validation_plan`, `validation_run` and `validation_report`,
   voice `persona_interview` transcripts), and any type added later

- A PRD or PR/FAQ series is one row, its newest version (its older versions are in the page's version picker); every
  other document, each prototype version included, is a row of its own. Each row shows a type badge, its version
  or ordinal, its last-edit date and its title.
- From 1280 px wide the list is a column beside the page, and each section is a disclosure: a button with the section
  name and its count ("Prototypes, 3"), `aria-expanded`, and its list below. Every section starts open on each page
  view; folding is not remembered. A section with nothing in it shows its heading, a count of 0 and its **New**, so
  the step is visible before it is done.
- Below 1280 px the list is a strip above the page: the sections become a row of section buttons above it, and the
  strip holds one section (the selected document's, else the first with documents), so it never scrolls sideways
  through all four.
- Within a section, documents are ordered by last edit, newest first (`updated_at`, else `created_at`; ties by
  `document_id`). The `#document` mentions, MCP `projects_get` and the assistant's `get_project` use the same order.
- **New** per section, for editors, is a menu: PRD and PR/FAQ offer **Blank** and **With the wizard** (the person's
  way of working applies); Prototypes offers the build, unavailable with its reason while the project has no PRD or
  PR/FAQ (the 409 rule); Documents offers **Blank**. Viewers see no New.
- Each row is a card with a menu (right-click, the ContextMenu key or Shift+F10, or its **⋯**): **Open**, and for
  editors **Rename** (research, custom and product-report documents; a PRD's, PR/FAQ's or prototype's title is its
  series') and **Delete** ([document canvas](document-canvas.md#the-document-menu)). Viewers get Open only.
- Keyboard: the section headers and rows are in reading order; a section header's button toggles with Enter or
  Space. Screen readers hear "PR/FAQ, 2 documents, expanded".

### Data model and API

No new storage and no new route. The section is a pure function of `document_type`, the server helper
`document_section(document_type)` (`lambda/shared/document_sections.py`, with `SECTION_ORDER`), used by the project
read, the export manifest and the MCP and assistant listings, so every client and the bundle agree. A legacy
managed row with no `document_type` (sort key `PRD#`, `PRFAQ#` or `PROTOTYPE#`) is in its sort key's section
(`row_section(row)` on the server; the SPA's `frontend/src/api/documentSections.ts` and the stream's
`tools/server/document-sections.ts` do the same):

- `GET /projects/{id}`: each document carries a `section` field, computed on read (`prd`, `prfaq`, `prototypes`,
  `documents`); clients group and count by it, in the helper's fixed order (PR/FAQ, PRD, Prototypes, Documents).
- The project export: the bundle manifest's project summary has `document_sections`, a count per section; the rows
  themselves are unchanged, so an older bundle still imports.

### Tools (tenet 4)

- MCP `projects_get` and the assistant's `get_project` list documents grouped by the same sections, in the same
  order (`document_sections: [{section, documents}]`, every section kept, empty ones too, last edit first within
  each), and `#document` mentions in the assistant ([assistant-mentions.md](assistant-mentions.md)) list them
  grouped the same way.

## Security boundary

- **Every message from the frame is untrusted input.** The prototype's own script shares the frame with the pin
  widget and the walkthrough runtime, so it can drive the widget's side of the bridge
  (`frontend/src/components/PrototypePins/usePinBridge.ts`) and its port as well as they can. The host accepts
  messages only from the frame it shows, and forwards a pin, a validation card request or an answer only to the shown
  version's own pin form (`pin_form_id`); one naming another form is answered as failed, and none is forwarded while
  that form is not known. The pin goes to the public, unauthenticated submit route of that form, where it is
  anonymous, redacted and screened, as every pin is. A draft's frame has no bridge: the
  host listens to no draft frame. A walkthrough "don't show again" sets only the viewer's per-series flag in the
  browser. Nothing that arrives over the bridge writes anything as the viewer or with their identity, and no route
  takes an author from it; that is why pins stay anonymous.
- **The walkthrough runs inside the prototype's own document.** Its runtime is a static, self-contained script in
  the repository, injected by the server into the HTML it writes, as the widget is. The SPA never injects script
  into the frame and the frame loads none: the CSP for `/prototypes/*` adds nothing for it, and
  `lib/utils/prototype-csp.test.ts` pins it. The runtime hands the host a private `MessageChannel` port of its own
  (beside the pin widget's, offered with a `ready` message), and only small typed messages cross it, never text to
  render as HTML: the host sends `start` and `pick`; the frame answers `done`, `skipped`, `dont-show-again`,
  `picked` and `pick-cancelled` (`walkthroughMessages.ts`). The step data block escapes `<`, and the runtime sets
  step text with `textContent`.
- **What a prototype can still reach.** There is no `connect-src` beyond the pin form's own submit URL, but the
  sandbox keeps `allow-popups`, so a prototype's script can open a popup, and it can navigate its own frame, to any
  address, carrying data in the URL (prototypes link out by design). The data such a script can see is the
  prototype itself and what the viewer types into it, never the app's (opaque origin, no `allow-same-origin`, no
  top navigation).
- **Drafts are narrower.** A draft is served from its own `/prototypes/*/drafts/*` behaviour, signed with the same
  trusted key group, with the draft policy: the same CSP without `allow-popups` and with no `connect-src` at all.
  It runs only in the editor's own in-app frame, whose `sandbox` attribute also leaves out `allow-popups`, and only
  from its signed URL (never `srcdoc`, never a `blob:` URL). A draft can still navigate its own frame; it reaches no
  one but editors until one applies it.
- **Two writers of the pin-submit metadata.** The CloudFront function trusts an object's `pin-submit-url` metadata
  to widen `connect-src` to one submit URL. The document generator and the projects Lambda (version from HTML)
  write it, always through `prototype_object_metadata` for the new version's own form and `PIN_SUBMIT_API_BASE`,
  never from a value in the request. Draft objects carry none.
- **The draft summary and per-pin notes are model text**: rendered as plain text, capped, never as Markdown links
  or HTML, and read only at EDIT (the draft GET).
- **Model-written walkthrough blocks** are stripped from every model output before it is stored, and on read only
  the server-injected block is extracted and re-validated (Part 1's data model).
- **Prompt injection from feedback.** Feedback text reaches a model only inside DATA blocks
  (`lambda/shared/prompt_safety.py`): pins and their replies in `<prototype_pins>`, built by the server from pin ids
  (`incorporation_pins_block`), never from text a client or the assistant passes. The outline and the walkthrough
  draft's input are DATA blocks too. Flagged items are withheld and say so. The editor's own instruction in part 2
  is the instruction, shown verbatim on the approval card. A steered model can only produce HTML that runs in the
  sandbox above, and it reaches no one until an editor applies it.
- **Authorization** is the projects API's per-project gate (`required_level` in `lambda/shared/project_access.py`:
  a GET falls back to view, every other method to edit, unless listed in `_ROUTE_OVERRIDES`): EDIT for every write,
  and for the draft GET and the feedback GET (both listed); VIEW for a version's walkthrough steps, its outline and
  the job status, which for a draft job holds only `draft_id`. An autonomous caller (agent, plan step, MCP token)
  is capped at editor. Every mutating route is classified in `lambda/api/test/test_route_admin_gates.py`.

## Cost (tenet 7)

No fixed cost: every model call is pay per use on the existing surfaces (`prototype` for drafts and
incorporation, `documents` for walkthrough drafts), every long call runs as a job, every notice is an AppSync
Events message, and storage is one object per draft (its HTML), deleted at its Discard or else kept until the
project is deleted, beside its detail on the job row, which expires with the job. Grouping and deduplication use no model. Part 4 makes no call.

## Tests that prove it

- **Routes**: `lambda/api/test/test_project_permissions.py` and the viewer cases of
  `lambda/api/test/test_prototype_drafts_moto.py` (a 403 for a viewer on the draft routes; a draft job's status,
  read by a viewer, holds its `draft_id` and none of its detail; a viewer reads the outline);
  `test_prototype_feedback_route.py` (the feedback GET at EDIT); `lambda/api/test/test_route_admin_gates.py`
  classifies every mutating route.
- **Part 1**: `lambda/shared/test/test_prototype_walkthrough.py` (validation, screening, injection, stripping of
  nested markers and decoys, a step text holding `</script>` staying inside the block, extraction of the last block
  only, the runtime source check); `frontend/src/components/PrototypePins/prototypeWalkthrough.test.ts` (the
  runtime: keyboard, Esc skips, fallback anchors, reduced motion, `textContent`), `useWalkthroughHost.test.ts` and
  `walkthroughMessages.test.ts` (the host, the flags, the message schema), `PrototypeWalkthrough/WalkthroughEditor.test.tsx`.
- **Part 2**: `lambda/api/test/test_prototype_drafts_moto.py` and `test_prototype_drafts_workspace.py` (start, read,
  apply, discard through the handler: a draft writes no row; 404 for another project's or series' job, an
  unfinished job, a non-draft job, a deleted row or a past `ttl`; replayed and concurrent Applies give one version;
  a stale Apply is 409; the applied version's fields); `test_prototype_draft_discard_moto.py` (a Discard by either
  route deletes every version of the draft's object, writes one delete record, records first, and leaves a non-draft
  job's objects); `test_prototype_restore_moto.py` (Back to vN, version from
  HTML, the new form and its `pin-submit-url`); `lib/stacks/core-cdn-drafts.test.ts` and
  `lib/stacks/core-stack.test.ts` (the draft behaviour); `lib/stacks/api-stack-jobs.test.ts`
  (`PIN_SUBMIT_API_BASE`); `frontend/src/pages/ProjectDetail/PrototypeDraftBanner.test.tsx` and
  `PrototypeBack.test.tsx`.
- **Part 3**: `lambda/api/test/test_prototype_feedback_route.py` (grouping and dedup are deterministic, `partial`
  and its causes, EDIT); the feedback dialog's `PrototypeFeedback/*.test.tsx`; the incorporation's selection,
  outcomes, marks and replies in the drafts tests above.
- **Part 4**: `lambda/shared/test/test_document_sections.py` (every type in `KnownProjectDocumentType`,
  `frontend/src/api/types.ts`, mapped to its section, an unknown type in Documents, the SPA's list and the server's
  kept equal) and `frontend/src/api/documentSections.test.ts`.
- **Prompt safety**: `prototype_outline` and `walkthrough_source` are in `DATA_BLOCK_TAGS`, and the stream's
  `DATA_BLOCK_TAG` holds `prototype_outline`.
- **End to end against the dev mock**: `frontend/e2e/tests/prototype-*.spec.ts` and `document-sections.spec.ts`
  (`frontend/e2e/README.md`).
- Every route has its SPA type, Zod schema, dev mock and MCP tool in step (REVIEW.md), and every string an i18n
  key in every locale.

## Tenet check

Against [TENETS.md](../TENETS.md).

| Part | Advances | Tension and how it resolves |
|---|---|---|
| 1 Walkthrough | 2 (the prototype explains the flow the PRD describes, so a review starts from the intended path) | None with data: steps are part of a version, saved as a new one (D1), in one copy. |
| 2 Chat edit | 2 (the prototype step gets a fast loop), 4 (the same draft over REST, MCP and the assistant; apply and discard over REST and MCP, and on the page) | Speed versus review: every edit is a preview until an editor applies it. |
| 3 Feedback in | 2 (the review step feeds the prototype, and every change cites the pins it came from), 1 (feedback is read, never edited) | Telling testers versus their privacy: pins stay anonymous, so an author cannot be told; the marks show in the app instead. |
| 4 Sections | 2 (each document shown under its methodology step, in its order: PR/FAQ before PRD since 8.00.00) | None. |

- **D1, versions.** Every change to a prototype (a walkthrough save, an applied draft, an incorporation, a restore)
  is a new document row and a new write-once S3 object; no route overwrites a prototype. Pins only move through
  their statuses and gain replies.
- **D4, audit.** Versions written from HTML record the series' provenance fields, with no new `edit_kind` value: an
  applied draft is `revise` (with `revised_from_id`, `revised_from_draft_id`, `edited_by` and `llm_metadata`), a
  walkthrough save is `edit` (with `edited_by` and `edited_from_id`), and Back to vN is `restore` (with `edited_by`,
  `edited_from_id`, `restored_from_id` and `restored_from_version`). An incorporation's outcome is on the pins:
  `addressed_by` for the Done ones, a reply marked as the model's for the Not done ones, with its `llm_metadata` and
  the applier who approved it. A build through `build-prototype` records its requester as `created_by` (a revision
  also as `edited_by`, since 8.00.00).
- **Tenet 3, AI mode.** Prototypes are not a gated type (`GATED_DOC_TYPES` is `prfaq`, `prd`) and are AI-backed by
  design in every mode, so no step here asks `ai_writing`. The walkthrough draft, the chat draft and Incorporate
  are offered in every way of working, and each is a draft that only an editor saves or applies, AI-driven
  included. That is stricter than Revise from comments, where AI-driven applies directly. None of them writes a
  PR/FAQ or PRD: they change prototype HTML and walkthrough steps only, and the caps (ten steps of 280 characters)
  keep a walkthrough from carrying a document under another type.
- **Tenet 4, parity.** Every action of the page has its route and MCP tool (Draft / Current is the page's view of
  two signed URLs), and the assistant's tools call the same routes; the assistant drafts but does not apply, by
  design. Back to vN is `documents_update` `restore_from` on MCP and the `restore_document_version` card in the
  assistant (8.00.00), and a pin's reply, resolve and reopen `documents_update_prototype_pin` and the
  `update_prototype_pin` card.
  Authorization, caps, screening and the "apply needs an explicit call" rule are on the server.
- **Tenets 6 and 7.** No new resource with a monthly cost, no new role that can delete customer data, no wider
  CSP (drafts get a narrower one); jobs, not model calls on the request path.
- **What it is not.** Not an HTML editor, not an auto-apply loop, not a way to edit customer feedback, not
  signed-in or attributed pins, not a reader of other feedback forms' answers, not a second chat, not a change to
  how agents revise prototypes.
