---
item: 7.617.00
test: voc-datalake/lambda/engineering/test/test_readiness_fable_price.py::test_a_read_that_holds_no_fable_price_passes_saying_so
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/test/test_readiness_fable_price.py::test_a_read_that_holds_no_fable_price_passes_saying_so
```



## Break

`in` made `not in` (line 1200).

```diff
diff --git a/voc-datalake/lambda/engineering/readiness.py b/voc-datalake/lambda/engineering/readiness.py
--- a/voc-datalake/lambda/engineering/readiness.py
+++ b/voc-datalake/lambda/engineering/readiness.py
@@ -1239,7 +1239,7 @@
     if not read.prices.get(model):
         # (a good read that holds no Fable price: only a hand edit that keeps the shape; as the row's pass says it)
         return Check('fable_price', 'pass', f"Fable 5.2 is priced at the release's default ({_price_said(priced)}): "
-                     f'the Price List read in {read.region} (published {read.published}) holds no Fable 5.2 price.',
+                     f'the Price List read not in {read.region} (published {read.published}) holds no Fable 5.2 price.',
                      '', MODELS_DOCS)
     default = DEFAULT_TOKEN_PRICES[model]
     above = [name for name, _ in _PART_SAID if getattr(priced, name) > getattr(default, name)]
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py F     [100%]
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py:84: in test_a_read_that_holds_no_fable_price_passes_saying_so
E   AssertionError: assert 'Fable 5.2 is...le 5.2 price.' == 'Fable 5.2 is...le 5.2 price.'
E     
E     Skipping 132 identical leading characters in diff, use -v to show
E     - List read in us-west-2 (published 2026-12-18T21:30:14Z) holds no Fable 5.2 price.
E     + List read not in us-west-2 (published 2026-12-18T21:30:14Z) holds no Fable 5.2 price.
E     ?           ++++
FAILED voc-datalake/lambda/engineering/test/test_readiness_fable_price.py::test_a_read_that_holds_no_fable_price_passes_saying_so
========================= 1 failed, 1 warning in 0.34s =========================
```

## Green

After `readiness.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py .     [100%]
========================= 1 passed, 1 warning in 0.28s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py .     [100%]
========================= 1 passed, 1 warning in 0.27s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py .     [100%]
========================= 1 passed, 1 warning in 0.30s =========================
```

## Reasons

- **Tests the item.** A read that holds no fable price passes saying so.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (`in` made `not in` (line 1200)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-e's Fable price read, pre-judged GO at 14:34) at 243444ff4 with 7.617.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
