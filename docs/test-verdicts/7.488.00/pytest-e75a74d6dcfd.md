---
item: 7.488.00
test: voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_workspace_exa.py::test_without_its_own_key_a_workspace_scans_without_exa_never_with_the_deployments
digest: f3363909943005e1ac27710a162ca4eabe306f3b3af52ba272897495f77dbaa9
verdict: ACCEPT
evaluator: voc-eval/248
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_workspace_exa.py::test_without_its_own_key_a_workspace_scans_without_exa_never_with_the_deployments
```

Every run below is this command, run from the root of a scratch tree checked out at 07e3d7e4e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A workspace without its own key falls back to the deployment's key.

```diff
diff --git a/voc-datalake/lambda/jobs/radar_scan/handler.py b/voc-datalake/lambda/jobs/radar_scan/handler.py
--- a/voc-datalake/lambda/jobs/radar_scan/handler.py
+++ b/voc-datalake/lambda/jobs/radar_scan/handler.py
@@ -178,7 +178,7 @@
     available. The Exa key is the deployment's for its scan and a workspace's own for that workspace's (docs/radar.md),
     never the other's; one that cannot be read is no Exa."""
     search = search_web if is_web_search_configured() else None
-    exa_key = load_exa_key() if workspace is None else load_workspace_exa_key(workspace.ws)
+    exa_key = load_exa_key() if workspace is None else (load_workspace_exa_key(workspace.ws) or load_exa_key())
     if search is None and not exa_key and not any(brand.feed_urls for brand in brands):
         return None
     return ScanSources(search=search, exa_key=exa_key)
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_workspace_exa.py F [100%]
voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_workspace_exa.py:52: in test_without_its_own_key_a_workspace_scans_without_exa_never_with_the_deployments
E   AssertionError: assert 'deployment_key_0000' is None
E    +  where 'deployment_key_0000' = _scanned_with({'mode': 'manual', 'workspace_id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'})
FAILED voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_workspace_exa.py::test_without_its_own_key_a_workspace_scans_without_exa_never_with_the_deployments
========================= 1 failed, 1 warning in 0.90s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_workspace_exa.py . [100%]
========================= 1 passed, 1 warning in 0.84s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_workspace_exa.py . [100%]
========================= 1 passed, 1 warning in 0.84s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_workspace_exa.py . [100%]
========================= 1 passed, 1 warning in 0.84s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: A workspace with no key of its own scans with no Exa key.
- **real_path**: the item's own production code (`lambda/jobs/radar_scan/handler.py`), driven by `lambda/jobs/radar_scan/test/test_radar_scan_workspace_exa.py` through its real path (the handler, the scan, the migration step or the store's wiring, on moto or its stand-ins).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.488.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
