---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_members_settle.py::test_a_member_changed_under_the_hold_stops_and_the_verify_refuses_what_still_differs
digest: 3b9b5f8e5a548a234f95adf5bc7b97d68acf6fe1a4883fa30ff9de0879ef60ba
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_members_settle.py::test_a_member_changed_under_the_hold_stops_and_the_verify_refuses_what_still_differs
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The verify no longer refuses members that still differ after a stopped settle, so default could open with them. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_verify.py
+++ b/voc-datalake/scripts/workspaces/migration_verify.py
@@ -287,2 +287,2 @@
-    if any(counts.values()):
-        return {'status': REFUSED, 'reason': MEMBERS_DIFFER, **counts}
+    if False:  # voc-eval2 break
+        return {'status': REFUSED, 'reason': MEMBERS_DIFFER, **counts}
```

## Red

```
_ test_a_member_changed_under_the_hold_stops_and_the_verify_refuses_what_still_differs _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_members_settle.py:257: in test_a_member_changed_under_the_hold_stops_and_the_verify_refuses_what_still_differs
    assert verify.verify_members(store, world.ws, lambda: True) == {
E   AssertionError: assert {'status': 'r...er_group': 0}} == {'status': 'r...xtra': 1, ...}
E     
E     Differing items:
E     {'status': 'ready'} != {'status': 'refused'}
E     Left contains 1 more item:
E     {'summary': {'accounts_in_neither_group': 0,
E                  'members_admin': 1,
E                  'members_editor': 1,...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_members_settle.py::test_a_member_changed_under_the_hold_stops_and_the_verify_refuses_what_still_differs
============================== 1 failed in 0.80s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_members_settle.py::test_a_member_changed_under_the_hold_stops_and_the_verify_refuses_what_still_differs
============================== 1 passed in 0.77s ===============================
```

```
============================== 1 passed in 0.78s ===============================
```

```
============================== 1 passed in 0.75s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the verify no longer refuses members that still differ after a stopped settle, so default could open with them.).
- **real_path**: it drives the product's own code (migration_verify.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: the test's verify half, the members_differ assert.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
