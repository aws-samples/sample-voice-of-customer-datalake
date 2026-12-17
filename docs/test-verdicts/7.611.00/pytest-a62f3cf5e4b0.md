---
item: 7.611.00
test: voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_whole_source_runs_past_the_read_cap_fail_the_job_by_name
digest: ed8e35c1a3af3ecfb349a23bc359bfc6248554d618edf126827ede30b2c6fc38
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 62c11ac01
tree: 83bed968ea838089459e451380ac9843e47a8f70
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

A failed run's error reads 'Run failed: <type>'.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/gone_copies.py b/voc-datalake/lambda/jobs/retention/gone_copies.py
--- a/voc-datalake/lambda/jobs/retention/gone_copies.py
+++ b/voc-datalake/lambda/jobs/retention/gone_copies.py
@@ -446,7 +446,7 @@
     # The error TYPE only: a message (or a traceback) could quote a key back.
     logger.error('erase_gone_copies failed', extra={'error_type': failure})
     registries.emit(registries.FAILED_METRIC, failure)
-    return _finish(aggregates, run, STATUS_FAILED, f'Run failed ({failure})')
+    return _finish(aggregates, run, STATUS_FAILED, f'Run failed: {failure}')  # voc-eval break
 
 
 def handle(event: Mapping[str, Any], tables: Mapping[str, Any], s3: Any, bucket: str,
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py F      [100%]
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py:665: in test_whole_source_runs_past_the_read_cap_fail_the_job_by_name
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
