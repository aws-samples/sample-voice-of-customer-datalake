---
item: 7.498.00
test: voc-datalake/lambda/jobs/retention/test/test_plan_approver_erasure.py::TestThePersonsPlans::test_each_loses_its_approver_and_listing_key_the_cap_row_left
digest: d55c5202b09d6f944fb74dacd8714b51967138702097e16660b238e7cb6a5407
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-i/author
sha: 740b2ee67
tree: 1b6b4f4fa64ff5445b17c40386d4edb929c7b4f9
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The D5 bug rows, part 2: an erasure by email takes the person off the last fields TENETS.md D5 named as not stripped that an address leads to: a copied persona's copier, plan mode's approver, and a d…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_plan_approver_erasure.py::TestThePersonsPlans::test_each_loses_its_approver_and_listing_key_the_cap_row_left
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 34's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 740b2ee67.

## Break

the plan's update removes approver_sub and approver_username but no longer gsi1pk (PLANS#{sub} listing key kept)

```diff
diff --git a/voc-datalake/lambda/jobs/retention/person_walks.py b/voc-datalake/lambda/jobs/retention/person_walks.py
--- a/voc-datalake/lambda/jobs/retention/person_walks.py
+++ b/voc-datalake/lambda/jobs/retention/person_walks.py
@@ -225,10 +225,7 @@
 
 def _approver_removed(view: Any, key: dict[str, str], sub: str) -> bool:
     """The plan's approver and listing key REMOVEd while ``approver_sub`` is ``sub``; False when it no longer is."""
-    return update_unless_condition_fails(
-        view, key=key, UpdateExpression='REMOVE #sub, #username, #listed', ConditionExpression='#sub = :sub',
-        ExpressionAttributeNames={'#sub': 'approver_sub', '#username': 'approver_username', '#listed': 'gsi1pk'},
-        ExpressionAttributeValues={':sub': sub})
+    return update_unless_condition_fails(view, key=key, UpdateExpression='REMOVE #sub, #username', ConditionExpression='#sub = :sub', ExpressionAttributeNames={'#sub': 'approver_sub', '#username': 'approver_username'}, ExpressionAttributeValues={':sub': sub})  # voc-eval break
 
 
 def _checked_plans_part(carried: object, subs: int) -> dict[str, Any]:
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_plan_approver_erasure.py F  [100%]
voc-datalake/lambda/jobs/retention/test/test_plan_approver_erasure.py:67: in test_each_loses_its_approver_and_listing_key_the_cap_row_left
E   assert [False, False, True] == [False, False, False]
E     
E     At index 2 diff: True != False
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_plan_approver_erasure.py::TestThePersonsPlans::test_each_loses_its_approver_and_listing_key_the_cap_row_left
========================= 1 failed, 1 warning in 1.10s =========================
```

## Green

After `person_walks.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_plan_approver_erasure.py .  [100%]
========================= 1 passed, 1 warning in 0.79s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_plan_approver_erasure.py .  [100%]
========================= 1 passed, 1 warning in 0.77s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_plan_approver_erasure.py .  [100%]
========================= 1 passed, 1 warning in 0.76s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Each loses its approver and listing key the cap row left.
- **Real path.** The real retention worker's erasure by email (lambda/jobs/retention/person_walks.py, person_fields.py, engineering_actors.py) against moto through its own job rows; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the plan's update removes approver_sub and approver_username but no longer gsi1pk (PLANS#{sub} listing key kept)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 34 as 7.498.00 (at 740b2ee67, tree 1b6b4f4f), the first record of this test. The Break, Red and Green above are this run's.
