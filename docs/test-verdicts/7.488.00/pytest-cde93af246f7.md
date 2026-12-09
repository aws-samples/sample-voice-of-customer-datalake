---
item: 7.488.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_radar_exa.py::test_the_key_goes_to_defaults_own_parameter_under_the_core_key
digest: 2832dd05a4fbdb54be1869dc6e4b6696e1fdf6739ac74b3625855b8a6a3c2ead
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
sha: 07e3d7e4e
tree: dac327d677bc536736b42a70f0c6da6edd83d7b7
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A workspace's own Radar Exa key (the owner's decision of 2026-12-08, option B, with A as the stopgap): each
workspace's admins store and remove its own key, only its scans use it, and the migration copies the deployment's key
into `default`'s. Before this release a workspace kept no key (its key routes answered 409) and its scans never used
Exa.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_radar_exa.py::test_the_key_goes_to_defaults_own_parameter_under_the_core_key
```

Every run below is this command, run from the root of a scratch tree checked out at 07e3d7e4e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

Default's key is put under SSM's AWS-managed key, not the core stack's customer-managed key. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3611,2 +3611,2 @@
-        save_default_exa_key=lambda ws, key: save_radar_exa_key(aws.client('ssm'), parameters, ws, key,
-                                                                key_id=core_key()),
+        save_default_exa_key=lambda ws, key: save_radar_exa_key(aws.client('ssm'), parameters, ws, key,
+                                                                key_id='alias/aws/ssm'),
```

## Red

```
________ test_the_key_goes_to_defaults_own_parameter_under_the_core_key ________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_radar_exa.py:98: in test_the_key_goes_to_defaults_own_parameter_under_the_core_key
    assert (described['KeyId'], described['Tier']) == (deployment.key_id, 'Standard')
E   AssertionError: assert ('alias/aws/ssm', 'Standard') == ('806a87d8-48...', 'Standard')
E     
E     At index 0 diff: 'alias/aws/ssm' != '806a87d8-48d4-49e3-8a0a-b35e832987bd'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_radar_exa.py::test_the_key_goes_to_defaults_own_parameter_under_the_core_key
============================== 1 failed in 1.53s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_radar_exa.py::test_the_key_goes_to_defaults_own_parameter_under_the_core_key
============================== 1 passed in 1.40s ===============================
```

```
============================== 1 passed in 1.26s ===============================
```

```
============================== 1 passed in 1.50s ===============================
```

## Reasons

- **tests_item**: Default's parameter holds {api_key}, a SecureString, under the core key, standard tier.
- **real_path**: the item's own production code (`scripts/workspaces/migrate_copy.py`), driven by `lambda/shared/test/test_migrate_copy_radar_exa.py` through its real path (the handler, the scan, the migration step or the store's wiring, on moto or its stand-ins).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
