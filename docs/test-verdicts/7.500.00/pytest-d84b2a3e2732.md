---
item: 7.500.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_runs_under_way.py::TestTheCursor::test_a_run_under_way_read_one_row_a_page_resumes_and_counts_once
digest: 5884a894d8c048df7b0d00c079a516c30188b9fc2ad1ca4d8bf2c88d12fd99c2
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-i/author
sha: 740b2ee67
tree: 1b6b4f4fa64ff5445b17c40386d4edb929c7b4f9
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

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_runs_under_way.py F [100%]
voc-datalake/lambda/jobs/retention/test/test_engineering_runs_under_way.py:178: in test_a_run_under_way_read_one_row_a_page_resumes_and_counts_once
E   AssertionError: assert 2 == 1
E    +  where 2 = <built-in method get of dict object at 0xf13775d1dec0>('engineering_runs_under_way')
E    +    where <built-in method get of dict object at 0xf13775d1dec0> = {'engineering_runs_under_way': 2}.get
FAILED voc-datalake/lambda/jobs/retention/test/test_engineering_runs_under_way.py::TestTheCursor::test_a_run_under_way_read_one_row_a_page_resumes_and_counts_once
========================= 1 failed, 1 warning in 0.72s =========================
```

## Green

After `engineering_actors.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_runs_under_way.py . [100%]
========================= 1 passed, 1 warning in 0.70s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_runs_under_way.py . [100%]
========================= 1 passed, 1 warning in 0.71s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_runs_under_way.py . [100%]
========================= 1 passed, 1 warning in 0.72s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A run under way read one row a page resumes and counts once.
- **Real path.** The real retention worker's erasure by email (lambda/jobs/retention/person_walks.py, person_fields.py, engineering_actors.py) against moto through its own job rows; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a run under way found naming the person past its META is counted twice), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 34 as 7.500.00 (at 740b2ee67, tree 1b6b4f4f), the first record of this test. The Break, Red and Green above are this run's.
