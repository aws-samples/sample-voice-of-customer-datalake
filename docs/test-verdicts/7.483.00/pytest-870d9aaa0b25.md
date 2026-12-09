---
item: 7.483.00
test: voc-datalake/lambda/shared/test/test_migration_mark_guard.py::test_with_no_default_at_all_only_the_guard_is_read
digest: 05e15616b79df45524d763e29694cf3037f215d7d9efcda3c9318ad4a4d856bf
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

3h-M3, the cut-over: under the freeze, a mark naming another workspace than the slug guard's default stops a deployment erasure, named, instead of letting it miss default's copies (7.505.00's review…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_mark_guard.py::test_with_no_default_at_all_only_the_guard_is_read
```

## Break

In `voc-datalake/lambda/shared/platform_workspaces.py`, `return None   # no default at all: one read, as before the mark existed` became `deployment_frozen(table)  # voc-eval3 break; return None`. In my scratch tree at train 31's frozen sha (698db5706) with the landing fixes staged (tree 25b4f4f7, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/platform_workspaces.py b/voc-datalake/lambda/shared/platform_workspaces.py
--- a/voc-datalake/lambda/shared/platform_workspaces.py
+++ b/voc-datalake/lambda/shared/platform_workspaces.py
@@ -231,7 +231,8 @@
     default)."""
     holder, status = _default_holder(table)
     if holder is None:
-        return None   # no default at all: one read, as before the mark existed
+        deployment_frozen(table)  # voc-eval3 break
+        return None
     if status == MIGRATING:
         return holder
     # under the freeze only, and strictly: a faulty mark raises (fails closed), never reaches nothing
```

## Red

The test file run on this break; its section, red at its own assertion:

```
______________ test_with_no_default_at_all_only_the_guard_is_read ______________
voc-datalake/lambda/shared/test/test_migration_mark_guard.py:58: in test_with_no_default_at_all_only_the_guard_is_read
    assert keys == [dict(DEFAULT_GUARD_KEY)]   # neither the freeze row nor the mark is read
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert [{'pk': 'SLUG...k': 'freeze'}] == [{'pk': 'SLUG...'sk': 'META'}]
E     
E     Left contains one more item: {'pk': 'MIGRATION#freeze', 'sk': 'freeze'}
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migration_mark_guard.py::test_with_no_default_at_all_only_the_guard_is_read
========================= 1 failed, 14 passed in 1.30s =========================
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

voc-datalake/lambda/shared/test/test_migration_mark_guard.py .           [100%]

============================== 1 passed in 0.44s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_mark_guard.py .           [100%]

============================== 1 passed in 0.43s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_mark_guard.py .           [100%]

============================== 1 passed in 0.44s ===============================
```

## Reasons

`test_with_no_default_at_all_only_the_guard_is_read`: as its name says. Real path: the strict mark reader (shared/migration_mark.py ``mark_names``, shared/platform_workspaces.py ``migrating_default`` and ``marks_the_default``) on moto's voc-workspaces; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
