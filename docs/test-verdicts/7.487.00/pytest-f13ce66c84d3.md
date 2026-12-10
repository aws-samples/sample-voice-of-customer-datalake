---
item: 7.487.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py::test_design_tokens_someone_else_wrote_stop_the_delta_and_are_kept
digest: ef2bbab90940ba74442f183f189c75127add15609e3f2823949dfd20d918de5c
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-h
sha: 90e5b3a68d8607c3c9e5b20ec0a9b52c3b424b4e
tree: 054bc08940babfcf88ac8e2c3c2bfb9d2764de35
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the cut-over's delta for the one-record steps (7.502.00): in M3's delta pass the plugins' and design tools'
settings the deployment changed since the migration copied them are put again over default's copy while that copy is
the migration's own (its keyed digest one the migration recorded, M2's or any delta pass's; each pass records what it
will put before it puts it); a put again cut short between a plugin's list and its credentials is finished by the
rerun or a later freeze. Every plugin is judged before any write, M2's step too, and the delta's dry run judges as its
apply. A copy another writer put stops the step (`plugin_differs`, `design_tools_differs`); the migration's copy
holding settings the deployment no longer holds stops it (`plugin_settings_gone`, `design_tools_gone`), default's
kept. Each pass writes its own record, M2's kept; digests only.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py::test_design_tokens_someone_else_wrote_stop_the_delta_and_are_kept
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 32 tree (07e3d7e4e with its staged landing fix, tree ef03e1280), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

Design tokens another writer put are put again over. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1074,2 +1074,2 @@
-    if not is_ours(store.migration_key(ws, False), there, recorded):
-        raise copier.FamilyDiffers(DESIGN_TOOLS)
+    if not is_ours(store.migration_key(ws, False), there, recorded):
+        return True
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
______ test_design_tokens_someone_else_wrote_stop_the_delta_and_are_kept _______
voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py:459: in test_design_tokens_someone_else_wrote_stop_the_delta_and_are_kept
    report = tools._run(script, _delta(tokens_copied.store))
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
voc-datalake/lambda/shared/test/test_migrate_copy_design_tools.py:67: in _run
    return script.STEP_RUNS['design-tools'](store, lambda: {'status': 'ready', 'checks': []}, apply=apply,
voc-datalake/scripts/workspaces/migrate_copy.py:1277: in design_tools_step
    return _recorded(store, holder, report, lambda: _copy_design_tools(store, found, tokens, holder, report, now))
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
voc-datalake/scripts/workspaces/migrate_copy.py:535: in _recorded
    result = {**work(), 'operator': operator}
                ^^^^^^
voc-datalake/scripts/workspaces/migrate_copy.py:1277: in <lambda>
    return _recorded(store, holder, report, lambda: _copy_design_tools(store, found, tokens, holder, report, now))
                                                    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
voc-datalake/scripts/workspaces/migrate_copy.py:1383: in _copy_design_tools
    return _copy_credential(store, ws, holder, report, now, CredentialCopy(
voc-datalake/scripts/workspaces/migrate_copy.py:1374: in _copy_credential
    stopped = _held_or_stopped(store, holder, copy, lock, stop,
voc-datalake/scripts/workspaces/migrate_copy.py:627: in _held_or_stopped
    _held_for_a_page(store, holder, work, state)
voc-datalake/scripts/workspaces/migrate_copy.py:592: in _held_for_a_page
    return work()
           ^^^^^^
voc-datalake/scripts/workspaces/migrate_copy.py:1352: in copy
    verdict, held = one.to_write()
    ^^^^^^^^^^^^^
E   TypeError: cannot unpack non-iterable bool object
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-10 12:00:00,529+0000","service":"test-shared","workspace_id":"ws_01M9FX670D8Y68HXW5BW3CBC4N"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py::test_design_tokens_someone_else_wrote_stop_the_delta_and_are_kept
============================== 1 failed in 1.19s ===============================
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

voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py .    [100%]

============================== 1 passed in 1.11s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py .    [100%]

============================== 1 passed in 1.09s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py .    [100%]

============================== 1 passed in 1.12s ===============================
```

## Reasons

- **tests_item**: tokens another writer put in default stop the delta, `design_tools_differs`, and are kept.
- **real_path**: the migration copy's own plugins and design-tools steps (`scripts/workspaces/migrate_copy.py`, in M3's delta pass and as M2's) through the store's real wiring on moto (KMS, SSM, Secrets Manager, DynamoDB).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval3/1: train 33's frozen sha (418943abe) with voc-lead's landing fix staged (tree 1dfa6384), taken for voc-eval2 (voc-lead's 09:2x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 42's freeze (90e5b3a68): 7.542.00's changes to the delta settings and radar-exa test files moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
