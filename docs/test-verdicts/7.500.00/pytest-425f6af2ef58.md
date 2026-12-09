---
item: 7.500.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_runs_under_way.py::TestAnotherPersonsRunUnderWay::test_is_not_counted_and_the_job_is_complete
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_engineering_runs_under_way.py::TestAnotherPersonsRunUnderWay::test_is_not_counted_and_the_job_is_complete
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 34's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 740b2ee67.

## Break

a live run's prefix page counts the run whenever it holds any row, naming the person or not

```diff
diff --git a/voc-datalake/lambda/jobs/retention/engineering_actors.py b/voc-datalake/lambda/jobs/retention/engineering_actors.py
--- a/voc-datalake/lambda/jobs/retention/engineering_actors.py
+++ b/voc-datalake/lambda/jobs/retention/engineering_actors.py
@@ -211,7 +211,7 @@
     rows, following = query_page(view, partition, part['at'], ConsistentRead=True, Limit=PAGE,
                                  **merged(sort_key(SK_BEGINS, {':sk': ROW_PREFIXES[stage - 1]}), _ROW_READ))
     if part.get(_LIVE):
-        if any(_names(row, _ROW_PATHS, people) for row in rows):
+        if rows:  # voc-eval break
             workspaces.count(run, ENGINEERING_RUNS_UNDER_WAY_COUNTER)
             return following_run
     else:
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_runs_under_way.py F [100%]
voc-datalake/lambda/jobs/retention/test/test_engineering_runs_under_way.py:80: in test_is_not_counted_and_the_job_is_complete
E   AssertionError: assert (Decimal('1'), False) == (None, True)
E     
E     At index 0 diff: Decimal('1') != None
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_engineering_runs_under_way.py::TestAnotherPersonsRunUnderWay::test_is_not_counted_and_the_job_is_complete
========================= 1 failed, 1 warning in 1.00s =========================
```

## Green

After `engineering_actors.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_runs_under_way.py . [100%]
========================= 1 passed, 1 warning in 0.97s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_runs_under_way.py . [100%]
========================= 1 passed, 1 warning in 1.07s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_runs_under_way.py . [100%]
========================= 1 passed, 1 warning in 0.93s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Is not counted and the job is complete.
- **Real path.** The real retention worker's erasure by email (lambda/jobs/retention/person_walks.py, person_fields.py, engineering_actors.py) against moto through its own job rows; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a live run's prefix page counts the run whenever it holds any row, naming the person or not), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 34 as 7.500.00 (at 740b2ee67, tree 1b6b4f4f), the first record of this test. The Break, Red and Green above are this run's.
