---
item: 7.589.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py::TestARunCitingThePersonsReviews::test_a_run_under_way_citing_it_is_counted_kept_and_reached_by_a_rerun_once_ended
digest: a421757c4ac41a2eae8e6927c37a5f4ec290a6ec2d8307b747d2cf0b1b10275d
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The engineering bucket's erasure, part B (the owner's "Build it first"; the Mac's answer Q3 of 2026-12-13: an issue's text and its authors' logins are reached through an erased review id; TENETS.md D…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py::TestARunCitingThePersonsReviews::test_a_run_under_way_citing_it_is_counted_kept_and_reached_by_a_rerun_once_ended
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 58's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ad1817090.

## Break

A run still under way that cites the person is skipped without being counted, so the job reads complete.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/engineering_actors.py b/voc-datalake/lambda/jobs/retention/engineering_actors.py
--- a/voc-datalake/lambda/jobs/retention/engineering_actors.py
+++ b/voc-datalake/lambda/jobs/retention/engineering_actors.py
@@ -307,8 +307,7 @@
         workspaces.count(run, ENGINEERING_RUNS_UNDER_WAY_COUNTER)
         return _next_run(part)
     citing, part = _cited(run, tables, part, meta)
-    if citing:
-        workspaces.count(run, ENGINEERING_RUNS_UNDER_WAY_COUNTER)
+    if citing:  # voc-eval break
         return _next_run(part)
     return {**part, 'stage': 1, 'at': None, _LIVE: True, _MODE: DETECT} if people else _next_run(part)
 
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py F  [100%]
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py:162: in test_a_run_under_way_citing_it_is_counted_kept_and_reached_by_a_rerun_once_ended
E   assert (None, True) == (1, False)
E     
E     At index 0 diff: None != 1
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py::TestARunCitingThePersonsReviews::test_a_run_under_way_citing_it_is_counted_kept_and_reached_by_a_rerun_once_ended
========================= 1 failed, 1 warning in 0.73s =========================
```

## Green

After `engineering_actors.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py .  [100%]
========================= 1 passed, 1 warning in 0.84s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py .  [100%]
========================= 1 passed, 1 warning in 0.81s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py .  [100%]
========================= 1 passed, 1 warning in 0.80s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A run under way citing it is counted kept and reached by a rerun once ended.
- **Real path.** The real retention handler's engineering phases (lambda/jobs/retention/engineering_actors.py, engineering_citations.py, engineering_lineage.py, board_ballots.py) run over moto's tables and bucket, and M2's own script; only the clock and the directory are stand-ins.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a run still under way that cites the person is skipped without being counted, so the job reads complete), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 58 as 7.589.00 (at ad1817090 with its staged landing fix, tree 87e705c5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on 6345dfc4f, 7af58d4a7 and 93b3aaf01 (as 7.606.00, working), on this same break.
