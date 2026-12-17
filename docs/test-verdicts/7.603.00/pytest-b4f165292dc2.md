---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_verify_members.py::test_defaults_members_are_the_groups_members_with_their_roles
digest: 795499f14cba891c1b6ad45041a2ee5c883530212b3c60595ccaba7ddda977d7
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: a21d6448c
tree: e11753dcf04c1787d0ce212e5520c8bbcd665b41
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

The ready answer's per-role counts leave out default's admins, so the summary no longer says how many members of each role were verified. In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_verify.py b/voc-datalake/scripts/workspaces/migration_verify.py
--- a/voc-datalake/scripts/workspaces/migration_verify.py
+++ b/voc-datalake/scripts/workspaces/migration_verify.py
@@ -286,7 +286,7 @@
               'role_differs': sum(1 for sub in both if expected[sub] != held[sub])}
     if any(counts.values()):
         return {'status': REFUSED, 'reason': MEMBERS_DIFFER, **counts}
-    by_role = Counter(str(role) for role in expected.values())
+    by_role = Counter(str(role) for role in held.values() if role != 'admin')  # voc-eval2 break
     return {'status': READY, 'summary': {'members_verified': len(expected), **{f'members_{role}': count
                                                                              for role, count in sorted(by_role.items())},
                                          'accounts_in_neither_group': store.neither_group()}}   # a note, never a stop
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_verify_members.py F       [100%]
voc-datalake/lambda/shared/test/test_migration_verify_members.py:41: in test_defaults_members_are_the_groups_members_with_their_roles
E   AssertionError: assert {'status': 'r...er_group': 0}} == {'status': 'r...er_group': 0}}
E     
E     Omitting 1 identical items, use -vv to show
E     Differing items:
E     {'summary': {'members_verified': 2, 'members_editor': 1, 'accounts_in_neither_group': 0}} != {'summary': {'members_verified': 2, 'members_admin': 1, 'members_editor': 1, 'accounts_in_neither_group': 0}}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migration_verify_members.py::test_defaults_members_are_the_groups_members_with_their_roles
========================= 1 failed, 1 warning in 0.76s =========================
```

## Green

After `migration_verify.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_verify_members.py .       [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_verify_members.py .       [100%]
========================= 1 passed, 1 warning in 0.72s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_verify_members.py .       [100%]
========================= 1 passed, 1 warning in 0.73s =========================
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
- **Judged again** by voc-eval/248 on voc-lead's train 7.610.00's final carry (at a21d6448c, tree e11753dc), for its own evaluator, voc-eval2: train 7.610.00's final carry edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
