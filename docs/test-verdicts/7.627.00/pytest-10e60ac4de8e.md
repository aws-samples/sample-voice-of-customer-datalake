---
item: 7.627.00
test: voc-datalake/lambda/engineering/runtime/test/test_stuck_note.py::test_the_stall_clock_is_the_last_progress_else_the_harness_s_start_else_the_session_s_never_epoch_0
digest: e066e763a938bb308fb11f6a6fc4f59ad41831156ea076a42ee802d20bcd3935
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_stuck_note.py::test_the_stall_clock_is_the_last_progress_else_the_harness_s_start_else_the_session_s_never_epoch_0
```



## Break

Returns None (line 36).

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/liveness.py b/voc-datalake/lambda/engineering/runtime/liveness.py
--- a/voc-datalake/lambda/engineering/runtime/liveness.py
+++ b/voc-datalake/lambda/engineering/runtime/liveness.py
@@ -33,7 +33,7 @@
     0), its harness's start (a claimed task's work begins there, as an unclaimed one's claim is due from it), or its
     session's start before that. Never epoch 0."""
     if lease.last_progress_at > 0:
-        return int(lease.last_progress_at)
+        return None  # voc-eval break
     return session.harness_at if session.harness_at is not None else session.started_at
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_stuck_note.py F        [100%]
voc-datalake/lambda/engineering/runtime/test/test_stuck_note.py:41: in test_the_stall_clock_is_the_last_progress_else_the_harness_s_start_else_the_session_s_never_epoch_0
E   assert [None, 1766349100, 1766346400] == [1766349400, ...0, 1766346400]
E     
E     At index 0 diff: None != 1766349400
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/runtime/test/test_stuck_note.py::test_the_stall_clock_is_the_last_progress_else_the_harness_s_start_else_the_session_s_never_epoch_0
========================= 1 failed, 1 warning in 0.17s =========================
```

## Green

After `liveness.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_stuck_note.py .        [100%]
========================= 1 passed, 1 warning in 0.14s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_stuck_note.py .        [100%]
========================= 1 passed, 1 warning in 0.14s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_stuck_note.py .        [100%]
========================= 1 passed, 1 warning in 0.14s =========================
```

## Reasons

- **Tests the item.** The stall clock is the last progress else the harness s start else the session s never epoch 0.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (returns None (line 36)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.627.00's (voc-mp-e's stuck-note fix, the Mac's pass-13 finding; voc-lead 12-21 22:58) at 30e8fe5f7 with 7.627.00's working tree.
