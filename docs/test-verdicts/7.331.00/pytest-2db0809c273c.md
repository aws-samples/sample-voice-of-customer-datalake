---
item: 7.331.00
test: voc-datalake/lambda/email_intake/test/test_workspace_inboxes.py::test_a_workspaces_dedupe_rows_are_its_own_and_listed_for_its_delete
digest: fcc9a1f0072561dc6b60b27aa91b66c79f266d5be70d6318887d6bbed51d71ee
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: 0999139bb
tree: 7408e547c93b8eabe819f2c5a6e65d55ba0d4bc0
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The email intake worker routes an email to the workspace whose inbox claims its address (E2), on E1's claim.
- A recipient local part at the inbound domain that a workspace claims (`EMAIL_INBOX#{local}` / `META` in
  voc-aggregates, E1; read by `route_inbox`: `claimed_by`, then the workspace's META status in voc-workspaces) is that
  workspace's while the workspace is active and its settings row reads `address_enabled` (both, never one alone). The
  deployment's aliases (never routed, even if claimed) and a local part no workspace claims are the deployment's, as
  before. An address that is off, or a workspace not active, decides nothing and never sends the email to the
  deployment. At most 5 workspaces an email, each decided on its own state.
- Every target is decided before a deferral or error is raised; each deferring target counts its own deferral, and a
  target already decided is never decided twice when the email comes back.
- A workspace's own rows go through `ws_table`: its dedupe rows (each listed first in `WS#{ws}#WATERMARK_KEYS` for its
  hard delete), caps, counters and model budget; its own source profile; its raw copy under
  `ws/{ws}/raw/email_intake/`; its message queued stamped through `workspace_payload`.
- Without voc-workspaces (`WORKSPACES_TABLE` unset) every email is the deployment's.
- The worker reads nothing of voc-workspaces but a claiming workspace's status. The settings' `_address_on` is off
  while the inbox is not deployed (E1's commit review).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/email_intake/test/test_workspace_inboxes.py::test_a_workspaces_dedupe_rows_are_its_own_and_listed_for_its_delete
```

Every run below is this command, run from the root of a scratch tree checked out at c92ac348a (the author's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A workspace's dedupe row is written without its directory row. In the scratch tree:

```diff
--- a/voc-datalake/lambda/email_intake/state.py
+++ b/voc-datalake/lambda/email_intake/state.py
@@ -153,3 +153,3 @@
-        if self.workspace is not None:
-            self._aggregates.put({**watermark_directory_key(self.workspace, EMAIL_INTAKE_SOURCE, tail),
-                                  'ttl': ttl + int(DIRECTORY_MARGIN.total_seconds())})
+        if False:
+            self._aggregates.put({**watermark_directory_key(self.workspace, EMAIL_INTAKE_SOURCE, tail),
+                                  'ttl': ttl + int(DIRECTORY_MARGIN.total_seconds())})
```

## Red

```
_____ test_a_workspaces_dedupe_rows_are_its_own_and_listed_for_its_delete ______
<scratch>/voc-datalake/lambda/email_intake/test/test_workspace_inboxes.py:92: in test_a_workspaces_dedupe_rows_are_its_own_and_listed_for_its_delete
    assert {f'WS#{WS_A}#{row["sk"]}' for row in listed} == sources
E   AssertionError: assert set() == {'WS#ws_01JC3...d1067030b147'}
E     
E     Extra items in the right set:
E     'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#email_intake#sender#88ccde47d4d75cdd5329fbbdadd42273#2026-03-02'
E     'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#email_intake#thread#thr_02ef8598611a6cf417a0d1067030b147'
E     'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#email_intake#subject#50c78a0aa8d7fd8c53ce71820939c82e'
E     'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#email_intake#message#em_02ef8598611a6cf417a0d1067030b147'
E     'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#email_intake#content#d563f6bd271d90ec1e70b556014c0291'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/email_intake/test/test_workspace_inboxes.py::test_a_workspaces_dedupe_rows_are_its_own_and_listed_for_its_delete
============================== 1 failed in 0.41s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/email_intake/test/test_workspace_inboxes.py::test_a_workspaces_dedupe_rows_are_its_own_and_listed_for_its_delete
============================== 1 passed in 0.38s ===============================
```

```
============================== 1 passed in 0.39s ===============================
```

```
============================== 1 passed in 0.39s ===============================
```

## Reasons

- **tests_item**: a workspace's dedupe rows are under its own `WS#{ws}#email_intake#` keys, each listed in its watermark directory, which expires three days after its row.
- **real_path**: the worker's own `process_email` path (`email_intake/intake.py`, `state.py`, `raw_keep.py`) over moto's voc-watermarks, voc-aggregates, voc-workspaces, S3 and the queue, with the real claim read (`shared/workspace_routing.route_inbox`) and the workspace layer (`ws_table`). Only the model call is faked (the edge).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected statuses, stamps, channels, keys and counters are the test's literals or rows read
  back from moto, not values the worker computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/email_intake/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree 7408e547 at 0999139bb (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
