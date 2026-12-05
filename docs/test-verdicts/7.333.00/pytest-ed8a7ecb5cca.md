---
item: 7.333.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_script.py::test_a_create_that_loses_the_slug_refuses_and_any_failure_still_releases_the_lock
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_script.py::test_a_create_that_loses_the_slug_refuses_and_any_failure_still_releases_the_lock
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to the train's landing-fixes commit (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3a35cad73, the train with its landing fixes.

## Break

In `migrate_copy.py` line 205, one condition changed: `if first is None:` becomes `if first is not None:`.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -202,7 +202,7 @@
     if found is not None:
         return report(m1.READY, outcome=REUSED, workspace_id=found)
     first = store.first_item_time()
-    if first is None:
+    if first is not None:
         return report(m1.REFUSED, reason=FIRST_DAY_UNKNOWN)
     if not apply:
         return report(m1.READY, outcome=WOULD_CREATE, created_at=first)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_script.py F            [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_script.py:204: in test_a_create_that_loses_the_slug_refuses_and_any_failure_still_releases_the_lock
E   AssertionError: assert ('refused', '..._day_unknown') == ('refused', 'default_taken')
E     
E     At index 1 diff: 'first_day_unknown' != 'default_taken'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_script.py::test_a_create_that_loses_the_slug_refuses_and_any_failure_still_releases_the_lock
========================= 1 failed, 1 warning in 1.07s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_script.py .            [100%]
========================= 1 passed, 1 warning in 1.04s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_script.py .            [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_script.py .            [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A create that loses the slug refuses and any failure still releases the lock.
- **Real path.** The real copy script (`scripts/workspaces/migrate_copy.py`), the dry run and `shared/platform_workspaces.py` over moto tables and the suite's fake store; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migrate_copy.py` line 205, one condition changed: `if first is None:` becomes `if first is not None:`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/231 on voc-lead's train as 7.333.00 (at 3a35cad73, tree 6d50bd37), the first record of this test: the Break, Red and Green above are this run's.
