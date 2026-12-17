---
item: 7.609.00
test: voc-datalake/lambda/shared/test/test_problem_aggregation.py::test_a_score_no_n_could_hold_counts_as_zero_as_before[words]
digest: 4c6d2232e83e0cc7d270d26c18f8be9f35d2cae7ffae54fd78243d764a9daaca
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d
sha: 4eb4d7caf18563639092f51a545aad77e6f5cd79
tree: a3f426734f65a15a44601bb0b34ac19cccb45081
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Problem Analysis counted a sentiment score stored as text as 0 (main's 7.09.02, ported): a row a replay stored before 7.602.00 holds sentiment_score as S (#600), and GET /feedback/problems averaged i…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_problem_aggregation.py::test_a_score_no_n_could_hold_counts_as_zero_as_before[words]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's 4eb4d7caf18563639092f51a545aad77e6f5cd79 (tree a3f42673), the gate's own pinned command. The author's tree was not edited.

## Break

a score no N could hold counted as -1, not 0 In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/problem_aggregation.py
+++ b/voc-datalake/lambda/shared/problem_aggregation.py
@@ -153,1 +153,1 @@
-    return 0.0 if parsed is None else float(parsed)
+    return -1.0 if parsed is None else float(parsed)
```

## Red

```
_________ test_a_score_no_n_could_hold_counts_as_zero_as_before[words] _________
<scratch>/voc-datalake/lambda/shared/test/test_problem_aggregation.py:124: in test_a_score_no_n_could_hold_counts_as_zero_as_before
    assert _late_parcel_average(score) == -0.2
E   AssertionError: assert -0.7 == -0.2
E    +  where -0.7 = _late_parcel_average('n/a')
FAILED <scratch>/voc-datalake/lambda/shared/test/test_problem_aggregation.py::test_a_score_no_n_could_hold_counts_as_zero_as_before[words]
============================== 1 failed in 1.24s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_problem_aggregation.py::test_a_score_no_n_could_hold_counts_as_zero_as_before[words]
============================== 1 passed in 1.21s ===============================
```

```
============================== 1 passed in 1.26s ===============================
```

```
============================== 1 passed in 1.22s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.609.00's's rules, the one the break above breaks (a score no N could hold counted as -1, not 0).
- **real_path**: it drives the product's own code (problem_aggregation.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion:  (AssertionError: assert -0.7 == -0.2)
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
