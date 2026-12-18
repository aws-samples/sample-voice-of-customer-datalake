---
item: 7.614.00
test: voc-datalake/lambda/custom_resources/test/test_fable_retention.py::test_an_sdk_without_a_retention_operation_is_recorded_pointing_at_the_layer[GetAccountDataRetention]
digest: 48cdd9fb1dcc6af5405d248d74e5063fa8c86d89549f853f88134bafbc4315bf
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: 12f9613e8
tree: 8fe7cd1c1358ea4b63c8234135815ab02b17785c
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The end-to-end pass on a test deployment, its bugs fixed: a workspace's export holds its own settings and Radar rows; the shared-data note names no projects once they are the workspace's own; the imp…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/custom_resources/test/test_fable_retention.py::test_an_sdk_without_a_retention_operation_is_recorded_pointing_at_the_layer[GetAccountDataRetention]'
```



## Break

An SDK without a retention operation passes the check.

```diff
diff --git a/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py b/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py
--- a/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py
+++ b/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py
@@ -207,7 +207,7 @@
     """Refused unless the client's bedrock service model has both retention operations (``OPERATIONS``)."""
     names = set(client.meta.service_model.operation_names)
     missing = [operation for operation in OPERATIONS if operation not in names]
-    if missing:
+    if False:  # voc-eval break
         raise _SdkMissing(f'the bundled SDK\'s bedrock service model has no {", ".join(missing)}: {SDK_FIX}',
                           f'the SDK has no {", ".join(missing)}')
```

## Red

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_retention.py F      [100%]
voc-datalake/lambda/custom_resources/test/test_fable_retention.py:501: in test_an_sdk_without_a_retention_operation_is_recorded_pointing_at_the_layer
E   AssertionError: assert 'This deploym...hole account.' == 'Not done (th...s/README.md).'
E     
E     - Not done (the SDK has no GetAccountDataRetention); recorded as unknown. Fable stays refused: ship a boto3 and botocore that know it (lambda/layers/bedrock-sdk-deps/README.md).
E     + This deployment sets Amazon Bedrock's data retention in us-west-2 to aws_review for the whole account.
FAILED voc-datalake/lambda/custom_resources/test/test_fable_retention.py::test_an_sdk_without_a_retention_operation_is_recorded_pointing_at_the_layer[GetAccountDataRetention]
========================= 1 failed, 1 warning in 0.25s =========================
```

## Green

After `fable_retention.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_retention.py .      [100%]
========================= 1 passed, 1 warning in 0.21s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_retention.py .      [100%]
========================= 1 passed, 1 warning in 0.24s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_retention.py .      [100%]
========================= 1 passed, 1 warning in 0.21s =========================
```

## Reasons

- **Tests the item.** An sdk without a retention operation is recorded pointing at the layer.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (an SDK without a retention operation passes the check), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.614.00's (voc-mp-e's 2713e4530, pre-judged GO at 10:27; its 4c50d1068 at 07:55) at 12f9613e8 with 2713e4530 and 5a324920c in the tree.
