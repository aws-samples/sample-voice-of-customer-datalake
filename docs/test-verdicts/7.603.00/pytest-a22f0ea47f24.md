---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_counters.py::test_the_aggregator_is_the_one_function_of_its_construct
digest: 14f26bb93684be6e36affc2b6474723610dbc30d7ff3b895477231cb6125d964
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: a6d0f373d
tree: a760b4aa18a9285824a69b6e20a335b9908f3938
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_counters.py::test_the_aggregator_is_the_one_function_of_its_construct
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The lookup takes the first of two matching functions instead of refusing an ambiguous match, so the aggregator need no longer be the one function of its construct. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_hold_alarm.py
+++ b/voc-datalake/scripts/workspaces/migrate_hold_alarm.py
@@ -166,1 +166,1 @@
-    return found[0] if len(found) == 1 and found[0] else None
+    return found[0] if len(found) >= 1 and found[0] else None  # voc-eval2 break
```

## Red

```
___________ test_the_aggregator_is_the_one_function_of_its_construct ___________
<scratch>/voc-datalake/lambda/shared/test/test_migration_counters.py:208: in test_the_aggregator_is_the_one_function_of_its_construct
    assert counters.aggregator_name([*one, _function('AggregationProcessorC3', 'b-voc-two')]) is None
E   AssertionError: assert 'b-voc-aggregator' is None
E    +  where 'b-voc-aggregator' = <function aggregator_name at 0xf5960eba26c0>([{'ResourceType': 'AWS::Lambda::Function', 'LogicalResourceId': 'AggregationProcessorA1B2', 'PhysicalResourceId': 'b-v...ourceType': 'AWS::Lambda::Function', 'LogicalResourceId': 'AggregationProcessorC3', 'PhysicalResourceId': 'b-voc-two'}])
E    +    where <function aggregator_name at 0xf5960eba26c0> = <module 'migration_counters' from '<scratch>/voc-datalake/scripts/workspaces/migration_counters.py'>.aggregator_name
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_counters.py::test_the_aggregator_is_the_one_function_of_its_construct
============================== 1 failed in 0.36s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_counters.py::test_the_aggregator_is_the_one_function_of_its_construct
============================== 1 passed in 0.31s ===============================
```

```
============================== 1 passed in 0.33s ===============================
```

```
============================== 1 passed in 0.38s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the lookup takes the first of two matching functions instead of refusing an ambiguous match, so the aggregator need no longer be the one function of its construct.).
- **real_path**: it drives the product's own code (migrate_hold_alarm.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert counters.aggregator_name([*one, ...C3]) is None fails with 'b-voc-aggregator'
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
