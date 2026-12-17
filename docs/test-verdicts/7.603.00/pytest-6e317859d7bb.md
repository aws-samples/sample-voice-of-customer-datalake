---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_verify_rows.py::test_outside_a_delta_pass_the_verify_refuses
digest: d41a37433630df7a402f51cf951b522ddddb768c0f711575af3ddb6166932531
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_verify_rows.py::test_outside_a_delta_pass_the_verify_refuses
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

Outside a delta pass (delta empty) verify_rows no longer refuses delta_only and judges default against M2's own pre-freeze records. (Refitted on the carried tree: The same `if not store.delta:` now also guards verify_objects_gone and verify_settings; anchored on verify_rows' docstring end; the pre-judge broke the same rule before the line moved.) In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_verify.py b/voc-datalake/scripts/workspaces/migration_verify.py
--- a/voc-datalake/scripts/workspaces/migration_verify.py
+++ b/voc-datalake/scripts/workspaces/migration_verify.py
@@ -204,7 +204,7 @@
     """The module docstring's read-back for default ``ws``, in the delta pass ``store.delta``, over ``steps`` (every
     copy step; a deployment's table it may leave out skipped, ``Store.has_table``), at ``at`` (an ISO time: an expired
     copy's yardstick): its answer."""
-    if not store.delta:
+    if store.delta is None:  # voc-eval2 break
         return {'status': REFUSED, 'reason': DELTA_ONLY}
     digest_key = store.migration_key(ws, False)
     if not digest_key:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_verify_rows.py F          [100%]
voc-datalake/lambda/shared/test/test_migration_verify_rows.py:160: in test_outside_a_delta_pass_the_verify_refuses
E   AssertionError: assert {'status': 'r... 'extra': 1}]} == {'status': 'r... 'delta_only'}
E     
E     Omitting 1 identical items, use -vv to show
E     Differing items:
E     {'reason': 'rows_differ'} != {'reason': 'delta_only'}
E     Left contains 1 more item:
E     {'differences': [{'extra': 1,
E                       'family': 'settings',...
E     
E     ...Full output truncated, use '-vv' to show
FAILED voc-datalake/lambda/shared/test/test_migration_verify_rows.py::test_outside_a_delta_pass_the_verify_refuses
========================= 1 failed, 1 warning in 0.80s =========================
```

## Green

After `migration_verify.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_verify_rows.py .          [100%]
========================= 1 passed, 1 warning in 0.74s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_verify_rows.py .          [100%]
========================= 1 passed, 1 warning in 0.77s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_verify_rows.py .          [100%]
========================= 1 passed, 1 warning in 0.74s =========================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (outside a delta pass (delta empty) verify_rows no longer refuses delta_only and judges default against M2's own pre-freeze records. (Refitted on the carried tree: The same `if not store.delta:` now also guards verify_objects_gone and verify_settings; anchored on verify_rows' docstring end; the pre-judge broke the same rule before the line moved.)).
- **real_path**: it drives the product's own code (migration_verify.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert answer == {'status': 'refused', 'reason': 'delta_only'} fails (a rows_differ or delta_not_done refusal instead)
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.610.00's final carry (at a21d6448c, tree e11753dc), for its own evaluator, voc-eval2: train 7.610.00's final carry edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
