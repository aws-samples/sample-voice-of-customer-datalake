---
item: 7.535.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py::test_a_restarted_erasure_under_a_new_job_makes_m3_refuse_by_name
digest: 4027eadbe1db883442d1d9b12f1662da1328e01366dcfbfca78c42dc142a9d75
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: b00a9ee685589fdf05ad165fd31be13e3a74c596
tree: 529f652d9b572359259105d12d7c2a484ba15ca2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The feedback boards' migration follow-up (on 7.520.00): a supporter erased between M2 and M3 counts once in default, and the audience rebuild no longer refuses into…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py::test_a_restarted_erasure_under_a_new_job_makes_m3_refuse_by_name
```

## Break

In `voc-datalake/lambda/jobs/retention/boards.py`, `return key` became `return bytes(32)  # voc-eval3 break`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/boards.py b/voc-datalake/lambda/jobs/retention/boards.py
--- a/voc-datalake/lambda/jobs/retention/boards.py
+++ b/voc-datalake/lambda/jobs/retention/boards.py
@@ -330,7 +330,7 @@
         key = b''
     if len(key) != _SECRET_BYTES:
         raise ValueError('an erasure re-keys a +1 only with its job row\'s own secret')
-    return key
+    return bytes(32)  # voc-eval3 break
 
 
 def _delete_folder(s3: Any, bucket: str, folder: str) -> int:
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_______ test_a_restarted_erasure_under_a_new_job_makes_m3_refuse_by_name _______
voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py:687: in test_a_restarted_erasure_under_a_new_job_makes_m3_refuse_by_name
    assert delta['families']['feedback_boards']['copied'] == 1  # the deployment's +1 under J1's key
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   assert 0 == 1

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py::test_a_restarted_erasure_under_a_new_job_makes_m3_refuse_by_name
======================= 10 failed, 207 passed in 34.78s ========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py .    [100%]

============================== 1 passed in 1.23s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py .    [100%]

============================== 1 passed in 1.14s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py .    [100%]

============================== 1 passed in 1.21s ===============================
```

## Reasons

Named, not fixed (until a stable erasure id: a planned follow-up): an erasure that failed partway after re-keying the deployment's +1 (job J1) and was started again (a new job, J2) re-keys default's copy to another key. The delta copies the deployment's +1 under J1's key, and delta-gone then finds default's J2 copy pointing at a source the deployment does not hold: M3 refuses ``delta_gone_unplaced`` by name, deleting nothing, so the two +1s it leaves in default never pass the cut-over unseen (the runbook's way out: docs/multi-workspace.md). Real path: voc-retention's erasure job (jobs/retention/boards.py, boards_rekey.py, runs.py, handler.py) through its handler over moto's tables, and M2's and M3's feature-boards step (scripts/workspaces/migrate_copy.py) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (10 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-g's patches (voc-lead.md 04:4x), re-judged here on voc-lead's carry fixes (a +1's tombstone create-only, every terminal write dropping the secret).
