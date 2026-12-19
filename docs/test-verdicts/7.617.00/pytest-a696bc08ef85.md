---
item: 7.617.00
test: voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_the_notice_says_the_figures_read_and_leaves_what_is_counted_to_readiness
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_the_notice_says_the_figures_read_and_leaves_what_is_counted_to_readiness
```



## Break

'prices' made 'voc-eval' (line 395).

```diff
diff --git a/voc-datalake/lambda/custom_resources/fable_price/fable_price.py b/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
--- a/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
+++ b/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
@@ -392,7 +392,7 @@
 
 def notice(record: Mapping[str, Any], model_id: str) -> str:
     """The deploy output's sentence: what was read, or why not and the last read kept, then ``COUNTED``."""
-    parts = record.get('prices', {}).get(model_id, {})
+    parts = record.get('voc-eval', {}).get(model_id, {})
     region, published = record.get('region', ''), record.get('published', '')
     if record.get('status') == READ:
         return f"Read Fable 5.2's Price List price in {region} (published {published}): {_parts_said(parts)}. {COUNTED}"
```

## Red

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py F          [100%]
voc-datalake/lambda/custom_resources/test/test_fable_price.py:442: in test_the_notice_says_the_figures_read_and_leaves_what_is_counted_to_readiness
E   assert 'Read Fable 5...thing, to do.' == 'Read Fable 5...thing, to do.'
E     
E     Skipping 71 identical leading characters in diff, use -v to show
E     - :30:14Z): input 7.5, output 44, cache read 0.2, cache write 10 USD per million tokens. Readiness's "Fable 5.2 price" check (in each automation's Set up drawer, under "Before it can run") says what the runtime prices Fable 5.2 at and what, if anything, to do.
E     ?           ----------------------------------------------------
E     + :30:14Z):  USD per million tokens. Readiness's "Fable 5.2 price" check (in each automation's Set up drawer, under "Before it can run") says what the runtime prices Fable 5.2 at and what, if anything, to do.
FAILED voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_the_notice_says_the_figures_read_and_leaves_what_is_counted_to_readiness
========================= 1 failed, 1 warning in 0.27s =========================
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
========================= 1 passed, 1 warning in 0.22s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py .          [100%]
========================= 1 passed, 1 warning in 0.24s =========================
```

## Reasons

- **Tests the item.** The notice says the figures read and leaves what is counted to readiness.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break ('prices' made 'voc-eval' (line 395)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-e's Fable price read, pre-judged GO at 14:34) at 243444ff4 with 7.617.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
