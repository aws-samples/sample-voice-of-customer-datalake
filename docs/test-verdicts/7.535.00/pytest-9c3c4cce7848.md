---
item: 7.535.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py::test_defaults_rekeyed_copy_names_the_new_key_and_never_the_old_id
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

The test file run on this break; its section, red at its own assertion:

```
______ test_defaults_rekeyed_copy_names_the_new_key_and_never_the_old_id _______
voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py:609: in test_defaults_rekeyed_copy_names_the_new_key_and_never_the_old_id
    assert ('migrated_from' in in_the_deployment, 'migrated_at' in in_the_deployment) == (False, False)
E   assert (True, False) == (False, False)
E     
E     At index 0 diff: True != False
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py::test_defaults_rekeyed_copy_names_the_new_key_and_never_the_old_id
======================== 2 failed, 215 passed in 36.27s ========================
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

============================== 1 passed in 0.87s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py .    [100%]

============================== 1 passed in 0.94s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py .    [100%]

============================== 1 passed in 0.94s ===============================
```

## Reasons

D5, kept: no attribute of default's re-keyed +1 names the old, email-derived id; its ``migrated_from`` is the deployment's new key and its ``migrated_at`` the copy's (the feature-requests table has no stream, so nothing reads it there); the deployment's own re-keyed +1 has no copy marker. Real path: voc-retention's erasure job (jobs/retention/boards.py, boards_rekey.py, runs.py, handler.py) through its handler over moto's tables, and M2's and M3's feature-boards step (scripts/workspaces/migrate_copy.py) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-g's patches (voc-lead.md 04:4x), re-judged here on voc-lead's carry fixes (a +1's tombstone create-only, every terminal write dropping the secret).
