---
item: 7.538.00
test: voc-datalake/lambda/api/test/test_erasure_stable_id.py::TestARestart::test_of_a_job_from_before_takes_that_jobs_own_id[deployment]
digest: b54223c4902c871e7ff5c22f7e529660a8cacf53636b124af0642a8eaf6ad6c1
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-i/author
sha: 2038bc33e
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A stable erasure id that a restart reuses, and the re-key secret in a row of its own that lives at most 30 days past its last use (decided 2026-12-10).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_erasure_stable_id.py::TestARestart::test_of_a_job_from_before_takes_that_jobs_own_id[deployment]'
```

## Break

(Refitted to the code as it is now, the same rule: a job from before 7.538.00 (no erasure_id) gives a restart nothing to carry.) gives a restart nothing to carry.) 7.538.00's fix reverted: its own change to the six production files (api/settings_handler.py, jobs/retention/boards.py, handler.py, runs.py, shared/retention.py, scripts/workspaces/migration_feature_boards.py; commit 37139a4a8) applied in reverse, so a restart keys under a new id and the secret lives on the job row again. In my scratch tree at train 40's freeze (37139a4a8, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/settings_handler.py b/voc-datalake/lambda/api/settings_handler.py
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -2913,7 +2913,7 @@
             continue
         if job.get('status') != 'failed':
             return None
-        carried = job.get('erasure_id') or job.get('job_id')
+        carried = job.get('erasure_id')  # voc-eval3 break
         return carried if isinstance(carried, str) and ERASURE_ID_RE.match(carried) else None
     return None
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_erasure_stable_id.py F                 [100%]
voc-datalake/lambda/api/test/test_erasure_stable_id.py:63: in test_of_a_job_from_before_takes_that_jobs_own_id
E   AssertionError: assert 'er_01a28905fc4a' == 'er_000000000001'
E     
E     - er_000000000001
E     + er_01a28905fc4a
FAILED voc-datalake/lambda/api/test/test_erasure_stable_id.py::TestARestart::test_of_a_job_from_before_takes_that_jobs_own_id[deployment]
========================= 1 failed, 1 warning in 0.69s =========================
```

## Green

After `settings_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_erasure_stable_id.py .                 [100%]
========================= 1 passed, 1 warning in 0.65s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_erasure_stable_id.py .                 [100%]
========================= 1 passed, 1 warning in 0.63s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_erasure_stable_id.py .                 [100%]
========================= 1 passed, 1 warning in 0.62s =========================
```

## Reasons

`test_of_a_job_from_before_takes_that_jobs_own_id`: as its name says. This case: `deployment`. Real path: the erasure route (api/settings_handler.py) and voc-retention's job (jobs/retention/runs.py take_rekey_key, spend_rekey_key, handler.py) through their handlers over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (38 red in the run). Green 3/3 after the restore; no clock or sleep. Judged as the fix it proposes: its regression tests red with its own change reverted; the key row's own unit tests, which the revert removes, each red on a break of its rule. Pre-judged GO by me on 75c05cd9f (voc-lead.md 10:4x).
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); the test unchanged, its Break refitted by hand to the same rule on the code as it is now, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); the test unchanged, its Break refitted by hand to the same rule on the code as it is now, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); the test unchanged, its Break refitted by hand to the same rule on the code as it is now, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19), for its own evaluator, voc-eval3: train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19): train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
