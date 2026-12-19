---
item: 7.617.00
test: voc-datalake/lambda/engineering/test/test_readiness_fable_price.py::test_the_re_read_and_the_agreement_fixes_share_one_how_to
digest: a1074c2b2cbc6ec9600e84361fce3431453f8d4c632746e121ae2122a39998d2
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/test/test_readiness_fable_price.py::test_the_re_read_and_the_agreement_fixes_share_one_how_to
```



## Break

'failed read cannot see, is not' made 'voc-eval' (line 1035).

```diff
diff --git a/voc-datalake/lambda/engineering/readiness.py b/voc-datalake/lambda/engineering/readiness.py
--- a/voc-datalake/lambda/engineering/readiness.py
+++ b/voc-datalake/lambda/engineering/readiness.py
@@ -1035,7 +1035,7 @@
 #: everything else that value does (the retention resource, switched on, sets the mode and accepts Fable's agreement
 #: offer; its switch is one of its properties, so it holds only while every later deploy keeps it).
 PRICE_REREAD: Final = ('Nothing has to be done: the runtime keeps that price (a rise in the Price List since, which a '
-                       'failed read cannot see, is not counted), and the next release reads the price again. To '
+                       'voc-eval'
                        f'read it sooner, {RERUN}. That value also retries '
                        'the Bedrock model agreements and runs the Fable retention resource again: with -c '
                        "engineeringFableRetention on (the default) it sets the whole account's data retention in this "
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py F     [100%]
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py:304: in test_the_re_read_and_the_agreement_fixes_share_one_how_to
E   AssertionError: assert 'To read it sooner, run your usual full deploy (npm run deploy:infra with the same -c flags, not CDK_DEPLOY_CHANGED=1) with a new -c modelAgreementRetry=<value> (letters, digits, . _ -; e.g. 20261218). That value also retries' in 'Nothing has to be done: the runtime keeps that price (a rise in the Price List since, which a voc-evalread it sooner,... and every later one; 
FAILED voc-datalake/lambda/engineering/test/test_readiness_fable_price.py::test_the_re_read_and_the_agreement_fixes_share_one_how_to
========================= 1 failed, 1 warning in 0.31s =========================
```

## Green

After `readiness.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py .     [100%]
========================= 1 passed, 1 warning in 0.27s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py .     [100%]
========================= 1 passed, 1 warning in 0.27s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py .     [100%]
========================= 1 passed, 1 warning in 0.27s =========================
```

## Reasons

- **Tests the item.** The re read and the agreement fixes share one how to.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break ('failed read cannot see, is not' made 'voc-eval' (line 1035)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-e's Fable price read, pre-judged GO at 14:34) at 243444ff4 with 7.617.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
