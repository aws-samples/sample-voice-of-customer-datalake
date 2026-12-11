---
item: 7.488.00
test: voc-datalake/lambda/api/test/test_radar_exa_key_workspace.py::test_a_delegated_caller_never_changes_it[PUT-body0]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_radar_exa_key_workspace.py::test_a_delegated_caller_never_changes_it[PUT-body0]'
```

Every run below is this command, run from the root of a scratch tree checked out at 07e3d7e4e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A delegated caller (an MCP token) acting for the workspace's admin may change its admin settings. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/request_workspace.py
+++ b/voc-datalake/lambda/shared/request_workspace.py
@@ -222,1 +222,1 @@
-    if caller_from_event(event).delegated:
+    if caller_from_event(event).delegated and context.role != 'admin':
```

## Red

```
_____________ test_a_delegated_caller_never_changes_it[PUT-body0] ______________
<scratch>/voc-datalake/lambda/api/test/test_radar_exa_key_workspace.py:146: in test_a_delegated_caller_never_changes_it
    assert (status, _stored(), _audit()) == (403, None, [])
E   AssertionError: assert (200, {'Name'...nd': 'mcp'}}]) == (403, None, [])
E     
E     At index 0 diff: 200 != 403
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_radar_exa_key_workspace.py::test_a_delegated_caller_never_changes_it[PUT-body0]
============================== 1 failed in 1.04s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_radar_exa_key_workspace.py::test_a_delegated_caller_never_changes_it[PUT-body0]
============================== 1 passed in 1.00s ===============================
```

```
============================== 1 passed in 1.02s ===============================
```

```
============================== 1 passed in 1.02s ===============================
```

## Reasons

- **tests_item**: An MCP token acting for the admin gets 403 on PUT, nothing stored, no audit row.
- **real_path**: the item's own production code (`lambda/shared/request_workspace.py`), driven by `lambda/api/test/test_radar_exa_key_workspace.py` through its real path (the handler, the scan, the migration step or the store's wiring, on moto or its stand-ins).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
