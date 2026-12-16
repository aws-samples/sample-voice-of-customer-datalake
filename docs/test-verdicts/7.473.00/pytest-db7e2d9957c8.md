---
item: 7.473.00
test: voc-datalake/lambda/jobs/retention/test/test_email_sender_erasure.py::TestTheWorkspacesSenderRows::test_a_listed_workspaces_rows_are_deleted
digest: 2c929adfdb5316dcfbe7918742661f9a917070b9cb9e9a07d3f492b9913458a2
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-i/author
sha: 4876bdbff
tree: baa4f181afd385e9101c7b935c30beb9b0f2d54b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The D5 bug rows, part 1: an erasure by email now reaches the email inbox's per-sender counters, the row 7.447.00 named and left unfixed (TENETS.md D5).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_email_sender_erasure.py::TestTheWorkspacesSenderRows::test_a_listed_workspaces_rows_are_deleted
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 30's frozen tip (the `tree` above) with its staged landing fix (tree ad970e4a) overlaid, on Python 3.15.2. The author's tree was not edited. Recorded at 5a86bab0d.

## Break

Each listed workspace's step erases nothing (the walk still moves on to the next workspace).

```diff
diff --git a/voc-datalake/lambda/jobs/retention/email_senders.py b/voc-datalake/lambda/jobs/retention/email_senders.py
--- a/voc-datalake/lambda/jobs/retention/email_senders.py
+++ b/voc-datalake/lambda/jobs/retention/email_senders.py
@@ -118,7 +118,7 @@
         if page:
             scope = scope_from_message({WORKSPACE_FIELD: page[0]})
             with workspaces.inside(scope):
-                self._erase_in(scope)
+                pass  # voc-eval break
             return {**here, 'ws': page[1:]}
         if here.get('listing_done') or self._workspaces is None:
             return None
```

## Red

```
____ TestTheWorkspacesSenderRows.test_a_listed_workspaces_rows_are_deleted _____
<scratch>/voc-datalake/lambda/jobs/retention/test/test_email_sender_erasure.py:160: in test_a_listed_workspaces_rows_are_deleted
    assert _sources(watermarks) & rows == set()
E   AssertionError: assert {'WS#ws_01JC3...6-12-16', ...} == set()
E     
E     Extra items in the left set:
E     'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#email_intake#sender#3d9b196e8e2ece7005eb0ee1d1bd70a1#2026-12-16'
E     'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#email_intake#sender#3d9b196e8e2ece7005eb0ee1d1bd70a1#2026-12-11'
E     'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9#email_intake#sender#3d9b196e8e2ece7005eb0ee1d1bd70a1#2026-12-14'
E     'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#email_intake#sender#3d9b196e8e2ece7005eb0ee1d1bd70a1#2026-12-14'
E     'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9#email_intake#sender#3d9b196e8e2ece7005eb0ee1d1bd70a1#2026-12-12'...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_email_sender_erasure.py::TestTheWorkspacesSenderRows::test_a_listed_workspaces_rows_are_deleted
============================== 1 failed in 0.52s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_email_sender_erasure.py::TestTheWorkspacesSenderRows::test_a_listed_workspaces_rows_are_deleted
============================== 1 passed in 0.55s ===============================
```

```
============================== 1 passed in 0.51s ===============================
```

```
============================== 1 passed in 0.52s ===============================
```

## Reasons

- **Tests the item.** A listed workspaces rows are deleted.
- **Real path.** The real retention worker's email-sender step (lambda/jobs/retention/email_senders.py) against moto, the deployment's, a listed workspace's and the migrating default's sender rows; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (each listed workspace's step erases nothing (the walk still moves on to the next workspace)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 30 as 7.473.00 (at 5a86bab0d, tree 627bd96c), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's 09:11 split of train 65's records.
