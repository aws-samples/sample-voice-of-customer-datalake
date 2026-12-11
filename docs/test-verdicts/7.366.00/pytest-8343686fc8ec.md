---
item: 7.366.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_watermarks.py::test_a_rerun_of_a_page_writes_nothing_twice
digest: 5097ba3d14401cdfaaf943768212248f4ab01d4eb8039f51f4b222267c277529
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-k/author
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_watermarks.py::test_a_rerun_of_a_page_writes_nothing_twice
```

Every run below is this command, run from the root of a scratch tree checked out at 4cc8b5412 with its files made equal
to the author's staged tree, fc4f716c (nothing unstaged there). `-c`, `--rootdir` and the node id point into that
tree (`<scratch>`), and `-rA` was added to show the passing line. Interpreter: CPython 3.15.2. The author's tree was
not edited.

## Break

A copy is put whether its key is taken or not (`put_new` puts with no condition).

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -4820,7 +4820,8 @@
 def put_new(table: Any, item: Mapping[str, Any], *, keys: Sequence[str] = copier.DEFAULT_TABLE_KEYS) -> bool:
     """Put ``item`` only if its key is new (``keys[0]``, the table's partition attribute, absent there); False when it
     is taken (anything else raises)."""
-    return _put_if(table, item, 'attribute_not_exists(#partition)', {'#partition': keys[0]})
+    table.put_item(Item=dict(item))
+    return True
 
 
 def _put_if(table: Any, item: Mapping[str, Any], condition: str, names: Mapping[str, str],
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_watermarks.py F        [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_watermarks.py:178: in test_a_rerun_of_a_page_writes_nothing_twice
E   AssertionError: assert {'read': 2, '...nged': 0, ...} == {'read': 2, '...nged': 0, ...}
E     
E     Omitting 2 identical items, use -vv to show
E     Differing items:
E     {'copied': 2} != {'copied': 0}
E     {'listed_already': 0} != {'listed_already': 2}
E     {'already': 0} != {'already': 2}
E     {'listed': 2} != {'listed': 0}
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_watermarks.py::test_a_rerun_of_a_page_writes_nothing_twice
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_watermarks.py .        [100%]
========================= 1 passed, 1 warning in 0.86s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_watermarks.py .        [100%]
========================= 1 passed, 1 warning in 0.84s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_watermarks.py .        [100%]
========================= 1 passed, 1 warning in 0.89s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: a run stopped before its checkpoint, run again, finds each listing and copy there: nothing copied or listed twice.
- **real_path**: the script's own `watermarks` step (`STEP_RUNS` through `run_copy_step`, its `store_for` wiring) over moto's voc-watermarks (keyed on `source` alone, as the core stack makes it) and voc-aggregates, so its own scan, copy, listing, order and checkpoint run.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected keys, rows, counts and parameters are the test's literals or rows and parameters read back from moto, not values the step computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval/243 on voc-lead's train 14 (at 98abe1c11) as 7.366.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.366.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.366.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.366.00: a later carry rewrote the lines the earlier verdict's break edited, so the Break is that same bug refitted to the code as it is now (put_new now hands its conditional put to `_put_if`, which M3's `replace_ours` shares, so the break is in put_new). The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.366.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
