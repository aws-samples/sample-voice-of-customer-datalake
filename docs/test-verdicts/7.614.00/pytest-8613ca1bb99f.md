---
item: 7.614.00
test: voc-datalake/lambda/custom_resources/test/test_fable_retention.py::test_its_layer_pins_every_package_of_the_sdk_closure_exactly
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/custom_resources/test/test_fable_retention.py::test_its_layer_pins_every_package_of_the_sdk_closure_exactly
```



## Break

The layer's urllib3 is not pinned exactly.

```diff
diff --git a/voc-datalake/lambda/layers/bedrock-sdk-deps/requirements.txt b/voc-datalake/lambda/layers/bedrock-sdk-deps/requirements.txt
--- a/voc-datalake/lambda/layers/bedrock-sdk-deps/requirements.txt
+++ b/voc-datalake/lambda/layers/bedrock-sdk-deps/requirements.txt
@@ -12,4 +12,4 @@
 jmespath==1.1.0
 python-dateutil==2.9.0.post0
 six==1.17.0
-urllib3==2.8.0
+urllib3>=2.8.0
```

## Red

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_retention.py F      [100%]
voc-datalake/lambda/custom_resources/test/test_fable_retention.py:523: in test_its_layer_pins_every_package_of_the_sdk_closure_exactly
E   AssertionError: ['boto3==1.44.13', 'botocore==1.44.13', 's3transfer==0.19.3', 'jmespath==1.1.0', 'python-dateutil==2.9.0.post0', 'six==1.17.0', ...]
E   assert False
E    +  where False = all(<generator object test_its_layer_pins_every_package_of_the_sdk_closure_exactly.<locals>.<genexpr> at 0xe506c79753f0>)
FAILED voc-datalake/lambda/custom_resources/test/test_fable_retention.py::test_its_layer_pins_every_package_of_the_sdk_closure_exactly
========================= 1 failed, 1 warning in 0.24s =========================
```

## Green

After `requirements.txt` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_retention.py .      [100%]
========================= 1 passed, 1 warning in 0.20s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_retention.py .      [100%]
========================= 1 passed, 1 warning in 0.20s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_retention.py .      [100%]
========================= 1 passed, 1 warning in 0.20s =========================
```

## Reasons

- **Tests the item.** Its layer pins every package of the sdk closure exactly.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the layer's urllib3 is not pinned exactly), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.614.00's (voc-mp-e's 2713e4530, pre-judged GO at 10:27; its 4c50d1068 at 07:55) at 12f9613e8 with 2713e4530 and 5a324920c in the tree.
