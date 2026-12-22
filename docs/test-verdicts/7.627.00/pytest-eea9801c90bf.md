---
item: 7.627.00
test: voc-datalake/lambda/engineering/runtime/test/test_stuck_note.py::test_a_claimed_task_with_no_progress_yet_is_asked_only_once_its_harness_has_been_quiet_past_the_stall_clock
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_stuck_note.py::test_a_claimed_task_with_no_progress_yet_is_asked_only_once_its_harness_has_been_quiet_past_the_stall_clock
```



## Break

`and` made `or` (line 49).

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/liveness.py b/voc-datalake/lambda/engineering/runtime/liveness.py
--- a/voc-datalake/lambda/engineering/runtime/liveness.py
+++ b/voc-datalake/lambda/engineering/runtime/liveness.py
@@ -46,7 +46,7 @@
     if lease is not None and lease.waiting:
         # On an open wait: outside every other clock (the supervisor suspends it, or holds it for a long wait).
         return 'ok'
-    if session.status == 'working' and age >= timings.pause_after:
+    if session.status == 'working' or age >= timings.pause_after:
         return 'pause'
     if lease is None or now - lease.renewed_at > timings.lease_ttl:
         return 'crashed'
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_stuck_note.py F        [100%]
voc-datalake/lambda/engineering/runtime/test/test_stuck_note.py:48: in test_a_claimed_task_with_no_progress_yet_is_asked_only_once_its_harness_has_been_quiet_past_the_stall_clock
E   AssertionError: assert ('pause', 'pause') == ('ok', 'ask_state')
E     
E     At index 0 diff: 'pause' != 'ok'
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/runtime/test/test_stuck_note.py::test_a_claimed_task_with_no_progress_yet_is_asked_only_once_its_harness_has_been_quiet_past_the_stall_clock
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
========================= 1 passed, 1 warning in 0.13s =========================
```

## Reasons

- **Tests the item.** A claimed task with no progress yet is asked only once its harness has been quiet past the stall clock.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (`and` made `or` (line 49)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.627.00's (voc-mp-e's stuck-note fix, the Mac's pass-13 finding; voc-lead 12-21 22:58) at 30e8fe5f7 with 7.627.00's working tree.
