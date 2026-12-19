---
item: 7.617.00
test: voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_the_request_is_the_service_the_region_the_model_and_on_demand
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_the_request_is_the_service_the_region_the_model_and_on_demand
```



## Break

'Type' made 'voc-eval' (line 199).

```diff
diff --git a/voc-datalake/lambda/custom_resources/fable_price/fable_price.py b/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
--- a/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
+++ b/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
@@ -196,7 +196,7 @@
     """The Price List's rows for ``model_name`` in ``region`` (each a JSON string, as the API answers), at most
     ``MAX_PAGES`` pages, each started only with ``NEEDS_SECONDS`` left (``time_left``); a failed call is
     ``ReadFailed`` (its AWS code, else its type), as are a page off its shape, more pages and the time running out."""
-    filters = [{'Type': 'TERM_MATCH', 'Field': field, 'Value': value}
+    filters = [{'voc-eval': 'TERM_MATCH', 'Field': field, 'Value': value}
                for field, value in (('regionCode', region), ('model', model_name), ('feature', FEATURE))]
     rows: list[str] = []
     token = ''
```

## Red

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py F          [100%]
voc-datalake/lambda/custom_resources/test/test_fable_price.py:464: in test_the_request_is_the_service_the_region_the_model_and_on_demand
E   AssertionError: assert [{'ServiceCod...esults': 100}] == [{'ServiceCod...Inference'}]}]
E     
E     At index 0 diff: {'ServiceCode': 'AmazonBedrockFoundationModels', 'FormatVersion': 'aws_v1', 'Filters': [{'voc-eval': 'TERM_MATCH', 'Field': 'regionCode', 'Value': 'us-west-2'}, {'voc-eval': 'TERM_MATCH', 'Field': 'model', 'Value': 'Claude Fable 5.2'}, {'voc-eval': 'TERM_MATCH', 'Field': 'feature', 'Value': 'On-demand Inference'}], 'MaxResults': 100} != {'ServiceCode': 'AmazonBedrockFoundati
E     
E     ...Full output truncated, use '-vv' to show
FAILED voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_the_request_is_the_service_the_region_the_model_and_on_demand
========================= 1 failed, 1 warning in 0.29s =========================
```

## Green

After `fable_price.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py .          [100%]
========================= 1 passed, 1 warning in 0.22s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py .          [100%]
========================= 1 passed, 1 warning in 0.22s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py .          [100%]
========================= 1 passed, 1 warning in 0.22s =========================
```

## Reasons

- **Tests the item.** The request is the service the region the model and on demand.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break ('Type' made 'voc-eval' (line 199)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-e's Fable price read, pre-judged GO at 14:34) at 243444ff4 with 7.617.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
