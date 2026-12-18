---
item: 7.614.00
test: voc-datalake/lambda/custom_resources/test/test_fable_retention.py::test_the_known_modes_are_botocores_data_retention_modes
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/custom_resources/test/test_fable_retention.py::test_the_known_modes_are_botocores_data_retention_modes
```



## Break

Provider_data_share is not a known mode.

```diff
diff --git a/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py b/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py
--- a/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py
+++ b/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py
@@ -96,7 +96,7 @@
 #: Fable 5.2's one foundation model: the only ``fableModelId`` taken.
 FABLE_MODEL_ID: Final = 'anthropic.claude-fable-5-2'
 #: Every mode this code knows (botocore's DataRetentionMode enum); another is left as found and warned of.
-KNOWN_MODES: Final = (*LOWER, AWS_REVIEW, 'none', 'provider_data_share')
+KNOWN_MODES: Final = (*LOWER, AWS_REVIEW, 'none')  # voc-eval break
 #: What is recorded when the mode is not known: a read that failed, a run that failed before its read-back completed
 #: (after a put, until it is read back), switched on or off (Fable stays refused).
 UNKNOWN: Final = 'unknown'
```

## Red

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_retention.py F      [100%]
voc-datalake/lambda/custom_resources/test/test_fable_retention.py:833: in test_the_known_modes_are_botocores_data_retention_modes
E   AssertionError: assert {'aws_review'...erit', 'none'} == {'aws_review'...r_data_share'}
E     
E     Extra items in the right set:
E     'provider_data_share'
E     Use -v to get more diff
FAILED voc-datalake/lambda/custom_resources/test/test_fable_retention.py::test_the_known_modes_are_botocores_data_retention_modes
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

- **Tests the item.** The known modes are botocores data retention modes.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (provider_data_share is not a known mode), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.614.00's (voc-mp-e's 2713e4530, pre-judged GO at 10:27; its 4c50d1068 at 07:55) at 12f9613e8 with 2713e4530 and 5a324920c in the tree.
