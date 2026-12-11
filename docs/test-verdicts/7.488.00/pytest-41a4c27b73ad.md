---
item: 7.488.00
test: voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_workspace_exa.py::test_an_unreadable_key_skips_exa_and_the_scan_goes_on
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_workspace_exa.py::test_an_unreadable_key_skips_exa_and_the_scan_goes_on
```

Every run below is this command, run from the root of a scratch tree checked out at 07e3d7e4e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A malformed prefix is read silently as no prefix, so the unreadable key is never logged.

```diff
diff --git a/voc-datalake/lambda/shared/radar_exa_key.py b/voc-datalake/lambda/shared/radar_exa_key.py
--- a/voc-datalake/lambda/shared/radar_exa_key.py
+++ b/voc-datalake/lambda/shared/radar_exa_key.py
@@ -109,7 +109,7 @@
     when it saved none, no prefix is configured, or it cannot be read or is not ``{"api_key": text}`` (logged by type,
     never the value): never raises, never the deployment's key."""
     prefix = os.environ.get('WORKSPACE_PARAMETER_PREFIX', '')
-    if not prefix:
+    if not prefix.startswith('/'):
         return None
     try:
         return read_radar_exa_key(_ssm(), prefix, ws)
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_workspace_exa.py F [100%]
voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_workspace_exa.py:69: in test_an_unreadable_key_skips_exa_and_the_scan_goes_on
E   assert "Radar: the workspace's Exa key could not be read (Exa is skipped)" in ''
E    +  where '' = <_pytest.logging.LogCaptureFixture object at 0xf1538f3652b0>.text
FAILED voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_workspace_exa.py::test_an_unreadable_key_skips_exa_and_the_scan_goes_on
========================= 1 failed, 1 warning in 0.90s =========================
```

## Green

After `radar_exa_key.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_workspace_exa.py . [100%]
========================= 1 passed, 1 warning in 0.85s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_workspace_exa.py . [100%]
========================= 1 passed, 1 warning in 0.85s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/radar_scan/test/test_radar_scan_workspace_exa.py . [100%]
========================= 1 passed, 1 warning in 0.86s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: A malformed prefix gives no Exa key and logs "could not be read (Exa is skipped)".
- **real_path**: the item's own production code (`lambda/shared/radar_exa_key.py`), driven by `lambda/jobs/radar_scan/test/test_radar_scan_workspace_exa.py` through its real path (the handler, the scan, the migration step or the store's wiring, on moto or its stand-ins).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.488.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
