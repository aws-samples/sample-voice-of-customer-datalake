---
item: 7.488.00
test: voc-datalake/lambda/api/test/test_radar_exa_key_workspace.py::test_an_aws_refusal_is_a_500_that_never_carries_the_key[PUT-body0-The Exa key could not be saved-save]
digest: e2833576d2e12aad17b17fed091654d14ae7976931259e92c75cf9ed1af0dcdd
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_radar_exa_key_workspace.py::test_an_aws_refusal_is_a_500_that_never_carries_the_key[PUT-body0-The Exa key could not be saved-save]'
```

Every run below is this command, run from the root of a scratch tree checked out at 07e3d7e4e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The asked change is audited only after it succeeds, so a refused save leaves only the failure row. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/radar_exa_routes.py
+++ b/voc-datalake/lambda/shared/radar_exa_routes.py
@@ -128,3 +128,3 @@
-    _record(workspace, action)
-    try:
-        change(get_ssm_client(), prefix)
+    try:
+        change(get_ssm_client(), prefix)
+        _record(workspace, action)
```

## Red

```
_ test_an_aws_refusal_is_a_500_that_never_carries_the_key[PUT-body0-The Exa key could not be saved-save] _
<scratch>/voc-datalake/lambda/api/test/test_radar_exa_key_workspace.py:183: in test_an_aws_refusal_is_a_500_that_never_carries_the_key
    assert [(row['action'], row.get('failed', False)) for row in _audit()] == [(asked, False), (asked, True)]
E   AssertionError: assert [('save', True)] == [('save', Fal...'save', True)]
E     
E     At index 0 diff: ('save', True) != ('save', False)
E     Right contains one more item: ('save', True)
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_radar_exa_key_workspace.py::test_an_aws_refusal_is_a_500_that_never_carries_the_key[PUT-body0-The Exa key could not be saved-save]
============================== 1 failed in 0.79s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_radar_exa_key_workspace.py::test_an_aws_refusal_is_a_500_that_never_carries_the_key[PUT-body0-The Exa key could not be saved-save]
============================== 1 passed in 0.77s ===============================
```

```
============================== 1 passed in 0.93s ===============================
```

```
============================== 1 passed in 0.74s ===============================
```

## Reasons

- **tests_item**: An SSM refusal is a 500 'could not be saved', no key leaked, audit rows (save, False) then (save, True).
- **real_path**: the item's own production code (`lambda/shared/radar_exa_routes.py`), driven by `lambda/api/test/test_radar_exa_key_workspace.py` through its real path (the handler, the scan, the migration step or the store's wiring, on moto or its stand-ins).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
