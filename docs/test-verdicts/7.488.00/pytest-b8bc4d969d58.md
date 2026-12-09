---
item: 7.488.00
test: voc-datalake/lambda/shared/test/test_mcp_global_tools_steps.py::TestRadar::test_settings_with_no_exa_flag_are_dropped_whole[settings0]
digest: 99631b70180038c34506dcad87f21ac6652f6b269db69b14759e6240139ed10f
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
E     Left contains 1 more item:
E     {'settings': {'exa_configured': False}}
FAILED <scratch>/voc-datalake/lambda/shared/test/test_mcp_global_tools_steps.py::TestRadar::test_settings_with_no_exa_flag_are_dropped_whole[settings0]
============================== 1 failed in 0.50s ===============================
```

(The assertion lines first above are from a rerun of the same break with `--tb=short`, the excerpt having left them out: red at the test's own assert.)

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_mcp_global_tools_steps.py::TestRadar::test_settings_with_no_exa_flag_are_dropped_whole[settings0]
============================== 1 passed in 0.44s ===============================
```

```
============================== 1 passed in 0.43s ===============================
```

```
============================== 1 passed in 0.48s ===============================
```

## Reasons

- **tests_item**: Settings {'s': 1} leave the overview as {'brands': []}.
- **real_path**: the item's own production code (`lambda/shared/mcp_global_tools_steps.py`), driven by `lambda/shared/test/test_mcp_global_tools_steps.py` through its real path (the handler, the scan, the migration step or the store's wiring, on moto or its stand-ins).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
