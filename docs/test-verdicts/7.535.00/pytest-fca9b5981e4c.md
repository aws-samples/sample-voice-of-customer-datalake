---
item: 7.535.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py::test_a_restarted_erasure_under_a_new_job_makes_m3_refuse_by_name
digest: 3e61e5265851f2605ee3cae19fcb4fd74db2b3756d862ebb74e9bd73e40bcadd
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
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
@@ -328,7 +328,7 @@
         key = b''
     if len(key) != _SECRET_BYTES:
         raise ValueError('an erasure re-keys a +1 only with its job row\'s own secret')
-    return key
+    return bytes(32)  # voc-eval3 break
 
 
 def _delete_folder(s3: Any, bucket: str, folder: str) -> int:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py F    [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py:692: in test_a_restarted_erasure_under_a_new_job_makes_m3_refuse_by_name
E   assert 0 == 1
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py::test_a_restarted_erasure_under_a_new_job_makes_m3_refuse_by_name
========================= 1 failed, 1 warning in 1.39s =========================
```

## Green

After `boards.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py .    [100%]
========================= 1 passed, 1 warning in 1.48s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py .    [100%]
========================= 1 passed, 1 warning in 1.46s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py .    [100%]
========================= 1 passed, 1 warning in 1.53s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

Named, not fixed (until a stable erasure id: a planned follow-up): an erasure that failed partway after re-keying the deployment's +1 (job J1) and was started again (a new job, J2) re-keys default's copy to another key. The delta copies the deployment's +1 under J1's key, and delta-gone then finds default's J2 copy pointing at a source the deployment does not hold: M3 refuses ``delta_gone_unplaced`` by name, deleting nothing, so the two +1s it leaves in default never pass the cut-over unseen (the runbook's way out: docs/multi-workspace.md). Real path: voc-retention's erasure job (jobs/retention/boards.py, boards_rekey.py, runs.py, handler.py) through its handler over moto's tables, and M2's and M3's feature-boards step (scripts/workspaces/migrate_copy.py) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (10 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-g's patches (voc-lead.md 04:4x), re-judged here on voc-lead's carry fixes (a +1's tombstone create-only, every terminal write dropping the secret).
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.535.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 48 (at 6e6183324) as 7.535.00: 7.560.00 (75e92aa4a, the freeze fix and the REJECT rewrites) edited this test's file (test_migrate_copy_feature_boards.py), which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
