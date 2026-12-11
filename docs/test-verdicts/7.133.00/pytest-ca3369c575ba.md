---
item: 7.133.00
test: voc-datalake/lambda/jobs/retention/test/test_retention_platform_windows.py::test_an_absent_row_fails_the_run_by_name_without_deleting
digest: 7a6e104264ccd1f2d7c314840cbf1effa59f05e9842fe3e54a6876069cc37966
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-m0c/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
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

The retention windows' platform home (3h-M0c): every source's retention window and its legal basis live in one platform row, read by every ingestion path and by the retention run, never from a profile. Until the upgrade step has moved them (the row absent or unfinished), the retention run fails by name without deleting anything, and an ingestion path that must choose how to archive a source allowing personal data refuses (the 503 its caller retries) rather than guess.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_retention_platform_windows.py::test_an_absent_row_fails_the_run_by_name_without_deleting
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the carried staged tree (1884a770, voc-mp-work), on Python 3.15.2. The author's tree was not edited.

## Break

The retention run no longer fails when the platform row is absent: `raise RetentionWindowsNotMoved` becomes `return None`, so the run goes on as if no source had a window.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -289,7 +289,7 @@
     try:
         windows = load_windows(aggregates_table, state=STATE_STRIPPED)
     except RetentionDefaultsMissing as e:
-        raise RetentionWindowsNotMoved from e
+        return None
     cutoffs = retention.retention_cutoffs(list(windows.values()), datetime.now(UTC).date())
     if not cutoffs:
         return None
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
__________ test_an_absent_row_fails_the_run_by_name_without_deleting ___________
voc-datalake/lambda/jobs/retention/test/test_retention_platform_windows.py:43: in test_an_absent_row_fails_the_run_by_name_without_deleting
    assert handler.handle_event({'mode': 'retention'}, worker_context)['status'] == 'failed'
E   AssertionError: assert 'completed' == 'failed'
E     
E     - failed
E     + completed
----------------------------- Captured stdout call -----------------------------
{"level":"ERROR","location":"refused:120","message":"The retention windows are not available","timestamp":"2026-12-11 12:00:00,300+0000","service":"test-voc","reason":"absent","workspace_id":"DEPLOYMENT"}
------------------------------ Captured log call -------------------------------
ERROR    test-voc:retention_defaults.py:120 The retention windows are not available
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_retention_platform_windows.py::test_an_absent_row_fails_the_run_by_name_without_deleting
============================== 1 failed in 0.48s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_retention_platform_windows.py . [100%]

============================== 1 passed in 0.44s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_retention_platform_windows.py . [100%]

============================== 1 passed in 0.44s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_retention_platform_windows.py . [100%]

============================== 1 passed in 0.98s ===============================
```

## Reasons

- **Tests the item.** With no platform row, a retention run over an old item must fail (`status: failed`) and delete nothing (the item still there). The handler runs end to end over moto tables (the store edge).
- **Real path.** `handler.handle_event` runs the real retention worker over moto tables (the store edge): the job row, the platform row's read and the item scan; nothing between them is faked.
- **Not a tautology.** The expected values are literals of the test, not values the code under test computed.
- **Fails on the break.** With the absent row no longer stopping the run, the job completes instead of failing (line 43, `'completed' == 'failed'`), so a run would delete under no window.
- **Stable.** Green 3/3 after the restore (and its files, 21 passed, before the breaks); no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/32 on the carried tree (1884a770, recorded at d8e375dab, so the sha and tree name the same tree): the Break, Red and Green above are that run's, the same break as the first run.
- **Judged again** (voc-eval/67, tree 804db9ff: an imported test suite changed, so the digest moved): the same break (voc-datalake/lambda/jobs/retention/handler.py) red at line 43, green 3/3 (0.33, 0.33, 0.33 s).
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
