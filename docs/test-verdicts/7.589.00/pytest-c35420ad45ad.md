---
item: 7.589.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py::TestTheLandingFix::test_an_audit_row_without_the_flag_has_no_walk_to_wait_for[before-7.526]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py::TestTheLandingFix::test_an_audit_row_without_the_flag_has_no_walk_to_wait_for[before-7.526]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 58's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ad1817090.

## Break

A row without engineering_runs_complete (before 7.526.00) reads as not complete, as before the fix, so it holds its ids for good.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/engineering_lineage.py b/voc-datalake/lambda/jobs/retention/engineering_lineage.py
--- a/voc-datalake/lambda/jobs/retention/engineering_lineage.py
+++ b/voc-datalake/lambda/jobs/retention/engineering_lineage.py
@@ -200,7 +200,7 @@
     if row.get('source'):
         return False
     value = row.get(ENGINEERING_RUNS_COMPLETE)
-    return value if isinstance(value, bool) else None
+    return value is True  # voc-eval break
 
 
 def engineering_job(run: Mapping[str, Any]) -> bool:
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py F  [100%]
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py:439: in test_an_audit_row_without_the_flag_has_no_walk_to_wait_for
E   AssertionError: assert ['fb_old'] == []
E     
E     Left contains one more item: 'fb_old'
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py::TestTheLandingFix::test_an_audit_row_without_the_flag_has_no_walk_to_wait_for[before-7.526]
========================= 1 failed, 1 warning in 0.72s =========================
```

## Green

After `engineering_lineage.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py .  [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py .  [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py .  [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** An audit row without the flag has no walk to wait for.
- **Real path.** The real retention handler's engineering phases (lambda/jobs/retention/engineering_actors.py, engineering_citations.py, engineering_lineage.py, board_ballots.py) run over moto's tables and bucket, and M2's own script; only the clock and the directory are stand-ins.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a row without engineering_runs_complete (before 7.526.00) reads as not complete, as before the fix, so it holds its ids for good), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 58 as 7.589.00 (at ad1817090 with its staged landing fix, tree 87e705c5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on 6345dfc4f, 7af58d4a7 and 93b3aaf01 (as 7.606.00, working), on this same break.
