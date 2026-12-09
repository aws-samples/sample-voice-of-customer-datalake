---
item: 7.489.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_radar_exa.py::test_the_dry_run_says_the_delta_would_put_and_writes_nothing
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_radar_exa.py::test_the_dry_run_says_the_delta_would_put_and_writes_nothing
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 32 tree (07e3d7e4e with its staged landing fix, tree ef03e1280), nothing else unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The dry run never says it would put. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1187,2 +1187,2 @@
-        return report(m1.READY, outcome=WOULD_COPY_RADAR_EXA, workspace_id=found, key_set=key is not None,
-                      would_write=would_write)
+        return report(m1.READY, outcome=WOULD_COPY_RADAR_EXA, workspace_id=found, key_set=key is not None,
+                      would_write=False)
```

## Red

```
_________ test_the_dry_run_says_the_delta_would_put_and_writes_nothing _________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_radar_exa.py:113: in test_the_dry_run_says_the_delta_would_put_and_writes_nothing
    assert (report['status'], report['outcome'], report['would_write']) == ('ready', 'would_copy_radar_exa', True)
E   AssertionError: assert ('ready', 'wo...r_exa', False) == ('ready', 'wo...ar_exa', True)
E     
E     At index 2 diff: False != True
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_radar_exa.py::test_the_dry_run_says_the_delta_would_put_and_writes_nothing
============================== 1 failed in 2.62s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_radar_exa.py::test_the_dry_run_says_the_delta_would_put_and_writes_nothing
============================== 1 passed in 1.67s ===============================
```

```
============================== 1 passed in 1.41s ===============================
```

```
============================== 1 passed in 1.27s ===============================
```

## Reasons

- **tests_item**: the delta's dry run of a rotated key says `would_write` True and writes nothing.
- **real_path**: the migration copy's own radar-exa step (`scripts/workspaces/migrate_copy.py` `radar_exa_step`, `_radar_exa_to_write`, `_copy_credential`), in M3's delta pass and as M2's, through the store's real wiring on moto (KMS, SSM, DynamoDB).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
