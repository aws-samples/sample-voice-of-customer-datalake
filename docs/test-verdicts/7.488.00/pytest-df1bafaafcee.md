---
item: 7.488.00
test: voc-datalake/lambda/api/test/test_radar_exa_key_workspace.py::test_the_settings_say_whether_the_workspaces_own_key_is_stored_never_the_deployments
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_radar_exa_key_workspace.py::test_the_settings_say_whether_the_workspaces_own_key_is_stored_never_the_deployments
```

Every run below is this command, run from the root of a scratch tree checked out at 07e3d7e4e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

Inside a workspace the settings say configured when the deployment's key is stored. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/radar_exa_routes.py
+++ b/voc-datalake/lambda/shared/radar_exa_routes.py
@@ -84,1 +84,1 @@
-    configured = exa_key_configured() if workspace is None else _workspace_key_stored(workspace)
+    configured = exa_key_configured() or (workspace is not None and _workspace_key_stored(workspace))
```

## Red

```
_ test_the_settings_say_whether_the_workspaces_own_key_is_stored_never_the_deployments _
<scratch>/voc-datalake/lambda/api/test/test_radar_exa_key_workspace.py:100: in test_the_settings_say_whether_the_workspaces_own_key_is_stored_never_the_deployments
    assert _call_in(world, lambda_context, 'GET', path)[1]['settings']['exa_configured'] is False
E   assert True is False
FAILED <scratch>/voc-datalake/lambda/api/test/test_radar_exa_key_workspace.py::test_the_settings_say_whether_the_workspaces_own_key_is_stored_never_the_deployments
============================== 1 failed in 1.16s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_radar_exa_key_workspace.py::test_the_settings_say_whether_the_workspaces_own_key_is_stored_never_the_deployments
============================== 1 passed in 1.18s ===============================
```

```
============================== 1 passed in 1.18s ===============================
```

```
============================== 1 passed in 1.18s ===============================
```

## Reasons

- **tests_item**: In a workspace exa_configured follows only the workspace's own key, never the deployment's.
- **real_path**: the item's own production code (`lambda/shared/radar_exa_routes.py`), driven by `lambda/api/test/test_radar_exa_key_workspace.py` through its real path (the handler, the scan, the migration step or the store's wiring, on moto or its stand-ins).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
