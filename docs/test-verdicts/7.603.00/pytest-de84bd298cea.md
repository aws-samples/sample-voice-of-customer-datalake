---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py::test_a_hold_lost_before_the_write_back_writes_nothing_and_says_so
digest: 70c29d26047030654279c8d6d5b5c53862bacbed3d523fe3c74a6468c4ded44c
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py::test_a_hold_lost_before_the_write_back_writes_nothing_and_says_so
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The write-back renews its hold only after a batch of people instead of before the first, so with the hold lost it still writes the first person. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_rollback.py
+++ b/voc-datalake/scripts/workspaces/migrate_rollback.py
@@ -432,1 +432,1 @@
-            if done % m2.RENEW_EVERY == 0 and not renew():
+            if done % m2.RENEW_EVERY == m2.RENEW_EVERY - 1 and not renew(): # voc-eval2 break
```

## Red

```
______ test_a_hold_lost_before_the_write_back_writes_nothing_and_says_so _______
<scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py:209: in test_a_hold_lost_before_the_write_back_writes_nothing_and_says_so
    assert counts == {'unsubscribes_written_back': 0, 'unsubscribes_already': 0, 'lock_lost': True}
E   AssertionError: assert {'unsubscribe...s_already': 0} == {'unsubscribe...k_lost': True}
E     
E     Omitting 1 identical items, use -vv to show
E     Differing items:
E     {'unsubscribes_written_back': 1} != {'unsubscribes_written_back': 0}
E     Right contains 1 more item:
E     {'lock_lost': True}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py::test_a_hold_lost_before_the_write_back_writes_nothing_and_says_so
============================== 1 failed in 0.94s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py::test_a_hold_lost_before_the_write_back_writes_nothing_and_says_so
============================== 1 passed in 0.89s ===============================
```

```
============================== 1 passed in 0.89s ===============================
```

```
============================== 1 passed in 0.92s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the write-back renews its hold only after a batch of people instead of before the first, so with the hold lost it still writes the first person.).
- **real_path**: it drives the product's own code (migrate_rollback.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert counts == {'unsubscribes_written_back': 0, 'unsubscribes_already': 0, 'lock_lost': True}
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
