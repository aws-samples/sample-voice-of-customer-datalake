---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_last_check.py::test_the_audit_read_pages_newest_first_and_the_newest_row_naming_the_member_decides[on-a-later-page]
digest: 6603b66fd97180488eca43425dc5d2b254c2bbb24ca2a8a44a1b1b46b692269c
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migration_last_check.py::test_the_audit_read_pages_newest_first_and_the_newest_row_naming_the_member_decides[on-a-later-page]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The audit read stops after its first page. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/workspace_members.py
+++ b/voc-datalake/lambda/shared/workspace_members.py
@@ -550,1 +550,1 @@
-        if 'LastEvaluatedKey' not in page:
+        if True:  # voc-eval2 break
```

## Red

```
_ test_the_audit_read_pages_newest_first_and_the_newest_row_naming_the_member_decides[on-a-later-page] _
<scratch>/voc-datalake/lambda/shared/test/test_migration_last_check.py:509: in test_the_audit_read_pages_newest_first_and_the_newest_row_naming_the_member_decides
    assert membership_ended_by_audit(table, 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'sub-eve',
E   AssertionError: assert False is True
E    +  where False = <function membership_ended_by_audit at 0xe79ac5adc670>(<shared.test.test_migration_last_check._AuditPages object at 0xe79ac50e9a90>, 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'sub-eve', <function test_the_audit_read_pages_newest_first_and_the_newest_row_naming_the_member_decides.<locals>.<lambda> at 0xe79ac4f79bc0>)
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_last_check.py::test_the_audit_read_pages_newest_first_and_the_newest_row_naming_the_member_decides[on-a-later-page]
============================== 1 failed in 0.36s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_last_check.py::test_the_audit_read_pages_newest_first_and_the_newest_row_naming_the_member_decides[on-a-later-page]
============================== 1 passed in 0.33s ===============================
```

```
============================== 1 passed in 0.32s ===============================
```

```
============================== 1 passed in 0.32s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the audit read stops after its first page.).
- **real_path**: it drives the product's own code (workspace_members.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert membership_ended_by_audit(table, ..., 'sub-eve') is ended fails: False, the later page never read
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
