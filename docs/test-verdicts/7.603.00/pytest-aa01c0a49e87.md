---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_verify_settings.py::test_outside_a_delta_pass_and_with_the_hold_lost_nothing_is_judged
digest: e42f7701b7a5df495a97ffc5b4b5249d4904c7de191be51e4c275958d2a5c5b4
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_verify_settings.py::test_outside_a_delta_pass_and_with_the_hold_lost_nothing_is_judged
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A lost hold (renew answering False) no longer stops the settings verify, which reads the records anyway. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_verify.py
+++ b/voc-datalake/scripts/workspaces/migration_verify.py
@@ -411,3 +411,3 @@
-    if not renew():
-        return {'status': REFUSED, 'reason': LOCK_LOST}
-    plugins = _done_record(store, ws, m2.PLUGINS_RECORD_SK, 'digests')
+    if renew() is None:  # voc-eval2 break
+        return {'status': REFUSED, 'reason': LOCK_LOST}
+    plugins = _done_record(store, ws, m2.PLUGINS_RECORD_SK, 'digests')
```

## Red

```
______ test_outside_a_delta_pass_and_with_the_hold_lost_nothing_is_judged ______
<scratch>/voc-datalake/lambda/shared/test/test_migration_verify_settings.py:280: in test_outside_a_delta_pass_and_with_the_hold_lost_nothing_is_judged
    assert verify.verify_settings(watched, passed.ws, lambda: False) == {'status': 'refused', 'reason': 'lock_lost'}
E   AssertionError: assert {'status': 'r...p': 'plugins'} == {'status': 'r...: 'lock_lost'}
E     
E     Omitting 1 identical items, use -vv to show
E     Differing items:
E     {'reason': 'delta_not_done'} != {'reason': 'lock_lost'}
E     Left contains 1 more item:
E     {'step': 'plugins'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_settings.py::test_outside_a_delta_pass_and_with_the_hold_lost_nothing_is_judged
============================== 1 failed in 1.28s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_settings.py::test_outside_a_delta_pass_and_with_the_hold_lost_nothing_is_judged
============================== 1 passed in 1.26s ===============================
```

```
============================== 1 passed in 1.31s ===============================
```

```
============================== 1 passed in 1.31s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (a lost hold (renew answering False) no longer stops the settings verify, which reads the records anyway.).
- **real_path**: it drives the product's own code (migration_verify.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert verify_settings(watched, ..., lambda: False) == {'status': 'refused', 'reason': 'lock_lost'} fails with a delta_not_done refusal for plugins.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
