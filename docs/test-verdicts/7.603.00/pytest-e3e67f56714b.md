---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_rollback_rows.py::test_outside_a_delta_pass_the_rows_refuse
digest: 3127018da027ecc75505615e16789f488f8d40660be771a9b60c454fa7ee7fb9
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_rollback_rows.py::test_outside_a_delta_pass_the_rows_refuse
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The delta-pass guard is dropped, so the rows part runs outside a delta pass. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_verify.py
+++ b/voc-datalake/scripts/workspaces/migration_verify.py
@@ -172,2 +172,2 @@
-    if not store.delta:
-        return {'status': REFUSED, 'reason': DELTA_ONLY}, b'', {}
+    if False and not store.delta:  # voc-eval2 break
+        return {'status': REFUSED, 'reason': DELTA_ONLY}, b'', {}
```

## Red

```
__________________ test_outside_a_delta_pass_the_rows_refuse ___________________
<scratch>/voc-datalake/lambda/shared/test/test_migration_rollback_rows.py:224: in test_outside_a_delta_pass_the_rows_refuse
    assert rollback.rollback_rows(store, world.ws, lambda: True, at=AT, steps=STEPS) == {
E   AssertionError: assert {'status': 'r...compared': 1}} == {'status': 'r... 'delta_only'}
E     
E     Differing items:
E     {'status': 'ready'} != {'status': 'refused'}
E     Left contains 1 more item:
E     {'summary': {'tables_compared': 1}}
E     Right contains 1 more item:
E     {'reason': 'delta_only'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_rollback_rows.py::test_outside_a_delta_pass_the_rows_refuse
============================== 1 failed in 0.81s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_rollback_rows.py::test_outside_a_delta_pass_the_rows_refuse
============================== 1 passed in 0.74s ===============================
```

```
============================== 1 passed in 0.74s ===============================
```

```
============================== 1 passed in 0.80s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the delta-pass guard is dropped, so the rows part runs outside a delta pass.).
- **real_path**: it drives the product's own code (migration_rollback_compare.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert rollback.rollback_rows(store, world.ws, lambda: True, at=AT, steps=STEPS) == {'status': 'refused', 'reason': 'delta_only'}
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Refitted** by voc-eval2/1 at a6d0f373d: the Break above is the earlier one's rule on train 62's landing fixes (the delta pass's opening, with its delta check, moved to migration_verify.py `delta_rows_opening`); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
