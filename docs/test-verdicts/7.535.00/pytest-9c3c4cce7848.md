---
item: 7.535.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py::test_defaults_rekeyed_copy_names_the_new_key_and_never_the_old_id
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py::test_defaults_rekeyed_copy_names_the_new_key_and_never_the_old_id
```

## Break

In `voc-datalake/lambda/jobs/retention/boards_rekey.py`, `return {}` became `return {MIGRATED_FROM: {'pk': 'FR#x', 'sk': support_key(request_id, support_id)['sk']}}  # voc-eval3 break`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/boards_rekey.py b/voc-datalake/lambda/jobs/retention/boards_rekey.py
--- a/voc-datalake/lambda/jobs/retention/boards_rekey.py
+++ b/voc-datalake/lambda/jobs/retention/boards_rekey.py
@@ -66,7 +66,7 @@
     a row the migration did not copy."""
     source = row.get(MIGRATED_FROM)
     if not isinstance(source, Mapping) or 'pk' not in source:
-        return {}
+        return {MIGRATED_FROM: {'pk': 'FR#x', 'sk': support_key(request_id, support_id)['sk']}}  # voc-eval3 break
     return {MIGRATED_FROM: {'pk': source['pk'], 'sk': support_key(request_id, support_id)['sk']}}
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py F    [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py:610: in test_defaults_rekeyed_copy_names_the_new_key_and_never_the_old_id
E   assert (True, False) == (False, False)
E     
E     At index 0 diff: True != False
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py::test_defaults_rekeyed_copy_names_the_new_key_and_never_the_old_id
========================= 1 failed, 1 warning in 1.25s =========================
```

## Green

After `boards_rekey.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py .    [100%]
========================= 1 passed, 1 warning in 1.26s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py .    [100%]
========================= 1 passed, 1 warning in 1.23s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py .    [100%]
========================= 1 passed, 1 warning in 1.29s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

D5, kept: no attribute of default's re-keyed +1 names the old, email-derived id; its ``migrated_from`` is the deployment's new key and its ``migrated_at`` the copy's (the feature-requests table has no stream, so nothing reads it there); the deployment's own re-keyed +1 has no copy marker. Real path: voc-retention's erasure job (jobs/retention/boards.py, boards_rekey.py, runs.py, handler.py) through its handler over moto's tables, and M2's and M3's feature-boards step (scripts/workspaces/migrate_copy.py) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-g's patches (voc-lead.md 04:4x), re-judged here on voc-lead's carry fixes (a +1's tombstone create-only, every terminal write dropping the secret).
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.535.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 48 (at 6e6183324) as 7.535.00: 7.560.00 (75e92aa4a, the freeze fix and the REJECT rewrites) edited this test's file (test_migrate_copy_feature_boards.py), which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
