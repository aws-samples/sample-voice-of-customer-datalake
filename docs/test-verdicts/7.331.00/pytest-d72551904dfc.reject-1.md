---
item: 7.331.00
test: voc-datalake/lambda/email_intake/test/test_workspace_inboxes.py::test_an_unclaimed_local_part_is_the_deployments_as_before
digest: 9b06348aef1cdf04050f33ae908de5f43c6bca2ea008adaa3d8b0981a90fc9ae
verdict: REJECT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: false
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/email_intake/test/test_workspace_inboxes.py::test_an_unclaimed_local_part_is_the_deployments_as_before
```

Every run below is this command, run from the root of a scratch tree checked out at c92ac348a (the author's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A local part no workspace claims is decided for no one. In the scratch tree:

```diff
--- a/voc-datalake/lambda/email_intake/intake.py
+++ b/voc-datalake/lambda/email_intake/intake.py
@@ -416,2 +416,2 @@
-        if target is False:
-            deployment = True
+        if target is False:
+            pass
```

## Red

```
__________ test_an_unclaimed_local_part_is_the_deployments_as_before ___________
<scratch>/voc-datalake/lambda/email_intake/test/test_workspace_inboxes.py:54: in test_an_unclaimed_local_part_is_the_deployments_as_before
    [message] = queued(aws)
    ^^^^^^^^^
E   ValueError: not enough values to unpack (expected 1, got 0)
FAILED <scratch>/voc-datalake/lambda/email_intake/test/test_workspace_inboxes.py::test_an_unclaimed_local_part_is_the_deployments_as_before
============================== 1 failed in 0.33s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/email_intake/test/test_workspace_inboxes.py::test_an_unclaimed_local_part_is_the_deployments_as_before
============================== 1 passed in 0.37s ===============================
```

```
============================== 1 passed in 0.38s ===============================
```

```
============================== 1 passed in 0.40s ===============================
```

## Reasons

- **tests_item**: an email to a local part no workspace claims is the deployment's, as before.
- **real_path**: the worker's own `process_email` path (`email_intake/intake.py`, `state.py`, `raw_keep.py`) over moto's voc-watermarks, voc-aggregates, voc-workspaces, S3 and the queue, with the real claim read (`shared/workspace_routing.route_inbox`) and the workspace layer (`ws_table`). Only the model call is faked (the edge).
- **fails_on_break**: with the break above, the test is red at its own check (Red: no message is queued (a ValueError at the test's own unpacking of the one message)).
- **not_tautology**: the expected statuses, stamps, channels, keys and counters are the test's literals or rows read
  back from moto, not values the worker computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/email_intake/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.

## Why REJECT (train 47's (A), voc-eval2/1, at 688a5a0a4)

- **fails_on_break (false): no break of the rule is red at the test's own assertion.** The break above, and every other
  break of the rule I and a read-only drafting agent could find, is red by a crash inside the test before its assert:
  it queues no message or a second one (the test's `[message] = queued(aws)` unpacks into a ValueError), or a message
  without its stamp (the test's own subscript raises KeyError). The Red above is that crash, not an assertion.
- **The test-shape fix (for the item's author; the behaviour is unchanged):** A break of 'an unclaimed local part is the deployment's' either decides it for no one (nothing queued) or would route it to a workspace nothing names; the first is ValueError at `[message] = queued(aws)`. The test needs `[message] = queued(aws)` / `assert 'workspace_id' not in message` replaced by `assert [m.get('workspace_id') for m in queued(aws)] == [None]`.
  With that, a break of the rule is red at the assert itself (a list that differs), and the test is judged again.
