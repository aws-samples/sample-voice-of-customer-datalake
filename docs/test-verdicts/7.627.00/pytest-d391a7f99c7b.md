---
item: 7.627.00
test: voc-datalake/lambda/engineering/test/test_stuck_note_view.py::test_a_finished_agent_shows_no_stuck_note_and_no_progress_time_of_0[done]
digest: 6bc6dce37b70974f66b9c9de5516f9ce347e1d13cdc6cb3fc209e4af2f47e95c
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/engineering/test/test_stuck_note_view.py::test_a_finished_agent_shows_no_stuck_note_and_no_progress_time_of_0[done]'
```



## Break

`>` made `>=` (line 125).

```diff
diff --git a/voc-datalake/lambda/engineering/monitor.py b/voc-datalake/lambda/engineering/monitor.py
--- a/voc-datalake/lambda/engineering/monitor.py
+++ b/voc-datalake/lambda/engineering/monitor.py
@@ -122,7 +122,7 @@
 def _moment(value: Any) -> int | None:
     """An epoch time, None for none or 0 (a lease that never reported progress is no time)."""
     whole = _whole(value)
-    return whole if whole is not None and whole > 0 else None
+    return whole if whole is not None and whole >= 0 else None
 
 
 def _agent_view(session: AgentSession) -> dict[str, Any]:
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/test/test_stuck_note_view.py F           [100%]
voc-datalake/lambda/engineering/test/test_stuck_note_view.py:20: in test_a_finished_agent_shows_no_stuck_note_and_no_progress_time_of_0
E   assert (None, 0) == (None, None)
E     
E     At index 1 diff: 0 != None
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/test/test_stuck_note_view.py::test_a_finished_agent_shows_no_stuck_note_and_no_progress_time_of_0[done]
========================= 1 failed, 1 warning in 0.35s =========================
```

## Green

After `monitor.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/test/test_stuck_note_view.py .           [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/test/test_stuck_note_view.py .           [100%]
========================= 1 passed, 1 warning in 0.30s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/test/test_stuck_note_view.py .           [100%]
========================= 1 passed, 1 warning in 0.30s =========================
```

## Reasons

- **Tests the item.** A finished agent shows no stuck note and no progress time of 0.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (`>` made `>=` (line 125)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.627.00's (voc-mp-e's stuck-note fix, the Mac's pass-13 finding; voc-lead 12-21 22:58) at 30e8fe5f7 with 7.627.00's working tree.
