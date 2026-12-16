---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_last_check.py::test_a_member_default_lost_with_no_such_audit_row_stops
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_last_check.py::test_a_member_default_lost_with_no_such_audit_row_stops
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A removal the migration itself recorded counts as a membership ended by someone else. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/workspace_members.py
+++ b/voc-datalake/lambda/shared/workspace_members.py
@@ -549,1 +549,1 @@
-            return row.get('kind') in MEMBERSHIP_ENDED and row.get('via') != VIA_MIGRATION
+            return row.get('kind') in MEMBERSHIP_ENDED  # voc-eval2 break
```

## Red

```
___________ test_a_member_default_lost_with_no_such_audit_row_stops ____________
<scratch>/voc-datalake/lambda/shared/test/test_migration_last_check.py:467: in test_a_member_default_lost_with_no_such_audit_row_stops
    assert _members(check, world, GROUPS).get('missing') == 1
E   AssertionError: assert None == 1
E    +  where None = <built-in method get of dict object at 0xe019b0853540>('missing')
E    +    where <built-in method get of dict object at 0xe019b0853540> = {'status': 'ready', 'summary': {'members_checked': 2}, 'members_removed_in_default': ['sub-eve']}.get
E    +      where {'status': 'ready', 'summary': {'members_checked': 2}, 'members_removed_in_default': ['sub-eve']} = _members(<module 'migration_last_check' from '<scratch>/voc-datalake/scripts/workspaces/migration_last_check.py'>, namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xe019b0915010>, meta=<function store_fo...97W9WCN1ZGSCE', participants=dynamodb.Table(name='voc-participants'), workspaces=dynamodb.Table(name='voc-workspaces')), [(Account(sub='sub-ada', email='ada@example.com', name='Ada', created=False, enabled=True), 'admin'), (Account(sub='su...True), 'editor'), (Account(sub='sub-eve', email='eve@example.com', name='Eve', created=False, enabled=True), 'editor')])
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_last_check.py::test_a_member_default_lost_with_no_such_audit_row_stops
============================== 1 failed in 0.88s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_last_check.py::test_a_member_default_lost_with_no_such_audit_row_stops
============================== 1 passed in 0.84s ===============================
```

```
============================== 1 passed in 0.83s ===============================
```

```
============================== 1 passed in 0.81s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (a removal the migration itself recorded counts as a membership ended by someone else.).
- **real_path**: it drives the product's own code (workspace_members.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: the second assert _members(check, world, GROUPS).get('missing') == 1 fails: ready, no missing
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
