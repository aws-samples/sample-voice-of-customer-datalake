---
item: 7.609.00
test: voc-datalake/lambda/shared/test/test_problem_aggregation.py::test_a_score_that_is_not_a_finite_number_counts_as_zero_as_before[words]
digest: f23e7e1ebec81381e8454790707636092d0165073f89a017bf3bea403dd3a61c
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 83655e7cd
tree: 177d05f2612069a3c25e6179e7b70aaeb76dba69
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_problem_aggregation.py::test_a_score_that_is_not_a_finite_number_counts_as_zero_as_before[words]'
```



## Break

_score counts a value that is not a finite number as 1, not 0.

```diff
diff --git a/voc-datalake/lambda/shared/problem_aggregation.py b/voc-datalake/lambda/shared/problem_aggregation.py
--- a/voc-datalake/lambda/shared/problem_aggregation.py
+++ b/voc-datalake/lambda/shared/problem_aggregation.py
@@ -149,7 +149,7 @@
     if isinstance(value, (int, float, Decimal)) and not isinstance(value, bool):
         return float(value)
     parsed = finite_number_in(value)
-    return 0.0 if parsed is None else float(parsed)
+    return 1.0 if parsed is None else float(parsed)  # voc-eval break
 
 
 def _clip(text: str) -> str:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_problem_aggregation.py F            [100%]
voc-datalake/lambda/shared/test/test_problem_aggregation.py:117: in test_a_score_that_is_not_a_finite_number_counts_as_zero_as_before
E   AssertionError: assert 0.3 == -0.2
E    +  where 0.3 = _late_parcel_average('n/a')
FAILED voc-datalake/lambda/shared/test/test_problem_aggregation.py::test_a_score_that_is_not_a_finite_number_counts_as_zero_as_before[words]
========================= 1 failed, 1 warning in 0.34s =========================
```

## Green

After `problem_aggregation.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_problem_aggregation.py .            [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_problem_aggregation.py .            [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_problem_aggregation.py .            [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

## Reasons

- **Tests the item.** A score that is not a finite number counts as zero as before.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (_score counts a value that is not a finite number as 1, not 0), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry at 83655e7cd (7.609.00, voc-mp-d's port 7fa64778a of main's 2bd15f522). The break is one of the four this test was pre-judged on, on main and on the port (GO, 10 of 10).
