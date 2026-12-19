---
item: 7.617.00
test: voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_the_price_is_said_as_readiness_says_it
digest: d0b7a9b2ee0516cfd608dd52357967f63d501cb4e4d5496fb1d1b6129a1274b1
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_the_price_is_said_as_readiness_says_it
```



## Break

', ' made 'voc-eval' (line 389).

```diff
diff --git a/voc-datalake/lambda/custom_resources/fable_price/fable_price.py b/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
--- a/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
+++ b/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
@@ -386,7 +386,7 @@
 
 def _parts_said(parts: Mapping[str, str]) -> str:
     """``input 8, output 40, cache read 0.2, cache write 10 USD per million tokens``."""
-    said = ', '.join(f'{PART_SAID[name]} {parts[name]}' for name in PART_SAID if name in parts)
+    said = 'voc-eval'.join(f'{PART_SAID[name]} {parts[name]}' for name in PART_SAID if name in parts)
     return f'{said} USD per million tokens'
```

## Red

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py F          [100%]
voc-datalake/lambda/custom_resources/test/test_fable_price.py:976: in test_the_price_is_said_as_readiness_says_it
E   AssertionError: assert 'input 8voc-e...illion tokens' == 'input 8, out...illion tokens'
E     
E     - input 8, output 40, cache read 0.2, cache write 10 USD per million tokens
E     ?        ^^         ^^              ^^
E     + input 8voc-evaloutput 40voc-evalcache read 0.2voc-evalcache write 10 USD per million tokens
E     ?        ^^^^^^^^         ^^^^^^^^              ^^^^^^^^
FAILED voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_the_price_is_said_as_readiness_says_it
========================= 1 failed, 1 warning in 0.30s =========================
```

## Green

After `fable_price.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py .          [100%]
========================= 1 passed, 1 warning in 0.26s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py .          [100%]
========================= 1 passed, 1 warning in 0.26s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py .          [100%]
========================= 1 passed, 1 warning in 0.27s =========================
```

## Reasons

- **Tests the item.** The price is said as readiness says it.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (', ' made 'voc-eval' (line 389)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-e's Fable price read, pre-judged GO at 14:34) at 243444ff4 with 7.617.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
