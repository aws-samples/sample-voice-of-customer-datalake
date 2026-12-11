---
item: 7.319.00
test: voc-datalake/lambda/shared/test/test_inbox_hard_delete.py::test_the_completed_deletes_record_names_the_kept_claim
digest: 34feb92ecafc53b8d940b1b031055515acdce974c0f1a512c529526a321802f2
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The email inbox's settings per workspace (E1), behind the projects seam.
- Its three routes (`INBOX_ROUTES`: `GET`/`PUT /settings/email-inbox`, `POST .../feedback-type-dimension`) take their
  scope from the projects seam and act in the request's workspace for its own admins, the role read fresh: the
  workspace's own caps and counters, its own PII policy and dimensions, and the defaults when it has no row.
- One address per workspace, `{slug}@<domain>`: `address_enabled: true` claims `EMAIL_INBOX#{slug}` / `META` in
  voc-aggregates (`claim_inbox`, a conditional put of a new key naming the workspace and nothing else); the settings
  API writes nothing in voc-workspaces. A 409 refuses an address that is taken, reserved (the deployment's aliases and
  the system local parts) or not deployed, before anything is written. The claim is released when the row cannot be
  written, only if that save wrote it (an address already on keeps its claim); every save that leaves the address off
  releases any claim of the workspace's, and only its own (`release_inbox`, conditional on the claim naming it).
- The address is on only while the row says on and the claim names the workspace (`_address_on`, through
  `claimed_by`): the settings read it so, and a save that leaves `address_enabled` out keeps it as the page
  shows it (a row saying on without its claim stays off and is never claimed again).
- The workspace hard delete sweeps the inbox's caps and counters with its settings; the claim stays, as the slug
  guard does, and the completed delete's record says so (`KEPT`'s `inbox_claim`).
- With the seam off (`RESOLVE` off, as in production until the flip) the three routes are the deployment's, as
  before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_inbox_hard_delete.py::test_the_completed_deletes_record_names_the_kept_claim
```

Every run below is this command, run from the root of a scratch tree checked out at 7659a4429 (the author's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The completed delete's record names the claim by the engineering runtime's spelling. In the scratch tree:

```diff
--- a/voc-datalake/lambda/jobs/workspace_delete/handler.py
+++ b/voc-datalake/lambda/jobs/workspace_delete/handler.py
@@ -168,1 +168,1 @@
-    'inbox_claim': 'EMAIL_INBOX#{slug} in voc-aggregates (when its address was on), naming the workspace, kept with '
+    'inbox_claim': 'INBOX#{slug} in voc-aggregates (when its address was on), naming the workspace, kept with '
```

## Red

```
____________ test_the_completed_deletes_record_names_the_kept_claim ____________
<scratch>/voc-datalake/lambda/shared/test/test_inbox_hard_delete.py:19: in test_the_completed_deletes_record_names_the_kept_claim
    assert 'EMAIL_INBOX#{slug}' in KEPT['inbox_claim']
E   AssertionError: assert 'EMAIL_INBOX#{slug}' in 'INBOX#{slug} in voc-aggregates (when its address was on), naming the workspace, kept with the slug guard: it routes nothing to a workspace that is not active'
FAILED <scratch>/voc-datalake/lambda/shared/test/test_inbox_hard_delete.py::test_the_completed_deletes_record_names_the_kept_claim
============================== 1 failed in 0.50s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_inbox_hard_delete.py::test_the_completed_deletes_record_names_the_kept_claim
============================== 1 passed in 0.64s ===============================
```

```
============================== 1 passed in 0.44s ===============================
```

```
============================== 1 passed in 0.53s ===============================
```

## Reasons

- **tests_item**: the completed delete's record of what is kept names the inbox's claim by its key, `EMAIL_INBOX#{slug}`.
- **real_path**: the delete job's own module: `KEPT`, the table the job formats into the completed delete's audit row (`handler.py`, `kept = {name: text.format(...)}`); and `sweeps._settings`, the generator the settings sweep walks, called with a context naming the workspace's scope.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected key spelling and partitions are the test's literal and the inbox module's own key builders (`workspace_config_key`, `workspace_stats_key`), not the sweep's output.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
