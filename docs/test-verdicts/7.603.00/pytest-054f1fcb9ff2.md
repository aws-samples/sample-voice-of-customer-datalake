---
item: 7.603.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_freeze_check.py::test_a_freeze_left_standing_with_no_hold_and_no_live_run_emits_once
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_migration_freeze_check.py::test_a_freeze_left_standing_with_no_hold_and_no_live_run_emits_once
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The freeze check reads a lock with no live holder as a live run, so a freeze left standing by a dead run is never alarmed. In the scratch tree:

```diff
--- a/voc-datalake/lambda/jobs/retention/migration_hold.py
+++ b/voc-datalake/lambda/jobs/retention/migration_hold.py
@@ -224,1 +224,1 @@
-    if live is not None and live.startswith(migration_freeze.M3_HOLDER_PREFIX):
+    if live is None or live.startswith(migration_freeze.M3_HOLDER_PREFIX):  # voc-eval2 break
```

## Red

```
_____ test_a_freeze_left_standing_with_no_hold_and_no_live_run_emits_once ______
<scratch>/voc-datalake/lambda/jobs/retention/test/test_migration_freeze_check.py:39: in test_a_freeze_left_standing_with_no_hold_and_no_live_run_emits_once
    assert _check(aws) == {'status': 'freeze_left_standing'}
E   AssertionError: assert {'status': 'nothing_to_do'} == {'status': 'f...eft_standing'}
E     
E     Differing items:
E     {'status': 'nothing_to_do'} != {'status': 'freeze_left_standing'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_migration_freeze_check.py::test_a_freeze_left_standing_with_no_hold_and_no_live_run_emits_once
============================== 1 failed in 0.37s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_migration_freeze_check.py::test_a_freeze_left_standing_with_no_hold_and_no_live_run_emits_once
============================== 1 passed in 0.34s ===============================
```

```
============================== 1 passed in 0.34s ===============================
```

```
============================== 1 passed in 0.34s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the freeze check reads a lock with no live holder as a live run, so a freeze left standing by a dead run is never alarmed.).
- **real_path**: it drives the product's own code (migration_hold.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert _check(aws) == {'status': 'freeze_left_standing'} fails with {'status': 'nothing_to_do'}
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
