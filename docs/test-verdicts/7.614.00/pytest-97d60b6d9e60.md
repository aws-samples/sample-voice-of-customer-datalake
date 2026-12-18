---
item: 7.614.00
test: voc-datalake/lambda/custom_resources/test/test_fable_retention.py::test_a_client_that_cannot_be_built_is_recorded_unknown_never_a_failed_deploy[Create]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/custom_resources/test/test_fable_retention.py::test_a_client_that_cannot_be_built_is_recorded_unknown_never_a_failed_deploy[Create]'
```



## Break

A run that could not finish does not name the call.

```diff
diff --git a/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py b/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py
--- a/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py
+++ b/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py
@@ -539,7 +539,7 @@
 
 def _failure_notice(error: BaseException, mode: str, seen: Mapping[str, str]) -> str:
     """What a run that could not finish says: only what is known, the call named."""
-    why = error.why if isinstance(error, _PutNotTried | _SdkMissing) else f'the {seen.get("step")}: {_why(error)}'
+    why = error.why if isinstance(error, _PutNotTried | _SdkMissing) else _why(error)  # voc-eval break
     if mode == AWS_REVIEW:
         return f'Not done ({why}); recorded as aws_review, as last read: Fable runs. {REREAD_HOW}'
     if isinstance(error, _PutUnknown):
```

## Red

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_retention.py F      [100%]
voc-datalake/lambda/custom_resources/test/test_fable_retention.py:717: in test_a_client_that_cannot_be_built_is_recorded_unknown_never_a_failed_deploy
E   AssertionError: assert 'Not done (Pl...only read it.' == 'Not done (th...only read it.'
E     
E     - Not done (the client: Plain); recorded as unknown. Fable stays refused: Run your usual full deploy (npm run deploy:infra with the same -c flags, not CDK_DEPLOY_CHANGED=1) with a new -c modelAgreementRetry=<value> (letters, digits, . _ -; e.g. 20261218); with the switch on, inherit or default is set to aws_review; add -c engineeringFableRetention=false to only read it.
E     ?           ------------
E     + Not done (Plain); recorded as unknown. Fable stays refused: Run your usual full deploy (npm run deploy:infra with the same -c flags, not CDK_DEPLOY_CHANGED=1) with a new -c model...
E     
E     ...Full output truncated, use '-vv' to show
FAILED voc-datalake/lambda/custom_resources/test/test_fable_retention.py::test_a_client_that_cannot_be_built_is_recorded_unknown_never_a_failed_deploy[Create]
========================= 1 failed, 1 warning in 0.24s =========================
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
========================= 1 passed, 1 warning in 0.20s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_retention.py .      [100%]
========================= 1 passed, 1 warning in 0.20s =========================
```

## Reasons

- **Tests the item.** A client that cannot be built is recorded unknown never a failed deploy.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a run that could not finish does not name the call), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.614.00's (voc-mp-e's 2713e4530, pre-judged GO at 10:27; its 4c50d1068 at 07:55) at 12f9613e8 with 2713e4530 and 5a324920c in the tree.
