---
item: 7.596.00
test: voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py::test_before_the_freeze_the_intake_queue_is_counted_as_before
digest: 4b79496b0c531b458fc69d064cdff6521e19217be719167b58bfafa299c5b515
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 4eb4d7caf18563639092f51a545aad77e6f5cd79
tree: a3f426734f65a15a44601bb0b34ac19cccb45081
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the owner's follow-up 2 (12-14, "Yes, all four"): M1, run again by M3 under its freeze, no longer counts the queue of an email intake that holds its own mail, so that mail no longer makes run…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py::test_before_the_freeze_the_intake_queue_is_counted_as_before
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `scripts` and `CHANGELOG.md` were made equal to train 63's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3659d1933.

## Break

shown_queue masks the account as '<acct>' instead of '<account>'.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_default.py b/voc-datalake/scripts/workspaces/migrate_default.py
--- a/voc-datalake/scripts/workspaces/migrate_default.py
+++ b/voc-datalake/scripts/workspaces/migrate_default.py
@@ -780,7 +780,7 @@
 
 def shown_queue(name: str) -> str:
     """A queue's name as the report shows it: its account id replaced (the report never holds an account)."""
-    return re.sub(r'-\d{12}-', '-<account>-', name)
+    return re.sub(r'-\d{12}-', '-<acct>-', name)  # voc-eval break
 
 
 def is_queue(name: str, base: str, prefix: str = '') -> bool:
```

## Red

```
_________ test_before_the_freeze_the_intake_queue_is_counted_as_before _________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py:90: in test_before_the_freeze_the_intake_queue_is_counted_as_before
    assert 'voc-email-intake-<account>' in queues['detail']
E   AssertionError: assert 'voc-email-intake-<account>' in 'messages waiting (one sample; any scope: M1 cannot tell whose; approximate): voc-email-intake-<acct>-eu-west-1: 3 (work in flight)'
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py::test_before_the_freeze_the_intake_queue_is_counted_as_before
============================== 1 failed in 2.22s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py::test_before_the_freeze_the_intake_queue_is_counted_as_before
============================== 1 passed in 2.09s ===============================
```

```
============================== 1 passed in 2.09s ===============================
```

```
============================== 1 passed in 2.10s ===============================
```

## Reasons

- **Tests the item.** Before the freeze the intake queue is counted as before.
- **Real path.** Drives M1's real script (scripts/workspaces/migrate_default.py, loaded as the operator runs it) and this checkout's package.json.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (shown_queue masks the account as '<acct>' instead of '<account>'), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 63 as 7.596.00 (at 3659d1933, tree 0201ea9e), the first record of this test. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a3f42673 at 4eb4d7caf18563639092f51a545aad77e6f5cd79 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 22:48 split of 7.610.00's records.
