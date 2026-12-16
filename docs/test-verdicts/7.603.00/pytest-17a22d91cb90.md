---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_routes_last_check.py::test_an_earlier_carry_whose_step_5_digest_is_not_pending_vouches_for_nothing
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_routes_last_check.py::test_an_earlier_carry_whose_step_5_digest_is_not_pending_vouches_for_nothing
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

Any earlier carry is trusted whatever its was digest, so a carry whose was step 5 never recorded vouches for the row, step 5's own digest stays pending and the check refuses last_check_tokens_differ (gone 1) instead of carrying the revoke anew. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_last_check_tokens.py
+++ b/voc-datalake/scripts/workspaces/migration_last_check_tokens.py
@@ -150,1 +150,1 @@
-        if now in self.carried and self.carried[now] in self.pending:   # an earlier carry, of a digest step 5 recorded
+        if now in self.carried: # voc-eval2 break
```

## Red

```
_ test_an_earlier_carry_whose_step_5_digest_is_not_pending_vouches_for_nothing _
<scratch>/voc-datalake/lambda/shared/test/test_migration_routes_last_check.py:382: in test_an_earlier_carry_whose_step_5_digest_is_not_pending_vouches_for_nothing
    assert answer == {'status': 'ready', 'summary': {'tokens_checked': 3},
E   AssertionError: assert {'status': 'r...uted': 0, ...} == {'status': 'r...d': 'mt_a1'}]}
E     
E     Differing items:
E     {'status': 'refused'} != {'status': 'ready'}
E     Left contains 4 more items:
E     {'gone': 1,
E      'reason': 'last_check_tokens_differ',
E      'unrecorded': 0,...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_last_check.py::test_an_earlier_carry_whose_step_5_digest_is_not_pending_vouches_for_nothing
============================== 1 failed in 0.73s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_last_check.py::test_an_earlier_carry_whose_step_5_digest_is_not_pending_vouches_for_nothing
============================== 1 passed in 0.94s ===============================
```

```
============================== 1 passed in 0.71s ===============================
```

```
============================== 1 passed in 0.70s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (any earlier carry is trusted whatever its was digest, so a carry whose was step 5 never recorded vouches for the row, step 5's own digest stays pending and the check refuses last_check_tokens_differ (gone 1) instead of carrying the revoke anew.).
- **real_path**: it drives the product's own code (migration_last_check_tokens.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert answer == {'status': 'ready', 'summary': {'tokens_checked': 3}, 'carried': [{'kind': 'revoke', 'family': 'token', 'token_id': TOKEN}]}
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
