---
item: 7.366.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_plugins.py::test_a_plugin_outside_the_ceiling_is_never_copied_nor_enabled
digest: 4b1ce05c48fca399f977721872336de2d492b18f1c5283ed547a109afd74fdb4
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_plugins.py::test_a_plugin_outside_the_ceiling_is_never_copied_nor_enabled
```

Every run below is this command, run from the root of a scratch tree checked out at 4cc8b5412 with its files made equal
to the author's staged tree, 4d232362 (nothing unstaged there). `-c`, `--rootdir` and the node id point into that
tree (`<scratch>`), and `-rA` was added to show the passing line. Interpreter: CPython 3.15.2. The author's tree was
not edited.

## Break

The plugins step keeps the shared secret's settings of every plugin of the checkout but the deployment-only ones, not only the ceiling's workspace plugins, so a plugin the ceiling does not name gets its credentials copied into default.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1136,7 +1136,7 @@
     # ``import_<key>``, nor a plugin's that left the ceiling as a shorter id's.
     secret = store.shared_secret()
     every = plugin_namespaces(secret, [*ceiling, *DEPLOYMENT_ONLY_PLUGINS, *store.known_plugins()])
-    settings = {plugin: values for plugin, values in every.items() if plugin in on}
+    settings = {plugin: values for plugin, values in every.items() if plugin not in DEPLOYMENT_ONLY_PLUGINS}  # voc-eval break
     # every name the secret holds a value under: a recorded plugin with one is never cleared (out of the ceiling or of
     # the checkout, its source turned off, not its credentials cleared); a shorter id's prefix stops too, never deletes
     secret_names = frozenset(str(name) for name, value in secret.items() if value not in ('', None))
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_plugins.py F           [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_plugins.py:149: in test_a_plugin_outside_the_ceiling_is_never_copied_nor_enabled
E   AssertionError: assert ({'seed': 'ex...seed'}, False) == (None, False)
E     
E     At index 0 diff: {'seed': 'example-seed'} != None
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_plugins.py::test_a_plugin_outside_the_ceiling_is_never_copied_nor_enabled
========================= 1 failed, 1 warning in 1.24s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_plugins.py .           [100%]
========================= 1 passed, 1 warning in 1.24s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_plugins.py .           [100%]
========================= 1 passed, 1 warning in 1.25s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_plugins.py .           [100%]
========================= 1 passed, 1 warning in 1.31s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: synthetic_reviews, outside the ceiling, gets no parameter and is not enabled.
- **real_path**: the script's own `plugins` step (`STEP_RUNS['plugins']`) through its own boto3 wiring (`store_for`) over moto's DynamoDB, KMS, SSM and Secrets Manager; the workspaces function's configuration answered by a stand-in that checks the name the step asks for.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red). Two walls hold this test, each alone: the namespaces are read only for the ceiling's ids (and the deployment-only ones), and only the ceiling's workspace plugins are kept (`settings`'s filter); the break above takes down both.
- **not_tautology**: the expected keys, rows, counts and parameters are the test's literals or rows and parameters read back from moto, not values the step computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval/243 on voc-lead's train 14 (at 98abe1c11) as 7.366.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest, and rewrote the lines the earlier Break named (the plugins and design-tools steps held at their edges, and M2h2's merge). The Break above is the earlier verdict's own wall, refitted to the lines as they are now; the Red and Green are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.366.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.366.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.366.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.366.00, as (A): train 47's carry of this entry was reverted with its support-change record, and its earlier verdict's Break no longer places on the code as it is now (break text found 0 times). The Break is that rule broken at its current place; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
