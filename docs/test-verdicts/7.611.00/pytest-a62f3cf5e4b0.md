---
item: 7.611.00
test: voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_whole_source_runs_past_the_read_cap_fail_the_job_by_name
digest: e00942d507a66c91d3c119e98b1ad2ea192dc4a87f7f8cd471243e2c29f5bdba
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 387aff953
tree: 2bcdc771c35a0abd96996227938679cc687bd7ce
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_whole_source_runs_past_the_read_cap_fail_the_job_by_name
```



## Break

A failed run's error reads 'Run failed: <type>' (both of the job's failure paths).

```diff
diff --git a/voc-datalake/lambda/jobs/retention/gone_copies.py b/voc-datalake/lambda/jobs/retention/gone_copies.py
--- a/voc-datalake/lambda/jobs/retention/gone_copies.py
+++ b/voc-datalake/lambda/jobs/retention/gone_copies.py
@@ -480,7 +480,7 @@
     # The error TYPE only: a message (or a traceback) could quote a key back.
     logger.error('erase_gone_copies failed', extra={'error_type': failure})
     registries.emit(registries.FAILED_METRIC, failure)
-    return _finish(aggregates, run, STATUS_FAILED, f'Run failed ({failure})')
+    return _finish(aggregates, run, STATUS_FAILED, f'Run failed: {failure}')  # voc-eval break
 
 
 def _lock_back(aggregates: Any, run: dict[str, Any], time_left: Callable[[], bool],
@@ -526,7 +526,7 @@
     """The job ended ``failed`` by its error's type (never a message: it could quote a key), the metric emitted."""
     logger.error('erase_gone_copies failed', extra={'error_type': failure})
     registries.emit(registries.FAILED_METRIC, failure)
-    return _finish(aggregates, run, STATUS_FAILED, f'Run failed ({failure})')
+    return _finish(aggregates, run, STATUS_FAILED, f'Run failed: {failure}')  # voc-eval break
 
 
 def _an_erasure_waits(aggregates: Any) -> bool:
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py F      [100%]
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py:667: in test_whole_source_runs_past_the_read_cap_fail_the_job_by_name
E   AssertionError: assert 'Run failed: ...ceRunsTooMany' == 'Run failed (...eRunsTooMany)'
E     
E     - Run failed (SourceRunsTooMany)
E     ?           ^^                 -
E     + Run failed: SourceRunsTooMany
E     ?           ^^
FAILED voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_whole_source_runs_past_the_read_cap_fail_the_job_by_name
========================= 1 failed, 1 warning in 0.48s =========================
```

## Green

After `gone_copies.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

## Reasons

- **Tests the item.** Whole source runs past the read cap fail the job by name.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a failed run's error reads 'Run failed: <type>'), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of the owner's item 1 at 62c11ac01 (voc-mp-d's 40167f218, renumbered). The break is the one this test was pre-judged on at 40167f218 (GO), placed in today's file.
- **Judged again** by voc-eval/248 on voc-lead's carry of voc-mp-d's four at ab314f681 (tree 7f93c54a): the carry moved this test's digest, and the earlier verdict's Break no longer places on the moved code. The Break above is the same rule re-placed on today's code; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train carry of voc-mp-d's last two (at 387aff953, tree 2bcdc771): train carry of voc-mp-d's last two edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
