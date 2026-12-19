---
item: 7.617.00
test: voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_a_failed_read_logs_whether_a_good_read_is_kept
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_a_failed_read_logs_whether_a_good_read_is_kept
```



## Break

A failed read keeps no last good price.

```diff
diff --git a/voc-datalake/lambda/custom_resources/fable_price/fable_price.py b/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
--- a/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
+++ b/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
@@ -419,7 +419,7 @@
                                  model_name=READS[model_id])
     except Exception as error:  # noqa: BLE001 - recorded, never a failed deploy (voc-lead, 12-18)
         failed = error if isinstance(error, ReadFailed) else ReadFailed(type(error).__name__)
-        kept, published = last_good(make_ssm, record_parameter, model_id)
+        kept, published = {}, ''  # voc-eval break
         logger.warning('Fable price not read in %s (%s): %s', region, failed.why,
                        'the last good read is kept' if kept else 'no good read is kept')
         return {'status': FAILED, 'why': failed.why, 'lasting': failed.lasting, 'region': region,
```

## Red

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py F          [100%]
voc-datalake/lambda/custom_resources/test/test_fable_price.py:388: in test_a_failed_read_logs_whether_a_good_read_is_kept
E   AssertionError: assert 'Fable price not read in us-west-2 (GetProducts: ThrottlingException): the last good read is kept' in 'WARNING  root:fable_price.py:423 Fable price not read in us-west-2 (GetProducts: ThrottlingException): no good read is kept\n'
E    +  where 'WARNING  root:fable_price.py:423 Fable price not read in us-west-2 (GetProducts: ThrottlingException): no good read is kept\n' = <_pytest.logging.LogCaptureFixture object at 0xfec15667aba0>.text
FAILED voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_a_failed_read_logs_whether_a_good_read_is_kept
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

- **Tests the item.** A failed read logs whether a good read is kept.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a failed read keeps no last good price), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-e's Fable price read, pre-judged GO at 14:34) at 243444ff4 with 7.617.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
