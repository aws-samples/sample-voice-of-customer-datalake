---
item: 7.614.00
test: voc-datalake/lambda/custom_resources/test/test_fable_retention.py::test_switched_off_a_read_that_fails_records_unknown_and_never_fails_the_deploy[broken0]
digest: de16db72a4ebfc305eac5b168ae410275876ab2fa2b9c81beac1f7741700d6e1
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/custom_resources/test/test_fable_retention.py::test_switched_off_a_read_that_fails_records_unknown_and_never_fails_the_deploy[broken0]'
```



## Break

The switch off still sets the mode.

```diff
diff --git a/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py b/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py
--- a/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py
+++ b/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py
@@ -570,7 +570,7 @@
     for an optional model, and a rollback can never stick); its notice says only what is known
     (``_failure_notice``), its agreement is ``NOT_TRIED`` and its ``put`` is ``unknown`` when a sent put may have
     taken effect."""
-    if not set_mode:
+    if False:  # voc-eval break
         data = read_only(make_client, model_id, sleep)
         return {'notice': _notice(False, data['mode'], sentence), **data}
     seen: dict[str, str] = {}
```

## Red

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_retention.py F      [100%]
voc-datalake/lambda/custom_resources/test/test_fable_retention.py:249: in test_switched_off_a_read_that_fails_records_unknown_and_never_fails_the_deploy
E   assert 'Switched off, the mode could not be read' in "WARNING  root:fable_retention.py:582 Not done, recorded as 'unknown' (AwsRefused: reading the account's Bedrock data ...neeringFableRetention=false to only read it. Or deploy with -c engineeringFableRetention=false to stop the attempt.)\n"
E    +  where "WARNING  root:fable_retention.py:582 Not done, recorded as 'unknown' (AwsRefused: reading the account's Bedrock data ...neeringFableRetention=false to only read it. Or deploy with -c engineeringFableRetention=false to stop the attempt.)\n" = <_pytest.logging.LogCaptureFixture object at 0xe9f75d32dfd0>.text
FAILED voc-datalake/lambda/custom_resources/test/test_fable_retention.py::test_switched_off_a_read_that_fails_records_unknown_and_never_fails_the_deploy[broken0]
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
========================= 1 passed, 1 warning in 0.24s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_retention.py .      [100%]
========================= 1 passed, 1 warning in 0.22s =========================
```

## Reasons

- **Tests the item.** Switched off a read that fails records unknown and never fails the deploy.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the switch off still sets the mode), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.614.00's (voc-mp-e's 2713e4530, pre-judged GO at 10:27; its 4c50d1068 at 07:55) at 12f9613e8 with 2713e4530 and 5a324920c in the tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
