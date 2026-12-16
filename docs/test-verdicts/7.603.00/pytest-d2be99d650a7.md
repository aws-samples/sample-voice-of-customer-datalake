---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_m3_checks.py::test_the_last_checks_parts_are_step_7s_in_order_the_tokens_on_the_routes_store
digest: ef74d5868eedeb2408b5a166a02781336259225bf0704de7687b15578db4564f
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_m3_checks.py::test_the_last_checks_parts_are_step_7s_in_order_the_tokens_on_the_routes_store
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The tokens part is handed a renewal that renews nothing, so the run's own hold is not renewed by it. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_m3_checks.py
+++ b/voc-datalake/scripts/workspaces/migration_m3_checks.py
@@ -63,1 +63,1 @@
-        return last_tokens.last_check_tokens(routes_store, ws, key(ws), renew)
+        return last_tokens.last_check_tokens(routes_store, ws, key(ws), lambda: True)  # voc-eval2 break
```

## Red

```
_ test_the_last_checks_parts_are_step_7s_in_order_the_tokens_on_the_routes_store _
<scratch>/voc-datalake/lambda/shared/test/test_migration_m3_checks.py:81: in test_the_last_checks_parts_are_step_7s_in_order_the_tokens_on_the_routes_store
    assert held.renewed == [HOLDER]   # the run's own renewal, passed on
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert [] == ['migration-m3-run123']
E     
E     Right contains one more item: 'migration-m3-run123'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_m3_checks.py::test_the_last_checks_parts_are_step_7s_in_order_the_tokens_on_the_routes_store
============================== 1 failed in 0.50s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_m3_checks.py::test_the_last_checks_parts_are_step_7s_in_order_the_tokens_on_the_routes_store
============================== 1 passed in 0.47s ===============================
```

```
============================== 1 passed in 0.48s ===============================
```

```
============================== 1 passed in 0.48s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the tokens part is handed a renewal that renews nothing, so the run's own hold is not renewed by it.).
- **real_path**: it drives the product's own code (migration_m3_checks.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert held.renewed == [HOLDER]   # the run's own renewal, passed on
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
