---
item: 7.617.00
test: voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_rows_of_another_model_are_left_out
digest: 8afbe9618245b011e3892a0d1cfd87efeea97e84650dc628855d093c2b6f64a6
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e
sha: 243444ff4
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item



## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_rows_of_another_model_are_left_out
```



## Break

`False` made `True` (line 317).

```diff
diff --git a/voc-datalake/lambda/custom_resources/fable_price/fable_price.py b/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
--- a/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
+++ b/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
@@ -314,7 +314,7 @@
     kept row off its shape (``_price``, ``PUBLISHED``) is ``ReadFailed`` (``lasting``); nothing is half read."""
     parts: dict[str, str] = {}
     published = ''
-    seen = False
+    seen = True
     for text in rows:
         row, attributes = _row(text)
         if attributes.get('model') != model_name:
```

## Red

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py F          [100%]
voc-datalake/lambda/custom_resources/test/test_fable_price.py:203: in test_rows_of_another_model_are_left_out
E   AssertionError: Regex pattern did not match.
E     Expected regex: 'no Price List rows for Claude Fable 5\\.2 in us-west-2'
E     Actual message: 'no global standard input or output row for Claude Fable 5.2 in us-west-2'
FAILED voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_rows_of_another_model_are_left_out
========================= 1 failed, 1 warning in 0.30s =========================
```

## Green

After `fable_price.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py .          [100%]
========================= 1 passed, 1 warning in 0.23s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py .          [100%]
========================= 1 passed, 1 warning in 0.23s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py .          [100%]
========================= 1 passed, 1 warning in 0.23s =========================
```

## Reasons

- **Tests the item.** Rows of another model are left out.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (`False` made `True` (line 317)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-e's Fable price read, pre-judged GO at 14:34) at 243444ff4 with 7.617.00's tree.
