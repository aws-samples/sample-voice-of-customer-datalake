---
item: 7.431.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_script.py::test_the_wait_is_slept_in_parts_each_followed_by_a_renewal
digest: 930edf77edc95b4bd31c612d613023511c9e58cfd5690cf0656e153bc3d57cef
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the cut-over, slice M3-1: the freeze and its lift (docs/multi-workspace.md, "The cut-over mark", step 1).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_script.py::test_the_wait_is_slept_in_parts_each_followed_by_a_renewal
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to 5a95690b7 with voc-mp-e-merge's staged files copied in (the item's staged tree, c62a1aa1), on Python 3.15.2. The author's tree was not edited. Recorded for voc-eval2, whose session was not running.

## Break

The cut-over checks M1 again under its freeze at once, without waiting out the longest function timeout. (Refitted at train 47's (A), 688a5a0a4: _wait_frozen became the public wait_frozen (M4 shares it); freeze_held's call waits 0 instead of the wait, as before.)

```diff
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -430,1 +430,1 @@
-    if not wait_frozen(store, holder, wait):
+    if not wait_frozen(store, holder, 0):
```

## Red

```
__________ test_the_wait_is_slept_in_parts_each_followed_by_a_renewal __________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_script.py:192: in test_the_wait_is_slept_in_parts_each_followed_by_a_renewal
    assert sum(slept) == 960
E   assert 0 == 960
E    +  where 0 = sum([])
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_script.py::test_the_wait_is_slept_in_parts_each_followed_by_a_renewal
============================== 1 failed in 0.48s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_script.py::test_the_wait_is_slept_in_parts_each_followed_by_a_renewal
============================== 1 passed in 0.44s ===============================
```

```
============================== 1 passed in 0.44s ===============================
```

```
============================== 1 passed in 0.46s ===============================
```

## Reasons

- **Tests the item.** The wait is slept in parts each followed by a renewal.
- **Real path.** The real cut-over script (scripts/workspaces/migrate_cutover.py) and M1's lock check (migrate_default.py), driven through their own store and against moto for the row's put and delete; only the clock, the sleep and M1's dry run are injected.
- **Not a tautology.** The expected reasons, outcomes and rows are the test's literals or read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (the cut-over checks M1 again under its freeze at once, without waiting out the longest function timeout), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; the clock and the sleep injected.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 for voc-eval2 (not running), at voc-mp-e's ask, on its staged M3-1 (5a95690b7 plus the staged files after its two review rounds, tree c62a1aa1): re-recorded, since the rounds changed the code under this test (the freeze split into its opening and its held part, the mark and the row read again under the lock, the hold read again after M1, the command line's refusal, the drain's cap). The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.431.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.431.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 28 (at f8fa1920e) as 7.431.00, taken for voc-eval/248 (the Mac's 13:50 split): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
