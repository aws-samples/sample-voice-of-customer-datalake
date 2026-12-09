---
item: 7.488.00
test: voc-datalake/lambda/shared/test/test_workspace_radar_exa_key.py::test_removing_a_key_that_is_not_there_is_done
digest: a6adc49087de5415883ecb0394cee1917de084280101ab3c0d46277e097564b1
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
sha: 07e3d7e4e
tree: dac327d677bc536736b42a70f0c6da6edd83d7b7
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A workspace's own Radar Exa key (the owner's decision of 2026-12-08, option B, with A as the stopgap): each
workspace's admins store and remove its own key, only its scans use it, and the migration copies the deployment's key
into `default`'s. Before this release a workspace kept no key (its key routes answered 409) and its scans never used
Exa.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_workspace_radar_exa_key.py::test_removing_a_key_that_is_not_there_is_done
```

Every run below is this command, run from the root of a scratch tree checked out at 07e3d7e4e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A remove first looks the key up and, finding none, never sends the delete. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/workspace_credentials.py
+++ b/voc-datalake/lambda/shared/workspace_credentials.py
@@ -188,3 +188,5 @@
-    as boto3 raised it."""
-    try:
-        client.delete_parameter(Name=radar_exa_parameter_name(prefix, ws))
+    as boto3 raised it."""
+    if not radar_exa_key_stored(client, prefix, ws):
+        return
+    try:
+        client.delete_parameter(Name=radar_exa_parameter_name(prefix, ws))
```

## Red

```
________________ test_removing_a_key_that_is_not_there_is_done _________________
<scratch>/voc-datalake/lambda/shared/test/test_workspace_radar_exa_key.py:116: in test_removing_a_key_that_is_not_there_is_done
    assert [kind for kind, _request in ssm.calls] == ['delete']
E   AssertionError: assert ['get'] == ['delete']
E     
E     At index 0 diff: 'get' != 'delete'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_workspace_radar_exa_key.py::test_removing_a_key_that_is_not_there_is_done
============================== 1 failed in 0.61s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_workspace_radar_exa_key.py::test_removing_a_key_that_is_not_there_is_done
============================== 1 passed in 0.86s ===============================
```

```
============================== 1 passed in 0.40s ===============================
```

```
============================== 1 passed in 0.50s ===============================
```

## Reasons

- **tests_item**: Removing a key that is not there is one DeleteParameter call and no error.
- **real_path**: the item's own production code (`lambda/shared/workspace_credentials.py`), driven by `lambda/shared/test/test_workspace_radar_exa_key.py` through its real path (the handler, the scan, the migration step or the store's wiring, on moto or its stand-ins).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
