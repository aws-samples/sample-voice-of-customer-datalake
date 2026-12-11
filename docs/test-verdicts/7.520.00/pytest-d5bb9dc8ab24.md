---
item: 7.520.00
test: voc-datalake/lambda/jobs/retention/test/test_board_rekey.py::test_a_copied_supports_rekey_points_its_marker_at_the_new_key
digest: 6b43226d7601ba67fb27a4d908bd955708b851589158845ea71d33f4a727559b
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2, the feedback boards' copy step, B5 (on 7.515.00): the deployment's feedback boards move into default, and M1 no longer refuses them.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_board_rekey.py::test_a_copied_supports_rekey_points_its_marker_at_the_new_key
```

## Break

In `voc-datalake/lambda/jobs/retention/boards_rekey.py`, `return {MIGRATED_FROM: {'pk': source['pk'], 'sk': support_key(request_id, support_id)['sk']}}` became `return {MIGRATED_FROM: dict(source)}  # voc-eval3 break`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/boards_rekey.py b/voc-datalake/lambda/jobs/retention/boards_rekey.py
--- a/voc-datalake/lambda/jobs/retention/boards_rekey.py
+++ b/voc-datalake/lambda/jobs/retention/boards_rekey.py
@@ -67,7 +67,7 @@
     source = row.get(MIGRATED_FROM)
     if not isinstance(source, Mapping) or 'pk' not in source:
         return {}
-    return {MIGRATED_FROM: {'pk': source['pk'], 'sk': support_key(request_id, support_id)['sk']}}
+    return {MIGRATED_FROM: dict(source)}  # voc-eval3 break
 
 
 def request_id_of(row: Mapping[str, Any]) -> str:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
________ test_a_copied_supports_rekey_points_its_marker_at_the_new_key _________
voc-datalake/lambda/jobs/retention/test/test_board_rekey.py:89: in test_a_copied_supports_rekey_points_its_marker_at_the_new_key
    assert row[MIGRATED_FROM] == {'pk': f'FR#{REQUEST}', 'sk': f'SUP#{new_id}'}
E   AssertionError: assert {'pk': 'FR#fr...29087cea5621'} == {'pk': 'FR#fr...a425e3345b19'}
E     
E     Omitting 1 identical items, use -vv to show
E     Differing items:
E     {'sk': 'SUP#sup_7c2729087cea5621'} != {'sk': 'SUP#sup_aa6da425e3345b19'}
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_board_rekey.py::test_a_copied_supports_rekey_points_its_marker_at_the_new_key
============================== 1 failed in 0.38s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_board_rekey.py .            [100%]

============================== 1 passed in 0.35s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_board_rekey.py .            [100%]

============================== 1 passed in 0.33s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_board_rekey.py .            [100%]

============================== 1 passed in 0.33s ===============================
```

## Reasons

B5, the shared key: a +1 the migration copied into default keeps its copy markers through the re-key, its ``migrated_from.sk`` the NEW id (its ``pk`` and ``migrated_at`` as they were), so M3's delta finds the deployment's re-keyed +1 at the same key as the migration's own copy; and no attribute names the old, email-derived id (D5). Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (7 red in the run). Green 3/3 after the restore; no clock or sleep. Its D5 test renamed by 7.535.00; its break written here, at the freeze.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
