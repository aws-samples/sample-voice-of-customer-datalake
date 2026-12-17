---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_last_check.py::test_an_edit_of_the_same_row_stops_and_writes_nothing[another-status]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migration_last_check.py::test_an_edit_of_the_same_row_stops_and_writes_nothing[another-status]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

Every change over the recorded copy is carried as if it were an unsubscribe. In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_last_check.py b/voc-datalake/scripts/workspaces/migration_last_check.py
--- a/voc-datalake/scripts/workspaces/migration_last_check.py
+++ b/voc-datalake/scripts/workspaces/migration_last_check.py
@@ -229,7 +229,7 @@
         else:
             self.differences[(self.table, family, 'changed')] += 1   # default's copy is no copy the delta recorded
             return
-        if removal_kind(self.table, family, there, copied) is None:
+        if removal_kind(self.table, family, there, copied) is None and False:  # voc-eval2 break
             self.differences[(self.table, family, 'changed')] += 1
             return
         self.carries.append({**self._named(family, key, earlier=False), 'copied': copied, 'there': there,
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_last_check.py F           [100%]
voc-datalake/lambda/shared/test/test_migration_last_check.py:239: in test_an_edit_of_the_same_row_stops_and_writes_nothing
E   AssertionError: assert {'status': 'r...pied': True}]} == {'status': 'r...ew': 0, ...}]}
E     
E     Differing items:
E     {'status': 'ready'} != {'status': 'refused'}
E     Left contains 2 more items:
E     {'carried': [{'key': {'pk': 'PERSON#per_1', 'sk': 'META'},
E                   'kind': 'unsubscribe',
E                   'recopied': True,...
E     
E     ...Full output truncated, use '-vv' to show
FAILED voc-datalake/lambda/shared/test/test_migration_last_check.py::test_an_edit_of_the_same_row_stops_and_writes_nothing[another-status]
========================= 1 failed, 1 warning in 0.88s =========================
```

## Green

After `migration_last_check.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_last_check.py .           [100%]
========================= 1 passed, 1 warning in 0.96s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_last_check.py .           [100%]
========================= 1 passed, 1 warning in 0.91s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_last_check.py .           [100%]
========================= 1 passed, 1 warning in 0.84s =========================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (every change over the recorded copy is carried as if it were an unsubscribe.).
- **real_path**: it drives the product's own code (migration_last_check.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert answer == {'status': 'refused', 'reason': 'last_check_differs', ...} fails: ready, carried
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.610.00's final carry (at a21d6448c, tree e11753dc), for its own evaluator, voc-eval2: train 7.610.00's final carry edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
