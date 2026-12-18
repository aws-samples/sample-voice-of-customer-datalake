---
item: 7.613.00
test: voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_passes_are_counted_over_done_sessions_and_over_those_the_arm_ended
digest: 555c4e14e4f11b4c6308cd94c5cc3c08fed3e331f7c18e78264b2f624fdffaaa
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: ab80989d4
tree: 739adfa8932896736a58025e101c269a2d8b668b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The owner's two of 12-17: an erasure of one person by source id can be started in every workspace, a source with no profile included; and an erasure panel left open across M3's move reads the move ag…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_passes_are_counted_over_done_sessions_and_over_those_the_arm_ended
```



## Break

Passes over the arm's sessions count capped and errored ones.

```diff
diff --git a/voc-datalake/lambda/engineering/benchmark/drive.py b/voc-datalake/lambda/engineering/benchmark/drive.py
--- a/voc-datalake/lambda/engineering/benchmark/drive.py
+++ b/voc-datalake/lambda/engineering/benchmark/drive.py
@@ -842,7 +842,7 @@
     """The sessions by ending; the passes over the ``done`` ones; and the passes over every session that ended by the
     arm (done, paused or failed: its model ran out of turns or input, or failed), never a capped or errored one."""
     endings = {ending: sum(session.ending == ending for session in sessions) for ending in ENDINGS}
-    ran = [session for session in sessions if session.ending in ('done', 'paused', 'failed')]
+    ran = list(sessions)  # voc-eval break
     return (endings, f'{sum(s.passed for s in sessions if s.ending == "done")}/{endings["done"]}',
             f'{sum(s.passed for s in ran)}/{len(ran)}')
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py F           [100%]
voc-datalake/lambda/engineering/benchmark/test/test_drive.py:526: in test_passes_are_counted_over_done_sessions_and_over_those_the_arm_ended
E   AssertionError: assert ({'done': 2, ... '1/2', '4/6') == ({'done': 2, ... '1/2', '2/4')
E     
E     At index 2 diff: '4/6' != '2/4'
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_passes_are_counted_over_done_sessions_and_over_those_the_arm_ended
========================= 1 failed, 1 warning in 0.35s =========================
```

## Green

After `drive.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py .           [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py .           [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py .           [100%]
========================= 1 passed, 1 warning in 0.30s =========================
```

## Reasons

- **Tests the item.** Passes are counted over done sessions and over those the arm ended.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (passes over the arm's sessions count capped and errored ones), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of part E's driver (voc-mp-e's aff05e625 and 73ff62da2, pre-judged GO) at ab80989d4.
