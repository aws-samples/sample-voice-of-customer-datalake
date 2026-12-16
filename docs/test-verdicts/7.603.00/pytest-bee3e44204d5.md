---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_last_check.py::test_a_member_default_lost_with_its_audit_row_is_kept_so_and_named_nothing_written[member_removed]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migration_last_check.py::test_a_member_default_lost_with_its_audit_row_is_kept_so_and_named_nothing_written[member_removed]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

An admin's removal no longer counts as a membership ended. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/workspace_members.py
+++ b/voc-datalake/lambda/shared/workspace_members.py
@@ -540,1 +540,1 @@
-MEMBERSHIP_ENDED: Final = frozenset({MEMBER_REMOVED, MEMBER_LEFT})
+MEMBERSHIP_ENDED: Final = frozenset({MEMBER_LEFT})  # voc-eval2 break
```

## Red

```
_ test_a_member_default_lost_with_its_audit_row_is_kept_so_and_named_nothing_written[member_removed] _
<scratch>/voc-datalake/lambda/shared/test/test_migration_last_check.py:465: in test_a_member_default_lost_with_its_audit_row_is_kept_so_and_named_nothing_written
    assert (answer.get('status'), answer.get('members_removed_in_default')) == ('ready', ['sub-eve'])
E   AssertionError: assert ('refused', None) == ('ready', ['sub-eve'])
E     
E     At index 0 diff: 'refused' != 'ready'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_last_check.py::test_a_member_default_lost_with_its_audit_row_is_kept_so_and_named_nothing_written[member_removed]
============================== 1 failed in 1.01s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_last_check.py::test_a_member_default_lost_with_its_audit_row_is_kept_so_and_named_nothing_written[member_removed]
============================== 1 passed in 0.93s ===============================
```

```
============================== 1 passed in 0.94s ===============================
```

```
============================== 1 passed in 1.15s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (an admin's removal no longer counts as a membership ended.).
- **real_path**: it drives the product's own code (workspace_members.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert (answer.get('status'), answer.get('members_removed_in_default')) == ('ready', ['sub-eve']) fails: refused, missing 1
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
