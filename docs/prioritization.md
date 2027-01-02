# Prioritization

The Prioritization page (`/prioritization`) ranks proposals from every project against each other. A **row** is
one project's concrete set of scorable documents (for example a PR/FAQ, a PRD and a prototype). Everyone on the team
scores rows on the same metrics, and the page shows each row's team score. Administrators choose the metrics, once
for the whole workspace: per-person metrics could not add up to a team score, so there are none (the model most
product-discovery tools use).

## Using the page

- **Score a row.** Open a row, preview its documents and the collected feedback, set each metric from 1 to 5, add
  notes, and press **Save Scores**. Scoring needs view access to the row's project. The board hides rows whose
  project you cannot view (admins see every row).
- **Compose rows.** **Add row** picks the documents a new row holds; **Edit documents** changes a row. Both need edit
  access to the project. A project holds at most 50 rows (409 past it; since 8.00.00 the count is a row of its own, `ROWCOUNT#{project}`, moved in the same transaction as each row's create and delete, so the bound is exact and, after a project's first count, no request walks the whole board: a project prioritised before 8.00.00 has no stored count, so the first request that needs it counts it once with the old walk, `ensure_row_count` in `lambda/shared/prioritization_row_counts.py`). A row is locked once its first score lands, so later regeneration cannot change what
  reviewers scored: add another row to score a different combination. A project's only default row cannot be deleted.
  An admin can delete a row with at most 98 ballots; the row and its ballots go together.
- **Run a room vote.** **Open a room vote** (edit access) puts a public link and QR code on screen. Everyone in the
  room submits one anonymous ballot from their phone, with an optional name, at `/vote/{session_id}`; the ballots count
  toward the team score. A vote accepts up to 200 ballots, expires on its own, and ends with **Close the vote**. While
  a vote is open, opening another for the same row returns the open one.
- **Lineage labels.** A row shows whether its documents form one coherent chain, have missing lineage, or cross
  generations ([Keep both versions](#keep-both-versions-lineage-acknowledgement)). A locked row may be marked stale
  when a newer combination of the same document types exists; it stays scorable, and (since 8.00.00) its
  **Add a row with the newer documents** opens Add row with that combination ticked (the project's newest document of
  each type the row holds), so the newer documents get a row of their own while the locked row keeps its ballots.
- **Scoring setup.** **Scoring setup** edits the metrics, offered to whoever may save them: the board's own answer
  says so (`board_admin`, the save's own gate): the deployment's admins on its board, a workspace's admin on the
  workspace's (never the deployment's admins group there). Everyone else sees **How scoring works**. A row's
  **Delete** follows the same answer.

## The model

Each metric (an *axis*) is scored on a fixed **1–5 scale**; **0 means "not scored"**. Only names,
weights and directions are configurable.

On the page, an axis your saved ballot leaves unscored starts on its own **Not scored** stop, below
1 (shown as text and announced as "Not scored"), so any choice, 3 included, counts as a score.
**Clear** (or Home on the keyboard) takes an unsaved choice back to Not scored. An axis you already
saved runs 1–5 with no Not scored stop: a save never un-scores a stored axis (it reads 0 as "leave
unchanged").

| Field | Meaning |
|---|---|
| `id` | `^[a-z][a-z0-9_]{1,31}$`, minted by the server from the name, never changes |
| `builtin` | One of the four original metrics: `impact`, `time_to_market`, `strategic_fit`, `confidence` |
| `label` | Name, at most 40 characters. `null` on a built-in = the translated name |
| `description` | At most 160 characters. `null` on a built-in = the translated hint |
| `weight` | Whole number 0–100, relative: the composite divides by the sum of the weights used |
| `direction` | `higher_better` or `lower_better` (for example Effort: a 1 is good) |
| `low_label`, `high_label` | What 1 and 5 mean, at most 24 characters each; `null` = default words |
| `archived` | Kept, not shown, not scored, not counted. Metrics are archived, never deleted |

Ids that are never used (they would collide with ballot or aggregate fields): `notes`, `row_id`,
`reviewer`, `updated_at`, `voting_session`, `display_name`, `ballot_id`, `document_id`, `ttl`, `pk`,
`sk`, `score`, `scores`, `composite`, `reviewer_count`, `score_spread`, `axis_counts`, `axes`,
`config_version`, `rows`, `aggregates`. A name that slugs to one of them, or to an id already taken,
gets `_2`, `_3`… (`"Notes"` → `notes_2`; a name with no Latin letters → `metric`).

### The default setup

No stored setup means the four built-ins with the weights the page always used: impact 40, time to
market 30, strategic fit 20, confidence 10, all higher-is-better (`config_version` 0). The ids are
the ones existing ballots already carry, so **no ballot needs a migration**. The default lives in
`voc-datalake/schemas/prioritization-default-axes.json` (the frontend's offline default) and in
`lambda/shared/prioritization_axes.py` (`DEFAULT_AXES`); `test_prioritization_default_axes_lockstep.py`
keeps them identical.

## The composite

One ballot:

```
composite = Σ w · v' / Σ w     over the active metrics the ballot scored
v' = v            for higher_better
v' = 6 − v        for lower_better
```

An unscored metric (absent or 0) is left out of **both** sums, so a partial ballot is the score of
what it said, on the same 1–5 scale. A row's **team composite** is the same formula over the team's
per-metric means, each mean over the reviewers who scored that metric, so every vote counts —
a partial ballot (the owner's own, say) beside a full room ballot is not dropped. For fully scored
ballots this equals the mean of their composites. `score_spread` is the range of the *fully scored*
ballots' composites (every active metric with a weight above 0 scored; 0 below two of them). The server computes it
(`shared/prioritization_axes.composite`); the page uses the same arithmetic.

## Templates (in the editor)

Frontend-only presets on the same 1–5 scale. Applying one **archives** current metrics that are not
in it and adds or restores its own (reusing `impact` and `confidence` where they match). Nothing is
saved until the admin presses Save.

| Template | Metrics (weight) |
|---|---|
| Current default | impact 40, time to market 30, strategic fit 20, confidence 10 |
| RICE | reach 30, impact 30, confidence 20, effort 20 (lower is better) |
| ICE | impact 40, confidence 30, ease 30 |
| Value vs Effort | value 60, effort 40 (lower is better) |

## Storage

voc-aggregates, partition `PRIORITIZATION` (the board) and, since 8.00.00, `PRIORITIZATION_BALLOTS` (its ballots):

- `sk=CONFIG`: `{axes: [Axis], config_version, updated_at, updated_by}` (`updated_by` = the
  admin's name or username, never the email).
- Ballots, in `PRIORITIZATION_BALLOTS`: `sk=BALLOT#{row}#user:{sub}` or `BALLOT#{row}#anon:{id}`, each metric a
  top-level number named by its id. An archived metric's values stay on the ballot. A ballot written before 8.00.00
  is in `PRIORITIZATION` under the same sort key until it is moved (below).
- `sk=ROWCOUNT#{project}` (8.00.00): `{rows, project_id, updated_at}`, how many `ROW#` records of the project the
  board holds, moved in the same transaction as each row's create and delete (the 50-row bound, above); written once
  with a walk of the board for a project prioritised before it.
- A row (`sk=ROW#{row}`) may carry `lineage_ack = {document_ids (sorted), acknowledged_at,
  acknowledged_by}`: "Keep both versions", below. `acknowledged_by` is never published.
- A workspace's board is the same rows under `WS#{ws}#PRIORITIZATION`, its ballots under
  `WS#{ws}#PRIORITIZATION_BALLOTS`. Its export (8.00.00,
  `voc-datalake/lambda/jobs/workspace_export/prioritization.py`, entity `prioritization`) holds the setup (its editor
  by `updated_by_sub`, never the `updated_by` label), the rows (never `ballot_writes`), every ballot without its key
  (a signed-in reviewer's by `user:{sub}`, a room vote's reviewer as `anon`, never its ballot or session id), each
  score under the setup's metric ids, and the legacy `SCORES` map; the room votes' sessions are not exported. Each
  ballot goes out once, from either partition (a ballot in both, the newer copy's fields over the older one's), and the
  move's marker never does.

**Why the ballots have a partition of their own (8.00.00).** IAM pins a delete to a partition, never to a sort key.
While the ballots shared the board's partition, voc-retention's delete of an erased person's ballot, and the projects
API's row delete, reached every row of the board in IAM (its rows, its setup, every ballot); only the code held them to
the ballots. Since 8.00.00 both ballot writers (the page's save, a room vote) write to `PRIORITIZATION_BALLOTS`, which
holds ballots and the move's marker only, and those deletes are granted there. `lambda/shared/prioritization_ballots.py`
is the one place the partition, the marker and the merge are spelled.

**Moving the ballots written before 8.00.00.** Until a board's done marker exists (`PRIORITIZATION_BALLOTS` /
`MOVED`, a workspace's in `WS#{ws}#PRIORITIZATION_BALLOTS`), every reader and deleter reaches both partitions: the page
read, the recompose's freeze check, the row delete's one transaction (both copies of a ballot go, counted once in
`ballots_deleted`), a room vote's correction, voc-retention's erasures by email and by `ballot_id`, a workspace's
export, its hard delete and the orphan sweep below. A ballot in both partitions (a save landed in the new one before
the old one was moved: a save assigns only the fields it sends) reads as the old one with the new one's fields over it,
which is what the save would have stored in place. `scripts/projects/move_ballots.py` moves them, one board at a time
(the deployment's, `--workspace ws_…`, or `--all` with `--workspaces-table`; a workspace's `--apply` needs
`--workspaces-table` or `WORKSPACES_TABLE` too, its records' copy): a dry run lists how many there are; with
`--apply --operator ID`, for each one it copies the ballot with a conditional put (in one transaction with its row's
`ballot_writes`, so a row delete that listed the ballots before the copy is cancelled, not left with a copy behind),
reads the copy back and compares it, records the old one's removal first (`AUDIT#delete`, kind `prioritization_ballot`,
reason "moved: copy verified", the row id, the reviewer's key segment and the partition it moved to, never the scores
or notes; a workspace's record is copied into its own audit too), then deletes the old one only if it is unchanged
since it was read. Once a fresh read finds no ballot left in the board's partition, it writes the marker, after which
only the ballots' partition is read. A ballot changed between the steps is left and counted, and the marker waits for a
second run, which goes on from where the first stopped (a copy already verified is not written again, a record is put
only once). Its operator steps are in [deployment.md](deployment.md#move-the-prioritization-ballots-800). In 8.00.00
the boards' own partitions keep their ballot deletes (voc-retention's, the projects API's) for the ballots not moved
yet; **the release after 8.00.00 drops those deletes and the readers' second partition**, so every board must be
moved before it is deployed.

**What an erasure does to a ballot** ([source-policies.md](source-policies.md#retention-and-erasure)):
an erasure by email without a source resolves the address to the person's account (a verified email only) and
**deletes each of their ballots** (`sk=BALLOT#{row}#user:{sub}`, in the ballots' partition and, until the board is
moved, in the board's), one conditioned delete each. **The team's scores
change accordingly**: the read counts without the person's vote, so a row's means, `reviewer_count`, spread and
composite move, and a row left with no vote reads as the read already defines (its legacy pre-ballot value counts
again if it has one, else it reads as never scored). A row's `first_ballot_at` and `ballot_writes` are untouched. The
erasure is recorded: one record pair per job in `AUDIT#tombstone#prioritization` (`ballots#{job}` and
`ballots#{job}#done`), naming no board, row or person; the job row keeps the count. The table's point-in-time recovery
keeps the deleted rows for up to 35 days, as for every erasure. The same erasure removes `lineage_ack.acknowledged_by`
where it names them (a missing `acknowledged_by` marks an erased acknowledger) and turns `CONFIG.updated_by` into "Team
member" where they saved it (matched by the editor's sub the setup keeps, `updated_by_sub`, never shown; a setup saved before it was kept is never rewritten: when its label is their username or name, compared as stored, it is listed on the erasure's review list as `prioritization/config`, for an admin to re-save if it was them, which puts the saving admin's own name), cutting `acknowledged_at` and `updated_at` to the day. The deployment's
erasure walks the deployment's board and every workspace's (a former member's ballots stay on a board they left); a
workspace's own erasure, that workspace's board only. A room vote (`anon:`) holds no person key, and
its optional `display_name` is the voter's own words; since 8.00.00 it is erased by its `ballot_id`, which the vote
page shows the voter once their ballot is recorded: an admin starts an erasure with `field: ballot_id` and that id
(`POST /settings/erasure`, Administration → Privacy & access; 32 characters, no source), and voc-retention deletes that
ballot on every board the job walks (the deployment's job: its own board and every listed workspace's, the copy the
migration into `default` made among them; a workspace's own job: its board), its notes and name with it, the job's
record first (`AUDIT#tombstone#prioritization` / `room#{job}`, naming nothing but the job and its legal basis;
`lambda/jobs/retention/room_ballots.py`), counted in `board_ballots_erased`.

### Orphaned ballots

A row's delete takes its ballots in the same transaction, so a ballot whose row id names no row is one written
before rows existed (keyed by a document id, deliberately not migrated) or one a defect left. The board's read drops it
and logs `Discarded … prioritization ballot(s)` on every page load. `scripts/projects/remove_orphan_ballots.py`
(8.00.00) removes them for one board (the deployment's, or `--workspace ws_…`'s, whose `--apply` also needs
`--workspaces-table` or `WORKSPACES_TABLE`: each delete record is copied into the workspace's own `AUDIT#WS#{ws}`,
which its export reads, and the run refuses before any read without it), in both of its ballot partitions
until the board is moved (8.00.00): a dry run lists them by row and ballot kind; `--apply --operator ID` reads each one's row again (a row made meanwhile keeps its ballot), writes its
delete record first (`AUDIT#delete` in voc-aggregates, kind `prioritization_ballot`, the board's workspace, the row id
and the reviewer's key segment, never the scores or notes), then deletes it. A second run finds nothing.

## Routes

| Method | Path | Who | Answers |
|---|---|---|---|
| GET | `/projects/prioritization` | signed-in | adds `axes` (as configured, archived ones included with `archived: true`), `config_version` and `board_admin` (whether this caller administers the board: the setup save's and the row delete's own gate); `scores` and `aggregates` carry active metrics only; each aggregate has the per-metric means (top-level, keyed by id), `axis_counts`, `reviewer_count`, `score_spread`, `composite` (`null` when nothing weighted was scored) |
| GET | `/projects/prioritization/config` | signed-in | `{axes, config_version, updated_at, updated_by}` |
| PUT | `/projects/prioritization/config` | **the board's admins** (the deployment's `admins` group on its board; a workspace's admin role on the workspace's) | body `{axes: AxisInput[], base_version}` (an axis without `builtin`; a new one without `id`) → 200 `{success, axes, config_version, updated_at, updated_by}`; 400 with a plain message (1–8 metrics in use, at least one with a weight above 0, at most 20 including archived, unknown id, a metric left out — "archive it instead", a name missing or too long, a bad weight or direction); 403 for anyone else; 409 when `base_version` is not the stored version (someone else saved: reload) |
| PATCH | `/projects/prioritization` | signed-in | scores active metric ids only (1–5, clamped; 0/null = leave unchanged); an archived or unknown metric id → 400 |
| PUT | `/projects/prioritization` | signed-in | refused: the retired whole-map overwrite (kept so the path never reaches `PUT /projects/{id}`) |
| POST | `/projects/prioritization/rows` | edit on the project | ensure the project's default row exists (idempotent) and return it |
| POST | `/projects/prioritization/rows/compose` | edit on the project | a new row of the named document ids (409 past 50 rows per project) |
| PATCH | `/projects/prioritization/rows/{row_id}` | edit on the project | change an unballoted row's documents (409 once the row is locked) |
| PUT | `/projects/prioritization/rows/{row_id}/lineage-ack` | edit on the project | see [Keep both versions](#keep-both-versions-lineage-acknowledgement) |
| DELETE | `/projects/prioritization/rows/{row_id}` | the board's admins | the row and its ballots in one transaction (at most 98 ballots) |
| GET | `/voting-sessions/{id}/config` | public | adds `axes: [{id, label, description, low_label, high_label, direction, builtin}]` — active metrics, no weights (`[]` for a closed or unknown room) |
| POST | `/voting-sessions/{id}/submit` | public | scores active metric ids only; an archived or unknown id → 400 `reason: invalid` |

**A room vote opened or closed is recorded (8.00.00, TENETS.md D4).** Each accepted `POST /voting-sessions` that opens a
vote (not one that answers the vote already running) and each accepted `POST /voting-sessions/{id}/close` puts one
create-only audit row (`lambda/shared/write_audit.py`): a workspace's in its own `AUDIT#WS#{ws}`, the
deployment's in voc-aggregates' `AUDIT#write#{YYYY-MM-DD}`, with the route as declared, the row's and project's ids,
the actor's kind (`admin`, `user`, `mcp`, `agent`, `plan`), the release and the time. Never the facilitator's sub and
never the session id, which is the credential the room's QR carries. A row that cannot be written never fails the open
or the close; it is logged and counted (`WriteAuditFailures`). The rows have the shape of the write audit of the other
APIs (`lambda/shared/write_audit.py`).

## Keep both versions (lineage acknowledgement)

A row holding two versions of one document type (PRD v1 + PRD v2), or a document built from another
version of a type the row also holds, is labelled **Crosses generations**. The label is advisory and the
row stays scorable. When the row is composed that way on purpose, anyone who may edit its project can open
the row and press **Keep both versions**: the row then shows a neutral **Kept on purpose** label instead of
the warning, and **Undo** brings the warning back. Balloted (locked) rows can be marked too, because the
mark changes no document and no ballot.

`PUT /projects/prioritization/rows/{row_id}/lineage-ack` with `{project_id, acknowledged, document_ids}`
(edit access on the project). `document_ids` is the set the reviewer was looking at: a mark is refused
with **409** unless it equals the row's stored set (also when a recompose races the request), so a mark
always describes documents somebody saw. `acknowledged: false` removes the mark. 400 for a malformed body,
404 for a row that does not exist or belongs to another project. The row payload (`GET
/projects/prioritization`, every row write) carries `lineage_ack: {document_ids, acknowledged_at} | null`.

**The mark lapses on its own.** It names the document set it was given for, and the page applies it only
while the row holds exactly that set (`frontend/src/pages/Prioritization/lineageAck.ts`). Recompose the
row and the warning comes back, without anything clearing the stored record. Server half:
`lambda/shared/row_lineage_ack.py`.

Because the mark is about a set, it applies again if the row is later recomposed back to exactly that
set: the same documents were already marked as kept together on purpose, so nobody has to mark them a
second time. Press **Undo** to withdraw it for good. A row holding a document the project no longer has
cannot be marked (the documents on screen are not the row's stored set), and says so instead of offering
the button; an existing mark on such a row can still be undone. Withdrawing a mark from a row that holds
none changes nothing. The control is shown only to a caller who can edit the row's project (the project
list's `access.can_edit`; the route refuses anyone else with 403), so a viewer sees the row's lineage
label (**Kept on purpose** on a marked row) but no button.

**A room vote ends with its row or project.** Deleting a row (`DELETE /projects/prioritization/rows/{id}`)
or a project (`DELETE /projects/{id}`) closes the row's open session (`shared/voting_session_close.py`,
best effort). Whatever the close did, `GET /voting-sessions/{id}/config` and `POST .../submit` refuse a
session whose row or project is gone with **410** `reason: gone` (the ballot page says the proposal was
deleted), also when that session is closed or expired, and the facilitator `GET /voting-sessions/{id}` answers 404.

Saving the setup also bumps the read-cache config version (`docs/caching.md`). The AI assistant's
`get_prioritization` tool reads the setup from the GET and describes the active metrics by name,
share of the composite and direction.
