---
item: 7.627.00
test: voc-datalake/lambda/shared/test/test_avatar_transient_retries.py::test_a_first_model_error_then_success_gives_an_avatar
digest: 022c8162f81195fe95b0a599e16b7b479e0fe7b459cd8d011d40ba646aa12066
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 30e8fe5f7
tree: fd23de09fae26c5de7f37d2dd441d35c627b713e
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The owner's items: a persona's avatar retries and says when it could not be made, and the document editor opens as the page alone; and 7.626.00's app store gaps closed.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_avatar_transient_retries.py::test_a_first_model_error_then_success_gives_an_avatar
```



## Break

'ModelErrorException' made 'voc-eval' (line 138).

```diff
diff --git a/voc-datalake/lambda/shared/avatar.py b/voc-datalake/lambda/shared/avatar.py
--- a/voc-datalake/lambda/shared/avatar.py
+++ b/voc-datalake/lambda/shared/avatar.py
@@ -135,7 +135,7 @@
 # botocore's `standard` mode retries throttling and connection errors, never these model answers, so one bad answer
 # left the persona with only its initial. Each is tried IMAGE_MODEL_TRIES times in all, waiting the backoff between.
 TRANSIENT_IMAGE_ERRORS: Final = frozenset({
-    'ModelErrorException', 'ModelNotReadyException', 'ModelTimeoutException', 'ServiceUnavailableException',
+    'voc-eval', 'ModelNotReadyException', 'ModelTimeoutException', 'ServiceUnavailableException',
     'InternalServerException', 'ThrottlingException',
 })
 IMAGE_MODEL_TRIES: Final = 3
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_avatar_transient_retries.py F       [100%]
voc-datalake/lambda/shared/test/test_avatar_transient_retries.py:45: in test_a_first_model_error_then_success_gives_an_avatar
E   assert (False, 1, []) == (True, 2, [2.0])
E     
E     At index 0 diff: False != True
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_avatar_transient_retries.py::test_a_first_model_error_then_success_gives_an_avatar
========================= 1 failed, 1 warning in 0.37s =========================
```

## Green

After `avatar.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_avatar_transient_retries.py .       [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_avatar_transient_retries.py .       [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_avatar_transient_retries.py .       [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

## Reasons

- **Tests the item.** A first model error then success gives an avatar.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break ('ModelErrorException' made 'voc-eval' (line 138)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.627.00's (voc-mp-d's items 1 and 3 and the avatars; voc-lead 12-21 21:34) at 30e8fe5f7 with 7.627.00's working tree.
