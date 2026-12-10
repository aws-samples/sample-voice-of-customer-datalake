---
item: 7.527.00
test: voc-datalake/lambda/shared/test/test_reviewed_run.py::TestTheApply::test_the_sha256_is_compared_in_either_case_on_both_sides[ticket]
digest: 5f7e97d84a5e5f27db8d8c40e5be780884144d26577b82ef409eb02c516adffc
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-j/author
sha: ecf475a6b
tree: 7b539b1bc82e967b38624ea3acf004e3bd66d62a
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M4: the discard's follow-up, the owner's decisions of 2026-12-09 (1 to 3) and its carry's nits.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_reviewed_run.py::TestTheApply::test_the_sha256_is_compared_in_either_case_on_both_sides[ticket]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 38's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ecf475a6b.

## Break

A ticket review compares the reviewed sha256 as typed instead of the one written.

```diff
diff --git a/voc-datalake/scripts/workspaces/reviewed_run.py b/voc-datalake/scripts/workspaces/reviewed_run.py
--- a/voc-datalake/scripts/workspaces/reviewed_run.py
+++ b/voc-datalake/scripts/workspaces/reviewed_run.py
@@ -126,7 +126,7 @@
         basis = required_legal_basis(basis, '--legal-basis')
     except ValueError as error:
         raise ApplyRefused(str(error)) from error
-    return ReviewedApply(report_sha256=written, reviewer=ticket, operator=' '.join(str(operator).split()),
+    return ReviewedApply(report_sha256=str(reviewed_sha256).strip(), reviewer=ticket, operator=' '.join(str(operator).split()),
                          legal_basis=basis)
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_reviewed_run.py F                   [100%]
voc-datalake/lambda/shared/test/test_reviewed_run.py:116: in test_the_sha256_is_compared_in_either_case_on_both_sides
E   AssertionError: assert 'C7874019FE1A...293B3700EDE6D' == 'c7874019fe1a...293b3700ede6d'
E     
E     - c7874019fe1ae104cef085cadbf3fc448c3eb8c660b9302a95d293b3700ede6d
E     + C7874019FE1AE104CEF085CADBF3FC448C3EB8C660B9302A95D293B3700EDE6D
FAILED voc-datalake/lambda/shared/test/test_reviewed_run.py::TestTheApply::test_the_sha256_is_compared_in_either_case_on_both_sides[ticket]
========================= 1 failed, 1 warning in 0.36s =========================
```

## Green

After `reviewed_run.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_reviewed_run.py .                   [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_reviewed_run.py .                   [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_reviewed_run.py .                   [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The sha256 is compared in either case on both sides.
- **Real path.** The real M4 code the test names (the workspace delete job and its sweeps, the discard script, the reviewed run and the ops alarms), driven as its callers drive it, the AWS calls against moto where it makes any; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a ticket review compares the reviewed sha256 as typed instead of the one written), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 38 as 7.527.00 (at ecf475a6b, tree 7b539b1b), the first record of this test. The Break, Red and Green above are this run's.
