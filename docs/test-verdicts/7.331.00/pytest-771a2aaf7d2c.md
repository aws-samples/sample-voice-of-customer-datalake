---
item: 7.331.00
test: voc-datalake/lambda/email_intake/test/test_workspace_inboxes.py::test_without_voc_workspaces_every_email_is_the_deployments
digest: c19715434baea7cd2ff9b97030f93a3fa1f5c9b9bbbd116bf609944c0955128e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: 6e6183324
tree: 789524e2c5e9696aa921bf2064c0fa79ab2568e9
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/email_intake/test/test_workspace_inboxes.py::test_without_voc_workspaces_every_email_is_the_deployments
```

Every run below is this command, run from the root of a scratch tree checked out at c92ac348a (the author's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

Without voc-workspaces an email is decided for no one. (Refitted at train 47's (A), 688a5a0a4: Without voc-workspaces the worker still routes a claimed address to its workspace, on the claim in voc-aggregates alone (no status read).) In the scratch tree:

```diff
--- a/voc-datalake/lambda/email_intake/intake.py
+++ b/voc-datalake/lambda/email_intake/intake.py
@@ -408,2 +408,2 @@
-    if ctx.workspaces is None or not aliases:
-        return True, [], ()
+    if not aliases:
+        return True, [], ()
--- a/voc-datalake/lambda/shared/workspace_routing.py
+++ b/voc-datalake/lambda/shared/workspace_routing.py
@@ -241,3 +241,5 @@
-    if not is_workspace_id(ws):
-        raise Unroutable
-    return _routed(workspaces, ws)
+    if not is_workspace_id(ws):
+        raise Unroutable
+    if workspaces is None:
+        return RoutedWorkspace(WorkspaceScope(ws))
+    return _routed(workspaces, ws)
```

## Red

```
__________ test_without_voc_workspaces_every_email_is_the_deployments __________
<scratch>/voc-datalake/lambda/email_intake/test/test_workspace_inboxes.py:79: in test_without_voc_workspaces_every_email_is_the_deployments
    assert 'workspace_id' not in message
E   assert 'workspace_id' not in {'id': 'em_02ef8598611a6cf417a0d1067030b147', 'source_platform': 'email_intake', 'text': 'Hello,\n\nThe checkout fails...my card. It says "card declined"\nalthough the card works everywhere else.', 'created_at': '2026-03-02T09:00:00Z', ...}
FAILED <scratch>/voc-datalake/lambda/email_intake/test/test_workspace_inboxes.py::test_without_voc_workspaces_every_email_is_the_deployments
============================== 1 failed in 0.47s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/email_intake/test/test_workspace_inboxes.py::test_without_voc_workspaces_every_email_is_the_deployments
============================== 1 passed in 0.43s ===============================
```

```
============================== 1 passed in 0.43s ===============================
```

```
============================== 1 passed in 0.47s ===============================
```

## Reasons

- **tests_item**: without voc-workspaces every email is the deployment's, with no workspace stamp.
- **real_path**: the worker's own `process_email` path (`email_intake/intake.py`, `state.py`, `raw_keep.py`) over moto's voc-watermarks, voc-aggregates, voc-workspaces, S3 and the queue, with the real claim read (`shared/workspace_routing.route_inbox`) and the workspace layer (`ws_table`). Only the model call is faked (the edge).
- **fails_on_break**: with the break above, the test is red at its own check (Red: no message is queued (a ValueError at the test's own unpacking of the one message)).
- **not_tautology**: the expected statuses, stamps, channels, keys and counters are the test's literals or rows read
  back from moto, not values the worker computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/email_intake/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree 789524e2 at 6e6183324 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
