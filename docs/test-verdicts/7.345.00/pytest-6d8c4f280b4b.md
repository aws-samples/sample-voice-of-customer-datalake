---
item: 7.345.00
test: voc-datalake/lambda/shared/test/test_platform_workspaces.py::test_a_default_slug_held_by_an_admins_workspace_is_no_migration_copy
digest: 0f55a4ff7600e9dca80f76c94ea5754fc359a742630454ac1e0dd852a4ac5255
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 740b2ee67
tree: 1b6b4f4fa64ff5445b17c40386d4edb929c7b4f9
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Slice 3h-M2f of the migration into default (docs/multi-workspace.md, the row families' "Feedback forms" and "Prototype pins"): the forms copy, by an operator script, under the migration lock per page…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_platform_workspaces.py::test_a_default_slug_held_by_an_admins_workspace_is_no_migration_copy
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 4's tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4346cfeed, train 4's frozen tip.

## Break

migrating_default's status test inverted (== MIGRATING made != MIGRATING): an admin's active workspace holding the default slug is returned as the migration's default.

```diff
diff --git a/voc-datalake/lambda/shared/platform_workspaces.py b/voc-datalake/lambda/shared/platform_workspaces.py
--- a/voc-datalake/lambda/shared/platform_workspaces.py
+++ b/voc-datalake/lambda/shared/platform_workspaces.py
@@ -248,7 +248,7 @@
             raise FaultyGuard('the slug guard names no workspace under the cut-over freeze')
         return None
     status = _status(table, holder)
-    if status == MIGRATING:
+    if status != MIGRATING:  # voc-eval break
         return holder
     # under the freeze only, and strictly: a faulty mark raises (fails closed), never reaches nothing
     if not deployment_frozen(table):
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_platform_workspaces.py F            [100%]
voc-datalake/lambda/shared/test/test_platform_workspaces.py:315: in test_a_default_slug_held_by_an_admins_workspace_is_no_migration_copy
E   AssertionError: assert ('ws_01M9DASF...G7BGRF4PYHEF') == ('ws_01M9DASF...4PYHEF', None)
E     
E     At index 1 diff: 'ws_01M9DASFXKKQ0DG7BGRF4PYHEF' != None
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_platform_workspaces.py::test_a_default_slug_held_by_an_admins_workspace_is_no_migration_copy
========================= 1 failed, 1 warning in 0.55s =========================
```

## Green

After `platform_workspaces.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_platform_workspaces.py .            [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_platform_workspaces.py .            [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_platform_workspaces.py .            [100%]
========================= 1 passed, 1 warning in 0.54s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A default slug held by an admins workspace is no migration copy.
- **Real path.** The real migration scripts (`scripts/workspaces/migrate_copy.py`, `migration_copy.py`, `migration_families.py`), `shared/migration_lock.py`, `shared/platform_workspaces.py` and voc-retention (`jobs/retention`) over moto tables, Cognito stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `platform_workspaces.py` line 213, `!=` made `==`: `return ws if (meta or {}).get('status') == MIGRATING else None` becomes `return ws if (meta or {}).get('status') != MIGRATING else None`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/233 on voc-lead's train 4 as 7.345.00 (at 4346cfeed, tree 4034be68), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 34 (at 740b2ee67) as 7.345.00: 7.496.00 edited this test's file or its chain, which moved its digest, and the code it breaks. This Break is the earlier one's rule on the code as it is now (refitted). The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
