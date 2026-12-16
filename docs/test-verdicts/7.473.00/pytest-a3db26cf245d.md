---
item: 7.473.00
test: voc-datalake/lambda/jobs/retention/test/test_email_sender_erasure.py::TestTheDeploymentsSenderRows::test_the_addresss_rows_of_the_window_are_deleted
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_email_sender_erasure.py::TestTheDeploymentsSenderRows::test_the_addresss_rows_of_the_window_are_deleted
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 30's frozen tip (the `tree` above) with its staged landing fix (tree ad970e4a) overlaid, on Python 3.15.2. The author's tree was not edited. Recorded at 5a86bab0d.

## Break

The deployment's job never erases the deployment's own sender rows (its first step skips them but still marks them done).

```diff
diff --git a/voc-datalake/lambda/jobs/retention/email_senders.py b/voc-datalake/lambda/jobs/retention/email_senders.py
--- a/voc-datalake/lambda/jobs/retention/email_senders.py
+++ b/voc-datalake/lambda/jobs/retention/email_senders.py
@@ -107,7 +107,7 @@
         if not cursor:
             here = workspaces.start(self._run, self._clock)
             if only is None:
-                self._erase_in(None)
+                pass  # voc-eval break
                 here[DEPLOYMENT_DONE] = True
             return here
         here = dict(cursor)
```

## Red

```
_ TestTheDeploymentsSenderRows.test_the_addresss_rows_of_the_window_are_deleted _
<scratch>/voc-datalake/lambda/jobs/retention/test/test_email_sender_erasure.py:105: in test_the_addresss_rows_of_the_window_are_deleted
    assert _sources(watermarks) & rows == set()
E   AssertionError: assert {'email_intak...1#2026-12-16'} == set()
E     
E     Extra items in the left set:
E     'email_intake#sender#3d9b196e8e2ece7005eb0ee1d1bd70a1#2026-12-16'
E     'email_intake#sender#3d9b196e8e2ece7005eb0ee1d1bd70a1#2026-12-14'
E     'email_intake#sender#3d9b196e8e2ece7005eb0ee1d1bd70a1#2026-12-12'
E     'email_intake#sender#3d9b196e8e2ece7005eb0ee1d1bd70a1#2026-12-13'
E     'email_intake#sender#3d9b196e8e2ece7005eb0ee1d1bd70a1#2026-12-11'
E     'email_intake#sender#3d9b196e8e2ece7005eb0ee1d1bd70a1#2026-12-15'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_email_sender_erasure.py::TestTheDeploymentsSenderRows::test_the_addresss_rows_of_the_window_are_deleted
============================== 1 failed in 0.50s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_email_sender_erasure.py::TestTheDeploymentsSenderRows::test_the_addresss_rows_of_the_window_are_deleted
============================== 1 passed in 0.45s ===============================
```

```
============================== 1 passed in 0.44s ===============================
```

```
============================== 1 passed in 0.49s ===============================
```

## Reasons

- **Tests the item.** The addresss rows of the window are deleted.
- **Real path.** The real retention worker's email-sender step (lambda/jobs/retention/email_senders.py) against moto, the deployment's, a listed workspace's and the migrating default's sender rows; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the deployment's job never erases the deployment's own sender rows (its first step skips them but still marks them done)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 30 as 7.473.00 (at 5a86bab0d, tree 627bd96c), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.473.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 09:11 split of train 65's records.
