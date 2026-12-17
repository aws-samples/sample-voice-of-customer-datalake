---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py::test_a_person_gone_from_the_deployment_is_counted_with_the_already_unsubscribed
digest: cac4b33ac33e2fc797def94eec7698d259ae5a981cec934d5c7f8ecbd2a649d4
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: a21d6448c
tree: e11753dcf04c1787d0ce212e5520c8bbcd665b41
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py::test_a_person_gone_from_the_deployment_is_counted_with_the_already_unsubscribed
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The write-back no longer requires the deployment's row to exist, so a person gone from the deployment is made again and counted as written back. In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_rollback.py b/voc-datalake/scripts/workspaces/migrate_rollback.py
--- a/voc-datalake/scripts/workspaces/migrate_rollback.py
+++ b/voc-datalake/scripts/workspaces/migrate_rollback.py
@@ -437,7 +437,7 @@
         {'Update': {'TableName': table, 'Key': row_key,
                     'UpdateExpression': 'SET #s = :u, unsubscribed_at = if_not_exists(unsubscribed_at, :at), '
                                         'updated_at = :updated',
-                    'ConditionExpression': 'attribute_exists(pk) AND #s <> :u',
+                    'ConditionExpression': '#s <> :u', # voc-eval2 break
                     'ExpressionAttributeNames': {'#s': 'status'},
                     'ExpressionAttributeValues': {':u': STATUS_UNSUBSCRIBED, ':at': entry['unsubscribed_at'],
                                                   ':updated': entry['updated_at']}}},
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py F  [100%]
voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py:228: in test_a_person_gone_from_the_deployment_is_counted_with_the_already_unsubscribed
E   AssertionError: assert {'unsubscribe...s_already': 0} == {'unsubscribe...s_already': 1}
E     
E     Differing items:
E     {'unsubscribes_written_back': 1} != {'unsubscribes_written_back': 0}
E     {'unsubscribes_already': 0} != {'unsubscribes_already': 1}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py::test_a_person_gone_from_the_deployment_is_counted_with_the_already_unsubscribed
========================= 1 failed, 1 warning in 0.86s =========================
```

## Green

After `migrate_rollback.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py .  [100%]
========================= 1 passed, 1 warning in 0.83s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py .  [100%]
========================= 1 passed, 1 warning in 0.85s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py .  [100%]
========================= 1 passed, 1 warning in 0.83s =========================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the write-back no longer requires the deployment's row to exist, so a person gone from the deployment is made again and counted as written back.).
- **real_path**: it drives the product's own code (migrate_rollback.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert counts == {'unsubscribes_written_back': 0, 'unsubscribes_already': 1}
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.610.00's final carry (at a21d6448c, tree e11753dc), for its own evaluator, voc-eval2: train 7.610.00's final carry edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
