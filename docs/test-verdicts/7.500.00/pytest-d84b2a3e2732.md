---
item: 7.500.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_runs_under_way.py::TestTheCursor::test_a_run_under_way_read_one_row_a_page_resumes_and_counts_once
digest: 5cc81bef4a501b0156904bc01e6b283ffda5a43d2e67fca7bec938f19cad1cc3
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-i/author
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

7.499.00's follow-up (its final review's): an erasure by email waits only for the live engineering runs that name the person.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_engineering_runs_under_way.py::TestTheCursor::test_a_run_under_way_read_one_row_a_page_resumes_and_counts_once
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 34's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 740b2ee67.

## Break

a run under way found naming the person past its META is counted twice

```diff
diff --git a/voc-datalake/lambda/jobs/retention/engineering_actors.py b/voc-datalake/lambda/jobs/retention/engineering_actors.py
--- a/voc-datalake/lambda/jobs/retention/engineering_actors.py
+++ b/voc-datalake/lambda/jobs/retention/engineering_actors.py
@@ -212,7 +212,7 @@
                                  **merged(sort_key(SK_BEGINS, {':sk': ROW_PREFIXES[stage - 1]}), _ROW_READ))
     if part.get(_LIVE):
         if any(_names(row, _ROW_PATHS, people) for row in rows):
-            workspaces.count(run, ENGINEERING_RUNS_UNDER_WAY_COUNTER)
+            workspaces.count(run, ENGINEERING_RUNS_UNDER_WAY_COUNTER, 2)  # voc-eval break
             return following_run
     else:
         for row in rows:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ TestTheCursor.test_a_run_under_way_read_one_row_a_page_resumes_and_counts_once _
voc-datalake/lambda/jobs/retention/test/test_engineering_runs_under_way.py:178: in test_a_run_under_way_read_one_row_a_page_resumes_and_counts_once
    assert run.get('engineering_runs_under_way') == 1
E   AssertionError: assert 2 == 1
E    +  where 2 = <built-in method get of dict object at 0xe09e5371f880>('engineering_runs_under_way')
E    +    where <built-in method get of dict object at 0xe09e5371f880> = {'engineering_runs_under_way': 2}.get
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_engineering_runs_under_way.py::TestTheCursor::test_a_run_under_way_read_one_row_a_page_resumes_and_counts_once
============================== 1 failed in 0.49s ===============================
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

voc-datalake/lambda/jobs/retention/test/test_engineering_runs_under_way.py . [100%]

============================== 1 passed in 0.44s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_engineering_runs_under_way.py . [100%]

============================== 1 passed in 0.43s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_engineering_runs_under_way.py . [100%]

============================== 1 passed in 0.44s ===============================
```

## Reasons

- **Tests the item.** A run under way read one row a page resumes and counts once.
- **Real path.** The real retention worker's erasure by email (lambda/jobs/retention/person_walks.py, person_fields.py, engineering_actors.py) against moto through its own job rows; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a run under way found naming the person past its META is counted twice), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 34 as 7.500.00 (at 740b2ee67, tree 1b6b4f4f), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38's test changes (7.520.00's among them) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
