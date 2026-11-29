---
item: 7.133.00
test: voc-datalake/lambda/jobs/retention/test/test_retention_platform_windows.py::test_an_absent_row_fails_the_run_by_name_without_deleting
digest: 3f272a7d64d44c2f39dc7577f1b239c3a28faf4c4c5ef384f667832f648db0b8
verdict: ACCEPT
evaluator: voc-eval/32
author: voc-m0c/author
sha: d8e375dab
tree: 1884a77011541ad6a04b6b33010d5d6cbd048947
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

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_retention_platform_windows.py F [100%]
voc-datalake/lambda/jobs/retention/test/test_retention_platform_windows.py:43: in test_an_absent_row_fails_the_run_by_name_without_deleting
E   AssertionError: assert 'completed' == 'failed'
E     
E     - failed
E     + completed
FAILED voc-datalake/lambda/jobs/retention/test/test_retention_platform_windows.py::test_an_absent_row_fails_the_run_by_name_without_deleting
========================= 1 failed, 1 warning in 0.95s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_retention_platform_windows.py . [100%]
========================= 1 passed, 1 warning in 0.85s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_retention_platform_windows.py . [100%]
========================= 1 passed, 1 warning in 0.91s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_retention_platform_windows.py . [100%]
========================= 1 passed, 1 warning in 0.54s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** With no platform row, a retention run over an old item must fail (`status: failed`) and delete nothing (the item still there). The handler runs end to end over moto tables (the store edge).
- **Real path.** `handler.handle_event` runs the real retention worker over moto tables (the store edge): the job row, the platform row's read and the item scan; nothing between them is faked.
- **Not a tautology.** The expected values are literals of the test, not values the code under test computed.
- **Fails on the break.** With the absent row no longer stopping the run, the job completes instead of failing (line 43, `'completed' == 'failed'`), so a run would delete under no window.
- **Stable.** Green 3/3 after the restore (and its files, 21 passed, before the breaks); no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/32 on the carried tree (1884a770, recorded at d8e375dab, so the sha and tree name the same tree): the Break, Red and Green above are that run's, the same break as the first run.
