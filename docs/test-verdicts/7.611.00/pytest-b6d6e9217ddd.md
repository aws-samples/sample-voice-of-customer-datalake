---
item: 7.611.00
test: voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_tombstone_older_than_the_copys_newest_version_or_with_no_time_does_not_cover_it[before_the_copy]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_tombstone_older_than_the_copys_newest_version_or_with_no_time_does_not_cover_it[before_the_copy]'
```



## Break

The walk never applies the bound: a tombstone's cover stands whatever the copy's time.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/gone_copies.py b/voc-datalake/lambda/jobs/retention/gone_copies.py
--- a/voc-datalake/lambda/jobs/retention/gone_copies.py
+++ b/voc-datalake/lambda/jobs/retention/gone_copies.py
@@ -331,7 +331,7 @@
                 continue
             newest = newest_version(versions)
             if covered is not None and not tombstone_covers(covered, newest):
-                covered = None   # the copy came after its item's erasure (or a time unknown): not that erasure's
+                covered = covered  # voc-eval break
             if covered is None:
                 by = run_covering(self.runs(), source, newest)
                 if by is None:
```

## Red

```
_ test_a_tombstone_older_than_the_copys_newest_version_or_with_no_time_does_not_cover_it[before_the_copy] _
<scratch>/voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py:693: in test_a_tombstone_older_than_the_copys_newest_version_or_with_no_time_does_not_cover_it
    assert _outcome(aws, ws, source, worker_context) == (0, 1, 1)
E   assert (1, 0, 0) == (0, 1, 1)
E     
E     At index 0 diff: 1 != 0
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_tombstone_older_than_the_copys_newest_version_or_with_no_time_does_not_cover_it[before_the_copy]
============================== 1 failed in 1.04s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_tombstone_older_than_the_copys_newest_version_or_with_no_time_does_not_cover_it[before_the_copy]
============================== 1 passed in 1.01s ===============================
```

```
============================== 1 passed in 1.05s ===============================
```

```
============================== 1 passed in 1.04s ===============================
```

## Reasons

- **Tests the item.** A tombstone older than the copys newest version or with no time does not cover it.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the walk never applies the bound: a tombstone's cover stands whatever the copy's time), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of the owner's item 1 at 62c11ac01 (voc-mp-d's 40167f218, renumbered). The break is the one this test was pre-judged on at 40167f218 (GO), placed in today's file.
- **Judged again** by voc-eval2/1 on tree 7f93c54a at ab314f6812627aaad5376a2c10408a43b9527db3 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-eval's 07:19 claim (voc-mp-d's four carried as ab314f681).
