---
item: 7.617.00
test: voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_rows_of_another_model_are_left_out[suffixed]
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

A workspace's product agents run in it, each run reading its own workspace and acting as its owner, woken by a registry of the workspaces with an agent on. Fable 5.2's price is read from the AWS Pric…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_rows_of_another_model_are_left_out[suffixed]'
```



## Break

A model whose name only starts with Fable 5.2's is read as Fable 5.2.

```diff
diff --git a/voc-datalake/lambda/custom_resources/fable_price/fable_price.py b/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
--- a/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
+++ b/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
@@ -317,7 +317,7 @@
     seen = False
     for text in rows:
         row, attributes = _row(text)
-        if attributes.get('model') != model_name:
+        if not str(attributes.get('model', '')).startswith(model_name):  # voc-eval break
             continue
         if attributes.get('regionCode') != region or attributes.get('feature') != FEATURE:
             continue
```

## Red

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py F          [100%]
voc-datalake/lambda/custom_resources/test/test_fable_price.py:224: in test_rows_of_another_model_are_left_out
E   Failed: DID NOT RAISE ReadFailed
FAILED voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_rows_of_another_model_are_left_out[suffixed]
========================= 1 failed, 1 warning in 0.28s =========================
```

## Green

After `fable_price.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py .          [100%]
========================= 1 passed, 1 warning in 0.24s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py .          [100%]
========================= 1 passed, 1 warning in 0.25s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py .          [100%]
========================= 1 passed, 1 warning in 0.24s =========================
```

## Reasons

- **Tests the item.** Rows of another model are left out.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a model whose name only starts with Fable 5.2's is read as Fable 5.2), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-e's price-read follow-up, 12-19 21:24, its parametrised model check) at 243444ff4 with 7.617.00's tree: the suffixed case, the one this break reaches.
