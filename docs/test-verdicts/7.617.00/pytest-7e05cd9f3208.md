---
item: 7.617.00
test: voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_a_failed_call_never_fails_the_deploy[denied]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_a_failed_call_never_fails_the_deploy[denied]'
```



## Break

A failed read fails the deploy.

```diff
diff --git a/voc-datalake/lambda/custom_resources/fable_price/fable_price.py b/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
--- a/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
+++ b/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
@@ -418,7 +418,7 @@
         parts, published = _read(make_pricing, time_left, region=region, partition=partition,
                                  model_name=READS[model_id])
     except Exception as error:  # noqa: BLE001 - recorded, never a failed deploy (voc-lead, 12-18)
-        failed = error if isinstance(error, ReadFailed) else ReadFailed(type(error).__name__)
+        raise  # voc-eval break
         kept, published = last_good(make_ssm, record_parameter, model_id)
         logger.warning('Fable price not read in %s (%s): %s', region, failed.why,
                        'the last good read is kept' if kept else 'no good read is kept')
```

## Red

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py F          [100%]
voc-datalake/lambda/custom_resources/test/test_fable_price.py:82: in get_products
E   custom_resources.test.test_fable_price.AwsError: An error occurred (AccessDeniedException)
voc-datalake/lambda/custom_resources/test/test_fable_price.py:122: in _deployed
voc-datalake/lambda/custom_resources/fable_price/fable_price.py:457: in handler
voc-datalake/lambda/custom_resources/fable_price/fable_price.py:465: in _answer
voc-datalake/lambda/custom_resources/fable_price/fable_price.py:418: in read_record
voc-datalake/lambda/custom_resources/fable_price/fable_price.py:409: in _read
voc-datalake/lambda/custom_resources/fable_price/fable_price.py:211: in fetch
E   custom_resources.fable_price.fable_price.ReadFailed: GetProducts: AccessDeniedException
voc-datalake/lambda/custom_resources/test/test_fable_price.py:366: in test_a_failed_call_never_fails_the_deploy
voc-datalake/lambda/custom_resources/test/test_fable_price.py:144: in _run
voc-datalake/lambda/custom_resources/test/test_fable_price.py:130: in _handled
voc-datalake/lambda/custom_resources/test/test_fable_price.py:124: in _deployed
E   Failed: a failed deploy: ReadFailed('GetProducts: AccessDeniedException')
FAILED voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_a_failed_call_never_fails_the_deploy[denied]
========================= 1 failed, 1 warning in 0.28s =========================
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

- **Tests the item.** A failed call never fails the deploy.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break ('failed' made 'voc-eval' (line 111)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-e's Fable price read, pre-judged GO at 14:34) at 243444ff4 with 7.617.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 at 243444ff4 with 7.617.00's tree, on the break voc-eval's 14:34 owed it: the read's failure made a raise. voc-mp-e's follow-up (12-19 21:24) calls the handler through the test file's own `_deployed`, so the failed deploy is red at its `pytest.fail('a failed deploy: …')`, the test's own explicit failure.
