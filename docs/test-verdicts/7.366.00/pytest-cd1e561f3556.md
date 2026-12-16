---
item: 7.366.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_watermarks.py::test_the_copied_key_is_the_one_a_workspaces_ingestor_reads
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_watermarks.py::test_the_copied_key_is_the_one_a_workspaces_ingestor_reads
```

Every run below is this command, run from the root of a scratch tree checked out at 4cc8b5412 with its files made equal
to the author's staged tree, fc4f716c (nothing unstaged there). `-c`, `--rootdir` and the node id point into that
tree (`<scratch>`), and `-rA` was added to show the passing line. Interpreter: CPython 3.15.2. The author's tree was
not edited.

## Break

A watermark's `source` is no longer rewritten under default's prefix.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_copy.py b/voc-datalake/scripts/workspaces/migration_copy.py
--- a/voc-datalake/scripts/workspaces/migration_copy.py
+++ b/voc-datalake/scripts/workspaces/migration_copy.py
@@ -80,7 +80,7 @@
     'voc-conversations': ('pk',),
     # voc-watermarks (M2, plugins and watermarks): ``source``, its one key (``{plugin}#{key}`` to
     # ``WS#{d}#{plugin}#{key}``, shared/ws_repo.py ``watermark_key``).
-    'voc-watermarks': ('source',),
+    'voc-watermarks': (),
     # voc-feedback (M2h2): ``pk`` and the five index partitions, each as shared/feedback_partitions.py builds it in a
     # workspace (``WS#{d}#DATE#…`` to ``WS#{d}#CHANNEL#…``), so default's readers and its hard delete find the copies.
     'voc-feedback': ('pk', 'gsi1pk', 'gsi2pk', 'gsi3pk', 'gsi4pk', 'gsi5pk'),
```

## Red

```
__________ test_the_copied_key_is_the_one_a_workspaces_ingestor_reads __________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_watermarks.py:102: in test_the_copied_key_is_the_one_a_workspaces_ingestor_reads
    assert watermark_key(WorkspaceScope(deployment.ws), 'webscraper', 'example-site') in _copied(deployment)
E   AssertionError: assert 'WS#ws_01M9ZBJHA1N3ZTW149WCREF6QA#webscraper#example-site' in {}
E    +  where 'WS#ws_01M9ZBJHA1N3ZTW149WCREF6QA#webscraper#example-site' = watermark_key(WorkspaceScope(ws='ws_01M9ZBJHA1N3ZTW149WCREF6QA'), 'webscraper', 'example-site')
E    +    where WorkspaceScope(ws='ws_01M9ZBJHA1N3ZTW149WCREF6QA') = WorkspaceScope('ws_01M9ZBJHA1N3ZTW149WCREF6QA')
E    +      where 'ws_01M9ZBJHA1N3ZTW149WCREF6QA' = namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xf1cf2b139640>, meta=<function store_fo...'), tables={'voc-watermarks': dynamodb.Table(name='voc-watermarks')}, watermarks=dynamodb.Table(name='voc-watermarks')).ws
E    +  and   {} = _copied(namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xf1cf2b139640>, meta=<function store_fo...'), tables={'voc-watermarks': dynamodb.Table(name='voc-watermarks')}, watermarks=dynamodb.Table(name='voc-watermarks')))
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_watermarks.py::test_the_copied_key_is_the_one_a_workspaces_ingestor_reads
============================== 1 failed in 1.19s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_watermarks.py::test_the_copied_key_is_the_one_a_workspaces_ingestor_reads
============================== 1 passed in 1.09s ===============================
```

```
============================== 1 passed in 1.23s ===============================
```

```
============================== 1 passed in 0.87s ===============================
```

## Reasons

- **tests_item**: default holds `watermark_key(default, 'webscraper', 'example-site')`, the key its ingestor reads.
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
