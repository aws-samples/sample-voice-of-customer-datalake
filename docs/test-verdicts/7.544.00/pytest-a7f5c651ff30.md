---
item: 7.544.00
test: voc-datalake/lambda/api/test/test_erasure_stable_id_source.py::test_a_failure_of_another_source_gives_a_new_id[a source failed, none asked]
digest: a79c7f76695dce9c9c6a9798c999080726dacbc1ce145ccfb8cb5dfbf188dc6c
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-i/author
sha: b1c802826
tree: 921a6ec92b9df2cb4e2ebd4bf61b4f9d8d683d71
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

7.538.00's follow-ups from its carry.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_erasure_stable_id_source.py::test_a_failure_of_another_source_gives_a_new_id[a source failed, none asked]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 43's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at b1c802826.

## Break

A restart's erasure is matched without its source, so another source's failure is carried.

```diff
diff --git a/voc-datalake/lambda/api/settings_handler.py b/voc-datalake/lambda/api/settings_handler.py
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -2847,8 +2847,8 @@
     job is an erasure of its own. The list's one Query of the scope's own partition (shared/erasure_scope.py
     ``listed_jobs``)."""
     for job in listed_jobs(_configured_table(), context, MAX_LISTED_ERASURE_JOBS):
-        if (job.get('value_hash'), job.get('field'), job.get('source') or None) != (
-                value_hash, request.field, request.source or None):
+        if (job.get('value_hash'), job.get('field')) != (  # voc-eval break
+                value_hash, request.field):
             continue
         if job.get('status') != 'failed':
             return None
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_erasure_stable_id_source.py F          [100%]
voc-datalake/lambda/api/test/test_erasure_stable_id_source.py:32: in test_a_failure_of_another_source_gives_a_new_id
E   AssertionError: assert 'er_000000000000' == 'er_01a25fd31c5c'
E     
E     - er_01a25fd31c5c
E     + er_000000000000
FAILED voc-datalake/lambda/api/test/test_erasure_stable_id_source.py::test_a_failure_of_another_source_gives_a_new_id[a source failed, none asked]
========================= 1 failed, 1 warning in 0.70s =========================
```

## Green

After `settings_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_erasure_stable_id_source.py .          [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_erasure_stable_id_source.py .          [100%]
========================= 1 passed, 1 warning in 0.67s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_erasure_stable_id_source.py .          [100%]
========================= 1 passed, 1 warning in 0.67s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A failure of another source gives a new id.
- **Real path.** The real erasure start (lambda/api/settings_handler.py) through its route on moto, and the real retention job's setup (lambda/jobs/retention/handler.py) on moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a restart's erasure is matched without its source, so another source's failure is carried), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 43 as 7.544.00 (at b1c802826, tree 921a6ec9), the first record of this test. The Break, Red and Green above are this run's.
