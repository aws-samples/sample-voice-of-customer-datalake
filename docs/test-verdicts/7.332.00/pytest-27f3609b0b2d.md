---
item: 7.332.00
test: voc-datalake/lambda/api/test/test_settings_classification.py::TestErasure::test_the_job_view_says_when_a_job_waits_for_the_migration
digest: 217d0bbc032df7a245af49ecd9eb18706d8565d1e9387ef37c6c54c0b88cae03
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The migration lock's two follow-ups: a running erasure waiting for the migration lock says so in the erasure panel, beside its progress, so it never reads as stopped (the job view carries its row's `waiting_for`); a daily retention window starting makes a single try for the lock and no sleep, and skips when it is held.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_settings_classification.py::TestErasure::test_the_job_view_says_when_a_job_waits_for_the_migration
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to the train's landing-fixes commit (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3a35cad73, the train with its landing fixes.

## Break

The job view names `waiting_for` on every job, a job that is not waiting included.

```diff
diff --git a/voc-datalake/lambda/api/settings_handler.py b/voc-datalake/lambda/api/settings_handler.py
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -2820,7 +2820,8 @@
 
 def erasure_job_view(item: dict) -> dict:
     """The API's erasure ``Job`` (no keys; the erased value is never stored, only its hash)."""
-    view = {field: item.get(field) for field in ERASURE_VIEW_FIELDS if item.get(field) is not None}
+    view = {field: item.get(field) for field in ERASURE_VIEW_FIELDS
+            if item.get(field) is not None or field == 'waiting_for'}
     for counter in ERASURE_JOB_COUNTERS:
         view[counter] = _count(item.get(counter))
     # An erasure by email's de-identified board rows and workspace membership rows, and how many of the deleted items
```

## Red

```
E   AssertionError: assert 'waiting_for' not in {'job_id': 'er_000000000002', 'waiting_for': None, 'deleted_items': 0, 'deleted_objects': 0, ...}
E    +  where {'job_id': 'er_000000000002', 'waiting_for': None, 'deleted_items': 0, 'deleted_objects': 0, ...} = <function erasure_job_view at 0xfa120ab56400>({'job_id': 'er_000000000002'})
E    +    where <function erasure_job_view at 0xfa120ab56400> = settings_handler.erasure_job_view
FAILED <scratch>/voc-datalake/lambda/api/test/test_settings_classification.py::TestErasure::test_the_job_view_says_when_a_job_waits_for_the_migration
============================== 1 failed in 0.81s ===============================
```

(The assertion lines first above are from a rerun of the same break with `--tb=short`, the excerpt having left them out: red at the test's own assert.)

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_settings_classification.py::TestErasure::test_the_job_view_says_when_a_job_waits_for_the_migration
============================== 1 passed in 0.79s ===============================
```

```
============================== 1 passed in 0.84s ===============================
```

```
============================== 1 passed in 1.04s ===============================
```

## Reasons

- **Tests the item.** The job view says when a job waits for the migration.
- **Real path.** The real retention worker's lock hold (`jobs/retention`) and the settings API's job view; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (the job view names `waiting_for` on every job, a job that is not waiting included), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/231 on voc-lead's train as 7.332.00 (at 3a35cad73, tree 6d50bd37), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 39 (at b00a9ee68) as 7.332.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.332.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 87e705c5 at ad1817090 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at ad1817090 as 7.332.00, taken for voc-eval/248 (voc-eval's 19:13 split, agreed at 19:13, which gave voc-eval2 the moved entries outside voc-eval's items' files): a later carry or train 58's landing fix edited this test's file or its chain, which moved its digest.
