---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_last_check.py::test_only_a_persons_row_of_the_participants_is_an_unsubscribe
digest: 721df3df98ddef53e57fcd6345f0f8f54a38f0d07ea8c8f1d4d9c025a9504732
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_last_check.py::test_only_a_persons_row_of_the_participants_is_an_unsubscribe
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

Any META row of the participants, a list's too, can be an unsubscribe. In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_last_check.py b/voc-datalake/scripts/workspaces/migration_last_check.py
--- a/voc-datalake/scripts/workspaces/migration_last_check.py
+++ b/voc-datalake/scripts/workspaces/migration_last_check.py
@@ -107,7 +107,7 @@
     nothing else changed (a field removed included: each of the three is set)."""
     if (table, family) != PARTICIPANTS or str(copied.get('sk', '')) != 'META':
         return None
-    if not str(copied.get('pk', '')).split('#', 2)[-1].startswith(PERSON_PREFIX):   # WS#{d}#PERSON#{id}
+    if False:  # voc-eval2 break
         return None
     if copied.get('status') != STATUS_UNSUBSCRIBED:
         return None
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_last_check.py F           [100%]
voc-datalake/lambda/shared/test/test_migration_last_check.py:292: in test_only_a_persons_row_of_the_participants_is_an_unsubscribe
E   AssertionError: assert None == 'last_check_differs'
E    +  where None = <built-in method get of dict object at 0xe7b21a5c3700>('reason')
E    +    where <built-in method get of dict object at 0xe7b21a5c3700> = {'status': 'ready', 'summary': {'tables_checked': 1}, 'carried': [{'kind': 'unsubscribe', 'table': 'voc-participants', 'key': {'pk': 'LIST#lst_1', 'sk': 'META'}, 'recopied': True}]}.get
E    +      where {'status': 'ready', 'summary': {'tables_checked': 1}, 'carried': [{'kind': 'unsubscribe', 'table': 'voc-participants', 'key': {'pk': 'LIST#lst_1', 'sk': 'META'}, 'recopied': True}]} = _rows(<module 'migration_last_check' from 'voc-datalake/scripts/workspaces/migration_last_check.py'>, namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xe7b21a832980>, m
FAILED voc-datalake/lambda/shared/test/test_migration_last_check.py::test_only_a_persons_row_of_the_participants_is_an_unsubscribe
========================= 1 failed, 1 warning in 0.94s =========================
```

## Green

After `migration_last_check.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_last_check.py .           [100%]
========================= 1 passed, 1 warning in 0.90s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_last_check.py .           [100%]
========================= 1 passed, 1 warning in 0.88s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_last_check.py .           [100%]
========================= 1 passed, 1 warning in 0.86s =========================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (any META row of the participants, a list's too, can be an unsubscribe.).
- **real_path**: it drives the product's own code (migration_last_check.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: the first assert _rows(check, world).get('reason') == 'last_check_differs' fails: the list's row is carried, ready
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.610.00's final carry (at a21d6448c, tree e11753dc), for its own evaluator, voc-eval2: train 7.610.00's final carry edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
