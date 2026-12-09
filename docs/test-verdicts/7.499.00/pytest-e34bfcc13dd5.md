---
item: 7.499.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_actor_erasure.py::TestARunUnderWay::test_once_it_ends_a_rerun_reaches_it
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_engineering_actor_erasure.py::TestARunUnderWay::test_once_it_ends_a_rerun_reaches_it
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 34's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 740b2ee67.

## Break

a run that ended 'done' is still treated as under way: the rerun counts it again and rewrites nothing

```diff
diff --git a/voc-datalake/lambda/jobs/retention/engineering_actors.py b/voc-datalake/lambda/jobs/retention/engineering_actors.py
--- a/voc-datalake/lambda/jobs/retention/engineering_actors.py
+++ b/voc-datalake/lambda/jobs/retention/engineering_actors.py
@@ -193,7 +193,7 @@
         if not rows:
             return following_run   # (listed, but no META: nothing of it to reach)
         meta = rows[0]
-        if meta.get('status') not in ENDED:
+        if meta.get('status') not in ENDED or meta.get('status') == 'done':  # voc-eval break
             # (7.500.00) Read, never written: counted once it names the person, its META first.
             if _names(meta, META_PATHS, people):
                 workspaces.count(run, ENGINEERING_RUNS_UNDER_WAY_COUNTER)
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_actor_erasure.py F [100%]
voc-datalake/lambda/jobs/retention/test/test_engineering_actor_erasure.py:243: in test_once_it_ends_a_rerun_reaches_it
E   AssertionError: assert [('META', 'st...c5', 'actor')] == []
E     
E     Left contains 3 more items, first extra item: ('META', 'started_by')
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_engineering_actor_erasure.py::TestARunUnderWay::test_once_it_ends_a_rerun_reaches_it
========================= 1 failed, 1 warning in 0.92s =========================
```

## Green

After `engineering_actors.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_actor_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.89s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_actor_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.88s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_actor_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.92s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Once it ends a rerun reaches it.
- **Real path.** The real retention worker's erasure by email (lambda/jobs/retention/person_walks.py, person_fields.py, engineering_actors.py) against moto through its own job rows; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a run that ended 'done' is still treated as under way: the rerun counts it again and rewrites nothing), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 34 as 7.499.00 (at 740b2ee67, tree 1b6b4f4f), the first record of this test. The Break, Red and Green above are this run's.
