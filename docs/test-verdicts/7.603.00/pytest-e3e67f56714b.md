---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_rollback_rows.py::test_outside_a_delta_pass_the_rows_refuse
digest: f93f86e33cce7502605a6513aa4ef7386fd5315a59cdfb4b729f9fecda713c0c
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_rollback_rows.py::test_outside_a_delta_pass_the_rows_refuse
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The delta-pass guard is dropped, so the rows part runs outside a delta pass. In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_verify.py b/voc-datalake/scripts/workspaces/migration_verify.py
--- a/voc-datalake/scripts/workspaces/migration_verify.py
+++ b/voc-datalake/scripts/workspaces/migration_verify.py
@@ -169,7 +169,7 @@
     refusal (no delta pass: ``DELTA_ONLY``; no migration key: ``NO_MIGRATION_KEY``), else None with the migration's
     digest key and each family's copy rule as a dry run applies it (``m2.copy_transforms``). With a refusal the other
     two are empty, and its callers return the refusal at once."""
-    if not store.delta:
+    if False and not store.delta:  # voc-eval2 break
         return {'status': REFUSED, 'reason': DELTA_ONLY}, b'', {}
     digest_key = store.migration_key(ws, False)
     if not digest_key:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_rollback_rows.py F        [100%]
voc-datalake/lambda/shared/test/test_migration_rollback_rows.py:224: in test_outside_a_delta_pass_the_rows_refuse
E   AssertionError: assert {'status': 'r...compared': 1}} == {'status': 'r... 'delta_only'}
E     
E     Differing items:
E     {'status': 'ready'} != {'status': 'refused'}
E     Left contains 1 more item:
E     {'summary': {'tables_compared': 1}}
E     Right contains 1 more item:
E     {'reason': 'delta_only'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migration_rollback_rows.py::test_outside_a_delta_pass_the_rows_refuse
========================= 1 failed, 1 warning in 0.86s =========================
```

## Green

After `migration_verify.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_rollback_rows.py .        [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_rollback_rows.py .        [100%]
========================= 1 passed, 1 warning in 0.81s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_rollback_rows.py .        [100%]
========================= 1 passed, 1 warning in 0.79s =========================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the delta-pass guard is dropped, so the rows part runs outside a delta pass.).
- **real_path**: it drives the product's own code (migration_rollback_compare.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert rollback.rollback_rows(store, world.ws, lambda: True, at=AT, steps=STEPS) == {'status': 'refused', 'reason': 'delta_only'}
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Refitted** by voc-eval2/1 at a6d0f373d: the Break above is the earlier one's rule on train 62's landing fixes (the delta pass's opening, with its delta check, moved to migration_verify.py `delta_rows_opening`); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.610.00's final carry (at a21d6448c, tree e11753dc), for its own evaluator, voc-eval2: train 7.610.00's final carry edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
