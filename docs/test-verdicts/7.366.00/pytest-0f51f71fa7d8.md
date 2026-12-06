---
item: 7.366.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_plugins.py::test_a_plugins_credentials_go_to_its_parameter_in_default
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_plugins.py::test_a_plugins_credentials_go_to_its_parameter_in_default
```

Every run below is this command, run from the root of a scratch tree checked out at 4cc8b5412 with its files made equal
to the author's staged tree, 4d232362 (nothing unstaged there). `-c`, `--rootdir` and the node id point into that
tree (`<scratch>`), and `-rA` was added to show the passing line. Interpreter: CPython 3.15.2. The author's tree was
not edited.

## Break

Only a plugin's config list is written, not its credentials. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -942,1 +942,1 @@
-        writer.write({f'{plugin}_{key}': value for key, value in values.items()})
+        writer.write({f'{plugin}_{key}': value for key, value in values.items() if key == 'configs'})
```

## Red

```
__________ test_a_plugins_credentials_go_to_its_parameter_in_default ___________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_plugins.py:123: in test_a_plugins_credentials_go_to_its_parameter_in_default
    assert _parameter(deployment, 'github_issues') == {'token': TOKEN, 'webhook_secret': 'example-webhook-secret'}
E   AssertionError: assert None == {'token': 'example-token-0123', 'webhook_secret': 'example-webhook-secret'}
E    +  where None = _parameter(namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xf762d3b06f00>, meta=<function store_fo...voc-workspaces'), aggregates=dynamodb.Table(name='voc-aggregates'), ssm=<botocore.client.SSM object at 0xf762d3cdc1a0>), 'github_issues')
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_plugins.py::test_a_plugins_credentials_go_to_its_parameter_in_default
============================== 1 failed in 1.61s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_plugins.py::test_a_plugins_credentials_go_to_its_parameter_in_default
============================== 1 passed in 1.94s ===============================
```

```
============================== 1 passed in 2.01s ===============================
```

```
============================== 1 passed in 3.03s ===============================
```

## Reasons

- **tests_item**: github_issues' token and webhook secret land in its parameter in default.
- **real_path**: the script's own `plugins` step (`STEP_RUNS['plugins']`) through its own boto3 wiring (`store_for`) over moto's DynamoDB, KMS, SSM and Secrets Manager; the workspaces function's configuration answered by a stand-in that checks the name the step asks for.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected keys, rows, counts and parameters are the test's literals or rows and parameters read back from moto, not values the step computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
