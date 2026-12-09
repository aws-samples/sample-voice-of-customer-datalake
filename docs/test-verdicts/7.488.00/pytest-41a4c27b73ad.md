---
item: 7.488.00
test: voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_workspace_exa.py::test_an_unreadable_key_skips_exa_and_the_scan_goes_on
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_workspace_exa.py::test_an_unreadable_key_skips_exa_and_the_scan_goes_on
```

Every run below is this command, run from the root of a scratch tree checked out at 07e3d7e4e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A malformed prefix is read silently as no prefix, so the unreadable key is never logged. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/radar_exa_key.py
+++ b/voc-datalake/lambda/shared/radar_exa_key.py
@@ -112,2 +112,2 @@
-    if not prefix:
-        return None
+    if not prefix.startswith('/'):
+        return None
```

## Red

```
____________ test_an_unreadable_key_skips_exa_and_the_scan_goes_on _____________
<scratch>/voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_workspace_exa.py:69: in test_an_unreadable_key_skips_exa_and_the_scan_goes_on
    assert "Radar: the workspace's Exa key could not be read (Exa is skipped)" in caplog.text
E   assert "Radar: the workspace's Exa key could not be read (Exa is skipped)" in ''
E    +  where '' = <_pytest.logging.LogCaptureFixture object at 0xfd126b6a0980>.text
FAILED <scratch>/voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_workspace_exa.py::test_an_unreadable_key_skips_exa_and_the_scan_goes_on
============================== 1 failed in 0.91s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_workspace_exa.py::test_an_unreadable_key_skips_exa_and_the_scan_goes_on
============================== 1 passed in 1.19s ===============================
```

```
============================== 1 passed in 1.16s ===============================
```

```
============================== 1 passed in 0.85s ===============================
```

## Reasons

- **tests_item**: A malformed prefix gives no Exa key and logs "could not be read (Exa is skipped)".
- **real_path**: the item's own production code (`lambda/shared/radar_exa_key.py`), driven by `lambda/jobs/radar_scan/test/test_radar_scan_workspace_exa.py` through its real path (the handler, the scan, the migration step or the store's wiring, on moto or its stand-ins).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
