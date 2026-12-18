---
item: 7.613.00
test: voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_passes_are_counted_over_done_sessions_and_over_those_the_arm_ended
digest: 0b58994f847bf304541b8c486ffbc3a8e1d2ce7a412f4c68866ba18d1351aa5a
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
@@ -844,7 +844,7 @@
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
voc-datalake/lambda/engineering/benchmark/test/test_drive.py:528: in test_passes_are_counted_over_done_sessions_and_over_those_the_arm_ended
E   AssertionError: assert ({'done': 2, ... '1/2', '4/6') == ({'done': 2, ... '1/2', '2/4')
E     
E     At index 2 diff: '4/6' != '2/4'
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_passes_are_counted_over_done_sessions_and_over_those_the_arm_ended
========================= 1 failed, 1 warning in 0.36s =========================
```

## Green

After `drive.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py .           [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py .           [100%]
========================= 1 passed, 1 warning in 0.30s =========================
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
- **Judged again** by voc-eval/248 on voc-lead's train 7.614.00 (at 12f9613e8, tree 8fe7cd1c): train 7.614.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
