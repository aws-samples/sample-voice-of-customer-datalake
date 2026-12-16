---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_routes_last_check.py::test_a_second_revokes_carry_failing_keeps_the_first_and_a_rerun_carries_it
digest: d9bd4bd27bd4fe038de0174cf8f417bb49fae28fb0b36afabdf2760097fbdfc9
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_routes_last_check.py::test_a_second_revokes_carry_failing_keeps_the_first_and_a_rerun_carries_it
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

An earlier carry found on the rerun is named as a fresh carry, so the first revoke whose record stood is not named carried_earlier. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_last_check_tokens.py
+++ b/voc-datalake/scripts/workspaces/migration_last_check_tokens.py
@@ -152,1 +152,1 @@
-            self.named.append(_named(row, earlier=True))
+            self.named.append(_named(row, earlier=False)) # voc-eval2 break
```

## Red

```
__ test_a_second_revokes_carry_failing_keeps_the_first_and_a_rerun_carries_it __
<scratch>/voc-datalake/lambda/shared/test/test_migration_routes_last_check.py:351: in test_a_second_revokes_carry_failing_keeps_the_first_and_a_rerun_carries_it
    assert sorted(again.get('carried', []), key=lambda named: named['token_id']) == sorted(
E   AssertionError: assert [{'kind': 're...2d5d8cd71bd'}] == [{'kind': 're...2d5d8cd71bd'}]
E     
E     At index 0 diff: {'kind': 'revoke', 'family': 'token', 'token_id': 'mt_a1'} != {'kind': 'revoke', 'family': 'token', 'token_id': 'mt_a1', 'carried_earlier': True}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_last_check.py::test_a_second_revokes_carry_failing_keeps_the_first_and_a_rerun_carries_it
============================== 1 failed in 0.75s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_last_check.py::test_a_second_revokes_carry_failing_keeps_the_first_and_a_rerun_carries_it
============================== 1 passed in 0.73s ===============================
```

```
============================== 1 passed in 0.73s ===============================
```

```
============================== 1 passed in 0.71s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (an earlier carry found on the rerun is named as a fresh carry, so the first revoke whose record stood is not named carried_earlier.).
- **real_path**: it drives the product's own code (migration_last_check_tokens.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert sorted(again.get('carried', []), key=lambda named: named['token_id']) == sorted([... **({'carried_earlier': True} if token == stood else {}) ...], key=lambda named: named['token_id'])
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
