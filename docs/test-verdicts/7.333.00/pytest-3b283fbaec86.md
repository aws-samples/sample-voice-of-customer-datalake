---
item: 7.333.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_script.py::test_create_default_writes_its_four_rows_migrating_backdated_and_no_member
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_script.py::test_create_default_writes_its_four_rows_migrating_backdated_and_no_member
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to the train's landing-fixes commit (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3a35cad73, the train with its landing fixes.

## Break

In `platform_workspaces.py` line 187, `or` made `and`: `ws = ws or new_workspace_id()` becomes `ws = ws and new_workspace_id()`.

```diff
diff --git a/voc-datalake/lambda/shared/platform_workspaces.py b/voc-datalake/lambda/shared/platform_workspaces.py
--- a/voc-datalake/lambda/shared/platform_workspaces.py
+++ b/voc-datalake/lambda/shared/platform_workspaces.py
@@ -184,7 +184,7 @@
     backdated creation time) and return its id; ConflictError when the slug is taken (nothing written). ``ws``: the
     id the caller drew first, also the request's token, so botocore's retry of a create whose answer was lost succeeds
     within this call (a rerun of the M2 step draws a new id: it finds default by its slug and reuses it)."""
-    ws = ws or new_workspace_id()
+    ws = ws and new_workspace_id()
     _write_creation(table, ws, _default_creation_items(table.name, ws, now_iso(), created_at))
     logger.info('Default created for the migration', extra={'workspace_id': ws})
     return ws
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_script.py F            [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_script.py:235: in test_create_default_writes_its_four_rows_migrating_backdated_and_no_member
E   AssertionError: assert 'ws_01M9316M1...3AJMR0E01EXFG' == 'ws_01JC3Q8ZK...9X2Y4A5B6C7D8'
E     
E     - ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8
E     + ws_01M9316M1Y0P33AJMR0E01EXFG
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_script.py::test_create_default_writes_its_four_rows_migrating_backdated_and_no_member
========================= 1 failed, 1 warning in 0.70s =========================
```

## Green

After `platform_workspaces.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_script.py .            [100%]
========================= 1 passed, 1 warning in 0.64s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_script.py .            [100%]
========================= 1 passed, 1 warning in 0.61s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_script.py .            [100%]
========================= 1 passed, 1 warning in 0.61s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Create default writes its four rows migrating backdated and no member.
- **Real path.** The real copy script (`scripts/workspaces/migrate_copy.py`), the dry run and `shared/platform_workspaces.py` over moto tables and the suite's fake store; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `platform_workspaces.py` line 187, `or` made `and`: `ws = ws or new_workspace_id()` becomes `ws = ws and new_workspace_id()`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/231 on voc-lead's train as 7.333.00 (at 3a35cad73, tree 6d50bd37), the first record of this test: the Break, Red and Green above are this run's.
