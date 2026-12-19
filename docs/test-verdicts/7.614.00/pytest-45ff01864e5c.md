---
item: 7.614.00
test: voc-datalake/lambda/custom_resources/test/test_fable_retention.py::test_aws_review_already_is_never_put[Create]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/custom_resources/test/test_fable_retention.py::test_aws_review_already_is_never_put[Create]'
```



## Break

Aws_review is put again when it is already aws_review.

```diff
diff --git a/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py b/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py
--- a/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py
+++ b/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py
@@ -511,14 +511,14 @@
     seen['step'] = 'read'
     found = seen['found'] = seen['mode'] = read_mode(client, sleep)
     seen['step'] = 'put'
-    refused = _put(client, found, sleep) if found in LOWER else None
+    refused = _put(client, found, sleep) if found in (*LOWER, AWS_REVIEW) else None  # voc-eval break
     if refused is not None:
         # (a put that took no effect changed nothing: the mode found stands, no read-back to wait for)
         return {'mode': found, 'modeFound': found, 'put': 'false', 'agreement': NOT_TRIED, 'putRefused': refused.code,
                 'notice': PUT_REFUSED_NOTICE.format(refusal=_refusal(refused), cause=PUT_REFUSED_CAUSES[refused.code],
                                                     mode=found) + f' {REREAD_HOW}',
                 'record': f'{found}{PUT_REFUSED_MARK}{refused.code}'}
-    put = found in LOWER
+    put = found in (*LOWER, AWS_REVIEW)  # voc-eval break
     if put:
         seen['put'], seen['mode'] = 'true', UNKNOWN
     seen['step'] = 'read-back'
```

## Red

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_retention.py F      [100%]
voc-datalake/lambda/custom_resources/test/test_fable_retention.py:159: in test_aws_review_already_is_never_put
E   AssertionError: assert 'put_account_data_retention' not in ['get_account_data_retention', 'put_account_data_retention', 'get_account_data_retention', 'get_foundation_model_availability']
E    +  where ['get_account_data_retention', 'put_account_data_retention', 'get_account_data_retention', 'get_foundation_model_availability'] = names()
E    +    where names = <custom_resources.test.test_fable_retention.FakeBedrock object at 0xfae7d7dce270>.names
FAILED voc-datalake/lambda/custom_resources/test/test_fable_retention.py::test_aws_review_already_is_never_put[Create]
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

- **Tests the item.** Aws review already is never put.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (aws_review is put again when it is already aws_review), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.614.00's (voc-mp-e's 2713e4530, pre-judged GO at 10:27; its 4c50d1068 at 07:55) at 12f9613e8 with 2713e4530 and 5a324920c in the tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
