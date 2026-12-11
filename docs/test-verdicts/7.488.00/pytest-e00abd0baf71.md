---
item: 7.488.00
test: voc-datalake/lambda/api/test/test_radar_exa_key_workspace.py::test_a_malformed_prefix_is_a_500_before_anything_is_written[PUT-body0-voc/ws]
digest: f40c9d48e0ee448e456fbcb7058d14e4fc78440f93170f21bbc124aaf0072e5d
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_radar_exa_key_workspace.py::test_a_malformed_prefix_is_a_500_before_anything_is_written[PUT-body0-voc/ws]'
```

Every run below is this command, run from the root of a scratch tree checked out at 07e3d7e4e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The asked change is audited before the name check, so a malformed prefix leaves an audit row. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/radar_exa_routes.py
+++ b/voc-datalake/lambda/shared/radar_exa_routes.py
@@ -123,5 +123,6 @@
-    prefix = workspace_parameter_prefix()
-    try:
-        radar_exa_parameter_name(prefix, workspace.ws)
-    except ValueError as error:
-        raise ConfigurationError('Workspace parameters not configured') from error
+    prefix = workspace_parameter_prefix()
+    _record(workspace, action)
+    try:
+        radar_exa_parameter_name(prefix, workspace.ws)
+    except ValueError as error:
+        raise ConfigurationError('Workspace parameters not configured') from error
```

## Red

```
_ test_a_malformed_prefix_is_a_500_before_anything_is_written[PUT-body0-voc/ws] _
<scratch>/voc-datalake/lambda/api/test/test_radar_exa_key_workspace.py:213: in test_a_malformed_prefix_is_a_500_before_anything_is_written
    assert (status, _audit()) == (500, [])
E   AssertionError: assert (500, [{'pk':...': 'admin'}}]) == (500, [])
E     
E     At index 1 diff: [{'pk': 'AUDIT#WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'kind': 'radar_exa_key', 'action': 'save', 'actor': {'sub': 'sub-admin', 'kind': 'admin'}}] != []
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_radar_exa_key_workspace.py::test_a_malformed_prefix_is_a_500_before_anything_is_written[PUT-body0-voc/ws]
============================== 1 failed in 0.69s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_radar_exa_key_workspace.py::test_a_malformed_prefix_is_a_500_before_anything_is_written[PUT-body0-voc/ws]
============================== 1 passed in 0.67s ===============================
```

```
============================== 1 passed in 0.67s ===============================
```

```
============================== 1 passed in 0.65s ===============================
```

## Reasons

- **tests_item**: A PUT with prefix 'voc/ws' is a 500 with no audit row.
- **real_path**: the item's own production code (`lambda/shared/radar_exa_routes.py`), driven by `lambda/api/test/test_radar_exa_key_workspace.py` through its real path (the handler, the scan, the migration step or the store's wiring, on moto or its stand-ins).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
