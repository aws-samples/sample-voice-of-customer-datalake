---
item: 7.331.00
test: voc-datalake/lambda/email_intake/test/test_workspace_inboxes.py::test_a_workspaces_raw_copy_is_under_its_own_prefix_by_its_own_profile
digest: 9b06348aef1cdf04050f33ae908de5f43c6bca2ea008adaa3d8b0981a90fc9ae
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/email_intake/test/test_workspace_inboxes.py::test_a_workspaces_raw_copy_is_under_its_own_prefix_by_its_own_profile
```

Every run below is this command, run from the root of a scratch tree checked out at c92ac348a (the author's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A workspace's raw copy is written under the deployment's prefix. In the scratch tree:

```diff
--- a/voc-datalake/lambda/email_intake/raw_keep.py
+++ b/voc-datalake/lambda/email_intake/raw_keep.py
@@ -41,1 +41,1 @@
-    target = RawTarget(bucket, EMAIL_INTAKE_SOURCE, datetime.now(UTC).date(), archive_key_stem(item_id), scope)
+    target = RawTarget(bucket, EMAIL_INTAKE_SOURCE, datetime.now(UTC).date(), archive_key_stem(item_id))
```

## Red

```
____ test_a_workspaces_raw_copy_is_under_its_own_prefix_by_its_own_profile _____
<scratch>/voc-datalake/lambda/email_intake/test/test_workspace_inboxes.py:156: in test_a_workspaces_raw_copy_is_under_its_own_prefix_by_its_own_profile
    assert keys[0].startswith(f'ws/{WS_A}/raw/email_intake/')
E   AssertionError: assert False
E    +  where False = <built-in method startswith of str object at 0xfae18580ec30>('ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/raw/email_intake/')
E    +    where <built-in method startswith of str object at 0xfae18580ec30> = 'raw/email_intake/2026/12/11/em_02ef8598611a6cf417a0d1067030b147/805a76904d4115ba.eml'.startswith
FAILED <scratch>/voc-datalake/lambda/email_intake/test/test_workspace_inboxes.py::test_a_workspaces_raw_copy_is_under_its_own_prefix_by_its_own_profile
============================== 1 failed in 0.42s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/email_intake/test/test_workspace_inboxes.py::test_a_workspaces_raw_copy_is_under_its_own_prefix_by_its_own_profile
============================== 1 passed in 0.40s ===============================
```

```
============================== 1 passed in 0.40s ===============================
```

```
============================== 1 passed in 0.39s ===============================
```

## Reasons

- **tests_item**: a workspace's raw copy is kept once, under its own `ws/{ws}/raw/email_intake/`, and its message names it.
- **real_path**: the worker's own `process_email` path (`email_intake/intake.py`, `state.py`, `raw_keep.py`) over moto's voc-watermarks, voc-aggregates, voc-workspaces, S3 and the queue, with the real claim read (`shared/workspace_routing.route_inbox`) and the workspace layer (`ws_table`). Only the model call is faked (the edge).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected statuses, stamps, channels, keys and counters are the test's literals or rows read
  back from moto, not values the worker computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/email_intake/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
