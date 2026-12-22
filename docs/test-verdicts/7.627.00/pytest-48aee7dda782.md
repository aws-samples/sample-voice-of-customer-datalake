---
item: 7.627.00
test: voc-datalake/lambda/engineering/test/test_stuck_note_view.py::test_a_live_agent_s_progress_time_below_0_is_none_and_its_note_kept[booting]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/engineering/test/test_stuck_note_view.py::test_a_live_agent_s_progress_time_below_0_is_none_and_its_note_kept[booting]'
```



## Break

Returns None (line 115).

```diff
diff --git a/voc-datalake/lambda/engineering/monitor.py b/voc-datalake/lambda/engineering/monitor.py
--- a/voc-datalake/lambda/engineering/monitor.py
+++ b/voc-datalake/lambda/engineering/monitor.py
@@ -112,7 +112,7 @@
 
 
 def _line(value: Any) -> str | None:
-    return str(value)[:MAX_LINE] if isinstance(value, str) and value else None
+    return None  # voc-eval break
 
 
 def _whole(value: Any) -> int | None:
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/test/test_stuck_note_view.py F           [100%]
voc-datalake/lambda/engineering/test/test_stuck_note_view.py:27: in test_a_live_agent_s_progress_time_below_0_is_none_and_its_note_kept
E   AssertionError: assert (None, None) == ('no progress...inutes', None)
E     
E     At index 0 diff: None != 'no progress for 3 minutes'
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/test/test_stuck_note_view.py::test_a_live_agent_s_progress_time_below_0_is_none_and_its_note_kept[booting]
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

- **Tests the item.** A live agent s progress time below 0 is none and its note kept.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (returns None (line 115)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.627.00's (voc-mp-e's stuck-note fix, the Mac's pass-13 finding; voc-lead 12-21 22:58) at 30e8fe5f7 with 7.627.00's working tree.
