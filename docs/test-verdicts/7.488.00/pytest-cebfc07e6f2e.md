---
item: 7.488.00
test: voc-datalake/lambda/api/test/test_radar_exa_key_workspace.py::test_an_admin_saves_the_workspaces_own_key_audited_first_and_its_version_bumped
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_radar_exa_key_workspace.py::test_an_admin_saves_the_workspaces_own_key_audited_first_and_its_version_bumped
```

Every run below is this command, run from the root of a scratch tree checked out at 07e3d7e4e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A workspace's key change bumps the deployment's Radar version instead of the workspace's. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/radar_exa_routes.py
+++ b/voc-datalake/lambda/shared/radar_exa_routes.py
@@ -135,1 +135,1 @@
-    bump_radar_version(_table(), workspace)
+    bump_radar_version(_table())
```

## Red

```
_ test_an_admin_saves_the_workspaces_own_key_audited_first_and_its_version_bumped _
<scratch>/voc-datalake/lambda/api/test/test_radar_exa_key_workspace.py:94: in test_an_admin_saves_the_workspaces_own_key_audited_first_and_its_version_bumped
    assert (_version(radar, WorkspaceScope(WS)), _version(radar)) == (1, None)
E   AssertionError: assert (None, Decimal('1')) == (1, None)
E     
E     At index 0 diff: None != 1
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_radar_exa_key_workspace.py::test_an_admin_saves_the_workspaces_own_key_audited_first_and_its_version_bumped
============================== 1 failed in 1.19s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_radar_exa_key_workspace.py::test_an_admin_saves_the_workspaces_own_key_audited_first_and_its_version_bumped
============================== 1 passed in 1.21s ===============================
```

```
============================== 1 passed in 1.19s ===============================
```

```
============================== 1 passed in 1.13s ===============================
```

## Reasons

- **tests_item**: The save is stored, audited, and bumps the workspace's own Radar version, not the deployment's.
- **real_path**: the item's own production code (`lambda/shared/radar_exa_routes.py`), driven by `lambda/api/test/test_radar_exa_key_workspace.py` through its real path (the handler, the scan, the migration step or the store's wiring, on moto or its stand-ins).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
