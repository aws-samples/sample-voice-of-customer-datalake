---
item: 7.488.00
test: voc-datalake/lambda/shared/test/test_mcp_global_tools_steps.py::TestRadar::test_settings_with_no_exa_flag_are_dropped_whole[settings0]
digest: 453d018788693cee593dd7f271c3568f2849953165dcf4472e35dda83429b4f7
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_mcp_global_tools_steps.py::TestRadar::test_settings_with_no_exa_flag_are_dropped_whole[settings0]'
```

Every run below is this command, run from the root of a scratch tree checked out at 07e3d7e4e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

Settings without a boolean exa flag are answered as exa_configured False instead of dropped. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/mcp_global_tools_steps.py
+++ b/voc-datalake/lambda/shared/mcp_global_tools_steps.py
@@ -267,2 +267,2 @@
-        if isinstance(settings, Mapping) and isinstance(settings.get('exa_configured'), bool):
-            overview['settings'] = {'exa_configured': settings['exa_configured']}
+        if isinstance(settings, Mapping):
+            overview['settings'] = {'exa_configured': settings.get('exa_configured') is True}
```

## Red

```
E   AssertionError: assert {'brands': []...ured': False}} == {'brands': []}
E     
E     Omitting 1 identical items, use -vv to show
E     Left contains 1 more item:
E     {'settings': {'exa_configured': False}}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_mcp_global_tools_steps.py::TestRadar::test_settings_with_no_exa_flag_are_dropped_whole[settings0]
============================== 1 failed in 0.44s ===============================
```

(The assertion lines first above are from a rerun of the same break with `--tb=short`, the excerpt having left them out: red at the test's own assert.)

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_mcp_global_tools_steps.py::TestRadar::test_settings_with_no_exa_flag_are_dropped_whole[settings0]
============================== 1 passed in 0.41s ===============================
```

```
============================== 1 passed in 0.41s ===============================
```

```
============================== 1 passed in 0.42s ===============================
```

## Reasons

- **tests_item**: Settings {'s': 1} leave the overview as {'brands': []}.
- **real_path**: the item's own production code (`lambda/shared/mcp_global_tools_steps.py`), driven by `lambda/shared/test/test_mcp_global_tools_steps.py` through its real path (the handler, the scan, the migration step or the store's wiring, on moto or its stand-ins).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
