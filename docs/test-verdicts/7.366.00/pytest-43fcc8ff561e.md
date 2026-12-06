---
item: 7.366.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_plugins.py::test_a_plugin_outside_the_ceiling_is_never_copied_nor_enabled
digest: 1bbc9af82410586d24afb1e0991466f9450024e8dfe0336280e7a45fff35a427
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-k/author
sha: 4cc8b5412
tree: 4d232362a4d815a614578f15dc5192275f805ec5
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

Two walls taken down together: the shared secret's namespaces are read for a plugin the ceiling does not name (`synthetic_reviews`), and kept without the filter to the ceiling's workspace plugins. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -529,2 +529,2 @@
-    every = plugin_namespaces(store.shared_secret(), [*ceiling, *DEPLOYMENT_ONLY_PLUGINS])
-    settings = {plugin: values for plugin, values in every.items() if plugin in on}
+    secret = store.shared_secret()
+    settings = plugin_namespaces(secret, [*ceiling, 'synthetic_reviews'])
```

## Red

```
________ test_a_plugin_outside_the_ceiling_is_never_copied_nor_enabled _________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_plugins.py:149: in test_a_plugin_outside_the_ceiling_is_never_copied_nor_enabled
    assert (_parameter(deployment, 'synthetic_reviews'), _enabled(deployment, 'synthetic_reviews')) == (None, False)
E   AssertionError: assert ({'seed': 'ex...seed'}, False) == (None, False)
E     
E     At index 0 diff: {'seed': 'example-seed'} != None
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_plugins.py::test_a_plugin_outside_the_ceiling_is_never_copied_nor_enabled
============================== 1 failed in 3.53s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_plugins.py::test_a_plugin_outside_the_ceiling_is_never_copied_nor_enabled
============================== 1 passed in 1.68s ===============================
```

```
============================== 1 passed in 4.61s ===============================
```

```
============================== 1 passed in 2.25s ===============================
```

## Reasons

- **tests_item**: synthetic_reviews, outside the ceiling, gets no parameter and is not enabled.
- **real_path**: the script's own `plugins` step (`STEP_RUNS['plugins']`) through its own boto3 wiring (`store_for`) over moto's DynamoDB, KMS, SSM and Secrets Manager; the workspaces function's configuration answered by a stand-in that checks the name the step asks for.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red). Two walls hold this test, each alone: the namespaces are read only for the ceiling's ids (and the deployment-only ones), and only the ceiling's workspace plugins are kept (`settings`'s filter); the break above takes down both.
- **not_tautology**: the expected keys, rows, counts and parameters are the test's literals or rows and parameters read back from moto, not values the step computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
