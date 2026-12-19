---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_counters.py::test_the_aggregator_is_the_one_function_of_its_construct
digest: e552a303c7fcaa78fe97fcb3ddd0b53b4d530e049c28eb618f7434a26dfa8aa3
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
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

The lookup takes the first of two matching functions instead of refusing an ambiguous match, so the aggregator need no longer be the one function of its construct. In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_hold_alarm.py b/voc-datalake/scripts/workspaces/migrate_hold_alarm.py
--- a/voc-datalake/scripts/workspaces/migrate_hold_alarm.py
+++ b/voc-datalake/scripts/workspaces/migrate_hold_alarm.py
@@ -163,7 +163,7 @@
     found = [str(resource.get('PhysicalResourceId') or '') for resource in resources
              if resource.get('ResourceType') == kind and str(resource.get('LogicalResourceId', '')).startswith(
                  logical_prefix)]
-    return found[0] if len(found) == 1 and found[0] else None
+    return found[0] if len(found) >= 1 and found[0] else None  # voc-eval2 break
 
 
 def alarm_for(aws: Any, resources: Sequence[dict[str, Any]]) -> HoldAlarm | None:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_counters.py F             [100%]
voc-datalake/lambda/shared/test/test_migration_counters.py:208: in test_the_aggregator_is_the_one_function_of_its_construct
E   AssertionError: assert 'b-voc-aggregator' is None
E    +  where 'b-voc-aggregator' = <function aggregator_name at 0xf4c9836d17a0>([{'ResourceType': 'AWS::Lambda::Function', 'LogicalResourceId': 'AggregationProcessorA1B2', 'PhysicalResourceId': 'b-v...ourceType': 'AWS::Lambda::Function', 'LogicalResourceId': 'AggregationProcessorC3', 'PhysicalResourceId': 'b-voc-two'}])
E    +    where <function aggregator_name at 0xf4c9836d17a0> = <module 'migration_counters' from 'voc-datalake/scripts/workspaces/migration_counters.py'>.aggregator_name
FAILED voc-datalake/lambda/shared/test/test_migration_counters.py::test_the_aggregator_is_the_one_function_of_its_construct
========================= 1 failed, 1 warning in 0.36s =========================
```

## Green

After `migrate_hold_alarm.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_counters.py .             [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_counters.py .             [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_counters.py .             [100%]
========================= 1 passed, 1 warning in 0.32s =========================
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
- **Judged again** by voc-eval/248 on voc-lead's train 7.610.00's carry (at 46489e50f, tree 2f0adac5), for its own evaluator, voc-eval2: train 7.610.00's carry edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
