---
item: 7.331.00
test: voc-datalake/lambda/email_intake/test/test_workspace_inboxes.py::test_a_workspaces_caps_and_counters_are_its_own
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/email_intake/test/test_workspace_inboxes.py::test_a_workspaces_caps_and_counters_are_its_own
```

Every run below is this command, run from the root of a scratch tree checked out at c92ac348a (the author's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

Two walls taken down together: a workspace's counters are kept under the deployment's stats key, and its state writes past the workspace's view. In the scratch tree:

```diff
--- a/voc-datalake/lambda/email_intake/state.py
+++ b/voc-datalake/lambda/email_intake/state.py
@@ -90,1 +90,1 @@
-        self._view = None if workspace is None else ws_table(workspace, table, key_attribute)
+        self._view = None
@@ -162,1 +162,1 @@
-        return stats_key(self.day) if self.workspace is None else workspace_stats_key(self.workspace.ws, self.day)
+        return stats_key(self.day)
```

## Red

```
_______________ test_a_workspaces_caps_and_counters_are_its_own ________________
<scratch>/voc-datalake/lambda/email_intake/test/test_workspace_inboxes.py:112: in test_a_workspaces_caps_and_counters_are_its_own
    stats = aws['aggregates'].get_item(Key=inbox.workspace_stats_key(WS_A, DAY))['Item']
            ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   KeyError: 'Item'
FAILED <scratch>/voc-datalake/lambda/email_intake/test/test_workspace_inboxes.py::test_a_workspaces_caps_and_counters_are_its_own
============================== 1 failed in 0.41s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/email_intake/test/test_workspace_inboxes.py::test_a_workspaces_caps_and_counters_are_its_own
============================== 1 passed in 0.65s ===============================
```

```
============================== 1 passed in 0.41s ===============================
```

```
============================== 1 passed in 0.45s ===============================
```

## Reasons

- **tests_item**: a workspace's email counts on its own counters (the deployment's untouched), and its own cap defers it.
- **real_path**: the worker's own `process_email` path (`email_intake/intake.py`, `state.py`, `raw_keep.py`) over moto's voc-watermarks, voc-aggregates, voc-workspaces, S3 and the queue, with the real claim read (`shared/workspace_routing.route_inbox`) and the workspace layer (`ws_table`). Only the model call is faked (the edge).
- **fails_on_break**: with the break above, the test is red at its own check (Red: A's counters row is absent (a KeyError at the test's own read of it)). Two walls hold this test, each alone: the workspace's own stats key, and the workspace layer (`ws_table`), which refuses any key outside the workspace. With only the key broken, the test fails as the layer's `OutOfScopeError`, before its assertion; the break above takes down both.
- **not_tautology**: the expected statuses, stamps, channels, keys and counters are the test's literals or rows read
  back from moto, not values the worker computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/email_intake/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree 7408e547 at 0999139bb (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
