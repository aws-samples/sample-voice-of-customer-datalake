---
item: 7.487.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py::test_settings_gone_from_the_deployment_that_another_writer_holds_in_default_stop_as_differs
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py::test_settings_gone_from_the_deployment_that_another_writer_holds_in_default_stop_as_differs
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 32 tree (07e3d7e4e with its staged landing fix, tree ef03e1280), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

Settings gone from the deployment always stop as gone, whoever wrote default's copy. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -901,1 +901,1 @@
-                raise _SettingsGone(plugin) if ours else copier.FamilyDiffers(plugin)
+                raise _SettingsGone(plugin)
```

## Red

```
_ test_settings_gone_from_the_deployment_that_another_writer_holds_in_default_stop_as_differs _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py:378: in test_settings_gone_from_the_deployment_that_another_writer_holds_in_default_stop_as_differs
    assert (report.get('reason'), report.get('family')) == ('plugin_differs', 'github_issues')
E   AssertionError: assert ('plugin_sett...ithub_issues') == ('plugin_diff...ithub_issues')
E     
E     At index 0 diff: 'plugin_settings_gone' != 'plugin_differs'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py::test_settings_gone_from_the_deployment_that_another_writer_holds_in_default_stop_as_differs
============================== 1 failed in 2.68s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py::test_settings_gone_from_the_deployment_that_another_writer_holds_in_default_stop_as_differs
============================== 1 passed in 2.08s ===============================
```

```
============================== 1 passed in 1.92s ===============================
```

```
============================== 1 passed in 1.38s ===============================
```

## Reasons

- **tests_item**: settings gone from the deployment that another writer holds in default stop as `plugin_differs`.
- **real_path**: the migration copy's own plugins and design-tools steps (`scripts/workspaces/migrate_copy.py`, in M3's delta pass and as M2's) through the store's real wiring on moto (KMS, SSM, Secrets Manager, DynamoDB).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
