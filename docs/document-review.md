# Review a PR/FAQ or PRD: margin comments, persona review, share link

A PR/FAQ or PRD in a project shows its comment threads in the margin, like comments in a word
processor. The team comments, asks personas to review, and shares a review link with
people outside the app. Comments, persona review and the link never edit the document, so every
[way of working with AI](ways-of-working.md) has all of them; **Revise from comments** (below) proposes
or writes changes only as far as the person's way of working allows. The document itself is shown and
edited on the [document canvas](document-canvas.md); the threads sit in its side rail.

## Comments

- **Select text and press Comment.** The thread is anchored to that quote (a
  [W3C text-quote selector](https://www.w3.org/TR/annotation-model/#text-quote-selector): the exact
  text plus 32 characters before and after, and the heading above it). **Comment on the whole
  document** starts a thread with no quote.
- From 1280 px wide each thread is a bubble beside its passage and the passage is highlighted.
  Narrower, the threads form one list under the document, in reading order.
- Threads belong to the document **series** (its type and base title), not one version. A thread
  made on v2 shows on v3 when its quote is still in the text (the quote is located again, with
  the surrounding text breaking ties). A thread whose quote is gone is listed under **Not found in
  this version**. It is kept, and it says which version it was made on.
- **Reply** (at most 50 replies a thread), **Resolve** / **Reopen**, and **Delete** (the author, or
  anyone who can edit the project). **Show resolved** brings resolved threads back. The filter shows
  threads from team members, personas (all, or one), or outside reviewers.
- Text that reads like an instruction to an AI model is kept and marked **Check wording**
  (the same screening as prototype pins).
- Who may comment: anyone who can view the project, viewers included. Comments are at most 2,000
  characters.

## Ask personas to review

**Ask personas to review** (anyone who can edit the project; on the document page it is **Persona review**, in the
toolbar and in the **Review** menu) sends this version to up to six of the project's personas, three at a time. It
is one model call per persona on the `documents` surface (the model is set in Administration → AI models).

**Who reviews.** The project's own personas, when it has any. A project with none is reviewed by up to six
of the [company personas](project-workspace.md#company-personas) (the newest first), at the same cost; the company
library is the one of the project's own scope (a workspace's project reads its workspace's library, a deployment
project the deployment's), never another workspace's. Before it starts, the button's tooltip and the menu entry say
that the company's personas will review; afterwards the comment panel says that they did, and the job's result names
the source (`persona_source`: `project` or `company`). With no persona in the project or the company library, the
button and the menu entry read **Add personas** and open the project's Personas tab, and the API answers `400` with
`code: no_personas`. Each persona answers with:

- a **verdict** (positive, mixed or negative, with a short reaction), filed as that persona's
  comment on the whole document, and
- at most **8 comments**, each quoting the document.

The server keeps a comment only when its quote is found **verbatim** in the document's text
(whitespace and markdown symbols aside), and files it anchored to that quote. Others are dropped
and counted. Running it again on the same version files nothing twice (same persona, version and
quote). It is an assist job: `POST …/persona-review` answers 202 and the page polls the job.

**A persona whose review was not filed says why.** Each persona's answer is one JSON object that must fit one call
(up to 6,144 output tokens: a 4,096-token answer plus room for the model's thinking; never a continued reply, which
does not parse). The job's result lists every persona with `ok`; one that is `false` carries `reason`:
`call_failed` (the model call failed), `cut_off` (the answer reached the call's ceiling) or `unreadable` (the answer
was no JSON object), and the comment panel names each such persona with that reason. The log line
`Persona review reply could not be read` gives the reply's length, its stop reason and whether it opens and closes an
object, never its text (it quotes the document). Before 8.00.00 the ceiling was 2,000 tokens, a long answer was
continued and then could not be read, and the result said nothing.

## Revise from comments

Once threads are answered (resolved, or open with a reply), **Revise from comments** (the toolbar's and the Review menu's **Rewrite from comments**; anyone who can
edit the project) reads them and the document's evidence and suggests changes to the parts the threads
are about. By default it takes every thread of the series that is resolved or replied to, not yet
**addressed**, and either on the whole document or whose quote is found in this version; the canvas, an
API caller or MCP (`documents_revise_from_comments`) may name up to 50 threads instead. It is one model call on the `documents` surface
(as persona review), an assist job: `POST …/revise-from-comments` answers 202 and the page polls the job.

What it reads: this version's Markdown, each
thread's quote and heading, status, comment and its last 10 replies with their author kind (never a
name or address), and at most 20 of the reviews the document was written from (`input_feedback_ids`,
read under the starter's category access: a review they cannot see never reaches the model). Since 8.00.00 these
share one budget, the `documents` model's context window less its answer (`lambda/shared/prompt_budget.py`), not a
fixed 60,000 characters: the document comes whole, then the threads whole; when they do not fit, the oldest resolved
threads are left out first, then the reviews from the last, the prompt says how many it left out, and the result names
the threads (`left_out_thread_ids`). Only a document that does not fit with its open threads (or with any one thread)
is refused, with the same 400 ("This document is too long to revise from comments …"). All of it
goes to the model as data, never as instructions. A comment, reply, quote heading or review that reads
like an instruction to the AI (the **Check wording** screen) is withheld from the prompt and says so.

What it answers depends on the person's [way of working](ways-of-working.md#revise-from-comments):

| Outcome | When | What happens |
|---|---|---|
| `recommendations` | The AI may not write this PR/FAQ or PRD for the caller (Human-driven without the unlock, or an agent / MCP token whose person is not AI-driven) | One recommendation per thread; nothing is written |
| `proposal` | The person may have the AI write it and works Human-driven with the unlock or AI-assisted | The changes are shown as a diff on the canvas: accept or reject each, then **Save** (one new version, sent with the pass's job id, `revise_job_id`; when the server's checks pass, History records it like an applied pass: `edit_kind` `revise`, the person in `edited_by`, see [Saving a proposal](#saving-a-proposal)); the canvas then marks the accepted changes' threads addressed by that version |
| `applied` | The person (and, for an agent or MCP token, the project's owner) works AI-driven | The server writes the revised text as the **next version** of the series (never an overwrite; `edit_kind` `revise`, who asked in `edited_by`, what wrote it in `llm_metadata`) and marks the changes' threads addressed by it, best effort: a thread it cannot mark (deleted meanwhile, its history full, a failed write) is logged and left out of `addressed_thread_ids`, and the pass still answers `applied` (mark it from the canvas). **Undo** restores the previous version from History (a new version again) and clears those marks on the restored version (`addressed: false`); when someone saved a version after the revision, it says so first and offers **Undo anyway** or **Keep it**, since the restore would revert that save too. A pass that keeps no change writes nothing and answers `recommendations` |

Every change is **grounded**: its `before` must occur exactly once in the Markdown of the version the
pass read, must not overlap another kept change and must name one of the threads; at most 20 are kept.
The others are dropped and counted (`dropped`). An applied pass on a version someone saved over since
fails with the stale-version message before the model is asked (run it again on the newest version). The way of working is read
once when the pass starts; when it cannot be read the start fails ("Could not check your way of working
with AI. Please retry.", as on every AI-writing route), never a quiet `recommendations`. A job runs once
(assist jobs are claimed once and never retried); its version is written under the pass's own
allocation id (`revise_id`), so the write itself is idempotent.

**Its quotations are checked** (8.00.00) as a generated document's are ([project-workspace.md → Lineage](project-workspace.md),
`lambda/shared/document_quotes.py`). A quotation a change writes is compared with the reviews the pass's prompt held
(a review left out for the budget, or withheld as instruction-shaped, is no evidence): found word for word, it gets
that review's `[fb:<id>]`; otherwise it is marked `(illustrative quote)`, so with no reviews in the prompt every new
quotation is marked. A quotation the revised version already held (the same words) is that version's, not the pass's:
it keeps its mark or the citation that followed it, restored when a change dropped them. A proposal's changes carry
the marks, so the canvas shows them before the person saves; an applied version's `methodology` block (when the
revised version has one) records `quotes: {checked, verbatim, illustrative, carried}`.
A person who saves the proposal (edited or not) saves their own text: it is not marked again, and the new version
carries no `quotes` counts, since the ones it was made from may describe other words ([project-workspace.md → Lineage](project-workspace.md)).

**Its citations stay in the document's lineage** (8.00.00, Q4): a change may cite the document's own reviews
(`input_feedback_ids`, the reviews the pass's prompt is read from) and those its text already cites; a `[fb:<id>]` of
any other review is removed from the change, so a proposal never shows a citation of a review the pass never read. An
applied version lists every review its text cites, so an erasure of one reaches it, and an erasure takes the
citation out of the text too, and the quotation it attributes to the erased review, replaced with a placeholder
([project-workspace.md → Lineage](project-workspace.md)). A removed citation takes its
space with it (`Slow [fb:x].` becomes `Slow.`), and the brackets it leaves empty (`Slow ([fb:x]).` becomes `Slow.`). A saved proposal is a save like any other: a citation the person adds
joins the list only when they may see that review.

The job's `result`:

```
{"outcome": "recommendations" | "proposal" | "applied",
 "base_document_id": str, "base_version": int,
 "recommendations": [{"thread_id", "text"}],
 "changes": [{"change_id", "thread_ids", "before", "after", "reason"}],
 "applied_version": {"document_id", "version"} | null,
 "addressed_thread_ids": [str], "dropped": int, "left_out_thread_ids": [str],
 "model_id": str, "prompt_version": str}
```

`model_id` is the model that answered the pass (the one the call reports, so a capacity fallback
names the fallback; the `documents` surface's model only when a stand-in reports none), and
`prompt_version` is `REVISE_PROMPT_VERSION` (`lambda/shared/document_revision.py`), the version of
the prompts the pass sends. It is bumped with any change to those prompts, and a test pins each
version to a digest of the rendered prompts, so a prompt edit without a bump fails. A version an
applied pass writes carries both as `llm_metadata: {model, prompt_version}` (the shape a generated
persona records), so History can say which model and which prompt wrote it (tenet D4).

A thread answered by a version shows **Addressed in vN** (`addressed: {version, at, by_kind: user | ai}`,
null when none). `POST …/comments/addressed` on that version's path (over MCP:
`documents_mark_comments_addressed`) marks it (`addressed: true`, the
default) or clears it (`addressed: false`, the canvas's Undo of an applied pass, on the restored
version). Each call is one append to the thread's history, never written over or trimmed (D1); the
current mark is the newest entry when it is a mark. A thread's history holds at most 100 marks and
clears: one more answers **409** ("This comment has reached its limit of addressed marks; start a new
comment"), as a reply past 50 does. A full thread does not stop the others of the same call: they are
marked, then the call answers 409 saying some comments could not be marked and the others were. That
409 carries the machine-readable `code` `addressed_some_full` beside its `error` (a client reads it,
never the sentence). A reply or a status change clears nothing.

### Saving a proposal

The canvas saves the accepted changes through the normal document save (`PUT …/documents/{doc}`, one
new version) with `revise_job_id`: the job id of the pass whose proposal they came from (the client's
`reviseFromComments` result carries it as `job_id`). The server never takes a "this is a revise" on the
client's word: it records the version as a revise (`edit_kind` `revise`, the person in `edited_by`, and
`revise_job_id`) only when all of these hold, and otherwise answers **400** and writes nothing:

| Check | 400 message |
|---|---|
| The job is a Revise from comments pass of this project (it is read from the project's own job partition; an expired job, a day after it started, is gone) | That revision was not found in this project |
| It completed with outcome `proposal` | That revision has no proposal to save: it is still running, failed or only recommended |
| The person saving started it (the job's starter is the caller's subject) | That revision was started by someone else: save it as your own edit |
| The edited document is a PR/FAQ or PRD of the series the pass read (the pass stores it in its job when it starts) | That revision is of another document (another type: Comments are available on PR/FAQ and PRD documents only) |
| At least one of the pass's changes is **new** in the saved text relative to the version being edited, verbatim or as plain text (markup and whitespace aside, as anchors are found): a change with an `after` when the saved text holds that `after` more often than the edited version did (a text already in the document does not count by itself); a deletion (`after` empty) or a trim (an `after` that is a piece of its `before`) when its `before` occurs in the edited version and less often in the saved text, verbatim and as plain text (other markup on the same words is not a deletion), and its `after`, if any, is in the saved text and does not occur less often | This save does not hold a change from that revision |

Each of these 400s carries the machine-readable `code` `revise_refused` beside its `error` (except the
other document type's, which is the route's own check): the canvas reads the code, never the message,
and only on it keeps the draft, says the server's reason and offers **Save as my own edit** (the same
text as a plain edit). Any other 400 on such a save (a malformed `revise_job_id`, the content's own
checks) has no code and is the save's normal error.

`edit_kind` is the server's to record: one in the body is ignored, like any other key the route does
not read. A save without `revise_job_id` is a plain `edit`. An unchanged save (the same content and
title as the version edited) is the usual no-op (`unchanged: true`, nothing written), whatever pass it
names: the pass is not checked.

A checked save also records what wrote the changes it holds: `llm_metadata: {model,
prompt_version}`, the model and prompt version from the pass's own job `result` (the prompt version
the pass ran under, not the current one; the job itself is the row's `revise_job_id`). A pass whose
result names no model or prompt version adds no
`llm_metadata`: the server never guesses a model. The person is still the author (`edited_by`);
`llm_metadata` says which AI proposed the text.

## Share for review

**Share for review** (anyone who can edit the project) creates the series' review link,
`https://<your app>/review/<id>`, with a **Copy** button. One link per series at a time.

- **Who may open it:** anyone with the link who confirms an email address with an emailed code
  (the default), or only listed domains and addresses.
- **Expiry:** 7, 30 (default) or 90 days. **Turn off link** revokes it at once. An expired or turned
  off link answers "no longer valid". Its reviewers' comments stay.
- **A reviewer** signs in on the review page with an emailed code (the board pool, below), reads
  the **newest version** and comments or replies. They see only their own threads: never the team's
  internal comments, another reviewer's, or anyone's email address. They cannot resolve, delete or
  edit anything. Each reviewer may write 40 comments and replies a day on one link.
- A teammate signed in to the app who opens the link reviews with their app session.
- In the project, comments from the link are marked **Outside reviewer** with the reviewer's
  verified email address.
- **The link's id is a password.** Since 8.00.00 the platform stores it only as a hash (below,
  [How a link's id is stored](#how-a-links-id-is-stored)); the team can still copy the link while it is active.

### Sign-in and email

Reviewers use the same Cognito user pool as the [feedback boards](feature-requests.md)
(`voc-board-user-pool`), which every deployment has, with no flag:

| Deployment | Sign-in emails come from | How a person signs in |
|---|---|---|
| `-c emailFrom` set | Your address, through Amazon SES | New person: a confirmation code. Returning person: a one-time sign-in code (Email OTP) and a link. |
| No `-c emailFrom` | Cognito's own sender, `no-reply@verificationemail.com` | New person: a confirmation code. Returning person: a password-reset code; the page sets a fresh random password it never keeps. |

Cognito's own sender is limited to **50 emails a day per AWS account** (every user pool in the
account shares that quota) and may land in spam. Setting `-c emailFrom` lifts it
(see [deployment.md](deployment.md#participant-email-and-feedback-boards--c-emailfrom)).

A reviewer from outside the company can create their own account only on a deployment with
`-c boardSelfSignUp=true` (off by default,
[deployment.md](deployment.md#board-self-sign-up--c-boardselfsignup)); otherwise an administrator creates it,
naming the review link (`--client-metadata share_id=<shr_…>`), as that page shows.
The pool never auto-confirms a sign-up: the emailed code proves the inbox. A new account may be
created only for an email that an active review link (named in the sign-up) or a board admits.
The API re-checks the link and the verified email on every call.

## API

| Method | Path | Who | What |
|---|---|---|---|
| GET | `/projects/{id}/documents/{doc}/comments` | view | Every thread of the series, the link, `can_edit` |
| POST | `/projects/{id}/documents/{doc}/comments` | view | New thread `{text, anchor?: {exact, prefix?, suffix?, heading?}}` on this version |
| POST | `/projects/{id}/documents/{doc}/comments/{cid}/replies` | view | `{text}`; 409 past 50 replies |
| POST | `/projects/{id}/documents/{doc}/comments/{cid}/resolve` · `/reopen` | view | Change the status |
| DELETE | `/projects/{id}/documents/{doc}/comments/{cid}` | view + author or edit | Remove the thread |
| GET · POST · DELETE | `/projects/{id}/documents/{doc}/share` | view · edit · edit | The series' link; create `{audience?: {mode: anyone\|list, domains? (≤ 20), emails? (≤ 200)}, expires_in_days?: 1–90}` (an active link is returned as is); turn it off |
| POST | `/projects/{id}/documents/{doc}/persona-review` | edit | `{persona_ids?: [≤ 6]}` → 202 assist job; poll `GET /projects/{id}/jobs/{job_id}` |
| POST | `/projects/{id}/documents/{doc}/revise-from-comments` | edit | `{thread_ids?: [≤ 50]}` → 202 assist job (result above); 400 when no thread is waiting |
| POST | `/projects/{id}/documents/{doc}/comments/addressed` | edit | `{thread_ids: [≤ 50], addressed?: bool = true}` → `{threads}` marked addressed by `{doc}`'s own version (the server reads it), or cleared with `addressed: false`; ids not in the series are skipped, 404 when none is; 409 when a thread's history is full (the others still marked) |
| GET | `/review/{share_id}` | board authorizer | `{share, document, threads (own), viewer}` |
| POST | `/review/{share_id}/comments` | board authorizer | New thread on the newest version; 429 `rate_limited` past 40 a day |
| POST | `/review/{share_id}/comments/{cid}/replies` | board authorizer | A reply on one's own thread |

`/review/*` sits behind the board authorizer (the app pool and the board pool) on its own root
resource, throttled 10 rps / 20. It is served by the projects Lambda
(`lambda/shared/document_review_routes.py`) with the projects role's own grants.

## Storage

### How a link's id is stored

The id in a link's URL (`shr_` and 32 random hex characters) is what lets a reviewer in, so since 8.00.00 no row keys
or keeps it but one:

- Every row of a link is keyed by its **stored id**, `shk_` and the 64 hex characters of the id's SHA-256
  (`lambda/shared/review_share_audience.py` `share_key_id`): the link row, a workspace link's routing row, the link
  registries' rows, the reviewers' daily counters and a reviewer's threads (`share_id` there names the stored id).
  SHA-256, as the platform keeps its other random bearer secrets (a global MCP token's `secret_hash`, a participant's
  emailed `TOKEN#{sha}`), not the deployment's keyed digest, which is for addresses a reader could guess: the id is 128
  random bits, the board pool's PreSignUp trigger computes the hash with no key to read, and no lost key could
  orphan a live link.
- The series' `SHARE` pointer keeps the id itself (`raw_share_id`), and only while the link is active, so
  `GET …/share` still answers the link's `path`. **Turn off link** deletes the pointer. Once the link has expired the
  next read of the series' link (the comments panel, `GET …/share`, a new link) removes the id from the pointer (a
  read during the multi-workspace migration's freeze leaves that write to the next read), and
  the pointer's `ttl` (the link's expiry, with `-c enableProjectsTtl=true`) removes it from a series no one opens
  again. An expired id opens nothing either way.
- The public routes (`GET /review/{share_id}`, `POST /review/{share_id}/comments` and its replies) and the board
  pool's PreSignUp trigger hash the presented id before any read: `DOCSHARE#{stored}` is read first. A wrong id gets
  the same 404 as an expired link, after the same two point reads; no stored value is compared but the routed link's
  own id, in constant time. A stored hash presented as an id opens nothing (only an `shr_` id is looked up).
- **Links made before 8.00.00 (the legacy window).** There is no migration: such a link keeps its id as its stored
  id and works until it expires, found by the id when its hash finds no row. A link expires at most 90 days after it
  was made (the longest expiry, `MAX_EXPIRY_DAYS` in `lambda/shared/document_share.py`), so **90 days after the 8.00.00 deploy** no raw-keyed link admits
  anyone; its rows go with their `ttl` (30 days past expiry for the link, a month more for its registry row, with
  `-c enableProjectsTtl=true`), its project's delete, its workspace's delete or an erasure, which all read both shapes
  (`is_stored_share_id`). A later release can drop the raw lookup. Its reviewers' new counters and threads are keyed
  by its hash already.

All in the projects table. The keys below are the deployment's; a workspace's project prefixes them with
`WS#{ws}#` (`WS#{ws}#DCOMMENTS#…`, `WS#{ws}#DOCSHARE#{stored id}`, `WS#{ws}#DCRATE#…`, its own link registry
`WS#{ws}#DOCSHARE_IDS`), keeps its series list in the project's partition (`WS#{ws}#PROJECT#{id}` /
`COMMENT_SERIES#{series}`), and routes its link through a `DOCSHARE#{stored id}` row naming the workspace
(`lambda/shared/project_keys.py`, `lambda/shared/document_share.py`).

| Item | Key | Notes |
|---|---|---|
| Thread | `DCOMMENTS#{project}#{series}` / `C#{comment_id}` | Version, anchor, author (`user` / `persona` / `reviewer`), status, replies, `addressed_history` (append-only, at most 100 entries, never trimmed: `[{version, document_id, at, by_kind, by_sub, addressed: bool}]`, one `list_append` per call so two writers never drop each other's entry; past 100 a 409), `addressed` (the newest entry when it is a mark, else null; the API shows `{version, at, by_kind}`) |
| Revised version | `PROJECT#{project}` / the series' next row | A normal version row with `edit_kind: revise`, `edited_from_id`, `edited_by: {sub, kind}` and `llm_metadata: {model, prompt_version}` (none carried to later versions, nor to a restore): written by an applied pass (who asked) or by the person's save of a proposal (`PUT …/documents/{doc}` with `revise_job_id`, checked by the server; that row also keeps `revise_job_id`, and its `llm_metadata` comes from the pass's job result). `GET …/versions` lists each version's `llm_metadata` (null when no AI wrote it) with the model's display label, `model_label` (null for a model no longer offered); History shows "Revised from comments · <model>" |
| Pass's series | the assist job's `config.series_id` (voc-jobs, `PROJECT#{project}` / `JOB#{job_id}`, 1-day TTL) | The series the pass read, checked when its proposal is saved |
| Series' current link | `DCOMMENTS#{project}#{series}` / `SHARE` | Points at the link: its stored id in `share_id`, the id itself in `raw_share_id` while the link is active (since 8.00.00), a `ttl` at the link's expiry |
| Link | `DOCSHARE#{stored id}` / `META` | Audience, expiry, revoked; `ttl` 30 days past expiry; `share_id` the stored id (a link made before 8.00.00: its id) |
| The deployment's link registry | `DOCSHARE_IDS` / `{stored id}` | Every deployment link, a revoked one too, with its `project_id`, `series_id` and `created_at`, written in the link create's transaction, so an erasure by email finds every audience. Since 8.00.00 its `ttl` is a month past the link's own (`registry_ttl`), so with `-c enableProjectsTtl=true` the row goes a month after the link instead of staying until its project's delete (the audit row of that delete names a digest of the id), and never before the link; a workspace's registry row the same. Rows written before 8.00.00 get theirs from `voc-datalake/scripts/workspaces/review_link_registry_ttl_backfill.py --apply`: such a row's key is a legacy link's id itself, the secret its URL carried, which then goes with it. A row written since holds the link's stored id, the hash (above) |
| The deployment's series registry | `COMMENT_SERIES_IDS` / `{project}#{series}` | Every commented series (one of a project deleted on 7.09.05 or earlier too, until the one-off sweep below; a project's delete removes its threads, then this row), with its ids and `listed_at`; put if absent by the link create and a series' first thread; no `ttl` |
| Reviewer's daily writes | `DCRATE#{stored id}#{email digest}` / `{day}` | `ttl` 2 days; since 8.00.00 keyed by the id's hash, a legacy link's too |

Deleting a document does not delete its threads. They are unreachable once the series has no version left: every
reviewer route, a reply too, answers the link-gone 404. A project's delete deletes its review
links (each link row, its series' pointer and its registry row, each recorded), and no link can be made once that
delete has begun; it then deletes its threads too (D5): each series the project's
documents or the series registry name, recorded once (`AUDIT#delete` kind `comment_series`, the project and series
ids and `threads_deleted`, never content), its comment partition, then its registry row last
(`voc-datalake/lambda/shared/comment_series_delete.py`). A project deleted on 7.09.05 or earlier keeps what it left until the
one-off sweep (`voc-datalake/scripts/projects/sweep_deleted_project_reviews.py`) or an erasure by email.
