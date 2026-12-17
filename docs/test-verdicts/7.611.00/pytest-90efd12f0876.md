---
item: 7.611.00
test: voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_run_row_that_is_no_completed_whole_source_erasure_of_the_deployment_before_the_copy_covers_nothing[after_the_copy]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_run_row_that_is_no_completed_whole_source_erasure_of_the_deployment_before_the_copy_covers_nothing[after_the_copy]'
```



## Break

_records stops before the checkpoint's last page.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/gone_copies.py b/voc-datalake/lambda/jobs/retention/gone_copies.py
--- a/voc-datalake/lambda/jobs/retention/gone_copies.py
+++ b/voc-datalake/lambda/jobs/retention/gone_copies.py
@@ -226,7 +226,7 @@
     checkpoint = CHECKPOINT_SK.format(family=family, delta=delta)
     pages = _stored((_read(workspaces, ws, checkpoint) or {}).get('pages'))
     page, part = start
-    while page <= pages:
+    while page < pages:  # voc-eval break
         head = _read(workspaces, ws, f'{checkpoint}{GONE_MARK}{page:06}#000')
         parts = _stored((head or {}).get('parts'))
         if head is None:
```

## Red

```
_ test_a_run_row_that_is_no_completed_whole_source_erasure_of_the_deployment_before_the_copy_covers_nothing[after_the_copy] _
<scratch>/voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py:626: in test_a_run_row_that_is_no_completed_whole_source_erasure_of_the_deployment_before_the_copy_covers_nothing
    assert (result['gone_copies_erased'], {name: result[name] for name in expected}) == (0, expected)
E   AssertionError: assert (0, {'gone_not_erased': 0}) == (0, {'gone_not_erased': 1})
E     
E     At index 1 diff: {'gone_not_erased': 0} != {'gone_not_erased': 1}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_run_row_that_is_no_completed_whole_source_erasure_of_the_deployment_before_the_copy_covers_nothing[after_the_copy]
============================== 1 failed in 1.30s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_run_row_that_is_no_completed_whole_source_erasure_of_the_deployment_before_the_copy_covers_nothing[after_the_copy]
============================== 1 passed in 1.16s ===============================
```

```
============================== 1 passed in 1.16s ===============================
```

```
============================== 1 passed in 1.53s ===============================
```

## Reasons

- **Tests the item.** A run row that is no completed whole source erasure of the deployment before the copy covers nothing.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (_records stops before the checkpoint's last page), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of the owner's item 1 at 62c11ac01 (voc-mp-d's 40167f218, renumbered). The break is the one this test was pre-judged on at 40167f218 (GO), placed in today's file.
- **Judged again** by voc-eval2/1 on tree 7f93c54a at ab314f6812627aaad5376a2c10408a43b9527db3 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-eval's 07:19 claim (voc-mp-d's four carried as ab314f681).
