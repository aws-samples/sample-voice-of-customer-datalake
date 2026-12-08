---
item: 7.469.00
test: voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py::test_a_job_begun_before_the_mark_is_refused_named_when_it_resumes_after
digest: ce100f90b6d2fb48a3b87c4e400d582ec21c0b50ac45a3ea117b09385d328929
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: e1b8b3850
tree: 1ea02c5eaddf8745e4307efd1daf02a7ab97a2d1
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the cut-over, M3-4's reverse reach (the Mac's 08:51 decision (A), a precondition of the mark): past the mark, an erasure naming the migration's default also reaches the deployment's old keys.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py::test_a_job_begun_before_the_mark_is_refused_named_when_it_resumes_after
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 29's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e1b8b3850.

## Break

A job begun as default's own walk before the mark is no longer refused when it resumes after the mark; it flips and completes.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -414,7 +414,7 @@
     # selects nothing
     if carried and not as_deployment:
         raise ValueError('The run was carried as the deployment of a workspace no mark names')
-    if as_deployment and not carried and run['generation'] > 0:
+    if as_deployment and not carried and run['generation'] < 0:  # voc-eval break
         # begun as default's own walk before the mark: it would end having missed the deployment's originals
         raise DefaultJobBegunBeforeTheMark
     if as_deployment:
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py F          [100%]
voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py:94: in test_a_job_begun_before_the_mark_is_refused_named_when_it_resumes_after
E   AssertionError: assert 'completed' == 'failed'
E     
E     - failed
E     + completed
FAILED voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py::test_a_job_begun_before_the_mark_is_refused_named_when_it_resumes_after
========================= 1 failed, 1 warning in 0.56s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py .          [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py .          [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py .          [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A job begun before the mark is refused named when it resumes after.
- **Real path.** The real retention worker's handler (lambda/jobs/retention/handler.py, runs.py, migration_hold.py, engineering_lineage.py) against moto through its own job rows; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a job begun as default's own walk before the mark is no longer refused when it resumes after the mark; it flips and completes), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 29 as 7.469.00 (at e1b8b3850, tree 1ea02c5e), the first record of this test. The Break, Red and Green above are this run's.
