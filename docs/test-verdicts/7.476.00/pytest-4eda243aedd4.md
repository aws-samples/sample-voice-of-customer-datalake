---
item: 7.476.00
test: voc-datalake/lambda/shared/test/test_migration_mark_strict.py::test_mark_names_reads_no_row_as_no_mark_and_a_good_one_as_its_workspace
digest: 7827cffbd70db72b57e10a6dbbcee39701e742d465b704b650279924cf74ae2a
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/m3
sha: 698db5706011bbda3d798443396de5e31dc25818
tree: 25b4f4f77d93f4c95c05143483be2f1e07a8f1c7
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the cut-over, M3-4 part 2: the mark's writer (docs/multi-workspace.md, "The cut-over mark", step 4).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_mark_strict.py::test_mark_names_reads_no_row_as_no_mark_and_a_good_one_as_its_workspace
```

## Break

In `voc-datalake/lambda/shared/migration_mark.py`, `return None` became `return 'ws_00000000000000000000000000'  # voc-eval3 break`. In my scratch tree at train 31's frozen sha (698db5706) with the landing fixes staged (tree 25b4f4f7, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/migration_mark.py b/voc-datalake/lambda/shared/migration_mark.py
--- a/voc-datalake/lambda/shared/migration_mark.py
+++ b/voc-datalake/lambda/shared/migration_mark.py
@@ -56,7 +56,7 @@
     row) still lets it run. A failed read raises."""
     row = consistent_item(workspaces, MARK_KEY, MARK_READ_ATTRIBUTES)
     if row is None:
-        return None
+        return 'ws_00000000000000000000000000'  # voc-eval3 break
     ws = row.get(MIGRATED_TO)
     if not isinstance(ws, str) or not is_workspace_id(ws):
         raise MalformedMark
```

## Red

The test file run on this break; its section, red at its own assertion:

```
___ test_mark_names_reads_no_row_as_no_mark_and_a_good_one_as_its_workspace ____
voc-datalake/lambda/shared/test/test_migration_mark_strict.py:56: in test_mark_names_reads_no_row_as_no_mark_and_a_good_one_as_its_workspace
    assert mark_names(workspaces) is None
E   AssertionError: assert 'ws_00000000000000000000000000' is None
E    +  where 'ws_00000000000000000000000000' = mark_names(dynamodb.Table(name='voc-workspaces'))

FAILED voc-datalake/lambda/shared/test/test_migration_mark_strict.py::test_mark_names_reads_no_row_as_no_mark_and_a_good_one_as_its_workspace
========================= 6 failed, 53 passed in 2.82s =========================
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

voc-datalake/lambda/shared/test/test_migration_mark_strict.py .          [100%]

============================== 1 passed in 0.49s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_mark_strict.py .          [100%]

============================== 1 passed in 0.49s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_mark_strict.py .          [100%]

============================== 1 passed in 0.53s ===============================
```

## Reasons

`test_mark_names_reads_no_row_as_no_mark_and_a_good_one_as_its_workspace`: as its name says. Real path: the strict mark reader (shared/migration_mark.py ``mark_names``, shared/platform_workspaces.py ``migrating_default`` and ``marks_the_default``) on moto's voc-workspaces; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (6 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
