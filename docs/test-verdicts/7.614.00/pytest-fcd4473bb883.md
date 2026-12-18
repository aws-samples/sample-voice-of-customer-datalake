---
item: 7.614.00
test: voc-datalake/lambda/custom_resources/test/test_fable_retention.py::test_a_mode_below_aws_review_is_set_to_it_read_back_and_recorded[inherit-Create]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/custom_resources/test/test_fable_retention.py::test_a_mode_below_aws_review_is_set_to_it_read_back_and_recorded[inherit-Create]'
```



## Break

Inherit is left as found, only default is put.

```diff
diff --git a/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py b/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py
--- a/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py
+++ b/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py
@@ -504,14 +504,14 @@
     seen['step'] = 'read'
     found = seen['found'] = seen['mode'] = read_mode(client, sleep)
     seen['step'] = 'put'
-    refused = _put(client, found, sleep) if found in LOWER else None
+    refused = _put(client, found, sleep) if found == 'default' else None  # voc-eval break
     if refused is not None:
         # (a put that took no effect changed nothing: the mode found stands, no read-back to wait for)
         return {'mode': found, 'modeFound': found, 'put': 'false', 'agreement': NOT_TRIED, 'putRefused': refused.code,
                 'notice': PUT_REFUSED_NOTICE.format(refusal=_refusal(refused), cause=PUT_REFUSED_CAUSES[refused.code],
                                                     mode=found) + f' {REREAD_HOW}',
                 'record': f'{found}{PUT_REFUSED_MARK}{refused.code}'}
-    put = found in LOWER
+    put = found == 'default'  # voc-eval break
     if put:
         seen['put'], seen['mode'] = 'true', UNKNOWN
     seen['step'] = 'read-back'
```

## Red

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_retention.py F      [100%]
voc-datalake/lambda/custom_resources/test/test_fable_retention.py:141: in test_a_mode_below_aws_review_is_set_to_it_read_back_and_recorded
E   AssertionError: assert [('get_accoun...-fable-5-2'})] == [('get_accoun...tention', {})]
E     
E     At index 1 diff: ('get_account_data_retention', {}) != ('put_account_data_retention', {'mode': 'aws_review'})
E     Use -v to get more diff
FAILED voc-datalake/lambda/custom_resources/test/test_fable_retention.py::test_a_mode_below_aws_review_is_set_to_it_read_back_and_recorded[inherit-Create]
========================= 1 failed, 1 warning in 0.25s =========================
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
========================= 1 passed, 1 warning in 0.21s =========================
```

## Reasons

- **Tests the item.** A mode below aws review is set to it read back and recorded.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (inherit is left as found, only default is put), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.614.00's (voc-mp-e's 2713e4530, pre-judged GO at 10:27; its 4c50d1068 at 07:55) at 12f9613e8 with 2713e4530 and 5a324920c in the tree.
