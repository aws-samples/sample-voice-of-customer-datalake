---
item: 7.617.00
test: voc-datalake/lambda/engineering/test/test_readiness_fable_price.py::test_a_failed_read_warns_and_says_the_last_good_one_is_kept
digest: a1074c2b2cbc6ec9600e84361fce3431453f8d4c632746e121ae2122a39998d2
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/test/test_readiness_fable_price.py::test_a_failed_read_warns_and_says_the_last_good_one_is_kept
```



## Break

The runtime ignores the deploy's read.

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/caps.py b/voc-datalake/lambda/engineering/runtime/caps.py
--- a/voc-datalake/lambda/engineering/runtime/caps.py
+++ b/voc-datalake/lambda/engineering/runtime/caps.py
@@ -339,7 +339,7 @@
     (the operator's price wins). A read off its shape is left out with a warning, never refused: a price read never
     stops a run."""
     prices = dict(DEFAULT_TOKEN_PRICES)
-    found = _read_once(read)
+    found = None  # voc-eval break
     for model, parts in (found.prices if found is not None else {}).items():
         if model in prices:
             prices[model] = raised_by(prices[model], parts)
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py F     [100%]
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py:124: in test_a_failed_read_warns_and_says_the_last_good_one_is_kept
E   assert "Fable 5.2's ...llion tokens." == "Fable 5.2's ...llion tokens."
E     
E     Skipping 279 identical leading characters in diff, use -v to show
E     Skipping 47 identical trailing characters in diff, use -v to show
E     - lt: input 9, output 45, cache r
E     ?           ^          ^
E     + lt: input 8, output 40, cache r
E     ?           ^          ^
FAILED voc-datalake/lambda/engineering/test/test_readiness_fable_price.py::test_a_failed_read_warns_and_says_the_last_good_one_is_kept
========================= 1 failed, 1 warning in 0.30s =========================
```

## Green

After `caps.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py .     [100%]
========================= 1 passed, 1 warning in 0.26s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py .     [100%]
========================= 1 passed, 1 warning in 0.27s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py .     [100%]
========================= 1 passed, 1 warning in 0.26s =========================
```

## Reasons

- **Tests the item.** A failed read warns and says the last good one is kept.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the runtime ignores the deploy's read), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-e's Fable price read, pre-judged GO at 14:34) at 243444ff4 with 7.617.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
