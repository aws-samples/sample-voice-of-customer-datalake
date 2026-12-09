---
item: 7.489.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_radar_exa.py::test_a_malformed_value_in_default_stops_the_delta_and_is_kept
digest: 537379cb60bb3a1a637137ab6727540e0993776cfe32dfbf2d8acf04dfaaf44e
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: 418943abe41baf53e2009c5e060f9aa5ea1e2d12
tree: 1dfa638498d0800f6fb9442287ce94c6e669bf9c
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, M3's delta for M2's radar-exa step (7.488.00's follow-up, on 7.487.00's seam): the cut-over's delta pass
runs the step as it runs the design tools'. The deployment's Exa key, changed since M2, is put again over default's
copy only while that copy is still the migration's own (its keyed digest one the step's own records hold); a key
anything else wrote, or a malformed value, stops the step (`radar_exa_differs`); a key the deployment removed stops it
too (`radar_exa_gone`), default's kept: the delta never deletes a credential. Each pass writes its own record, M2's
left as it was; the dry run judges as the apply. Outside the delta, M2's rerun judges default's copy by its value.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_radar_exa.py::test_a_malformed_value_in_default_stops_the_delta_and_is_kept
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 32 tree (07e3d7e4e with its staged landing fix, tree ef03e1280), nothing else unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A malformed value in default is put over. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1201,2 +1201,2 @@
-    except MalformedCredentials as error:
-        raise copier.FamilyDiffers(RADAR_EXA) from error
+    except MalformedCredentials:
+        return True
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
________ test_a_malformed_value_in_default_stops_the_delta_and_is_kept _________
voc-datalake/lambda/shared/test/test_migrate_copy_delta_radar_exa.py:142: in test_a_malformed_value_in_default_stops_the_delta_and_is_kept
    assert exa._run(script, _pass(copied.store), apply=apply).get('reason') == 'radar_exa_differs'
E   AssertionError: assert None == 'radar_exa_differs'
E    +  where None = <built-in method get of dict object at 0xfa2d72d7db00>('reason')
E    +    where <built-in method get of dict object at 0xfa2d72d7db00> = {'status': 'ready', 'step': 'radar-exa', 'applied': False, 'checked_at': '2026-12-09T12:00:01.064141+00:00', ...}.get
E    +      where {'status': 'ready', 'step': 'radar-exa', 'applied': False, 'checked_at': '2026-12-09T12:00:01.064141+00:00', ...} = <function _run at 0xfa2d7ecd22a0>(<module 'migrate_copy' from '<scratch>/voc-datalake/scripts/workspaces/migrate_copy.py'>, Store(default_holder=<function store_for.<locals>.<lambda> at 0xfa2d74f235e0>, meta=<function store_for.<locals>.<lamb...e_for.<locals>.<lambda> at 0xfa2d74f20880>, recopy_row_object=<function store_for.<locals>.<lambda> at 0xfa2d74f207d0>), apply=False)
E    +        where <function _run at 0xfa2d7ecd22a0> = exa._run
E    +        and   Store(default_holder=<function store_for.<locals>.<lambda> at 0xfa2d74f235e0>, meta=<function store_for.<locals>.<lamb...e_for.<locals>.<lambda> at 0xfa2d74f20880>, recopy_row_object=<function store_for.<locals>.<lambda> at 0xfa2d74f207d0>) = _pass(Store(default_holder=<function store_for.<locals>.<lambda> at 0xfa2d74f235e0>, meta=<function store_for.<locals>.<lamb...e_for.<locals>.<lambda> at 0xfa2d74f20880>, recopy_row_object=<function store_for.<locals>.<lambda> at 0xfa2d74f207d0>))
E    +          where Store(default_holder=<function store_for.<locals>.<lambda> at 0xfa2d74f235e0>, meta=<function store_for.<locals>.<lamb...e_for.<locals>.<lambda> at 0xfa2d74f20880>, recopy_row_object=<function store_for.<locals>.<lambda> at 0xfa2d74f207d0>) = namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xfa2d74f235e0>, meta=<function store_fo...0>, key_id='ef16d8e7-65a9-455e-ae32-716e482bcb77', name='/voc/ws/ws_01M9DASG0SBYQ5GY3QZ4KP0HFH/credentials/_radar_exa').store
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-09 12:00:00,540+0000","service":"test-shared","workspace_id":"ws_01M9DASG0SBYQ5GY3QZ4KP0HFH"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_radar_exa.py::test_a_malformed_value_in_default_stops_the_delta_and_is_kept
============================== 1 failed in 1.15s ===============================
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

voc-datalake/lambda/shared/test/test_migrate_copy_delta_radar_exa.py .   [100%]

============================== 1 passed in 1.06s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_delta_radar_exa.py .   [100%]

============================== 1 passed in 1.09s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_delta_radar_exa.py .   [100%]

============================== 1 passed in 1.08s ===============================
```

## Reasons

- **tests_item**: a malformed value in default stops the dry run and the apply, `radar_exa_differs`, and is kept.
- **real_path**: the migration copy's own radar-exa step (`scripts/workspaces/migrate_copy.py` `radar_exa_step`, `_radar_exa_to_write`, `_copy_credential`), in M3's delta pass and as M2's, through the store's real wiring on moto (KMS, SSM, DynamoDB).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval3/1: train 33's frozen sha (418943abe) with voc-lead's landing fix staged (tree 1dfa6384), taken for voc-eval2 (voc-lead's 09:2x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
