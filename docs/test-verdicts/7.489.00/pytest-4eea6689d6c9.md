---
item: 7.489.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_radar_exa.py::test_in_the_delta_a_default_without_a_key_gets_the_deployments_in_one_put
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_radar_exa.py::test_in_the_delta_a_default_without_a_key_gets_the_deployments_in_one_put
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 32 tree (07e3d7e4e with its staged landing fix, tree ef03e1280), nothing else unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

In the delta a default without a key is never put. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1205,3 +1205,3 @@
-    if there is None:
-        return True
-    recorded = migration_digests(_step_rows(store, ws, RADAR_EXA_RECORD_SK), RADAR_EXA).get(RADAR_EXA, frozenset())
+    if there is None:
+        return not store.delta
+    recorded = migration_digests(_step_rows(store, ws, RADAR_EXA_RECORD_SK), RADAR_EXA).get(RADAR_EXA, frozenset())
```

## Red

```
__ test_in_the_delta_a_default_without_a_key_gets_the_deployments_in_one_put ___
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_radar_exa.py:105: in test_in_the_delta_a_default_without_a_key_gets_the_deployments_in_one_put
    assert (report['status'], report['copied'], exa._default_key(copied)) == ('ready', True, {'api_key': ROTATED})
E   AssertionError: assert ('ready', False, None) == ('ready', Tru...xa_key_4567'})
E     
E     At index 1 diff: False != True
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_radar_exa.py::test_in_the_delta_a_default_without_a_key_gets_the_deployments_in_one_put
============================== 1 failed in 1.40s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_radar_exa.py::test_in_the_delta_a_default_without_a_key_gets_the_deployments_in_one_put
============================== 1 passed in 1.84s ===============================
```

```
============================== 1 passed in 2.07s ===============================
```

```
============================== 1 passed in 1.69s ===============================
```

## Reasons

- **tests_item**: in the delta a default without a key gets the deployment's in one put.
- **real_path**: the migration copy's own radar-exa step (`scripts/workspaces/migrate_copy.py` `radar_exa_step`, `_radar_exa_to_write`, `_copy_credential`), in M3's delta pass and as M2's, through the store's real wiring on moto (KMS, SSM, DynamoDB).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
