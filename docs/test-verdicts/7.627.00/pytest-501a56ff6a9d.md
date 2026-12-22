---
item: 7.627.00
test: voc-datalake/lambda/shared/test/test_avatar_transient_retries.py::test_a_first_model_error_then_success_gives_an_avatar
digest: cd0d0f9f19a76a121f7036c9d8046fb3df889ce24ad6335483a19f56c4033337
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: f4406ff99
tree: 4834896f7203d6b0a305b53bf3974337d20e1c33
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

ModelErrorException leaves the codes the avatar loop tries again (the verdict's break, placed again on the set 7.628.00 rewrote as one line).

```diff
diff --git a/voc-datalake/lambda/shared/avatar.py b/voc-datalake/lambda/shared/avatar.py
--- a/voc-datalake/lambda/shared/avatar.py
+++ b/voc-datalake/lambda/shared/avatar.py
@@ -136,7 +136,7 @@
 # and ModelNotReadyException (modeled retryable) itself, IMAGE_CLIENT_MAX_ATTEMPTS in all, but never these two, so one
 # bad answer left the persona with only its initial. Each is tried IMAGE_MODEL_TRIES times in all, waiting the backoff
 # between; only these, so no call is retried in both layers (7.628.00: up to 9 calls under throttling before).
-TRANSIENT_IMAGE_ERRORS: Final = frozenset({'ModelErrorException', 'ModelTimeoutException'})
+TRANSIENT_IMAGE_ERRORS: Final = frozenset({'voc-eval', 'ModelTimeoutException'})
 IMAGE_MODEL_TRIES: Final = 3
 IMAGE_MODEL_BACKOFF_SECONDS: Final = (2.0, 4.0)
 #: The wait between tries (``time.sleep``; bound here for the tests).
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_avatar_transient_retries.py F       [100%]
voc-datalake/lambda/shared/test/test_avatar_transient_retries.py:50: in test_a_first_model_error_then_success_gives_an_avatar
E   assert (False, 1, []) == (True, 2, [2.0])
E     
E     At index 0 diff: False != True
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_avatar_transient_retries.py::test_a_first_model_error_then_success_gives_an_avatar
========================= 1 failed, 1 warning in 0.34s =========================
```

## Green

After `avatar.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_avatar_transient_retries.py .       [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_avatar_transient_retries.py .       [100%]
========================= 1 passed, 1 warning in 0.30s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_avatar_transient_retries.py .       [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

## Reasons

- **Tests the item.** A first model error then success gives an avatar.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break ('ModelErrorException' made 'voc-eval' (line 138)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.627.00's (voc-mp-d's items 1 and 3 and the avatars; voc-lead 12-21 21:34) at 30e8fe5f7 with 7.627.00's working tree.
- Recorded again by voc-eval/248 at f4406ff99 for 7.628.00 (its one-retry-layer fix rewrote TRANSIENT_IMAGE_ERRORS), the verdict's break placed again.
