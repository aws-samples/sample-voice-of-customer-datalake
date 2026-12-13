---
item: 7.589.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py::TestARunCitingThePersonsReviews::test_an_address_the_guard_refuses_still_reaches_the_runs_citing_its_reviews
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py::TestARunCitingThePersonsReviews::test_an_address_the_guard_refuses_still_reaches_the_runs_citing_its_reviews
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 58's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ad1817090.

## Break

Part B's change for an address the guard refuses is undone: the phase ends at once, read as walked, without the citations walk.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/board_ballots.py b/voc-datalake/lambda/jobs/retention/board_ballots.py
--- a/voc-datalake/lambda/jobs/retention/board_ballots.py
+++ b/voc-datalake/lambda/jobs/retention/board_ballots.py
@@ -215,6 +215,9 @@
         if not cursor:
             # An address no account can hold (``guard_address`` refused it) has no person to resolve, but its reviews
             # were erased all the same (7.589.00): like an address no account holds, below.
+            if self._address is None:  # voc-eval break
+                self._run[BOARD_BALLOTS_WALKED] = True  # voc-eval break
+                return None  # voc-eval break
             people, labels, usernames = self._resolve() if self._address is not None else ([], [], [])
             if not people:
                 return self._cited_only_start(only)
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py F  [100%]
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py:305: in test_an_address_the_guard_refuses_still_reaches_the_runs_citing_its_reviews
E   AssertionError: assert ('completed', 'kept', []) == ('completed', 'reached', [])
E     
E     At index 1 diff: 'kept' != 'reached'
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py::TestARunCitingThePersonsReviews::test_an_address_the_guard_refuses_still_reaches_the_runs_citing_its_reviews
========================= 1 failed, 1 warning in 0.71s =========================
```

## Green

After `board_ballots.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py .  [100%]
========================= 1 passed, 1 warning in 0.69s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py .  [100%]
========================= 1 passed, 1 warning in 0.70s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py .  [100%]
========================= 1 passed, 1 warning in 0.69s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** An address the guard refuses still reaches the runs citing its reviews.
- **Real path.** The real retention handler's engineering phases (lambda/jobs/retention/engineering_actors.py, engineering_citations.py, engineering_lineage.py, board_ballots.py) run over moto's tables and bucket, and M2's own script; only the clock and the directory are stand-ins.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (part B's change for an address the guard refuses is undone: the phase ends at once, read as walked, without the citations walk), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 58 as 7.589.00 (at ad1817090 with its staged landing fix, tree 87e705c5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on 6345dfc4f, 7af58d4a7 and 93b3aaf01 (as 7.606.00, working), on this same break.
