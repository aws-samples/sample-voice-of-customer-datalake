---
item: 7.575.00
test: voc-datalake/lambda/api/test/test_route_split_after_the_close.py::test_a_ballot_while_the_mark_cannot_be_read_is_the_503_logged_and_counted_once_as_a_write
digest: 59fdc55e6b19baf7ae61e30ab4b67bd258d60f01b07e25fbb896715dd1ce487a
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 59f896d7e
tree: d8940c411a27d74b0f53f3a93f6e09debbda295d
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The route split's slices A (7.566.00) and B (7.567.00), their review follow-ups (docs/multi-workspace.md, the cut-over's precondition (e4)): a malformed cut-over mark is logged and counted once per c…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_route_split_after_the_close.py::test_a_ballot_while_the_mark_cannot_be_read_is_the_503_logged_and_counted_once_as_a_write
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 55's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 59f896d7e.

## Break

A room vote's routing reads the move with reason 'read' again, so a ballot while the mark cannot be read logs and counts twice: once as the read's skipped write, once as the ballot's refused write.

```diff
diff --git a/voc-datalake/lambda/api/ballots_handler.py b/voc-datalake/lambda/api/ballots_handler.py
--- a/voc-datalake/lambda/api/ballots_handler.py
+++ b/voc-datalake/lambda/api/ballots_handler.py
@@ -1131,7 +1131,7 @@
     except Exception as e:
         logger.exception(f'Failed to read the route of voting session {_session_ref(session_id)}: {e}')
         raise ServiceError('Failed to read the voting session') from e
-    if routed is None and deployment_freeze.deployment_moved():
+    if routed is None and deployment_freeze.deployment_moved(reason='read'):  # voc-eval break
         return False, None
     return True, routed.scope if routed is not None else None
 
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_after_the_close.py F       [100%]
voc-datalake/lambda/api/test/test_route_split_after_the_close.py:289: in test_a_ballot_while_the_mark_cannot_be_read_is_the_503_logged_and_counted_once_as_a_write
E   assert ["The cut-ove...e is refused"] == ["The cut-ove...e is refused"]
E     
E     At index 0 diff: "The cut-over's mark could not be read with no freeze: the read's own write is skipped" != "The cut-over's mark could not be read with no freeze: the write naming no workspace is refused"
E     Left contains one more item: "The cut-over's mark could not be read with no freeze: the write naming no workspace is refused"
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_route_split_after_the_close.py::test_a_ballot_while_the_mark_cannot_be_read_is_the_503_logged_and_counted_once_as_a_write
========================= 1 failed, 1 warning in 0.79s =========================
```

## Green

After `ballots_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_after_the_close.py .       [100%]
========================= 1 passed, 1 warning in 0.75s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_after_the_close.py .       [100%]
========================= 1 passed, 1 warning in 0.73s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_after_the_close.py .       [100%]
========================= 1 passed, 1 warning in 0.75s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A ballot while the mark cannot be read is the 503 logged and counted once as a write.
- **Real path.** The real API handlers and shared/deployment_freeze.py run over moto's tables, the cut-over's mark and freeze rows written as M3 writes them; the logger is a stand-in where the test counts its lines. Nothing of the rule under test is mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a room vote's routing reads the move with reason 'read' again, so a ballot while the mark cannot be read logs and counts twice: once as the read's skipped write, once as the ballot's refused write), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 55 as 7.575.00 (at 59f896d7e, tree d8940c41), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on voc-mp-d's 5dddf6e52 (as 7.591.00, a working number), on this same break; the Red here is this run's.
