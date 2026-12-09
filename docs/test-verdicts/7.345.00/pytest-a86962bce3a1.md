---
item: 7.345.00
test: voc-datalake/lambda/shared/test/test_platform_workspaces.py::test_a_failed_read_raises_never_read_as_no_default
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_platform_workspaces.py::test_a_failed_read_raises_never_read_as_no_default
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 4's tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4346cfeed, train 4's frozen tip.

## Break

A failed read of the default slug's guard is read as no default: migrating_default catches ClientError around guard_default and returns None (in migrating_default, not guard_default, so the freeze read that now follows a None guard cannot re-raise).

```diff
diff --git a/voc-datalake/lambda/shared/platform_workspaces.py b/voc-datalake/lambda/shared/platform_workspaces.py
--- a/voc-datalake/lambda/shared/platform_workspaces.py
+++ b/voc-datalake/lambda/shared/platform_workspaces.py
@@ -237,7 +237,10 @@
     M2 made default, and nothing removes or rewrites the guard, so it is a fault; the commit review on b07934dd6), and
     ``GuardAndMarkFaulty`` for a malformed mark (the double fault: its text names both rows); with no freeze, no
     default. Two to four strongly consistent GetItems; a failed read raises (never read as no default)."""
-    holder = guard_default(table)
+    try:  # voc-eval break
+        holder = guard_default(table)  # voc-eval break
+    except ClientError:  # voc-eval break
+        return None  # voc-eval break
     if holder is None:
         # no default to reach, unless the freeze stands: it stands only once M2 made default (M3's, before or after
         # the mark), and nothing removes or rewrites the guard (the hard delete keeps it with its id), so a guard row
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_platform_workspaces.py F            [100%]
voc-datalake/lambda/shared/test/test_platform_workspaces.py:351: in test_a_failed_read_raises_never_read_as_no_default
E   Failed: DID NOT RAISE ClientError
FAILED voc-datalake/lambda/shared/test/test_platform_workspaces.py::test_a_failed_read_raises_never_read_as_no_default
========================= 1 failed, 1 warning in 0.40s =========================
```

## Green

After `platform_workspaces.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_platform_workspaces.py .            [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_platform_workspaces.py .            [100%]
========================= 1 passed, 1 warning in 0.37s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_platform_workspaces.py .            [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A failed read raises never read as no default.
- **Real path.** The real migration scripts (`scripts/workspaces/migrate_copy.py`, `migration_copy.py`, `migration_families.py`), `shared/migration_lock.py`, `shared/platform_workspaces.py` and voc-retention (`jobs/retention`) over moto tables, Cognito stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (a failed read of the default slug's guard is read as no default), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/233 on voc-lead's train 4 as 7.345.00 (at 4346cfeed, tree 4034be68), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 34 (at 740b2ee67) as 7.345.00: 7.496.00 edited this test's file or its chain, which moved its digest, and the code it breaks. This Break is the earlier one's rule on the code as it is now (refitted). The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
