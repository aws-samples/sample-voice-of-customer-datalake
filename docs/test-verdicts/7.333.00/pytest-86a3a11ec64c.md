---
item: 7.333.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_script.py::test_the_slug_is_read_again_under_the_lock
digest: 93cf6307a4b5340c3f61cc30da8d49b4f7a7621ead3e40db400adb699d481797
verdict: ACCEPT
evaluator: voc-eval/231
author: voc-mp-d/author
sha: 3a35cad73
tree: 6d50bd377617f86a683cd066d7f8637b37b34377
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Slice 3h-M2b of the migration into default: the copy's first step creates default, under the migration lock and after the dry run, in one transaction (its slug guard first, `META` and the listing row `migrating`, backdated to the deployment's first item time, and its audit row; no member); the migration's own default is reused on a rerun, and a slug any other workspace holds refuses before the dry run.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_script.py::test_the_slug_is_read_again_under_the_lock
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to the train's landing-fixes commit (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3a35cad73, the train with its landing fixes.

## Break

In `migrate_copy.py` line 282, one condition changed: `if found is not None:` becomes `if found is None:`.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -279,7 +279,7 @@
 def _create_under_lock(store: Store, first: str, report: Callable[..., dict[str, Any]]) -> dict[str, Any]:
     """Under the lock: the guard read again (a default made meanwhile, ours or not), then the create."""
     found, ours = own_default(store)
-    if found is not None:
+    if found is None:
         return report(m1.READY, outcome=REUSED, workspace_id=found) if ours else report(
             m1.REFUSED, reason=DEFAULT_TAKEN, workspace_id=found)
     try:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_script.py F            [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_script.py:193: in test_the_slug_is_read_again_under_the_lock
E   AssertionError: assert ('created', '...X2Y4A5B6C7D8') == ('reused', 'w...X2Y4A5B6C7D8')
E     
E     At index 0 diff: 'created' != 'reused'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_script.py::test_the_slug_is_read_again_under_the_lock
========================= 1 failed, 1 warning in 0.58s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_script.py .            [100%]
========================= 1 passed, 1 warning in 0.54s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_script.py .            [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_script.py .            [100%]
========================= 1 passed, 1 warning in 0.83s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The slug is read again under the lock.
- **Real path.** The real copy script (`scripts/workspaces/migrate_copy.py`), the dry run and `shared/platform_workspaces.py` over moto tables and the suite's fake store; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migrate_copy.py` line 282, one condition changed: `if found is not None:` becomes `if found is None:`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/231 on voc-lead's train as 7.333.00 (at 3a35cad73, tree 6d50bd37), the first record of this test: the Break, Red and Green above are this run's.
