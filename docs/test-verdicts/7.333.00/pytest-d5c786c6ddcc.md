---
item: 7.333.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_script.py::test_the_create_is_one_token_bound_transaction_of_new_keys_the_guard_first
digest: 0e708a79b1a59584ec5b60923f61e267f8d035e0f2cd18c3c9bed5c89f8c22dd
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-d/author
sha: 43aa2230cf21bc254688b50abdda96355a069c94
tree: 04d61e96e75ad613745f44188aa8cc567cdd763e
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_script.py::test_the_create_is_one_token_bound_transaction_of_new_keys_the_guard_first
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to the train's landing-fixes commit (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3a35cad73, the train with its landing fixes.

## Break

In `platform_workspaces.py` line 187, `or` made `and`: `ws = ws or new_workspace_id()` becomes `ws = ws and new_workspace_id()`.

```diff
diff --git a/voc-datalake/lambda/shared/platform_workspaces.py b/voc-datalake/lambda/shared/platform_workspaces.py
index df803777d..344552a91 100644
--- a/voc-datalake/lambda/shared/platform_workspaces.py
+++ b/voc-datalake/lambda/shared/platform_workspaces.py
@@ -186,7 +186,7 @@ def create_default(table: Any, created_at: str, *, ws: str | None = None) -> str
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

The recorded break replayed on this tree; the test red at its own assertion:

```
__ test_the_create_is_one_token_bound_transaction_of_new_keys_the_guard_first __
voc-datalake/lambda/shared/test/test_migrate_copy_script.py:281: in test_the_create_is_one_token_bound_transaction_of_new_keys_the_guard_first
    assert create_default(table, FIRST, ws=OURS) == OURS
E   AssertionError: assert 'ws_01M95KKAR...4EEZKZGJMNZ6D' == 'ws_01JC3Q8ZK...9X2Y4A5B6C7D8'
E     
E     - ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8
E     + ws_01M95KKARCSRJ4EEZKZGJMNZ6D
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"create_default:191","message":"Default created for the migration","timestamp":"2026-12-06 12:00:00,268+0000","service":"test-shared","workspace_id":"ws_01M95KKARCSRJ4EEZKZGJMNZ6D"}
------------------------------ Captured log call -------------------------------
INFO     test-shared:platform_workspaces.py:191 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_script.py::test_the_create_is_one_token_bound_transaction_of_new_keys_the_guard_first
============================== 1 failed in 0.36s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_script.py .            [100%]

============================== 1 passed in 0.32s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_script.py .            [100%]

============================== 1 passed in 0.32s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_script.py .            [100%]

============================== 1 passed in 0.32s ===============================
```

## Reasons

- **Tests the item.** The create is one token bound transaction of new keys the guard first.
- **Real path.** The real copy script (`scripts/workspaces/migrate_copy.py`), the dry run and `shared/platform_workspaces.py` over moto tables and the suite's fake store; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `platform_workspaces.py` line 187, `or` made `and`: `ws = ws or new_workspace_id()` becomes `ws = ws and new_workspace_id()`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/231 on voc-lead's train as 7.333.00 (at 3a35cad73, tree 6d50bd37), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/233 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 4346cfeed): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval3/1: on train 4 (4346cfeed): this test's file is unchanged, but it imports the migration suites' shared helper `lambda/shared/test/migrate_scripts.py`, which 7.346.00 (M2 #5/#6) and the train's rebuild of 7.342.00 to 7.345.00 changed, so its digest moved; its assertions are unchanged. Where the recorded break no longer applied as written (the code around it moved), the same change was made again on today's code, and the diff above is that one. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 14's frozen 98abe1c11 (voc-mp-d's M2g1 fix moved the shared migration test helpers, so this test's digest moved): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 16's frozen sha (43aa2230c): the entry moved with the S7 stack's and the landing fixes' edits to its test file or the files it reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
