---
item: 7.614.00
test: voc-datalake/lambda/custom_resources/test/test_fable_retention.py::test_the_put_output_says_unknown_when_a_sent_puts_outcome_is_unknown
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/custom_resources/test/test_fable_retention.py::test_the_put_output_says_unknown_when_a_sent_puts_outcome_is_unknown
```



## Break

A sent put's unknown outcome is said not put.

```diff
diff --git a/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py b/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py
--- a/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py
+++ b/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py
@@ -578,7 +578,7 @@
         return _set_mode(make_client, model_id, sleep, sentence, seen)
     except Exception as error:  # noqa: BLE001 - recorded, never a failed deploy (the lead's ruling of 12-18)
         mode = _failure_mode(error, seen)
-        put = 'unknown' if isinstance(error, _PutUnknown) else seen.get('put', 'false')
+        put = seen.get('put', 'false')  # voc-eval break
         logger.warning('Not done, recorded as %r (%s: %s)', mode, type(error).__name__, error)
         return {'mode': mode, 'modeFound': seen.get('found', UNKNOWN), 'put': put, 'agreement': NOT_TRIED,
                 'notice': _failure_notice(error, mode, seen), 'record': mode}
```

## Red

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_retention.py F      [100%]
voc-datalake/lambda/custom_resources/test/test_fable_retention.py:724: in test_the_put_output_says_unknown_when_a_sent_puts_outcome_is_unknown
E   AssertionError: assert 'false' == 'unknown'
E     
E     - unknown
E     + false
FAILED voc-datalake/lambda/custom_resources/test/test_fable_retention.py::test_the_put_output_says_unknown_when_a_sent_puts_outcome_is_unknown
========================= 1 failed, 1 warning in 0.28s =========================
```

## Green

After `fable_retention.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_retention.py .      [100%]
========================= 1 passed, 1 warning in 0.24s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_retention.py .      [100%]
========================= 1 passed, 1 warning in 0.23s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_retention.py .      [100%]
========================= 1 passed, 1 warning in 0.23s =========================
```

## Reasons

- **Tests the item.** The put output says unknown when a sent puts outcome is unknown.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a sent put's unknown outcome is said not put), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.614.00's (voc-mp-e's 2713e4530, pre-judged GO at 10:27; its 4c50d1068 at 07:55) at 12f9613e8 with 2713e4530 and 5a324920c in the tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
