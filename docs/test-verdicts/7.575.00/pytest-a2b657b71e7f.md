---
item: 7.575.00
test: voc-datalake/lambda/api/test/test_route_split_after_the_close.py::test_a_ballot_while_the_mark_cannot_be_read_is_the_503_logged_and_counted_once_as_a_write
digest: 4105c2842b9dd5d1da3ac36ba881477e7db5b449aadc87b98dea1e6d0dc8db8e
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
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
voc-datalake/lambda/api/test/test_route_split_after_the_close.py:296: in test_a_ballot_while_the_mark_cannot_be_read_is_the_503_logged_and_counted_once_as_a_write
E   assert ["The cut-ove...e is refused"] == ["The cut-ove...e is refused"]
E     
E     At index 0 diff: "The cut-over's mark could not be read with no freeze: the read's own write is skipped" != "The cut-over's mark could not be read with no freeze: the write naming no workspace is refused"
E     Left contains one more item: "The cut-over's mark could not be read with no freeze: the write naming no workspace is refused"
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_route_split_after_the_close.py::test_a_ballot_while_the_mark_cannot_be_read_is_the_503_logged_and_counted_once_as_a_write
========================= 1 failed, 1 warning in 1.01s =========================
```

## Green

After `ballots_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_after_the_close.py .       [100%]
========================= 1 passed, 1 warning in 1.01s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_after_the_close.py .       [100%]
========================= 1 passed, 1 warning in 1.11s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_after_the_close.py .       [100%]
========================= 1 passed, 1 warning in 1.06s =========================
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
- **Re-recorded** by voc-eval/248 on voc-lead's train 55 (at 1538fac19): 7.576.00 (7.575.00's fix) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at 8df117e84 as 7.575.00, taken for voc-eval/248 (voc-lead's 02:01 and the 02:05 split, which gave voc-eval2 train 57's moved entries outside lambda/shared/test/): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 87e705c5 at ad1817090 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval2: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
