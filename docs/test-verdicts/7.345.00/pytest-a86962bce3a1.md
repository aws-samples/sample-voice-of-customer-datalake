---
item: 7.345.00
test: voc-datalake/lambda/shared/test/test_platform_workspaces.py::test_a_failed_read_raises_never_read_as_no_default
digest: 9d6d8abfa248070ccaa05b4571832e1e4ea39254068ee4e587dc98748f93f71e
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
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
========================= 1 failed, 1 warning in 0.37s =========================
```

## Green

After `platform_workspaces.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_platform_workspaces.py .            [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_platform_workspaces.py .            [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_platform_workspaces.py .            [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

## Reasons

- **Tests the item.** A failed read raises never read as no default.
- **Real path.** The real migration scripts (`scripts/workspaces/migrate_copy.py`, `migration_copy.py`, `migration_families.py`), `shared/migration_lock.py`, `shared/platform_workspaces.py` and voc-retention (`jobs/retention`) over moto tables, Cognito stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (a failed read of the default slug's guard is read as no default), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/233 on voc-lead's train 4 as 7.345.00 (at 4346cfeed, tree 4034be68), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 34 (at 740b2ee67) as 7.345.00: 7.496.00 edited this test's file or its chain, which moved its digest, and the code it breaks. This Break is the earlier one's rule on the code as it is now (refitted). The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.345.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
