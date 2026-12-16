---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_last_check.py::test_a_member_default_holds_whom_no_group_lists_stops_writing_nothing
digest: be7054ecdf5bee6274bf87616644f01c026b755b567f3d5eed6da94e2e92b367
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_last_check.py::test_a_member_default_holds_whom_no_group_lists_stops_writing_nothing
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

not_listed counts the members the groups do list instead of those they do not. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_last_check.py
+++ b/voc-datalake/scripts/workspaces/migration_last_check.py
@@ -395,1 +395,1 @@
-    off = {'not_listed': sum(1 for sub in held if sub not in expected), 'missing': len(lost) - len(ended),
+    off = {'not_listed': sum(1 for sub in held if sub in expected), 'missing': len(lost) - len(ended),  # voc-eval2 break
```

## Red

```
____ test_a_member_default_holds_whom_no_group_lists_stops_writing_nothing _____
<scratch>/voc-datalake/lambda/shared/test/test_migration_last_check.py:490: in test_a_member_default_holds_whom_no_group_lists_stops_writing_nothing
    assert answer == {'status': 'refused', 'reason': 'last_check_members_differ', 'not_listed': 1, 'missing': 0,
E   AssertionError: assert {'status': 'r...sing': 0, ...} == {'status': 'r...sing': 0, ...}
E     
E     Omitting 4 identical items, use -vv to show
E     Differing items:
E     {'not_listed': 2} != {'not_listed': 1}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_last_check.py::test_a_member_default_holds_whom_no_group_lists_stops_writing_nothing
============================== 1 failed in 0.94s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_last_check.py::test_a_member_default_holds_whom_no_group_lists_stops_writing_nothing
============================== 1 passed in 0.98s ===============================
```

```
============================== 1 passed in 0.91s ===============================
```

```
============================== 1 passed in 0.92s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (not_listed counts the members the groups do list instead of those they do not.).
- **real_path**: it drives the product's own code (migration_last_check.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert answer == {'status': 'refused', ..., 'not_listed': 1, ...} fails: not_listed is 2
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
