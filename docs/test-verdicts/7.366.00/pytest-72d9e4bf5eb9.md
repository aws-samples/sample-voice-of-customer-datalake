---
item: 7.366.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_watermarks.py::test_each_watermark_is_listed_in_defaults_directory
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_watermarks.py::test_each_watermark_is_listed_in_defaults_directory
```

Every run below is this command, run from the root of a scratch tree checked out at 4cc8b5412 with its files made equal
to the author's staged tree, fc4f716c (nothing unstaged there). `-c`, `--rootdir` and the node id point into that
tree (`<scratch>`), and `-rA` was added to show the passing line. Interpreter: CPython 3.15.2. The author's tree was
not edited.

## Break

Each watermark is listed with its plugin and key swapped. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_copy.py
+++ b/voc-datalake/scripts/workspaces/migration_copy.py
@@ -261,1 +261,1 @@
-    key = watermark_directory_key(WorkspaceScope(ws), *parts)
+    key = watermark_directory_key(WorkspaceScope(ws), parts[1], parts[0])
```

## Red

```
_____________ test_each_watermark_is_listed_in_defaults_directory ______________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_watermarks.py:110: in test_each_watermark_is_listed_in_defaults_directory
    assert listed == {tuple(watermark_directory_key(scope, 'webscraper', 'example-site').values()),
E   AssertionError: assert {('WS#ws_01M9...#webscraper')} == {('WS#ws_01M9...xample-site')}
E     
E     Extra items in the left set:
E     ('WS#ws_01M95KKB1Q2QR89AY6B02DMECS#WATERMARK_KEYS', 'example-site#webscraper')
E     ('WS#ws_01M95KKB1Q2QR89AY6B02DMECS#WATERMARK_KEYS', 'a1#reviews#app_reviews_ios')
E     Extra items in the right set:
E     ('WS#ws_01M95KKB1Q2QR89AY6B02DMECS#WATERMARK_KEYS', 'webscraper#example-site')
E     ('WS#ws_01M95KKB1Q2QR89AY6B02DMECS#WATERMARK_KEYS', 'app_reviews_ios#a1#reviews')
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_watermarks.py::test_each_watermark_is_listed_in_defaults_directory
============================== 1 failed in 0.78s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_watermarks.py::test_each_watermark_is_listed_in_defaults_directory
============================== 1 passed in 1.01s ===============================
```

```
============================== 1 passed in 1.12s ===============================
```

```
============================== 1 passed in 1.04s ===============================
```

## Reasons

- **tests_item**: each watermark is listed at `watermark_directory_key(default, plugin, key)`, `app_reviews_ios` / `a1#reviews` included.
- **real_path**: the script's own `watermarks` step (`STEP_RUNS` through `run_copy_step`, its `store_for` wiring) over moto's voc-watermarks (keyed on `source` alone, as the core stack makes it) and voc-aggregates, so its own scan, copy, listing, order and checkpoint run.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected keys, rows, counts and parameters are the test's literals or rows and parameters read back from moto, not values the step computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
