---
item: 7.488.00
test: voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_workspace_exa.py::test_the_key_is_read_decrypted_once_per_scan
digest: f3363909943005e1ac27710a162ca4eabe306f3b3af52ba272897495f77dbaa9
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_workspace_exa.py::test_the_key_is_read_decrypted_once_per_scan
```

Every run below is this command, run from the root of a scratch tree checked out at 07e3d7e4e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The scan reads the workspace's key a second time to re-check it. In the scratch tree:

```diff
--- a/voc-datalake/lambda/jobs/radar_scan/handler.py
+++ b/voc-datalake/lambda/jobs/radar_scan/handler.py
@@ -181,1 +181,3 @@
-    exa_key = load_exa_key() if workspace is None else load_workspace_exa_key(workspace.ws)
+    exa_key = load_exa_key() if workspace is None else load_workspace_exa_key(workspace.ws)
+    if workspace is not None and not load_workspace_exa_key(workspace.ws):
+        exa_key = None
```

## Red

```
_________________ test_the_key_is_read_decrypted_once_per_scan _________________
<scratch>/voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_workspace_exa.py:92: in test_the_key_is_read_decrypted_once_per_scan
    assert reads.call_args_list == [((), {'Name': f'{PREFIX}/{A.ws}/credentials/_radar_exa', 'WithDecryption': True})]
E   AssertionError: assert [call(Name='/...ryption=True)] == [((), {'Name'...tion': True})]
E     
E     Left contains one more item: call(Name='/voc/ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/credentials/_radar_exa', WithDecryption=True)
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_workspace_exa.py::test_the_key_is_read_decrypted_once_per_scan
============================== 1 failed in 0.83s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_workspace_exa.py::test_the_key_is_read_decrypted_once_per_scan
============================== 1 passed in 0.75s ===============================
```

```
============================== 1 passed in 0.76s ===============================
```

```
============================== 1 passed in 0.76s ===============================
```

## Reasons

- **tests_item**: A workspace's scan makes exactly one GetParameter of its key, decrypted.
- **real_path**: the item's own production code (`lambda/jobs/radar_scan/handler.py`), driven by `lambda/jobs/radar_scan/test/test_radar_scan_workspace_exa.py` through its real path (the handler, the scan, the migration step or the store's wiring, on moto or its stand-ins).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
