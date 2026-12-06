---
item: 7.375.00
test: voc-datalake/lambda/memory/test/test_freeze_skips.py::test_retention_without_the_workspaces_table_cannot_tell
digest: ba2682d59c92153b9b2547b3b8f491594842294db3778a1ccc4bde111b9ad4e3
verdict: ACCEPT
evaluator: voc-eval/240
author: voc-mp-d/author
sha: 1454d1a9e
tree: a272131cb28734abf6d7b950c1aa7d208d682370
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The memory scanner and memory retention leave the deployment's sessions and memories while the migration's freeze is set (3h-M3s-3, "The scheduled jobs" in quiescence); each workspace's still go.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/memory/test/test_freeze_skips.py::test_retention_without_the_workspaces_table_cannot_tell
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 11's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1454d1a9e.

## Break

Retention with no WORKSPACES_TABLE reads as not frozen.

```diff
diff --git a/voc-datalake/lambda/memory/retention/handler.py b/voc-datalake/lambda/memory/retention/handler.py
--- a/voc-datalake/lambda/memory/retention/handler.py
+++ b/voc-datalake/lambda/memory/retention/handler.py
@@ -134,7 +134,7 @@
     """Whether the migration's freeze is set (shared/migration_freeze.py ``deployment_frozen``, in voc-workspaces
     ``workspaces_name``); without the table nothing can tell, so it raises."""
     if not workspaces_name:
-        raise RuntimeError("WORKSPACES_TABLE is not configured: the migration's freeze cannot be read")
+        return False
     return deployment_frozen(_workspaces_table(workspaces_name))
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/memory/test/test_freeze_skips.py F                   [100%]
voc-datalake/lambda/memory/test/test_freeze_skips.py:176: in test_retention_without_the_workspaces_table_cannot_tell
E   Failed: DID NOT RAISE RuntimeError
FAILED voc-datalake/lambda/memory/test/test_freeze_skips.py::test_retention_without_the_workspaces_table_cannot_tell
========================= 1 failed, 1 warning in 0.42s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/memory/test/test_freeze_skips.py .                   [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/memory/test/test_freeze_skips.py .                   [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/memory/test/test_freeze_skips.py .                   [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Retention without the workspaces table cannot tell.
- **Real path.** The real memory scanner and retention handlers (`lambda/memory/`) over moto, and M1's schedules check; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, counts and outcomes are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (retention with no WORKSPACES_TABLE reads as not frozen), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/240 on voc-lead's train 11 as 7.375.00 (at 1454d1a9e, tree a272131c), the first record of this test at its landing number: the Break, Red and Green above are this run's.
