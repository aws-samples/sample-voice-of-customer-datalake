---
item: 7.366.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_plugins.py::test_the_enable_is_refused_once_default_is_no_longer_migrating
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_plugins.py::test_the_enable_is_refused_once_default_is_no_longer_migrating
```

Every run below is this command, run from the root of a scratch tree checked out at 4cc8b5412 with its files made equal
to the author's staged tree, 4d232362 (nothing unstaged there). `-c`, `--rootdir` and the node id point into that
tree (`<scratch>`), and `-rA` was added to show the passing line. Interpreter: CPython 3.15.2. The author's tree was
not edited.

## Break

The enable is checked against `created_by` alone, not `migrating`. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/workspace_plugin_settings.py
+++ b/voc-datalake/lambda/shared/workspace_plugin_settings.py
@@ -259,1 +259,1 @@
-                                'ConditionExpression': '#status = :migrating AND created_by = :actor',
+                                'ConditionExpression': 'attribute_exists(#status) AND created_by = :actor',
```

## Red

```
________ test_the_enable_is_refused_once_default_is_no_longer_migrating ________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_plugins.py:311: in test_the_enable_is_refused_once_default_is_no_longer_migrating
    with pytest.raises(NotFoundError):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE NotFoundError
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_plugins.py::test_the_enable_is_refused_once_default_is_no_longer_migrating
============================== 1 failed in 1.30s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_plugins.py::test_the_enable_is_refused_once_default_is_no_longer_migrating
============================== 1 passed in 1.17s ===============================
```

```
============================== 1 passed in 1.09s ===============================
```

```
============================== 1 passed in 0.98s ===============================
```

## Reasons

- **tests_item**: with default's `META` set to `active`, the enable raises NotFoundError.
- **real_path**: shared/workspace_plugin_settings.py's own `enable_migration_plugin` on moto's voc-workspaces, `default`'s `META` set to `active` by the test.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected keys, rows, counts and parameters are the test's literals or rows and parameters read back from moto, not values the step computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
