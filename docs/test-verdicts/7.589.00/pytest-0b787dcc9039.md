---
item: 7.589.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py::TestARunCitingThePersonsReviews::test_a_cited_parent_whose_child_is_under_way_keeps_its_ids_for_the_rerun
digest: e3af5c8b578af075ec5db922bfcdf4eb35bc5a10b3aed74c4777b49fc152beaf
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: bfc3132ef
tree: 72d3a5c65a37805eadef251570697252825fe939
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py::TestARunCitingThePersonsReviews::test_a_cited_parent_whose_child_is_under_way_keeps_its_ids_for_the_rerun
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 58's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ad1817090.

## Break

A run reached by a citation alone whose child is under way goes to the next run before the held check, uncounted.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/engineering_actors.py b/voc-datalake/lambda/jobs/retention/engineering_actors.py
--- a/voc-datalake/lambda/jobs/retention/engineering_actors.py
+++ b/voc-datalake/lambda/jobs/retention/engineering_actors.py
@@ -400,7 +400,7 @@
         # this run's steering: they are read again just before the clear, and a new one's seeds go first (one already
         # walked lists nothing more).
         return {**part, REACHED_OBJECTS: {**state, 'children': False, 'from': None, _RELISTED: True}}
-    if state['held']:
+    if state['held'] and people:  # voc-eval break
         # (one reached by a citation alone keeps the ids that reach it: the erasure is not complete, so no lineage
         # pass takes them, engineering_lineage.py ``_unsettled``)
         workspaces.count(run, ENGINEERING_RUNS_HELD_COUNTER)
```

## Red

```
E   assert (None, None, True) == (1, None, False)
E     
E     At index 0 diff: None != 1
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py::TestARunCitingThePersonsReviews::test_a_cited_parent_whose_child_is_under_way_keeps_its_ids_for_the_rerun
============================== 1 failed in 0.67s ===============================
```

(The assertion lines first above are from a rerun of the same break with `--tb=short`, the excerpt having left them out: red at the test's own assert.)

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py::TestARunCitingThePersonsReviews::test_a_cited_parent_whose_child_is_under_way_keeps_its_ids_for_the_rerun
============================== 1 passed in 0.79s ===============================
```

```
============================== 1 passed in 0.78s ===============================
```

```
============================== 1 passed in 0.77s ===============================
```

## Reasons

- **Tests the item.** A cited parent whose child is under way keeps its ids for the rerun.
- **Real path.** The real retention handler's engineering phases (lambda/jobs/retention/engineering_actors.py, engineering_citations.py, engineering_lineage.py, board_ballots.py) run over moto's tables and bucket, and M2's own script; only the clock and the directory are stand-ins.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a run reached by a citation alone whose child is under way goes to the next run before the held check, uncounted), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 58 as 7.589.00 (at ad1817090 with its staged landing fix, tree 87e705c5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on 6345dfc4f, 7af58d4a7 and 93b3aaf01 (as 7.606.00, working), on this same break.
- **Re-recorded** by voc-eval2/1 at bfc3132ef as 7.589.00, taken for voc-eval/248 (voc-lead's 01:23 (12-14), which gave voc-eval2 the moved verdicts in the files 7.593.00 touches): a later carry or train 59's 7.593.00 edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 72d3a5c6 at bfc3132ef (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
