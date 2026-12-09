---
item: 7.489.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_radar_exa.py::test_a_malformed_value_in_default_stops_the_delta_and_is_kept
digest: 74ba1650feb5afd92c044a5822f97c54255f5fdb4c76e50a138dfcfa4e10ba67
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
sha: 07e3d7e4e
tree: ef03e12803a51cfe802353fe7f9d32888735fc65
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

```
________ test_a_malformed_value_in_default_stops_the_delta_and_is_kept _________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_radar_exa.py:143: in test_a_malformed_value_in_default_stops_the_delta_and_is_kept
    assert exa._run(script, _pass(copied.store), apply=apply).get('reason') == 'radar_exa_differs'
E   AssertionError: assert None == 'radar_exa_differs'
E    +  where None = <built-in method get of dict object at 0xe7e9361e9940>('reason')
E    +    where <built-in method get of dict object at 0xe7e9361e9940> = {'status': 'ready', 'step': 'radar-exa', 'applied': False, 'checked_at': '2026-12-09T12:00:01.464048+00:00', ...}.get
E    +      where {'status': 'ready', 'step': 'radar-exa', 'applied': False, 'checked_at': '2026-12-09T12:00:01.464048+00:00', ...} = <function _run at 0xe7e94263a1f0>(<module 'migrate_copy' from '<scratch>/voc-datalake/scripts/workspaces/migrate_copy.py'>, Store(default_holder=<function store_for.<locals>.<lambda> at 0xe7e9381df060>, meta=<function store_for.<locals>.<lamb...e_for.<locals>.<lambda> at 0xe7e9381dc300>, recopy_row_object=<function store_for.<locals>.<lambda> at 0xe7e9381dc250>), apply=False)
E    +        where <function _run at 0xe7e94263a1f0> = exa._run
E    +        and   Store(default_holder=<function store_for.<locals>.<lambda> at 0xe7e9381df060>, meta=<function store_for.<locals>.<lamb...e_for.<locals>.<lambda> at 0xe7e9381dc300>, recopy_row_object=<function store_for.<locals>.<lambda> at 0xe7e9381dc250>) = _pass(Store(default_holder=<function store_for.<locals>.<lambda> at 0xe7e9381df060>, meta=<function store_for.<locals>.<lamb...e_for.<locals>.<lambda> at 0xe7e9381dc300>, recopy_row_object=<function store_for.<locals>.<lambda> at 0xe7e9381dc250>))
E    +          where Store(default_holder=<function store_for.<locals>.<lambda> at 0xe7e9381df060>, meta=<function store_for.<locals>.<lamb...e_for.<locals>.<lambda> at 0xe7e9381dc300>, recopy_row_object=<function store_for.<locals>.<lambda> at 0xe7e9381dc250>) = namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xe7e9381df060>, meta=<function store_fo...0>, key_id='4a13a5d7-dc22-4714-95dd-e24c42c4e887', name='/voc/ws/ws_01M9DASGE3R5R4XYBEYSBCQYDK/credentials/_radar_exa').store
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_radar_exa.py::test_a_malformed_value_in_default_stops_the_delta_and_is_kept
============================== 1 failed in 1.63s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_radar_exa.py::test_a_malformed_value_in_default_stops_the_delta_and_is_kept
============================== 1 passed in 1.66s ===============================
```

```
============================== 1 passed in 1.51s ===============================
```

```
============================== 1 passed in 1.27s ===============================
```

## Reasons

- **tests_item**: a malformed value in default stops the dry run and the apply, `radar_exa_differs`, and is kept.
- **real_path**: the migration copy's own radar-exa step (`scripts/workspaces/migrate_copy.py` `radar_exa_step`, `_radar_exa_to_write`, `_copy_credential`), in M3's delta pass and as M2's, through the store's real wiring on moto (KMS, SSM, DynamoDB).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
