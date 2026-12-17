---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_verify_settings.py::test_a_default_with_no_migration_key_refuses
digest: 351afe1ebb62340fabe4dec96ef8af9d9b6a877ade38ec39bc4bbb591f24c467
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_verify_settings.py::test_a_default_with_no_migration_key_refuses
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The settings verify no longer refuses a default without a migration key and goes on to read the step records. In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_verify.py b/voc-datalake/scripts/workspaces/migration_verify.py
--- a/voc-datalake/scripts/workspaces/migration_verify.py
+++ b/voc-datalake/scripts/workspaces/migration_verify.py
@@ -406,7 +406,7 @@
     if not store.delta:
         return {'status': REFUSED, 'reason': DELTA_ONLY}
     digest_key = store.migration_key(ws, False)
-    if not digest_key:
+    if not digest_key and False:  # voc-eval2 break
         return {'status': REFUSED, 'reason': NO_MIGRATION_KEY}
     if not renew():
         return {'status': REFUSED, 'reason': LOCK_LOST}
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_verify_settings.py F      [100%]
voc-datalake/lambda/shared/test/test_migration_verify_settings.py:269: in test_a_default_with_no_migration_key_refuses
E   AssertionError: assert {'status': 'r...p': 'plugins'} == {'status': 'r...igration_key'}
E     
E     Omitting 1 identical items, use -vv to show
E     Differing items:
E     {'reason': 'delta_not_done'} != {'reason': 'no_migration_key'}
E     Left contains 1 more item:
E     {'step': 'plugins'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migration_verify_settings.py::test_a_default_with_no_migration_key_refuses
========================= 1 failed, 1 warning in 1.15s =========================
```

## Green

After `migration_verify.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_verify_settings.py .      [100%]
========================= 1 passed, 1 warning in 1.10s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_verify_settings.py .      [100%]
========================= 1 passed, 1 warning in 1.17s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_verify_settings.py .      [100%]
========================= 1 passed, 1 warning in 1.21s =========================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the settings verify no longer refuses a default without a migration key and goes on to read the step records.).
- **real_path**: it drives the product's own code (migration_verify.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert _verify(...) == {'status': 'refused', 'reason': 'no_migration_key'} fails with {'status': 'refused', 'reason': 'delta_not_done', 'step': 'plugins'}.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.610.00's final carry (at a21d6448c, tree e11753dc), for its own evaluator, voc-eval2: train 7.610.00's final carry edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
