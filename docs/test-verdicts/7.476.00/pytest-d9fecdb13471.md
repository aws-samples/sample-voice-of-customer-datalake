---
item: 7.476.00
test: voc-datalake/lambda/shared/test/test_migration_mark_strict.py::test_once_the_freeze_is_gone_a_malformed_mark_reaches_nothing
digest: b843bbbfcff60c88b02f93abb1a7017c133371cce0847ad4df784f75cc286856
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_mark_strict.py::test_once_the_freeze_is_gone_a_malformed_mark_reaches_nothing
```

## Break

In `voc-datalake/lambda/shared/platform_workspaces.py`, `return None` became `return holder  # voc-eval3 break`. In my scratch tree at train 31's frozen sha (698db5706) with the landing fixes staged (tree 25b4f4f7, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/platform_workspaces.py b/voc-datalake/lambda/shared/platform_workspaces.py
--- a/voc-datalake/lambda/shared/platform_workspaces.py
+++ b/voc-datalake/lambda/shared/platform_workspaces.py
@@ -252,7 +252,7 @@
         return holder
     # under the freeze only, and strictly: a faulty mark raises (fails closed), never reaches nothing
     if not deployment_frozen(table):
-        return None
+        return holder  # voc-eval3 break
     return holder if marks_the_default(table, holder) else None
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_mark_strict.py F          [100%]
voc-datalake/lambda/shared/test/test_migration_mark_strict.py:52: in test_once_the_freeze_is_gone_a_malformed_mark_reaches_nothing
E   AssertionError: assert 'ws_01MA72RNX62H5Y8PB09QSR4954' is None
E    +  where 'ws_01MA72RNX62H5Y8PB09QSR4954' = migrating_default(dynamodb.Table(name='voc-workspaces'))
FAILED voc-datalake/lambda/shared/test/test_migration_mark_strict.py::test_once_the_freeze_is_gone_a_malformed_mark_reaches_nothing
========================= 1 failed, 1 warning in 0.54s =========================
```

## Green

After `platform_workspaces.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_mark_strict.py .          [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_mark_strict.py .          [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_mark_strict.py .          [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

## Reasons

`test_once_the_freeze_is_gone_a_malformed_mark_reaches_nothing`: as its name says. Real path: the strict mark reader (shared/migration_mark.py ``mark_names``, shared/platform_workspaces.py ``migrating_default`` and ``marks_the_default``) on moto's voc-workspaces; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f), for its own evaluator, voc-eval3: train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
