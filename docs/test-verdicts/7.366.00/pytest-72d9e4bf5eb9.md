---
item: 7.366.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_watermarks.py::test_each_watermark_is_listed_in_defaults_directory
digest: 26b27ef93598e52263ee3dba682c69482e38626bda08726b101bece12a069c08
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-k/author
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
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

Each watermark is listed with its plugin and key swapped.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_copy.py b/voc-datalake/scripts/workspaces/migration_copy.py
--- a/voc-datalake/scripts/workspaces/migration_copy.py
+++ b/voc-datalake/scripts/workspaces/migration_copy.py
@@ -460,7 +460,7 @@
     parts = watermark_parts(str(item['source']))
     if parts is None:
         return None
-    key = watermark_directory_key(WorkspaceScope(ws), *parts)
+    key = watermark_directory_key(WorkspaceScope(ws), parts[1], parts[0])
     return {**key, MIGRATED_FROM: {'source': str(item['source'])}, MIGRATED_AT: at}
 
 
```

## Red

```
_____________ test_each_watermark_is_listed_in_defaults_directory ______________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_watermarks.py:110: in test_each_watermark_is_listed_in_defaults_directory
    assert listed == {tuple(watermark_directory_key(scope, 'webscraper', 'example-site').values()),
E   AssertionError: assert {('WS#ws_01M9...#webscraper')} == {('WS#ws_01M9...xample-site')}
E     
E     Extra items in the left set:
E     ('WS#ws_01M9ZBJH5ASK9D5WW6QMSTW6D6#WATERMARK_KEYS', 'example-site#webscraper')
E     ('WS#ws_01M9ZBJH5ASK9D5WW6QMSTW6D6#WATERMARK_KEYS', 'a1#reviews#app_reviews_ios')
E     Extra items in the right set:
E     ('WS#ws_01M9ZBJH5ASK9D5WW6QMSTW6D6#WATERMARK_KEYS', 'webscraper#example-site')
E     ('WS#ws_01M9ZBJH5ASK9D5WW6QMSTW6D6#WATERMARK_KEYS', 'app_reviews_ios#a1#reviews')
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_watermarks.py::test_each_watermark_is_listed_in_defaults_directory
============================== 1 failed in 1.16s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_watermarks.py::test_each_watermark_is_listed_in_defaults_directory
============================== 1 passed in 1.10s ===============================
```

```
============================== 1 passed in 1.07s ===============================
```

```
============================== 1 passed in 1.10s ===============================
```

## Reasons

- **tests_item**: each watermark is listed at `watermark_directory_key(default, plugin, key)`, `app_reviews_ios` / `a1#reviews` included.
- **real_path**: the script's own `watermarks` step (`STEP_RUNS` through `run_copy_step`, its `store_for` wiring) over moto's voc-watermarks (keyed on `source` alone, as the core stack makes it) and voc-aggregates, so its own scan, copy, listing, order and checkpoint run.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected keys, rows, counts and parameters are the test's literals or rows and parameters read back from moto, not values the step computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval/243 on voc-lead's train 14 (at 98abe1c11) as 7.366.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.366.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.366.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.366.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.366.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
