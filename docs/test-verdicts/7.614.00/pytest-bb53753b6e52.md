---
item: 7.614.00
test: voc-datalake/lambda/custom_resources/test/test_fable_retention.py::test_the_put_helper_refuses_any_mode_but_aws_review_before_any_call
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/custom_resources/test/test_fable_retention.py::test_the_put_helper_refuses_any_mode_but_aws_review_before_any_call
```



## Break

The put helper puts any mode.

```diff
diff --git a/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py b/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py
--- a/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py
+++ b/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py
@@ -317,7 +317,7 @@
 
 def put_mode(client: Any, mode: str, sleep: Callable[[float], object] = time.sleep) -> None:
     """Puts ``mode``, which may only be ``aws_review``: any other is refused before any call."""
-    if mode != AWS_REVIEW:
+    if not mode:  # voc-eval break
         raise RetentionRefused(f'the retention resource puts only aws_review, never {mode!r}')
     _retention_call(lambda: client.put_account_data_retention(mode=mode),
                     "setting the account's Bedrock data retention to aws_review", sleep)
```

## Red

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_retention.py F      [100%]
voc-datalake/lambda/custom_resources/test/test_fable_retention.py:463: in test_the_put_helper_refuses_any_mode_but_aws_review_before_any_call
E   Failed: DID NOT RAISE RetentionRefused
FAILED voc-datalake/lambda/custom_resources/test/test_fable_retention.py::test_the_put_helper_refuses_any_mode_but_aws_review_before_any_call
========================= 1 failed, 1 warning in 0.26s =========================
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
========================= 1 passed, 1 warning in 0.21s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_retention.py .      [100%]
========================= 1 passed, 1 warning in 0.20s =========================
```

## Reasons

- **Tests the item.** The put helper refuses any mode but aws review before any call.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the put helper puts any mode), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.614.00's (voc-mp-e's 2713e4530, pre-judged GO at 10:27; its 4c50d1068 at 07:55) at 12f9613e8 with 2713e4530 and 5a324920c in the tree.
