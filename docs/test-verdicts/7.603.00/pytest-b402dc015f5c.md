---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_m3_reread.py::test_any_other_difference_stops_writing_nothing_an_unsubscribe_beside_it_not_carried
digest: 3085916c69e4185c3084a96cd24ed969131ee8e871cd3c6a8b9490f02abde4be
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_m3_reread.py::test_any_other_difference_stops_writing_nothing_an_unsubscribe_beside_it_not_carried
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The unsubscribes are carried before the differences are judged, so the stop still comes but the unsubscribe beside the rename has already been written. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_last_check.py
+++ b/voc-datalake/scripts/workspaces/migration_last_check.py
@@ -352,6 +352,6 @@
-        if differences:   # judged whole before any carry: a stop writes nothing
-            return {'status': verify.REFUSED, 'reason': LAST_CHECK_DIFFERS, 'differences': _by_family(differences)}
-        for carry in carries:
-            if not carry['earlier'] and not _carried(store, ws, digest_key, carry, renew):
-                return {'status': verify.REFUSED, 'reason': LAST_CHECK_CARRY_FAILED, 'table': carry['table'],
-                        'family': carry['family']}
+        for carry in carries: # voc-eval2 break
+            if not carry['earlier'] and not _carried(store, ws, digest_key, carry, renew): # voc-eval2 break
+                return {'status': verify.REFUSED, 'reason': LAST_CHECK_CARRY_FAILED, 'table': carry['table'], # voc-eval2 break
+                        'family': carry['family']} # voc-eval2 break
+        if differences: # voc-eval2 break
+            return {'status': verify.REFUSED, 'reason': LAST_CHECK_DIFFERS, 'differences': _by_family(differences)} # voc-eval2 break
```

## Red

```
_ test_any_other_difference_stops_writing_nothing_an_unsubscribe_beside_it_not_carried _
<scratch>/voc-datalake/lambda/shared/test/test_migration_m3_reread.py:84: in test_any_other_difference_stops_writing_nothing_an_unsubscribe_beside_it_not_carried
    assert (rows_by_key(world.participants), rows_by_key(world.workspaces)) == before
E   AssertionError: assert ({('LIST#lst_...', ...}, ...}) == ({('LIST#lst_...', ...}, ...})
E     
E     At index 0 diff: {('LIST#lst_1', 'META'): {'pk': 'LIST#lst_1', 'sk': 'META', 'name': 'Renamed by hand', 'gsi1pk': 'LISTS', 'gsi1sk': 'beta testers'}, ('PERSON#per_1', 'META'): {'pk': 'PERSON#per_1', 'sk': 'META', 'email': 'pat@example.com', 'status': 'unsubscribed', 'gsi1pk': 'PEOPLE', 'gsi1sk': 'pat@example.com', 'updated_at': '2026-12-08T10:00:00+00:00', 'unsubscribed_at': '2026-12-08T10:00:00+00:00'}, ('WS#ws_01M9ZBJGZYHYM2HCFGZVQ711SY#LIST#lst_1', 'META'): {'pk': 'WS#ws_01M9ZBJGZYHYM2HCFGZVQ711SY#LIST#lst_1', 'sk': 'META', 'name': 'Beta testers', 'gsi1pk': 'WS#ws_01...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_m3_reread.py::test_any_other_difference_stops_writing_nothing_an_unsubscribe_beside_it_not_carried
============================== 1 failed in 0.79s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_m3_reread.py::test_any_other_difference_stops_writing_nothing_an_unsubscribe_beside_it_not_carried
============================== 1 passed in 0.78s ===============================
```

```
============================== 1 passed in 0.81s ===============================
```

```
============================== 1 passed in 0.76s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the unsubscribes are carried before the differences are judged, so the stop still comes but the unsubscribe beside the rename has already been written.).
- **real_path**: it drives the product's own code (migration_last_check.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert (rows_by_key(world.participants), rows_by_key(world.workspaces)) == before
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
