---
item: 7.611.00
test: voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_it_runs_only_for_the_migrating_default_unfrozen_and_holding_the_lock[frozen]
digest: 0e44dfe06e5aee461ea998a8e34ae224f3cd530c5dbfefcbfc1ea45104669c06
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: ab314f6812627aaad5376a2c10408a43b9527db3
tree: 7f93c54a69506de54aa49d11650de9d2bd8c578e
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the owner's item 1 (12-15: "go with your recommendations"), release (i): the erasure path deletes default's copy of a source erased after M2, each delete logged with its tombstone, never by th…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_it_runs_only_for_the_migrating_default_unfrozen_and_holding_the_lock[frozen]'
```



## Break

The freeze refusal is named 'freeze'.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/gone_copies.py b/voc-datalake/lambda/jobs/retention/gone_copies.py
--- a/voc-datalake/lambda/jobs/retention/gone_copies.py
+++ b/voc-datalake/lambda/jobs/retention/gone_copies.py
@@ -436,7 +436,7 @@
         return {'status': 'refused', 'reason': 'migration_lock_held'}
     # read only once the lock is held, so no M3 step can freeze or mark between these reads and the walk
     try:
-        reason = ('frozen' if deployment_frozen(workspaces)
+        reason = ('freeze' if deployment_frozen(workspaces)  # voc-eval break
                   else 'not_the_migrating_default' if migrating_default(workspaces) != run[WORKSPACE_FIELD] else None)
     except _AWS_ERRORS:
         if run['generation'] == 0:
```

## Red

```
_ test_it_runs_only_for_the_migrating_default_unfrozen_and_holding_the_lock[frozen] _
<scratch>/voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py:251: in test_it_runs_only_for_the_migrating_default_unfrozen_and_holding_the_lock
    assert _run(event, worker_context) == {'status': 'refused', 'reason': reason}
E   AssertionError: assert {'status': 'r...on': 'freeze'} == {'status': 'r...on': 'frozen'}
E     
E     Omitting 1 identical items, use -vv to show
E     Differing items:
E     {'reason': 'freeze'} != {'reason': 'frozen'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_it_runs_only_for_the_migrating_default_unfrozen_and_holding_the_lock[frozen]
============================== 1 failed in 0.97s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_it_runs_only_for_the_migrating_default_unfrozen_and_holding_the_lock[frozen]
============================== 1 passed in 0.95s ===============================
```

```
============================== 1 passed in 0.88s ===============================
```

```
============================== 1 passed in 0.89s ===============================
```

## Reasons

- **Tests the item.** It runs only for the migrating default unfrozen and holding the lock.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the freeze refusal is named 'freeze'), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of the owner's item 1 at 62c11ac01 (voc-mp-d's 40167f218, renumbered). The break is the one this test was pre-judged on at 40167f218 (GO), placed in today's file.
- **Judged again** by voc-eval2/1 on tree 7f93c54a at ab314f6812627aaad5376a2c10408a43b9527db3 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-eval's 07:19 claim (voc-mp-d's four carried as ab314f681).
