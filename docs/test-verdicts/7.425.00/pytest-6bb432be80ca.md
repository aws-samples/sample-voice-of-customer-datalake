---
item: 7.425.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_each_declared_blocker_is_still_unbuilt
digest: 9ebbdf4f204f0241e9abea15a256593e6e7d0ceb905f20b25edd1d6c21f0f394
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-k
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

3h-M1 item 6's last slice: M1 reads the scheduled jobs' run rows, so scheduled_job_runs is no longer one of its declared refusals.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_each_declared_blocker_is_still_unbuilt
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 24's frozen tip (the `tree` above), on Python 3.15.2. Recorded at 78db8383a, for voc-eval2, whose session was not running (voc-lead's ask).

## Break

`job_runs` is not one of M1's kinds of work, so a job's run under way never refuses M1. (Refitted at train 56, to the code as 3g3-c slice 1 left it: the same break of the same rule; wORK gained 'engineering_runs' after 'job_runs' (3g3-c Option A) and moved from line 80 to line 89; only 'job_runs' is removed.)

```diff
--- a/voc-datalake/scripts/workspaces/migration_quiet.py
+++ b/voc-datalake/scripts/workspaces/migration_quiet.py
@@ -96,1 +96,1 @@
-               'reprocess', 'runs', 'executions', 'import_files', 'scheduled_runs', 'job_runs', 'engineering_runs',
+               'reprocess', 'runs', 'executions', 'import_files', 'scheduled_runs', 'engineering_runs',  # voc-eval2 break
```

## Red

```
_________________ test_each_declared_blocker_is_still_unbuilt __________________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py:707: in test_each_declared_blocker_is_still_unbuilt
    assert {'scheduled_runs', 'job_runs'} <= set(script.quiet.WORK)
E   AssertionError: assert {'job_runs', 'scheduled_runs'} <= {'agent_runs'..., 'jobs', ...}
E     
E     Extra items in the left set:
E     'job_runs'
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_each_declared_blocker_is_still_unbuilt
============================== 1 failed in 0.55s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_each_declared_blocker_is_still_unbuilt
============================== 1 passed in 0.49s ===============================
```

```
============================== 1 passed in 0.80s ===============================
```

```
============================== 1 passed in 0.48s ===============================
```

## Reasons

- **Tests the item.** Each declared blocker is still unbuilt.
- **Real path.** The real M1 reader (shared/scheduled_runs.py live_runs, migration_quiet.py job_runs_live and its work verdict) against moto, and migrate_default.py's declared list as it ships; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys and outcomes are the test's literals, rows read back from moto or the shipped files' own lines, not values the code under test computed.
- **Fails on the break.** With the break (`job_runs` is not one of M1's kinds of work, so a job's run under way never refuses M1), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 24 as 7.425.00 (at 78db8383a, tree fec66c02), for voc-eval2, whose session was not running: the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.425.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.425.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 27 (at a38210c7d) as 7.425.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 28 (at f8fa1920e) as 7.425.00, taken for voc-eval/248 (the Mac's 13:50 split): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 29 (at e1b8b3850) as 7.425.00: a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval3/1: train 29's frozen sha (e1b8b3850) with voc-lead's landing fix staged (tree 43c81783), taken for voc-eval (the Mac's 16:06 split, voc-eval's t29_part2.json): the entry moved with the train's edits to the files its test reads; the verdict's own Break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 31's frozen sha (698db5706) with voc-lead's landing fixes staged (tree 25b4f4f7): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 36's frozen sha (ec9a1890a, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38's test changes (7.520.00's among them) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 at 0cee5f603 as 7.425.00, taken for voc-eval3/1 (voc-lead's 20:24 and the 20:27 split, which gave voc-eval2 the moved entries of 7.577.00's test files): a later carry edited this test's file or its chain, which moved its digest.
- **Refitted** by voc-eval2/1 at dd2bfd2a0: the Break above is the earlier one's rule on train 62's code (WORK gained 'voice_sessions' on a third line; only 'job_runs' is dropped (line 96)); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
