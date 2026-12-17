---
item: 7.609.00
test: voc-datalake/lambda/shared/test/test_problem_aggregation.py::test_a_score_stored_as_text_counts_as_its_number[text]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_problem_aggregation.py::test_a_score_stored_as_text_counts_as_its_number[text]'
```



## Break

Problem Analysis's _score no longer reads a score stored as text (the parse dropped, so text counts as 0 again).

```diff
diff --git a/voc-datalake/lambda/shared/problem_aggregation.py b/voc-datalake/lambda/shared/problem_aggregation.py
--- a/voc-datalake/lambda/shared/problem_aggregation.py
+++ b/voc-datalake/lambda/shared/problem_aggregation.py
@@ -149,5 +149,5 @@
     value = item.get('sentiment_score')
     if isinstance(value, (int, float, Decimal)) and not isinstance(value, bool):
         return float(value)
-    parsed = finite_number_in(value)
+    parsed = None  # voc-eval break
     return 0.0 if parsed is None else float(parsed)
```

## Red

```
____________ test_a_score_stored_as_text_counts_as_its_number[text] ____________
<scratch>/voc-datalake/lambda/shared/test/test_problem_aggregation.py:113: in test_a_score_stored_as_text_counts_as_its_number
    assert _late_parcel_average(score) == average
E   AssertionError: assert -0.2 == 0.2
E    +  where -0.2 = _late_parcel_average('0.8')
FAILED <scratch>/voc-datalake/lambda/shared/test/test_problem_aggregation.py::test_a_score_stored_as_text_counts_as_its_number[text]
============================== 1 failed in 1.32s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_problem_aggregation.py::test_a_score_stored_as_text_counts_as_its_number[text]
============================== 1 passed in 1.27s ===============================
```

```
============================== 1 passed in 1.30s ===============================
```

```
============================== 1 passed in 1.27s ===============================
```

## Reasons

- **Tests the item.** A score stored as text counts as its number.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (problem Analysis's _score no longer reads a score stored as text (the parse dropped, so text counts as 0 again)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry at 83655e7cd (7.609.00, voc-mp-d's port 7fa64778a of main's 2bd15f522). The break is one of the four this test was pre-judged on, on main and on the port (GO, 10 of 10).
- **Judged again** by voc-eval2/1 on tree a3f42673 at 4eb4d7caf18563639092f51a545aad77e6f5cd79 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 22:48 split of 7.610.00's records.
