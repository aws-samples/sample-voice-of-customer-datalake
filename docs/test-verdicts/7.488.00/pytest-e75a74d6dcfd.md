---
item: 7.488.00
test: voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_workspace_exa.py::test_without_its_own_key_a_workspace_scans_without_exa_never_with_the_deployments
digest: 284c8e61d909aa7a0a1a0c0f6670e9b45b25c4e4f17021f86ef2e3cce69eb353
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_workspace_exa.py::test_without_its_own_key_a_workspace_scans_without_exa_never_with_the_deployments
```

Every run below is this command, run from the root of a scratch tree checked out at 07e3d7e4e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A workspace without its own key falls back to the deployment's key. In the scratch tree:

```diff
--- a/voc-datalake/lambda/jobs/radar_scan/handler.py
+++ b/voc-datalake/lambda/jobs/radar_scan/handler.py
@@ -181,1 +181,1 @@
-    exa_key = load_exa_key() if workspace is None else load_workspace_exa_key(workspace.ws)
+    exa_key = load_exa_key() if workspace is None else (load_workspace_exa_key(workspace.ws) or load_exa_key())
```

## Red

```
_ test_without_its_own_key_a_workspace_scans_without_exa_never_with_the_deployments _
<scratch>/voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_workspace_exa.py:52: in test_without_its_own_key_a_workspace_scans_without_exa_never_with_the_deployments
    assert _scanned_with({'mode': 'manual', 'workspace_id': A.ws}) is None
E   AssertionError: assert 'deployment_key_0000' is None
E    +  where 'deployment_key_0000' = _scanned_with({'mode': 'manual', 'workspace_id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'})
FAILED <scratch>/voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_workspace_exa.py::test_without_its_own_key_a_workspace_scans_without_exa_never_with_the_deployments
============================== 1 failed in 1.08s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_workspace_exa.py::test_without_its_own_key_a_workspace_scans_without_exa_never_with_the_deployments
============================== 1 passed in 1.08s ===============================
```

```
============================== 1 passed in 0.92s ===============================
```

```
============================== 1 passed in 0.93s ===============================
```

## Reasons

- **tests_item**: A workspace with no key of its own scans with no Exa key.
- **real_path**: the item's own production code (`lambda/jobs/radar_scan/handler.py`), driven by `lambda/jobs/radar_scan/test/test_radar_scan_workspace_exa.py` through its real path (the handler, the scan, the migration step or the store's wiring, on moto or its stand-ins).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
