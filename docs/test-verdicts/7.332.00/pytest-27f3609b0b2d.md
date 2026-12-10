---
item: 7.332.00
test: voc-datalake/lambda/api/test/test_settings_classification.py::TestErasure::test_the_job_view_says_when_a_job_waits_for_the_migration
digest: d4d398f5317fdb9d6a6e1fb8d4e6961eb2494085fbae8e0f1e322620dd98047e
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: b00a9ee68
tree: ce31f8918d37edb802b39cb820b2dfe80f697a53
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
@@ -2810,7 +2810,8 @@
 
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
collected 1 item
voc-datalake/lambda/api/test/test_settings_classification.py F           [100%]
voc-datalake/lambda/api/test/test_settings_classification.py:193: in test_the_job_view_says_when_a_job_waits_for_the_migration
E   AssertionError: assert 'waiting_for' not in {'job_id': 'er_000000000002', 'waiting_for': None, 'deleted_items': 0, 'deleted_objects': 0, ...}
E    +  where {'job_id': 'er_000000000002', 'waiting_for': None, 'deleted_items': 0, 'deleted_objects': 0, ...} = <function erasure_job_view at 0xf8081338cbf0>({'job_id': 'er_000000000002'})
E    +    where <function erasure_job_view at 0xf8081338cbf0> = settings_handler.erasure_job_view
FAILED voc-datalake/lambda/api/test/test_settings_classification.py::TestErasure::test_the_job_view_says_when_a_job_waits_for_the_migration
========================= 1 failed, 1 warning in 1.23s =========================
```

## Green

After `settings_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_settings_classification.py .           [100%]
========================= 1 passed, 1 warning in 2.08s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_settings_classification.py .           [100%]
========================= 1 passed, 1 warning in 0.91s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_settings_classification.py .           [100%]
========================= 1 passed, 1 warning in 1.08s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The job view says when a job waits for the migration.
- **Real path.** The real retention worker's lock hold (`jobs/retention`) and the settings API's job view; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (the job view names `waiting_for` on every job, a job that is not waiting included), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/231 on voc-lead's train as 7.332.00 (at 3a35cad73, tree 6d50bd37), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 39 (at b00a9ee68) as 7.332.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
