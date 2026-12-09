---
item: 7.487.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py::test_m2_judges_every_plugin_before_its_first_write
digest: 943dbf0218dd49f7dc80094199c2031529303ae1bafa4173cafe8a0019bc0d73
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
sha: 07e3d7e4e
tree: ef03e12803a51cfe802353fe7f9d32888735fc65
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the cut-over's delta for the one-record steps (7.502.00): in M3's delta pass the plugins' and design tools'
settings the deployment changed since the migration copied them are put again over default's copy while that copy is
the migration's own (its keyed digest one the migration recorded, M2's or any delta pass's; each pass records what it
will put before it puts it); a put again cut short between a plugin's list and its credentials is finished by the
rerun or a later freeze. Every plugin is judged before any write, M2's step too, and the delta's dry run judges as its
apply. A copy another writer put stops the step (`plugin_differs`, `design_tools_differs`); the migration's copy
holding settings the deployment no longer holds stops it (`plugin_settings_gone`, `design_tools_gone`), default's
kept. Each pass writes its own record, M2's kept; digests only.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py::test_m2_judges_every_plugin_before_its_first_write
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 32 tree (07e3d7e4e with its staged landing fix, tree ef03e1280), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A plugin's copy is written as it is judged. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -910,1 +910,2 @@
-            plan.put[plugin] = SETTINGS_COPIED
+            store.save_plugin_values(ws, plugin, dict(values))
+            plan.put[plugin] = SETTINGS_COPIED
```

## Red

```
______________ test_m2_judges_every_plugin_before_its_first_write ______________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py:355: in test_m2_judges_every_plugin_before_its_first_write
    assert plugins._config(without_github, 'app_reviews_ios') is None
E   assert '[{"id": "a2", "app_name": "Example two"}]' is None
E    +  where '[{"id": "a2", "app_name": "Example two"}]' = <function _config at 0xe0fec80c17a0>(namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xe0fec3c9e770>, meta=<function store_fo...voc-workspaces'), aggregates=dynamodb.Table(name='voc-aggregates'), ssm=<botocore.client.SSM object at 0xe0fec4416e40>), 'app_reviews_ios')
E    +    where <function _config at 0xe0fec80c17a0> = plugins._config
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py::test_m2_judges_every_plugin_before_its_first_write
============================== 1 failed in 1.37s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py::test_m2_judges_every_plugin_before_its_first_write
============================== 1 passed in 1.39s ===============================
```

```
============================== 1 passed in 1.23s ===============================
```

```
============================== 1 passed in 1.39s ===============================
```

## Reasons

- **tests_item**: M2 judges every plugin before its first write: the one that differs stops it and the one before it is not written.
- **real_path**: the migration copy's own plugins and design-tools steps (`scripts/workspaces/migrate_copy.py`, in M3's delta pass and as M2's) through the store's real wiring on moto (KMS, SSM, Secrets Manager, DynamoDB).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
