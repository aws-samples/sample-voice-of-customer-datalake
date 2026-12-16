---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_verify_steps.py::test_the_claims_walk_renews_the_hold_and_a_lost_one_stops
digest: 80e0aa6f2ff879e24555f1c323b68fa36e0704a3100607162af953b9c3890ec6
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_verify_steps.py::test_the_claims_walk_renews_the_hold_and_a_lost_one_stops
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The claims walk no longer renews the hold, so a lost hold does not stop it. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_verify.py
+++ b/voc-datalake/scripts/workspaces/migration_verify.py
@@ -236,3 +236,3 @@
-        if not renew():
-            raise LockLost
-        items, cursor = store.scan_page(PROJECTS_TABLE, cursor)
+        if False:  # voc-eval2 break
+            raise LockLost
+        items, cursor = store.scan_page(PROJECTS_TABLE, cursor)
```

## Red

```
__________ test_the_claims_walk_renews_the_hold_and_a_lost_one_stops ___________
<scratch>/voc-datalake/lambda/shared/test/test_migration_verify_steps.py:91: in test_the_claims_walk_renews_the_hold_and_a_lost_one_stops
    assert verify.verify_projects(store, deployment.ws, lambda: False) == {'status': 'refused', 'reason': 'lock_lost'}
E   AssertionError: assert {'status': 'r...verified': 1}} == {'status': 'r...: 'lock_lost'}
E     
E     Differing items:
E     {'status': 'ready'} != {'status': 'refused'}
E     Left contains 1 more item:
E     {'summary': {'projects_verified': 1}}
E     Right contains 1 more item:
E     {'reason': 'lock_lost'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_steps.py::test_the_claims_walk_renews_the_hold_and_a_lost_one_stops
============================== 1 failed in 1.21s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_steps.py::test_the_claims_walk_renews_the_hold_and_a_lost_one_stops
============================== 1 passed in 1.15s ===============================
```

```
============================== 1 passed in 1.17s ===============================
```

```
============================== 1 passed in 1.13s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the claims walk no longer renews the hold, so a lost hold does not stop it.).
- **real_path**: it drives the product's own code (migration_verify.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: the test's own `assert ... == {'status': 'refused', 'reason': 'lock_lost'}` receives a ready answer.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
