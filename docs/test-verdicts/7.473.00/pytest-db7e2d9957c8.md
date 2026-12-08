---
item: 7.473.00
test: voc-datalake/lambda/jobs/retention/test/test_email_sender_erasure.py::TestTheWorkspacesSenderRows::test_a_listed_workspaces_rows_are_deleted
digest: 2dfbdd84c98c8cfc7df75dc75671fa49f088707ce9f710b26729680f9f32ab57
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-i/author
sha: 5a86bab0d
tree: 627bd96ca9093c6dea643de8662f532c4a137f97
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
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_email_sender_erasure.py F   [100%]
voc-datalake/lambda/jobs/retention/test/test_email_sender_erasure.py:160: in test_a_listed_workspaces_rows_are_deleted
E   AssertionError: assert {'WS#ws_01JC3...6-12-08', ...} == set()
E     
E     Extra items in the left set:
E     'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#email_intake#sender#3d9b196e8e2ece7005eb0ee1d1bd70a1#2026-12-08'
E     'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#email_intake#sender#3d9b196e8e2ece7005eb0ee1d1bd70a1#2026-12-06'
E     'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#email_intake#sender#3d9b196e8e2ece7005eb0ee1d1bd70a1#2026-12-05'
E     'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9#email_intake#sender#3d9b196e8e2ece7005eb0ee1d1bd70a1#2026-12-06'
E     'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9#email_intake#sender#3d9b196e8e2ece7005eb0ee1d1bd70a1#2026-12-08'...
FAILED voc-datalake/lambda/jobs/retention/test/test_email_sender_erasure.py::TestTheWorkspacesSenderRows::test_a_listed_workspaces_rows_are_deleted
```

## Green

After `email_senders.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_email_sender_erasure.py .   [100%]
========================= 1 passed, 1 warning in 0.69s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_email_sender_erasure.py .   [100%]
========================= 1 passed, 1 warning in 0.71s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_email_sender_erasure.py .   [100%]
========================= 1 passed, 1 warning in 0.72s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A listed workspaces rows are deleted.
- **Real path.** The real retention worker's email-sender step (lambda/jobs/retention/email_senders.py) against moto, the deployment's, a listed workspace's and the migrating default's sender rows; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (each listed workspace's step erases nothing (the walk still moves on to the next workspace)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 30 as 7.473.00 (at 5a86bab0d, tree 627bd96c), the first record of this test. The Break, Red and Green above are this run's.
