---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_verify_members.py::test_a_member_missing_one_more_or_a_role_that_differs_refuses_by_count_never_by_sub
digest: 93225a0374180ab81354c26c2e4df2e0b3f917e24481d023eca2bfc3e9cf4db6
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_verify_members.py::test_a_member_missing_one_more_or_a_role_that_differs_refuses_by_count_never_by_sub
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The role check counts the members whose role matches instead of those whose role differs, so a role change goes unseen and matching members are counted as different. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_verify.py
+++ b/voc-datalake/scripts/workspaces/migration_verify.py
@@ -286,1 +286,1 @@
-              'role_differs': sum(1 for sub in both if expected[sub] != held[sub])}
+              'role_differs': sum(1 for sub in both if expected[sub] == held[sub])}  # voc-eval2 break
```

## Red

```
_ test_a_member_missing_one_more_or_a_role_that_differs_refuses_by_count_never_by_sub _
<scratch>/voc-datalake/lambda/shared/test/test_migration_verify_members.py:48: in test_a_member_missing_one_more_or_a_role_that_differs_refuses_by_count_never_by_sub
    assert answer == {'status': 'refused', 'reason': 'members_differ', 'missing': 1, 'extra': 0, 'role_differs': 0}
E   AssertionError: assert {'status': 'r...xtra': 0, ...} == {'status': 'r...xtra': 0, ...}
E     
E     Omitting 4 identical items, use -vv to show
E     Differing items:
E     {'role_differs': 1} != {'role_differs': 0}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_members.py::test_a_member_missing_one_more_or_a_role_that_differs_refuses_by_count_never_by_sub
============================== 1 failed in 0.73s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_members.py::test_a_member_missing_one_more_or_a_role_that_differs_refuses_by_count_never_by_sub
============================== 1 passed in 0.79s ===============================
```

```
============================== 1 passed in 0.80s ===============================
```

```
============================== 1 passed in 0.73s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the role check counts the members whose role matches instead of those whose role differs, so a role change goes unseen and matching members are counted as different.).
- **real_path**: it drives the product's own code (migration_verify.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: the test's own first `assert answer == {... 'role_differs': 0}` receives the matching members' count.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
