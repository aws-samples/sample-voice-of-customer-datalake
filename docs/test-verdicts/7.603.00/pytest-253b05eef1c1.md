---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_verify_settings.py::test_a_default_with_no_migration_key_refuses
digest: d0f0fc135a50926f29d2019d891659bec2cc612a01ad2b4f45f8e5cc11494ac9
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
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

The settings verify no longer refuses a default without a migration key and goes on to read the step records. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_verify.py
+++ b/voc-datalake/scripts/workspaces/migration_verify.py
@@ -395,3 +395,3 @@
-    if not digest_key:
-        return {'status': REFUSED, 'reason': NO_MIGRATION_KEY}
-    if not renew():
+    if not digest_key and False:  # voc-eval2 break
+        return {'status': REFUSED, 'reason': NO_MIGRATION_KEY}
+    if not renew():
```

## Red

```
_________________ test_a_default_with_no_migration_key_refuses _________________
<scratch>/voc-datalake/lambda/shared/test/test_migration_verify_settings.py:268: in test_a_default_with_no_migration_key_refuses
    assert _verify(verify, world) == {'status': 'refused', 'reason': 'no_migration_key'}
E   AssertionError: assert {'status': 'r...p': 'plugins'} == {'status': 'r...igration_key'}
E     
E     Omitting 1 identical items, use -vv to show
E     Differing items:
E     {'reason': 'delta_not_done'} != {'reason': 'no_migration_key'}
E     Left contains 1 more item:
E     {'step': 'plugins'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_settings.py::test_a_default_with_no_migration_key_refuses
============================== 1 failed in 2.61s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_settings.py::test_a_default_with_no_migration_key_refuses
============================== 1 passed in 1.99s ===============================
```

```
============================== 1 passed in 1.42s ===============================
```

```
============================== 1 passed in 1.26s ===============================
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
