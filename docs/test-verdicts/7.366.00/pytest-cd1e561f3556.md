---
item: 7.366.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_watermarks.py::test_the_copied_key_is_the_one_a_workspaces_ingestor_reads
digest: b852dba305bf08696c489f1ac9a7bee3a1017523991ba3e32676f9aedc2b44df
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-k/author
sha: 4cc8b5412
tree: fc4f716ced61ce0bbe4c90d62b88ae3c8efc92d2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2, plugins, credentials and watermarks: two operator steps of `scripts/workspaces/migrate_copy.py`, no change to the
product.
- **`watermarks`:** each deployment watermark `{plugin}#{key}` (voc-watermarks, keyed on `source` alone) is copied to
  default's `WS#{d}#{plugin}#{key}`, the key default's ingestor reads, each listed first in voc-aggregates'
  `WS#{d}#WATERMARK_KEYS` / `{plugin}#{key}` (the directory default's hard delete reads). The email intake's dedupe
  rows and another workspace's watermarks are left; a watermark naming no plugin stops the step by name, the dry run
  too. A rerun writes nothing twice.
- **`plugins`:** each plugin of the deployment's ceiling (the workspaces API's `ENABLED_SOURCES`, never a
  deployment-only plugin) whose namespace in the shared secret holds a setting gets its credentials in one SSM
  SecureString and its `configs` list in `WS#{d}#PLUGIN_CONFIG`, through the workspace's own store. An empty value
  is no setting, and each key belongs to the longest plugin id it starts with. Every plugin of the ceiling is
  enabled in default (`enable_migration_plugin`: its audit row, then one transaction checked against default's
  `META` reading `migrating` and created by the migration). Settings already in default that are not the
  deployment's stop the step and are never overwritten. The report counts and prints no value.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_watermarks.py::test_the_copied_key_is_the_one_a_workspaces_ingestor_reads
```

Every run below is this command, run from the root of a scratch tree checked out at 4cc8b5412 with its files made equal
to the author's staged tree, fc4f716c (nothing unstaged there). `-c`, `--rootdir` and the node id point into that
tree (`<scratch>`), and `-rA` was added to show the passing line. Interpreter: CPython 3.15.2. The author's tree was
not edited.

## Break

A watermark's `source` is no longer rewritten under default's prefix. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_copy.py
+++ b/voc-datalake/scripts/workspaces/migration_copy.py
@@ -65,1 +65,1 @@
-    'voc-watermarks': ('source',),
+    'voc-watermarks': (),
```

## Red

```
__________ test_the_copied_key_is_the_one_a_workspaces_ingestor_reads __________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_watermarks.py:102: in test_the_copied_key_is_the_one_a_workspaces_ingestor_reads
    assert watermark_key(WorkspaceScope(deployment.ws), 'webscraper', 'example-site') in _copied(deployment)
E   AssertionError: assert 'WS#ws_01M95KKBGYXXR44XEFNKSMZAN8#webscraper#example-site' in {}
E    +  where 'WS#ws_01M95KKBGYXXR44XEFNKSMZAN8#webscraper#example-site' = watermark_key(WorkspaceScope(ws='ws_01M95KKBGYXXR44XEFNKSMZAN8'), 'webscraper', 'example-site')
E    +    where WorkspaceScope(ws='ws_01M95KKBGYXXR44XEFNKSMZAN8') = WorkspaceScope('ws_01M95KKBGYXXR44XEFNKSMZAN8')
E    +      where 'ws_01M95KKBGYXXR44XEFNKSMZAN8' = namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xf81daaa11380>, meta=<function store_fo...'), tables={'voc-watermarks': dynamodb.Table(name='voc-watermarks')}, watermarks=dynamodb.Table(name='voc-watermarks')).ws
E    +  and   {} = _copied(namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xf81daaa11380>, meta=<function store_fo...'), tables={'voc-watermarks': dynamodb.Table(name='voc-watermarks')}, watermarks=dynamodb.Table(name='voc-watermarks')))
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_watermarks.py::test_the_copied_key_is_the_one_a_workspaces_ingestor_reads
============================== 1 failed in 1.26s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_watermarks.py::test_the_copied_key_is_the_one_a_workspaces_ingestor_reads
============================== 1 passed in 1.41s ===============================
```

```
============================== 1 passed in 0.85s ===============================
```

```
============================== 1 passed in 0.94s ===============================
```

## Reasons

- **tests_item**: default holds `watermark_key(default, 'webscraper', 'example-site')`, the key its ingestor reads.
- **real_path**: the script's own `watermarks` step (`STEP_RUNS` through `run_copy_step`, its `store_for` wiring) over moto's voc-watermarks (keyed on `source` alone, as the core stack makes it) and voc-aggregates, so its own scan, copy, listing, order and checkpoint run.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected keys, rows, counts and parameters are the test's literals or rows and parameters read back from moto, not values the step computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
