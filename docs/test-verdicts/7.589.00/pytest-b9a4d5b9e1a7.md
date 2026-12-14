---
item: 7.589.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py::test_the_email_field_is_the_boards_one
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py::test_the_email_field_is_the_boards_one
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 58's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ad1817090.

## Break

the erasure-by-email field engineering_lineage reads (runs.py EMAIL_FIELD, its one home) drifts from boards.py's. (Refitted at train 59, on bfc3132ef, where the code under the old break moved: The erasure-by-email field engineering_lineage reads (runs.py EMAIL_FIELD) drifts from boards.py's ERASE_FIELD.)

```diff
--- a/voc-datalake/lambda/jobs/retention/runs.py
+++ b/voc-datalake/lambda/jobs/retention/runs.py
@@ -143,1 +143,1 @@
-EMAIL_FIELD: Final = 'email'
+EMAIL_FIELD: Final = 'e-mail'  # voc-eval2 break
```

## Red

```
____________________ test_the_email_field_is_the_boards_one ____________________
<scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py:399: in test_the_email_field_is_the_boards_one
    assert engineering_lineage.EMAIL_FIELD == boards.ERASE_FIELD
E   AssertionError: assert 'e-mail' == 'email'
E     
E     - email
E     + e-mail
E     ?  +
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py::test_the_email_field_is_the_boards_one
============================== 1 failed in 0.22s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py::test_the_email_field_is_the_boards_one
============================== 1 passed in 0.18s ===============================
```

```
============================== 1 passed in 0.19s ===============================
```

```
============================== 1 passed in 0.39s ===============================
```

## Reasons

- **Tests the item.** The email field is the boards one.
- **Real path.** The real retention handler's engineering phases (lambda/jobs/retention/engineering_actors.py, engineering_citations.py, engineering_lineage.py, board_ballots.py) run over moto's tables and bucket, and M2's own script; only the clock and the directory are stand-ins.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the erasure-by-email field engineering_lineage reads (runs.py EMAIL_FIELD, its one home) drifts from boards.py's), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 58 as 7.589.00 (at ad1817090 with its staged landing fix, tree 87e705c5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on 6345dfc4f, 7af58d4a7 and 93b3aaf01 (as 7.606.00, working), on this same break.
- **Re-recorded** by voc-eval2/1 at bfc3132ef as 7.589.00, taken for voc-eval/248 (voc-lead's 01:23 (12-14), which gave voc-eval2 the moved verdicts in the files 7.593.00 touches): a later carry or train 59's 7.593.00 edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 72d3a5c6 at bfc3132ef (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
