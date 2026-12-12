---
item: 7.566.00
test: voc-datalake/lambda/api/test/test_route_split_after_the_close.py::test_after_the_move_a_ballot_on_the_deployments_board_answers_as_an_unknown_session
digest: eae67028a5f70632d6b041c4b494cdd52004e6a4a8520f576b6bd7c4763e0bf5
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 1538fac19
tree: 018f9f964e279801064c592107dfb7b913108014
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The route split, slice A (7.580.00, landed as 7.566.00; voc-mp-d, M3-2's precondition (e4)): after the cut-over's move,
a moved route naming no workspace answers a non-retryable 409 `workspace_required`, the shared routes stay allowed, and
each route's placement is one table line.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_route_split_after_the_close.py::test_after_the_move_a_ballot_on_the_deployments_board_answers_as_an_unknown_session
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 51 tree (724b6aa1f), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

After the move every room vote answers as an unknown session, a workspace's (default's own) too, not only the deployment's.

```diff
diff --git a/voc-datalake/lambda/api/ballots_handler.py b/voc-datalake/lambda/api/ballots_handler.py
--- a/voc-datalake/lambda/api/ballots_handler.py
+++ b/voc-datalake/lambda/api/ballots_handler.py
@@ -1131,7 +1131,7 @@
     except Exception as e:
         logger.exception(f'Failed to read the route of voting session {_session_ref(session_id)}: {e}')
         raise ServiceError('Failed to read the voting session') from e
-    if routed is None and deployment_freeze.deployment_moved():
+    if deployment_freeze.deployment_moved():  # voc-eval break
         return False, None
     return True, routed.scope if routed is not None else None
 
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_after_the_close.py F       [100%]
voc-datalake/lambda/api/test/test_route_split_after_the_close.py:283: in test_after_the_move_a_ballot_on_the_deployments_board_answers_as_an_unknown_session
E   AssertionError: {'success': False, 'reason': 'invalid', 'error': 'this ballot names a metric that is archived or does not exist; reload the page'}
E   assert 400 == 200
FAILED voc-datalake/lambda/api/test/test_route_split_after_the_close.py::test_after_the_move_a_ballot_on_the_deployments_board_answers_as_an_unknown_session
========================= 1 failed, 1 warning in 0.79s =========================
```

## Green

After `ballots_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_after_the_close.py .       [100%]
voc-datalake/.venv/lib/python3.15/site-packages/_hypothesis_pytestplugin.py:458
========================= 1 passed, 1 warning in 0.78s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_after_the_close.py .       [100%]
voc-datalake/.venv/lib/python3.15/site-packages/_hypothesis_pytestplugin.py:458
========================= 1 passed, 1 warning in 0.77s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_after_the_close.py .       [100%]
voc-datalake/.venv/lib/python3.15/site-packages/_hypothesis_pytestplugin.py:458
========================= 1 passed, 1 warning in 0.76s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: The deployment's session: 404 not_found, nothing written, its config closed/not_found; a workspace's session (WS_A) goes on with 200.
- **real_path**: the route split's own placement and its request handling (the moved and shared routes' tables and the 409 answer), through each Lambda's own app or handler.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval/248 on voc-lead's train 55 (at 59f896d7e), for its own evaluator, voc-eval2: 7.575.00 rewrote the line its earlier Break changed (`deployment_moved` now takes no reason), which also moved its digest. The Break is the same rule on the line as it is now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 018f9f96 at 1538fac19 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 55 (at 1538fac19): 7.576.00 (7.575.00's fix) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
