---
item: 7.614.00
test: voc-datalake/lambda/custom_resources/test/test_fable_retention.py::test_the_venvs_botocore_bedrock_model_has_every_operation_the_handler_calls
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/custom_resources/test/test_fable_retention.py::test_the_venvs_botocore_bedrock_model_has_every_operation_the_handler_calls
```



## Break

The handler names a retention operation the SDK does not have.

```diff
diff --git a/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py b/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py
--- a/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py
+++ b/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py
@@ -80,7 +80,7 @@
 #: The one mode the resource ever puts, and the one Fable needs.
 AWS_REVIEW: Final = 'aws_review'
 #: The retention operations the loaded SDK must know (the bedrock control plane, ``PUT/GET /data-retention``).
-OPERATIONS: Final = ('GetAccountDataRetention', 'PutAccountDataRetention')
+OPERATIONS: Final = ('GetAccountDataRetention', 'PutAccountDataRetentionMode')  # voc-eval break
 #: An agreement already accepted (``GetFoundationModelAvailability``'s ``agreementAvailability.status``).
 AVAILABLE: Final = 'AVAILABLE'
 #: What ``agreement`` says when the agreement step failed (best effort: the deploy goes on).
```

## Red

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_retention.py F      [100%]
voc-datalake/lambda/custom_resources/test/test_fable_retention.py:424: in test_the_venvs_botocore_bedrock_model_has_every_operation_the_handler_calls
E   AssertionError: assert {'CreateFound...etentionMode'} <= {'ArchiveProj...gPolicy', ...}
E     
E     Extra items in the left set:
E     'PutAccountDataRetentionMode'
FAILED voc-datalake/lambda/custom_resources/test/test_fable_retention.py::test_the_venvs_botocore_bedrock_model_has_every_operation_the_handler_calls
========================= 1 failed, 1 warning in 0.26s =========================
```

## Green

After `fable_retention.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_retention.py .      [100%]
========================= 1 passed, 1 warning in 0.22s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_retention.py .      [100%]
========================= 1 passed, 1 warning in 0.22s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_retention.py .      [100%]
========================= 1 passed, 1 warning in 0.22s =========================
```

## Reasons

- **Tests the item.** The venvs botocore bedrock model has every operation the handler calls.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the handler names a retention operation the SDK does not have), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.614.00's (voc-mp-e's 2713e4530, pre-judged GO at 10:27; its 4c50d1068 at 07:55) at 12f9613e8 with 2713e4530 and 5a324920c in the tree.
