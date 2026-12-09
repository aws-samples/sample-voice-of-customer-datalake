---
item: 7.488.00
test: voc-datalake/lambda/shared/test/test_mcp_global_tools_steps.py::TestRadar::test_no_brand_is_the_overview_with_only_whether_an_exa_key_is_set[True]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_mcp_global_tools_steps.py::TestRadar::test_no_brand_is_the_overview_with_only_whether_an_exa_key_is_set[True]'
```

Every run below is this command, run from the root of a scratch tree checked out at 07e3d7e4e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The MCP overview keeps every scan setting, not only exa_configured. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/mcp_global_tools_steps.py
+++ b/voc-datalake/lambda/shared/mcp_global_tools_steps.py
@@ -268,1 +268,1 @@
-            overview['settings'] = {'exa_configured': settings['exa_configured']}
+            overview['settings'] = dict(settings)
```

## Red

```
E   AssertionError: assert {'brands': [{...gured': True}} == {'brands': [{...gured': True}}
E     Differing items:
E     {'settings': {'cadence': 'weekly', 'query_cap': 30, 'exa_configured': True}} != {'settings': {'exa_configured': True}}
FAILED <scratch>/voc-datalake/lambda/shared/test/test_mcp_global_tools_steps.py::TestRadar::test_no_brand_is_the_overview_with_only_whether_an_exa_key_is_set[True]
============================== 1 failed in 0.56s ===============================
```

(The assertion lines first above are from a rerun of the same break with `--tb=short`, the excerpt having left them out: red at the test's own assert.)

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_mcp_global_tools_steps.py::TestRadar::test_no_brand_is_the_overview_with_only_whether_an_exa_key_is_set[True]
============================== 1 passed in 0.57s ===============================
```

```
============================== 1 passed in 0.45s ===============================
```

```
============================== 1 passed in 0.45s ===============================
```

## Reasons

- **tests_item**: radar_read's overview settings are only {'exa_configured': True}.
- **real_path**: the item's own production code (`lambda/shared/mcp_global_tools_steps.py`), driven by `lambda/shared/test/test_mcp_global_tools_steps.py` through its real path (the handler, the scan, the migration step or the store's wiring, on moto or its stand-ins).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
