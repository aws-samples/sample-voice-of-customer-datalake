---
item: 7.616.00
test: voc-datalake/lambda/engineering/test/test_readiness_aws.py::test_the_models_reads_keep_each_agreement_status_without_another_call
digest: a5d02c9bedb05dcb3cd4c0dd4ed334a79a00ad1161d2d0ad28273453e4c7a345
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

A deployment administrator can run the six judgement seats on Fable 5.2, off by default and only where the account's retention allows it; native Fable's follow-ups: the run and start dialogs grey Fab…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/test/test_readiness_aws.py::test_the_models_reads_keep_each_agreement_status_without_another_call
```



## Break

The agreements of an earlier read are kept.

```diff
diff --git a/voc-datalake/lambda/engineering/readiness_aws.py b/voc-datalake/lambda/engineering/readiness_aws.py
--- a/voc-datalake/lambda/engineering/readiness_aws.py
+++ b/voc-datalake/lambda/engineering/readiness_aws.py
@@ -301,7 +301,6 @@
         from shared.model_access import access_status, availability_fields
         from shared.model_config import GLOBAL_PROFILE_PREFIX
         found: dict[str, str] = {}
-        self.agreements.clear()
         deadline = self.clock() + MODELS_BUDGET_SECONDS
         for model in model_ids:
             if self.clock() >= deadline:
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_aws.py F             [100%]
voc-datalake/lambda/engineering/test/test_readiness_aws.py:170: in test_the_models_reads_keep_each_agreement_status_without_another_call
E   AssertionError: assert ('PENDING', 'AVAILABLE') == ('', 'AVAILABLE')
E     
E     At index 0 diff: 'PENDING' != ''
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/test/test_readiness_aws.py::test_the_models_reads_keep_each_agreement_status_without_another_call
========================= 1 failed, 1 warning in 0.28s =========================
```

## Green

After `readiness_aws.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_aws.py .             [100%]
========================= 1 passed, 1 warning in 0.25s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_aws.py .             [100%]
========================= 1 passed, 1 warning in 0.24s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_aws.py .             [100%]
========================= 1 passed, 1 warning in 0.25s =========================
```

## Reasons

- **Tests the item.** The models reads keep each agreement status without another call.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the agreements of an earlier read are kept), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.616.00's (pre-judged GO: voc-mp-e's five at 00:57, 393e9435e at 02:51; voc-mp-d's P3-1 at 22:28 and the document check at 01:56 and 02:23) at e25cf6149 with 7.616.00 in the tree.
