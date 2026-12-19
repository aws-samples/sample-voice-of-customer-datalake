---
item: 7.496.00
test: voc-datalake/lambda/shared/test/test_migration_mark_guard_row.py::test_a_guard_naming_no_workspace_with_no_freeze_reads_the_guard_and_the_freeze_only
digest: a94cb90ea5b0ff5f8de8e7c45db715142a9ea94f0558e2d6c67b3249783b7fd7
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

3h-M3, the cut-over: under M3's freeze, a slug guard row that names no workspace stops a deployment erasure, named, instead of letting it miss default's copies (7.483.00's review F-1 and S-1; voc-lead's 13:3x decision…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_mark_guard_row.py::test_a_guard_naming_no_workspace_with_no_freeze_reads_the_guard_and_the_freeze_only
```

## Break

In `voc-datalake/lambda/shared/platform_workspaces.py`, `if deployment_frozen(table):` became `if False:  # voc-eval3 break`. In my scratch tree at train 34's frozen sha (740b2ee67, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/platform_workspaces.py b/voc-datalake/lambda/shared/platform_workspaces.py
--- a/voc-datalake/lambda/shared/platform_workspaces.py
+++ b/voc-datalake/lambda/shared/platform_workspaces.py
@@ -243,7 +243,7 @@
         # the mark), and nothing removes or rewrites the guard (the hard delete keeps it with its id), so a guard row
         # naming no workspace, or none at all, under it is a fault (voc-lead's F-1 (a)): stop the erasure, never miss
         # default's copies. The freeze is read only now; the mark only to name the double fault
-        if deployment_frozen(table):
+        if False:  # voc-eval3 break
             mark_names_without_a_guard(table)   # GuardAndMarkFaulty for a malformed mark
             raise FaultyGuard('the slug guard names no workspace under the cut-over freeze')
         return None
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_mark_guard_row.py F       [100%]
voc-datalake/lambda/shared/test/test_migration_mark_guard_row.py:75: in test_a_guard_naming_no_workspace_with_no_freeze_reads_the_guard_and_the_freeze_only
E   AssertionError: assert [{'pk': 'SLUG...'sk': 'META'}] == [{'pk': 'SLUG...k': 'freeze'}]
E     
E     Right contains one more item: {'pk': 'MIGRATION#freeze', 'sk': 'freeze'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migration_mark_guard_row.py::test_a_guard_naming_no_workspace_with_no_freeze_reads_the_guard_and_the_freeze_only
========================= 1 failed, 1 warning in 0.53s =========================
```

## Green

After `platform_workspaces.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_mark_guard_row.py .       [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_mark_guard_row.py .       [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_mark_guard_row.py .       [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

## Reasons

`test_a_guard_naming_no_workspace_with_no_freeze_reads_the_guard_and_the_freeze_only`: as its name says. Real path: the strict mark reader (shared/migration_mark.py ``mark_names``, shared/platform_workspaces.py ``migrating_default`` and ``marks_the_default``) on moto's voc-workspaces; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (10 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f), for its own evaluator, voc-eval3: train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
