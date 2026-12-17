---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py::test_an_opt_out_during_the_hold_then_a_rollback_leaves_the_person_unsubscribed_on_the_deployments_row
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py::test_an_opt_out_during_the_hold_then_a_rollback_leaves_the_person_unsubscribed_on_the_deployments_row
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The write-back sets the deployment row's unsubscribed_at from its old updated_at instead of the opt-out's time, so the row does not get mark_unsubscribed's fields as default had them. In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_rollback.py b/voc-datalake/scripts/workspaces/migrate_rollback.py
--- a/voc-datalake/scripts/workspaces/migrate_rollback.py
+++ b/voc-datalake/scripts/workspaces/migrate_rollback.py
@@ -435,7 +435,7 @@
     row_key = {'pk': entry['pk'], 'sk': entry['sk']}
     return [
         {'Update': {'TableName': table, 'Key': row_key,
-                    'UpdateExpression': 'SET #s = :u, unsubscribed_at = if_not_exists(unsubscribed_at, :at), '
+                    'UpdateExpression': 'SET #s = :u, unsubscribed_at = if_not_exists(updated_at, :at), ' # voc-eval2 break
                                         'updated_at = :updated',
                     'ConditionExpression': 'attribute_exists(pk) AND #s <> :u',
                     'ExpressionAttributeNames': {'#s': 'status'},
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py F  [100%]
voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py:100: in test_an_opt_out_during_the_hold_then_a_rollback_leaves_the_person_unsubscribed_on_the_deployments_row
E   AssertionError: assert {'status': 'u...873848+00:00'} == {'status': 'u...873848+00:00'}
E     
E     Omitting 2 identical items, use -vv to show
E     Differing items:
E     {'unsubscribed_at': '2026-12-01T00:00:00+00:00'} != {'unsubscribed_at': '2026-12-17T12:00:00.873848+00:00'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py::test_an_opt_out_during_the_hold_then_a_rollback_leaves_the_person_unsubscribed_on_the_deployments_row
========================= 1 failed, 1 warning in 1.00s =========================
```

## Green

After `migrate_rollback.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py .  [100%]
========================= 1 passed, 1 warning in 1.02s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py .  [100%]
========================= 1 passed, 1 warning in 0.98s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py .  [100%]
========================= 1 passed, 1 warning in 0.94s =========================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the write-back sets the deployment row's unsubscribed_at from its old updated_at instead of the opt-out's time, so the row does not get mark_unsubscribed's fields as default had them.).
- **real_path**: it drives the product's own code (migrate_rollback.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert {name: person.get(name) for name in ('status', 'unsubscribed_at', 'updated_at')} == {
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.610.00's final carry (at a21d6448c, tree e11753dc), for its own evaluator, voc-eval2: train 7.610.00's final carry edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
