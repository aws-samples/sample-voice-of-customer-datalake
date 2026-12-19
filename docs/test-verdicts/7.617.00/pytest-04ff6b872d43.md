---
item: 7.617.00
test: voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_no_page_starts_without_the_time_for_it_and_the_records_read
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_no_page_starts_without_the_time_for_it_and_the_records_read
```



## Break

A page is asked for with too little time left.

```diff
diff --git a/voc-datalake/lambda/custom_resources/fable_price/fable_price.py b/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
--- a/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
+++ b/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
@@ -201,7 +201,7 @@
     rows: list[str] = []
     token = ''
     for page_number in range(1, MAX_PAGES + 1):
-        if time_left() < NEEDS_SECONDS:
+        if False:  # voc-eval break
             raise ReadFailed(f'the run had too little time left for page {page_number} of the Price List read')
         request: dict[str, Any] = {'ServiceCode': SERVICE_CODE, 'FormatVersion': 'aws_v1', 'Filters': filters,
                                    'MaxResults': PAGE_SIZE, **({'NextToken': token} if token else {})}
```

## Red

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py F          [100%]
voc-datalake/lambda/custom_resources/test/test_fable_price.py:670: in test_no_page_starts_without_the_time_for_it_and_the_records_read
E   AssertionError: assert 2 == 1
E    +  where 2 = len([{'ServiceCode': 'AmazonBedrockFoundationModels', 'FormatVersion': 'aws_v1', 'Filters': [{'Type': 'TERM_MATCH', 'Field...aude Fable 5.2'}, {'Type': 'TERM_MATCH', 'Field': 'feature', 'Value': 'On-demand Inference'}], 'MaxResults': 100, ...}])
E    +    where [{'ServiceCode': 'AmazonBedrockFoundationModels', 'FormatVersion': 'aws_v1', 'Filters': [{'Type': 'TERM_MATCH', 'Field...aude Fable 5.2'}, {'Type': 'TERM_MATCH', 'Field': 'feature', 'Value': 'On-demand Inference'}], 'MaxResults': 100, ...}] = <custom_resources.test.test_fable_price.FakePricing object at 0xf6e7b0592900>.calls
FAILED voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_no_page_starts_without_the_time_for_it_and_the_records_read
========================= 1 failed, 1 warning in 0.26s =========================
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
========================= 1 passed, 1 warning in 0.23s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py .          [100%]
========================= 1 passed, 1 warning in 0.21s =========================
```

## Reasons

- **Tests the item.** No page starts without the time for it and the records read.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a page is asked for with too little time left), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-e's Fable price read, pre-judged GO at 14:34) at 243444ff4 with 7.617.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
