---
item: 7.520.00
test: voc-datalake/lambda/jobs/retention/test/test_board_rekey.py::test_a_copied_supports_rekey_points_its_marker_at_the_new_key
digest: d44e8cc652408f1c89cb72de356187165c83aca5650cb8b9953d6152b4bf6850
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

The test file run on this break; its section, red at its own assertion:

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

FAILED voc-datalake/lambda/jobs/retention/test/test_board_rekey.py::test_a_copied_supports_rekey_points_its_marker_at_the_new_key
======================== 7 failed, 210 passed in 35.37s ========================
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

voc-datalake/lambda/jobs/retention/test/test_board_rekey.py .            [100%]

============================== 1 passed in 0.36s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_board_rekey.py .            [100%]

============================== 1 passed in 0.37s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_board_rekey.py .            [100%]

============================== 1 passed in 0.37s ===============================
```

## Reasons

B5, the shared key: a +1 the migration copied into default keeps its copy markers through the re-key, its ``migrated_from.sk`` the NEW id (its ``pk`` and ``migrated_at`` as they were), so M3's delta finds the deployment's re-keyed +1 at the same key as the migration's own copy; and no attribute names the old, email-derived id (D5). Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (7 red in the run). Green 3/3 after the restore; no clock or sleep. Its D5 test renamed by 7.535.00; its break written here, at the freeze.
