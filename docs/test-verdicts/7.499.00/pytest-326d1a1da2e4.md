---
item: 7.499.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_actor_erasure.py::TestARunUnderWay::test_is_left_as_it_is_and_counted
digest: 25ac81192868a0cc18e4aaef432332d4002f5a805d1c0f78174e082d9406febf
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

The D5 bug rows, part 3 (the owner's decision of 2026-12-08, option C): an erasure by email de-identifies the ended engineering runs the person started or acted on, the person's id only.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_engineering_actor_erasure.py::TestARunUnderWay::test_is_left_as_it_is_and_counted
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 34's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 740b2ee67.

## Break

a run under way whose META names the person adds 0 to engineering_runs_under_way (left, but not counted)

```diff
diff --git a/voc-datalake/lambda/jobs/retention/engineering_actors.py b/voc-datalake/lambda/jobs/retention/engineering_actors.py
--- a/voc-datalake/lambda/jobs/retention/engineering_actors.py
+++ b/voc-datalake/lambda/jobs/retention/engineering_actors.py
@@ -196,7 +196,7 @@
         if meta.get('status') not in ENDED:
             # (7.500.00) Read, never written: counted once it names the person, its META first.
             if _names(meta, META_PATHS, people):
-                workspaces.count(run, ENGINEERING_RUNS_UNDER_WAY_COUNTER)
+                workspaces.count(run, ENGINEERING_RUNS_UNDER_WAY_COUNTER, 0)  # voc-eval break
                 return following_run
             return {**part, 'stage': 1, 'at': None, _LIVE: True}
         # A child run's list row keeps the same ``parent`` (its start writes both): the same restarter there. It is
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_actor_erasure.py F [100%]
voc-datalake/lambda/jobs/retention/test/test_engineering_actor_erasure.py:232: in test_is_left_as_it_is_and_counted
E   assert (None, True) == (1, False)
E     
E     At index 0 diff: None != 1
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_engineering_actor_erasure.py::TestARunUnderWay::test_is_left_as_it_is_and_counted
========================= 1 failed, 1 warning in 0.82s =========================
```

## Green

After `engineering_actors.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_actor_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.80s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_actor_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.79s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_actor_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.77s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Is left as it is and counted.
- **Real path.** The real retention worker's erasure by email (lambda/jobs/retention/person_walks.py, person_fields.py, engineering_actors.py) against moto through its own job rows; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a run under way whose META names the person adds 0 to engineering_runs_under_way (left, but not counted)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 34 as 7.499.00 (at 740b2ee67, tree 1b6b4f4f), the first record of this test. The Break, Red and Green above are this run's.
