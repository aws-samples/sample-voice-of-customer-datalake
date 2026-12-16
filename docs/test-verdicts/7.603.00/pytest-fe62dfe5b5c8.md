---
item: 7.603.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_freeze_check.py::test_a_lock_gone_stale_or_taken_by_another_since_still_emits
digest: 0a6d765e9dd966f985b8ab322fcaf2fb360fc39001ca4bfafd51bcd9f0911e9a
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_migration_freeze_check.py::test_a_lock_gone_stale_or_taken_by_another_since_still_emits
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

Any live holder of the lock, not only an M3 one, silences the check, so a freeze whose lock another job took since is no longer alarmed. In the scratch tree:

```diff
--- a/voc-datalake/lambda/jobs/retention/migration_hold.py
+++ b/voc-datalake/lambda/jobs/retention/migration_hold.py
@@ -224,1 +224,1 @@
-    if live is not None and live.startswith(migration_freeze.M3_HOLDER_PREFIX):
+    if live is not None:  # voc-eval2 break
```

## Red

```
_________ test_a_lock_gone_stale_or_taken_by_another_since_still_emits _________
<scratch>/voc-datalake/lambda/jobs/retention/test/test_migration_freeze_check.py:49: in test_a_lock_gone_stale_or_taken_by_another_since_still_emits
    assert _check(aws).get('status') == 'freeze_left_standing'
E   AssertionError: assert 'nothing_to_do' == 'freeze_left_standing'
E     
E     - freeze_left_standing
E     + nothing_to_do
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_migration_freeze_check.py::test_a_lock_gone_stale_or_taken_by_another_since_still_emits
============================== 1 failed in 0.38s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_migration_freeze_check.py::test_a_lock_gone_stale_or_taken_by_another_since_still_emits
============================== 1 passed in 0.35s ===============================
```

```
============================== 1 passed in 0.35s ===============================
```

```
============================== 1 passed in 0.36s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (any live holder of the lock, not only an M3 one, silences the check, so a freeze whose lock another job took since is no longer alarmed.).
- **real_path**: it drives the product's own code (migration_hold.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: the second assert _check(aws)['status'] == 'freeze_left_standing' (after retention-window-1 takes the lock) fails with 'nothing_to_do'
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
