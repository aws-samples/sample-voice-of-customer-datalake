---
item: 7.610.00
test: voc-datalake/lambda/shared/test/test_problem_aggregation.py::test_two_scores_at_float_max_never_make_the_average_infinite
digest: 4c6d2232e83e0cc7d270d26c18f8be9f35d2cae7ffae54fd78243d764a9daaca
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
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

M3 on b- and the owner's follow-ups: M3's applied run no longer refuses under its own freeze, and a failed retention run names its error; M1 refuses while voc-projects' TTL is off, without ever closi…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_problem_aggregation.py::test_two_scores_at_float_max_never_make_the_average_infinite
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's 4eb4d7caf18563639092f51a545aad77e6f5cd79 (tree a3f42673), the gate's own pinned command. The author's tree was not edited.

## Break

a score of text past the float range taken In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/problem_aggregation.py
+++ b/voc-datalake/lambda/shared/problem_aggregation.py
@@ -152,1 +152,1 @@
-    parsed = finite_number_in(value)
+    parsed = Decimal(value) if isinstance(value, str) else finite_number_in(value)
```

## Red

```
_________ test_two_scores_at_float_max_never_make_the_average_infinite _________
<scratch>/voc-datalake/lambda/shared/test/test_problem_aggregation.py:130: in test_two_scores_at_float_max_never_make_the_average_infinite
    assert problem['avg_sentiment'] == 0.0
E   assert inf == 0.0
FAILED <scratch>/voc-datalake/lambda/shared/test/test_problem_aggregation.py::test_two_scores_at_float_max_never_make_the_average_infinite
============================== 1 failed in 1.23s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_problem_aggregation.py::test_two_scores_at_float_max_never_make_the_average_infinite
============================== 1 passed in 1.21s ===============================
```

```
============================== 1 passed in 1.23s ===============================
```

```
============================== 1 passed in 1.26s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.610.00's's rules, the one the break above breaks (a score of text past the float range taken).
- **real_path**: it drives the product's own code (problem_aggregation.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion:  (assert inf == 0.0)
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
