---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_verify_members.py::test_defaults_members_are_the_groups_members_with_their_roles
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_verify_members.py::test_defaults_members_are_the_groups_members_with_their_roles
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The ready answer's per-role counts leave out default's admins, so the summary no longer says how many members of each role were verified. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_verify.py
+++ b/voc-datalake/scripts/workspaces/migration_verify.py
@@ -289,1 +289,1 @@
-    by_role = Counter(str(role) for role in expected.values())
+    by_role = Counter(str(role) for role in held.values() if role != 'admin')  # voc-eval2 break
```

## Red

```
________ test_defaults_members_are_the_groups_members_with_their_roles _________
<scratch>/voc-datalake/lambda/shared/test/test_migration_verify_members.py:41: in test_defaults_members_are_the_groups_members_with_their_roles
    assert _verify(verify, deployment) == {'status': 'ready', 'summary': {
E   AssertionError: assert {'status': 'r...er_group': 0}} == {'status': 'r...er_group': 0}}
E     
E     Omitting 1 identical items, use -vv to show
E     Differing items:
E     {'summary': {'members_verified': 2, 'members_editor': 1, 'accounts_in_neither_group': 0}} != {'summary': {'members_verified': 2, 'members_admin': 1, 'members_editor': 1, 'accounts_in_neither_group': 0}}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_members.py::test_defaults_members_are_the_groups_members_with_their_roles
============================== 1 failed in 0.77s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_members.py::test_defaults_members_are_the_groups_members_with_their_roles
============================== 1 passed in 0.77s ===============================
```

```
============================== 1 passed in 0.71s ===============================
```

```
============================== 1 passed in 0.70s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the ready answer's per-role counts leave out default's admins, so the summary no longer says how many members of each role were verified.).
- **real_path**: it drives the product's own code (migration_verify.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: the test's own `assert _verify(...) == {'status': 'ready', 'summary': {...}}` receives a summary missing the admins' count.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
