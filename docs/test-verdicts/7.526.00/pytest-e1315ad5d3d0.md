---
item: 7.526.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_runs_flag.py::test_the_job_view_passes_the_flag_and_a_row_without_it_has_none
digest: 48071dcd1b94d0b2b2c4b233a7b7149fe066cdebc7ba3ed5e453ded3d02ac490
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-i/author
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

3g3-r2 follow-up (7.526.00, kind fix; train 34's carry review): a live engineering run naming the person made
`board_ballots_complete` false, so the erasure panel said the prioritization ballots were not erased and asked for a
rerun for them. The fix gives the runs their own flag (`engineering_runs_complete`) and panel step; the ballots' flag
reads the ballots alone again. No route, grant or row kind is new.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_engineering_runs_flag.py::test_the_job_view_passes_the_flag_and_a_row_without_it_has_none
```

Every run below is this command, run from the root of a scratch tree checked out at ecf475a6b (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The job view keeps every field of the list, a field the row lacks as None. (With the fix reverted, the runs' flag leaves `ERASURE_VIEW_FIELDS` and this test's own subscript `view[RUNS]` raises KeyError before any assert, so the break is the other half of its rule: a row without the flag has none.) In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -2822,1 +2822,1 @@
-    view = {field: item.get(field) for field in ERASURE_VIEW_FIELDS if item.get(field) is not None}
+    view = {field: item.get(field) for field in ERASURE_VIEW_FIELDS}
```

## Red

```
_______ test_the_job_view_passes_the_flag_and_a_row_without_it_has_none ________
<scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_runs_flag.py:96: in test_the_job_view_passes_the_flag_and_a_row_without_it_has_none
    assert RUNS not in bare
E   AssertionError: assert 'engineering_runs_complete' not in {'job_id': 'er_000000000002', 'status': None, 'field': None, 'source': None, ...}
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_runs_flag.py::test_the_job_view_passes_the_flag_and_a_row_without_it_has_none
============================== 1 failed in 0.36s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_runs_flag.py::test_the_job_view_passes_the_flag_and_a_row_without_it_has_none
============================== 1 passed in 0.33s ===============================
```

```
============================== 1 passed in 0.32s ===============================
```

```
============================== 1 passed in 0.50s ===============================
```

## Reasons

- **tests_item**: the job view passes the runs' flag, and a row written without it has none.
- **real_path**: the retention worker's own erasure job (`lambda/jobs/retention/runs.py`, `board_ballots.py`, `engineering_actors.py`) and the settings API's job view (`lambda/api/settings_handler.py`), as the job writes its row.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
