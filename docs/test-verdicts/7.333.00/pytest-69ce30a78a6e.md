---
item: 7.333.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_script.py::test_a_dry_run_that_is_not_ready_refuses_naming_its_failed_checks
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_script.py::test_a_dry_run_that_is_not_ready_refuses_naming_its_failed_checks
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to the train's landing-fixes commit (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3a35cad73, the train with its landing fixes.

## Break

In `migrate_copy.py` line 161, one condition changed: `return [str(check.get('name')) for check in report.get('checks', []) if not check.get('pas` becomes `return [str(check.get('name')) for check in report.get('checks', []) if check.get('passed'`.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -158,7 +158,7 @@
 
 
 def failed_checks(report: Mapping[str, Any]) -> list[str]:
-    return [str(check.get('name')) for check in report.get('checks', []) if not check.get('passed')]
+    return [str(check.get('name')) for check in report.get('checks', []) if check.get('passed')]
 
 
 def new_holder() -> str:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_script.py F            [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_script.py:162: in test_a_dry_run_that_is_not_ready_refuses_naming_its_failed_checks
E   AssertionError: assert {'status': 'r...efault_slug']} == {'status': 'r...sumers_skip']}
E     
E     Omitting 1 identical items, use -vv to show
E     Differing items:
E     {'refused': ['default_slug']} != {'refused': ['migration_lock', 'stream_consumers_skip']}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_script.py::test_a_dry_run_that_is_not_ready_refuses_naming_its_failed_checks
========================= 1 failed, 1 warning in 0.58s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_script.py .            [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_script.py .            [100%]
========================= 1 passed, 1 warning in 0.64s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_script.py .            [100%]
========================= 1 passed, 1 warning in 1.08s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A dry run that is not ready refuses naming its failed checks.
- **Real path.** The real copy script (`scripts/workspaces/migrate_copy.py`), the dry run and `shared/platform_workspaces.py` over moto tables and the suite's fake store; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migrate_copy.py` line 161, one condition changed: `return [str(check.get('name')) for check in report.get('checks', []) if not check.get('pas` becomes `return [str(check.get('name')) for check in report.get('checks', []) if check.get('passed'`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/231 on voc-lead's train as 7.333.00 (at 3a35cad73, tree 6d50bd37), the first record of this test: the Break, Red and Green above are this run's.
