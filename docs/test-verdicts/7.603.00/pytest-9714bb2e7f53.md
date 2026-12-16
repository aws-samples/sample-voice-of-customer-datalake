---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_wiring.py::test_the_plugins_are_every_ready_plugins_runs_for_default_m3s_deltas_included
digest: 195362a0a652ba416ec17c435ae1cdaee7476140855f25a0f5efec5e126cdc59
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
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

M3's code (train 62, the owner's yes of 12-14 20:25; voc-lead's 20:26): the pieces run --apply --hold and resume --apply need before their refusal is lifted.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_wiring.py::test_the_plugins_are_every_ready_plugins_runs_for_default_m3s_deltas_included
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

Each ready plugins record contributes only its first plugin, so the union no longer includes the M3 delta's plugin_b and reads ['plugin_a']. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_wiring.py
+++ b/voc-datalake/scripts/workspaces/migration_wiring.py
@@ -85,1 +85,1 @@
-                found.update(listed)
+                found.update(listed[:1])  # voc-eval2 break
```

## Red

```
_ test_the_plugins_are_every_ready_plugins_runs_for_default_m3s_deltas_included _
<scratch>/voc-datalake/lambda/shared/test/test_migration_wiring.py:70: in test_the_plugins_are_every_ready_plugins_runs_for_default_m3s_deltas_included
    assert wiring.enabled_plugins(aggregates, DEFAULT) == ['plugin_a', 'plugin_b']
E   AssertionError: assert ['plugin_a'] == ['plugin_a', 'plugin_b']
E     
E     Right contains one more item: 'plugin_b'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_wiring.py::test_the_plugins_are_every_ready_plugins_runs_for_default_m3s_deltas_included
============================== 1 failed in 0.74s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_wiring.py::test_the_plugins_are_every_ready_plugins_runs_for_default_m3s_deltas_included
============================== 1 passed in 0.64s ===============================
```

```
============================== 1 passed in 0.66s ===============================
```

```
============================== 1 passed in 0.66s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (each ready plugins record contributes only its first plugin, so the union no longer includes the M3 delta's plugin_b and reads ['plugin_a'].).
- **real_path**: it drives the product's own code (migration_wiring.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert wiring.enabled_plugins(aggregates, DEFAULT) == ['plugin_a', 'plugin_b']  (in the test function itself)
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
