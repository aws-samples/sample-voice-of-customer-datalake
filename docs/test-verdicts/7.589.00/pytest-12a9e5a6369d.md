---
item: 7.589.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py::TestThePersonsState::test_this_run_and_the_audited_runs_of_the_same_hash_and_their_sources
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py::TestThePersonsState::test_this_run_and_the_audited_runs_of_the_same_hash_and_their_sources
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 58's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ad1817090.

## Break

person_state keeps the feature-requests (board) source among the review sources.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/engineering_citations.py b/voc-datalake/lambda/jobs/retention/engineering_citations.py
--- a/voc-datalake/lambda/jobs/retention/engineering_citations.py
+++ b/voc-datalake/lambda/jobs/retention/engineering_citations.py
@@ -60,7 +60,7 @@
     sources = {*(str(source) for source in run.get('erased_sources') or []),
                *(str(source) for row in theirs if isinstance(row.get('erased_sources'), list)
                  for source in row['erased_sources'] if isinstance(source, str))}
-    sources.discard(FEATURE_REQUESTS_SOURCE)
+    sources.discard(FEATURE_REQUESTS_SOURCE + '#')  # voc-eval break
     if len(runs) > MAX_RUNS or len(sources) > engineering_lineage.MAX_CARRIED_SOURCES:
         raise RuntimeError('The address has more erasures or sources than one erasure carries')
     return {'runs': sorted(runs), 'sources': sorted(sources)}
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py F  [100%]
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py:350: in test_this_run_and_the_audited_runs_of_the_same_hash_and_their_sources
E   AssertionError: assert {'runs': ['r_...ests', 'web']} == {'runs': ['r_...'csv', 'web']}
E     
E     Omitting 1 identical items, use -vv to show
E     Differing items:
E     {'sources': ['csv', 'feature_requests', 'web']} != {'sources': ['csv', 'web']}
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py::TestThePersonsState::test_this_run_and_the_audited_runs_of_the_same_hash_and_their_sources
========================= 1 failed, 1 warning in 0.57s =========================
```

## Green

After `engineering_citations.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py .  [100%]
========================= 1 passed, 1 warning in 0.54s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py .  [100%]
========================= 1 passed, 1 warning in 0.55s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py .  [100%]
========================= 1 passed, 1 warning in 0.58s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** This run and the audited runs of the same hash and their sources.
- **Real path.** The real retention handler's engineering phases (lambda/jobs/retention/engineering_actors.py, engineering_citations.py, engineering_lineage.py, board_ballots.py) run over moto's tables and bucket, and M2's own script; only the clock and the directory are stand-ins.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (person_state keeps the feature-requests (board) source among the review sources), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 58 as 7.589.00 (at ad1817090 with its staged landing fix, tree 87e705c5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on 6345dfc4f, 7af58d4a7 and 93b3aaf01 (as 7.606.00, working), on this same break.
