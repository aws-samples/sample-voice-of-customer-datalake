---
item: 7.551.00
test: voc-datalake/lambda/shared/test/test_api_freeze.py::test_a_write_in_the_marked_workspace_is_refused_and_its_route_never_runs[as-sent-POST]
digest: 53c2c386dcc7ff7ba395d680f819878ac68c066af2bb04d75ceaa7edbe7881bc
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: a4c747b4d15cc0f50f6d15d237a19e9a2603beda
tree: 8411108793cc568efc9a126b3a6130e0ff5d6ec7
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3-2: the cut-over mark's step 1, and step 4's read-only default (docs/multi-workspace.md, "The cut-over mark").

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_api_freeze.py::test_a_write_in_the_marked_workspace_is_refused_and_its_route_never_runs[as-sent-POST]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 47's frozen tip, with voc-lead's landing fix (knip) overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 0016572fe.

## Break

under the freeze only the guard's workspace is refused, so a write in the workspace the cut-over's mark names goes on

```diff
diff --git a/voc-datalake/lambda/shared/deployment_freeze.py b/voc-datalake/lambda/shared/deployment_freeze.py
--- a/voc-datalake/lambda/shared/deployment_freeze.py
+++ b/voc-datalake/lambda/shared/deployment_freeze.py
@@ -239,7 +239,7 @@
     def refuses(self, workspace: str | None) -> bool:
         """Whether a write in ``workspace`` (its id; None for the deployment's scope) is refused by this answer: under
         the freeze, the deployment's and default's (the mark's or the guard's workspace)."""
-        return self.frozen and (workspace is None or workspace in (self.marked, self.guarded))
+        return self.frozen and (workspace is None or workspace == self.guarded)  # voc-eval break
 
 
 _NOT_FROZEN: Final = FreezeState(frozen=False)
```

## Red

```
_ test_a_write_in_the_marked_workspace_is_refused_and_its_route_never_runs[as-sent-POST] _
<scratch>/voc-datalake/lambda/shared/test/test_api_freeze.py:115: in test_a_write_in_the_marked_workspace_is_refused_and_its_route_never_runs
    assert (result['statusCode'], json.loads(result['body'])) == (503, MOVING)
E   AssertionError: assert (200, {'ok': 'i1'}) == (503, {'succe...y_after': 60})
E     
E     At index 0 diff: 200 != 503
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_api_freeze.py::test_a_write_in_the_marked_workspace_is_refused_and_its_route_never_runs[as-sent-POST]
============================== 1 failed in 1.50s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_api_freeze.py::test_a_write_in_the_marked_workspace_is_refused_and_its_route_never_runs[as-sent-POST]
============================== 1 passed in 1.44s ===============================
```

```
============================== 1 passed in 1.44s ===============================
```

```
============================== 1 passed in 1.44s ===============================
```

## Reasons

- **Tests the item.** A write in the marked workspace is refused and its route never runs.
- **Real path.** The real API middleware and handlers (lambda/shared/api.py, deployment_freeze.py, deployment_freeze_routes.py and the handlers they guard) called as API Gateway calls them, the freeze, mark and guard rows on moto or the module's own store; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (under the freeze only the guard's workspace is refused, so a write in the workspace the cut-over's mark names goes on), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 47 as 7.551.00 (at 0016572fe, tree 10a609b6), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 51 (at 724b6aa1f) as 7.551.00, taken for voc-eval/248 (voc-eval's 21:53 note, which left 7.566.00's moved entries to voc-eval2): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 84111087 at a4c747b4d15cc0f50f6d15d237a19e9a2603beda (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
