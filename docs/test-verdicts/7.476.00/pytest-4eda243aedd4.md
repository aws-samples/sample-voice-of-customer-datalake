---
item: 7.476.00
test: voc-datalake/lambda/shared/test/test_migration_mark_strict.py::test_mark_names_reads_no_row_as_no_mark_and_a_good_one_as_its_workspace
digest: ba30c362769c55ccaf9bd95672e944e82dcca351bbb39b177ac2fdd2f0214957
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/m3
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

The recorded break replayed on this tree; the test red at its own assertion:

```
___ test_mark_names_reads_no_row_as_no_mark_and_a_good_one_as_its_workspace ____
voc-datalake/lambda/shared/test/test_migration_mark_strict.py:56: in test_mark_names_reads_no_row_as_no_mark_and_a_good_one_as_its_workspace
    assert mark_names(workspaces) is None
E   AssertionError: assert 'ws_00000000000000000000000000' is None
E    +  where 'ws_00000000000000000000000000' = mark_names(dynamodb.Table(name='voc-workspaces'))
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migration_mark_strict.py::test_mark_names_reads_no_row_as_no_mark_and_a_good_one_as_its_workspace
============================== 1 failed in 0.50s ===============================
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

============================== 1 passed in 0.52s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_mark_strict.py .          [100%]

============================== 1 passed in 0.52s ===============================
```

## Reasons

`test_mark_names_reads_no_row_as_no_mark_and_a_good_one_as_its_workspace`: as its name says. Real path: the strict mark reader (shared/migration_mark.py ``mark_names``, shared/platform_workspaces.py ``migrating_default`` and ``marks_the_default``) on moto's voc-workspaces; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (6 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
